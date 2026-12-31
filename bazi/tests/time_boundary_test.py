# -*- coding: utf-8 -*-
"""时间边界正确性批：交节瞬间分柱／四态歧义／DST 归一／真太阳时标准经线／表外回退。

断言口径（规格 §A–§D）：
  · instant 口径：交节瞬间前后 ±1 分钟／±1 小时／±1 天，年柱、月柱按瞬间翻转；
  · 四态：minute 落在 ±1 分钟内、unknown 落在当日窗内 → boundary_certainty=ambiguous，
    带 before／after 两候选；确定柱不置空；
  · DST：America/New_York 1988-06-15 15:30（EDT）→ 标准时 14:30 EST，
    standard_offset_min=-300、dst_min=60，发 dst_normalized；
  · 真太阳时标准经线＝标准偏移×15°，输出 standard_offset_min；
  · 表外年份（1800）回退 Meeus，precision=approx_meeus，发 solar_term_precision_approx。

本测试只验机械口径，不评吉凶；不是现实预测命中率证据。
main() 式，由根 bridge_test.py 以独立子进程运行（同两科同名 yishu_core 包隔离口径）。
"""
from __future__ import annotations

import sys
from argparse import Namespace
from datetime import datetime, timedelta
from pathlib import Path

DISC = Path(__file__).resolve().parents[1]
for _p in (str(DISC / "scripts"), str(DISC / "core")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from yishu_core.runtime import force_utf8_stdio  # noqa: E402
from chart import _boundary_ambiguities, _in_window, chart, chart_from_normalized  # noqa: E402
from input_normalize import birth_side_of_boundary, normalize_cli  # noqa: E402
from true_solar import compute_apparent  # noqa: E402


def _year_gz(dt_str: str, boundary: str = "instant") -> str:
    return chart("t", datetime_str=dt_str, gender="男", boundary=boundary)["pillars"]["year"]["ganzhi"]


def _month_gz(dt_str: str, boundary: str = "instant") -> str:
    return chart("t", datetime_str=dt_str, gender="男", boundary=boundary)["pillars"]["month"]["ganzhi"]


def test_instant_flip() -> list[str]:
    fails: list[str] = []
    # 1988 立春表内瞬间 22:42:49（北京时间）。
    # ±1 分钟：22:42（前 49s）丁卯；22:43（后 11s）戊辰。
    if _year_gz("1988-02-04 22:42") != "丁卯":
        fails.append("±1min：立春前 49s 年柱应为丁卯")
    if _year_gz("1988-02-04 22:43") != "戊辰":
        fails.append("±1min：立春后 11s 年柱应为戊辰")
    # ±1 小时：01:42 前一日侧 → 丁卯；次日 01:43 后 → 戊辰。
    if _year_gz("1988-02-04 01:42") != "丁卯":
        fails.append("±1h：立春前一年侧年柱应为丁卯")
    if _year_gz("1988-02-05 01:43") != "戊辰":
        fails.append("±1h：立春后一年侧年柱应为戊辰")
    # ±1 天：前一日 / 后一日。
    if _year_gz("1988-02-03 22:43") != "丁卯":
        fails.append("±1day：立春前一日年柱应为丁卯")
    if _year_gz("1988-02-05 22:43") != "戊辰":
        fails.append("±1day：立春后一日年柱应为戊辰")
    # 月柱同边界：前癸丑、后甲寅。
    if _month_gz("1988-02-04 22:42") != "癸丑":
        fails.append("±1min：立春前月柱应为癸丑")
    if _month_gz("1988-02-04 22:43") != "甲寅":
        fails.append("±1min：立春后月柱应为甲寅")
    return fails


def test_ambiguity() -> list[str]:
    fails: list[str] = []
    # minute：距瞬间 11s，落入 ±1min 窗 → 歧义，两候选齐备。
    d = chart("t", datetime_str="1988-02-04 22:43", gender="男")
    pol = d["calendar_policy"]
    if pol["boundary_certainty"] != "ambiguous":
        fails.append("minute 近交节：应判 ambiguous")
    year_amb = [a for a in pol["boundary_ambiguities"] if a["kind"] == "year"]
    if not year_amb or year_amb[0]["candidates"]["before"]["ganzhi"] != "丁卯" \
            or year_amb[0]["candidates"]["after"]["ganzhi"] != "戊辰":
        fails.append("minute 歧义：年柱两候选应为 丁卯/戊辰")
    month_amb = [a for a in pol["boundary_ambiguities"] if a["kind"] == "month"]
    if not month_amb or month_amb[0]["candidates"]["before"]["ganzhi"] != "癸丑" \
            or month_amb[0]["candidates"]["after"]["ganzhi"] != "甲寅":
        fails.append("minute 歧义：月柱两候选应为 癸丑/甲寅")
    # unknown：只给日期，交节落在当日 → 日窗内歧义，确定的日柱不置空。
    class _Ns:
        datetime = None
        date = "1988-02-04"
        hour_branch = None
        period = None
        calendar = "solar"
        lunar = None
        leap = False
        longitude = None
        gender = "男"
        question = "t"
        utc_offset = None
        tz = None

    norm = normalize_cli(_Ns(), question="t")
    d2 = chart_from_normalized(norm)
    if d2["calendar_policy"]["boundary_certainty"] != "ambiguous":
        fails.append("unknown 近交节：应判 ambiguous")
    if not d2["pillars"].get("day", {}).get("ganzhi"):
        fails.append("unknown 歧义：日柱为确定柱，不得置空")
    # analyze 层：unknown 与边界歧义叠加时仍须透出候选与未决理由，不静默取一边。
    from analyze import analyze as _analyze  # noqa: PLC0415
    cc = _analyze(d2)["conclusion"]
    if not cc.get("candidates"):
        fails.append("unknown 边界歧义：analyze 须透出两候选")
    if not cc.get("undetermined_reason"):
        fails.append("unknown 边界歧义：须写 undetermined_reason")
    return fails


def test_jie_windows() -> list[str]:
    from analyze import analyze  # noqa: PLC0415
    from bazi_factors.qianli import PROFILE  # noqa: PLC0415

    fails: list[str] = []

    def check(data: dict, fields: list[str]) -> None:
        stamp = data["birth"]["datetime"]
        policy = data["calendar_policy"]
        rows = policy["boundary_ambiguities"]
        if [row["kind"] for row in rows] != fields or policy["boundary_certainty"] != (
                "ambiguous" if fields else "certain"):
            fails.append(f"{stamp} 应有候选 {fields}，实得 {rows}")
        for row in rows:
            if row["candidates"]["before"] == row["candidates"]["after"]:
                fails.append(f"{stamp} 交节前后候选重复")
        for profile in (None, PROFILE):
            result = analyze(data, profile, year=max(2026, int(stamp[:4]) + 1))
            conclusion = result["conclusion"]
            if fields:
                if (result.get("dayun") or conclusion.get("dayun") or conclusion.get("liunian")
                        or conclusion["strength"].get("available")
                        or not conclusion.get("undetermined_reason")
                        or [c["kind"] for c in conclusion.get("candidates", [])] != fields):
                    fails.append(f"{stamp} {profile} 交节受限字段或候选有误")
            elif len(result.get("dayun") or []) != 8:
                fails.append(f"{stamp} {profile} 交节窗外应正常排运")

    for day, branch, fields in (
        ("1995-02-04", "申", ["year", "month"]), ("1995-02-04", "未", []),
        ("1991-09-08", "午", ["month"]), ("1991-09-08", "巳", []),
        ("1996-07-07", "寅", ["month"]),  # 小暑 04:00:00，恰为代表时刻。
        ("1993-06-06", "子", ["month"]),  # 芒种 00:15:13。
        ("1994-11-07", "子", ["month"]), ("1994-11-08", "子", []),  # 立冬 23:35:36。
        ("1998-05-06", "子", []), ("1998-05-06", "丑", ["month"]),  # 立夏 01:03:10。
    ):
        args = Namespace(datetime=None, date=day, hour_branch=branch, period=None,
                         gender="男", longitude=None)
        check(chart_from_normalized(normalize_cli(args, question="t")), fields)

    for stamp, fields in (("1991-12-07 22:56", ["month"]), ("1990-02-04 10:14", ["year", "month"])):
        for delta in range(-2, 3):
            dt = datetime.fromisoformat(stamp) + timedelta(minutes=delta)
            check(chart(datetime_str=dt.strftime("%Y-%m-%d %H:%M"), gender="男"),
                  fields if abs(delta) <= 1 else [])
    check(chart(datetime_str="1991-12-07 22:56", gender="男", boundary="day"), ["month"])
    # 表内两源分别落在相邻时辰。补候选后仍用主源时刻、主源前后两柱。
    def branch_chart(date, branch, boundary="instant"):
        args = Namespace(datetime=None, date=date, hour_branch=branch, period=None,
                         gender="男", longitude=None)
        norm = normalize_cli(args, question="t")
        norm.boundary = boundary
        return chart_from_normalized(norm)

    for date, first, second, stamp, fields in (
        ("2045-10-08", "寅", "卯", "04:59:56", ["month"]),
        ("2056-04-04", "辰", "巳", "08:59:13", ["month"]),
        ("2100-02-04", "丑", "寅", "02:59:45", ["year", "month"]),
    ):
        source, alternate = branch_chart(date, first), branch_chart(date, second)
        check(source, fields)
        check(alternate, fields)
        rows = source["calendar_policy"]["boundary_ambiguities"]
        more = alternate["calendar_policy"]["boundary_ambiguities"]
        if (any("校核源" in row["reason"] for row in rows)
                or any("仅校核源" not in row["reason"] or row["instant"] != f"{date} {stamp}"
                       for row in more)
                or [row["candidates"] for row in rows] != [row["candidates"] for row in more]):
            fails.append(f"{date} 主源与校核源的候选或说明有误")
        if branch_chart(date, second, "day")["calendar_policy"]["boundary_ambiguities"]:
            fails.append(f"{date} day 口径不应扩大歧义窗口")
    # 寒露校核源 05:00:43，05:01 已离主源 64 秒，仍应确定。
    check(chart(datetime_str="2045-10-08 05:00", gender="男"), ["month"])
    check(chart(datetime_str="2045-10-08 05:01", gender="男"), [])
    check(chart(datetime_str="2026-02-04 04:02", gender="男"), ["year", "month"])
    # 交节恰在时辰分界只落入新时辰，首秒和末秒均覆盖。
    center = datetime(1995, 2, 4, 16)
    for seconds, hit in ((-3601, False), (-3600, True), (3599, True), (3600, False)):
        if _in_window("branch", center, center + timedelta(seconds=seconds))[0] != hit:
            fails.append(f"申时边界相差 {seconds} 秒，应命中={hit}")
    return fails


def test_season_windows() -> list[str]:
    from analyze import analyze  # noqa: PLC0415
    from bazi_factors.qianli import PROFILE  # noqa: PLC0415

    fails: list[str] = []

    def branch(day, name):
        args = Namespace(datetime=None, date=day, hour_branch=name, period=None,
                         gender="男", longitude=None)
        return chart_from_normalized(normalize_cli(args, question="季令"))

    # 1984 立春前十八日的切点为 01-17 23:18:44；立夏前十八日为 04-17 15:50:57。
    for data, expected in (
        (chart(datetime_str="1984-01-17 00:59"), "水"), (chart(datetime_str="1984-01-17 23:59"), "土"),
        (branch("1984-01-17", "子"), None), (branch("1984-01-18", "子"), "土"),
        (branch("1984-04-17", "子"), None), (branch("1984-04-17", "申"), None),
        (branch("1984-04-17", "未"), "木"), (branch("1984-04-17", "酉"), "土"),
        (chart(datetime_str="1990-01-17 10:13"), "水"), (chart(datetime_str="1990-01-17 10:14"), "土"),
        (chart(datetime_str="1800-01-17 07:33"), None), (chart(datetime_str="1800-01-17 07:55"), "土"),
    ):
        strength = analyze(data, PROFILE)["strength"]
        if strength["season"] != expected or (expected is None and strength["strength"] != "未定"):
            fails.append(f"{data['birth']['datetime']} 季令实得 {strength['season']}，应为 {expected}")

    data = branch("1984-04-17", "申")
    for hour, expected in ((15, "after"), (16, None), (17, "before")):
        boundary = datetime(1984, 4, 17, hour)
        if birth_side_of_boundary(data, boundary) != expected:
            fails.append(f"申时半开区间遇 {hour} 时分界，归属错误")
        if birth_side_of_boundary(data, boundary, approximate=True) is not None:
            fails.append(f"申时与 {hour} 时表外分界容差相交，应待定")

    # 北京 23:18 在东京已是次日 00:18，只有次日的子时跨界。
    for day, expected in (("1984-01-17", "before"), ("1984-01-18", None)):
        data = branch(day, "子")
        data["time_input"] = {"calendar": "solar", "time_base": {"tz": "Asia/Tokyo"}}
        if birth_side_of_boundary(data, datetime(1984, 1, 17, 23, 18, 44)) != expected:
            fails.append(f"东京 {day} 子时出生窗口错误")
    return fails


def test_dst_and_sun() -> list[str]:
    fails: list[str] = []
    from time_tz import normalize_to_beijing, resolve_zone  # noqa: PLC0415

    zi = resolve_zone("America/New_York")
    res = normalize_to_beijing(datetime(1988, 6, 15, 15, 30), zi)
    if res["standard_offset_min"] != -300:
        fails.append(f"DST：标准偏移应为 -300 分钟，实得 {res['standard_offset_min']}")
    if res["dst_min"] != 60:
        fails.append(f"DST：应回拨 60 分钟，实得 {res['dst_min']}")
    if res["beijing_dt"].strftime("%Y-%m-%d %H:%M") != "1988-06-16 03:30":
        fails.append(f"DST：归一北京时刻应为 1988-06-16 03:30，实得 {res['beijing_dt']}")
    # 真太阳时：标准经线＝标准偏移×15°；standard_offset_min 透出。
    ts = compute_apparent(datetime(1988, 6, 15, 15, 30), 116.4, 8.0)
    if ts.standard_offset_min != 480.0:
        fails.append("真太阳时：standard_offset_min 应为 480")
    if abs(ts.standard_meridian_deg - 120.0) > 1e-9:
        fails.append("真太阳时：标准经线应为 120°（标准偏移 8×15）")
    # 立春 15:12:51 北京时折到加尔各答为 12:42:51，当地午时跨界，未时不跨。
    for hour, expected in ((12, ["year", "month"]), (14, [])):
        civil = datetime(1995, 2, 4, hour)
        rows = _boundary_ambiguities(civil + timedelta(hours=2, minutes=30), "branch", "instant",
                                     civil_dt=civil, tz="Asia/Kolkata")
        if [row["kind"] for row in rows] != expected:
            fails.append(f"半小时时区：加尔各答 {civil} 的交节候选有误")
    # 小寒折到加尔各答跨 03:00，小暑折到纽约跨当地午夜。仅第二侧附校核源说明。
    for zone, precision, times, offset in (
        ("Asia/Kolkata", "branch", [datetime(2020, 1, 6, h) for h in (2, 4, 6)], timedelta(minutes=150)),
        ("America/New_York", "unknown", [datetime(2076, 7, d) for d in (5, 6, 7)], timedelta(hours=12)),
    ):
        for i, civil in enumerate(times):
            rows = _boundary_ambiguities(civil + offset, precision, "instant", civil_dt=civil, tz=zone)
            if ([row["kind"] for row in rows] != (["month"] if i < 2 else [])
                    or any(("仅校核源" in row["reason"]) != (i == 1) for row in rows)):
                fails.append(f"{zone} {civil} 两源跨界的当地交节候选有误")
    return fails


def test_approx_fallback() -> list[str]:
    from yishu_core.ganzhi_calendar import qualified_term  # noqa: PLC0415

    fails: list[str] = []
    d = chart("t", datetime_str="1800-03-06 08:00", gender="男")
    moment = d["calendar_policy"]["moment"]
    if moment.get("solar_term_precision") != "approx_meeus":
        fails.append("表外年份：节气精度应标 approx_meeus")
    if moment.get("solar_term_warning") != "solar_term_precision_approx":
        fails.append("表外年份：应挂 solar_term_precision_approx 警告码")
    instant = qualified_term(1800, "立春")["instant"]
    for minutes in (-16, -15, 0, 15, 16):
        rows = _boundary_ambiguities(instant + timedelta(minutes=minutes), "minute", "instant")
        if [row["kind"] for row in rows] != (["year", "month"] if abs(minutes) <= 15 else []):
            fails.append(f"表外立春相差 {minutes} 分钟：仅 ±15 分钟内存在年月候选")
    return fails


def main() -> int:
    force_utf8_stdio()
    fails: list[str] = []
    for label, fn in (("instant 翻转", test_instant_flip),
                      ("四态歧义", test_ambiguity),
                      ("时辰与整分交节", test_jie_windows),
                      ("四立前十八日", test_season_windows),
                      ("DST 与真太阳时", test_dst_and_sun),
                      ("表外回退", test_approx_fallback)):
        part = fn()
        fails.extend(f"[{label}] {x}" for x in part)
    if fails:
        for f in fails:
            print("×", f)
        return 1
    print("√ 时间边界：交节瞬间翻转／四态歧义／两口径时辰与整分交节／DST 归一／标准经线／表外回退全部通过")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
