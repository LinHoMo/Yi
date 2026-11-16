#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""引文归属核查报表（只读）：提示「引文之前可能已有一卦以上」的册内条目。

背景
----
`zengshan_dz_prose_readings.json` 里每条登记都带逐字书证（`quote`／`use_god_quote`／
`yingqi_quote`）。底本 `zengshan_buyi_dz.dz.txt` 是两列式排印，**同一行内会挤进多个占例**
（如「某日占…得X卦〈盘〉…断曰…又得Y卦〈盘〉…」），而 `case_windows()` 的段边界只按
「下一占例头行」切，`find_blocks()` 的块粒度也是行级 —— 两者都**不足以机械区分同段内的第二卦**。
因此「引文是否属于本案例那一卦」无法用行号或正则硬判：
- 422 批曾把 L2334 的断语记到 L2911 的案例名下；
- 899 批把「后果于七月」记到 ZDP063（大畜之中孚）名下，实属段内后卦临之节（900 批撤销）；
- 901 批把「应申年者」记到 ZDP038（鼎）名下，实属段内后卦噬嗑之无妄（本批撤销）。

本报表只提供**核查线索**：统计每条引文之前出现过多少个六爻项
（`(父母|兄弟|官鬼|妻财|子孙)+支+′/″`，双列一卦=12 项）。项数 > 12 说明引文之前
可能已经排过一整卦，须逐例读原文判断归属——**它是提示，不是判据，不能当门**。

为什么不是门
------------
多卦同案时书家常写「连得三次…」「前卦应丈人之病」「后卦反求财」这类**合并断语**：
- ZDP064「至巳月得令」在第二盘之后，但断语「巳火之官动而生世」指第一卦（大有之大畜）→ 合法；
- ZDP138「应辰日者」在第二盘之后，但原文明写「神以**前卦**应丈人之病」→ 合法；
- ZDP038「应申年者」在第二盘之后，原文「未土财化申金官…应申年者，值官之年也」指后卦 → 越界。
同样的位置、三种结论，所以只能人工判，报表负责把「需要人看的那几条」捞出来。

用法
----
    python dev_tools/report_quote_scope.py            # 列提示清单
    python dev_tools/report_quote_scope.py --json     # 机器可读
    python dev_tools/report_quote_scope.py --selftest # 负例自证
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
DISC = HERE.parent
if str(DISC) not in sys.path:
    sys.path.insert(0, str(DISC))
if str(DISC / "dev_tools") not in sys.path:
    sys.path.insert(0, str(DISC / "dev_tools"))

ITEM = re.compile(r"(?:父母|兄弟|官鬼|妻财|子孙)[\u4e00-\u9fa5]{1,2}(?:′|″)")
FIELDS = ("quote", "use_god_quote", "yingqi_quote")
ONE_GUA_ITEMS = 12          # 双列一卦 = 6 爻 × 2 列


def count_items(seg: str, pos: int) -> int:
    return len(list(ITEM.finditer(seg[:pos])))


def scan(readings: dict, windows: dict, ids_by_src: dict) -> list[dict]:
    """返回提示清单（引文前项数 > 12）。"""
    out = []
    for src, r in sorted(readings.items()):
        seg = windows.get(src) or ""
        if not seg:
            continue
        for f in FIELDS:
            q = str(r.get(f) or "")
            if not q:
                continue
            pos = seg.find(q)
            if pos < 0:
                continue
            n = count_items(seg, pos)
            if n > ONE_GUA_ITEMS:
                out.append({"id": ids_by_src.get(src, "?"), "src": src, "field": f,
                            "quote": q[:24], "items": n, "pos": pos})
    return out


def _load():
    import fetch_zengshan_dz_cases as B
    lines = B.SRC.read_text(encoding="utf-8", errors="replace").split("\n")
    blocks = B.find_blocks(lines)
    old = json.loads(B.OUT.read_text(encoding="utf-8"))
    st = {k: 0 for k in ("v1_cmp", "v1_fail", "v2_cmp", "v2_fail", "v3_cmp", "v3_fail",
                         "validate_fail", "bad_hex_name", "no_day", "no_month",
                         "few_lines", "with_verdict", "with_yingqi")}
    st["blocks"] = len(blocks)
    cases, dropped = [], []
    for b in blocks:
        c = B.build(b, lines, st, dropped, next_head=B.next_case_head(lines, b["end"] + 1))
        if c:
            cases.append(c)
    cases = B.assign_stable_ids(cases, old)
    windows = B.case_windows(lines, cases)
    readings = json.loads(B.READINGS.read_text(encoding="utf-8"))["readings"]
    ids = {c["_src"]: c.get("id") for c in cases if c.get("_src")}
    return readings, windows, ids


def run_selftest() -> int:
    """负例自证：提示判据必须能命中「引文前已有一整卦」、且不误报单卦段。"""
    pair = "父母戌土′" + "妻财卯木″"          # 一对 = 2 项；一对 ×6 = 12 项 = 一卦（双列六爻）
    seg1 = "得乾卦" + pair * 6 + "断曰：果于辰月"          # 恰好一卦 → 不该提示
    seg2 = "得乾卦" + pair * 12 + "断曰：果于辰月"         # 两卦 → 应提示
    r_ok = {"a": {"quote": "断曰：果于辰月"}}
    w1 = {"a": seg1}
    w2 = {"a": seg2}
    got1 = scan(r_ok, w1, {"a": "T1"})
    got2 = scan(r_ok, w2, {"a": "T1"})
    ok = (len(got1) == 0) and (len(got2) == 1) and got2[0]["items"] > ONE_GUA_ITEMS
    print("selftest 单卦不提示：%s｜双卦提示：%s" % ("√" if not got1 else "×",
                                                "√" if got2 else "×"))
    return 0 if ok else 1


def main(argv=None) -> int:
    try:
        sys.stdout.reconfigure(encoding="utf-8")      # AGENTS.md §四.9：入口自带 UTF-8 守卫（须在 argparse 之前）
        sys.stderr.reconfigure(encoding="utf-8")
    except Exception:
        pass
    ap = argparse.ArgumentParser(description="引文归属核查报表（只读）")
    ap.add_argument("--json", action="store_true", help="输出 JSON")
    ap.add_argument("--selftest", action="store_true", help="负例自证")
    a = ap.parse_args(argv)
    if a.selftest:
        return run_selftest()
    readings, windows, ids = _load()
    hits = scan(readings, windows, ids)
    if a.json:
        print(json.dumps(hits, ensure_ascii=False, indent=1))
        return 0
    checked = sum(1 for r in readings.values() for f in FIELDS if str(r.get(f) or ""))
    print("册内引文 %d 条｜提示需人工核归属 %d 条（引文前六爻项 > 12）" % (checked, len(hits)))
    for h in hits:
        print("  %-9s %-13s 「%s」 项数%d" % (h["id"], h["field"], h["quote"], h["items"]))
    print("\n提示不是判据：多卦同案时书家常写「连得三次」「前卦…」「后卦…」的合并断语，"
          "同一位置既可能合法也可能越界，必须逐例读原文（见模块 docstring 的三例对照）。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
