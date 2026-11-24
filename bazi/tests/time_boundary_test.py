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
from datetime import datetime
from pathlib import Path

DISC = Path(__file__).resolve().parents[1]
for _p in (str(DISC / "scripts"), str(DISC / "core")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from yishu_core.runtime import force_utf8_stdio  # noqa: E402
from chart import chart  # noqa: E402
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
    from input_normalize import normalize_cli  # noqa: PLC0415
    from chart import chart_from_normalized  # noqa: PLC0415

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
    return fails


def test_approx_fallback() -> list[str]:
    fails: list[str] = []
    d = chart("t", datetime_str="1800-03-06 08:00", gender="男")
    moment = d["calendar_policy"]["moment"]
    if moment.get("solar_term_precision") != "approx_meeus":
        fails.append("表外年份：节气精度应标 approx_meeus")
    if moment.get("solar_term_warning") != "solar_term_precision_approx":
        fails.append("表外年份：应挂 solar_term_precision_approx 警告码")
    return fails


def main() -> int:
    force_utf8_stdio()
    fails: list[str] = []
    for label, fn in (("instant 翻转", test_instant_flip),
                      ("四态歧义", test_ambiguity),
                      ("DST 与真太阳时", test_dst_and_sun),
                      ("表外回退", test_approx_fallback)):
        part = fn()
        fails.extend(f"[{label}] {x}" for x in part)
    if fails:
        for f in fails:
            print("×", f)
        return 1
    print("√ 时间边界：交节瞬间翻转／四态歧义／DST 归一／标准经线／表外回退全部通过")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
