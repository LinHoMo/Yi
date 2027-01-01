"""核验交节窗口、取整敏感性及匿名钟面频数下的日界可辨性。离线，默认不写文件。"""
from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import re
import sys
from collections import Counter
from datetime import datetime, timedelta
from pathlib import Path

sys.dont_write_bytecode = True
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

HERE = Path(__file__).resolve().parent
ROOT = next(p for p in HERE.parents if (p / "kernel/data/solar_terms/solar_terms_table.json").is_file())
CORE = ROOT / "bazi/core"
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(CORE))
from study_common import check_rejection, loads, require  # noqa: E402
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


CLOCK_LIMIT = 1024 * 1024
CLOCK_KEYS = {"clock", "count", "offsets", "round_min", "error_min"}
ANCHOR = datetime(2026, 2, 19)  # 合成日期。日时柱是否相同不依赖选定的日序原点。


def clock_bins(rows):
    require(isinstance(rows, list) and 1 <= len(rows) <= 4096, "钟面频数表须有 1 至 4096 行")
    seen = set()
    for i, row in enumerate(rows):
        where = f"第 {i+1} 行"
        require(isinstance(row, dict) and row.keys() == CLOCK_KEYS, where + "钟面字段缺失或多余")
        clock, count, offsets = row["clock"], row["count"], row["offsets"]
        width, error = row["round_min"], row["error_min"]
        require(isinstance(clock, str) and re.fullmatch(r"(?:[01][0-9]|2[0-3]):[0-5][0-9]", clock),
                where + "仅接受 HH:MM")
        minute = int(clock[:2])*60 + int(clock[3:])
        require(type(count) is int and 1 <= count <= 10**9, where + "频数超界")
        require(isinstance(offsets, list) and 1 <= len(offsets) <= 4 and
                all(type(z) is int and -720 <= z <= 840 for z in offsets)
                and len(set(offsets)) == len(offsets), where + "须给出 1 至 4 个不同 UTC 偏移分钟数")
        require(type(width) is int and width in (0, 1, 5, 15, 30, 60) and
                (not width or minute % width == 0), where + "取整宽度无效或钟面未对齐")
        require(type(error) is int and 0 <= error <= 120, where + "钟差须为 0 至 120 分钟")
        key = minute, tuple(sorted(offsets)), width, error
        require(key not in seen, where + "重复分组，请先合计频数")
        seen.add(key)
        yield count, [(minute + 480 - z)*60 for z in offsets], width, error


