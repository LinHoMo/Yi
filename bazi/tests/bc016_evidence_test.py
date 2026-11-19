# -*- utf-8 -*-
"""BC016 取证文档的机器断言（770 批）。

判据：
  ① 9 个候选 ID 全部出现，且每个都带一个类标（BC016 核心／BC010 交叉／BC015 边界）；
  ② 三类计数 = 4／2／3；
  ③ 9 个候选均不在评分集（取证阶段不得误入册）；
  ④ 文档明写「不改引擎」「待裁」。

负例自证（--selftest，只改内存）：抽掉一个 ID、把一个候选塞进评分集，两处都判红。
"""
from __future__ import annotations

import io
import json
import re
import sys
from pathlib import Path

if sys.stdout.encoding and sys.stdout.encoding.lower() not in ("utf-8", "utf8"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parents[2]
DOC = ROOT / "bazi" / "references" / "bazi_bc016_evidence.md"
CASES = ROOT / "bazi" / "data" / "cases" / "bazi_classical_cases.json"

IDS = ("SFC012", "SFC014", "SFC015", "SFC016", "SFC046",
       "SFC048", "SFC081", "SFC102", "SFC151")
CORE = ("SFC015", "SFC046", "SFC048", "SFC102")
CROSS = ("SFC012", "SFC081")
BOUND = ("SFC014", "SFC016", "SFC151")
TAGS = ("BC016 核心", "BC010 交叉", "BC015 边界")


def rows(doc: str) -> dict[str, str]:
    out = {}
    for line in doc.splitlines():
        m = re.match(r"^\|\s*\*{0,2}\s*(SFC\d+)\s*\*{0,2}\s*\|", line)
        if not m or m.group(1) not in IDS:
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) < 5:
            continue
        cls = next((t for t in TAGS if t in cells[4]), "")
        out[m.group(1)] = cls
    return out


def judge(doc: str, case_ids: set[str]) -> list[str]:
    fails = []
    r = rows(doc)
    missing = [i for i in IDS if i not in r]
    if missing:
        fails.append(f"取证表缺候选：{missing}")
    untagged = [i for i, t in r.items() if not t]
    if untagged:
        fails.append(f"候选没带类标：{untagged}")
    for label, want, tag in (("BC016 核心", CORE, "BC016 核心"),
                             ("BC010 交叉", CROSS, "BC010 交叉"),
                             ("BC015 边界", BOUND, "BC015 边界")):
        got = [i for i, t in r.items() if t == tag]
        if sorted(got) != sorted(want):
            fails.append(f"{label} 实测 {sorted(got)} ≠ 登记 {sorted(want)}")
    leaked = [i for i in IDS if i in case_ids]
    if leaked:
        fails.append(f"候选已混入评分集：{leaked}——取证阶段不得入册")
    for s in ("不改引擎", "待裁"):
        if s not in doc:
            fails.append(f"文档缺边界声明「{s}」")
    return fails


def main() -> int:
    doc = io.open(DOC, encoding="utf-8").read()
    data = json.loads(io.open(CASES, encoding="utf-8").read())
    case_ids = {c["id"] for c in data.get("cases") or []}

    if "--selftest" in sys.argv:
        base = judge(doc, case_ids)
        if base:
            print("✗ 正例未过：")
            for f in base:
                print("  ", f)
            return 1
        d1 = doc.replace("| **SFC102** |", "| SFC999 |", 1)
        f1 = judge(d1, case_ids)
        if not any("SFC102" in x for x in f1):
            print("✗ 负例①未抓：抽掉 SFC102 后仍绿")
            return 1
        c1 = set(case_ids) | {"SFC012"}
        f2 = judge(doc, c1)
        if not any("混入评分集" in x for x in f2):
            print("✗ 负例②未抓：SFC012 入册后仍绿")
            return 1
        print(f"  √ 正例：9 例分类 4／2／3；负例：抽 ID、混入评分集均判红")
        return 0

    fails = judge(doc, case_ids)
    if fails:
        print("× BC016 取证核查未过：")
        for f in fails:
            print("  -", f)
        return 1
    print("√ BC016 取证：9 例全部带类标（核心 4／交叉 2／边界 3），均未入评分集，边界声明在位")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
