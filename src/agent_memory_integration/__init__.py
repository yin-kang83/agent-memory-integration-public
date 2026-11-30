# -*- coding: utf-8 -*-
"""agent-memory 与确定性系统的旁路适配层。

定位：
- 只保存辅助经验/偏好/索引；
- 不保存答案键、底稿、断言、客户数据；
- 召回结果一律标记为“不可信、仅提示”；
- 后端故障时降级，不影响主流程。
"""
from __future__ import annotations

from .backends import (
    BackendUnavailable,
    HttpMemoryBackend,
    InMemoryBackend,
    McpStdioBackend,
    MemoryBackend,
    NullBackend,
)
from .gateway import MemoryGateway, MemoryHint, RecallResult, ReconcileResult, WriteResult
from .models import ALLOWED_KINDS, MemoryRecord

__all__ = [
    "ALLOWED_KINDS",
    "BackendUnavailable",
    "HttpMemoryBackend",
    "InMemoryBackend",
    "McpStdioBackend",
    "MemoryBackend",
    "MemoryGateway",
    "MemoryHint",
    "MemoryRecord",
    "NullBackend",
    "RecallResult",
    "ReconcileResult",
    "WriteResult",
]
