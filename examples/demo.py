# -*- coding: utf-8 -*-
"""最小演示：旁路记忆的写入、召回、降级与确定性优先。"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from agent_memory_integration import InMemoryBackend, MemoryGateway


def main() -> None:
    gw = MemoryGateway(InMemoryBackend())

    print("== 任务后写摘要 ==")
    w = gw.remember(
        "finwiki", "experience",
        "长投处置题先核对处置比例，再走处置损益；上次错误原因是把商誉重复计入。",
        tags=["长投", "处置"], task_success=True)
    print("write:", w)

    print("\n== 任务前召回 ==")
    r = gw.recall("finwiki", "长投处置")
    print(gw.render_hints(r))

    print("\n== 记忆与确定性结果冲突 ==")
    print(gw.reconcile("记忆说结果是 1200", 1000))

    print("\n== 后端不可用时降级 ==")
    print(gw.stats("finwiki"))


if __name__ == "__main__":
    main()
