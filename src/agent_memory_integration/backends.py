# -*- coding: utf-8 -*-
"""可替换的记忆后端。"""
from __future__ import annotations

import atexit
import json
import os
import queue
import re
import subprocess
import threading
import time
import urllib.error
import urllib.request
from abc import ABC, abstractmethod
from typing import Any

from .models import MemoryRecord


class BackendUnavailable(RuntimeError):
    """记忆后端不可用；由网关捕获并降级。"""


class MemoryBackend(ABC):
    @abstractmethod
    def remember(self, record: MemoryRecord) -> bool:
        raise NotImplementedError

    @abstractmethod
    def recall(self, namespace: str, query: str, limit: int) -> list[dict[str, Any]]:
        raise NotImplementedError

    @abstractmethod
    def forget(self, namespace: str, record_id: str) -> bool:
        raise NotImplementedError

    def stats(self, namespace: str) -> dict[str, Any]:
        return {"namespace": namespace, "available": True}


class NullBackend(MemoryBackend):
    """未配置记忆服务时的空后端；所有操作安全降级。"""

    def remember(self, record: MemoryRecord) -> bool:
        return False

    def recall(self, namespace: str, query: str, limit: int) -> list[dict[str, Any]]:
        return []

    def forget(self, namespace: str, record_id: str) -> bool:
        return False

    def stats(self, namespace: str) -> dict[str, Any]:
        return {"namespace": namespace, "available": False, "reason": "null backend"}


class InMemoryBackend(MemoryBackend):
    """测试/演示后端；只保存在进程内存。"""

    def __init__(self) -> None:
        self._data: dict[str, dict[str, MemoryRecord]] = {}

    def remember(self, record: MemoryRecord) -> bool:
        self._data.setdefault(record.namespace, {})[record.id] = record
        return True

    def recall(self, namespace: str, query: str, limit: int) -> list[dict[str, Any]]:
        q = query.strip().lower()
        if not q:
            return []
        items = list(self._data.get(namespace, {}).values())
        scored = []
        for r in items:
            text = r.text.lower()
            score = 1.0 if q in text else 0.0
            if not score:
                score = 0.2 * sum(1 for ch in set(q) if ch in text) / max(1, len(set(q)))
            if score > 0:
                scored.append((score + r.importance * 0.5, r))
        scored.sort(key=lambda x: x[0], reverse=True)
        return [dict(r.to_payload(), score=round(s, 4)) for s, r in scored[:limit]]

    def forget(self, namespace: str, record_id: str) -> bool:
        return self._data.get(namespace, {}).pop(record_id, None) is not None

    def stats(self, namespace: str) -> dict[str, Any]:
        return {"namespace": namespace, "available": True,
                "count": len(self._data.get(namespace, {}))}


class HttpMemoryBackend(MemoryBackend):
    """HTTP 后端，对应上游 server.js 的 /remember、/recall。

    只读/写入辅助记忆；超时短、失败即降级，不阻塞主流程。
    """

    def __init__(self, base_url: str = "http://127.0.0.1:8898", timeout: float = 2.0) -> None:
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout

    def _post(self, path: str, payload: dict[str, Any]) -> dict[str, Any]:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        req = urllib.request.Request(
            self.base_url + path, data=body,
            headers={"Content-Type": "application/json"}, method="POST")
        with urllib.request.urlopen(req, timeout=self.timeout) as resp:
            return json.loads(resp.read().decode("utf-8") or "{}")

    def remember(self, record: MemoryRecord) -> bool:
        payload = record.to_payload()
        payload.pop("authority", None)
        payload.pop("trust", None)
        try:
            self._post("/remember", payload)
            return True
        except (urllib.error.URLError, TimeoutError, ValueError, OSError):
            return False

    def recall(self, namespace: str, query: str, limit: int) -> list[dict[str, Any]]:
        try:
            data = self._post("/recall", {"namespace": namespace, "query": query,
                                          "limit": limit})
        except (urllib.error.URLError, TimeoutError, ValueError, OSError) as exc:
            raise BackendUnavailable(str(exc)) from exc
        items = data.get("items") or data.get("results") or data.get("memories") or []
        return [x for x in items if isinstance(x, dict)]

    def forget(self, namespace: str, record_id: str) -> bool:
        try:
            self._post("/forget", {"namespace": namespace, "id": record_id})
            return True
        except (urllib.error.URLError, TimeoutError, ValueError, OSError):
            return False


