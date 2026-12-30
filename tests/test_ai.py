"""Bring-your-own-AI tests against a fake local server (no network, no real key)."""
import io
import json
import os
import tempfile
import threading
import unittest
from contextlib import redirect_stderr, redirect_stdout
from http.server import BaseHTTPRequestHandler, HTTPServer
from unittest import mock

from nlcmd import ai
from nlcmd.__main__ import main, suggest

REPLY = {"text": '{"command": "df -h", "explain": "shows free space on each disk", "fill": false}'}
SEEN = {}


class Fake(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def _json(self, obj, code=200):
        body = json.dumps(obj).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path.endswith("/models"):
            self._json({"data": [{"id": "text-embedding-3"}, {"id": "big-model"}, {"id": "gpt-4o-mini"}]})
        else:
            self._json({}, 404)

    def do_POST(self):
        n = int(self.headers.get("Content-Length", 0))
        SEEN["body"] = json.loads(self.rfile.read(n))
        SEEN["auth"] = self.headers.get("Authorization") or self.headers.get("x-api-key")
        if REPLY.get("code"):
            return self._json({"error": {"message": "bad key"}}, REPLY["code"])
        if self.path.endswith("/messages"):
            return self._json({"content": [{"type": "text", "text": REPLY["text"]}]})
        self._json({"choices": [{"message": {"content": REPLY["text"]}}]})


class TestAI(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.srv = HTTPServer(("127.0.0.1", 0), Fake)
        cls.url = f"http://127.0.0.1:{cls.srv.server_port}/v1"
        threading.Thread(target=cls.srv.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.srv.shutdown()

    def setUp(self):
        REPLY.update(text='{"command": "df -h", "explain": "shows free space on each disk", "fill": false}',
                     code=0)
        self.d = tempfile.mkdtemp()
        self.p = [mock.patch.object(ai, "CONFIG_DIR", self.d),
                  mock.patch.object(ai, "CONFIG", os.path.join(self.d, "ai.json")),
                  mock.patch.object(ai, "OFFLINE", False),
                  mock.patch.dict(os.environ, {}, clear=False)]
        for p in self.p:
            p.start()
        for k in ("NLCMD_AI_PROVIDER", "NLCMD_AI_KEY", "NLCMD_AI_MODEL", "NLCMD_AI_BASE_URL", "NLCMD_OFFLINE"):
            os.environ.pop(k, None)

    def tearDown(self):
        for p in self.p:
            p.stop()

    def connect(self, provider="custom", key="sk-test-123456789"):
        ai._save({"provider": provider, "base_url": self.url, "model": "gpt-4o-mini", "key": key})

    def test_no_key_means_offline(self):
        self.assertIsNone(ai.active())
        self.assertIn("No AI connected", ai.status())

    def test_ai_answers_everything(self):
        self.connect()
        level, command, reason, note, _ = suggest("how much disk space do i have")
        self.assertEqual(command, "df -h")
        self.assertIn("AI (custom", note)
        self.assertEqual(SEEN["auth"], "Bearer sk-test-123456789")
        sent = json.dumps(SEEN["body"])
        self.assertIn("how much disk space do i have", sent)
        self.assertNotIn(os.getcwd(), sent)            # no paths leave the machine

    def test_ai_output_still_safety_checked(self):
        self.connect()
        REPLY["text"] = '{"command": "rm -rf --no-preserve-root /", "explain": "x"}'
        self.assertEqual(suggest("clean everything")[0], "blocked")
        REPLY["text"] = '{"command": "sudo rm -rf ~/Downloads", "explain": "x"}'
        self.assertEqual(suggest("empty downloads")[0], "dangerous")

    def test_falls_back_offline_when_key_refused(self):
        self.connect()
        REPLY["code"] = 401
        level, command, reason, note, _ = suggest("install firefox")
        self.assertIn("apt install firefox", command)
        self.assertIn("AI unavailable", note)
        self.assertIn("refused", note)

    def test_offline_flag_skips_ai(self):
        self.connect()
        SEEN.clear()
        err, out = io.StringIO(), io.StringIO()
        with redirect_stderr(err), redirect_stdout(out):
            main(["--offline", "install", "firefox"])
        self.assertNotIn("body", SEEN)
        self.assertIn("apt install firefox", out.getvalue())

    def test_pause_and_resume(self):
        self.connect()
        ai.toggle(False)
        self.assertIsNone(ai.active())
        ai.toggle(True)
        self.assertIsNotNone(ai.active())

    def test_anthropic_format(self):
        self.connect("anthropic")
        self.assertEqual(suggest("free space")[1], "df -h")
        self.assertEqual(SEEN["auth"], "sk-test-123456789")
        self.assertIn("system", SEEN["body"])

    def test_parse_tolerates_fences_and_plain(self):
        self.assertEqual(ai.parse('```json\n{"command": "ls -la", "explain": "x"}\n```')[0], "ls -la")
        self.assertEqual(ai.parse("$ uptime")[0], "uptime")
        self.assertEqual(ai.parse('{"command": "", "explain": "not a shell task"}')[0], "")

    def test_pick_model_skips_embeddings(self):
        self.assertEqual(ai.pick_model(["text-embedding-3", "big-model", "gpt-4o-mini"]), "gpt-4o-mini")

    def test_config_is_private(self):
        self.connect()
        self.assertEqual(os.stat(ai.CONFIG).st_mode & 0o777, 0o600)
        self.assertNotIn("sk-test-123456789", ai.status())

    def test_key_commands_are_controls(self):
        err, out = io.StringIO(), io.StringIO()
        with redirect_stderr(err), redirect_stdout(out):
            main(["key"])
        self.assertTrue(out.getvalue().startswith("info"))
        self.assertIn("cmd key add", err.getvalue())


if __name__ == "__main__":
    unittest.main()
