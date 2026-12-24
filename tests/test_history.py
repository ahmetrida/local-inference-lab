import sqlite3
from contextlib import closing
import tempfile
import unittest
from pathlib import Path
from threading import Event
from unittest.mock import patch

from localinferencelab.core import run
from localinferencelab.history import History
from localinferencelab.metrics import phase_rate, summarize
from localinferencelab.presets import PRESETS

MODEL = {"models": [{"name": "local", "digest": "fixture"}]}
SAMPLE = {
    "prompt_tokens": 3, "prompt_eval_ns": 15_000_000,
    "output_tokens": 2, "generation_ns": 100_000_000, "elapsed_ns": 200_000_000,
}


class HistoryTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.path = Path(directory.name) / "history.sqlite3"
        self.store = History(self.path)

    def test_stale_recovery_preserves_trials_and_releases_lease(self):
        report = {"created_at": "2026-01-01T00:00:00+00:00", "model": "fixture"}
        with patch("localinferencelab.history.time.time", return_value=100):
            first = self.store.start(report)
            self.store.add_trial(first, 1, {"elapsed_ns": 2, "response": "private"})
            with self.assertRaisesRegex(RuntimeError, "Another experiment"):
                History(self.path).start(report)
        with patch("localinferencelab.history.time.time", return_value=200):
            reopened = History(self.path)
            second = reopened.start(report)
            recovered = reopened.get(first)
            self.assertNotEqual(first, second)
            self.assertEqual(recovered["status"], "interrupted")
            self.assertEqual(recovered["samples"], [{"elapsed_ns": 2}])
            with self.assertRaisesRegex(RuntimeError, "no longer owns"):
                self.store.add_trial(first, 2, {"elapsed_ns": 3})
            with self.assertRaisesRegex(ValueError, "still active"):
                reopened.delete(second)
            reopened.delete(first)
            with self.assertRaisesRegex(ValueError, "No experiment"):
                reopened.get(first)

    def test_future_schema_is_not_replaced(self):
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("PRAGMA user_version = 99")
        with self.assertRaisesRegex(RuntimeError, "Unsupported history schema"):
            History(self.path)
        with closing(sqlite3.connect(self.path)) as db, db:
            self.assertEqual(db.execute("PRAGMA user_version").fetchone()[0], 99)

    @patch("localinferencelab.core.available_ram_bytes", return_value=None)
    @patch("localinferencelab.core.generate")
    @patch("localinferencelab.core.request")
    def test_failed_trial_persists_without_retaining_opted_in_text(self, request, generate, _memory):
        request.side_effect = [MODEL, {"version": "fixture"}]
        generate.side_effect = [
            {**SAMPLE, "response": "private"}, {**SAMPLE, "response": "private"},
            RuntimeError("fixture stopped"),
        ]
        report = run("local", ["input"], "hash", 2, 8, history=self.store, include_output=True)
        self.assertEqual(report["status"], "failed")
        self.assertEqual(report["median_elapsed_seconds"], 0.2)
        self.assertEqual(report["failed_trials"], 1)
        self.assertIn("response", report["samples"][0])
        reopened = summarize(History(self.path).get(report["run_id"]))
        self.assertEqual(reopened["status"], "failed")
        self.assertEqual(reopened["median_elapsed_seconds"], 0.2)
        self.assertEqual(reopened["samples"][1]["generation_tokens_per_second"], 20)
        self.assertNotIn("private", str(reopened))

    @patch("localinferencelab.core.available_ram_bytes", return_value=None)
    @patch("localinferencelab.core.generate")
    @patch("localinferencelab.core.request")
    def test_model_change_withholds_summary(self, request, generate, _memory):
        request.side_effect = [MODEL, {"version": "fixture"}, {"models": [{"name": "local", "digest": "changed"}]}]
        generate.return_value = SAMPLE
        result = run("local", ["input"], "hash", 1, 8, history=self.store)
        self.assertEqual(result["status"], "failed")
        self.assertEqual(result["model_identity"], "changed")
        self.assertIsNone(result["median_elapsed_seconds"])
        self.assertEqual(len(result["samples"]), 2)

    def test_cancel_request_reaches_running_monitor(self):
        run_id = self.store.start({"created_at": "2026-01-01T00:00:00+00:00", "model": "fixture"})
        stop = Event()
        with patch("localinferencelab.history.HEARTBEAT_SECONDS", 0.01):
            with self.store.monitor(run_id, stop):
                History(self.path).cancel(run_id)
                self.assertTrue(stop.wait(2))
        status, _error = self.store.finish(run_id, "complete", None)
        self.assertEqual(status, "cancelled")

    def test_preset_fingerprint_and_missing_rate(self):
        prompts, digest = PRESETS["quick-check-v1"].workload()
        self.assertEqual(len(prompts), 3)
        self.assertEqual(digest, "c964692da6e3bc58fbc7dedc56c8cc41230cdaef27cb308ed0f07955c15e96d3")
        self.assertIsNone(phase_rate(5, 0))
