"""用固定手排盘核对旁证。只检查已执行的条件及展示边界，不据断语取样。"""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

from chart import chart
from analyze import analyze, _reviewable
from narrate import brief, research
from render import render
from rule_trace import _comparison_facts, build_trace, reviewed_conditions
from thinking_chain import DEFAULT_PROFILE, YIMAO_PROFILE


def _read(lines, day, question="这笔货款能收回来吗", **options):
    board = chart("manual", question, yao=",".join(lines), datetime_str=f"2026-12-{day:02d} 09:00")
    return analyze(board, **options)


def _ids(reading):
    return {r["rule_id"] for r in reading["rule_trace"]}


def test_two_candidates_only_proven_hidden_movement_gets_priority():
    """《增删卜易》833、1396 行。固定两爻条件，单换月令或旬空检查排序。"""
    from engine.pipeline.step2 import step2_identify_use_god

    board = chart("manual", "朋友会在几月回复我的消息？", yao="7,7,7,8,7,7",
                  datetime_str="2027-01-06 10:00", utc_offset_min=480)
    for month, empty, position in (("丁丑", [], 2), ("甲寅", [], 6), ("丁酉", [], 2),
                                   ("", [], 2), ("丁丑", ["卯"], 6)):
        # 两现都保留。卯受酉日冲，月囚、月破或月令缺失时不因暗动优先，冲空另判。
        dt = dict(board["divination_time"], month_stem_branch=month)
        step = step2_identify_use_god(dict(board, divination_time=dt, empty_branches=empty))
        assert [x["position"] for x in step["use_god_positions"]] == [2, 6]
        assert step["selected_use_god"]["position"] == position


def test_calendar_can_suggest_a_month_without_implying_two_active_lines():
    board = chart("manual", "朋友会在几月回复我的消息？", yao="7,8,7,7,7,8",
                  datetime_str="2032-01-24 09:30", utc_offset_min=480)
    reading = analyze(board)
    assert not reading["advanced_analysis"]["triple_combo"]["has_triple_combo"]
    assert not reading["advanced_analysis"]["hidden_movement"]["has_hidden_movement"]
    report = render(reading)
    assert "原神贪合忘生" not in report and "二爻动" not in report
    assert "酉月" in report and "三合虚一待用" in report


@pytest.mark.parametrize("lines, day, key, fact", [
    ("887778", 13, "qiu_cai_xiong_chi_shi", "三爻兄弟申持世"),
    ("878876", 28, "qiu_cai_xiong_chi_shi", "上爻兄弟子持世"),
    ("778868", 18, "heban", "五爻亥发动，逢日辰寅合绊"),
    ("778688", 19, "heban", "四爻丑发动，逢月建子合绊"),
    ("766977", 19, "heban", "原神四爻午动化未，本位回头相合"),
])
def test_condition_and_review_boundary(lines, day, key, fact):
    reading = _read(lines, day, auto_review=True)
    main = [r for r in reading["rule_trace"] if r["stage"] != "旁证"]
    without = {**reading, "rule_trace": main}
    event, = [r for r in reading["rule_trace"] if r["stage"] == "旁证"]
    assert event["rule_id"] == "liuyao." + key
    assert fact in event["condition"] and event["limitation"]
    assert reviewed_conditions(reading) == reviewed_conditions(without)
    assert _reviewable(reading) == _reviewable(without)
    assert _comparison_facts(reading) == _comparison_facts(without)
    assert brief(reading) == brief(without)
    if not _reviewable(without):
        assert not reading.get("profile_comparison")


@pytest.mark.parametrize("lines, day, claim", [
    ("887778", 13, "B001-A21"),
    ("778868", 18, "B001-A23"),
])
def test_reviewed_proof_only_in_full_trace(lines, day, claim):
    reading = _read(lines, day)
    event, = [r for r in reading["rule_trace"] if r["stage"] == "旁证"]
    assert claim in {card["claim_id"] for card in event["evidence"]}
    assert claim in research(reading) and claim not in brief(reading)
    other = _read(lines, day, profile_id=YIMAO_PROFILE)
    assert event["rule_id"] not in _ids(other)


