# -*- coding: utf-8 -*-
"""动态应期重排（R1–R5）的常驻回归齿。

对应 `scripts/timing.py::_dynamic_yingqi_order` 的五条结构／题类门控规则：
  R1 用神发动临日辰；R2 疾病独发官鬼；R3 近病次日出空；
  R4 全卦安静旺用被合；R5 行人静用失气。
每条都断言「开档改首位、关档回旧序」，并给一条准入门负例。

重排测试直呼 `_rank_candidates`，月破生扶测试走手动排盘与分析入口。
"""
from __future__ import annotations

import sys
from datetime import datetime
from pathlib import Path

import pytest

_SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
if str(_SCRIPTS) not in sys.path:
    sys.path.insert(0, str(_SCRIPTS))

import timing  # noqa: E402
from analyze import analyze  # noqa: E402
from chart import chart  # noqa: E402
from util import moving_births_use  # noqa: E402

_SWITCHES = ("YI_YINGQI_DYN", "YI_DYN_LINRI", "YI_DYN_DUFA",
             "YI_DYN_CHUXUN", "YI_DYN_JINGHE", "YI_DYN_XINGREN")


def _yao(pos, br, six, moving=False, chg="", world=False, resp=False):
    return {"position": pos, "earthly_branch": br, "six_relation": six,
            "is_moving": moving, "changed_earthly_branch": chg,
            "is_world": world, "is_response": resp}


def _r(lines, empty=None, day="癸丑"):
    return {"original_hexagram": {"yao_lines": lines},
            "empty_branches": empty or [],
            "divination_time": {"day_stem_branch": day}}


def _s2(cls, use, pos, cat="官鬼"):
    return {"question_class": cls,
            "selected_use_god": {"earthly_branch": use, "position": pos},
            "has_use_god_in_hexagram": True,
            "use_god_category": cat}


def _rank(lines, ug, uel, strength, is_empty, day_ganzhi, day_branch, month_branch,
          cls, pos, cat="官鬼", empty=None, is_month_break=False):
    rk = timing._rank_candidates(
        _r(lines, empty, day_ganzhi), ug, uel, strength, is_empty,
        is_month_break, day_branch, month_branch, _s2(cls, ug, pos, cat), "应速")
    return [t for t, _ in rk]


def _clear_switches(monkeypatch):
    for name in _SWITCHES:
        monkeypatch.delenv(name, raising=False)


# ── R1：用神发动、支临日辰 → 发动值日提首 ──────────────────────────
_R1_LINES = [_yao(1, "午", "官鬼", moving=True, chg="未", world=True)]


def test_r1_moving_use_god_on_day_branch_first(monkeypatch):
    _clear_switches(monkeypatch)
    on = _rank(_R1_LINES, "午", "火", "极旺", False, "戊午", "午", "未", "其他", 1)
    assert on[0] == "午日"
    monkeypatch.setenv("YI_DYN_LINRI", "0")
    off = _rank(_R1_LINES, "午", "火", "极旺", False, "戊午", "午", "未", "其他", 1)
    assert off[0] != "午日"
    assert set(on) == set(off)


# ── R2：疾病类、独发官鬼（非用神）→ 独发官鬼值日提首 ────────────────
_R2_LINES = [_yao(2, "寅", "官鬼", moving=True, chg="丑"),
             _yao(5, "酉", "子孙", world=True)]


def test_r2_disease_single_moving_gui_first(monkeypatch):
    _clear_switches(monkeypatch)
    on = _rank(_R2_LINES, "酉", "金", "极弱", False, "庚子", "子", "寅",
               "疾病·近病", 5, "子孙")
    assert on[0] == "寅日"
    monkeypatch.setenv("YI_DYN_DUFA", "0")
    off = _rank(_R2_LINES, "酉", "金", "极弱", False, "庚子", "子", "寅",
                "疾病·近病", 5, "子孙")
    assert off[0] != "寅日"
    assert set(on) == set(off)


def test_r2_non_disease_gate(monkeypatch):
    _clear_switches(monkeypatch)
    out = _rank(_R2_LINES, "酉", "金", "极弱", False, "庚子", "子", "寅",
                "求财", 5, "子孙")
    assert out[0] != "寅日"
    assert "寅日" in out


# ── R3：近病、用神旬空、出旬恰为次日且非用神本支 → 出旬日提首 ─────────
_R3_LINES = [_yao(3, "卯", "妻财", world=True),
             _yao(4, "亥", "子孙", moving=True, chg="申")]


