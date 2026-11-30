# -*- coding: utf-8 -*-
"""HttpMemoryBackend 契约测试：本地 mock server，不访问外网。"""
import json
import sys
import threading
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from agent_memory_integration import HttpMemoryBackend  # noqa: E402


class Handler(BaseHTTPRequestHandler):
    records = []

    def log_message(self, *args):
        pass

    def do_POST(self):
        n = int(self.headers.get("Content-Length", "0"))
        body = json.loads(self.rfile.read(n).decode("utf-8") or "{}")
        if self.path == "/remember":
            Handler.records.append(body)
            data = {"ok": True}
        elif self.path == "/recall":
            items = [r for r in Handler.records
                     if r.get("namespace") == body.get("namespace")]
            data = {"ok": True, "items": items}
        elif self.path == "/forget":
            Handler.records = [r for r in Handler.records
                               if r.get("id") != body.get("id")]
            data = {"ok": True}
        else:
            self.send_response(404)
            self.end_headers()
            return
        raw = json.dumps(data).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)


class HttpBackendTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = HTTPServer(("127.0.0.1", 0), Handler)
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        cls.base = f"http://127.0.0.1:{cls.server.server_port}"

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()

    def setUp(self):
        Handler.records = []

    def test_remember_and_recall(self):
        from agent_memory_integration import MemoryGateway

        gw = MemoryGateway(HttpMemoryBackend(self.base, timeout=2))
        w = gw.remember("p", "experience", "长投处置先看比例")
        self.assertTrue(w.ok, w.reason)
        r = gw.recall("p", "长投")
        self.assertFalse(r.degraded)
        self.assertEqual(len(r.hints), 1)
        self.assertEqual(r.hints[0].trust, "untrusted")

    def test_http_failure_degrades(self):
        from agent_memory_integration import MemoryGateway

        gw = MemoryGateway(HttpMemoryBackend("http://127.0.0.1:1", timeout=0.3))
        w = gw.remember("p", "experience", "正常经验")
        self.assertTrue(w.degraded)
        r = gw.recall("p", "经验")
        self.assertTrue(r.degraded)
        self.assertEqual(r.hints, [])


if __name__ == "__main__":
    unittest.main()