@pytest.mark.parametrize("lines, day", [
    ("779788", 28),  # 变支逢合
    ("877878", 11),  # 暗动
    ("987777", 8),   # 兜底类型“化合”
    ("977878", 8),   # 用神六合分支未按原神化扶解释
])
def test_other_harmonies_do_not_prove_binding(lines, day):
    assert "liuyao.heban" not in _ids(_read(lines, day))


def test_wealth_exceptions_and_missing_trigger():
    key = "liuyao.qiu_cai_xiong_chi_shi"
    assert key not in _ids(_read("777888", 26))  # 日月作财，方向规则未触发
    assert key not in _ids(_read("969898", 16))  # 兄弟持世化财
    assert key not in _ids(_read("887778", 13, "能买到珠宝吗"))
    assert key not in _ids(_read("887778", 13, "本月股价能涨吗"))
    assert key not in _ids(_read("887778", 13, "钱能找回吗"))
    reading = _read("887778", 13)
    chain = reading["thinking_chain"]
    chain["step5_synthesis"]["direction_caps"] = []
    assert all(row["rule_id"] != key for row in build_trace(chain, reading["conclusion"], DEFAULT_PROFILE))


@pytest.mark.parametrize("question", [
    "我本周能付清欠款吗", "我明天可以付清这笔货款吗", "我会在周五前把货款付给客户吗",
    "我们能按时向供应商支付尾款吗", "我何时可以付给对方尾款",
])
def test_explicit_payment_does_not_trigger_collection_evidence(question):
    for profile in (DEFAULT_PROFILE, YIMAO_PROFILE):
        reading = _read("887778", 13, question, profile_id=profile)
        ctx = reading["thinking_chain"]["step2_use_god_identification"]["question_context"]
        assert ctx["payer"] and not ctx.get("collecting") and not ctx["domain"]
        assert "liuyao.qiu_cai_xiong_chi_shi" not in _ids(reading)
        assert "待还余额" in brief(reading) and "对方尚未付款" not in brief(reading)


@pytest.mark.parametrize("date, lines, on_day, emerges, extra", [
    ("2026-02-24", "878887", False, False, 0.0),  # 飞空，合评不得出
    ("2026-02-24", "787778", False, True, 1.5),   # 飞空，合评可出
    ("2026-12-12", "877777", False, False, 0.0),  # 飞来生伏，仍受阻
    ("2026-12-12", "778777", False, True, 1.0),   # 飞来生伏，可出
    ("2026-01-20", "778787", False, False, 0.0),  # 飞破，伏神休囚受冲
    ("2026-12-01", "878887", True, True, 1.0),    # 伏神临日且合评可出
    ("2026-01-14", "778787", True, False, 0.0),   # 临日已入合评，不绕过旺飞克伏
    ("2026-12-12", "787778", False, False, -2.0), # 绝于飞原负项不变
])
def test_hidden_spirit_bonus_requires_no_explicit_block(date, lines, on_day, emerges, extra):
    from step5 import compute_fu_shen_adjustment

    board = chart("manual", "我本周能付清欠款吗", yao=",".join(lines), datetime_str=date + " 09:00")
    reading = analyze(board)
    chain = reading["thinking_chain"]
    use = chain["step2_use_god_identification"]
    strength = chain["step3_strength_analysis"]
    assert use["selected_use_god"]["is_at_day"] is on_day
    assert strength["has_fu_cang"] and strength["can_emerge"] is emerges
    score, note = compute_fu_shen_adjustment(use, strength, reading)
    assert score == extra and bool(note) == bool(extra)
    factors = chain["step5_synthesis"]["factor_contributions"]
    assert [f["score"] for f in factors if f["factor"] == "fu_shen"] == ([extra] if extra else [])