def test_r3_near_illness_next_day_chuxun_first(monkeypatch):
    _clear_switches(monkeypatch)
    on = _rank(_R3_LINES, "卯", "木", "中和", True, "癸丑", "丑", "午",
               "疾病·近病", 3, "妻财", empty=["寅", "卯"])
    assert on[0] == "寅日"
    monkeypatch.setenv("YI_DYN_CHUXUN", "0")
    off = _rank(_R3_LINES, "卯", "木", "中和", True, "癸丑", "丑", "午",
                "疾病·近病", 3, "妻财", empty=["寅", "卯"])
    assert off[0] != "寅日"
    assert set(on) == set(off)


def test_r3_question_class_gate(monkeypatch):
    _clear_switches(monkeypatch)
    out = _rank(_R3_LINES, "卯", "木", "中和", True, "癸丑", "丑", "午",
                "求财", 3, "妻财", empty=["寅", "卯"])
    assert out[0] != "寅日"


# ── R4：全卦安静、用神旺相被合、不空、不临月建 → 冲用神日提首 ────────
_R4_LINES = [_yao(4, "酉", "兄弟", world=True), _yao(3, "辰", "官鬼")]


def test_r4_static_strong_bound_promotes_chong(monkeypatch):
    _clear_switches(monkeypatch)
    on = _rank(_R4_LINES, "酉", "金", "旺", False, "甲辰", "辰", "辰", "其他", 4, "兄弟")
    assert on[0] == "卯日"
    monkeypatch.setenv("YI_DYN_JINGHE", "0")
    off = _rank(_R4_LINES, "酉", "金", "旺", False, "甲辰", "辰", "辰", "其他", 4, "兄弟")
    assert off[0] != "卯日"
    assert set(on) == set(off)


def test_r4_moving_hexagram_gate(monkeypatch):
    _clear_switches(monkeypatch)
    lines = [_yao(4, "酉", "兄弟", world=True),
             _yao(3, "辰", "官鬼", moving=True, chg="丑")]
    out = _rank(lines, "酉", "金", "旺", False, "甲辰", "辰", "辰", "其他", 4, "兄弟")
    assert out[0] != "卯日"


def test_r4_month_branch_gate(monkeypatch):
    _clear_switches(monkeypatch)
    out = _rank(_R4_LINES, "酉", "金", "旺", False, "甲辰", "辰", "酉", "其他", 4, "兄弟")
    assert out[0] != "卯日"


# ── R5：行人归期、用神静而上卦失气 → 冲用神日提首 ──────────────────
_R5_LINES = [_yao(4, "酉", "兄弟", world=True), _yao(3, "辰", "官鬼")]


def test_r5_xingren_static_weak_promotes_chong(monkeypatch):
    _clear_switches(monkeypatch)
    on = _rank(_R5_LINES, "酉", "金", "弱", False, "甲辰", "辰", "午", "行人", 4, "兄弟")
    assert on[0] == "卯日"
    monkeypatch.setenv("YI_DYN_XINGREN", "0")
    off = _rank(_R5_LINES, "酉", "金", "弱", False, "甲辰", "辰", "午", "行人", 4, "兄弟")
    assert off[0] != "卯日"
    assert set(on) == set(off)


def test_r5_question_class_gate(monkeypatch):
    _clear_switches(monkeypatch)
    out = _rank(_R5_LINES, "酉", "金", "弱", False, "甲辰", "辰", "午", "求财", 4, "兄弟")
    assert out[0] != "卯日"


# ── 总闸：关档完整回到旧阶序（含 587 批静旺逢值优先恢复）────────────
def test_master_switch_restores_old_order(monkeypatch):
    _clear_switches(monkeypatch)
    monkeypatch.setenv("YI_YINGQI_DYN", "0")
    r1 = _rank(_R1_LINES, "午", "火", "极旺", False, "戊午", "午", "未", "其他", 1)
    assert r1[0] != "午日"
    r4 = _rank(_R4_LINES, "酉", "金", "旺", False, "甲辰", "辰", "辰", "其他", 4, "兄弟")
    assert r4[0] == "酉日"


