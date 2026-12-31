"""用现行八字内核核验交节窗口，枚举取整敏感性。单进程，离线，默认不写文件。"""
from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import sys
from collections import Counter
from datetime import datetime, timedelta
from pathlib import Path

sys.dont_write_bytecode = True
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

HERE = Path(__file__).resolve().parent
ROOT = next(p for p in HERE.parents if (p / "kernel/data/solar_terms/solar_terms_table.json").is_file())
CORE = ROOT / "bazi/core"
sys.path.insert(0, str(CORE))
from yishu_core import ganzhi_calendar as gc, solar_terms  # noqa: E402

DAY = 86400
SECOND = timedelta(seconds=1)
START, END = datetime(1900, 1, 1), datetime(2101, 1, 1)
DAYS = (END - START).days
TOTAL = DAYS * DAY


def hash_bytes(raw):
    return hashlib.sha256(raw).hexdigest()


def table_rows():
    relative = Path("data/solar_terms/solar_terms_table.json")
    raw = (ROOT / "kernel" / relative).read_bytes()
    assert raw == (ROOT / "bazi" / relative).read_bytes()
    data = json.loads(raw)
    assert data["utc_offset"] == "+08:00" and data["naive_datetime"] is True
    assert data["primary_source"]["package"] == "sxtwl"
    assert data["term_order"][::2] == [n for n, _, _ in gc.TWELVE_JIE]
    assert set(map(int, data["terms"])) == set(range(START.year, END.year))
    rows = []
    for year in range(START.year, END.year):
        annual = data["terms"][str(year)]
        assert len(annual) == 24
        for k, (i, name, stamp, _) in enumerate(annual):
            assert k == i and name == data["term_order"][i]
            d = datetime.fromisoformat(stamp)
            assert not d.microsecond and d.year == year and d.tzinfo is None
            if i % 2 == 0:
                assert d.month == i // 2 + 1
                assert gc.qualified_term(year, name)["instant"] == d
                rows.append((name, d))
    assert len(rows) == 2412 and len(set(t.date() for _, t in rows)) == len(rows)
    assert all(b - a > timedelta(days=1) for (_, a), (_, b) in zip(rows, rows[1:]))
    meta = {"table_sha256": hash_bytes(raw), "primary_source": data["primary_source"],
            "days": DAYS, "seconds": TOTAL, "first_inclusive": START.isoformat(),
            "end_exclusive": END.isoformat(), "offset": data["utc_offset"]}
    for module in (gc, solar_terms):
        path = Path(module.__file__).resolve()
        assert path.is_relative_to(CORE)
        meta[path.relative_to(ROOT).as_posix()] = hash_bytes(path.read_bytes())
    return rows, meta


def checked_windows(rows):
    output = []
    for name, t in rows:
        m = t.replace(hour=0, minute=0, second=0)
        s = (t - m).seconds
        for x in (m - SECOND, m, t - SECOND, t):
            early = m <= x < t
            a, b = [gc.ganzhi_of(x, boundary=mode) for mode in ("day", "instant")]
            assert (a.month_ganzhi != b.month_ganzhi) == early, (name, x, "month")
            assert (a.year_ganzhi != b.year_ganzhi) == (early and name == "立春"), (name, x, "year")
            assert a.day_ganzhi == b.day_ganzhi and a.hour_ganzhi == b.hour_ganzhi
        output.append({"term": name, "start_inclusive": m.isoformat(), "end_exclusive": t.isoformat(),
                       "seconds": s, "minute_points": (s + 59)//60, "hour_points": (s + 3599)//3600,
                       "daylight_seconds": max(0, min(s - 8*3600, 12*3600)),
                       "rounded_hour_error_seconds": abs(s - threshold(s, 3600))})
    return output


