# -*- coding: utf-8 -*-
"""McpStdioBackend 真实联调；依赖本机 Node 与已解压的上游包，缺失则跳过。"""
import os
import sys
import tempfile
import time
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from agent_memory_integration import McpStdioBackend, MemoryGateway  # noqa: E402

NODE = Path(os.environ.get(
    "NEBULA_NODE",
    os.environ.get("NODE_BIN", "node.exe")))
SERVER = Path(os.environ.get(
    "NEBULA_MCP_SERVER",
    os.environ.get("MCP_SERVER_MJS", "mcp-server.mjs")))


@unittest.skipUnless(NODE.exists() and SERVER.exists(),
                     "本机缺少 Node 或上游 MCP 包")
class McpBackendTest(unittest.TestCase):
    def test_real_remember_recall(self):
        data_dir = tempfile.mkdtemp(prefix="mcp-test-")
        backend = McpStdioBackend(str(NODE), str(SERVER), data_dir, timeout=8)
        try:
            gw = MemoryGateway(backend)
            w = gw.remember("mcp_test", "experience", "长投处置先核对比例")
            self.assertTrue(w.ok, w.reason)
            hints = []
            for _ in range(10):
                r = gw.recall("mcp_test", "长投")
                hints = r.hints
                if hints:
                    break
                time.sleep(0.2)
            self.assertTrue(hints, "召回为空")
            self.assertEqual(hints[0].trust, "untrusted")
            self.assertEqual(hints[0].authority, "auxiliary")
        finally:
            backend.close()


if __name__ == "__main__":
    unittest.main()
