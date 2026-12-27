# -*- coding: utf-8 -*-
"""《穷通宝鉴》四柱命例评测集构建器（一次性数据构建，产物入库、脚本留档可复跑）。

源：data/sources/qiong-tong-bao-jian.wikitext.txt 的 70 个 wikitable 命例表，
每行形制：|时日月年（表头）/ |四干 / |四支 / |断语（可有可无）。

expected 只含**书上明写的四柱**（客观标的）；「状元/词林/按察」等富贵断语
**不入 expected**（docs/EVAL-PLAN.md §2.2 不可评清单：富贵层次无客观标的、不计分），逐字保留在 note 供回指。
公历时刻由内核历法**反查**：穷举 1900–2100 逐日，找四柱与书面全同的真实时刻
（确定性重建，不是猜；命例四柱在该窗口无解者如实跳过并计数）。
2026-12-27（第八百六十四批）改走 **instant** 交节瞬间口径，并在目标时支内取
首尾与中点候选人时刻：旧版按 day 口径在午时筛三柱、再直接取时支中点，会把
交节前的时支硬配成新月／新年（5 例四柱错月）；instant 下同一四柱在不同甲子
可落到合法时刻，故反查选项按连续日期枚举、存量同步时优先保留已合法者。
"""
from __future__ import annotations


# 控制台编码守卫：GBK/cp936 控制台下本器的中文输出会退化成乱码字节（rc 仍为 0，只有这条管得住）。
# 位置在 __future__ 之后、其余语句之前；import 期解释器告警仍需调用方 PYTHONUTF8=1 才能全拦（见 check.py 编码不变式）。
import sys  # 221 批：守卫活性修复——原 sys 在本 try 之后才 import，NameError 被 except 吞＝死守卫
try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

import json
import argparse
from datetime import datetime, timedelta
from pathlib import Path