@pytest.mark.parametrize("date,lines,kind,active,rescued", [
    ("05-15", "778886", "化绝", True, True),   # 日生原神
    ("05-16", "778886", "化绝", False, True),  # 日合用神
    ("05-17", "778886", "化绝", False, False),
    ("05-17", "778888", None, False, False),
    ("03-16", "787767", "化合", True, True),
    ("03-17", "787767", "化散", False, False),
    ("03-17", "787787", None, False, False),
    ("03-18", "787767", "化合", True, True),
])
def test_static_break_requires_effective_moving_source(date, lines, kind, active, rescued):
    reading = analyze(chart("manual", "回款何时到账？", yao=",".join(lines),
                            datetime_str=f"2026-{date} 12:00"))
    chain = reading["thinking_chain"]
    strength = chain["step3_strength_analysis"]
    changes = chain["step4_change_analysis"]["details"]
    if kind:
        assert len(changes) == 1 and changes[0]["change_type"] == kind
        assert changes[0]["line_role"] == "原神"
        assert (changes[0]["effect_score"] > 0) == active
    else:
        assert not changes
    assert strength["moving_births_use"] == active
    assert ("yuan_moving" in reading["bing_yao"]["medicine_codes"]) == active

    assert ("原神生用" in chain["pattern_tags"]) == active
    assert ("动空" in chain["pattern_tags"]) == (lines == "787767")
    assert ("动则生而不为空" in chain["pattern_tags"]) == (active and lines == "787767")
    if kind and not rescued:
        dr = strength["desperate_relief_info"]
        assert "绝处逢生" not in chain["pattern_tags"] and "凶中反吉" not in strength["summary_text"]
        if kind == "化散":
            assert dr["score_modifier"] < 0 and "（酉）" in dr["description"]
            assert dr["description"] in strength["summary_text"]
        else:
            assert strength["twelve_growth_stage"] == "死" and dr is None
    assert strength["is_month_break"] and strength["month_break_recoverable"] == rescued
    assert strength["month_break_unsupported"] != rescued
    assert strength["month_break_modifier"] == (0.5 if rescued else 0.3)
    assert reading["advanced_analysis"]["monthly_break"]["details"][0]["salvageable"] == rescued
    assert ("heal_break" in reading["bing_yao"]["medicine_codes"]) == rescued
    synthesis = chain["step5_synthesis"]
    for field in ("yingqi_days", "yingqi_months", "yingqi_years"):
        assert bool(synthesis["timing"][field]) == rescued
    assert bool(synthesis["yingqi_dates"]["dates"]) == rescued
    assert bool(reading["conclusion"]["应期明细"]) == rescued
    assert bool(reading["conclusion"]["应期窗口"]["候选"]) == rescued
    assert any(row["rule_id"] == "liuyao.yingqi_rules" for row in reading["rule_trace"]) == rescued


def test_moving_sources_evaluated_individually():
    weak = _yao(6, "酉", "子孙", moving=True, chg="寅")
    strong = _yao(2, "申", "子孙", moving=True, chg="酉")
    assert not moving_births_use([weak], "水", "巳", "卯")
    assert moving_births_use([weak], "水", "申", "卯")
    # 巳月与申合，午月不合。颠倒两位，均只认未受制的一位。
    for lines in ([weak, strong], [strong, weak]):
        assert not moving_births_use(lines, "水", "巳", "卯")
        assert moving_births_use(lines, "水", "午", "卯")


@pytest.mark.parametrize("day,active", [(12, True), (23, False), (24, True), (25, False)])
def test_hidden_support_of_static_break(day, active):
    reading = analyze(chart("manual", "回款何时到账？", yao="7,7,7,7,7,7",
                            datetime_str=f"2026-08-{day} 12:00"))
    chain = reading["thinking_chain"]
    strength = chain["step3_strength_analysis"]
    assert strength["hidden_births_use"] == active and not strength["moving_births_use"]
    assert strength["month_break_recoverable"] == active
    assert reading["advanced_analysis"]["monthly_break"]["details"][0]["salvageable"] == active
    assert ("yuan_hidden" in reading["bing_yao"]["medicine_codes"]) == active
    assert "；；" not in strength["summary_text"]
    if active:
        assert strength["desperate_relief_modifier"] == 0 and strength["hidden_movement_modifier"] > 0
        assert "暗动" in strength["month_break_modifier_reason"] and strength["desperate_relief_info"] is None
    for key in ("yingqi_days", "yingqi_months", "yingqi_years"):
        assert bool(chain["step5_synthesis"]["timing"][key]) == active


@pytest.mark.parametrize("date,question,lines,active", [
    ("2024-02-05", "占夫外出", "779876", False),  # 入他爻动墓
    ("2026-08-15", "回款何时到账？", "977777", True),  # 本位化合
])
def test_moving_source_pattern_matches_effect(date, question, lines, active):
    reading = analyze(chart("manual", question, yao=",".join(lines), datetime_str=f"{date} 12:00"))
    chain = reading["thinking_chain"]
    assert chain["step3_strength_analysis"]["moving_births_use"] == active
    assert ("格局-原神生用" in chain["pattern_tags"]) == active
    assert ("yuan_moving" in reading["bing_yao"]["medicine_codes"]) == active


