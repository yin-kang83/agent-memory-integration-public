# -*- coding: utf-8 -*-
"""旁路记忆试点：合成数据下的写入/召回开销（不依赖上游 Node）。"""
from __future__ import annotations

import argparse
import json
import statistics
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from agent_memory_integration import InMemoryBackend, MemoryGateway  # noqa: E402

TOPICS = ["长投", "合并报表", "收入", "租赁", "减值", "所得税", "外币", "每股收益"]
PATTERNS = [
    "先核对处置比例，再计算处置损益",
    "合并抵销前先确认同一控制/非同一控制",
    "收入确认先判断主要责任人还是代理人",
    "租赁先算使用权资产和租赁负债",
    "减值测试先算可收回金额",
    "递延所得税先判断暂时性差异",
    "外币折算先区分货币性项目",
    "每股收益先算加权平均股数",
]


def pct(values: list[float], p: float) -> float:
    if not values:
        return 0.0
    s = sorted(values)
    idx = min(len(s) - 1, int(round((p / 100) * (len(s) - 1))))
    return round(s[idx], 3)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--count", type=int, default=1000)
    ap.add_argument("--queries", type=int, default=100)
    ap.add_argument("--output", default="")
    args = ap.parse_args()
    gw = MemoryGateway(InMemoryBackend(), default_limit=5)
    write_ms = []
    t0 = time.perf_counter()
    for i in range(args.count):
        topic = TOPICS[i % len(TOPICS)]
        text = f"{topic}：{PATTERNS[i % len(PATTERNS)]}；案例编号 {i}"
        start = time.perf_counter()
        r = gw.remember("pilot", "experience", text, tags=[topic],
                        importance=(i % 10) / 10)
        write_ms.append((time.perf_counter() - start) * 1000)
        if not r.ok:
            print("WRITE_FAIL", r.reason)
    total_write = (time.perf_counter() - t0) * 1000

    recall_ms = []
    hit_count = 0
    for i in range(args.queries):
        q = TOPICS[i % len(TOPICS)]
        start = time.perf_counter()
        r = gw.recall("pilot", q, limit=5)
        recall_ms.append((time.perf_counter() - start) * 1000)
        hit_count += len(r.hints)

    result = {
        "count": args.count,
        "queries": args.queries,
        "write_total_ms": round(total_write, 1),
        "write_p50_ms": pct(write_ms, 50),
        "write_p95_ms": pct(write_ms, 95),
        "write_p99_ms": pct(write_ms, 99),
        "recall_p50_ms": pct(recall_ms, 50),
        "recall_p95_ms": pct(recall_ms, 95),
        "recall_p99_ms": pct(recall_ms, 99),
        "avg_hits": round(hit_count / args.queries, 2),
        "stats": gw.stats("pilot"),
    }
    print(json.dumps(result, ensure_ascii=False, indent=2))
    if args.output:
        Path(args.output).write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n",
                                     encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
