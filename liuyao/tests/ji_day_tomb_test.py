"""忌神日墓的五行、本位、月破与判定复验。见《增删卜易》552–553、934–935、1330 行。"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

from analyze import analyze  # noqa: E402
from chart import chart  # noqa: E402
from judge import facts  # noqa: E402
from render import render, render_html  # noqa: E402
from util import ji_restraint, month_break_support, use_day_support, use_has_root  # noqa: E402


def _reading(date):
    return analyze(chart("manual", "客户会回款吗", yao="9,8,7,8,7,7", datetime_str=f"{date} 12:00"))


@pytest.mark.parametrize("date,rooted", [("2026-06-14", True), ("2026-07-08", False)])
def test_ji_restraint_reaches_judgment_and_report(date, rooted):
    result = _reading(date)
    chain = result["thinking_chain"]
    changes = chain["step4_change_analysis"]
    row, = changes["details"]
    assert row["original_branch"] == "卯" and row["ji_restraint"] == "day_tomb"
    assert "木墓于未" in row["effect_on_usegod"]
    f = facts(result)
    assert f["忌神发动"] and f["忌神无力"] and f["用神有根"] is rooted
    if rooted:
        assert row["effect_score"] > 0
    else:
        # 553 行末，忌神无力不等于能救无根用神。
        assert row["effect_score"] == 0 and not changes["favorable_changes"]
        strength = chain["step3_strength_analysis"]
        assert strength["is_month_break"] and strength["month_break_recoverable"]
        assert "忌神发动克伤" not in strength["month_break_modifier_reason"]
    judgment = result["conclusion"]["judgment"]
    assert any("冲开后另看" in reason for reason in judgment["support"])
    assert not any("忌神有力" in reason or "忌神发动" in reason for reason in judgment["dissent"])
    assert any(r["stage"] == "动变" and "木墓于未" in r["condition"] for r in result["rule_trace"])
    for report in (render(result), render_html(result)):
        assert "忌神入日墓" in report


@pytest.mark.parametrize("date", ["2026-02-14", "2026-01-21", "2026-06-15"])
def test_ji_wood_in_season_or_broken_tomb_or_wrong_day(date):
    # 寅月旺、丑月冲未、非未日，均不按受困论。
    result = _reading(date)
    assert not facts(result)["忌神入日墓"]
    assert result["thinking_chain"]["step4_change_analysis"]["details"][0].get("ji_restraint") != "day_tomb"


def test_only_all_moving_ji_in_day_tomb_can_disable_opposition():
    result = _reading("2026-06-14")
    chain = result["thinking_chain"]
    positions = chain["step2_use_god_identification"]["ji_shen"]["positions"]
    assert facts(result)["忌神入日墓"]
    # 模拟另有同类明动但缺个别结论的存档，不借第一位的受困结论。
    positions[1]["is_moving"] = True
    assert not facts(result)["忌神无力"]
    positions[1]["is_moving"] = False
    del chain["step4_change_analysis"]["details"][0]["ji_restraint"]
    assert not facts(result)["忌神入日墓"]


def test_moving_clash_releases_day_tomb_and_month_break_opposition(monkeypatch):
    use = {"position": 2, "earthly_branch": "丑"}
    attack = {"position": 1, "earthly_branch": "卯", "is_moving": True, "changed_branch": "辰"}
    assert month_break_support(use, "未", "土", "土", [attack], month_branch="未") == "day_support"
    clash = {"position": 5, "earthly_branch": "丑", "is_moving": True}
    assert month_break_support(use, "未", "土", "土", [attack, clash], month_branch="未") == "opposed"
    assert ji_restraint("化合", "午", "火", "戌", ["午"], "申")
    assert not ji_restraint("化合", "午", "火", "戌", ["午", "辰"], "申")
    assert not ji_restraint("化合", "午", "火", "戌", ["午", "卯"], "申")
    assert not ji_restraint("回头生", "午", "火", "戌", ["午"], "申")
    assert ji_restraint("化合", "辰", "土", "辰", ["辰"], "卯") != "day_tomb"
    monkeypatch.setenv("YI_RI_MU", "0")
    assert not ji_restraint("化合", "午", "火", "戌", ["午"], "申")


def test_weak_ji_control_is_structural_and_no_longer_an_attack(monkeypatch):
    result = _reading("2026-07-09")
    chain = result["thinking_chain"]
    row, = chain["step4_change_analysis"]["details"]
    assert row["ji_restraint"] == "weak_control" and row["effect_score"] == 0
    assert not facts(result)["忌神入日墓"]
    assert "忌神发动克伤" not in chain["step3_strength_analysis"]["month_break_modifier_reason"]
    assert not any("忌神有力" in s for s in result["conclusion"]["judgment"]["dissent"])
    row["effect_on_usegod"] = ""
    assert facts(result)["忌神无力"]
    del row["ji_restraint"]
    row["effect_on_usegod"] = "忌神休囚又被日月克制，无力克用"
    assert not facts(result)["忌神无力"]
    monkeypatch.setenv("YI_JISHEN_RUIQIU_KE", "0")
    before = _reading("2026-07-09")
    assert not facts(before)["忌神无力"]
    assert "忌神发动克伤" in before["thinking_chain"]["step3_strength_analysis"]["month_break_modifier_reason"]


def test_weak_ji_cannot_replace_specific_change_or_joint_motion():
    assert ji_restraint("化合", "卯", "木", "申", ["卯"], "未") == "weak_control"
    for kind in ("回头生", "回头克", "六合", "化进神", "化退神", "化墓", "化绝", "化散", "化破"):
        assert not ji_restraint(kind, "卯", "木", "申", ["卯"], "未")
    for other in ("子", "巳"):
        assert not ji_restraint("化合", "卯", "木", "申", ["卯", other], "未")
    assert not ji_restraint("化合", "卯", "木", "申", ["卯"], "寅")


@pytest.mark.parametrize("date", ["2026-06-14", "2026-06-15"])
def test_ji_has_day_support_or_is_on_duty(date):
    result = analyze(chart("manual", "客户会回款吗", yao="8,8,9,7,7,7", datetime_str=f"{date} 12:00"))
    row, = result["thinking_chain"]["step4_change_analysis"]["details"]
    assert row["original_branch"] == "申" and row["line_role"] == "忌神"
    assert not row.get("ji_restraint") and row["effect_score"] < 0
    assert not facts(result)["忌神休囚受克"]
    assert not ji_restraint("化合", "卯", "木", "戌", ["卯"], "酉")  # 月破逢合
    assert not ji_restraint("化合", "卯", "木", "寅", ["卯"], "申")  # 同气


def test_use_day_support_cannot_rely_on_modifier_alone():
    state = dict(strength_level="弱", use_god_branch="卯", use_god_element="木",
                 day_element="水", day_modifier=1.0)
    assert use_day_support(state, "子") and use_has_root(state, "子")
    assert use_day_support(dict(state, day_modifier=0.5, day_element="木"), "寅")
    assert not use_day_support(dict(state, day_modifier=0.5, day_element="土"), "辰")
    for reason in ("is_month_break", "has_fu_cang", "is_true_void"):
        assert not use_has_root({**state, reason: True}, "子")
    assert not use_day_support(dict(state, use_god_branch="丑", use_god_element="土",
                                    day_element="土", day_modifier=0.5), "未")


@pytest.mark.parametrize("date,month,day,waiting", [
    ("2026-09-10", "酉", "亥", True),   # 月破得日生
    ("2026-09-13", "酉", "寅", True),   # 月破得同气
    ("2026-09-14", "酉", "卯", False),  # 实破之日
    ("2026-11-21", "亥", "亥", False),  # 已出破月，同为日生
    ("2026-11-24", "亥", "寅", False),  # 已出破月，同为同气
])
def test_broken_ji_waits_despite_day_support(date, month, day, waiting):
    """《增删卜易》989–991 行。得扶、值日与出月不能混作同一时点。"""
    result = _reading(date)
    chain = result["thinking_chain"]
    scene = chain["step1_situational_reading"]
    assert (scene["month_branch"], scene["day_branch"]) == (month, day)
    row, = chain["step4_change_analysis"]["details"]
    assert row["original_branch"] == "卯" and row["line_role"] == "忌神"
    assert facts(result)["动忌月破待复"] is waiting
    if waiting:
        assert row["ji_restraint"] == "await_break_recovery"
        assert row["effect_score"] == 0 and "待值、合或出月" in row["effect_on_usegod"]
    else:
        assert not row.get("ji_restraint") and row["effect_score"] < 0


@pytest.mark.parametrize("date,day,waiting", [
    ("2026-02-24", "巳", False),  # 申破而逢合
    ("2026-02-26", "未", True),   # 得日生，未逢合
])
def test_broken_ji_released_by_join(date, day, waiting):
    result = analyze(chart("manual", "客户会回款吗", yao="8,8,9,7,7,7", datetime_str=f"{date} 12:00"))
    chain = result["thinking_chain"]
    scene = chain["step1_situational_reading"]
    assert (scene["month_branch"], scene["day_branch"]) == ("寅", day)
    row, = chain["step4_change_analysis"]["details"]
    assert row["original_branch"] == "申" and row["line_role"] == "忌神"
    assert (row.get("ji_restraint") == "await_break_recovery") is waiting
    assert row["effect_score"] == 0 if waiting else row["effect_score"] < 0


@pytest.mark.parametrize("date", ["2026-06-14", "2026-06-15"])
def test_hidden_source_alone_does_not_imply_loss_of_source(date):
    result = analyze(chart("manual", "客户会回款吗", yao="8,8,9,7,7,7", datetime_str=f"{date} 12:00"))
    chain = result["thinking_chain"]
    yuan = chain["step2_use_god_identification"]["yuan_shen"]
    assert not yuan["positions"] and yuan["fu_cang"]["branch"] == "子"
    synthesis = chain["step5_synthesis"]
    assert "失源" not in str(synthesis.get("special_pattern"))
    assert "失源" not in synthesis.get("pattern_verdict_note", "")


@pytest.mark.parametrize("date,disabled", [("2026-01-21", True), ("2026-02-14", False)])
def test_scattered_ji_cannot_revoke_day_recovery_but_prosperous_ji_keeps_force(date, disabled):
    """同为未日寅动化丑，丑月忌神受制，寅月旺相保留余力。"""
    result = analyze(chart("manual", "客户会回款吗", yao="7,9,7,8,7,7", datetime_str=f"{date} 12:00"))
    chain = result["thinking_chain"]
    strength = chain["step3_strength_analysis"]
    row, = chain["step4_change_analysis"]["details"]
    assert (row["original_branch"], row["changed_branch"], row["change_type"]) == ("寅", "丑", "化散")
    assert (row.get("ji_restraint") == "change_disabled") is disabled
    assert facts(result)["动忌化而无力"] is disabled
    if disabled:
        assert strength["is_month_break"] and strength["month_break_modifier"] == 1.0
        assert strength["use_god_branch"] == chain["step1_situational_reading"]["day_branch"] == "未"
        assert "忌神发动克伤" not in strength["month_break_modifier_reason"]
        assert facts(result)["用神有根"] and row["effect_score"] > 0
    else:
        assert row["effect_score"] < 0


@pytest.mark.parametrize("date,yao,kind", [
    ("2026-06-14", "789778", "回头克"),
    ("2026-06-14", "887886", "化绝"),
    ("2026-02-16", "778767", "化破"),
    ("2026-02-16", "787876", "化散"),
])
def test_disabled_ji_cannot_rescue_rootless_use(date, yao, kind):
    """《增删卜易》553 行末。单个动忌受制时，不把撤去克伤说成有救。"""
    result = analyze(chart("manual", "客户会回款吗", yao=",".join(yao), datetime_str=f"{date} 12:00"))
    changes = result["thinking_chain"]["step4_change_analysis"]
    row, = changes["details"]
    assert row["change_type"] == kind and row["ji_restraint"] == "change_disabled"
    f = facts(result)
    assert f["动忌皆受制"] and f["忌神无力"] and not f["用神有根"]
    assert row["effect_score"] == 0 and not changes["favorable_changes"] and not f["有救有帮"]
    assert "不能据此转吉" in row["effect_on_usegod"]
    for output in (row["effect_on_usegod"], render(result), render_html(result)):
        assert not any(term in output for term in ("化凶为吉", "凶性反制", "动变合看，大吉"))


def _cap_has_attacker(result, details):
    from rule_engine import _Ctx

    chain = result["thinking_chain"]
    scene = chain["step1_situational_reading"]
    return _Ctx(result["original_hexagram"]["yao_lines"], chain["step2_use_god_identification"],
                {"details": details}, scene["month_branch"], scene["day_branch"],
                result["empty_branches"]).moving_ke_yongshen_exists


@pytest.mark.parametrize("yao,date,reason", [
    ("886786", "2026-06-14", "change_disabled"),
    ("678788", "2026-06-14", "day_tomb"),
    ("987877", "2026-07-09", "weak_control"),
    ("987877", "2026-09-10", "await_break_recovery"),
])
def test_cap_requires_effective_attack_on_use(yao, date, reason):
    """《增删卜易》553、991、3107 行。唯一明动忌神受制，不再按有效动克压档。"""
    result = analyze(chart("manual", "客户会回款吗", yao=",".join(yao), datetime_str=f"{date} 12:00"))
    chain = result["thinking_chain"]
    details = chain["step4_change_analysis"]["details"]
    attack, = [d for d in details if d["line_role"] == "忌神"]
    assert attack["ji_restraint"] == reason
    assert not _cap_has_attacker(result, details)
    assert _cap_has_attacker(result, [])  # 旧盘没有察变依据，仍按动克处理。
    assert all(c["rule_id"] != "liuyao.yongshen_ke_yougen_chongjie"
               for c in chain["step5_synthesis"]["direction_caps"])


def test_cap_does_not_borrow_another_line_or_unverified_restraint():
    result = analyze(chart("manual", "客户会回款吗", yao="8,8,6,7,8,6", datetime_str="2026-06-14 12:00"))
    details = result["thinking_chain"]["step4_change_analysis"]["details"]
    attack, = [d for d in details if d["line_role"] == "忌神"]
    assert (attack["position"], attack["original_branch"], attack["changed_branch"]) == (3, "卯", "申")
    for mismatch in ({"position": 6}, {"original_branch": "酉"}, {"changed_branch": "亥"},
                     {"line_role": "原神"}, {"ji_restraint": "unknown"}, {"ji_restraint": ""}):
        assert _cap_has_attacker(result, [{**attack, **mismatch}]), mismatch


def test_cap_preserves_second_attacker_when_only_one_is_disabled():
    result = analyze(chart("manual", "客户会回款吗", yao="7,9,7,8,7,9", datetime_str="2026-06-14 12:00"))
    chain = result["thinking_chain"]
    details = chain["step4_change_analysis"]["details"]
    assert {(d["position"], d.get("ji_restraint")) for d in details if d["line_role"] == "忌神"} == {
        (2, "change_disabled"), (6, None)}
    assert _cap_has_attacker(result, details)
    assert _cap_has_attacker(result, list(reversed(details)))
    assert chain["step5_synthesis"]["verdict_change"]["rule_id"] == "liuyao.yongshen_ke_yougen_chongjie"