@pytest.mark.parametrize("value", [None, 0, "", "false"])
def test_missing_or_malformed_emergence_is_not_a_block(value):
    from step3 import _real_hidden_can_emerge
    from step5 import compute_fu_shen_adjustment

    reading = _read("778777", 12, "我本周能付清欠款吗")
    chain = reading["thinking_chain"]
    use = chain["step2_use_god_identification"]
    strength = chain["step3_strength_analysis"]
    category = use["use_god_category"]
    rows = reading["advanced_analysis"]["hidden_spirit_analysis"]["details"]
    row = next(r for r in rows if r["missing_relation"] == category)
    assert row.pop("can_emerge") is True
    assert _real_hidden_can_emerge(reading, category) is None
    assert compute_fu_shen_adjustment(use, strength, reading)[0] == 1.0
    row["can_emerge"] = value
    assert _real_hidden_can_emerge(reading, category) is None
    assert compute_fu_shen_adjustment(use, strength, reading)[0] == 1.0


@pytest.mark.parametrize("date, lines, hidden, moving", [
    ("2026-12-12", "788878", [(2, "寅")], 0),  # 原神暗动
    ("2026-06-17", "788878", [(3, "辰")], 0),  # 飞爻暗动，所伏午火不随之暗动
    ("2026-12-14", "788878", [], 0),           # 同一飞爻日破
    ("2026-12-12", "768878", [], 1),           # 二爻已明动
    ("2026-12-12", "788876", [(2, "寅")], 1),  # 上爻明动与二爻暗动并存
])
def test_hidden_use_keeps_board_movement_without_scoring_it_twice(date, lines, hidden, moving):
    from render import render

    board = chart("manual", "我本周能付清欠款吗", yao=",".join(lines), datetime_str=date + " 09:00")
    reading = analyze(board)
    chain = reading["thinking_chain"]
    strength = chain["step3_strength_analysis"]
    change = chain["step4_change_analysis"]
    synthesis = chain["step5_synthesis"]
    assert strength["has_fu_cang"] and strength["use_god_branch"] == "午"
    assert strength["use_god_position"] == 3 and not strength["is_an_dong"]
    assert [(row["position"], row["branch"]) for row in strength["hidden_movement"]] == hidden
    assert strength["base_score"] == strength["effective_score"]
    assert strength["hidden_movement_modifier"] == synthesis["hidden_movement_modifier"] == 0
    assert change["has_hidden_movement"] == bool(hidden) and change["moving_count"] == moving
    assert synthesis["hidden_movement_count"] == len(hidden)
    assert ("另见暗动" in brief(reading)) == bool(hidden)
    if hidden and not moving:
        report = render(reading)
        assert "无明动，另见暗动" in report and "静卦无动爻" not in report


def test_moving_line_and_hidden_movement_reach_both_report_formats():
    from render import render, render_html

    reading = _read("797877", 13, "我本周能付清欠款吗")
    assert "第2爻动，另见暗动" in brief(reading)
    assert "**变卦**：家人，另见暗动" in render(reading)
    html = render_html(reading)
    assert html.count(" · 另见暗动</text>") == 2  # 宽窄卦盘各一
    for layout in ("w", "n"):
        assert f'id="hexagram-title-{layout}">卦盘：本卦 小畜，变卦 家人，另见暗动</title>' in html
    assert "第6爻 螣蛇 兄弟 卯 暗动。变爻位：2" in html