@pytest.mark.parametrize("date,lines,question,days", [
    ("2026-05-18", "778886", "回款何时到账？", ["05-24", "05-29"]),
    ("2026-03-21", "787767", "回款何时到账？", ["03-27", "03-28"]),
    ("2026-08-19", "977777", "回款何时到账？", ["08-25", "08-24"]),
    ("2021-04-30", "777977", "占父近病", ["05-05", "05-04"]),
])
def test_bound_support_waits_for_clash(date, lines, question, days):
    reading = analyze(chart("manual", question, yao=",".join(lines), datetime_str=f"{date} 12:00"))
    chain = reading["thinking_chain"]
    assert not chain["step3_strength_analysis"]["moving_births_use"]
    assert "原神生用" not in chain["pattern_tags"] and "yuan_moving" not in reading["bing_yao"]["medicine_codes"]
    assert chain["step4_change_analysis"]["details"][0]["support_bound"]
    assert chain["step5_synthesis"]["timing"]["bound_source_only"]
    assert [r["date"] for r in reading["conclusion"]["应期明细"]] == [date[:5] + day for day in days]


def test_moving_use_keeps_its_own_timing_when_source_bound():
    reading = analyze(chart("manual", "子病何时愈", yao="6,9,9,7,7,7", datetime_str="2024-04-16 12:00"))
    chain = reading["thinking_chain"]
    assert chain["step2_use_god_identification"]["selected_use_god"]["is_moving"]
    assert any(d["support_bound"] for d in chain["step4_change_analysis"]["details"])
    assert not chain["step5_synthesis"]["timing"].get("bound_source_only")


@pytest.mark.parametrize("lines", ["787767", "787787"])
def test_month_break_top_rule_survives_duplicate_date(lines):
    for day in range(8, 32):
        reading = analyze(chart("manual", "回款何时到账？", yao=",".join(lines),
                                datetime_str=f"2026-03-{day:02} 12:00"))
        chain = reading["thinking_chain"]
        assert "行人" not in chain["pattern_tags"]
        rules = chain["step5_synthesis"]["timing"]["timing_rules"]
        if rules and rules[0]["rule"].startswith("月破"):
            assert reading["conclusion"]["应期明细"][0]["rule"].startswith("月破")
            first = next(t for t in reading["rule_trace"] if t["stage"] == "应期")
            assert first["rule_id"] == "liuyao.yingqi_rules"


@pytest.mark.parametrize("day", [10, 22])
@pytest.mark.parametrize("lines", ["787767", "787787"])
def test_month_generates_use_at_day_extinction(day, lines):
    reading = analyze(chart("manual", "回款何时到账？", yao=",".join(lines),
                            datetime_str=f"2026-04-{day:02} 12:00"))
    chain = reading["thinking_chain"]
    dr = chain["step3_strength_analysis"]["desperate_relief_info"]
    assert dr["stage"] == "绝" and "绝处逢生" in chain["pattern_tags"]
    assert dr["score_modifier"] == (2 if lines == "787767" else 0)


def test_changing_line_role_and_growth_follow_the_selected_position():
    when = "2024-02-05 10:30"
    for lines, question in [("779789", "占讼"), ("977688", "占求财"), ("767867", "占婚姻")]:
        chain = analyze(chart("manual", question, yao=",".join(lines), datetime_str=when))["thinking_chain"]
        sel = chain["step2_use_god_identification"]["selected_use_god"]
        strength = chain["step3_strength_analysis"]
        for detail in chain["step4_change_analysis"]["details"]:
            assert (detail["line_role"] == "用神") == (detail["position"] == sel["position"])
        if question == "占讼":
            assert sel["earthly_branch"] == "辰" and strength["twelve_growth_stage"] == "临官"
            assert strength["desperate_relief_info"] is None and strength["is_false_void"]
            assert "临临官" not in strength["summary_text"]


