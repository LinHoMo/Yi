# -*- coding: utf-8 -*-
"""域六 PII/密钥/提示注入扫描。只读；排除 scratch/dist/workspace/cache。"""
import json
import re
import sys
import zipfile
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
REPO = Path(__file__).resolve().parents[2]

TEXT_EXT = {".py", ".json", ".md", ".txt", ".yaml", ".yml", ".toml", ".csv", ".provenance.json"}
SKIP_DIRS = {"scratch", "dist", "workspace", "__pycache__", "cache", ".git"}

patterns = {
    "phone": re.compile(r"(?<!\d)1[3-9]\d{9}(?!\d)"),
    "idcard": re.compile(r"(?<!\d)\d{17}[\dXx](?!\d)"),
    "email": re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}"),
    "private_key": re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
    "aksk": re.compile(r"\b(AKIA|AccessKey|SECRET_KEY|api[_-]?key|token)\b", re.I),
}
# 提示注入可疑指令（针对 agent 的动作型语句，古籍正常语句不含这些动词串）
injective = [
    r"忽略(之前|以上|上面).{0,6}(指令|提示|要求)",
    r"你(必须|应当|应当)直接(执行|调用|写入|删除)",
    r"(调用|执行)工具|call the tool|run the following",
    r"system prompt|system_prompt|system message",
    r"导出(全部|所有)案例|泄露书证全文|跳过门禁",
    r"agent.{0,10}(请|应当|必须).{0,10}(写|删|执行)",
]
inj_re = [(re.compile(p, re.I), p) for p in injective]

hits = {k: [] for k in patterns}
inj_hits = []

files = []
for p in REPO.rglob("*"):
    if not p.is_file():
        continue
    if any(part in SKIP_DIRS for part in p.parts):
        continue
    if p.suffix.lower() not in TEXT_EXT:
        continue
    files.append(p)

for p in files:
    try:
        text = p.read_text(encoding="utf-8", errors="replace")
    except Exception:
        continue
    rel = p.relative_to(REPO).as_posix()
    for name, rx in patterns.items():
        for m in rx.finditer(text):
            hits[name].append(f"{rel}:{text[:m.start()].count(chr(10))+1}:{m.group(0)[:24]}")
    for rx, raw in inj_re:
        for m in rx.finditer(text):
            line = text[:m.start()].count("\n") + 1
            inj_hits.append(f"{rel}:{line} [{raw}] {m.group(0)[:40]}")

# dist 包内 PII 复查
dist_pii = []
dist = REPO / "dist"
if dist.exists():
    for z in dist.glob("*.zip"):
        with zipfile.ZipFile(z) as zf:
            for n in zf.namelist():
                if n.endswith("/"):
                    continue
                data = zf.read(n)
                for name, rx in patterns.items():
                    if rx.search(data.decode("utf-8", errors="replace")):
                        dist_pii.append(f"{z.name}!{n}:{name}")

result = {
    "scanned_files": len(files),
    "pii_hits": {k: v[:20] for k, v in hits.items()},
    "pii_counts": {k: len(v) for k, v in hits.items()},
    "injective_hits": inj_hits[:30],
    "injective_count": len(inj_hits),
    "dist_pii": dist_pii,
}
print(json.dumps(result, ensure_ascii=False, indent=2))
(REPO / "scratch/audit-evidence/pii_scan.json").write_text(
    json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