@pytest.mark.parametrize("question, subject, advice", [
    ("我本周能付清欠款吗", "本人还款", "还款"),
    ("客户本周能付清欠款给我吗", "款项收回", "回款"),
    ("他本周能付清欠款吗", "偿债能力", "偿债"),
])
def test_same_deadline_preserves_payment_role_and_topic_lookup(question, subject, advice):
    """本人还款沿用款项主题键。切换两书主次时，展示和追债旁证仍按角色区分。"""
    from chain_tables import question_subject

    for primary, other in ((DEFAULT_PROFILE, YIMAO_PROFILE), (YIMAO_PROFILE, DEFAULT_PROFILE)):
        reading = _read("777777", 8, question, profile_id=primary, compare_profile_id=other)
        use = reading["thinking_chain"]["step2_use_god_identification"]
        ctx = use["question_context"]
        assert ctx["focus"] == ("偿债能力" if subject == "偿债能力" else "款项收回")
        assert ctx["payer"] == (subject == "本人还款")
        assert (question_subject(ctx), ctx["advice"]) == (subject, advice)
        assert use["use_god_category"] == "妻财"
        assert ctx["use_key"] == ("讨债" if subject == "款项收回" else "钱")
        assert reading["conclusion"]["应期窗口"]["所问时段"] == {
            "原词": "本周", "起": "2026-12-08", "止": "2026-12-13"}
        trace = research(reading)
        assert ("B009-A14" in trace) == (subject == "款项收回")
        for label in ("本人还款", "款项收回", "偿债能力"):
            assert (label + "取妻财" in trace) == (label == subject)
        short = brief(reading)
        assert ("还款进度" in short) == (subject == "本人还款")
        assert ("到账" in short) == (subject == "款项收回")


@pytest.mark.parametrize("question, subject", [
    ("客户付给我", "款项收回"), ("客户明天能把货款付给我吗", "款项收回"),
    ("我本周能收到客户付给我的货款吗", "款项收回"), ("客户何时能支付给我们", "款项收回"),
    ("他能付清欠款给我吗", "款项收回"), ("他本周能付清欠款吗", "偿债能力"),
    ("我付清了货款，可以退款吗", "款项收回"),
])
def test_recipient_and_third_party_are_not_the_payer(question, subject):
    reading = _read("887778", 13, question)
    ctx = reading["thinking_chain"]["step2_use_god_identification"]["question_context"]
    assert not ctx["payer"] and ctx["focus"] == subject
    assert bool(ctx.get("collecting")) == (subject == "款项收回" and "欠款" in question)
    assert "待还余额" not in brief(reading)


@pytest.mark.parametrize("question", ["客户会交付给我吗", "我已付清货款，明天能发货吗"])
def test_delivery_is_not_a_payment_question(question):
    from chain_tables import question_context
    ctx = question_context(question)
    assert not ctx["payer"] and ctx["focus"] != "款项收回"


def test_moving_source_can_be_checked_by_day_without_being_absent():
    board = chart("manual", "这位朋友会在七天内回复我的消息吗？", yao="7,8,8,9,7,8",
                  datetime_str="2027-01-01 10:00", utc_offset_min=480)
    reading = analyze(board)
    chain = reading["thinking_chain"]
    yuan = chain["step2_use_god_identification"]["yuan_shen"]
    assert any(p["position"] == 4 and p["is_moving"] for p in yuan["positions"])
    step = chain["step5_synthesis"]
    reason = next(x["reason"] for x in step["factor_contributions"] if x["factor"] == "classical")
    for text in (step["pattern_verdict_note"], reason, render(reading)):
        assert "原神受日辰克制" in text and "原神缺位" not in text
    assert "原神失位" not in chain["pattern_tags"]


@pytest.mark.parametrize("present,month,day,reason", [
    (False, "水", "土", "原神缺位"),
    (True, "水", "土", "原神受日辰克制"),
    (True, "土", "金", "原神受月建克制"),
    (True, "土", "土", "原神受日月克制"),
    (True, "木", "火", "原神未得日月生扶"),
    (True, "木", "", "生扶资料不全"),
    (True, "金", "水", None),
])
def test_source_limits_explain_only_triggered_conditions(present, month, day, reason):
    """《增删卜易》551、1725 行。有位受克与缺位分开，日月生扶按项目口径。"""
    from engine.pipeline.step5 import compute_classical_adjustment
    from engine.pipeline.step4 import _user_reason

    yuan = {"element": "水", "positions": [{"position": 4, "is_moving": True}] if present else []}
    selected = {"use_god_category": "兄弟", "yuan_shen": yuan}
    strength = {"strength_level": "极旺", "month_element": month, "day_element": day}
    result = compute_classical_adjustment({}, {}, selected, strength, {}, "")
    notes = result["classical_notes"]
    if reason is None:
        assert not notes and "yuanshen_missing" not in result["pattern_flags"]
    else:
        assert reason in notes[0] and reason in _user_reason(notes[0])
        assert "无原神发动" not in result["pattern_verdict_note"]
        assert "项目规则加扣" in _user_reason(notes[1])