DISC = Path(__file__).resolve().parents[1]
# 扁平化后 DISC=bazi（学科根），内核副本在 <学科根>/core，源文在 <学科根>/data/sources；
# DISC.parents[1] 会越过学科根落到 Desktop，故一律用 DISC 反推。
CORE = DISC / "core"
for _p in (str(DISC / "scripts"), str(CORE)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from yishu_core.ganzhi_calendar import (  # noqa: E402
    EARTHLY_BRANCHES,
    HEAVENLY_STEMS,
    day_ganzhi_of,
    ganzhi_pair,
    ganzhi_of,
    year_ganzhi_index,
)

SRC = DISC / "data" / "sources" / "qiong-tong-bao-jian.wikitext.txt"
CASES = DISC / "data" / "cases" / "bazi_classical_cases.json"

STEMS = set(HEAVENLY_STEMS)
BRANCHES = set(EARTHLY_BRANCHES)
REPR_HOUR = {"子": 0, "丑": 1, "寅": 3, "卯": 5, "辰": 7, "巳": 9,
             "午": 11, "未": 13, "申": 15, "酉": 17, "戌": 19, "亥": 21}


def parse_tables() -> list[dict]:
    text = SRC.read_text(encoding="utf-8")
    rows: list[dict] = []
    section = ""
    in_table = False
    cells: list[str] = []
    tab_line = 0
    for i, raw in enumerate(text.splitlines()):
        s = raw.strip()
        if s.startswith("'''") and s.endswith("'''"):
            section = s.strip("'")
            continue
        if s.startswith("{|"):
            in_table = True
            cells = []
            tab_line = i + 1
            continue
        if in_table and s.startswith("|}"):
            in_table = False
            rows.append({"section": section, "line_no": tab_line, "cells": cells})
            continue
        if in_table and s:
            cells.append(s[1:] if s.startswith("|") else s)

    parsed = []
    for tab in rows:
        cells = [c[1:] if c.startswith("|") else c for c in tab["cells"]]
        r = 0
        while r < len(cells):
            if cells[r] == "时日月年":
                stems_line = cells[r + 1] if r + 1 < len(cells) else ""
                branch_line = cells[r + 2] if r + 2 < len(cells) else ""
                duan = cells[r + 3] if r + 3 < len(cells) and \
                    cells[r + 3] != "时日月年" else ""
                if len(stems_line) == 4 and len(branch_line) == 4 and \
                    all(ch in STEMS for ch in stems_line) and \
                        all(ch in BRANCHES for ch in branch_line):
                    pillars = {
                        "hour": stems_line[0] + branch_line[0],
                        "day": stems_line[1] + branch_line[1],
                        "month": stems_line[2] + branch_line[2],
                        "year": stems_line[3] + branch_line[3],
                    }
                    parsed.append({"section": tab["section"],
                                   "line_no": tab["line_no"],
                                   "pillars": pillars, "duan": duan,
                                   "quote": f"时日月年 {stems_line} {branch_line}"
                                            + (f" {duan}" if duan else "")})
                    r += 3 + (1 if duan else 0)
                    continue
            r += 1
    return parsed


def candidate_clock_times(branch: str) -> list[tuple[int, int]]:
    """同一日历日内时支为 branch 的候选钟面时刻（升序）。

    子时跨日界：00:00–00:59 与 23:00–23:59 都按当日日柱起时（内核 same-day 口径）。
    其余时支覆盖 [start, start+2h)，取两小时的中点（:30，同步时优先）与首尾
    安全边（:05／:55）；交节落在时支内部时，前段仍可命中旧月、后段可命中新月。
    """
    if branch == "子":
        return [(0, 5), (0, 30), (0, 55), (23, 5), (23, 30), (23, 55)]
    h = REPR_HOUR[branch]  # 该时支起始钟点：丑=1、寅=3、…、亥=21
    return [(h, 5), (h, 30), (h + 1, 30), (h + 1, 55)]


def build_datetime_options(pillars_set: set[tuple]) -> dict[tuple, list[str]]:
    """在 1900–2100 反查四柱全同的 instant 合法时刻（按日期/钟点升序）。

    年柱每 60 年同值 → 先筛候选公历年；再以 `day_ganzhi_of`（纯日序，最廉）
    筛日柱，命中日才对该目标时支试候选钟点并调用完整 `ganzhi_of`（instant）。
    比较的是完整四柱，所以「交节前是旧月、交节后才是新月」不会再被时支中点掩盖。
    """
    years_by_gz: dict[str, list[int]] = {}
    for y in range(1900, 2101):
        ygz = ganzhi_pair(year_ganzhi_index(datetime(y, 7, 1), boundary="instant"))
        years_by_gz.setdefault(ygz, []).append(y)

    found: dict[tuple, list[str]] = {}
    for t in sorted(pillars_set):
        for y in years_by_gz.get(t[0], ()):
            day = datetime(y, 1, 1)
            end = datetime(y, 12, 31)
            while day <= end:
                if day_ganzhi_of(day.year, day.month, day.day) != t[2]:
                    day += timedelta(days=1)
                    continue
                for hh, mm in candidate_clock_times(t[3][1]):
                    dt_hit = day.replace(hour=hh, minute=mm)
                    m = ganzhi_of(dt_hit, boundary="instant")
                    if (m.year_ganzhi, m.month_ganzhi, m.day_ganzhi, m.hour_ganzhi) == t:
                        found.setdefault(t, []).append(dt_hit.strftime("%Y-%m-%d %H:%M"))
                day += timedelta(days=1)
    return found


def build_datetime_index(pillars_set: set[tuple]) -> dict[tuple, str]:
    """每个目标四柱取最早一枚 instant 合法时刻（供新增行使用）。"""
    return {t: opts[0] for t, opts in build_datetime_options(pillars_set).items() if opts}


def sync_existing_datetimes(store: dict, options: dict[tuple, list[str]]) -> int:
    """把存量 MP 命例的 datetime 对齐到 instant 合法时刻。

    已在合法候选内的 datetime 原样保留（最小改动）；不合法的取与旧值时间差
    最小的一枚合法候选（同日可修者留在同日，60 年同甲子可修者移到最近甲子）。
    只改 `pillars.datetime`，不碰 expected／source_quote／note／id。
    """
    updated = 0
    for c in store.get("cases") or []:
        if not str(c.get("id", "")).startswith("MP") or c.get("book") != "穷通宝鉴":
            continue
        expected = (c.get("expected") or {}).get("pillars") or {}
        key = tuple(expected.get(k) for k in ("year", "month", "day", "hour"))
        if not all(key):
            continue
        opts = options.get(key) or []
        if not opts:
            continue
        pl = c.get("pillars") or {}
        cur = pl.get("datetime")
        anchors = [s for s in opts if s.endswith(":30")]
        if cur in (anchors or opts):
            continue
        pool = anchors or opts
        if not cur:
            chosen = pool[0]
        else:
            base = datetime.strptime(cur, "%Y-%m-%d %H:%M")

            def _distance(s: str) -> tuple[int, int]:
                cand = datetime.strptime(s, "%Y-%m-%d %H:%M")
                return (
                    abs((cand.date() - base.date()).days),
                    abs((cand.hour * 60 + cand.minute) - (base.hour * 60 + base.minute)),
                )

            chosen = min(
                pool,
                key=lambda s: (_distance(s), s),
            )
        pl["datetime"] = chosen
        updated += 1
    return updated


def main() -> int:
    ap = argparse.ArgumentParser(description="《穷通宝鉴》四柱命例评测集构建器（instant 反查）")
    ap.add_argument("--sync-only", action="store_true",
                    help="只把存量 MP 命例的 datetime 对齐到 instant 合法时刻，不新增案例")
    args = ap.parse_args()
    rows = parse_tables()
    print(f"表内命例行: {len(rows)}")

    pending = []
    for r in rows:
        p4 = r["pillars"]
        pending.append(((p4, r["duan"], r["section"], r["quote"], r["line_no"]),
                        (p4["year"], p4["month"], p4["day"], p4["hour"])))
    options = build_datetime_options({tuple(t[1]) for t in pending})
    dt_map = {t: opts[0] for t, opts in options.items() if opts}

    store = json.loads(CASES.read_text(encoding="utf-8"))
    synced = sync_existing_datetimes(store, options)
    if args.sync_only:
        CASES.write_text(json.dumps(store, ensure_ascii=False, indent=1), encoding="utf-8")
        print(f"--sync-only：同步 instant 反查 datetime {synced} 例 → {CASES.name}")
        return 0
    cases = store.get("cases", [])
    existing_keys = {(c.get("book"), c.get("source_quote")) for c in cases}
    next_seq = len(cases) + 1
    added = skipped = 0
    for (p4, duan, section, quote, line_no), _key in pending:
        content = ("穷通宝鉴", quote)
        if content in existing_keys:
            continue
        dt = dt_map.get((p4["year"], p4["month"], p4["day"], p4["hour"]))
        if not dt:
            skipped += 1
            continue
        cid = f"MP{next_seq:03d}"
        next_seq += 1
        cases.append({
            "id": cid,
            "split": "holdout",
            "book": "穷通宝鉴",
            "location": f"{section}（表 L{line_no}）",
            "source_quote": quote,
            "pillars": {"datetime": dt},
            "gender": "男",
            "note": f"书源命例四柱 {p4['year']}/{p4['month']}/{p4['day']}/{p4['hour']}"
                    + (f"；书断语「{duan}」（富贵层次，按规则不计分）" if duan else ""),
            "expected": {"pillars": dict(p4)},
        })
        existing_keys.add(content)
        added += 1

    store["cases"] = cases
    store["splits"] = {
        "tune": [c["id"] for c in cases if c.get("split") == "tune"],
        "holdout": [c["id"] for c in cases if c.get("split") == "holdout"],
    }
    store["_comment"] = [c for c in store["_comment"] if "调候批" not in c] + [
        "",
        "2026-09-30n 命例批（《穷通宝鉴》四柱命例表 70 表）：expected 只有书上明写的",
        "四柱（客观标的）；「状元/词林/按察」等富贵断语逐字保留于 note 但**不计分**。",
        "公历时刻由内核历法反查（四柱全同的真实时刻，确定性重建）。",
        "本批度量 = 四柱对表（历法链路与明清古籍记录的吻合度），表对表回归性质，",
        "不是对齐分泛化证据。构建器：dev_tools/build_bazili_cases.py。",
    ]
    CASES.write_text(json.dumps(store, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"新增 {added} 例（反查无解跳过 {skipped}；同步存量 datetime {synced} 例）→ holdout 合计 "
          f"{len(store['splits']['holdout'])}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
