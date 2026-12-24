"""Finder and download fixtures. These perform no network access."""

from importlib.util import find_spec
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Event
from time import monotonic, sleep
from unittest import TestCase, skipUnless
from unittest.mock import patch

from localinferencelab.catalogue import MODELS, recommendations, verify_manifest
from localinferencelab.hardware import GIB
from localinferencelab.ollama import RunCancelled


class CatalogueTests(TestCase):
    def test_fit_does_not_treat_missing_vram_as_a_gpu_failure(self):
        cpu = {"ram_available": 8 * GIB, "gpus": []}
        gpu = {"ram_available": 8 * GIB, "gpus": [{"free": 4 * GIB}]}
        unknown = {"ram_available": None, "gpus": []}
        self.assertEqual(recommendations("coding", cpu)[0]["fit"], "Try on CPU")
        self.assertEqual(recommendations("coding", gpu)[0]["fit"], "Likely fits")
        self.assertEqual(recommendations("coding", unknown)[0]["fit"], "Fit unknown")

    @patch("localinferencelab.catalogue.build_opener")
    def test_changed_registry_variant_requires_review(self, connection):
        response = connection.return_value.open.return_value.__enter__.return_value
        response.status, response.read.return_value = 200, b"changed manifest"
        with self.assertRaisesRegex(RuntimeError, "changed since catalogue review"):
            verify_manifest(MODELS["smollm2:135m"])


@skipUnless(find_spec("flask"), "Install the web extra")
class WorkspaceFinderTests(TestCase):
    origin = "http://127.0.0.1:8765"

    def setup_workspace(self):
        from localinferencelab.workspace import create_app

        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        database = Path(directory.name) / "history.sqlite3"
        client = create_app(database).test_client()
        return database, client

    def _await_state(self, client, location, desired):
        deadline = monotonic() + 4
        while monotonic() < deadline:
            result = client.get(location + "/status", base_url=self.origin).json
            if result["state"] == desired:
                return result
            sleep(.02)
        self.fail("Download did not reach " + desired)

    @patch("localinferencelab.workspace.models", return_value=[])
    @patch("localinferencelab.workspace.downloads.model_disk_free", return_value=20 * GIB)
    @patch("localinferencelab.workspace.downloads.verify_manifest")
    @patch("localinferencelab.workspace.downloads.pull_model")
    def test_finder_is_offline_until_confirmed_and_can_stop_waiting(self, pull, verify, _disk, _models):
        from localinferencelab.workspace import create_app

        def outcome(_tag, *, cancel, progress, **_kw):
            progress("Downloading Layers", 12345)
            if cancel.wait(3):
                raise RunCancelled("cancelled")
            raise RuntimeError("Fixture never received cancellation")

        pull.side_effect = outcome
        database, client = self.setup_workspace()
        self.assertIn(b"Guided Setup", client.get("/setup", base_url=self.origin).data)
        self.assertIn(b"SmolLM2 135M", client.get("/finder", base_url=self.origin).data)
        verify.assert_not_called()
        with client.session_transaction(base_url=self.origin) as session:
            token = session["csrf"]
        header = {"Origin": self.origin}
        self.assertEqual(client.post("/downloads", base_url=self.origin, headers=header,
                                    data={"model": "smollm2:135m", "csrf": token}).status_code, 400)
        verified_post = client.post("/downloads", base_url=self.origin, headers=header,
                                    data={"model": "smollm2:135m", "csrf": token, "confirm": "yes"})
        self.assertEqual(verified_post.status_code, 303)
        self._await_state(client, verified_post.location, "running")
        blocked = client.post("/lab", base_url=self.origin, headers=header,
                              data={"csrf": token, "model": "fixture", "preset": "quick-check-v1"})
        self.assertEqual(blocked.status_code, 422)
        self.assertIn(b"Wait for the model download", blocked.data)
        client.post(verified_post.location + "/cancel", base_url=self.origin, headers=header, data={"csrf": token})
        self._await_state(client, verified_post.location, "stopped")
        recovered = create_app(database).test_client().get(verified_post.location, base_url=self.origin)
        self.assertIn(b"Ollama may continue briefly", recovered.data)
        verify.assert_called_once_with(MODELS["smollm2:135m"])
