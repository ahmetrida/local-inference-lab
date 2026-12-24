import json
import os
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from unittest.mock import patch

from localinferencelab import ollama


class OllamaHandler(BaseHTTPRequestHandler):
    def log_message(self, *_):
        pass

    def do_GET(self):
        if self.server.redirect:
            self.send_response(302)
            self.send_header("Location", "/follow")
            self.end_headers()
            return
        if self.server.slow_response:
            self.send_response(200)
            self.send_header("Content-Length", "4096")
            self.end_headers()
            for _ in range(40):
                if self.server.release_response.wait(0.05):
                    break
                try:
                    self.wfile.write(b" ")
                except OSError:
                    break
            return
        content = json.dumps({"models": []}).encode()
        self.send_response(200)
        self.send_header("Content-Length", str(len(content)))
        self.end_headers()
        self.wfile.write(content)


class TransportTests(unittest.TestCase):
    def setUp(self):
        server = ThreadingHTTPServer(("127.0.0.1", 0), OllamaHandler)
        server.redirect = False
        server.slow_response = False
        server.release_response = threading.Event()
        self.server = server
        thread = threading.Thread(target=server.serve_forever, kwargs={"poll_interval": 0.01}, daemon=True)
        thread.start()
        self.addCleanup(server.server_close)
        self.addCleanup(thread.join)
        self.addCleanup(server.shutdown)
        self.addCleanup(server.release_response.set)
        self.enterContext(patch.object(ollama, "OLLAMA_PORT", server.server_port))

    def test_environment_proxy_is_ignored(self):
        with patch.dict(os.environ, {"HTTP_PROXY": "http://127.0.0.1:1", "http_proxy": "http://127.0.0.1:1", "NO_PROXY": "", "no_proxy": ""}):
            self.assertEqual(ollama.request("/api/tags"), {"models": []})

    def test_redirect_is_not_followed(self):
        self.server.redirect = True
        with self.assertRaisesRegex(RuntimeError, "HTTP 302"):
            ollama.request("/api/tags")

    def test_oversized_response_is_refused(self):
        with patch.object(ollama, "MAX_METADATA_BYTES", 4):
            with self.assertRaisesRegex(RuntimeError, "exceeds size limit"):
                ollama.request("/api/tags")

    def test_slow_progress_cannot_extend_the_request_deadline(self):
        self.server.slow_response = True
        with self.assertRaisesRegex(RuntimeError, "timed out"):
            ollama.request("/api/tags", timeout=0.5)
