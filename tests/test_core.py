import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from localinferencelab.core import load_prompts, run
from localinferencelab.ollama import generation_sample, installed_models
from localinferencelab.preflight import MAX_PROMPT_FILE_BYTES, check_export_space
from localinferencelab.reports import save_report


class CoreTests(unittest.TestCase):
    def test_prompt_validation_and_hash(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "prompts.json"
            path.write_text('["hello"]', encoding="utf-8")
            prompts, digest = load_prompts(path)
            self.assertEqual(prompts, ["hello"])
            self.assertEqual(len(digest), 64)
            path.write_text('[""]', encoding="utf-8")
            with self.assertRaises(ValueError):
                load_prompts(path)

    def test_prompt_over_limit_reads_only_up_to_the_limit(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "prompts.json"
            with path.open("wb") as file:
                file.truncate(MAX_PROMPT_FILE_BYTES + 1)
            with self.assertRaisesRegex(ValueError, "exceeds 1 MiB"):
                load_prompts(path)
            with self.assertRaisesRegex(ValueError, "regular file"):
                load_prompts(Path(folder))

    @patch("localinferencelab.core.available_ram_bytes", return_value=None)
    @patch("localinferencelab.core.generate")
    @patch("localinferencelab.core.request")
    def test_warmup_excluded_and_output_omitted_by_default(self, mock_request, generate, _memory):
        model_list = {"models": [{"name": "safe", "digest": "fixture-digest"}]}
        mock_request.side_effect = [model_list, {"version": "fixture-version"}, model_list]
        sample = {"prompt_tokens": 2, "prompt_eval_ns": 2, "output_tokens": 4, "generation_ns": 4}
        generate.side_effect = [{**sample, "elapsed_ns": 999}, {**sample, "elapsed_ns": 100}]
        report = run("safe", ["hi"], "hash", 1, 8)
        self.assertTrue(report["samples"][0]["warmup"])
        self.assertFalse(report["samples"][1]["warmup"])
        self.assertEqual(report["median_elapsed_seconds"], 100 / 1e9)
        self.assertEqual(report["model_identity"], "matched_at_start_and_end")
        self.assertEqual(report["model_digest"], "fixture-digest")
        self.assertEqual(report["engine_version"], "fixture-version")
        self.assertFalse(generate.call_args.kwargs["include_output"])
        self.assertNotIn("response", report["samples"][1])

    @patch("localinferencelab.core.request")
    def test_low_ram_and_invalid_timeout_stop_before_requests(self, mock_request):
        with patch("localinferencelab.core.available_ram_bytes", return_value=0):
            with self.assertRaisesRegex(ValueError, "Available system RAM"):
                run("safe", ["hi"], "hash", 1, 8)
        with self.assertRaisesRegex(ValueError, "Timeout"):
            run("safe", ["hi"], "hash", 1, 8, request_timeout=float("nan"))
        mock_request.assert_not_called()

    @patch("localinferencelab.core.available_ram_bytes", return_value=None)
    @patch("localinferencelab.core.request", return_value={"models": [{"name": "safe"}]})
    def test_experiment_budget_stops_before_next_request(self, mock_request, _memory):
        with patch("localinferencelab.core.time.monotonic", side_effect=[0, 0, 2]):
            with self.assertRaisesRegex(RuntimeError, "Experiment reached its time limit"):
                run("safe", ["hi"], "hash", 1, 8, run_timeout=1)
        self.assertEqual(mock_request.call_count, 1)

    def test_disk_preflight(self):
        with patch("localinferencelab.preflight.shutil.disk_usage") as disk_usage:
            disk_usage.return_value.free = 10
            with self.assertRaisesRegex(ValueError, "insufficient free disk"):
                check_export_space(Path("report.json"), 2, include_output=False)

    def test_remote_entries_are_not_runnable_models(self):
        models = installed_models({"models": [
            {"name": "local:latest"},
            {"name": "remote:latest", "remote_model": "upstream"},
            {"name": "remote-host:latest", "remote_host": "example.invalid"},
            {"name": "remote:cloud"},
        ]})
        self.assertEqual(list(models), ["local:latest"])

    def test_generation_schema_and_opt_in_text(self):
        sample = generation_sample({"response": "private", "done": True}, include_output=True)
        self.assertEqual(sample["response"], "private")
        self.assertIsNone(sample["output_tokens"])
        for response in ({"response": "partial"}, {"response": "ok", "done": True, "eval_count": "4"}):
            with self.assertRaises(RuntimeError):
                generation_sample(response, include_output=False)


class ReportTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.report = {
            "model": "<b>test</b>", "median_elapsed_seconds": 0.5, "limits": ["<limit>"],
            "samples": [{"done_reason": "  =1+1", "response": "private"}],
        }

    def test_html_and_csv_treat_content_as_data(self):
        html_path = self.root / "report.html"
        save_report(self.report, html_path, "html")
        html = html_path.read_text(encoding="utf-8")
        self.assertIn("&lt;b&gt;test&lt;/b&gt;", html)
        self.assertIn("Content-Security-Policy", html)
        self.assertNotIn("private", html)
        csv_path = self.root / "report.csv"
        save_report(self.report, csv_path, "csv")
        csv_text = csv_path.read_text(encoding="utf-8")
        self.assertIn("'  =1+1", csv_text)
        self.assertNotIn("private", csv_text)

    def test_existing_reports_require_overwrite_and_survive_write_errors(self):
        path = self.root / "report.json"
        path.write_text("original", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "already exists"):
            save_report(self.report, path, "json")
        with self.assertRaises(TypeError):
            save_report({"bad": object()}, path, "json", overwrite=True)
        self.assertEqual(path.read_text(encoding="utf-8"), "original")
        self.assertEqual(list(self.root.iterdir()), [path])
        save_report(self.report, path, "json", overwrite=True)
        self.assertEqual(json.loads(path.read_text(encoding="utf-8")), self.report)

    def test_racing_destination_is_not_replaced(self):
        path = self.root / "report.json"

        def finish_other_report(_report, file, **_kwargs):
            file.write("{}")
            path.write_text("other report", encoding="utf-8")

        with patch("localinferencelab.reports.json.dump", side_effect=finish_other_report):
            with self.assertRaises(ValueError):
                save_report(self.report, path, "json")
        self.assertEqual(path.read_text(encoding="utf-8"), "other report")
        self.assertEqual(list(self.root.iterdir()), [path])

    def test_overwrite_cannot_replace_prompt_file(self):
        path = self.root / "prompts.json"
        path.write_text('["keep me"]', encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "aliases the prompt file"):
            save_report(self.report, path, "json", overwrite=True, input_path=path)
        self.assertEqual(path.read_text(encoding="utf-8"), '["keep me"]')
