"""HTTP contract tests for the resume endpoint without SMTP or network access."""
import base64
import http.client
import json
import sys
import threading
import unittest
from pathlib import Path
from http.server import ThreadingHTTPServer

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from lib.reachout_backend import Handler  # noqa: E402


class ServerResumeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.httpd = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        cls.thread = threading.Thread(target=cls.httpd.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.httpd.shutdown()
        cls.thread.join(timeout=2)

    def post(self, payload):
        conn = http.client.HTTPConnection("127.0.0.1", self.httpd.server_port, timeout=5)
        conn.request("POST", "/api/parse-resume", json.dumps(payload), {"Content-Type": "application/json"})
        response = conn.getresponse()
        body = json.loads(response.read())
        conn.close()
        return response.status, body

    def test_txt_upload_returns_profile(self):
        raw = b"Aarav Sharma\naarav@example.com\nSkills\nPython, React"
        status, body = self.post({"filename": "resume.txt", "mime": "text/plain", "content": base64.b64encode(raw).decode()})
        self.assertEqual(status, 200)
        self.assertEqual(body["profile"]["email"], "aarav@example.com")

    def test_extension_mime_mismatch_is_rejected(self):
        status, body = self.post({"filename": "resume.pdf", "mime": "text/plain", "content": base64.b64encode(b"hello").decode()})
        self.assertEqual(status, 400)
        self.assertIn("MIME", body["error"])


if __name__ == "__main__":
    unittest.main()