def threshold(s, width):
    # 真实相位 s 的月界，取整记录在第一个不早于 s 的格点时进入新月。
    return ((s+width-1)//width)*width - width//2


def percentage(n, d):
    return round(100*n/d, 9)


def aggregate(rows):
    n = len(rows)
    duration = sum(row["seconds"] for row in rows)
    minute = sum(row["minute_points"] for row in rows)
    hour = sum(row["hour_points"] for row in rows)
    daylight = sum(row["daylight_seconds"] for row in rows)
    # 以下各情景每天总权重归一为 86400；只有均匀秒情景的分子有实际时长含义。
    weights = {"seconds": duration, "minutes": minute*60, "hours": hour*3600,
               "half_minutes_half_hours": minute*30 + hour*1800,
               "day_08_20": 2*daylight, "night_20_08": 2*(duration-daylight)}
    return {"n": n, "seconds": duration, "equivalent_days": duration/DAY,
            "mean_seconds": duration/n, "first_by_clock": min(rows, key=lambda row: row["seconds"]),
            "last_by_clock": max(rows, key=lambda row: row["seconds"]),
            "minute_points": minute, "hour_points": hour,
            "weights": {key: {"daily_normalized_sum": val, "all_pct": percentage(val, TOTAL),
                              "on_event_days_pct": percentage(val, n*DAY)}
                        for key, val in weights.items()}}


def rounded(rows, minutes):
    """真实秒在一天内等权，直接比较取整前后时支及日界，并对月界做精确区间交并。"""
    g = minutes*60
    assert 3600 % g == 0 and g % 2 == 0
    hit = Counter()
    bins = {"branch": set(), "at_23": set(), "midnight": set(), "branch_or_day": set()}
    union_prefix = [0]
    branch = [gc.hour_branch_index(i//60, i%60) for i in range(1440)]
    for t in range(DAY):
        q = ((t + g//2)//g)*g
        changed = branch[t//60] != branch[(q % DAY)//60]
        midnight = q == DAY
        assert not (changed and midnight)
        for key, different in (("branch", changed), ("at_23", changed and q == 23*3600),
                               ("midnight", midnight), ("branch_or_day", changed or midnight)):
            if different:
                hit[key] += 1
                bins[key].add(q % DAY)
        union_prefix.append(union_prefix[-1] + int(changed or midnight))
    daily = {}
    for key, count in bins.items():
        assert hit[key] == len(count)*g//2
        daily[key] = {"possible_bins_per_day": len(count), "bins_per_day": DAY//g,
                      "opportunity_pct": percentage(len(count)*g, DAY),
                      "disagree_seconds_per_day": hit[key], "disagree_pct": percentage(hit[key], DAY)}
    totals = Counter()
    for row in rows:
        s = row["seconds"]
        lo, hi = sorted((s, threshold(s, g)))
        assert 0 <= lo <= hi <= DAY and hi-lo <= g//2
        # 在交节前后各半格内按秒枚举一次，独立核对阈值差。格外不可能翻转。
        direct = sum((x >= s) != (((x + g//2)//g)*g >= s) for x in range(s-g//2, s+g//2))
        assert hi-lo == direct
        totals["month"] += hi-lo
        totals["month_bins"] += int(hi > lo)
        if row["term"] == "立春":
            totals["year"] += hi-lo
            totals["year_bins"] += int(hi > lo)
        totals["overlap"] += union_prefix[hi]-union_prefix[lo]
    totals["any_pillar"] = hit["branch_or_day"]*DAYS + totals["month"] - totals["overlap"]
    return {"minutes": minutes, "daily": daily, "calendar": dict(totals),
            "all_pct": {k: percentage(totals[k], TOTAL) for k in ("month", "year", "overlap", "any_pillar")}}


def results():
    rows, metadata = table_rows()
    # 当地午夜八字按同一日期变更日干，时支仍为子。独立检查六十个日序。
    for i in range(60):
        assert gc.hour_ganzhi_of(gc.ganzhi_pair(i)[0], 23) != gc.hour_ganzhi_of(gc.ganzhi_pair((i+1)%60)[0], 0)
    events = checked_windows(rows)
    names = [name for name, _, _ in gc.TWELVE_JIE]
    summaries = {name: aggregate([r for r in events if r["term"] == name]) for name in names}
    assert all(summary["n"] == 201 for summary in summaries.values())
    all_jie = aggregate(events)
    rounding = [rounded(events, m) for m in (1, 5, 15, 30, 60)]
    assert rounding[-1]["calendar"]["month"] == sum(row["rounded_hour_error_seconds"] for row in events)
    res = {"source": metadata, "endpoint_pairs_checked": 4*len(events), "all_jie": all_jie,
           "by_jie": summaries, "rounding": rounding}
    stream = io.StringIO()
    writer = csv.DictWriter(stream, fieldnames=tuple(events[0]), lineterminator="\n")
    writer.writeheader()
    writer.writerows(events)
    return res, stream.getvalue()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--write", type=Path, metavar="DIR", help="写入指定目录的逐节明细与汇总")
    mode.add_argument("--check", type=Path, metavar="DIR", help="逐字节比对指定目录的逐节明细与汇总")
    args = parser.parse_args()
    if not __debug__:
        parser.error("复核依赖断言，请勿使用 -O")
    res, details = results()
    files = {"calendar-windows.csv": details,
             "calendar-summary.json": json.dumps(res, ensure_ascii=False, indent=2)+"\n"}
    print("月界分歧秒数", res["all_jie"]["seconds"], "全部秒数", TOTAL)
    for row in res["rounding"]:
        print(row["minutes"], "分钟，换时支占比", row["daily"]["branch"]["disagree_pct"],
              "%，至少一柱变化占比", row["all_pct"]["any_pillar"], "%")
    folder = args.write or args.check
    for name, data in files.items():
        if folder is None:
            break
        if args.write:
            folder.mkdir(exist_ok=True, parents=True)
        p = folder / name
        if args.write:
            p.write_bytes(data.encode("utf-8"))
        if not p.is_file() or p.read_bytes() != data.encode("utf-8"):
            parser.error(f"{name} 与复算结果不一致或缺失")
        print(name, hash_bytes(p.read_bytes()))
    print("复核通过，交节数", res["all_jie"]["n"], "端点对", res["endpoint_pairs_checked"])


if __name__ == "__main__":
    main()