@pytest.mark.parametrize("day,question,lines,kind,active", [
    ("01-22", "孩子医药什么时候好", "779888", "化退神", False),
    ("02-16", "投资求财得失如何", "768898", "化进神", True),
    ("08-09", "儿子病吉凶如何", "878977", "六合", True),
])
def test_current_support_is_distinct_from_change_score(day, question, lines, kind, active):
    reading = analyze(chart("manual", question, yao=",".join(lines), datetime_str=f"2024-{day} 10:00"))
    chain = reading["thinking_chain"]
    detail = next(row for row in chain["step4_change_analysis"]["details"] if row["line_role"] == "原神")
    assert detail["change_type"] == kind and detail["generates_use"] == active
    assert detail["effect_score"] == (0 if active else 1)
    assert chain["step3_strength_analysis"]["moving_births_use"] == active
    assert ("原神生用" in chain["pattern_tags"]) == active
    assert ("yuan_moving" in reading["bing_yao"]["medicine_codes"]) == active


@pytest.mark.parametrize("day,lines,state,reason", [
    ("03-15", "798778", "near_supported", "暂不作退论"),
    ("08-15", "798778", "await_fill", "变爻寅月破"),
    ("09-15", "798778", "await_fill", "本爻卯月破"),
    ("11-08", "798878", "bound_source", "合住"),
])
def test_deferred_retreat_is_consistent_across_all_steps(day, lines, state, reason):
    question = "回款何时到账？" if state == "bound_source" else "近三日回款能到账吗？"
    a = analyze(chart("manual", question, yao=",".join(lines), datetime_str=f"2026-{day} 12:00"))
    chain = a["thinking_chain"]
    row = chain["step4_change_analysis"]["details"][0]
    assert row["retreat_state"] == state and reason in row["effect_on_usegod"]
    assert reason in a["advanced_analysis"]["advance_retreat"]["summary"]
    assert "化退神" not in chain["pattern_tags"]
    result = chain["step5_synthesis"]
    assert not {r["pattern"] for r in result["classical_quotes"]} & {"退神", "回头生"}
    assert not result["verdict_change"]
    effect = next(r for r in result["factor_contributions"] if r["factor"] == "change")
    assert effect["polarity"] == 0
    if state == "bound_source":
        assert chain["step4_change_analysis"]["net_effect"] == 0.7 and not row["generates_use"]
        assert chain["step4_change_analysis"]["current_effect"] == effect["score"] == -0.3
    else:
        assert row["effect_score"] == 0
        window = a["conclusion"]["应期窗口"]
        period = window["所问时段"]
        assert period["止"] == f"2026-{day[:2]}-18"
        assert window["候选"] and all(period["起"] <= d <= period["止"] for d in window["候选"])
        assert "忌值忌冲" not in str(result["yingqi_dates"])


@pytest.mark.parametrize("question,near", [
    ("今天回款能到账吗", True), ("近三日，回款能到账吗？", True), ("未来三天内回款何时到账？", True),
    ("接下来7日回款能到账吗", True), ("未来八天内回款能到账吗？", False), ("回款能到账吗？", False),
    ("2026年3月22日前能回款吗", True), ("2026-03-23前能回款吗", False),
    ("3月20日到22日能回款吗", True), ("3月24日到25日能回款吗", False),
    ("近三日一直未到账，回款何时到账？", False), ("最近三日没收到钱，何时到账？", False),
])
def test_retreat_short_window_uses_calendar_days(question, near):
    a = analyze(chart("manual", question, yao="7,9,8,7,7,8", datetime_str="2026-03-15 12:00"))
    row = a["thinking_chain"]["step4_change_analysis"]["details"][0]
    assert (row.get("retreat_state") == "near_supported") == near
    assert row["effect_score"] == (0 if near else -1)


@pytest.mark.parametrize("question,day,lines,end,expected", [
    ("未来一周回款能到账吗", "11-08", "798878", "11-15", ["11-14"]),
    ("接下来一个星期回款能到账吗", "11-08", "798878", "11-15", ["11-14"]),
    ("回款何时到账，未来三天吗？", "09-15", "798778", "09-18", ["09-18", "09-17"]),
    ("回款何时到账，三天内吗？", "09-15", "798778", "09-18", ["09-18", "09-17"]),
])
def test_explicit_duration_applies_before_and_after_time_question(question, day, lines, end, expected):
    from narrate import brief
    from render import render, render_html

    a = analyze(chart("manual", question, yao=",".join(lines), datetime_str=f"2026-{day} 12:00"))
    window = a["conclusion"]["应期窗口"]
    assert window["所问时段"]["止"] == f"2026-{end}"
    assert window["候选"] == [f"2026-{date}" for date in expected]
    for report in (brief(a), render(a), render_html(a)):
        assert "2026-09-26" not in report and "2026-11-19" not in report
        assert all(date in report for date in window["候选"])


