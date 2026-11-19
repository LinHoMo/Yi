# -*- utf-8 -*-
"""BC016 取证文档的机器断言（770 批）。

判据：
  ① 9 个候选 ID 全部出现，且每个都带一个类标（BC016 核心／BC010 交叉／BC015 边界）；
  ② 三类计数 = 4／2／3；
  ③ 9 个候选均不在评分集（取证阶段不得误入册）；
  ④ 文档明写「不改引擎」「待裁」；
  ⑤ 方案 A 已落地：SFC102 → 救应成格（basis 含「比劫干合官杀」），无合杀的对照盘仍破格。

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

for _p in (str(ROOT / "bazi" / "scripts"), str(ROOT / "bazi" / "core")):
    if _p not in sys.path:
        sys.path.insert(0, _p)
from chart import chart_from_pillars  # noqa: E402
from analyze import analyze  # noqa: E402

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


def probe_rule() -> list[str]:
    """方案 A：SFC102 应救应成格；无合杀的对照盘仍破格。"""
    fails = []
    pos = analyze(chart_from_pillars({
        "year": "壬寅", "month": "丁未", "day": "丙寅", "hour": "壬辰"}))["conclusion"]
    if pos.get("pattern") != "伤官格":
        fails.append(f"SFC102 定格＝{pos.get('pattern')!r}，不是伤官格")
    if pos.get("pattern_cheng_bai") != "救应成格":
        fails.append(f"SFC102 成破＝{pos.get('pattern_cheng_bai')!r}，不是救应成格")
    if "比劫干合官杀" not in str(pos.get("pattern_cheng_bai_basis") or ""):
        fails.append("SFC102 basis 未落「比劫干合官杀」——结构理由丢了")
    neg = analyze(chart_from_pillars({
        "year": "壬寅", "month": "己未", "day": "丙寅", "hour": "戊子"}))["conclusion"]
    if neg.get("pattern") != "伤官格" or neg.get("pattern_cheng_bai") != "破格":
        fails.append(f"对照盘（无合杀）＝{neg.get('pattern')!r}/{neg.get('pattern_cheng_bai')!r}，应仍为伤官格·破格")
    return fails


def main() -> int:
    doc = io.open(DOC, encoding="utf-8").read()
    data = json.loads(io.open(CASES, encoding="utf-8").read())
    case_ids = {c["id"] for c in data.get("cases") or []}

    if "--selftest" in sys.argv:
        base = judge(doc, case_ids) + probe_rule()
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
        print(f"  √ 正例：9 例分类 4／2／3；方案 A：SFC102 救应、对照盘破格；负例：抽 ID、混入评分集均判红")
        return 0

    fails = judge(doc, case_ids) + probe_rule()
    if fails:
        print("× BC016 取证核查未过：")
        for f in fails:
            print("  -", f)
        return 1
    print("√ BC016 取证：9 例全部带类标（核心 4／交叉 2／边界 3），均未入评分集；方案 A 已落地（SFC102 救应、对照盘破格）")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
