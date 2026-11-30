# -*- coding: utf-8 -*-
"""第三方代码复制前的安全自检。

只读扫描目标目录，输出 JSON + Markdown 摘要；发现高危项默认 exit 1。
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path
from typing import Any

SKIP_DIRS = {".git", "node_modules", "__pycache__", ".venv", "dist", "build"}
TEXT_EXT = {".js", ".mjs", ".cjs", ".ts", ".json", ".md", ".ps1", ".cmd", ".bat",
            ".py", ".sh", ".yml", ".yaml", ".html", ".css", ".txt", ".toml", ".lock"}
PATTERNS: list[tuple[str, str, str]] = [
    ("HIGH", "child_process", r"\bchild_process\b"),
    ("HIGH", "exec/spawn", r"\b(execFile|execSync|spawnSync|spawn)\s*\("),
    ("HIGH", "eval/Function", r"\b(eval|Function)\s*\("),
    ("HIGH", "remote-code-fetch", r"\b(curl|wget|Invoke-WebRequest|DownloadString)\b"),
    ("HIGH", "destructive-shell", r"\b(rm\s+-rf|del\s+/f|format\s+[A-Za-z]:|shutdown)\b"),
    ("HIGH", "private-key", r"-----BEGIN (RSA |EC |OPENSSH )?PRIVATE KEY-----"),
    ("HIGH", "secret-token", r"\b(sk-[A-Za-z0-9]{10,}|ghp_[A-Za-z0-9]{20,}|AKIA[0-9A-Z]{16})\b"),
    ("HIGH", "postinstall", r'"(pre|post)?install"\s*:'),
    ("MED", "network", r"\b(fetch|XMLHttpRequest|WebSocket|axios|https?\.request)\b"),
    ("MED", "env-read", r"\bprocess\.env\b"),
    ("MED", "fs-read", r"\b(readFileSync|readFile|createReadStream)\b"),
    ("MED", "shell", r"\b(exec|spawn|child_process|system|subprocess)\b"),
    ("MED", "obfuscation", r"\batob\s*\(|\\x[0-9a-fA-F]{2}\\x"),
    ("LOW", "token-word", r"(?i)\b(token|password|secret|api[_-]?key)\b"),
]
URL_RE = re.compile(r"https?://[^\s\"'<>)]+|wss?://[^\s\"'<>)]+")


def _iter_files(root: Path):
    for p in sorted(root.rglob("*")):
        if any(part in SKIP_DIRS for part in p.parts):
            continue
        if p.is_file():
            yield p


def _is_binary(data: bytes) -> bool:
    return b"\x00" in data[:4096]


def scan(target: Path) -> dict[str, Any]:
    files = []
    findings = []
    urls: set[str] = set()
    has_license = False
    for p in _iter_files(target):
        rel = p.relative_to(target).as_posix()
        data = p.read_bytes()
        sha = hashlib.sha256(data).hexdigest()
        binary = _is_binary(data)
        if p.name.lower().startswith(("license", "licence", "copying")):
            has_license = True
        files.append({"path": rel, "size": len(data), "sha256": sha,
                      "binary": binary})
        if binary or p.suffix.lower() not in TEXT_EXT:
            continue
        try:
            text = data.decode("utf-8")
        except UnicodeDecodeError:
            text = data.decode("utf-8", errors="replace")
        for level, name, pattern in PATTERNS:
            if re.search(pattern, text):
                findings.append({"level": level, "rule": name, "path": rel})
        for u in URL_RE.findall(text):
            urls.add(u[:300])
    high = sum(1 for f in findings if f["level"] == "HIGH")
    med = sum(1 for f in findings if f["level"] == "MED")
    return {
        "target": str(target),
        "files": files,
        "file_count": len(files),
        "total_bytes": sum(f["size"] for f in files),
        "license_present": has_license,
        "findings": findings,
        "urls": sorted(urls),
        "summary": {"high": high, "medium": med,
                    "low": len(findings) - high - med},
        "pass": high == 0 and has_license,
    }


def write_reports(result: dict[str, Any], out_json: Path) -> Path:
    out_json.parent.mkdir(parents=True, exist_ok=True)
    out_json.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n",
                        encoding="utf-8")
    md = out_json.with_suffix(".md")
    lines = [
        "# 第三方代码安全自检",
        "",
        f"- 目标：`{result['target']}`",
        f"- 文件数：{result['file_count']}",
        f"- 总字节：{result['total_bytes']}",
        f"- LICENSE：{'有' if result['license_present'] else '缺失'}",
        f"- 结论：{'PASS' if result['pass'] else 'FAIL'}",
        "",
        "## 发现",
        "",
    ]
    if result["findings"]:
        lines += ["| 级别 | 规则 | 文件 |", "| --- | --- | --- |"]
        for f in result["findings"][:200]:
            lines.append(f"| {f['level']} | {f['rule']} | `{f['path']}` |")
    else:
        lines.append("无")
    lines += ["", "## 外部 URL", ""]
    lines += [f"- `{u}`" for u in result["urls"][:100]] or ["无"]
    md.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return md


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--target", required=True)
    ap.add_argument("--output", default="var/security-scan.json")
    ap.add_argument("--allow-high", action="store_true",
                    help="人工复核后放行；报告仍记录 HIGH")
    args = ap.parse_args()
    target = Path(args.target)
    if not target.exists():
        print("target not found", target)
        return 2
    result = scan(target)
    md = write_reports(result, Path(args.output))
    print(json.dumps(result["summary"], ensure_ascii=False))
    print("report:", md)
    if result["pass"]:
        return 0
    if args.allow_high:
        print("FAIL but allowed by --allow-high; record justification")
        return 0
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