@pytest.mark.parametrize("question,unit,token,period", [
    ("回款哪年能到账？", "年", "卯年", "2035年立春"),
    ("回款哪一年到账？", "年", "卯年", "2035年立春"),
    ("回款几月份到账？", "月", "卯月", "2027年3月至4月"),
    ("明年回款哪个月到账？", "月", "卯月", "2027年3月至4月"),
])
def test_time_unit_matches_selected_ladder_and_trace(question, unit, token, period):
    from narrate import brief
    from render import render, render_html

    source = chart("manual", question, yao="7,9,8,7,7,8", datetime_str="2026-09-15 12:00")
    a = analyze(source, compare_profile_id="liuyao.profile.yimao")
    con = a["conclusion"]
    window = con["应期窗口"]
    assert window["所问单位"] == unit and not window["候选"] and not con["应期明细"]
    assert window["分级候选"][0]["token"] == token
    trace = [r for r in a["rule_trace"] if r["stage"] == "应期"]
    assert trace[0]["rule_id"] == "liuyao.yingqi_rules" and token in trace[0]["condition"]
    assert not any(r["rule_id"] for r in trace[1:])
    for report in (brief(a), render(a), render_html(a)):
        assert token in report and period in report
        assert "候选日按" not in report and "2026-09-26" not in report
    other = a["profile_comparison"]
    assert not other["conclusion"]["应期窗口"]["分级候选"]
    assert not any(r["rule_id"] for r in other["rule_trace"] if r["stage"] == "应期")
    assert "应期受限" in brief(analyze(source, profile_id="liuyao.profile.yimao"))


def test_month_period_is_filtered_before_ranking_and_day_questions_keep_their_unit():
    a = analyze(chart("manual", "今年回款几月份到账？", yao="7,9,8,7,7,8", datetime_str="2026-09-15 12:00"))
    window = a["conclusion"]["应期窗口"]
    assert [row["token"] for row in window["分级候选"]] == ["戌月"]
    assert not any(row["rule_id"] == "liuyao.yingqi_rules" for row in a["rule_trace"])
    assert not timing.requested_unit("回款几月几日到账")
    assert not timing.requested_unit("回款何年月日到账")


def test_day_break_does_not_supply_a_missing_month_in_report():
    from render import render

    c = chart("manual", "朋友会在几月回复我的消息？", yao="7,8,7,8,7,8", datetime_str="2026-03-08 09:30")
    a = analyze(c)
    strength = a["thinking_chain"]["step3_strength_analysis"]
    assert strength["use_god_branch"] == "亥" and "日破" in strength["an_dong_modifier_reason"]
    assert not any(strength[k] for k in ("is_empty", "is_month_break", "is_an_dong"))
    months = a["conclusion"]["应期窗口"]["分级候选"]
    assert [(r["token"], r["rule"]) for r in months] == [
        ("巳月", "用神安静，逢冲之月"), ("亥月", "用神值月")]
    line, = [s for s in render(a).splitlines() if "只供核对进展" in s]
    assert "巳月" in line and "亥月" in line and "未月" not in line


@pytest.mark.parametrize("date,hidden,void", [
    ("2026-01-04", False, True),   # 月休冲空，曾误引两条暗动
    ("2026-04-24", False, True),   # 冲空又逢月破
    ("2026-02-04", True, True),    # 非用神冲空，独立月旺
    ("2026-12-21", True, True),    # 用神冲空，独立月旺
    ("2026-09-04", True, False),   # 真暗动
    ("2026-03-08", False, False),  # 日破
])
def test_day_clash_tags_quotes_and_display_agree(date, hidden, void):
    import chain_assembly as assembly
    from narrate import brief
    from visualization import generate_hexagram_diagram

    a = analyze(chart("manual", "朋友会在几月回复我的消息？", yao="7,8,7,8,7,8", datetime_str=date + " 09:30"))
    t = a["thinking_chain"]
    assert ("暗动" in t["pattern_tags"]) is hidden and ("冲空" in t["pattern_tags"]) is void
    assert assembly._pattern_matches("暗动", a["advanced_analysis"], a) is hidden
    assert t["step4_change_analysis"]["has_hidden_movement"] is hidden
    assert t["step5_synthesis"]["hidden_movement_count"] == int(hidden)
    assert ("另见暗动" in brief(a)) is hidden
    assert ("暗动" in generate_hexagram_diagram(a)) is hidden
    quotes = [q["pattern"] for q in t["step5_synthesis"]["classical_quotes"]]
    if not hidden:
        assert "暗动" not in quotes
    elif date == "2026-12-21":
        assert "暗动" in quotes


