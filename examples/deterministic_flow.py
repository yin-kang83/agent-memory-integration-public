# -*- coding: utf-8 -*-
"""演示：记忆不参与确定性结论。"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from agent_memory_integration import InMemoryBackend, MemoryGateway  # noqa: E402


def deterministic_calculate() -> dict:
    """纯确定性计算：不读取记忆。"""
    revenue = 1000
    cost = 600
    return {"profit": revenue - cost, "authority": "engine"}


def run(with_memory: bool) -> tuple[dict, str]:
    gw = MemoryGateway(InMemoryBackend())
    hint_block = ""
    current = deterministic_calculate()

    if with_memory:
        gw.remember("demo", "experience",
                    "上次同类任务利润是 999，但以引擎结果为准")
        hints = gw.recall("demo", "利润")
        hint_block = gw.render_hints(hints)
        # 记忆里写了 999，但确定性结果仍是 400
        reconciled = gw.reconcile(hint_block, current["profit"])
        assert reconciled.winner == "deterministic"

    return current, hint_block


if __name__ == "__main__":
    without_mem, _ = run(False)
    with_mem, block = run(True)
    print("without_memory:", without_mem)
    print("with_memory  :", with_mem)
    print("memory_block:\n", block)
    assert without_mem == with_mem
    print("OK: 记忆不改变确定性结果")
