"""Regression cases for scoring, reported runtime conditions, and private exports."""

import unittest
from unittest.mock import patch

from localinferencelab.comparison import compare_runs
from localinferencelab.core import run
from localinferencelab.ollama import runtime_observation
from localinferencelab.presets import PRESETS, exact_result
from localinferencelab.reports import shareable_comparison, shareable_report


class EvaluationTests(unittest.TestCase):
    def test_exact_answer_rules(self):
        self.assertEqual(exact_result("APPLE, kiwi , Pear ", "apple, kiwi, pear", "stop"), "correct")
        self.assertEqual(exact_result("43", "43", "length"), "truncated")
        self.assertEqual(exact_result("43 is correct", "43", "stop"), "incorrect")
        self.assertEqual(exact_result(" ", "43", None), "no_answer")

    @patch("localinferencelab.core.available_ram_bytes", return_value=None)
    @patch("localinferencelab.core.generate")
    @patch("localinferencelab.core.request")
    def test_scoring_does_not_retain_answers_or_score_warmups(self, request, generate, _ram):
        models = {"models": [{"name": "fixture", "digest": "fixture-digest"}]}
        request.side_effect = [models, {"version": "fixture"}, models]
        responses = ("43", "apple, kiwi, pear", "wrong")
        calls = 0

        def infer(_payload, *, include_output, **_kwargs):
            nonlocal calls
            sample = {"elapsed_ns": 10, "prompt_tokens": 1, "prompt_eval_ns": 2, "output_tokens": 1,
                      "generation_ns": 5, "done_reason": "stop"}
            if include_output:
                sample["response"] = responses[calls // 2]
            calls += 1
            return sample

        generate.side_effect = infer
        prompts, digest = PRESETS["exact-check-v1"].workload()
        result = run("fixture", prompts, digest, 1, 128, preset="exact-check-v1")
        self.assertEqual(result["evaluation_summary"]["correct"], 2)
        self.assertEqual(result["evaluation_summary"]["scored"], 3)
        self.assertNotIn("exact_result", result["samples"][0])
        self.assertFalse(any("response" in sample for sample in result["samples"]))


    @patch("localinferencelab.core.available_ram_bytes", return_value=None)
    @patch("localinferencelab.core.generate")
    @patch("localinferencelab.core.request")
    def test_cold_trial_needs_unload_confirmation_and_has_its_own_summary(self, request, generate, _ram):
        models = {"models": [{"name": "fixture", "digest": "fixture-digest"}]}
        request.side_effect = [models, {"version": "fixture"}, {}, {"models": []}, models]
        sample = {"prompt_tokens": 1, "prompt_eval_ns": 2, "output_tokens": 1, "generation_ns": 5}
        generate.side_effect = [{**sample, "elapsed_ns": ns} for ns in (80, 900, 20)]
        result = run("fixture", ["sample"], "fixture", 1, 128, cold_start=True)
        self.assertEqual(result["successful_measured_trials"], 1)
        self.assertEqual(result["median_elapsed_seconds"], 20 / 1e9)
        self.assertEqual(result["verified_unloaded_trials"], 1)
        self.assertEqual(result["unloaded_median_elapsed_seconds"], 80 / 1e9)

        generate.reset_mock()
        request.side_effect = [models, {"version": "fixture"}, {}, models]
        with self.assertRaisesRegex(RuntimeError, "still lists the model as resident"):
            run("fixture", ["sample"], "fixture", 1, 128, cold_start=True)
        generate.assert_not_called()


class PrivacyAndComparisonTests(unittest.TestCase):
    def test_export_omits_private_host_and_custom_workload_details(self):
        original = {
            "platform":"Linux-private-host-marker", "hardware":{"processor":"private-processor-marker"},
            "preflight_available_ram_bytes":123, "model":"private-workspace/model",
            "model_digest":"private-digest-marker", "prompt_sha256":"private-fingerprint-marker",
            "created_at":"2020-01-01T10:00:00", "samples":[{"response":"private-text-marker", "error":"private-error-marker"}],
        }
        public = shareable_report(original)
        self.assertEqual(public["platform"], "Linux")
        self.assertEqual(public["model"], "Custom local model")
        self.assertNotIn("private-", str(public))
        self.assertIn("hardware", original)
        comparison = shareable_comparison({
            "left":original, "right":original,
            "condition_differences":[{"field":"hardware","left":"private-host-marker","right":"private-host-marker"}],
        })
        self.assertNotIn("private-", str(comparison))

    def test_runtime_snapshot_requires_matching_model_and_digest(self):
        data = {"models":[{"name":"fixture", "digest":"expected", "context_length":4096,
                           "size":1000, "size_vram":700}]}
        self.assertIsNone(runtime_observation(data, "fixture", "different"))
        value = runtime_observation(data, "fixture", "expected")
        self.assertEqual(value["context_length"], 4096)
        self.assertTrue(value["vram_reported"])

    def test_paired_medians_use_matching_repeats_and_runtime_mismatch_blocks_delta(self):
        def report(identifier, times, context):
            return {
                "run_id":identifier, "engine":"ollama", "engine_version":"fixture", "protocol_version":"fixture",
                "platform":"fixture", "hardware":{}, "generation_options":{}, "prompt_sha256":"fixture", "prompt_count":1,
                "model_identity":"matched_at_start_and_end", "status":"complete",
                "runtime_observation":{"context_length":context, "vram_reported":False},
                "samples":[{"prompt_index":0, "repeat":i+1, "warmup":False, "elapsed_ns":x, "output_tokens":4,
                            "done_reason":"stop"} for i,x in enumerate(times)],
            }

        left, right = report("a", [10, 20, 30, 100000], 2048), report("b", [13, 23, 33], 2048)
        row = compare_runs(left,right)["prompts"][0]["metrics"]["elapsed_ns"]
        self.assertEqual(row["left"]["median"], 25)
        self.assertEqual(row["paired_left"]["median"], 20)
        self.assertEqual(row["median_paired_delta_right_minus_left"], 3)
        right["runtime_observation"]["context_length"] = 4096
        revised = compare_runs(left,right)["prompts"][0]["metrics"]["elapsed_ns"]
        self.assertIsNone(revised["median_paired_delta_right_minus_left"])