def test_day_clash_replay_ignores_negative_text_and_legacy_flags():
    import chain_assembly as assembly

    step3 = {"summary_text": "当前不作暗动", "is_an_dong": False}
    step4 = {"details": [{"change_type": "无暗动"}]}
    assert "暗动" not in assembly._collect_pattern_tags({}, step3, step4, {})
    hm = {"has_hidden_movement": False, "details": [{"type": "冲空则实"}]}
    ctx = {"advanced_analysis": {"hidden_movement": hm}}
    tags = assembly._collect_pattern_tags(ctx, step3, {}, {})
    assert "冲空" in tags and "暗动" not in tags
    raw = chart("manual", "朋友会在几月回复我的消息？", yao="7,8,7,8,7,8", datetime_str="2026-03-08 09:30")
    legacy = {"has_hidden_movement": True, "details": [{"type": "暗动(休囚，三分力)"}]}
    raw["advanced_analysis"] = {"hidden_movement": legacy}
    step3["hidden_movement"] = legacy["details"]
    assert "暗动" not in assembly._collect_pattern_tags(raw, step3, {}, {})
    assert not assembly._pattern_matches("暗动", raw["advanced_analysis"], raw)
    assert "暗动" not in assembly._collect_pattern_tags({}, step3, {}, {})
    assert assembly._pattern_matches("暗动", {"hidden_movement": {
        "hidden_moving_yao": [{"type": "暗动(旺相，七分布动)"}]}}, {})


@pytest.mark.parametrize("month,day,moving,empty,expected", [
    ("酉", "巳", "未", "", "卯丑"),   # 旺相静亥与明未，日巳月酉另成一组
    ("子", "巳", "未", "", "卯"),
    ("寅", "巳", "未", "", ""),       # 休囚日破
    ("巳", "巳", "未", "", ""),       # 又逢月破
    ("酉", "巳", "未", "戌亥", "丑"),  # 冲空另论，保留日月独立补丑
    ("寅", "巳", "亥未", "", "卯"),   # 同支明动
    ("亥", "巳", "未", "戌亥", "卯"),  # 同支月建
    ("寅", "亥", "未", "", "卯"),     # 同支日辰
    ("寅", "巳", "卯未", "", ""),     # 暂缓静亥也不能反推新增缺亥
])
def test_sanhe_month_requires_independent_support(month, day, moving, empty, expected):
    lines = [_yao(1, "戌", "官鬼"), _yao(2, "亥", "妻财")]
    lines += [_yao(pos, b, "", moving=True) for pos, b in enumerate(moving, 3)]
    ranks = timing._rank_candidates(_r(lines, list(empty), ""), "戌", "土", "中和",
                                    False, False, day, month, _s2("其他", "戌", 1), "应速")
    reason = timing.YINGQI_TXT["sanhe_lack_branch_month"]["text"]
    assert {token for token, rule in ranks if rule == reason} == {b + "月" for b in expected}


def test_calendar_periods_use_local_wall_time_and_only_tabulated_boundaries():
    # 2026 立春在北京时间 2 月 4 日 04:01:51，对应纽约 2 月 3 日 15:01:51。
    pool = {"yingqi_years": ["巳年"]}
    moment = {"datetime": "2026-02-03 16:00"}
    assert timing.ranked_periods(pool, "年", moment, None)[0]["period"].startswith("2025年")
    for local in (dict(moment, time_base={"tz": "America/New_York"}),
                  dict(moment, time_base={"utcoffset_min": -300}),
                  {"datetime": "2026-02-03T16:00:00-05:00"}):
        assert timing.ranked_periods(pool, "年", local, None)[0]["period"].startswith("2037年")
    assert not timing.ranked_periods(pool, "年", {"datetime": "9999-12-31 16:00"}, None)
    assert not timing.ranked_periods(pool, "年", {}, None)


