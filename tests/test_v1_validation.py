"""Regression cases for scoring, reported runtime conditions, and private exports."""

import csv
import json
import unittest
from io import StringIO
from unittest.mock import patch

from localinferencelab.catalogue import MODELS
from localinferencelab.comparison import compare_runs
from localinferencelab.core import run
from localinferencelab.ollama import runtime_observation
from localinferencelab.presets import PRESETS, exact_result
from localinferencelab.reports import shareable_comparison, shareable_report, write_report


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
    def test_only_reviewed_tag_and_digest_pair_is_public(self):
        model = MODELS["qwen2.5:0.5b"]
        private_digest = "0" * 64
        original = {"model": model.tag, "model_digest": private_digest, "samples": [],
                    "future_metadata": {"path": "local fixture"}}
        public = shareable_report(original)
        self.assertEqual(public["model"], "Custom local model")
        self.assertNotIn(private_digest, str(public))
        self.assertNotIn("future_metadata", public)

        reviewed = {**original, "model_digest": "sha256:" + model.manifest}
        public = shareable_report(reviewed)
        self.assertEqual(public["model"], model.tag)
        self.assertEqual(public["model_digest"], reviewed["model_digest"])
        self.assertNotIn("model_digest", shareable_report({**reviewed, "model_identity": "changed"}))

        comparison = shareable_comparison({
            "left": original, "right": reviewed,
            "condition_differences": [{"field": "model_digest", "left": private_digest, "right": model.manifest},
                                      {"field": "future_metadata", "left": "local fixture", "right": None}],
        })
        self.assertNotIn(private_digest, str(comparison))
        self.assertNotIn("local fixture", str(comparison))
        self.assertTrue(comparison["condition_differences"][0]["details_redacted"])

    def test_legacy_record_exports_keep_units_columns_and_explicit_answer_opt_in(self):
        report = {"schema_version": 1, "model": "legacy", "limits": [], "median_elapsed_seconds": 0.001,
                  "samples": [{"prompt_index": 0, "repeat": 1, "warmup": False, "elapsed_ns": 1000000,
                               "response": "opted-in answer", "future_metadata": "local fixture"}]}
        exports = {}
        for kind in ("json", "csv", "html"):
            output = StringIO()
            write_report(shareable_report(report), output, kind)
            exports[kind] = output.getvalue()
            self.assertNotIn("local fixture", exports[kind])
            self.assertNotIn("opted-in answer", exports[kind])
        self.assertEqual(json.loads(exports["json"])["schema_version"], 1)
        columns = list(csv.reader(StringIO(exports["csv"])))
        self.assertEqual(columns[0][:7],
                         ["prompt_index", "repeat", "warmup", "elapsed_ns", "prompt_tokens", "output_tokens", "load_ns"])
        self.assertEqual(columns[1][3], "1000000")
        self.assertIn("0.001 s", exports["html"])
        self.assertEqual(shareable_report({**report, "includes_output_text": True})["samples"][0]["response"],
                         "opted-in answer")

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