def test_missing_source_or_medical_cap_do_not_authorize_a_judgment():
    key = "liuyao.yuan_shen_wu_li"
    reading = _read("777777", 11)
    assert "yuanshen_missing" in reading["thinking_chain"]["step5_synthesis"]["pattern_flags"]
    assert key not in _ids(reading)
    limited = _read("996698", 9, "父亲久病能好吗")
    caps = limited["thinking_chain"]["step5_synthesis"]["direction_caps"]
    assert any(row["rule_id"] == key for row in caps)
    assert key not in _ids(limited)
    assert [row["stage"] for row in limited["rule_trace"]] == ["取用", "限制"]


def _synthetic_combo(branches, moving, month, day, empty=()):
    """只给三合所需的爻与日月，隔离卦名、题意和评分。"""
    from engine.classical.classical_enhancements import analyze_triple_combo

    lines = [{"position": i, "earthly_branch": b, "is_moving": i in moving}
             for i, b in enumerate(branches, 1)]
    return analyze_triple_combo({
        "original_hexagram": {"yao_lines": lines},
        "divination_time": {"month_stem_branch": month, "day_stem_branch": day},
        "empty_branches": empty,
    })


@pytest.mark.parametrize("month,day,empty,hidden,damage", [
    ("丙戌", "乙卯", (), 0, ["辰月破"]),
    ("乙巳", "甲午", (), 0, ["子日破"]),  # 子水月囚
    ("乙巳", "甲午", ("子",), 0, []),  # 冲空另判
    ("丙申", "甲午", (), 1, []),  # 子水月相，只一暗
    ("乙巳", "甲辰", (), 0, []),  # 水局入墓不等于爻破
])
def test_pending_combo_separates_line_damage_from_broken_formation(month, day, empty, hidden, damage):
    """《增删卜易》692、833、989 行。受损的是卦内实爻，动数不足不作破局。"""
    combo = _synthetic_combo("申子辰", (), month, day, empty)
    assert not combo["has_triple_combo"] and not combo["details"]
    row, = combo["pending_details"]
    assert row["hidden_count"] == hidden and row["material_issues"] == damage
    assert row["combo_status"] == "待用" and row["combo_score_mod"] == 0
    assert not row["combo_issues"] and "破局" not in row["description"]


@pytest.mark.parametrize("month,day,fill", [
    ("丙戌", "甲辰", "日(辰)"),
    ("甲辰", "丙戌", "月(辰)"),
])
def test_calendar_fill_is_neither_a_moving_line_nor_a_damaged_line(month, day, fill):
    """《卜筮全书》5511–5512 行。补字本身受冲，卦内没有该实爻。"""
    combo = _synthetic_combo("申子", (1,), month, day)
    assert not combo["has_triple_combo"] and not combo["details"]
    row, = combo["pending_details"]
    assert set(row["positions"]) == {1, 2, fill}
    assert (row["moving_count"], row["hidden_count"], row["static_count"]) == (1, 0, 1)
    assert not row["material_issues"] and "二爻动" not in row["description"]


def test_same_branch_keeps_one_seat_and_prefers_the_moving_line():
    # 同支两明动仍是一席。第二个申才动时，不能沿用第一个静申的位置。
    one = _synthetic_combo("申子申辰", (1, 3), "丙申", "乙卯")
    assert not one["has_triple_combo"] and one["pending_details"][0]["moving_count"] == 1
    two = _synthetic_combo("申子申辰", (2, 3), "丙申", "乙卯")
    row, = two["details"]
    assert two["has_triple_combo"] and not two["pending_details"]
    assert row["positions"] == [2, 3, 4] and row["moving_count"] == 2
    assert row["hidden_count"] == 0 and row["combo_status"] == "完整"
    # 同支先静后动，静子的日破也不能留在已选明动子爻上。
    mixed = _synthetic_combo("申子子辰", (3,), "乙巳", "甲午")
    pending, = mixed["pending_details"]
    assert pending["positions"] == [1, 3, 4] and not pending["material_issues"]