def possible_hours(centers, width, error):
    # 日、时柱在每个整点间不变。保留跨日的小时序号，不把 00:00 折回同一天。
    # 取整半格向上，零宽度表示截到分钟。区间右端不含，故减一秒再整除。
    lo = -width*30 - error*60
    hi = (width*30 if width else 60) + error*60
    return {h for c in centers for h in range((c+lo)//3600, (c+hi-1)//3600 + 1)}


def clock_audit(rows):
    from zi_boundary import MODELS, pillars

    bounds = {k: [0, 0] for k in ("recorded", "rounded", "with_error")}
    pairs = {k: [0, 0] for k in ("AB", "AC", "BC")}
    unstable = dict.fromkeys(MODELS, 0)
    cache = {}
    total = multi = eligible = 0
    for count, centers, width, error in clock_bins(rows):
        total += count
        multi += count * (len(centers) > 1)
        support = {"recorded": possible_hours(centers, 0, 0),
                   "rounded": possible_hours(centers, width, 0),
                   "with_error": possible_hours(centers, width, error)}
        inside = {key: {h for h in hours if h % 24 == 23} for key, hours in support.items()}
        for key, candidates in support.items():
            bounds[key][0] += count * (inside[key] == candidates)
            bounds[key][1] += count * bool(inside[key])
        hours = support["with_error"]
        eligible += count * (len(centers) == 1 and inside["with_error"] == hours)
        # 每个候选钟面同时喂给三种口径。禁止配对两种不同的假想真时刻。
        for h in hours:
            if h not in cache:
                t = ANCHOR + timedelta(hours=h)
                cache[h] = {m: pillars(t, m) for m in MODELS}
        for model in MODELS:
            unstable[model] += count * (len({cache[h][model] for h in hours}) > 1)
        for pair, values in pairs.items():
            a, b = pair
            different = {h for h in hours if cache[h][a] != cache[h][b]}
            assert different == inside["with_error"], "口径分歧与纯钟面窗口不符"
            values[0] += count * (different == hours)
            values[1] += count * bool(different)
    return dict(n=total, reference="UTC+08:00 [23:00,24:00)", window_bounds=bounds,
                multiple_offsets=multi, unique_offset_always_in_window=eligible,
                day_hour_unstable=unstable, pair_disagreement_bounds=pairs,
                scope="calendar_only", real_world_gain="not_established")


def read_clocks(path):
    with path.open("rb") as stream:
        data = stream.read(CLOCK_LIMIT + 1)
    require(len(data) <= CLOCK_LIMIT, "钟面频数表超过 1 MiB")
    return clock_audit(loads(data.decode("utf-8-sig")))


def clock_selftest():
    from zi_boundary import pillars

    # 用普通日序和钟面算出日时编码，遍历六十日，核对合成原点与配对差异。
    for i in range(60*24):
        t = ANCHOR + timedelta(hours=i)
        day, hour = divmod(i, 24)
        z = int(hour == 23)
        branch = ((hour+1)//2) % 12
        for mode, d, seed in (("A", day, day), ("B", day+z, day+z), ("C", day, day+z)):
            stem = (2*seed + branch) % 10
            assert pillars(t, mode) == (gc.ganzhi_pair(d), gc.HEAVENLY_STEMS[stem] + gc.EARTHLY_BRANCHES[branch])
    base = dict(clock="23:30", count=1, offsets=[480], round_min=0, error_min=0)
    rows = [base, dict(base, clock="23:00", count=2, round_min=60),
            dict(base, clock="00:00", count=4, round_min=60),
            dict(base, clock="23:59", count=8, error_min=1),
            dict(base, clock="00:30", count=16, offsets=[480, 540]),
            dict(base, clock="12:00", count=32)]
    out = clock_audit(rows)
    assert out["n"] == 63 and out["multiple_offsets"] == 16
    assert out["window_bounds"] == dict(recorded=[11, 27], rounded=[9, 31], with_error=[1, 31])
    assert out["day_hour_unstable"] == dict(A=30, B=2, C=30)
    assert out["pair_disagreement_bounds"] == dict(AB=[1, 31], AC=[1, 31], BC=[1, 31])
    assert out["unique_offset_always_in_window"] == 1
    assert clock_audit([dict(base, offsets=[480, 510])])["unique_offset_always_in_window"] == 0
    assert possible_hours([23*3600+30*60], 0, 29) == {23}
    assert possible_hours([0], 1, 0) == {-1, 0}
    bad = [[], [base, base], [base]*4097, [dict(base, offsets=[480, 540]), dict(base, offsets=[540, 480])]]
    bad += [[dict(base, **change)] for change in (
        dict(outcome=1), dict(clock="24:00"), dict(offsets=[]), dict(offsets=[True]),
        dict(offsets=[841]), dict(offsets=[480, 480]), dict(count=False), dict(count=0),
        dict(round_min=60), dict(round_min=True), dict(error_min=-1), dict(error_min=121))]
    rejected = sum(check_rejection(clock_audit, rows) for rows in bad)
    rejected += check_rejection(loads, '[{"count":1,"count":2}]')
    return dict(selftest="ok", calendar_hours=60*24, rejected=rejected, synthetic=out)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--write", type=Path, metavar="DIR", help="写入指定目录的逐节明细与汇总")
    mode.add_argument("--check", type=Path, metavar="DIR", help="逐字节比对指定目录的逐节明细与汇总")
    mode.add_argument("--clock-audit", type=Path, metavar="FILE", help="以 JSON 钟面频数表复核三种日界的可辨性")
    mode.add_argument("--selftest", action="store_true", help="合成钟面频数、纯日历对照与非法输入自检")
    parser.add_argument("--json", action="store_true", help="钟面复核或自检输出紧凑 JSON")
    args = parser.parse_args()
    if not __debug__:
        parser.error("复核依赖断言，请勿使用 -O")
    if args.clock_audit or args.selftest:
        try:
            report = clock_selftest() if args.selftest else read_clocks(args.clock_audit)
        except (ValueError, OSError, RecursionError) as exc:
            parser.error(str(exc))
        print(json.dumps(report, ensure_ascii=False, indent=None if args.json else 2))
        return
    if args.json:
        parser.error("--json 仅适用于 --clock-audit 或 --selftest")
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