@pytest.mark.parametrize("lines,missing", [
    ("789768", False), ("886767", True), ("886677", True), ("688879", True),
])
def test_sanhe_day_needs_two_distinct_active_branches(lines, missing):
    question = "客户欠我的这笔货款，本月底前能到账吗？"
    reading = analyze(chart("manual", question, yao=",".join(lines), datetime_str="2026-12-10 15:00"))
    chain = reading["thinking_chain"]
    synth = chain["step5_synthesis"]
    dates = synth["yingqi_dates"]["dates"]
    matches = [d for d in dates if d["rule"] == "三合成局"]
    assert dates[0]["branch"] + "日" == synth["timing"]["yingqi_days"][0]
    if missing:
        assert [d["date"] for d in matches] == ["2026-12-15"]
        assert matches[0]["branch"] == "亥" and "待亥日补缺" in matches[0]["description"]
        return
    assert not matches
    assert reading["conclusion"]["应期窗口"]["候选"] == ["2026-12-22", "2026-12-11", "2026-12-16"]
    assert [d["rule"] for d in dates[:2]] == ["月破逢值（临日已解，仅取时）", "月破逢合（临日已解，仅取时）"]
    assert [t["rule_id"] for t in reading["rule_trace"] if t["stage"] == "应期"][:2] == ["liuyao.yingqi_rules"] * 2


@pytest.mark.parametrize("branches,month,day,empty,changed,expected", [
    ("申寅子酉巳午", "巳", "卯", "戌亥", "午", "辰"),  # 两动只缺辰
    ("申寅申酉巳午", "巳", "卯", "戌亥", "午", ""),   # 同支重复
    ("申辰子酉巳午", "巳", "卯", "戌亥", "午", ""),   # 两动一静已齐
    ("申寅子酉巳午", "巳", "辰", "戌亥", "午", ""),   # 日补足
    ("申寅子酉巳午", "辰", "卯", "戌亥", "午", ""),   # 月补足
    ("申寅子酉巳午", "巳", "卯", "戌亥", "辰", ""),   # 初三变爻补足
    ("申寅子酉巳午", "巳", "卯", "申酉", "午", ""),   # 申空，另缺辰
    ("申寅子酉巳午", "寅", "卯", "戌亥", "午", ""),   # 申破，另缺辰
    ("申辰子酉巳午", "巳", "卯", "辰巳", "午", "辰"),  # 只候辰填空
    ("申辰子酉巳午", "戌", "卯", "午未", "午", "辰"),  # 只候辰实破
    ("申辰子酉巳午", "戌", "卯", "申酉", "午", ""),   # 申空、辰破
])
def test_sanhe_fill_checks_one_gap_only(branches, month, day, empty, changed, expected):
    from _step5_timing import calculate_yingqi

    rows = [_yao(i, b, "", moving=i in (1, 3)) for i, b in enumerate(branches, 1)]
    one = {"yao_lines_detail": rows, "day_branch": day, "month_branch": month, "empty_branches": list(empty)}
    three = {"use_god_branch": "子", "use_god_element": "水"}
    four = {"details": [{"position": 1, "changed_branch": changed}, {"position": 3, "changed_branch": "酉"}]}
    out = calculate_yingqi(one, {}, three, four, {}, datetime(2026, 12, 19))
    assert [d["branch"] for d in out["dates"] if d["rule"] == "三合成局"] == list(expected)


def test_sanhe_missing_inputs_bound_and_independent_dates():
    from _step5_timing import calculate_yingqi

    rows = [_yao(i, b, "", moving=i == 2) for i, b in enumerate("巳申卯子午酉", 1)]
    one = {"yao_lines_detail": rows, "day_branch": "午", "month_branch": "酉", "empty_branches": ["戌", "亥"]}
    three = {"use_god_branch": "子", "use_god_element": "水", "hidden_movement": [{"branch": "子"}]}
    four = {"details": [{"position": 2, "changed_branch": "酉"}]}

    def projected(step1=one, step2=None, step3=three, step4=four, ladder=None):
        result = calculate_yingqi(step1, step2 or {}, step3, step4, {}, datetime(2026, 12, 10), ladder)
        return {d["branch"]: d["rule"] for d in result["dates"]}

    assert projected()["辰"] == "三合成局"  # 一明一暗
    assert "辰" not in projected(step1=dict(one, month_branch="巳"))  # 休囚日冲
    assert "辰" not in projected(step3=dict(three, hidden_movement=[]))
    assert "辰" not in projected(step1={}) and "辰" not in projected(step4={})
    for field in one:
        assert "辰" not in projected(step1={k: v for k, v in one.items() if k != field})
    for field, value in [("change_type", "化墓"), ("advance_state", "await_fill"), ("retreat_state", "await_fill")]:
        detail = dict(four["details"][0], **{field: value})
        assert "辰" not in projected(step4={"details": [detail]})
    assert projected(ladder=[("辰日", "化出之支值日")])["辰"] == "化出之支值日"
    assert projected(step2={"yuan_shen": {"positions": [{"earthly_branch": "辰"}]}})["辰"] == "原神值日"
