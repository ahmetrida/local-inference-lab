import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from localinferencelab.core import load_prompts, run, save_report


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

    @patch("localinferencelab.core.request")
    def test_warmup_and_html_escape(self, mock_request):
        mock_request.side_effect = [
            {"models": [{"name": "safe"}]},
            {"response": "<script>alert(1)</script>", "eval_count": 4},
            {"response": "ok", "eval_count": 4},
        ]
        report = run("safe", ["hi"], "hash", 1, 8)
        self.assertTrue(report["samples"][0]["warmup"])
        self.assertFalse(report["samples"][1]["warmup"])
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "report.html"
            report["model"] = "<script>bad</script>"
            save_report(report, path, "html")
            self.assertNotIn("<script>", path.read_text())


if __name__ == "__main__":
    unittest.main()
