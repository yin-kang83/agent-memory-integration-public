# -*- coding: utf-8 -*-
"""上游 MCP Server 真实冒烟：stdio JSON-RPC，读写临时库。"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

NODE = Path(os.environ.get("NODE_BIN", "node.exe"))
PKG = Path(os.environ.get("MCP_PKG_DIR", "package"))
SERVER = PKG / "mcp-server.mjs"


def msg(obj: dict) -> str:
    return json.dumps(obj, ensure_ascii=False) + "\n"


def main() -> int:
    if not NODE.exists() or not SERVER.exists():
        print("SKIP: node or server not found")
        return 0
    data_dir = Path(tempfile.mkdtemp(prefix="nebula-smoke-"))
    env = dict(os.environ)
    env["NEBULA_DATA_DIR"] = str(data_dir)
    payload = "".join([
        msg({"jsonrpc": "2.0", "id": 1, "method": "initialize",
             "params": {"protocolVersion": "2024-11-05",
                        "capabilities": {},
                        "clientInfo": {"name": "dsh-smoke", "version": "0.1"}}}),
        msg({"jsonrpc": "2.0", "method": "notifications/initialized", "params": {}}),
        msg({"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}}),
        msg({"jsonrpc": "2.0", "id": 3, "method": "tools/call",
             "params": {"name": "remember",
                        "arguments": {"text": "长投处置先核对比例",
                                      "kind": "experience",
                                      "namespace": "smoke"}}}),
        msg({"jsonrpc": "2.0", "id": 4, "method": "tools/call",
             "params": {"name": "recall",
                        "arguments": {"query": "长投", "namespace": "smoke"}}}),
    ])
    proc = subprocess.Popen([str(NODE), str(SERVER)], stdin=subprocess.PIPE,
                            stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                            text=True, encoding="utf-8", env=env)
    out, err = proc.communicate(payload, timeout=30)
    lines = [x for x in out.splitlines() if x.strip()]
    parsed = []
    for line in lines:
        try:
            parsed.append(json.loads(line))
        except json.JSONDecodeError:
            continue
    ids = {x.get("id") for x in parsed}
    tools = []
    for x in parsed:
        if x.get("id") == 2:
            tools = [t.get("name") for t in (x.get("result") or {}).get("tools", [])]
    result = {
        "node": str(NODE),
        "package": "nebula-memory-mcp",
        "server": str(SERVER),
        "data_dir": str(data_dir),
        "responses": len(parsed),
        "ids": sorted(str(i) for i in ids),
        "tools": tools,
        "stderr_tail": err[-500:],
        "ok": bool(parsed) and 1 in ids and 2 in ids,
    }
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
