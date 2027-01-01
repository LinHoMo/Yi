"""《增删卜易》419、421、1054–1059 行。伏神可出与本卦持世分别核对。"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

from analyze import analyze  # noqa: E402
from chart import chart  # noqa: E402
from judge import facts, overlay  # noqa: E402
from narrate import brief  # noqa: E402
from render import render  # noqa: E402


def _read(lines, day="14"):
    return analyze(chart("manual", "客户会回款吗", yao=",".join(lines),
                         datetime_str=f"2026-06-{day} 12:00"))


def _payment(day, lines="887877", question="这笔货款能收回吗？"):
    return analyze(chart("manual", question, yao=",".join(lines),
                         datetime_str=f"2027-03-{day} 12:00"), auto_review=True)


@pytest.mark.parametrize("question,reminder", [
    ("这笔货款能收回吗？", "实际到账流水"),
    ("这笔投资能收回吗？", "以专业意见为准"),
])
def test_hidden_weight_flip_preserves_primary_score_and_financial_advice(question, reminder):
    # 《卜筮正宗》525、622 行给出绝地。此处锁定工程分及撤去第五步一项的反事实。
    result = _payment(12, question=question)
    chain = result["thinking_chain"]
    strength = chain["step3_strength_analysis"]
    final = chain["step5_synthesis"]
    assert strength["can_emerge"] is True and strength["effective_score"] == 1.8
    advanced = result["advanced_analysis"]
    detail, = advanced["hidden_spirit_analysis"]["details"]
    scored, = advanced["hidden_spirit_scoring"]["spirits"]
    assert detail["can_emerge"] is scored["can_emerge"] is True
    assert detail["emerge_score"] == scored["emerge_score"] == 1
    # 局部阻力仍须可见，不能在各层理由里覆盖飞伏合评。
    block, = scored["block_reasons"]
    assert "绝" in block and block in detail["reason"]
    assert any(block in line for line in chain["pattern_lines"])
    for text in (block, detail["reason"], *chain["pattern_lines"]):
        assert "伏神不得出" not in text
    assert final["final_score"] == final["factor_contribution_verification"] == -0.89
    assert final["verdict"] == "凶"
    factor, = [f for f in final["factor_contributions"] if f["factor"] == "fu_shen"]
    assert factor["score"] == -2 and factor["name"] == "伏神有引拨但受阻"
    contrast = final["fu_sensitivity"]
    assert contrast["can_emerge"] is True and contrast["flip"] is True
    assert contrast["without_score"] == 1.11 and contrast["without_verdict"] == "吉"
    for text in (brief(result), render(result), render(result, "html")):
        assert "绝于飞" in text and "暂不据此断成败" in text
        assert reminder in text and "伏神不得出" not in text


def test_hidden_weight_score_crossing_zero_keeps_adverse_direction():
    result = _payment(12, "987878")
    final = result["thinking_chain"]["step5_synthesis"]
    contrast = final["fu_sensitivity"]
    assert final["final_score"] < 0 < contrast["without_score"]
    assert (final["verdict"], contrast["without_verdict"]) == ("平/不利", "平凶")
    assert contrast["flip"] is False
    for text in (brief(result), render(result)):
        assert "暂不据此断成败" not in text


@pytest.mark.parametrize("day,lines,can_emerge,score,label,flip", [
    (11, "887877", False, -2, "伏神不得出", True),      # 合评明确不允
    (10, "887877", True, -2, "伏神有引拨但受阻", False),  # 同为绝地，单撤不反转
    (10, "778777", True, 1, "伏神得出", None),          # 飞生伏，无绝
    (18, "887877", True, 1.5, "伏神得出", None),        # 飞空优先
    (28, "887877", False, -1, "伏神不得出", None),      # 日冲伏神豁免绝地，另有负项
])
def test_only_applied_severance_has_a_weight_contrast(day, lines, can_emerge, score, label, flip):
    result = _payment(day, lines)
    chain = result["thinking_chain"]
    assert chain["step3_strength_analysis"]["can_emerge"] is can_emerge
    final = chain["step5_synthesis"]
    factor, = [f for f in final["factor_contributions"] if f["factor"] == "fu_shen"]
    assert (factor["score"], factor["name"]) == (score, label)
    if flip is None:
        assert "fu_sensitivity" not in final
    else:
        assert final["fu_sensitivity"]["flip"] is flip
        assert final["fu_sensitivity"]["can_emerge"] is can_emerge
    if not flip:
        assert "绝于飞" not in brief(result)


@pytest.mark.parametrize("score,label", [(-2, "伏神受阻"), (1, "伏神得助")])
def test_missing_emergence_does_not_turn_a_local_factor_into_a_decision(score, label):
    from _step5_factors import build_factor_contributions

    factors = build_factor_contributions({"fu_shen_adjustment": score}, {})
    factor, = [f for f in factors if f["factor"] == "fu_shen"]
    assert factor["name"] == factor["reason"] == label


@pytest.mark.parametrize("day", ["14", "15"])
def test_hidden_wealth_under_world_is_not_the_world_line(day):
    result = _read("889777", day)
    chain = result["thinking_chain"]
    use = chain["step2_use_god_identification"]["selected_use_god"]
    world = next(y for y in result["original_hexagram"]["yao_lines"] if y["is_world"])
    assert use["is_fu_cang"] and use["position"] == world["position"]
    assert use["six_relation"] == "妻财" and world["six_relation"] == "官鬼"
    assert not chain["step3_strength_analysis"]["can_emerge"]
    for source in (result, chain):
        f = facts(source)
        assert not f["用神持世"] and not f["用神生世"]
    judgment = result["conclusion"]["judgment"]
    assert judgment["overlay"] == "OV-求财-DEF" and "必得" not in judgment["why"]


def test_hidden_wealth_can_emerge_without_holding_world():
    result = _read("787878")
    chain = result["thinking_chain"]
    use = chain["step2_use_god_identification"]
    assert use["selected_use_god"]["is_fu_cang"]
    assert use["selected_use_god"]["position"] == use["world_position"]
    assert chain["step3_strength_analysis"]["can_emerge"]
    assert not facts(result)["用神持世"] and overlay(result)["id"] != "OV-C1"


@pytest.mark.parametrize("day,can_emerge", [("14", False), ("15", True)])
def test_hidden_use_counts_as_present_only_when_available(day, can_emerge):
    # 《增删卜易》1055–1059 行。同盘子财伏世下，两日均无明财，可出才作有用。
    result = _read("778777", day)
    chain = result["thinking_chain"]
    use = chain["step2_use_god_identification"]
    selected = use["selected_use_god"]
    assert selected["is_fu_cang"] and not use["has_use_god_in_hexagram"]
    assert selected["position"] == use["world_position"]
    assert chain["step3_strength_analysis"]["can_emerge"] is can_emerge
    for source in (result, chain):
        f = facts(source)
        assert f["用神现"] is can_emerge
        assert not f["用神持世"]


def test_hidden_control_requires_emergence():
    result = _read("877777")
    chain = result["thinking_chain"]
    assert chain["step2_use_god_identification"]["selected_use_god"]["is_fu_cang"]
    assert facts(result)["用神克世"] and overlay(result)["id"] == "OV-C2"
    result = _read("877777", "15")
    assert not result["thinking_chain"]["step3_strength_analysis"]["can_emerge"]
    assert not facts(result)["用神克世"] and overlay(result)["id"] != "OV-C2"


def test_visible_wealth_holds_world_in_full_and_chain_only_readings():
    result = _read("987877")
    assert facts(result)["用神持世"] and facts(result["thinking_chain"])["用神持世"]
    assert overlay(result)["id"] == "OV-C1"


def test_scattered_moving_ji_is_not_counted_as_an_attacker():
    # 《增删卜易》553 行第六款。卯动化辰，变支被戌日冲散。
    result = analyze(chart("manual", "客户会回款吗", yao="9,8,7,8,7,7",
                           datetime_str="2026-09-09 12:00"))
    row, = result["thinking_chain"]["step4_change_analysis"]["details"]
    assert row["line_role"] == "忌神" and row["change_type"] == "化散"
    assert row["ji_restraint"] == "change_disabled"
    f = facts(result)
    assert f["动忌化而无力"] and f["忌神无力"] and f["动忌皆受制"]
    dissent = result["conclusion"]["judgment"]["dissent"]
    assert not any("忌神有力" in reason or "忌神发动" in reason for reason in dissent)


@pytest.mark.parametrize("day,modifier", [("17", 0.5), ("18", 1.0)])
def test_day_support_does_not_resolve_month_break_in_base_judgment(day, modifier):
    # 《增删卜易》692、991 行。辰日同气、巳日生丑，均有援而尚未填破。
    result = analyze(chart("manual", "客户会回款吗", yao="7,8,7,8,7,7",
                           datetime_str=f"2026-07-{day} 12:00"))
    strength = result["thinking_chain"]["step3_strength_analysis"]
    assert strength["day_modifier"] == modifier and strength["month_break_recoverable"]
    f = facts(result)
    assert f["日辰生扶"] and f["用神有根"] and f["用神月破"]
    assert result["conclusion"]["judgment"]["base_cell"] == "滞·中"