class McpStdioBackend(MemoryBackend):
    """通过 stdio JSON-RPC 连接上游 mcp-server.mjs。

    只启动本地 Node 进程，数据目录在仓库外；Hindsight/网络默认不启用。
    """

    _LINE_RE = re.compile(r"^\d+\.\s+\[(?P<kind>[^\]]+)\]\s+(?P<text>.*?)\s+\(score\s+(?P<score>[\d.]+)\)$")

    def __init__(self, node: str, server: str, data_dir: str,
                 timeout: float = 5.0) -> None:
        self.node = node
        self.server = server
        self.data_dir = data_dir
        self.timeout = timeout
        self._q: queue.Queue[str | None] = queue.Queue()
        self._lock = threading.Lock()
        self._id = 0
        self._closed = False
        env = {
            "NEBULA_DATA_DIR": str(data_dir),
            "PATH": os.environ.get("PATH", ""),
            "SystemRoot": os.environ.get("SystemRoot", ""),
            "TEMP": os.environ.get("TEMP", ""),
            "TMP": os.environ.get("TMP", ""),
            "USERPROFILE": os.environ.get("USERPROFILE", ""),
        }
        self.proc = subprocess.Popen(
            [node, server], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
            stderr=subprocess.PIPE, text=True, encoding="utf-8",
            bufsize=1, env=env)
        self._reader = threading.Thread(target=self._read_loop, daemon=True)
        self._reader.start()
        atexit.register(self.close)
        init = self._request("initialize", {
            "protocolVersion": "2024-11-05",
            "capabilities": {},
            "clientInfo": {"name": "agent-memory-integration", "version": "0.1"},
        })
        if "result" not in init:
            self.close()
            raise BackendUnavailable("MCP initialize failed")
        self._notify("notifications/initialized", {})

    def _read_loop(self) -> None:
        try:
            for line in self.proc.stdout:  # type: ignore[union-attr]
                self._q.put(line)
        finally:
            self._q.put(None)

    def _notify(self, method: str, params: dict[str, Any]) -> None:
        with self._lock:
            self.proc.stdin.write(json.dumps(
                {"jsonrpc": "2.0", "method": method, "params": params},
                ensure_ascii=False) + "\n")
            self.proc.stdin.flush()

    def _request(self, method: str, params: dict[str, Any]) -> dict[str, Any]:
        with self._lock:
            self._id += 1
            req_id = self._id
            if self._closed or self.proc.poll() is not None:
                raise BackendUnavailable("MCP process not running")
            self.proc.stdin.write(json.dumps(
                {"jsonrpc": "2.0", "id": req_id, "method": method, "params": params},
                ensure_ascii=False) + "\n")
            self.proc.stdin.flush()
            deadline = time.time() + self.timeout
            while time.time() < deadline:
                try:
                    line = self._q.get(timeout=max(0.05, deadline - time.time()))
                except queue.Empty:
                    continue
                if line is None:
                    raise BackendUnavailable("MCP process exited")
                try:
                    msg = json.loads(line)
                except json.JSONDecodeError:
                    continue
                if msg.get("id") == req_id:
                    return msg
            raise BackendUnavailable("MCP request timeout")

    def _tool_text(self, name: str, args: dict[str, Any]) -> str:
        msg = self._request("tools/call", {"name": name, "arguments": args})
        result = msg.get("result") or {}
        content = result.get("content") or []
        if content and isinstance(content[0], dict):
            return str(content[0].get("text") or "")
        if msg.get("error"):
            raise BackendUnavailable(str(msg["error"]))
        return ""

    def remember(self, record: MemoryRecord) -> bool:
        text = self._tool_text("remember", {
            "text": record.text, "kind": record.kind,
            "namespace": record.namespace,
            "importance": record.importance,
        })
        try:
            data = json.loads(text)
        except json.JSONDecodeError:
            return False
        return bool(data.get("id"))

    def recall(self, namespace: str, query: str, limit: int) -> list[dict[str, Any]]:
        text = self._tool_text("recall", {
            "query": query, "namespace": namespace, "limit": limit})
        if not text or "无匹配" in text:
            return []
        out = []
        for line in text.splitlines():
            m = self._LINE_RE.match(line.strip())
            if not m:
                continue
            out.append({"id": "", "kind": m.group("kind"),
                        "text": m.group("text"), "score": float(m.group("score"))})
        return out

    def forget(self, namespace: str, record_id: str) -> bool:
        try:
            self._tool_text("forget", {"namespace": namespace, "id": record_id})
            return True
        except BackendUnavailable:
            return False

    def stats(self, namespace: str) -> dict[str, Any]:
        text = self._tool_text("stats", {"namespace": namespace})
        try:
            data = json.loads(text)
        except json.JSONDecodeError:
            return {"available": False, "namespace": namespace}
        data["available"] = True
        return data

    def close(self) -> None:
        if self._closed:
            return
        self._closed = True
        try:
            self.proc.kill()
        except Exception:  # noqa: BLE001
            pass
        try:
            self.proc.wait(timeout=2)
        except Exception:  # noqa: BLE001
            pass
