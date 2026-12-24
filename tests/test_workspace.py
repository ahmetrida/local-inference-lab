"""Functional checks for the optional browser workspace."""

from importlib.util import find_spec
import json
from pathlib import Path
import tempfile
from threading import Event
import time
import unittest
from unittest.mock import patch
from localinferencelab.ollama import RunCancelled

from localinferencelab.history import History

WEB_AVAILABLE = find_spec("flask") is not None


@unittest.skipUnless(WEB_AVAILABLE, "Install the web extra to test the browser workspace")
class WorkspaceTests(unittest.TestCase):
    origin = "http://127.0.0.1:8765"

    def setUp(self):
        from localinferencelab.workspace import create_app

        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.database = Path(directory.name) / "history.sqlite3"
        self.app = create_app(self.database)
        self.client = self.app.test_client()

    def _request(self, path, method="GET", **kwargs):
        return self.client.open(path, method=method, base_url=self.origin, **kwargs)

    def _token(self):
        self._request("/lab")
        with self.client.session_transaction(base_url=self.origin) as browser:
            return browser["csrf"]

    def _saved_experiment(self, model="fixture", *, note="fixture note"):
        store = History(self.database)
        identifier = store.start({
            "created_at": "2026-01-01T00:00:00+00:00", "model": model, "engine": "ollama",
            "engine_version": "fixture", "protocol_version": "ollama-stream-v1", "prompt_sha256": "fixture",
            "platform": "fixture", "hardware": {"logical_cpus": 2}, "generation_options": {},
            "preset": "quick-check-v1", "prompt_count": 1, "repeats": 3,
            "model_identity": "matched_at_start_and_end", "limits": [note],
        })
        for repeat in range(1, 4):
            store.add_trial(identifier, repeat, {
                "warmup": False, "repeat": repeat, "prompt_index": 0, "status": "complete",
                "elapsed_ns": 100 + repeat, "output_tokens": 4, "done_reason": "stop",
            })
        store.finish(identifier, "complete", None)
        return identifier

    @patch("localinferencelab.workspace.models", return_value=["fixture"])
    def test_routes_exports_and_run_navigation(self, _models):
        first = self._saved_experiment("fixture-a", note="<malicious-test>")
        second = self._saved_experiment("fixture-b")
        for path in ("/", "/finder", "/lab", "/history", "/settings", f"/history/{first}",
                     f"/compare?left={first}&right={second}"):
            result = self._request(path)
            self.assertEqual(result.status_code, 200, path)
            self.assertIn("frame-ancestors 'none'", result.headers["Content-Security-Policy"])
        page = self._request(f"/history/{first}")
        self.assertIn(b"&lt;malicious-test&gt;", page.data)
        self.assertNotIn(b"<malicious-test>", page.data)
        self.assertNotIn(b">Run Detail</a>", page.data)
        for kind in ("json", "csv", "html"):
            result = self._request(f"/history/{first}/export/{kind}")
            self.assertEqual(result.status_code, 200)
            self.assertIn("attachment", result.headers["Content-Disposition"])
        self.assertEqual(json.loads(self._request(f"/history/{first}/export/json").data)["run_id"], first)

    @patch("localinferencelab.workspace.models", return_value=["fixture"])
    def test_local_origin_token_and_explicit_confirmation(self, _models):
        run_id = self._saved_experiment()
        path = f"/history/{run_id}/delete"
        token = self._token()
        self.assertEqual(self.client.get("/", base_url="http://localhost:8765").status_code, 400)
        self.assertEqual(self._request(path, "POST", data={"csrf": token, "confirm": "yes"}).status_code, 403)
        self.assertEqual(self._request(path, "POST", data={"csrf": "wrong"}, headers={"Origin": self.origin}).status_code, 403)
        self.assertEqual(self._request(path, "POST", data={"csrf": token}, headers={"Origin": self.origin}).status_code, 400)
        self.assertEqual(self._request(f"/history/{run_id}").status_code, 200)
        response = self._request(path, "POST", data={"csrf": token, "confirm": "yes"}, headers={"Origin": self.origin})
        self.assertEqual(response.status_code, 303)
        self.assertEqual(self._request(f"/history/{run_id}").status_code, 404)

    @patch("localinferencelab.workspace.models", return_value=["fixture"])
    @patch("localinferencelab.workspace.jobs.run")
    def test_post_starts_worker_and_shows_saved_result(self, run, _models):
        def complete(**kwargs):
            kwargs["history"].finish(kwargs["reserved_run_id"], "complete", None)

        run.side_effect = complete
        token = self._token()
        response = self._request(
            "/lab", "POST", data={"csrf": token, "model": "fixture", "preset": "quick-check-v1", "repeats": "2"},
            headers={"Origin": self.origin},
        )
        self.assertEqual(response.status_code, 303)
        for _ in range(40):
            page = self._request(response.location)
            if page.status_code == 303:
                break
            time.sleep(.025)
        self.assertEqual(page.location, "/history/" + response.location.rsplit("/",1)[1])
        self.assertEqual(run.call_args.kwargs["repeats"], 2)


    @patch("localinferencelab.workspace.models", return_value=["fixture"])
    @patch("localinferencelab.workspace.jobs.run")
    def test_active_job_page_exposes_its_poll_url_and_trial_count(self, run, _models):
        release = Event()
        entered = Event()
        self.addCleanup(release.set)

        def hold(**_kwargs):
            entered.set()
            release.wait(2)

        run.side_effect = hold
        token = self._token()
        post = self._request(
            "/lab", "POST", data={"csrf": token, "model": "fixture", "preset": "quick-check-v1"},
            headers={"Origin": self.origin},
        )
        self.assertTrue(entered.wait(2))
        page = self._request(post.location)
        self.assertIn(f'data-job-url="{post.location}/status"'.encode(), page.data)
        self.assertIn(b"0 of 12 trials saved.", page.data)
        self.assertEqual(self._request(post.location + "/status").json["total"], 12)
        release.set()


    def _submit(self):
        token = self._token()
        return self._request("/lab", "POST", data={"csrf": token, "model": "fixture", "preset": "quick-check-v1"},
                             headers={"Origin": self.origin})

    def _await_report(self, location):
        deadline = time.monotonic() + 4
        while time.monotonic() < deadline:
            response = self._request(location)
            if response.status_code == 303:
                return response.location
            time.sleep(.02)
        self.fail("Run did not reach a terminal state")

    @patch("localinferencelab.workspace.models", return_value=["fixture"])
    @patch("localinferencelab.core.available_ram_bytes", return_value=None)
    @patch("localinferencelab.core.request")
    @patch("localinferencelab.core.generate")
    def test_cancellation_and_ollama_loss_keep_partial_trials_after_restart(self, generate, probe, _ram, _models):
        from localinferencelab.workspace import create_app
        for cancel in (True, False):
            waiting, disconnect = Event(), Event()
            self.addCleanup(disconnect.set)
            probe.side_effect = [{"models": [{"name":"fixture"}]}, {"version":"fixture"}]
            sample = {"elapsed_ns": 10, "prompt_tokens": 1, "prompt_eval_ns": 2, "output_tokens": 1, "generation_ns": 5}

            def inference(_, *, cancel: Event, **kwargs):
                if generate.call_count == 1:
                    return sample
                waiting.set()
                if disconnect.wait(0.05):
                    raise RuntimeError("Connection to local Ollama was lost. Start or restart Ollama.")
                if cancel.wait(0.05):
                    raise RunCancelled("Experiment cancelled")
                if not disconnect.wait(0.5) and cancel.wait(2):
                    raise RunCancelled("Experiment cancelled")
                raise RuntimeError("Connection to local Ollama was lost. Start or restart Ollama.")

            generate.reset_mock()
            generate.side_effect = inference
            post = self._submit()
            self.assertEqual(post.status_code, 303)
            self.assertTrue(waiting.wait(2))
            self.assertEqual(self._request(post.location + "/status").json["saved"], 1)
            self._request("/settings")
            if cancel:
                response = self._request(post.location + "/cancel", "POST", data={"csrf": self._token()},
                                         headers={"Origin": self.origin})
                self.assertEqual(response.status_code, 303)
            else:
                disconnect.set()
            report_url = self._await_report(post.location)
            self.client = create_app(self.database).test_client()
            self.assertEqual(self._request(post.location).location, report_url)
            saved = self._request(report_url + "/export/json").json
            self.assertEqual(saved["status"], "cancelled" if cancel else "failed")
            self.assertTrue(saved["samples"][0]["warmup"])
            self.assertEqual(len(saved["samples"]), 2)
            if not cancel:
                self.assertIn(b"Start or restart Ollama", self._request(report_url).data)

    def test_expired_job_url_reopens_interrupted_history(self):
        from localinferencelab.workspace import create_app
        store = History(self.database)
        with patch("localinferencelab.history.time.time", return_value=0):
            key = store.start({"created_at":"fixture", "model":"fixture", "prompt_count":1, "repeats":3, "limits":[]})
            store.add_trial(key, 1, {"prompt_index":0, "repeat":0, "warmup":True, "status":"complete"})
        self.client = create_app(self.database).test_client()
        page = self._request("/jobs/" + key)
        self.assertEqual(page.location, "/history/" + key)
        self.assertIn(b"stopped reporting progress", self._request(page.location).data)

    @patch("localinferencelab.workspace.models", side_effect=RuntimeError("Ollama unavailable"))
    @patch("localinferencelab.core.request", side_effect=RuntimeError("Connection to local Ollama was lost."))
    def test_disconnection_at_start_is_saved(self, *_mocks):
        from localinferencelab.workspace import create_app
        post = self._submit()
        report_url = self._await_report(post.location)
        self.client = create_app(self.database).test_client()
        self.assertIn(b"Connection to local Ollama was lost", self._request(report_url).data)
        self.assertIn(b"Failed", self._request("/history").data)
