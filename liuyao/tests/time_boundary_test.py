# -*- coding: utf-8 -*-
"""时间边界正确性批（六爻侧）：交节瞬间分柱／四态歧义／日界子时／可复现／回退精度。

断言口径（规格 §E/§F/§G，与八字侧 time_boundary_test 同一标准）：
  · instant 口径：立春／芒种／大雪三个「节」，交节瞬间前后 ±1 分钟／±1 小时／±1 天，
    年柱、月柱按瞬间翻转；三个「中气」（雨水／春分／大暑）±1 小时四柱不变；
  · 四态：date／branch／unknown 落进交节不确定窗 → boundary_certainty=ambiguous，
    带 before／after 两候选；确定柱（日柱）不置空；
  · day 口径（交节日整日切换）无古籍明文，analyze 须挂 boundary_day_no_source；
  · 表外年份（1800）回退 Meeus，precision=approx_meeus，挂 solar_term_precision_approx；
  · 同一输入两次装配逐字节一致；夜子（23:00–23:59）默认属当日。

本测试只验机械口径，不评吉凶；分数是古籍案例对齐分，不是现实预测命中率证据。
main() 式，由根 bridge_test.py 以独立子进程运行（两科同名 yishu_core 包隔离口径）。
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

DISC = Path(__file__).resolve().parents[1]
for _p in (str(DISC / "scripts"), str(DISC / "core"), str(DISC)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from yishu_core.runtime import force_utf8_stdio  # noqa: E402
from chart import chart  # noqa: E402


def _chart(datetime_str: str, certainty: str | None = None,
            boundary: str | None = None, hour: int | None = None) -> dict:
    return chart("manual", "t", yao="7,7,7,7,7,7", datetime_str=datetime_str,
                 hour=hour, boundary=boundary, certainty=certainty)


def _pills(d: dict) -> dict:
    t = d["divination_time"]
    return {"year": t["year_stem_branch"], "month": t["month_stem_branch"],
            "day": t["day_stem_branch"]}


def test_instant_flip() -> list[str]:
    fails: list[str] = []
    # 立春 1988-02-04 22:42:49（表内瞬间）：前 丁卯/癸丑，后 戊辰/甲寅。
    cases = [
        ("1988-02-04 22:41", "丁卯", "癸丑"),
        ("1988-02-04 22:43", "戊辰", "甲寅"),
        ("1988-02-04 21:42", "丁卯", "癸丑"),
        ("1988-02-04 23:42", "戊辰", "甲寅"),
        ("1988-02-03 22:42", "丁卯", "癸丑"),
        ("1988-02-05 22:42", "戊辰", "甲寅"),
    ]
    for dt, y, m in cases:
        got = _pills(_chart(dt))
        if got["year"] != y or got["month"] != m:
            fails.append(f"立春 {dt}：年/月柱应为 {y}/{m}，实得 {got['year']}/{got['month']}")
    # 芒种 1988-06-05 19:14:53：年柱不变（戊辰），月建前 丁巳、后 戊午。
    if _pills(_chart("1988-06-05 18:14"))["month"] != "丁巳":
        fails.append("芒种 −1h：月建应为丁巳")
    if _pills(_chart("1988-06-05 20:14"))["month"] != "戊午":
        fails.append("芒种 +1h：月建应为戊午")
    # 大雪 1988-12-07 05:34:28：年柱不变（戊辰），月建前 癸亥、后 甲子。
    if _pills(_chart("1988-12-07 04:34"))["month"] != "癸亥":
        fails.append("大雪 −1h：月建应为癸亥")
    if _pills(_chart("1988-12-07 06:34"))["month"] != "甲子":
        fails.append("大雪 +1h：月建应为甲子")
    return fails


def test_minute_state_candidates_split() -> list[str]:
    """minute 态（距交节 <1 分钟、交节秒数非零）：月建候选必须前后不同侧。

    1988 立春瞬间 22:42:49（秒非零）。旧实现把交节串回解析到分钟边界，
    两侧算出同一月柱（癸丑/癸丑）；秒精度对象下 before=癸丑、after=甲寅。
    覆盖 prev 分支（节前 22:42:00）与 after 分支（节后 22:43:00）。
    """
    fails: list[str] = []
    cases = [
        ("1988-02-04 22:42", "丁卯", "癸丑"),   # 节前 49 秒，prev 侧
        ("1988-02-04 22:43", "戊辰", "甲寅"),   # 节后 11 秒，after 侧
    ]
    for dt, y, m in cases:
        ch = _chart(dt)
        pol = ch["calendar_policy"]
        ma = _amb(pol["boundary_ambiguities"], "month")
        ya = _amb(pol["boundary_ambiguities"], "year")
        if not ma:
            fails.append(f"minute {dt}：月建歧义条目缺失")
            continue
        b, a = ma["candidates"]["before"]["ganzhi"], ma["candidates"]["after"]["ganzhi"]
        if b == a:
            fails.append(f"minute {dt}：月建候选塌同侧（{b}），应为不同侧")
        if b != "癸丑" or a != "甲寅":
            fails.append(f"minute {dt}：月建候选应为 癸丑/甲寅，实得 {b}/{a}")
        if not ya or ya["candidates"]["before"]["ganzhi"] != "丁卯" \
                or ya["candidates"]["after"]["ganzhi"] != "戊辰":
            fails.append(f"minute {dt}：年柱候选应为 丁卯/戊辰")
        if ":" not in ma["instant"].split(" ")[-1] or ma["instant"].count(":") != 2:
            fails.append(f"minute {dt}：交节瞬间未表达秒精度：{ma['instant']}")
        got = _pills(ch)
        if got["year"] != y or got["month"] != m:
            fails.append(f"minute {dt}：四柱应为 {y}/{m}，实得 {got['year']}/{got['month']}")
    return fails


def test_middle_qi_stable() -> list[str]:
    """中气不换月支：±1 小时四柱应保持一致。"""
    fails: list[str] = []
    qi = [("1988-02-19 17:35", "1988-02-19 19:35"),
          ("1988-03-20 16:38", "1988-03-20 18:38"),
          ("1988-07-22 21:51", "1988-07-22 23:51")]
    for a, b in qi:
        pa, pb = _pills(_chart(a)), _pills(_chart(b))
        if pa != pb:
            fails.append(f"中气 ±1h 翻转：{a} {pa} ≠ {b} {pb}")
    return fails


def _amb(pl: list[dict], kind: str) -> dict | None:
    return next((a for a in pl if a["kind"] == kind), None)


def test_ambiguity() -> list[str]:
    fails: list[str] = []
    # date 态：仅日期（案例无时辰，锚点正午合成），交节落在当日 → 日窗歧义。
    d = _chart("1988-02-04 12:00", certainty="date")
    pol = d["calendar_policy"]
    if pol["boundary_certainty"] != "ambiguous":
        fails.append("date 近交节：应判 ambiguous")
    ya = _amb(pol["boundary_ambiguities"], "year")
    ma = _amb(pol["boundary_ambiguities"], "month")
    if not ya or ya["candidates"]["before"]["ganzhi"] != "丁卯" \
            or ya["candidates"]["after"]["ganzhi"] != "戊辰":
        fails.append("date 歧义：年柱两候选应为 丁卯/戊辰")
    if not ma or ma["candidates"]["before"]["ganzhi"] != "癸丑" \
            or ma["candidates"]["after"]["ganzhi"] != "甲寅":
        fails.append("date 歧义：月建两候选应为 癸丑/甲寅")
    if not _pills(d)["day"]:
        fails.append("date 歧义：日柱为确定柱，不得置空")
    # branch 态：仅知时辰（23 点窗），交节瞬间落在两小时窗内 → 歧义。
    db = _chart("1988-02-04 23:00", certainty="branch", hour=23)
    if db["calendar_policy"]["boundary_certainty"] != "ambiguous":
        fails.append("branch 近交节：应判 ambiguous")
    # unknown 态：与 date 同窗（当日全天）→ 歧义。
    du = _chart("1988-02-04 12:00", certainty="unknown")
    if du["calendar_policy"]["boundary_certainty"] != "ambiguous":
        fails.append("unknown 近交节：应判 ambiguous")
    # analyze 层：歧义盘须透 JIEQI_MONTH_AMBIGUOUS 告警，不静默取一边。
    from analyze import analyze as _analyze  # noqa: PLC0415
    codes = {w["code"] for w in _analyze(d)["warnings"]}
    if "JIEQI_MONTH_AMBIGUOUS" not in codes:
        fails.append("歧义盘：analyze 须挂 JIEQI_MONTH_AMBIGUOUS")
    return fails


def test_day_caliber_warning() -> list[str]:
    fails: list[str] = []
    d = _chart("1988-02-04 22:43", boundary="day")
    if d["calendar_policy"]["boundary"] != "day":
        fails.append("day 口径：boundary 须回显 day")
    from analyze import analyze as _analyze  # noqa: PLC0415
    codes = {w["code"] for w in _analyze(d)["warnings"]}
    if "boundary_day_no_source" not in codes:
        fails.append("day 口径：analyze 须挂 boundary_day_no_source")
    return fails


def test_day_caliber_table_instant() -> list[str]:
    """day 口径也取表内真值时刻：与 instant 路径共用同一张表，不回退 Meeus 自算。"""
    fails: list[str] = []
    day = _chart("2024-02-04 15:00", boundary="day")
    inst = _chart("2024-02-04 15:00", boundary="instant")
    dm, im = day["calendar_policy"]["moment"], inst["calendar_policy"]["moment"]
    # 立春（年界）真值时刻两条路径必须一致。
    if dm["li_chun_instant"] != im["li_chun_instant"]:
        fails.append(f"day/instant 立春时刻不一致：{dm['li_chun_instant']} ≠ {im['li_chun_instant']}")
    # day 口径当前所据之节（立春）报出的 instant 必须是表内秒级真值 16:26:53，precision=table。
    if dm["month_jie_instant"] != "2024-02-04 16:26:53":
        fails.append(f"day 口径月节时刻应取表内 16:26:53，实得 {dm['month_jie_instant']}")
    if dm["solar_term_precision"] != "table":
        fails.append(f"day 口径表内年份 precision 应为 table，实得 {dm['solar_term_precision']}")
    blob = json.dumps(day["calendar_policy"], ensure_ascii=False)
    if "meeus_day" in blob:
        fails.append("day 口径产物不得出现规格外枚举 meeus_day")
    return fails


def test_approx_fallback() -> list[str]:
    fails: list[str] = []
    d = _chart("1800-03-06 08:00")
    moment = d["calendar_policy"]["moment"]
    if moment.get("solar_term_precision") != "approx_meeus":
        fails.append(f"表外年份：节气精度应标 approx_meeus，实得 {moment.get('solar_term_precision')}")
    if moment.get("solar_term_warning") != "solar_term_precision_approx":
        fails.append("表外年份：应挂 solar_term_precision_approx 警告码")
    return fails


def test_reproducible_and_zi_window() -> list[str]:
    fails: list[str] = []
    # 同一输入两次装配逐字节一致。
    r1 = json.dumps(_chart("2024-06-14 23:00"), ensure_ascii=False, sort_keys=True)
    r2 = json.dumps(_chart("2024-06-14 23:00"), ensure_ascii=False, sort_keys=True)
    if r1 != r2:
        fails.append("同输入两次装配不一致（可复现性）")
    # 夜子 23:00 默认属当日（己酉）；晨子 00:00 入次日（庚戌）。
    if _pills(_chart("2024-06-14 23:00"))["day"] != "己酉":
        fails.append("夜子默认口径：23:00 日柱应为当日己酉")
    if _pills(_chart("2024-06-15 00:00"))["day"] != "庚戌":
        fails.append("晨子口径：00:00 日柱应为庚戌")
    return fails


def main() -> int:
    force_utf8_stdio()
    fails: list[str] = []
    for label, fn in (("instant 翻转", test_instant_flip),
                      ("中气稳定", test_middle_qi_stable),
                      ("四态歧义", test_ambiguity),
                      ("minute 态候选分侧", test_minute_state_candidates_split),
                      ("day 口径告警", test_day_caliber_warning),
                      ("day 口径表内时刻", test_day_caliber_table_instant),
                      ("表外回退", test_approx_fallback),
                      ("可复现与子时窗", test_reproducible_and_zi_window)):
        fails.extend(f"[{label}] {x}" for x in fn())
    if fails:
        for f in fails:
            print("×", f)
        return 1
    print("√ 时间边界：交节瞬间翻转／中气稳定／四态歧义／day 告警／表外回退／可复现全部通过")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
