import unittest
from copy import deepcopy

from localinferencelab.comparison import compare_runs


def run_fixture(run_id: str) -> dict:
    return {
        "run_id": run_id,
        "model": "fixture-" + run_id,
        "model_digest": run_id,
        "model_identity": "matched_at_start_and_end",
        "status": "complete",
        "prompt_sha256": "fixture",
        "prompt_count": 1,
        "engine": "ollama",
        "engine_version": "fixture",
        "protocol_version": "ollama-stream-v1",
        "platform": "fixture",
        "hardware": {"logical_cpus": 3},
        "generation_options": {"num_ctx": 2048},
        "samples": [
            {
                "prompt_index": 0, "repeat": repeat, "warmup": repeat == 0,
                "elapsed_ns": 100 * (repeat + 1), "first_output_ns": 10,
                "first_output_kind": "answer", "first_answer_ns": 10,
                "prompt_tokens": 8, "output_tokens": 12, "done_reason": "stop",
                "generation_tokens_per_second": 25,
            }
            for repeat in range(4)
        ],
    }


class ComparisonTests(unittest.TestCase):
    def test_pairs_repeats_excludes_warmups_and_reports_right_minus_left(self):
        first, second = run_fixture("a"), run_fixture("b")
        second["samples"].reverse()
        second["samples"][0]["elapsed_ns"] += 400
        second["samples"][1]["elapsed_ns"] += 20
        second["samples"][2]["elapsed_ns"] += 40
        second["samples"][3]["elapsed_ns"] = 1
        result = compare_runs(first, second)
        self.assertEqual(result["delta_blockers"], [])
        metric = result["prompts"][0]["metrics"]["elapsed_ns"]
        self.assertEqual(metric["paired_measurements"], 3)
        self.assertEqual(metric["median_paired_delta_right_minus_left"], 40)
        self.assertEqual(metric["left"], {"count": 3, "median": 300, "range": [200, 400]})

    def test_settings_difference_blocks_delta_but_keeps_observations(self):
        first, second = run_fixture("a"), run_fixture("b")
        second["generation_options"]["num_ctx"] = 4096
        result = compare_runs(first, second)
        self.assertIn("generation_options", [item["field"] for item in result["condition_differences"]])
        self.assertTrue(result["delta_blockers"])
        metric = result["prompts"][0]["metrics"]["elapsed_ns"]
        self.assertIsNone(metric["median_paired_delta_right_minus_left"])
        self.assertEqual(metric["paired_measurements"], 3)
        self.assertEqual(metric["left"]["median"], 300)

    def test_unmatched_workload_does_not_pair_by_index(self):
        first, second = run_fixture("a"), run_fixture("b")
        second["prompt_sha256"] = "different"
        result = compare_runs(first, second)
        self.assertEqual(result["prompts"], [])
        self.assertIn("Prompt fingerprints or counts do not match", result["delta_blockers"])

    def test_metric_mismatch_withholds_only_affected_deltas(self):
        first, second = run_fixture("a"), run_fixture("b")
        second["samples"][1].update(output_tokens=42, first_output_kind="thinking")
        result = compare_runs(first, second)["prompts"][0]["metrics"]
        self.assertIsNone(result["elapsed_ns"]["median_paired_delta_right_minus_left"])
        self.assertIsNone(result["first_output_ns"]["median_paired_delta_right_minus_left"])
        self.assertEqual(result["first_answer_ns"]["median_paired_delta_right_minus_left"], 0)

    def test_failed_trial_not_paired(self):
        first, second = run_fixture("a"), run_fixture("b")
        second["samples"][2]["status"] = "failed"
        result = compare_runs(first, second)["prompts"][0]
        self.assertEqual(result["paired_trials"], 2)
        self.assertEqual(result["unpaired_trials"], {"left": 1, "right": 0})
        self.assertIsNone(result["metrics"]["elapsed_ns"]["median_paired_delta_right_minus_left"])

    def test_unverified_identity_blocks_deltas(self):
        first = run_fixture("a")
        second = deepcopy(first)
        second.update(run_id="b", model_identity="changed")
        result = compare_runs(first, second)
        self.assertIn("Model identity was not matched at both checks", result["delta_blockers"])
