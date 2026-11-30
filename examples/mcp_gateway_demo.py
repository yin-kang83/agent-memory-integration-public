# -*- coding: utf-8 -*-
"""真实 MCP 后端演示：上游记忆 + 确定性优先。"""
from __future__ import annotations

import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from agent_memory_integration import McpStdioBackend, MemoryGateway  # noqa: E402
import os

NODE = Path(os.environ.get("NODE_BIN", "node.exe"))
SERVER = Path(os.environ.get("MCP_SERVER_MJS", "mcp-server.mjs"))


def main() -> None:
    if not (NODE.exists() and SERVER.exists()):
        print("SKIP: node/server missing")
        return
    backend = McpStdioBackend(str(NODE), str(SERVER),
                              tempfile.mkdtemp(prefix="mcp-gateway-"), timeout=8)
    try:
        gw = MemoryGateway(backend)
        print("write:", gw.remember("demo", "experience", "长投处置先核对比例"))
        hints = []
        for _ in range(10):
            result = gw.recall("demo", "长投")
            hints = result.hints
            if hints:
                break
            time.sleep(0.2)
        print(gw.render_hints(result))
        print("reconcile:", gw.reconcile("记忆说 999", 400))
        print("stats:", gw.stats("demo"))
    finally:
        backend.close()


if __name__ == "__main__":
    main()
