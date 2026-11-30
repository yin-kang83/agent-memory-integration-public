# -*- coding: utf-8 -*-
"""记忆记录的数据契约。"""
from __future__ import annotations

import re
import time
from dataclasses import dataclass, field
from typing import Any

ALLOWED_KINDS = frozenset({"experience", "preference", "index"})
FORBIDDEN_KINDS = frozenset({
    "answer_key", "working_paper", "assertion", "audit_conclusion",
    "customer", "tax_fact", "question_bank", "credential",
})
FORBIDDEN_SEMANTICS = (
    "答案键", "标准答案", "底稿数值", "断言结果", "审计结论",
    "客户数据", "客户资料", "身份证号", "银行卡号", "密钥",
    "api key", "private key", "access token",
)
NAMESPACE_RE = re.compile(r"^[A-Za-z0-9_-]{1,64}$")


@dataclass(frozen=True)
class MemoryRecord:
    id: str
    namespace: str
    kind: str
    text: str
    tags: tuple[str, ...] = ()
    importance: float = 0.5
    created_at: float = field(default_factory=time.time)
    source_task_id: str = ""
    authority: str = "auxiliary"
    trust: str = "untrusted"

    def to_payload(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "namespace": self.namespace,
            "kind": self.kind,
            "text": self.text,
            "tags": list(self.tags),
            "importance": self.importance,
            "created_at": self.created_at,
            "source_task_id": self.source_task_id,
            "authority": self.authority,
            "trust": self.trust,
        }