@pytest.mark.parametrize("branches,active", [("申子辰", (3,)), ("子辰", (2,))])
def test_day_clash_that_supplies_hidden_movement_cannot_also_break_combo(branches, active):
    """《增删卜易》767、833 行。一明一暗可作两动，申月午日冲子不再另记破。"""
    combo = _synthetic_combo(branches, active, "丙申", "甲午")
    row, = combo["details"]
    assert combo["has_triple_combo"] and not combo["pending_details"]
    assert (row["moving_count"], row["hidden_count"]) == (1, 1)
    assert row["combo_status"] == "完整" and not row["combo_issues"] and row["combo_score_mod"] == 0
    assert "二爻动" not in row["description"] and "破局" not in row["description"]
    if "申" not in branches:
        assert "月(申)" in row["positions"] and "一明一暗" in row["description"]
    # 只换成月囚，子不再暗动。若原来还靠月补申，则现在连三支都不齐。
    weak = _synthetic_combo(branches, active, "乙巳", "甲午")
    assert not weak["has_triple_combo"] and not weak["details"]
    if "申" in branches:
        assert weak["pending_details"][0]["material_issues"] == ["子日破"]
    else:
        assert not weak["pending_details"]


def test_pending_month_break_filled_today_unless_opposed():
    """《增删卜易》692 行。当日填实，另有有效动克则仍破。"""
    plain = _synthetic_combo("申子辰未", (), "丙午", "甲子")
    opposed = _synthetic_combo("申子辰未", (4,), "丙午", "甲子")
    assert not plain["pending_details"][0]["material_issues"]
    assert opposed["pending_details"][0]["material_issues"] == ["子月破"]


def test_unverified_material_weight_reversal_pauses_main_answer():
    from render import render_html
    from thinking_chain import step5_synthesize

    for lines, dt, flip in (("788877", "2026-09-22 14:00", True),
                            ("777777", "2024-06-15 10:00", False)):
        board = chart("manual", "这项合作能成功吗", yao=",".join(lines),
                      datetime_str=dt, utc_offset_min=480)
        reading = analyze(board)
        chain = reading["thinking_chain"]
        step = chain["step5_synthesis"]
        test = step["material_sensitivity"]
        assert test["flip"] is flip
        # 在另一份输入中独立移除材料受损，保留候选及所有其他判断条件。
        adv = reading["advanced_analysis"]
        tc = adv["triple_combo"]
        cleared = [dict(row, material_issues=[]) for row in tc["pending_details"]]
        clean = dict(adv, triple_combo=dict(tc, pending_details=cleared))
        ctx = {f"_step{i}_data": next(v for k, v in chain.items() if k.startswith(f"step{i}_"))
               for i in range(1, 5)}
        other = step5_synthesize(dict(reading, advanced_analysis=clean, **ctx))
        assert "material_sensitivity" not in other
        assert (test["without_score"], test["without_verdict"]) == (other["final_score"], other["verdict"])
        assert any(row["material_issues"] for row in tc["pending_details"])
        for text in (brief(reading), render(reading), render_html(reading)):
            assert ("古籍未定这项权重" in text) is flip
            if flip:
                assert step["verdict"] in text and other["verdict"] in text
                assert "暂不据此断成败" in text and "卯月破" in text


