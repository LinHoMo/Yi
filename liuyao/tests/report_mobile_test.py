# -*- coding: utf-8 -*-
"""报告移动端与可访问性静态回归（不依赖浏览器）。

背景（全局审计批次）：六爻 HTML 报告在窄屏上有三处硬伤——问句 `white-space:nowrap`
横向溢出、卦盘 SVG 等比缩到手机上标注只剩 ~4px、次要文字对比度 3.1–3.6 低于 AA 的 4.5；
卦盘没有读屏名称；`warnings`／`lineage` 算出来了但报告不显示。

本门用静态判据守住修复（真实视口验收另做人工/浏览器实测）：
  ① 次要文字色对四种纸色底的对比度 ≥4.5；
  ② 问句用可换行类，且窄屏 media 段取消 nowrap；
  ③ SVG 有 role="img" 与 <title>/<desc>，CSS 给 min-width（不靠缩小字号适配）；
  ④ 有 viewport meta；
  ⑤ 告警与版本信息在 md 与 html 两路都出现；
  ⑥ 内核 markdown 标题转义（注入面）。

原生 pytest 风格（无 main()）；不进 bridge_test.py 注册表。
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

import pytest

_DISC = Path(__file__).resolve().parents[1]
for _p in (_DISC / "scripts", _DISC / "core"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from chart import chart  # noqa: E402
from analyze import analyze  # noqa: E402
from engine_format_report import build_timing  # noqa: E402
from labels_loader import load as load_labels  # noqa: E402
from narrate import brief  # noqa: E402
from render import render, render_html  # noqa: E402
from visualization import generate_hexagram_diagram  # noqa: E402
from yishu_core.report.html import md_to_html  # noqa: E402

CSS = (_DISC / "assets" / "report.css").read_text(encoding="utf-8")
PAPER_BACKGROUNDS = ("#efe7d5", "#faf6ec", "#fdfaf2", "#f6f2e7", "#f4ecd9")


def _reading(q, yao="7,8,9,7,6,8"):
    return analyze(chart("manual", q, yao=yao, datetime_str="2026-12-10 15:00"))


@pytest.mark.parametrize("verdict", ["吉", "大吉"])
def test_timing_report_uses_favorable_fallback_only_without_dates(verdict):
    fallback = load_labels("advice")["yingqi_sushi"]
    assert fallback in build_timing({"verdict": verdict, "yingqi_dates": {"dates": []}})

    dated = build_timing({"verdict": verdict, "yingqi_dates": {"dates": [{"date": "2026-06-15"}]}})
    assert any("2026-06-15" in line for line in dated)
    assert fallback not in dated


@pytest.mark.parametrize("verdict", ["凶", "平凶", "平", ""])
def test_timing_report_excludes_favorable_fallback_for_other_verdicts(verdict):
    assert load_labels("advice")["yingqi_sushi"] not in build_timing({"verdict": verdict})


@pytest.mark.parametrize("question,yao,when", [
    ("客户会回款吗", "886786", "2026-06-14 12:00"),
    ("合同能签吗", "777777", "2026-12-10 15:00"),
    ("何时收到回款？", "787797", "2026-06-10 12:00"),
])
def test_unscored_yimao_text_preserves_verdict_without_fabricating_scores(question, yao, when):
    from engine_format import format_reading_output

    source = chart("manual", question, yao=",".join(yao), datetime_str=when)
    result = analyze(source, profile_id="liuyao.profile.yimao")
    chain = result["thinking_chain"]
    step = chain["step5_synthesis"]
    assert step["final_score"] is None
    report = format_reading_output(result)
    assert f"判　语：{step['verdict']}" in report and f"◖ {step['verdict']} ◗" in report
    assert step["verdict_description"] in report
    assert not any(s in report for s in ("评分", "0.00分", "信号强度", "信号　强度", "None"))
    if chain["step3_strength_analysis"]:
        assert "旺衰等级" in report
    if step["yingqi_dates"]["dates"]:
        assert step["yingqi_dates"]["dates"][0]["date"] in report
    else:
        assert "应期推断：待定" in report


def test_text_report_distinguishes_missing_score_from_zero():
    from engine_format import format_reading_output

    step = {"verdict": "平", "base_score": 0, "signal_strength": 0}
    chain = {"step5_synthesis": step}
    assert "评分" not in format_reading_output({}, chain)
    step["final_score"] = 0
    report = format_reading_output({}, chain)
    assert "平（0.00分）" in report and "综合评分：0.00" in report
    assert "评分明细：基础旺衰 0.00" in report and "信号强度：0" in report


@pytest.mark.parametrize("question,god", [
    ("能从二手买卖平台买到这件衣服吗？", "父母"),
    ("我能买到那艘船吗？", "父母"),
    ("我能从宠物买卖平台买到这只兔子吗？", "子孙"),
    ("奶牛买卖中我能否买到这头牛？", "子孙"),
    ("卖牛马的货款能收回吗？", "妻财"),
    ("买牛后能盈利吗？", "妻财"),
    ("这件衣服能在二手买卖平台买到同款吗？", "父母"),
    ("这只兔子能在买卖平台买到一只吗？", "子孙"),
    ("这艘船能在二手买卖市场买到同型号的两艘吗？", "父母"),
    ("这辆车能再购得一辆同型号的吗？", "父母"),
    ("这种鹦鹉，能通过宠物买卖平台买到2只吗？", "子孙"),
    ("这种奶牛，能从牲畜买卖平台购入十头吗？", "子孙"),
    ("這隻兔子，能在買賣平台買到兩隻嗎？", "子孙"),
    ("这条狗，在车船买卖平台能买到一条吗？", "子孙"),
    ("这只兔子能在买卖平台买到一件同款衣服吗？", "父母"),
    ("这件衣服能在宠物买卖平台买到同款的兔子吗？", "子孙"),
    ("这件衣服，买到同款后转卖能获利吗？", "妻财"),
    ("这种奶牛买到两头后，卖掉的货款能收回吗？", "妻财"),
])
def test_purchase_subject_and_receipt_trace(question, god):
    source = chart("manual", question, yao="7,7,7,7,7,7", datetime_str="2026-08-15 12:00")
    for profile, rule in [(None, "liuyao.wealth_use"), ("liuyao.profile.yimao", "liuyao.yimao.wealth")]:
        a = analyze(source, profile_id=profile)
        s2 = a["thinking_chain"]["step2_use_god_identification"]
        assert s2["use_god_category"] == god
        assert (s2["question_context"]["class"] == "求财") == (god == "妻财")
        assert a["rule_trace"][0]["rule_id"] == (rule if god == "妻财" else None)


@pytest.mark.parametrize("question,focus,god", [
    ("这件衣服能在二手买卖平台买到另一件同款吗？", "购买衣物", "父母"),
    ("这只猫能在买卖平台买到另一只吗？", "购买动物", "子孙"),
    ("这只猫我能在买卖平台买到相同品种的吗？", "购买动物", "子孙"),
    ("这款车能在买卖网站买到另外一辆相同型号的吗？", "购买车船", "父母"),
    ("已付货款，能买到这辆车吗", "购买车船", "父母"),
    ("货款已经付了，能买到这件衣服吗", "购买衣物", "父母"),
    ("这只猫，货款已付清，还能买到另一只吗？", "购买动物", "子孙"),
    ("买车是否有利可图", "买卖获利", "妻财"),
    ("买这件外套转卖有利可图吗", "买卖获利", "妻财"),
    ("货款付清后买车能有利可图吗？", "买卖获利", "妻财"),
    ("已付货款，买到这辆车后能退款吗？", "款项收回", "妻财"),
    ("货款已经付了，没买到这辆车，能退吗？", "款项收回", "妻财"),
    ("已付货款，买车的钱能否返还？", "款项收回", "妻财"),
    ("这件外套转卖有利可图，尾款能收回吗？", "款项收回", "妻财"),
    ("货款已经付了还能买到这件衣服吗", "购买衣物", "父母"),
    ("我已经付了全部货款，能买到这件衣服吗", "购买衣物", "父母"),
    ("这件衣服能买到吗？货款已经付了。", "购买衣物", "父母"),
    ("我能买到这辆车吗？货款已经付了。", "购买车船", "父母"),
    ("这只猫能买到吗？货款已经付了。", "购买动物", "子孙"),
    ("货款我已经付清了，能买到这辆车吗", "购买车船", "父母"),
    ("能从二手买卖平台买到这件雨衣吗", "购买衣物", "父母"),
    ("买车转卖能赚差价吗", "买卖获利", "妻财"),
    ("交了货款后能买回这件衣服吗", "购买衣物", "父母"),
    ("向他索回寄放的衣服能拿到吗", "取回物品", "父母"),
    ("能取回寄存的车吗", "取回物品", "父母"),
    ("已付清货款，车何时能到货", "物品交付", "父母"),
    ("货款已全额支付，我的衣服怎么还没收到", "物品交付", "父母"),
    ("这袋蚕种买得到吗", "购买动物", "子孙"),
    ("养蚕出售能获利吗", "买卖获利", "妻财"),
    ("已付清货款，能退差价吗", "款项收回", "妻财"),
    ("货款已全部付清了，能买到这件衣服吗？", "购买衣物", "父母"),
    ("货款我昨天已经付清了，能买到这艘船吗？", "购买车船", "父母"),
    ("我买这件雨衣的货款已全额支付，能买到吗？", "购买衣物", "父母"),
    ("这只兔子今天还能买到吗？货款早就付了。", "购买动物", "子孙"),
    ("我已经付了货款，能把这辆车买回来吗？", "购买车船", "父母"),
    ("我已经付了货款，买回来的车能退差价吗？", "款项收回", "妻财"),
    ("买车再出售可以赚取差价吗？", "买卖获利", "妻财"),
    ("买车转手能挣到差价吗？", "买卖获利", "妻财"),
])
def test_purchase_reference_payment_and_intent(question, focus, god):
    source = chart("manual", question, yao="7,7,7,7,7,7", datetime_str="2026-12-25 15:00")
    for profile, rule, claim in [(None, "liuyao.wealth_use", "B001-A14"),
                                 ("liuyao.profile.yimao", "liuyao.yimao.wealth", "B009-A01")]:
        a = analyze(source, profile_id=profile)
        s2 = a["thinking_chain"]["step2_use_god_identification"]
        assert s2["question_context"]["focus"] == focus
        assert s2["use_god_category"] == god
        trace = a["rule_trace"][0]
        assert trace["rule_id"] == (rule if god == "妻财" else None)
        assert (claim in {e["claim_id"] for e in trace["evidence"]}) == (god == "妻财")
        assert "价势" not in brief(a) and (s2.get("use_god_policy") or {}).get("reason") != "scope"


@pytest.mark.parametrize("question", ["我能在买卖平台买到一件雨具吗？", "能从二手买卖平台买到这把雨伞吗？"])
def test_purchase_rain_gear_uses_protective_object(question):
    source = chart("manual", question, yao="7,7,7,7,8,8", datetime_str="2026-12-25 15:00")
    for profile in (None, "liuyao.profile.yimao"):
        result = analyze(source, profile_id=profile)
        s2 = result["thinking_chain"]["step2_use_god_identification"]
        assert s2["question_context"]["use_key"] == "雨具"
        assert s2["use_god_category"] == "父母"
        assert result["rule_trace"][0]["rule_id"] is None


@pytest.mark.parametrize("question,role", [
    ("对方欠我一万元，什么时候能还？", "追收"), ("何日能收回这笔借款？", "追收"),
    ("我能讨回旧账吗？", "追收"), ("欠款人同意对账后，能收回欠款吗？", "追收"),
    ("我能在周五还清欠款吗？", "本人还款"), ("我下个月能还清欠款吗？", "本人还款"),
    ("这笔欠款我明天能还上吗？", "本人还款"), ("我还欠他货款，能按时还清吗？", "本人还款"),
    ("欠款人能和我对账吗？", "对账"), ("对方会配合我对账核实欠款吗？", "对账"),
    ("欠款人能否一起对账？", "对账"), ("对方愿意核对欠款明细吗？", "对账"),
    ("欠款人会跟我对账吗？", "对账"), ("客户愿意和我核对欠款吗？", "对账"),
    ("对方愿意配合我核账吗？", "对账"),
])
def test_debt_direction_and_reconciliation(question, role):
    source = chart("manual", question, yao="7,7,7,7,8,8", datetime_str="2026-12-25 15:00")
    for profile in (None, "liuyao.profile.yimao"):
        result = analyze(source, profile_id=profile)
        s2 = result["thinking_chain"]["step2_use_god_identification"]
        if role == "对账":
            assert s2["use_god_category"] == (None if profile else "应爻")
            assert "到账" not in brief(result)
        else:
            assert s2["use_god_category"] == "妻财"
        assert ("还款进度" in brief(result)) == (role == "本人还款")
        collection = role == "追收" and profile is not None
        assert ("collection" in result["thinking_chain"]["step5_synthesis"]) == collection
        assert ("B009-A14" in render(result)) == collection


@pytest.mark.parametrize("lines,controls", [("777788", True), ("777777", False), ("777778", None)])
def test_yimao_collection_requires_a_selected_wealth_line(lines, controls):
    source = chart("manual", "索债能否收回欠款", yao=",".join(lines), datetime_str="2026-12-25 15:00")
    a = analyze(source, profile_id="liuyao.profile.yimao")
    s5 = a["thinking_chain"]["step5_synthesis"]
    if controls is None:
        assert "collection" not in s5 and a["conclusion"]["方向"] == "未定"
    else:
        assert s5["collection"]["controls"] is controls
    for report in (brief(a), render(a), render_html(a)):
        assert ("对方能否按约付款" in report) == bool(controls)
    for report in (render(a), render_html(a)):
        assert ("B009-A14" in report) == (controls is not None)
    assert "B009-A14" not in render(analyze(source))


@pytest.mark.parametrize("question,payer", [
    ("我还钱能顺利吗", True), ("我向朋友借的钱我能还清吗", True), ("这笔钱我能还给他吗", True),
    ("货款月底前能到账吗", False), ("买车转卖能赚价差吗", False), ("我还给他衣服他会收吗", False),
    ("对方欠我的人情，何时能还", False), ("我欠他的人情能还清吗", False), ("我还朋友钱能还清吗", True),
    ("我还朋友钱", True), ("我还同事钱能按时吗", True),
    ("欠款人肯配合对账吗", False), ("通过起诉追债能收回欠款吗", False), ("车价会涨吗", False),
])
def test_yimao_collection_excludes_other_requests(question, payer):
    source = chart("manual", question, yao="7,7,7,7,8,8", datetime_str="2026-12-25 15:00")
    a = analyze(source, profile_id="liuyao.profile.yimao")
    assert "collection" not in a["thinking_chain"]["step5_synthesis"]
    assert "B009-A14" not in render(a)
    assert ("还款进度" in brief(a)) == payer
    if "对账" in question:
        assert analyze(source)["thinking_chain"]["step2_use_god_identification"]["use_god_category"] == "应爻"
        assert "到账" not in brief(a)
    if "车价" in question:
        assert "价势" in brief(analyze(source)) and "口径受限" in brief(a)


@pytest.mark.parametrize("day,lines,kind,score", [
    ("08-10", "787686", "动化长生", 1), ("11-12", "787686", "巳月破", 0),
    ("06-10", "787797", "月生能否解救存疑", 0), ("09-07", "787797", "未旬空", 0),
])
def test_yimao_growth_requires_an_effective_changed_branch(day, lines, kind, score):
    source = chart("manual", "合同能签成吗", yao=",".join(lines), datetime_str=f"2026-{day} 12:00")
    a = analyze(source, profile_id="liuyao.profile.yimao")
    rows = a["thinking_chain"]["step4_change_analysis"]["details"]
    row = next(r for r in rows if r["changed_branch"] in ("巳", "未"))
    assert kind in row["change_type"]
    if row["line_role"] == "用神":
        assert row["effect_score"] == score
    for report in (render(a), render_html(a)):
        assert ("B009-A13" in report) == (kind == "动化长生")
    assert all(r["changed_branch"] is None and not r["change_growth"] for r in rows if r["change_type"] == "暗动")


def test_reversing_debt_roles_changes_the_collection_check():
    for question, payer in (("我还朋友钱", True), ("朋友还我钱了吗", False)):
        source = chart("manual", question, yao="7,7,7,7,8,8", datetime_str="2026-12-25 15:00")
        for profile in (None, "liuyao.profile.yimao"):
            a = analyze(source, profile_id=profile)
            s2 = a["thinking_chain"]["step2_use_god_identification"]
            assert s2["use_god_category"] == "妻财" and s2["question_context"]["payer"] == payer
            assert ("B009-A14" in render(a)) == (bool(profile) and not payer)


@pytest.mark.parametrize("question,subject", [
    ("我能在三日内还清欠款吗", "本人还款"), ("我借的钱本月能还清吗", "本人还款"),
    ("我的房贷能按时还清吗", "本人还款"), ("我能不能把钱还给朋友", "本人还款"),
    ("我能还给他钱吗？", "本人还款"), ("我想提前偿还这笔贷款", "本人还款"),
    ("我给他还钱", "本人还款"), ("我借给他的钱能还清吗", "款项收回"),
    ("他向我借的钱能还清吗", "款项收回"), ("他能不能把钱还给我", "款项收回"),
    ("对方能在三日内还清贷款吗", "偿债能力"), ("他能还清自己的贷款吗", "偿债能力"),
    ("我借给他的衣服能还给我吗", "取回物品"), ("我借给他的钥匙能还给我吗", "取回物品"),
    ("我借给他的书能拿回来吗？", "取回物品"), ("我借给朋友的钥匙能收回吗？", "取回物品"),
    ("他向我借的衣服能还给我吗？", "取回物品"), ("我给朋友还衣服，能顺利吗？", "归还物品"),
    ("我借给他的一件外套他会还我吗？", "取回物品"), ("他借走我的钱能还给我吗", "款项收回"),
    ("朋友欠银行的钱能还清吗？", "偿债能力"), ("他欠的债能还清吗？", "偿债能力"),
    ("同事能按时还清借款吗？", "偿债能力"), ("对方三天内能还清欠款吗？", "偿债能力"),
    ("他借给我一万块，我还得上吗？", "本人还款"), ("我借了他的钱，能按时还清吗？", "本人还款"),
])
def test_debt_subject_reaches_both_profiles_and_both_formats(question, subject):
    from advice_framework import ensure_section_advice
    from narrate_core import build_human_narrative
    source = chart("manual", question, yao="7,7,7,7,8,8", datetime_str="2026-12-25 15:00")
    primary = "liuyao.profile.zengshan_yelhe"
    other = "liuyao.profile.yimao"
    for profile, compare in ((primary, other), (other, primary)):
        result = analyze(source, profile_id=profile, compare_profile_id=compare)
        use = result["thinking_chain"]["step2_use_god_identification"]
        assert use["question_context"]["payer"] == (subject == "本人还款")
        if subject != "款项收回":
            assert not use["question_context"].get("collecting")
            assert not (result["conclusion"].get("judgment") or {}).get("overlay")
        if "钥匙" in question:
            assert use["use_god_policy"]
        if subject == "本人还款":
            assert "索还" not in str(use.get("use_god_basis"))
            assert "待还余额" in ensure_section_advice(dict(result))[0]
            assert build_human_narrative(result)["title"].startswith(subject)
            assert "还款进度" in brief(result)
        for report in (render(result), render_html(result)):
            assert subject + "取" in report
            assert ("款项收回取妻财" in report) == (subject == "款项收回")
            assert ("B009-A14" in report) == (subject == "款项收回")


def test_old_payment_record_uses_saved_role_without_modifying_the_analysis():
    from copy import deepcopy
    from narrate_core import build_human_narrative
    source = chart("manual", "我还朋友钱", yao="7,7,7,7,8,8", datetime_str="2026-12-25 15:00")
    a = analyze(source, profile_id="liuyao.profile.yimao", compare_profile_id="liuyao.profile.zengshan_yelhe")
    use = a["thinking_chain"]["step2_use_god_identification"]
    use["summary_text"] = "款项收回取妻财，初爻子"
    use["question_context"].update(advice="回款", domain="求财", use_key="讨债")
    for data in (a, a["profile_comparison"]):
        data["rule_trace"][0]["condition"] = use["summary_text"]
    before = deepcopy(a)
    for report in (render(a), render_html(a), str(build_human_narrative(a))):
        assert "本人还款取妻财" in report and "款项收回取妻财" not in report
    assert a == before
    del use["question_context"]["payer"]
    assert "本人还款取妻财" not in render(a)


def test_yimao_disputed_relief_stops_the_answer_and_dates():
    source = chart("manual", "何时收到回款？", yao="7,8,7,7,9,7", datetime_str="2026-06-10 12:00")
    a = analyze(source, profile_id="liuyao.profile.yimao")
    assert not a["conclusion"]["应期窗口"]["候选"]
    assert a["conclusion"]["方向"] == "未定"
    for report in (brief(a), render(a), render_html(a)):
        assert "两种取法" in report and "无法确定结果或时间" in report
    assert "受克" in render(a) and "有玷" in render(a)


@pytest.mark.parametrize("date,word", [("2024-08-19", "已有支持条件"), ("2026-01-06", "新的支持"),
                                       ("2026-08-15", "条件没落实")])
def test_deferred_advance_distinguishes_present_and_conditional_outlook(date, word):
    a = analyze(chart("manual", "出行能成吗", yao="7,6,8,8,7,8", datetime_str=date + " 12:00"))
    for text in (brief(a), render(a), render_html(a)):
        assert word in text and "眼下" in text
    health = analyze(chart("manual", "何年生子", yao="7,6,8,8,7,8", datetime_str=date + " 12:00"))
    assert word not in brief(health) and "产科" in brief(health)


def test_yimao_changed_fire_and_other_moving_fire_have_distinct_targets():
    from yimao import _changes
    scene = dict(day_branch="卯", day_element="木", month_branch="申", month_element="金", empty_branches=[])
    lines = [dict(position=1, six_relation="父母", earthly_branch="丑", changed_branch="巳", is_moving=True),
             dict(position=2, six_relation="官鬼", earthly_branch="巳", changed_branch="午", is_moving=True)]
    use = dict(position=1, element="土")
    main, other = _changes(lines, scene, use)["details"]
    assert main["change_growth"] == "绝" and main["effect_score"] == -1
    assert other["effect_on_usegod"] == "生用" and other["effect_score"] == 1
    scattered = _changes(lines, dict(scene, day_branch="未", day_element="土"), use)["details"][0]
    assert scattered["scattered"] and not scattered["change_growth"] and not scattered["effect_score"]


@pytest.mark.parametrize("question", [
    "这只兔子能在买卖平台买到一只笼子吗？",
    "这辆车，能在买卖平台买到同款的配件吗？",
    "我能在兔子买卖平台买到一只吗？",
    "这辆车在买卖平台能买到一万元吗？",
    "这件衣服能在买卖平台买到两只吗？",
    "这只兔子，他有意愿在买卖平台购买一只吗？",
])
def test_purchase_ellipsis_requires_a_matching_antecedent(question):
    from chain_tables import question_context
    assert question_context(question)["focus"] not in {"购买衣物", "购买动物", "购买车船"}


@pytest.mark.parametrize("item,expected", [
    ("这件衣服", "父母"), ("这辆车", "父母"), ("这艘船", "父母"),
    ("这只兔子", "子孙"), ("这头奶牛", "子孙"), ("这只鹦鹉", "子孙"),
])
def test_purchase_word_order_and_channel_do_not_change_the_subject(item, expected):
    for q, god in [(f"{item}在二手买卖平台能买到吗？", expected),
                   (f"{item}，我能在买卖平台上买到吗？", expected),
                   (f"我能在买卖平台买到{item}吗？", expected),
                   (f"{item}的货款能收回吗？", "妻财"),
                   (f"{item}的买卖能盈利吗？", "妻财")]:
        source = chart("manual", q, yao="7,7,7,7,7,7", datetime_str="2026-08-15 12:00")
        for profile in (None, "liuyao.profile.yimao"):
            a = analyze(source, profile_id=profile)
            assert a["thinking_chain"]["step2_use_god_identification"]["use_god_category"] == god
            assert bool(a["rule_trace"][0]["rule_id"]) == (god == "妻财")


@pytest.mark.parametrize("lines,rescued", [("888777", True), ("888797", False), ("886777", False)])
def test_month_clash_on_day_checks_both_moving_harm_and_self_control(lines, rescued):
    a = analyze(chart("manual", "回款何时到账？", yao=",".join(lines), datetime_str="2026-09-14 12:00"))
    chain = a["thinking_chain"]
    strength = chain["step3_strength_analysis"]
    assert strength["is_month_break"] and strength["month_break_recoverable"] == rescued
    assert strength["month_break_modifier"] == (1.0 if rescued else 0.3)
    assert a["advanced_analysis"]["monthly_break"]["details"][0]["salvageable"] == rescued
    assert "heal_break" not in a["bing_yao"]["medicine_codes"]
    assert ("month_break" in a["bing_yao"]["illness_codes"]) == (not rescued)
    assert any(r["rule_id"] == "liuyao.yingqi_rules" for r in a["rule_trace"]) == rescued
    if lines == "886777":
        assert "回头克" in strength["month_break_modifier_reason"]
        assert a["conclusion"]["应期明细"][0]["rule"] == "发动值日"
        assert "月破逢值" not in render(a)


def test_hidden_branch_month_clash_respects_emergence_and_blocks_generic_dates():
    for month in (8, 9):
        a = analyze(chart("manual", "回款何时到账？", yao="8,8,7,7,7,7", datetime_str=f"2026-{month:02}-15 12:00"))
        chain = a["thinking_chain"]
        sel = chain["step2_use_god_identification"]["selected_use_god"]
        strength = chain["step3_strength_analysis"]
        assert sel["is_fu_cang"] and sel["earthly_branch"] == "寅"
        assert sel["is_month_break"] == strength["is_month_break"] == (month == 8)
        if month == 8:
            assert not strength["can_emerge"] and strength["month_break_unsupported"]
            assert not chain["step5_synthesis"]["timing"]["timing_rules"]
            assert not a["conclusion"]["应期明细"] and not a["conclusion"]["应期窗口"]["候选"]
            assert not {"heal_break", "out_of_hiding"}.intersection(a["bing_yao"]["medicine_codes"])
            assert "伏神月破" in render(a) and "2026-08-20" not in brief(a)


@pytest.mark.parametrize("question,month,lines,reason", [
    ("我出行顺利吗？", 4, "777777", "世爻为用"),
    ("占交疏之人", 10, "777777", "应爻为用"),
    ("占父病", 2, "787978", "化出用神"),
])
def test_selected_branch_carries_month_clash(question, month, lines, reason):
    a = analyze(chart("manual", question, yao=",".join(lines), datetime_str=f"2026-{month:02}-15 12:00"))
    chain = a["thinking_chain"]
    sel = chain["step2_use_god_identification"]["selected_use_god"]
    assert sel["reason"] == reason and sel["is_month_break"]
    assert chain["step3_strength_analysis"]["is_month_break"]
    if not sel.get("huachu"):
        assert "liuyao.yuepo" in {row["rule_id"] for row in a["rule_trace"]}


def test_unsupported_break_cannot_return_through_calendar_or_medicine():
    for day in range(9, 21):
        source = chart("manual", "回款何时到账？", yao="7,7,7,7,7,7", datetime_str=f"2026-08-{day:02} 12:00")
        a = analyze(source)
        chain = a["thinking_chain"]
        strength = chain["step3_strength_analysis"]
        timing = chain["step5_synthesis"]["timing"]
        # 12 日午冲子水，月相且冲空则实。《增删卜易》692、833 行。
        active = day in (9, 12, 17, 18, 20)
        assert strength["is_month_break"] and strength["month_break_recoverable"] == active
        assert a["advanced_analysis"]["monthly_break"]["details"][0]["salvageable"] == active
        assert ("heal_break" in a["bing_yao"]["medicine_codes"]) == (active and day != 20)
        trace = [row for row in a["rule_trace"] if row["stage"] == "应期"]
        if active:
            assert trace[0]["rule_id"] == "liuyao.yingqi_rules"
            assert a["conclusion"]["应期明细"][0]["rule"] in trace[0]["condition"]
        else:
            assert not any(timing[k] for k in ("timing_rules", "yingqi_days", "yingqi_months", "yingqi_years"))
            assert not a["conclusion"]["应期明细"] and not a["conclusion"]["应期窗口"]["候选"]
            assert not any(row["rule_id"] for row in trace)
            assert "月破填实" not in render(a) and "月破待补" not in render_html(a)
            assert brief(a).count("没有足够的应期依据") == 1


@pytest.mark.parametrize("lines,active", [("797777", True), ("977777", True), ("777977", False), ("777797", False)])
def test_month_break_distinguishes_motion_support_and_harm(lines, active):
    a = analyze(chart("manual", "回款何时到账？", yao=",".join(lines), datetime_str="2026-08-15 12:00"))
    chain = a["thinking_chain"]
    strength = chain["step3_strength_analysis"]
    assert strength["month_break_modifier"] == (0.5 if active else 0.3)
    assert strength["month_break_recoverable"] == active
    rules = chain["step5_synthesis"]["timing"]["timing_rules"]
    assert any(row["rule"].startswith("月破") for row in rules) == active
    assert any(row["rule"].startswith("月破") for row in a["conclusion"]["应期明细"]) == active


def test_receipt_same_chart_separate_profiles_and_restricted_evidence(monkeypatch):
    from copy import deepcopy
    import rule_trace
    other = "liuyao.profile.yimao"
    source = chart("manual", "货款月底前能否到账", yao="7,8,9,7,6,8", datetime_str="2026-12-10 15:00")
    original = deepcopy(source)
    a = analyze(source, compare_profile_id=other)
    assert source == original
    b = analyze(source, profile_id=other)
    peer = a["profile_comparison"]
    for key in ("chart_summary", "profile", "conclusion", "rule_trace"):
        assert peer[key] == b[key]
    assert "judgment" not in peer["conclusion"] and "advanced_analysis" not in b
    assert a["chart_summary"]["用神爻"] == b["chart_summary"]["用神爻"] == 4
    # 亥动化辰回头克，忌神受制（《增删卜易》553 行），午日午爻仍得日。
    assert a["thinking_chain"]["step4_change_analysis"]["details"][0]["change_type"] == "回头克"
    assert a["thinking_chain"]["step3_strength_analysis"]["month_break_modifier"] == 1.0
    assert "month_break" not in a["bing_yao"]["illness_codes"]
    assert "heal_break" not in a["bing_yao"]["medicine_codes"]
    for report in (render(a), render_html(a)):
        assert "月冲临日，按不破论" in report and "月克用神" in report
        assert "月破待补" not in report and "日月克身" not in report
    assert a["chart_summary"]["旺衰"] == b["chart_summary"]["旺衰"] == "旺"
    assert a["conclusion"]["方向"] == b["conclusion"]["方向"] == "吉"
    assert {x["stage"] for x in peer["differences"]} == {"动变", "应期"}
    assert a["thinking_chain"]["step3_strength_analysis"]["is_month_break"]
    assert not b["thinking_chain"]["step3_strength_analysis"]["is_month_break"]
    assert {r["rule_id"] for r in a["rule_trace"] if r["rule_id"]} == {
        "liuyao.wealth_use", "liuyao.yuepo", "liuyao.jintui_shen", "liuyao.yingqi_rules"}
    assert not any(x in brief(a) for x in ("忌神", "妻财", "月破", "回头克", "旬空", "平吉"))
    assert "月底前" in brief(a).splitlines()[1]
    for text in (render(a), render_html(a)):
        assert text.index("有到账的可能") < text.index("付款日") < text.index("取妻财为用") < text.index("同盘对照")
        assert "liuyao.yimao.timing" in text
    old = deepcopy(a)
    old.pop("rule_trace")
    old.pop("profile_comparison")
    assert "历史记录未保存" in render(old)
    a["rule_trace"][0]["evidence"] = [{"summary": "失效内容"}]
    monkeypatch.setattr(rule_trace, "reviewed_rules", lambda: {})
    assert "失效内容" not in render(a) and "原复核凭证已失效" in render(a)


@pytest.mark.parametrize("date,values,condition", [
    ("2026-06-10", "787797", "按失效论为受克，若能恢复作用则为有玷"),
    ("2026-06-10", "969797", "按失效论为受克，若能恢复作用则为有玷"),
    ("2026-09-10", "798778", "空破尚未解除"),
])
def test_material_comparison_is_visible_without_changing_primary(date, values, condition):
    from copy import deepcopy
    q = "月底前客户能回款吗" if values in ("787797", "969797") else "客户能回款吗"
    src = chart("manual", q, yao=",".join(values), datetime_str=date + " 12:00")
    original = deepcopy(src)
    result = analyze(src, auto_review=True)
    assert src == original
    if values == "787797":
        # 主侧只有取用经复核，不能把它当作动变或判断依据。
        assert "profile_comparison" not in result
    else:
        assert result["profile_comparison"]["auto_review"] is True
        if values == "969797":
            assert not result["profile_comparison"]["conclusion"]["应期窗口"]["候选"]
    base = analyze(src)
    assert "profile_comparison" not in base
    assert result["conclusion"] == base["conclusion"]
    assert result["thinking_chain"] == base["thinking_chain"]
    assert "同盘对照" not in render(result)
    ids = ("liuyao.profile.zengshan_yelhe", "liuyao.profile.yimao")
    for first, other in (ids, ids[::-1]):
        manual = analyze(src, profile_id=first, compare_profile_id=other)
        assert "auto_review" not in manual["profile_comparison"] and "同盘对照" in render(manual)
        for a in ([manual, result] if values != "787797" else [manual]):
            for text in (brief(a), render(a), render_html(a)):
                assert condition in text and "《增删卜易》" in text and "《易冒》" in text
                if "付款日" in text:
                    assert text.index(condition) < text.index("付款日")
        old = deepcopy(manual)
        old["profile_comparison"].pop("rule_trace")
        assert "依据是" not in brief(old)
        old.pop("profile_comparison")
        assert brief(old) == brief(analyze(src, profile_id=first))


def test_comparison_names_the_paused_school_and_keeps_dates_with_their_owner():
    from copy import deepcopy
    src = chart("manual", "月底前客户能回款吗", yao="9,6,9,7,9,7", datetime_str="2026-06-10 12:00")
    primary = analyze(src, auto_review=True)
    other = analyze(src, profile_id="liuyao.profile.yimao", compare_profile_id="liuyao.profile.zengshan_yelhe")
    dates = primary["conclusion"]["应期窗口"]["候选"]
    assert dates and not other["conclusion"]["应期窗口"]["候选"]
    for a in (primary, other):
        before = deepcopy(a)
        for text in (brief(a), render(a), render_html(a)):
            assert "《易冒》暂缓判断和取期" in text
            assert "按失效论为受克，若能恢复作用则为有玷" in text
            if a is primary:
                assert "按《增删卜易》的取法，候选日" in text
                assert "按题类复核为「滞」" in text
                assert all(text.count(day) == 1 for day in dates)
            else:
                assert "只有《增删卜易》列出候选日" in text
                assert "五爻申变未，回头生，用神动化回头生" in text
        short = brief(a)
        assert short.count("有分歧") == short.count("暂缓判断和取期") == 1
        assert "本次口径" not in short
        if a is other:
            assert not any(day in short for day in dates)
        assert a == before

    for q, asked in (("客户什么时候回款", True), ("客户能回款吗", False)):
        src = chart("manual", q, yao="9,6,9,7,9,7", datetime_str="2026-06-10 12:00")
        answer = brief(analyze(src, profile_id="liuyao.profile.yimao",
                               compare_profile_id="liuyao.profile.zengshan_yelhe"))
        assert ("只有《增删卜易》列出候选日" in answer) is asked
        assert "没有足够的应期依据" not in answer
        assert "三爻亥变午" not in answer


@pytest.mark.parametrize("question,level", [
    ("客户哪月回款", "月份"), ("客户何年回款", "年份"), ("明年客户能回款吗", "月份"),
])
def test_comparison_attributes_periods_without_borrowing_them(question, level):
    from copy import deepcopy
    src = chart("manual", question, yao="9,6,9,7,9,7", datetime_str="2026-06-10 12:00")
    primary = analyze(src, auto_review=True)
    other = analyze(src, profile_id="liuyao.profile.yimao", compare_profile_id="liuyao.profile.zengshan_yelhe")
    window = primary["conclusion"]["应期窗口"]
    periods = window.get("候选月") or [row["period"] for row in window["分级候选"]]
    assert periods and not window["候选"]
    for fn in (brief, render, render_html):
        text, reverse = fn(primary), fn(other)
        assert f"按《增删卜易》的取法，候选{level}" in text
        assert all(period in text for period in periods)
        assert f"只有《增删卜易》列出候选{level}" in reverse
        assert "《易冒》暂缓判断和取期" in reverse
    short = brief(other)
    limit = window.get("所问时段")
    if limit:
        # 起止日的年月可能恰好也是对照月份，先核实完整范围再排除它。
        span = f"{limit['起']} 至 {limit['止']}"
        assert span in short
        short = short.replace(span, "")
    assert not any(period in short for period in periods)
    expired = deepcopy(primary)
    expired["profile_comparison"].pop("rule_trace")
    assert brief(expired) == brief(analyze(src))


@pytest.mark.parametrize("q,yao", [
    ("货款月底前能否到账", "789768"), ("合同能签吗", "777777"),
    ("这次手术顺利吗", "787797"), ("明天会下雨吗", "798778"),
    ("我的申请怎么办", "777777"), ("2月30日前客户能回款吗", "798778"),
])
def test_auto_review_skips_restricted_or_nonmaterial_results(q, yao):
    src = chart("manual", q, yao=",".join(yao), datetime_str="2026-12-10 15:00")
    primary = analyze(src, auto_review=True)
    assert "profile_comparison" not in primary
    assert brief(primary) == brief(analyze(src))
    if q == "合同能签吗":
        manual = analyze(src, compare_profile_id="liuyao.profile.yimao")
        assert "这项限制不能作为相反的判断" in brief(manual)


def test_same_direction_different_degree_is_not_a_reversal():
    src = chart("manual", "客户什么时候回款", yao="7,7,7,7,7,7", datetime_str="2026-12-10 15:00")
    a = analyze(src, compare_profile_id="liuyao.profile.yimao")
    assert a["conclusion"]["方向"] == "平吉"
    assert a["profile_comparison"]["conclusion"]["方向"] == "吉"
    for text in (brief(a), render(a), render_html(a)):
        assert "倾向相同，程度有差异" in text and "不能互相印证" not in text
        assert "只有一侧列出" not in text and "依据是子月午日" not in text
    assert "profile_comparison" not in analyze(src, auto_review=True)
    src = chart("manual", "委托朋友办理的项目什么时候能完成", yao="7,7,7,7,7,7", datetime_str="2026-12-10 15:00")
    a = analyze(src, compare_profile_id="liuyao.profile.yimao")
    assert all(side["conclusion"]["应期窗口"]["候选"] for side in (a, a["profile_comparison"]))
    assert "只有一侧列出" not in brief(a)


def test_auto_review_requires_current_material_evidence_on_both_sides(monkeypatch):
    from copy import deepcopy
    import rule_trace
    src = chart("manual", "客户能回款吗", yao="7,9,8,7,7,8", datetime_str="2026-09-10 12:00")
    valid = analyze(src, auto_review=True)
    assert "《易冒》" in brief(valid)
    for peer in (True, False):
        altered = deepcopy(valid)
        side = altered["profile_comparison"] if peer else altered
        for row in side["rule_trace"]:
            if row["stage"] in ("动变", "旺衰", "综合"):
                row["evidence"] = [{"summary": "过期凭证"}]
        assert "《易冒》" not in brief(altered)
    monkeypatch.setattr(rule_trace, "reviewed_rules", lambda: {})
    assert "profile_comparison" not in analyze(src, auto_review=True)
    assert "《易冒》" not in brief(valid)


@pytest.mark.parametrize("missing", ["liuyao.yimao.change", "liuyao.yimao.priority"])
def test_paused_review_needs_both_change_and_priority_evidence(monkeypatch, missing):
    import rule_trace
    src = chart("manual", "月底前客户能回款吗", yao="9,6,9,7,9,7", datetime_str="2026-06-10 12:00")
    saved = analyze(src, auto_review=True)
    assert "《易冒》暂缓判断和取期" in brief(saved)
    remaining = rule_trace.reviewed_rules()
    remaining.pop(missing)
    assert remaining["liuyao.yimao.strength"]
    monkeypatch.setattr(rule_trace, "reviewed_rules", lambda: remaining)
    assert "profile_comparison" not in analyze(src, auto_review=True)
    assert brief(saved) == brief(analyze(src))


def test_yimao_missing_and_frozen_use_do_not_fall_back():
    for q, reason in (("合同能签吗", "multiple"), ("我的申请怎么办", "scope")):
        src = chart("manual", q, yao="7,7,7,7,7,7", datetime_str="2026-12-10 15:00")
        result = analyze(src, profile_id="liuyao.profile.yimao")
        step = result["thinking_chain"]["step2_use_god_identification"]
        assert step["use_god_policy"]["reason"] == reason
        assert not step["selected_use_god"] and not result["conclusion"]["应期"]
        assert "口径受限" in brief(result) and result["conclusion"]["方向"] == "未定"
        if reason == "multiple":
            assert len(step["candidates"]) == 2 and "第3爻辰、第6爻戌" in render(result)


def test_yimao_moving_day_clash_month_exception():
    from yimao import _situation
    from yishu_core.symbols import BRANCH_ELEMENTS
    scene = {"day_branch": "午", "month_branch": "亥", "month_element": BRANCH_ELEMENTS["亥"],
             "empty_branches": []}
    assert _situation("子", True, scene)["scattered"]
    assert not _situation("子", False, scene)["scattered"]
    scene["empty_branches"] = ["子", "丑"]
    moving_void = _situation("子", True, scene)
    assert not moving_void["scattered"] and not moving_void["is_empty"]
    scene.update(month_branch="午", month_element=BRANCH_ELEMENTS["午"])
    broken = _situation("子", True, scene)
    assert broken["is_empty"] and broken["is_month_break"] and not broken["scattered"]
    scene.update(day_branch="申", empty_branches=["寅", "卯"])
    absolute = _situation("寅", True, scene)
    assert absolute["is_empty"] and not absolute["scattered"]
    scene.update(day_branch="午", empty_branches=[])
    scene.update(month_branch="子", month_element=BRANCH_ELEMENTS["子"])
    assert not _situation("子", True, scene)["scattered"]


def test_specific_document_object_is_not_swallowed_by_study_domain():
    """留学签证问的是文书交付，不能只因“留学”套成考试成绩题。"""
    for question in ("孩子留学签证能办下来吗", "我的护照丢了能补办吗"):
        a = _reading(question)
        ctx = a["thinking_chain"]["step2_use_god_identification"]["question_context"]
        assert ctx["focus"] == "文书进度"
        assert ctx["advice"] == "文书"
        assert "成绩" not in brief(a)
    # 泛泛问留学申请是否成功仍属学业题，不因上面的排除词误伤。
    apply = _reading("留学申请能成功吗")
    assert apply["thinking_chain"]["step2_use_god_identification"]["question_context"]["focus"] == "考试学业"
    # 未命中文书交付词时不硬套学业；未知事项保留取用未定。
    luggage = _reading("孩子留学行李什么时候寄到")
    assert luggage["thinking_chain"]["step2_use_god_identification"]["question_context"]["focus"] != "考试学业"


@pytest.mark.parametrize("question,focus,god,advice", [
    ("这周面试能拿到 OFFER 吗", "求职录用", "官鬼", "招聘方"),
    ("学校面试能通过吗", "考试学业", "父母", "考试"),
    ("何时能收回货款", "款项收回", "妻财", "付款"),
    ("这笔钱什么时候能回来", "款项收回", "妻财", "到账流水"),
    ("这周能收回借给朋友的钱吗", "款项收回", "妻财", "付款"),
    ("朋友什么时候回来", "行人归期", "兄弟", "最后联系时间"),
    ("学校的录取通知什么时候发", "考试学业", "父母", "成绩"),
    ("公司什么时候发录取通知", "求职录用", "官鬼", "招聘方"),
    ("在学校面试应聘工作顺利吗", "求职录用", "官鬼", "招聘方"),
    ("生产计划能按时完成吗", "项目进展", "妻财", "交付清单"),
    ("这趟出差顺利吗", "出行", "世爻", "行程"),
    ("和公司打官司会赢吗", "诉讼", "官鬼", "律师"),
    ("明天签合同能顺利吗", "合同签署", "父母", "待签版本"),
    ("和男朋友分手半年，能复合吗", "婚姻感情", "官鬼", "意愿"),
    ("我和女友能结婚吗", "婚姻感情", "妻财", "意愿"),
    ("能否找回失联的父亲", "失联寻人", "父母", "报警"),
    ("父亲这次手术顺利吗", "身体病情", "父母", "医生"),
])
def test_question_and_advice_agree_across_brief_md_and_html(question, focus, god, advice):
    a = _reading(question)
    s2 = a["thinking_chain"]["step2_use_god_identification"]
    assert (s2["question_context"]["focus"], s2["use_god_category"]) == (focus, god)
    assert a["conclusion"]["judgment"]["domain"] == s2["question_context"]["domain"]
    for text in (brief(a), render(a), render_html(a)):
        assert question in text and text.count(advice) >= 1
        assert "考试必中" not in text and "评分明细" not in text
        if focus in ("身体病情", "失联寻人"):
            assert "候选日按" not in text and "失物招领" not in text


def test_location_time_and_insufficient_information_do_not_default_to_success():
    keys = _reading("丢的钥匙在哪里")
    assert keys["conclusion"]["judgment"]["cell"] == "不适用·地点"
    assert "寻物线索" in brief(keys) and "挂失" not in brief(keys)
    assert "挂失" in brief(_reading("我丢的银行卡能找回吗"))
    for q in ("能和前任复合吗", "婚姻是否有转机", "这事能成吗"):
        a = _reading(q)
        for text in (brief(a), render(a), render_html(a)):
            assert "待补充" in text and "候选日按" not in text
            assert "男家占女" not in text
        assert a["conclusion"]["judgment"]["direction"] is None
        assert "7,8,9,7,6,8" in brief(a)
    a = _reading("本周什么时候能回款")
    window = a["conclusion"]["应期窗口"]
    assert window["候选"] and all("2026-12-10" <= day <= "2026-12-13" for day in window["候选"])
    assert "所问时段" not in _reading("今天面试，何时出结果")["conclusion"]["应期窗口"]
    for text in (brief(a), render(a), render_html(a)):
        assert "应期参考" in text and text.count(window["候选"][0]) == 1
    rain = _reading("明晚会下雨吗")
    assert rain["conclusion"]["应期窗口"]["所问时段"]["止"] == "2026-12-11"
    assert "期内无候选" in brief(rain) and "时段未定" not in brief(rain)
    assert "2026-12-17" not in brief(rain)


def test_date_precision_and_exit_from_void_are_consistent():
    import copy
    a = _reading("下周面试能拿到录用通知吗")
    original = copy.deepcopy(a)
    dates = a["conclusion"]["应期明细"]
    exit_day = next(d["date"] for d in dates if d["rule"].startswith("出旬之日"))
    after = next(d["date"] for d in dates if "出空后" in d["rule"])
    assert "2026-12-16" == exit_day < after == "2026-12-26"
    assert a["conclusion"]["应期窗口"]["候选"] == ["2026-12-17", exit_day]
    for text in (brief(a), render(a), render_html(a)):
        assert "判断有分歧" in text and after not in text
    assert "所取官鬼未持世" not in brief(a)
    assert all("所取官鬼未持世" in text for text in (render(a), render_html(a)))
    assert a == original
    exam = _reading("学校面试能通过吗")
    assert not exam["conclusion"]["judgment"]["overlay"] and "所取官鬼" not in brief(exam)
    wednesday = _reading("下周三能收到录用通知吗")["conclusion"]["应期窗口"]
    assert wednesday["所问时段"] == {"原词": "下周三", "起": exit_day, "止": exit_day}
    assert wednesday["候选"] == [exit_day]
    year = _reading("明年能拿到录用通知吗")
    assert year["conclusion"]["应期窗口"]["候选月"] == ["2027-05", "2027-06"]
    for text in (brief(year), render(year), render_html(year)):
        assert "月份参考" in text and "2027-05" in text and "2027-05-15" not in text


def test_change_polarity_and_hidden_movement_are_not_reversed():
    a = _reading("面试能通过吗")
    tc = a["thinking_chain"]
    change = next(f for f in tc["step5_synthesis"]["factor_contributions"] if f["factor"] == "change")
    assert change["polarity"] == 1 and "偏有利" in tc["step4_change_analysis"]["summary_text"]
    assert "仇神化回头克" in render(a) and "动爻来生" not in brief(a)
    assert "仇神化回头克" not in brief(a)
    assert "分歧" in brief(a)
    hidden = _reading("面试能通过吗", "7,7,7,7,7,7")
    change = hidden["thinking_chain"]["step4_change_analysis"]
    assert change["has_hidden_movement"] and not change["has_moving_lines"]
    assert change["moving_count"] == 0 and "静卦无变" not in render_html(hidden)
    assert "无明动，另见暗动" in brief(hidden) and "暗动" in render(hidden)


def test_applied_verdict_keeps_reason_and_factor_sum_together():
    money = analyze(chart("number", "本周还有回款吗", numbers="1,3,9", datetime_str="2026-12-18 08:43"))
    locked = _reading("女占婚姻", "8,6,6,7,7,8")
    for a, kind in [(money, "cap"), (locked, "locked")]:
        s5 = a["thinking_chain"]["step5_synthesis"]
        change = s5["verdict_change"]
        assert change["kind"] == kind and change["before"] != change["after"]
        assert change["after"] == s5["verdict"] == a["conclusion"]["方向"]
        assert change["reason"] in s5["summary_text"]
        assert round(sum(f["score"] for f in s5["factor_contributions"]), 2) == s5["score_before_overrides"]
    assert "眼下不宜发力" not in money["conclusion"]["说明"]
    assert "化出之支值日" in render(money) and "回头生" not in brief(money)
    assert "大凶" not in brief(locked) and "原神不济" in render(locked)


def test_use_line_and_timing_must_refer_to_the_same_position():
    from timing import _moving_use_line
    rows = [{"position": 2, "earthly_branch": "申", "is_moving": False},
            {"position": 5, "earthly_branch": "申", "is_moving": True, "changed_branch": "辰"}]
    assert not _moving_use_line(rows, {"selected_use_god": {"position": 2}}, "申")
    assert _moving_use_line(rows, {"selected_use_god": {"position": 5}}, "申") == rows[1]
    assert not _moving_use_line(rows, {"has_use_god_in_hexagram": False}, "申")
    money = _reading("何时能收回货款")
    assert "月破逢值" in render(money) and "月破" not in brief(money)


def test_questions_distinguish_searching_for_work_and_waiting_for_news():
    assert "简历" in brief(_reading("我在找工作，现在应该做什么"))
    assert "正式通知" in brief(_reading("找工作面试能通过吗"))
    assert "取妻财为用" in render(_reading("今年我能赚到钱吗"))


def test_common_deadlines_bound_the_whole_candidate_list():
    expected = {
        "月底前能回款吗": ("月底前", "2026-12-10", "2026-12-31"),
        "年底前能回款吗": ("年底前", "2026-12-10", "2026-12-31"),
        "三个月内能回款吗": ("三个月内", "2026-12-10", "2027-03-10"),
        "半个月内能回款吗": ("半个月内", "2026-12-10", "2026-12-25"),
        "一个月内能回款吗": ("一个月内", "2026-12-10", "2027-01-10"),
        "周五前能回款吗": ("周五前", "2026-12-10", "2026-12-11"),
        "下周三前能回款吗": ("下周三前", "2026-12-10", "2026-12-16"),
    }
    for question, (word, start, end) in expected.items():
        result = _reading(question)
        window = result["conclusion"]["应期窗口"]
        assert window["所问时段"] == {"原词": word, "起": start, "止": end}
        assert all(start <= day <= end for day in window["候选"])
        text = brief(result)
        assert f"所问{word}为 {start}" in text
        assert all(start <= day <= end for day in window["候选"])
    single = _reading("下周三能回款吗")["conclusion"]["应期窗口"]["所问时段"]
    assert (single["起"], single["止"]) == ("2026-12-16", "2026-12-16")
    assert "所问明天为 2026-12-11" in brief(_reading("明天签合同要注意什么"))


def test_week_and_month_variants_keep_the_deadline():
    cases = {
        "下下周能回款吗": ("下下周", "2026-12-21", "2026-12-27"),
        "一个星期内能回款吗": ("一个星期内", "2026-12-10", "2026-12-17"),
        "月末能回款吗": ("月末", "2026-12-10", "2026-12-31"),
        "今年年底前能回款吗": ("今年年底前", "2026-12-10", "2026-12-31"),
        "明年年底前能回款吗": ("明年年底前", "2027-01-01", "2027-12-31"),
        "本月末前能回款吗": ("本月末前", "2026-12-10", "2026-12-31"),
    }
    for question, (word, start, end) in cases.items():
        window = _reading(question)["conclusion"]["应期窗口"]
        assert window["所问时段"] == {"原词": word, "起": start, "止": end}
        assert all(start <= day <= end for day in window["候选"])


def test_common_relationship_and_document_phrases_are_routed():
    expected = {
        "老公出差什么时候回来": ("行人归期", "官鬼", "行人"),
        "老人走失了能找到吗": ("失联寻人", "父母", "报警"),
        "评职称能过吗": ("工作变动", "官鬼", "岗位要求"),
        "签证能办下来吗": ("文书进度", "父母", "受理回执"),
        "发票什么时候能开出来": ("文书进度", "父母", "材料"),
        "下周适合搬家吗": ("房屋", "父母", "房屋情况"),
        "身份证丢了能补办吗": ("文书进度", "父母", "材料"),
    }
    for question, (focus, god, advice_word) in expected.items():
        a = _reading(question)
        s2 = a["thinking_chain"]["step2_use_god_identification"]
        assert (s2["question_context"]["focus"], s2["use_god_category"]) == (focus, god), question
        assert advice_word in brief(a), question
    partnership = _reading("跟朋友合伙做生意能成吗")
    assert partnership["thinking_chain"]["step2_use_god_identification"]["question_context"]["advice"] == "合作"
    assert "出资" in brief(partnership)


def test_modern_application_and_draw_questions_are_routed():
    expected = {
        "能不能落户": ("文书进度", "父母", "受理回执"),
        "摇号能中签吗": ("摇号", "父母", "受理回执"),
        "车牌能拍到吗": ("摇号", "父母", "材料"),
        "能不能通过政审": ("文书进度", "父母", "材料"),
        "客户会不会续约": ("合作", "妻财", "出资"),
        "能不能被保研": ("考试学业", "父母", "成绩"),
        "孩子能不能考上重点": ("考试学业", "子孙", "成绩"),
        "这次竞聘能成吗": ("求职录用", "官鬼", "招聘方"),
        "能不能通过试用期": ("求职录用", "官鬼", "招聘方"),
        "我会不会被优化": ("工作变动", "官鬼", "岗位要求"),
        "能不能拿到融资": ("财务往来", "妻财", "金额"),
        "能不能买到房": ("房屋", "父母", "房屋情况"),
        "什么时候能怀上": ("胎产", "子孙", "产科"),
        "什么时候能还清债": ("款项收回", "妻财", "付款"),
        "驾照能考下来吗": ("考试学业", "父母", "成绩"),
        "科目二能过吗": ("考试学业", "父母", "成绩"),
        "论文能过吗": ("考试学业", "父母", "成绩"),
        "验收能过吗": ("项目进展", "妻财", "交付清单"),
        "能不能按时上线": ("项目进展", "妻财", "交付清单"),
        "什么时候能生孩子": ("胎产", "子孙", "产科"),
        "何年生子": ("胎产", "子孙", "产科"),
        "哪年能生孩子": ("胎产", "子孙", "产科"),
        "什么时候能拿到毕业证": ("文书进度", "父母", "受理回执"),
    }
    for question, (focus, god, advice_word) in expected.items():
        a = _reading(question)
        s2 = a["thinking_chain"]["step2_use_god_identification"]
        assert (s2["question_context"]["focus"], s2["use_god_category"]) == (focus, god), question
        assert advice_word in brief(a), question


def test_birth_terms_do_not_match_unrelated_words():
    for question in ("一生子女缘如何", "哪年出生子时"):
        a = _reading(question)
        assert a["thinking_chain"]["step2_use_god_identification"]["question_context"]["focus"] != "胎产"


def test_unclear_marriage_partner_never_falls_back_to_world_line():
    for question in ("今年能脱单吗", "能不能复合", "会不会离婚", "他会喜欢我吗"):
        a = _reading(question)
        s2 = a["thinking_chain"]["step2_use_god_identification"]
        assert (s2.get("use_god_policy") or {}).get("kind") == "relationship_unclear", question
        judgment = a["conclusion"]["judgment"]
        assert judgment["cell"] == "不适用·取用未定" and judgment["direction"] is None, question
        text = brief(a)
        assert "待补充" in text and "候选日按" not in text


def test_price_direction_questions_use_price_axis():
    for question in ("股票会涨吗", "股票会跌吗", "这只股票能涨吗", "股票走势如何"):
        a = _reading(question)
        judgment = a["conclusion"]["judgment"]
        assert judgment["cell"] == "不适用·价势", question
        text = brief(a)
        assert "价势" in text and "不是涨跌方向" in text


def test_life_domain_phrases_are_routed():
    expected = {
        "出国留学能顺利吗": ("考试学业", "父母"),
        "保险能理赔吗": ("财务往来", "妻财"),
        "今年能退休吗": ("工作变动", "官鬼"),
        "能不能摇到号": ("摇号", "父母"),
        "快递能送到吗": ("文书进度", "父母"),
        "投诉有用吗": ("诉讼", "官鬼"),
        "老板会拖欠工资吗": ("薪酬", "妻财"),
        "今年能存下钱吗": ("财务往来", "妻财"),
    }
    for question, (focus, god) in expected.items():
        a = _reading(question)
        s2 = a["thinking_chain"]["step2_use_god_identification"]
        assert (s2["question_context"]["focus"], s2["use_god_category"]) == (focus, god), question
        assert s2["question_context"].get("advice") and "待补充" not in brief(a), question


def test_generic_weather_asks_for_rain_or_clear_scope():
    for question in ("这周末天气如何", "占天时"):
        a = _reading(question)
        s2 = a["thinking_chain"]["step2_use_god_identification"]
        assert s2["question_context"]["focus"] == "天气"
        assert (s2.get("use_god_policy") or {}).get("kind") == "weather_unclear"
        text = brief(a)
        assert "需明确天气" in text and "下雨、放晴" in text
        assert "暂取世爻" not in text and "候选日按" not in text
    rain = _reading("这周末会下雨吗")
    s2 = rain["thinking_chain"]["step2_use_god_identification"]
    assert not s2.get("use_god_policy") and s2["use_god_category"] == "父母"
    assert "按天气取象" in brief(rain)


def test_temperature_weather_questions_have_a_clear_boundary():
    for question in ("今年冬天会冷吗", "下周会降温吗", "明天会热吗"):
        a = _reading(question)
        s2 = a["thinking_chain"]["step2_use_god_identification"]
        assert s2["question_context"]["focus"] == "天气"
        assert (s2.get("use_god_policy") or {}).get("kind") == "weather_temperature"
        text = brief(a)
        assert "天气边界" in text and "气象预报" in text
        assert "暂取世爻" not in text and "候选日按" not in text


@pytest.mark.parametrize("token,start,end", [
    ("12月15日前", "2026-12-10", "2026-12-15"),
    ("15号前", "2026-12-10", "2026-12-15"),
    ("2026-12-15之前", "2026-12-10", "2026-12-15"),
    ("十二月十六日", "2026-12-16", "2026-12-16"),
    ("本月12号到18号", "2026-12-12", "2026-12-18"),
    ("12月29日至1月8日", "2026-12-29", "2027-01-08"),
    ("2026/12/29至2027/1/8", "2026-12-29", "2027-01-08"),
    ("2028年2月29号", "2028-02-29", "2028-02-29"),
    ("下月8号前", "2026-12-10", "2027-01-08"),
    ("下个月的十五号前", "2026-12-10", "2027-01-15"),
    ("明年第一季度", "2027-01-01", "2027-03-31"),
    ("明年1月上旬", "2027-01-01", "2027-01-10"),
    ("下个月中旬", "2027-01-11", "2027-01-20"),
    ("下下月15号", "2027-02-15", "2027-02-15"),
    ("明年2月下旬", "2027-02-21", "2027-02-28"),
    ("2028年2月下旬", "2028-02-21", "2028-02-29"),
    ("明年1月", "2027-01-01", "2027-01-31"),
])
def test_civil_dates_are_bounded_for_both_profiles_and_feedback(token, start, end):
    from feedback_store import extract_yingqi_dates
    source = chart("manual", f"客户{token}能回款吗", yao="7,8,9,7,6,8", datetime_str="2026-12-10 15:00")
    for profile in (None, "liuyao.profile.yimao"):
        a = analyze(source, profile_id=profile)
        win = a["conclusion"]["应期窗口"]
        assert win["所问时段"] == {"原词": token, "起": start, "止": end}
        assert all(start <= d <= end for d in win["候选"])
        assert extract_yingqi_dates(a) == win["候选"]
        if end == "2026-12-15" and not profile:
            assert win["候选"] == ["2026-12-11"]
            assert all("2026-12-11" in row for row in a["conclusion"]["应期"])
            for text in (brief(a), render(a), render_html(a)):
                assert "2026-12-22" not in text and "2026-12-11" in text


def test_later_window_repeats_only_stable_day_branches():
    from timing import later_branch_dates
    from yishu_core.ganzhi_calendar import day_ganzhi_of
    a = _reading("明年1月10日到1月20日哪天能回款")
    win = a["conclusion"]["应期窗口"]
    assert win["日支复现"] and win["候选"]
    assert "再次出现" in brief(a)
    for row in a["conclusion"]["应期明细"]:
        assert "2027-01-10" <= row["date"] <= "2027-01-20"
        assert day_ganzhi_of(*map(int, row["date"].split("-")))[1] == row["rule"][0]
    exclusions = [{"branch": "午", "date": "2026-12-22", "rule": name}
                  for name in ("速应(次日)", "出旬之日", "填实(实空)", "三合成局", "月破填实")]
    assert not later_branch_dates(exclusions, win["所问时段"], "2026-12-10 15:00", time_question=True)
    assert _reading("下个月哪天能回款")["conclusion"]["应期窗口"]["候选"]


@pytest.mark.parametrize("token,reason", [
    ("2月30日前", "invalid"), ("2026-12-09前", "past"), ("12月20日到15日", "reversed"),
    ("农历12月15日", "lunar"), ("12月15日或12月20日", "ambiguous"), ("今年中秋前", "holiday"),
    ("农历正月初五", "lunar"), ("明天到12月15日", "ambiguous"), ("每月15号", "ambiguous"),
    ("2026/12/315", "invalid"), ("12月15日9点前", "ambiguous"), ("12月初", "ambiguous"),
])
def test_bad_dates_stop_instead_of_falling_back_to_unrestricted_days(token, reason):
    from feedback_store import extract_yingqi_dates
    for profile in (None, "liuyao.profile.yimao"):
        a = analyze(chart("manual", f"{token}能回款吗", yao="7,8,9,7,6,8",
                          datetime_str="2026-12-10 15:00"), profile_id=profile)
        con = a["conclusion"]
        assert con["应期窗口"]["期限限制"]["限制"] == reason
        assert not con["应期窗口"]["候选"] and not con["应期明细"] and not con["应期"]
        assert not extract_yingqi_dates(a)
        for text in (brief(a), render(a), render_html(a)):
            assert "期限待" in text and "候选日按" not in text and "2026-12-22" not in text


@pytest.mark.parametrize("token", ["168小时内", "一百六十八个小时之内", "未来168小时", "接下来168小时以内"])
def test_elapsed_week_matches_seven_days_for_retreat_and_report(token):
    from engine_format import format_reading_output
    from feedback_store import extract_yingqi_dates

    def predict(limit):
        src = chart("manual", f"这位朋友会在{limit}回复我的消息吗？", yao="7,7,9,7,8,8",
                    datetime_str="2026-06-14 12:00", utc_offset_min=480)
        return analyze(src)

    day = predict("七天内")
    hourly = predict(token)
    for obj in (day, hourly):
        row = obj["thinking_chain"]["step4_change_analysis"]["details"][0]
        assert row["retreat_state"] == "near_supported"
    left, right = day["conclusion"], hourly["conclusion"]
    for key in ("方向", "最终得分", "judgment", "应期"):
        assert left[key] == right[key]
    assert left["应期窗口"]["候选"] == right["应期窗口"]["候选"]
    assert extract_yingqi_dates(day) == extract_yingqi_dates(hourly)
    for report in (brief(hourly), render(hourly), render_html(hourly), format_reading_output(hourly)):
        assert "首尾日期" in report and "具体小时" in report
        assert all(d in report for d in right["应期窗口"]["候选"])

    longer = predict("169小时内")
    assert longer["conclusion"]["应期窗口"]["所问时段"]["止"] == right["应期窗口"]["所问时段"]["止"]
    assert longer["thinking_chain"]["step4_change_analysis"]["details"][0].get("retreat_state") != "near_supported"


@pytest.mark.parametrize("token,stop,near", [
    ("一小时内", "2026-12-31", True), ("两小时内", "2027-01-01", True),
    ("二十四个小时内", "2027-01-01", True), ("168小时内", "2027-01-07", True),
    ("169小时内", "2027-01-07", False), ("999小时内", "2027-02-11", False),
])
def test_elapsed_hour_bounds_use_the_clock(token, stop, near):
    from timing import requested_window, short_day_window
    when = "2026-12-31 22:30"
    win = requested_window(token + "能见面吗", when)
    assert win == {"原词": token, "起": "2026-12-31", "止": stop}
    assert short_day_window(win, when) is near


@pytest.mark.parametrize("token,issue", [
    ("0小时内", "hours"), ("-24小时内", "hours"), ("1.5小时内", "hours"),
    ("半小时内", "hours"), ("1000小时内", "hours"), ("999999999小时内", "hours"),
    ("12小时内或48小时内", "ambiguous"), ("1到3小时内", "ambiguous"),
    ("24小时内还是三天内", "ambiguous"), ("12月20日或24小时内", "ambiguous"),
])
def test_invalid_hour_windows_do_not_release_unbounded_dates(token, issue):
    from engine_format import format_reading_output
    from feedback_store import extract_yingqi_dates
    a = _reading(f"这位朋友会在{token}回复我的消息吗？")
    win = a["conclusion"]["应期窗口"]
    assert win["期限限制"]["限制"] == issue
    assert not win["候选"] and not a["conclusion"]["应期"] and not extract_yingqi_dates(a)
    for report in (brief(a), render(a), render_html(a), format_reading_output(a)):
        assert "期限待确认" in report and "候选日按" not in report


def test_hour_window_background_clock_precision_and_dst():
    from timing import requested_window
    when = "2026-06-14 12:00"
    q = "过去48小时内没收到回复，未来24小时内能回复吗？"
    assert requested_window(q, when)["原词"] == "未来24小时内"
    assert requested_window("近两小时一直没回，何时能回复？", when, time_question=True) is None
    for missing in ("2026-06-14", "", None, "2026-06-14 12"):
        assert requested_window("24小时内能收到吗", missing)["限制"] == "clock"
    for options in ({"datetime_str": when, "certainty": "branch"},
                    {"datetime_str": "2023-11-05 01:30", "tz": "America/New_York"}):
        src = chart("manual", "朋友会在24小时内回复我吗？", yao="7,7,9,7,8,8", **options)
        assert analyze(src)["conclusion"]["应期窗口"]["期限限制"]["限制"] == "clock"
    src = chart("manual", "朋友会在24小时内回复我吗？", yao="7,7,9,7,8,8",
                datetime_str="2026-03-07 23:30", tz="America/New_York")
    assert analyze(src)["conclusion"]["应期窗口"]["所问时段"]["止"] == "2026-03-09"


@pytest.mark.parametrize("profile,question", [
    (None, "这位朋友会在1小时内回复我的消息吗？"),
    (None, "这位朋友会在一天内回复我的消息吗？"),
    ("liuyao.profile.yimao", "客户会在1小时内回款吗？"),
])
def test_empty_window_stops_public_answer_and_dates(profile, question):
    from copy import deepcopy
    from engine_format import format_reading_output
    from feedback_store import extract_yingqi_dates
    src = chart("manual", question, yao="7,7,7,7,8,7",
                datetime_str="2026-06-14 12:00")
    a = analyze(src, profile_id=profile)
    assert not a["conclusion"]["应期窗口"]["候选"] and not a["conclusion"]["应期"]
    assert not extract_yingqi_dates(a)
    original = deepcopy(a)
    detail = format_reading_output(a)
    assert a == original
    assert "五步思维链分析" in detail and "判　语：期内无候选" in detail
    assert "综合评分" not in detail and "◖ 吉 ◗" not in detail
    for report in (brief(a), render(a), render_html(a), detail):
        assert "期内无候选" in report and "候选日按" not in report and "2026-06-16" not in report


@pytest.mark.parametrize("yao,listed,pairs", [
    ("777877", "六合卦、六冲卦", "无明确合冲"),
    ("778777", "六冲卦", "无明确合冲"),
    ("778878", "未列合冲", "六合卦"),
])
def test_clash_table_dispute_stops_one_sided_answer(yao, listed, pairs):
    from engine_format import format_reading_output
    from copy import deepcopy
    src = chart("manual", "这位朋友会回复我的消息吗？", yao=",".join(yao),
                datetime_str="2026-06-15 12:00", utc_offset_min=480)
    a = analyze(src)
    before = deepcopy(a)
    alerts = [w for w in a["warnings"] if w["code"] == "HEXAGRAM_CLASS_CONFLICT"]
    assert len(alerts) == 1 and alerts[0]["severity"] == "caution"
    assert listed in alerts[0]["message"] and pairs in alerts[0]["message"]
    assert brief(a).count("暂不据此断成败") == 1
    for view in (brief(a), render(a), render_html(a), format_reading_output(a)):
        assert "卦体待核" in view and "暂不据此断成败" in view
    assert a == before


def test_matching_hexagram_class_does_not_raise_a_dispute():
    a = _reading("这位朋友会回复我的消息吗？", yao="7,7,7,7,7,7")
    assert a["advanced_analysis"]["clash_harmony"]["hexagram_type"] == "六冲卦"
    assert all(w["code"] != "HEXAGRAM_CLASS_CONFLICT" for w in a["warnings"])


@pytest.mark.parametrize("q,values,day,marker,detail", [
    ("这位朋友什么时候回复我", "778777", 10, "应期参考", "候选日"),
    ("我和女朋友能结婚吗？", "777977", 15, "判断有分歧", "按题类复核为「滞」"),
    ("我和女朋友能结婚吗？", "779979", 15, "卦体待核", "变卦节"),
    ("月底前客户能回款吗", "969797", 10, "《易冒》暂缓判断和取期", "按《增删卜易》的取法，候选日"),
    ("父亲这次手术顺利吗", "778777", 10, "健康问题", "医生"),
    ("老人走失了能找到吗", "778777", 10, "寻人", "报警"),
])
def test_conflict_keeps_question_boundaries_and_suppresses_directional_advice(q, values, day, marker, detail):
    from copy import deepcopy
    from engine_format import format_reading_output
    from narrate import narrate

    src = chart("manual", q, yao=",".join(values), datetime_str=f"2026-06-{day} 12:00")
    a = analyze(src, auto_review=True)
    a["section_advice"] = ["关系里有松动"]  # 历史档可能带原来的吉凶建议。
    before = deepcopy(a)
    for view in (brief, narrate, render, render_html, format_reading_output):
        text = view(a)
        assert text.count("暂不据此断成败") == 1 and marker in text
        assert "关系里有松动" not in text and "综合判词为" not in text
        assert detail in text
        if view in (render, render_html):
            assert "HEXAGRAM_CLASS_CONFLICT" in text
    assert a == before


@pytest.mark.parametrize("values,overlay,disagreement", [
    ("777999", "OV-M1", False),  # 乾变泰，原先漏传变卦产生假分歧
    ("998776", "OV-M1", True),   # 兑变否，主判仍为凶，保留反证
    ("766898", "OV-婚姻-DEF", True),  # 屯变泰，本卦非六冲
    ("777977", "OV-婚姻-DEF", True),  # 名单中的小畜与三对爻支不同
])
def test_marriage_overlay_checks_both_hexagrams_without_overriding_verdict(values, overlay, disagreement):
    from judge import judge_with_overlay
    src = chart("manual", "我和女友能结婚吗？", yao=",".join(values), datetime_str="2026-03-16 12:00")
    a = analyze(src)
    j = a["conclusion"]["judgment"]
    assert j["overlay"] == overlay == judge_with_overlay(a)["overlay"]["id"]
    assert ("判断有分歧" in brief(a)) is disagreement
    assert "未见卦变六合" not in render(a)
    assert a["thinking_chain"] == analyze(src, judgment_enabled=False)["thinking_chain"]
    if overlay == "OV-M1":
        assert j["direction"] == "成" and "Z16" in j["cites"]  # 九格原有书证也要保留


@pytest.mark.parametrize("q", [
    "我和妻子能离婚吗", "我和女朋友能分手吗", "男问选甲还是乙结婚", "男问复合材料项目能中标吗",
    "男问和前任合作能成吗", "我和男友可以不结婚吗",
    "我能避免和女友结婚吗", "我和前女友不会复合吗", "男问我该从甲乙中选一人结婚吗",
])
def test_union_is_not_a_positive_answer_to_other_goals(q):
    from engine_format import format_reading_output
    a = _reading(q, yao="7,7,7,9,9,9")
    assert not a["conclusion"]["judgment"]["direction"]
    for view in (brief, render, render_html, format_reading_output):
        text = view(a)
        assert "求合范围受限" in text and "整体偏有利" not in text and "候选日" not in text


def test_union_intent_time_and_safety_boundaries():
    from engine_format import format_reading_output
    for q in ("我和男友分手后还能复合吗", "我和前女友会不会复合", "我和女友结婚成不成", "我和女友分手不久，还能复合吗"):
        assert _reading(q, "7,7,7,9,9,9")["conclusion"]["judgment"]["overlay"] == "OV-M1"
    assert not _reading("我和女友何时能结婚", "7,7,7,9,9,9")["conclusion"]["judgment"]["direction"]
    for q, expected in [("这次手术顺利吗", "医生"), ("能否找回失联的父亲", "报警")]:
        for values in ("7,7,8,9,7,9", "7,7,7,7,7,7"):
            detail = format_reading_output(_reading(q, values))
            assert expected in detail and "排盘详表" in detail
            assert not any(k in detail for k in ("【医理】", "【方位】", "【用神建议】", "动变总体"))
    assert "公历日期无效" in brief(_reading("2月30日前车价会涨吗"))


@pytest.mark.parametrize("yao, changed, listed, actual, original_conflict", [
    ("777977", "小畜", "六合卦、六冲卦", "无明确合冲", False),  # 变卦误列
    ("779979", "节", "未列合冲", "六合卦", False),  # 变卦漏列，方向规则没有命中
    ("779879", "节", "未列合冲", "六合卦", True),  # 本、变卦各一处冲突
])
def test_marriage_changed_union_dispute(yao, changed, listed, actual, original_conflict):
    src = chart("manual", "我和女朋友能结婚吗？", yao=",".join(yao),
                datetime_str="2026-06-15 12:00", utc_offset_min=480)
    a = analyze(src)
    alerts = [w for w in a["warnings"] if w["code"] == "HEXAGRAM_CLASS_CONFLICT"]
    assert len(alerts) == 1
    msg, evidence = alerts[0]["message"], alerts[0]["evidence"]
    assert f"变卦{changed}，推演名单为{listed}，对应爻支为{actual}" in msg
    assert f"changed_hexagram.name={changed}" in evidence
    assert ("本卦小畜" in msg) == original_conflict
    assert ("original_hexagram.name=小畜" in evidence) == original_conflict
    answer = brief(a)
    assert answer.count("暂不据此断成败") == 1 and msg in answer


@pytest.mark.parametrize("q, yao", [
    ("这位朋友会回复我的消息吗？", "777977"),  # 变卦误列，非婚姻
    ("这位朋友会回复我的消息吗？", "779979"),  # 变卦漏列，非婚姻
    ("我和女朋友能结婚吗？", "776877"),  # 本卦不在六冲表
    ("我和女朋友能结婚吗？", "779777"),  # 变卦只在六冲表有异
    ("我和女朋友能结婚吗？", "777999"),  # 六冲变六合，名单与爻支一致
])
def test_changed_class_background_does_not_block_reading(q, yao):
    a = _reading(q, yao=",".join(yao))
    assert all(w["code"] != "HEXAGRAM_CLASS_CONFLICT" for w in a["warnings"])
    assert "卦体待核" not in brief(a)


def test_background_date_does_not_replace_the_actual_deadline():
    from timing import requested_window
    when = "2026-12-10 15:00"
    assert requested_window("12月8日面试，何时出结果", when, time_question=True) is None
    assert requested_window("12月8日发货，12月15日前能回款吗", when)["止"] == "2026-12-15"
    assert requested_window("三月内能回款吗", when)["止"] == "2027-03-10"
    assert requested_window("12月5日欠的钱什么时候能还", when, time_question=True) is None
    assert requested_window("下周客户哪天回款", when, time_question=True)["止"] == "2026-12-20"
    assert requested_window("今天面试，下周能收到通知吗", when)["起"] == "2026-12-14"
    assert requested_window("12月15日100万元能到账吗", when)["止"] == "2026-12-15"
    assert requested_window("上海路15号本周能租出去吗", when)["原词"] == "本周"
    for q in ("我抽到15号，能摇中吗", "1号候选人能胜出吗", "我排第15号能轮到吗", "上海路15号能租出去吗",
              "15号地铁线何时通车", "今年1月买的衣服能找回吗"):
        assert requested_window(q, when) is None


def test_quarter_solar_holiday_and_lunar_boundaries():
    expected = {
        "这个季度能回款吗": ("这个季度", "2026-12-10", "2026-12-31"),
        "本季度能回款吗": ("本季度", "2026-12-10", "2026-12-31"),
        "下季度能回款吗": ("下季度", "2027-01-01", "2027-03-31"),
        "国庆前能回款吗": ("国庆前", "2026-12-10", "2027-10-01"),
        "元旦前能回款吗": ("元旦前", "2026-12-10", "2027-01-01"),
    }
    for question, (word, start, end) in expected.items():
        window = _reading(question)["conclusion"]["应期窗口"]
        assert window["所问时段"] == {"原词": word, "起": start, "止": end}
        assert all(start <= day <= end for day in window["候选"])
def test_lunar_and_qingming_holidays_convert_to_solar_windows():
    expected = {
        "春节前能回款吗": ("春节前", "2026-12-10", "2027-02-06"),
        "明年春节前能回款吗": ("明年春节前", "2026-12-10", "2027-02-06"),
        "中秋前能回款吗": ("中秋前", "2026-12-10", "2027-09-15"),
        "端午前能回款吗": ("端午前", "2026-12-10", "2027-06-09"),
        "除夕前能回款吗": ("除夕前", "2026-12-10", "2027-02-05"),
        "2028年端午前能回款吗": ("2028年端午前", "2026-12-10", "2028-05-28"),
        "清明前能回款吗": ("清明前", "2026-12-10", "2027-04-05"),
    }
    for question, (word, start, end) in expected.items():
        window = _reading(question)["conclusion"]["应期窗口"]
        assert window["所问时段"] == {"原词": word, "起": start, "止": end}, question
        assert all(start <= day <= end for day in window["候选"])
    past = _reading("今年中秋前能回款吗")
    assert "所问时段" not in past["conclusion"]["应期窗口"]
    assert "期限待换算" in brief(past)


def test_classical_phrases_and_borrowed_money_are_routed():
    pregnancy = _reading("占胎产")
    assert pregnancy["thinking_chain"]["step2_use_god_identification"]["question_context"]["focus"] == "胎产"
    assert "产科" in brief(pregnancy)
    borrowed = _reading("他借我的钱什么时候还")
    s2 = borrowed["thinking_chain"]["step2_use_god_identification"]
    assert (s2["question_context"]["focus"], s2["use_god_category"]) == ("款项收回", "妻财")
    assert "付款" in brief(borrowed)


def test_child_exam_review_uses_the_selected_use_god():
    a = _reading("孩子高考能考好吗")
    s2 = a["thinking_chain"]["step2_use_god_identification"]
    assert s2["use_god_category"] == "子孙"
    judgment = a["conclusion"]["judgment"]
    text = brief(a)
    assert "所取官鬼未持世" not in text
    assert "用神不现" not in judgment["why"]
    assert not (judgment["direction"] == "不成" and "忌神发动无制" in judgment["why"])


def _lum(hex_color: str) -> float:
    h = hex_color.lstrip("#")
    chans = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    chans = [c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in chans]
    return 0.2126 * chans[0] + 0.7152 * chans[1] + 0.0722 * chans[2]


def _contrast(fg: str, bg: str) -> float:
    a, b = _lum(fg), _lum(bg)
    hi, lo = max(a, b), min(a, b)
    return (hi + 0.05) / (lo + 0.05)


def _token(name: str) -> str:
    m = re.search(r"--%s:\s*(#[0-9a-fA-F]{6})" % re.escape(name), CSS)
    assert m, f"CSS 缺 --{name} token"
    return m.group(1)


@pytest.mark.parametrize("token", ["ink-light", "gold"])
def test_secondary_text_contrast_meets_aa(token):
    fg = _token(token)
    for bg in PAPER_BACKGROUNDS:
        assert _contrast(fg, bg) >= 4.5, f"--{token} {fg} 对 {bg} 只有 {_contrast(fg, bg):.2f}"


def test_question_can_wrap():
    assert ".meta-question" in CSS
    block = CSS.split(".meta-question", 1)[1].split("}", 1)[0]
    assert "white-space: normal" in block
    assert "overflow-wrap: anywhere" in block


def _media_blocks(css: str, query: str) -> list[str]:
    """取所有匹配 query 的 media 块正文（花括号配平；本 CSS 有两段同断点规则）。"""
    out, pos = [], 0
    while True:
        i = css.find(query, pos)
        if i < 0:
            return out
        start = css.index("{", i)
        depth, j = 0, start
        while j < len(css):
            if css[j] == "{":
                depth += 1
            elif css[j] == "}":
                depth -= 1
                if depth == 0:
                    break
            j += 1
        else:
            raise AssertionError("media 块花括号不配平")
        out.append(css[start + 1:j])
        pos = j


def _media_block(css: str, query: str) -> str:
    blocks = _media_blocks(css, query)
    assert blocks, f"CSS 缺 {query} 段"
    return "\n".join(blocks)


def test_narrow_media_relaxes_nowrap():
    block = _media_block(CSS, "@media (max-width: 720px)")
    m = re.search(r"\.meta-item\s*\{([^}]*)\}", block)
    assert m, "窄屏 media 段没有 .meta-item 覆写"
    assert "white-space: normal" in m.group(1)
    assert "overflow-wrap: anywhere" in m.group(1)


def test_svg_has_min_width_not_shrink_to_fit():
    block = CSS.split(".svg-container svg", 1)[1].split("}", 1)[0]
    assert "min-width" in block, "卦盘没有最小宽度＝手机上继续把字缩没"


def test_narrow_layout_stacks_hexagrams():
    """窄屏另有上下叠放的卦盘，且由 media 切换（不靠 JS）。"""
    doc = analyze(chart("manual", "问一件具体的事", yao="7,8,9,7,6,8",
                        datetime_str="2023-06-15 10:00"))
    wide = generate_hexagram_diagram(doc)
    narrow = generate_hexagram_diagram(doc, layout="narrow")
    assert 'viewBox="0 0 700 240"' in wide
    assert 'viewBox="0 0 340 470"' in narrow
    # 两份图的无障碍 id 不得相撞
    assert 'hexagram-title-w' in wide and 'hexagram-title-n' in narrow
    html = render_html(doc)
    assert 'class="svg-wide"' in html and 'class="svg-narrow"' in html
    assert ".svg-narrow { display: none; }" in CSS
    media = _media_block(CSS, "@media (max-width: 720px)")
    assert ".svg-wide { display: none; }" in media
    assert ".svg-narrow { display: block; }" in media


def test_svg_has_accessible_name_and_description():
    doc = analyze(chart("manual", "问一件具体的事", yao="7,8,9,7,6,8",
                        datetime_str="2023-06-15 10:00"))
    svg = generate_hexagram_diagram(doc)
    assert 'role="img"' in svg
    assert "<title" in svg and "<desc" in svg
    assert "aria-labelledby" in svg
    # desc 要给出逐爻文字等价，而不是空壳
    desc = svg.split("<desc", 1)[1].split("</desc>", 1)[0]
    assert "第1爻" in desc and "第6爻" in desc


def test_html_has_viewport_meta():
    doc = analyze(chart("manual", "问一件具体的事", yao="7,8,9,7,6,8",
                        datetime_str="2023-06-15 10:00"))
    html = render_html(doc)
    assert 'name="viewport"' in html
    assert 'lang="zh-CN"' in html


def test_long_question_uses_wrappable_class():
    long_q = "问" * 120
    doc = analyze(chart("manual", long_q, yao="7,8,9,7,6,8",
                        datetime_str="2023-06-15 10:00"))
    html = render_html(doc)
    assert 'class="meta-item meta-question"' in html


def test_warnings_and_lineage_visible_in_both_formats():
    doc = analyze(chart("manual", "问一件事", yao="7,8,9,7,6,8",
                        datetime_str="2023-11-05 01:30", tz="America/New_York"))
    assert any(w["code"] == "dst_wall_ambiguous" for w in doc["warnings"])
    md = render(doc, fmt="md")
    html = render_html(doc)
    for text in (md, html):
        assert "dst_wall_ambiguous" in text
        assert doc["lineage"]["rule_set_version"] in text


def test_markdown_heading_is_escaped():
    out = md_to_html("## <img src=x onerror=alert(1)> & 标题")
    assert "<img" not in out
    assert "&lt;img" in out and "&amp;" in out


@pytest.mark.parametrize("yao", ["778887", "787887", "778888"])
def test_following_pattern_is_descriptive_without_verdict_reversal(yao):
    """从格仅标结构，不能凭爻位数加分或断为反吉。"""
    from engine_format import format_reading_output

    doc = analyze(chart("manual", "客户会回款吗", yao=",".join(yao),
                        datetime_str="2026-06-14 12:00"))
    step = doc["thinking_chain"]["step5_synthesis"]
    pattern = step["special_pattern"]
    assert pattern["pattern"] == "从格"
    assert pattern["score_adjustment"] == step["pattern_adjustment"] == 0
    assert not any(f["factor"] == "pattern" for f in step["factor_contributions"])
    assert "归纳" in pattern["rule_applied"] and "《" not in pattern["rule_applied"]
    assert "吉" not in step["verdict"]
    for text in (str(pattern), step["pattern_verdict_note"], format_reading_output(doc),
                 render(doc, fmt="md"), render_html(doc)):
        assert "从格" in text
        for phrase in ("弱极反旺", "本应判凶反为吉", "弃命从强", "从格特殊断法"):
            assert phrase not in text


@pytest.mark.parametrize("yao", ["777877", "777787", "777888"])
def test_sanhui_strength_branches_identify_project_interpretation(yao):
    """用神旺、中、弱三条路径均不得借命理书名给六爻判断背书。"""
    doc = analyze(chart("manual", "客户会回款吗", yao=",".join(yao),
                        datetime_str="2026-06-14 12:00"))
    pattern = doc["thinking_chain"]["step5_synthesis"]["special_pattern"]
    assert pattern["pattern"] == "三会局"
    assert "归纳" in pattern["rule_applied"] and "《" not in pattern["rule_applied"]


@pytest.mark.parametrize("elements,name", [("木木木木水水", "专旺格"), ("木木木水水水", "两神成象")])
def test_element_distribution_is_not_a_classical_quotation(elements, name):
    """给识别器直接传入五行分布，独立核对两条归纳的署名和动变条件。"""
    from step4 import _detect_special_pattern

    data = {"original_hexagram": {"yao_lines": [{"element": e} for e in elements]}}
    pattern = _detect_special_pattern({}, {}, {"details": []}, data)
    assert pattern["pattern"] == name
    assert "归纳" in pattern["rule_applied"] and "《" not in pattern["rule_applied"]
    if name == "两神成象":
        changes = {"details": [{"change_type": "回头克"}]}
        assert _detect_special_pattern({}, {}, changes, data)["pattern"] != name


@pytest.mark.parametrize("question", ["这项合作何时有结果？", "客户什么时候回款", "朋友会在几月回复我的消息？"])
def test_material_flip_keeps_timing_without_directional_advice(question):
    src = chart("manual", question, yao="7,8,8,8,7,7", datetime_str="2026-09-22 14:00", utc_offset_min=480)
    reading = analyze(src, auto_review=True)
    assert reading["thinking_chain"]["step5_synthesis"]["material_sensitivity"]["flip"]
    for text in (brief(reading), render(reading), render_html(reading)):
        assert "月份参考" in text or "应期参考" in text
        assert "综合判词为" not in text and "「凶」" not in text and "「平吉」" not in text
        assert "此刻硬碰" not in text and "关系里有松动" not in text