@pytest.mark.parametrize("date,heading,active", [
    ("2026-01-04", "冲空", False),  # 休囚逢冲空
    ("2026-04-24", "冲空", False),  # 冲空又月破
    ("2026-02-04", "冲空", True),   # 另有月旺相，步骤三可独立认暗动
    ("2026-03-08", "日破", False),
    ("2026-09-04", "暗动", True),
])
def test_text_pattern_heading_uses_the_line_evidence(date, heading, active):
    from engine_format import format_reading_output, format_text_output

    # 取本卦可见用神，让格局标题与伏神撤项停判分开核对。
    board = chart("manual", "朋友会回复吗", yao="7,8,7,8,7,8",
                  datetime_str=date + " 10:00", utc_offset_min=480)
    reading = analyze(board)
    row, = reading["advanced_analysis"]["hidden_movement"]["details"]
    assert bool(reading["thinking_chain"]["step3_strength_analysis"]["hidden_movement"]) is active
    report = format_reading_output(reading)
    rows = [s.strip() for s in report.splitlines() if s.strip().startswith(("· 冲空：", "· 日破：", "· 暗动："))]
    assert rows == [f"· {heading}：{row['description']}"]
    fallback = format_text_output({k: v for k, v in reading.items() if k != "thinking_chain"})
    rows = [s.strip() for s in fallback.splitlines() if s.strip().startswith(("[冲空]", "[日破]", "[暗动]"))]
    assert rows == [f"[{heading}] {row['description']}"]


def test_legacy_reports_pause_if_withdrawing_hidden_spirit_penalty_flips_direction(capsys):
    from output import output_result

    board = chart("manual", "这项合作能成功吗", yao="7,8,7,8,7,8",
                  datetime_str="2026-02-04 10:00", utc_offset_min=480)
    reading = analyze(board)
    chain = reading["thinking_chain"]
    step = chain["step5_synthesis"]
    assert step["fu_sensitivity"]["flip"] is True
    assert step["verdict"] == "凶" and step["fu_sensitivity"]["without_verdict"] == "平吉"
    raw = {k: v for k, v in reading.items() if k not in ("thinking_chain", "conclusion")}
    for fmt in ("text", "html"):
        output_result(dict(raw, section_advice=["旧方向建议"]), chain, fmt, "brief", None)
        report = capsys.readouterr().out
        for label in ("方向待核", "绝于飞", "「凶」", "「平吉」", "暂不据此断成败"):
            assert label in report
        assert "旧方向建议" not in report and "判　语：" not in report


def test_text_pattern_replay_never_uses_a_mixed_summary_as_hidden_movement():
    """旧档总开关可能为真。按逐爻类型分列，不能把日破、冲空或旧休囚档串入暗动。"""
    from copy import deepcopy
    from engine_format_report import build_patterns

    hm = {"has_hidden_movement": True, "summary": "旧总述含暗动及其他爻", "details": [
        {"type": "冲空则实", "description": "初爻冲空"},
        {"type": "日破", "is_day_break": True, "description": "二爻日破"},
        {"type": "暗动(休囚，三分力)", "month_strength": "休", "description": "旧档三分力"},
        {"type": "暗动(中和，中力)", "is_day_break": True, "description": "旧档日破误标"},
        {"type": "暗动(旺相，七分布动)", "month_strength": "旺", "description": "五爻暗动"},
    ]}
    original = deepcopy(hm)
    lines = [s.strip() for s in build_patterns({"hidden_movement": hm}, {}, {}) if s.strip().startswith("· ")]
    assert sorted(lines) == sorted(["· 冲空：初爻冲空", "· 日破：二爻日破", "· 暗动：五爻暗动"])
    assert hm == original
    for details in ([], hm["details"][:4]):
        assert not any("暗动：" in s for s in build_patterns({"hidden_movement": dict(hm, details=details)}, {}, {}))


def test_text_pattern_does_not_mix_pending_and_active_triples():
    from engine_format import format_text_output
    from engine_format_report import build_patterns

    combo = _synthetic_combo("申子辰寅午戌", (1, 2), "乙巳", "乙卯")
    active, = combo["details"]
    pending, = combo["pending_details"]
    rows = [s.strip() for s in build_patterns({"triple_combo": combo}, {}, {}) if s.strip().startswith("· ")]
    assert rows == [f"· 三合局：{active['description']}", f"· 三合待用：{pending['description']}"]
    board = chart("manual", "这项合作能成功吗", yao="7,8,7,8,7,8",
                  datetime_str="2026-02-04 10:00", utc_offset_min=480)
    fallback = format_text_output(dict(board, advanced_analysis={"triple_combo": combo}))
    rows = [s.strip() for s in fallback.splitlines() if s.strip().startswith("[三合")]
    assert rows == [f"[三合] {active['description']}", f"[三合待用] {pending['description']}"]


@pytest.mark.parametrize("question,required,excluded", [
    ("这项合作能成功吗", ("暂不据此断成败", "古籍未定这项权重", "卯月破"), ("应期参考",)),
    ("这项合作何时有结果？", ("应期参考", "2026-09-27"), ("方向待核",)),
    ("朋友会在几月回复我的消息？", ("月份参考", "2027年3月至4月"), ("候选日", "2026-09-27")),
    ("明天是否适合投资", ("期内无候选", "2026-09-23", "以专业意见为准"), ("2026-09-27",)),
    ("帮我看看", ("待补充",), ("候选日", "方向待核")),
])
def test_legacy_reports_respect_withdrawal_and_timing(capsys, question, required, excluded):
    from copy import deepcopy
    from engine_format import format_reading_output, format_text_output
    from output import output_result

    board = chart("manual", question, yao="7,8,8,8,7,7", datetime_str="2026-09-22 14:00", utc_offset_min=480)
    reading = dict(analyze(board), section_advice=["旧方向建议"])
    chain = reading["thinking_chain"]
    assert chain["step5_synthesis"]["material_sensitivity"]["flip"]
    original = deepcopy(reading)
    raw = {k: v for k, v in reading.items() if k != "conclusion"}
    split = {k: v for k, v in reading.items() if k != "thinking_chain"}
    report = format_reading_output(reading)
    assert report == format_text_output(reading) == format_reading_output(split, chain)
    for depth in ("brief", "standard", "full"):
        output_result(raw, chain, "text", depth, None)
        text = capsys.readouterr().out
        if depth == "full":
            assert text.strip() == report.strip()
        for token in required:
            assert token in text
        for token in (*excluded, "判　语：", "旧方向建议", "【趋避建议】"):
            assert token not in text
    # 旧入口可能单独传入五步链，尚无 analyze 组装的窗口。HTML 也须按同一时段和单位作答。
    for supplied_chain in (chain, None):
        output_result(raw, supplied_chain, "html", "full", None)
        html = capsys.readouterr().out
        for token in required:
            assert token in html
        for token in (*excluded, "旧方向建议"):
            assert token not in html
    assert reading == original and "conclusion" not in raw and "thinking_chain" not in split


def test_legacy_text_keeps_stable_timing_policy_and_advice(capsys):
    from output import output_result

    board = chart("manual", "这项合作何时有结果？", yao="7,7,7,7,7,7",
                  datetime_str="2024-06-15 10:00", utc_offset_min=480)
    reading = dict(analyze(board), section_advice=["保留原建议"])
    chain = reading["thinking_chain"]
    assert chain["step5_synthesis"]["material_sensitivity"]["flip"] is False
    output_result(reading, chain, "text", "full", None)
    text = capsys.readouterr().out
    assert "判　语：" in text and "【趋避建议】" in text and text.count("保留原建议") == 1


def test_legacy_stable_month_window_with_separate_chain(capsys):
    import json
    from output import output_result

    board = chart("manual", "朋友会在几月回复我的消息？", yao="7,7,7,7,7,7",
                  datetime_str="2024-06-15 10:00", utc_offset_min=480)
    reading = analyze(board)
    chain = reading["thinking_chain"]
    assert chain["step5_synthesis"]["material_sensitivity"]["flip"] is False
    raw = {k: v for k, v in reading.items() if k not in ("thinking_chain", "conclusion")}
    for fmt in ("text", "html"):
        output_result(raw, chain, fmt, "full", None)
        report = capsys.readouterr().out
        assert "寅月" in report and "2025年2月至3月" in report and "2024年8月至9月" in report
        assert "2024-06-25" not in report and "没有足够的应期依据" not in report
    output_result(raw, chain, "json", "full", None)
    assert "conclusion" not in json.loads(capsys.readouterr().out)
    assert "thinking_chain" not in raw and "conclusion" not in raw
