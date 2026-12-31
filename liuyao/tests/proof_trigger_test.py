"""用固定手排盘核对旁证。只检查已执行的条件及展示边界，不据断语取样。"""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

from chart import chart
from analyze import analyze, _reviewable
from narrate import brief, research
from rule_trace import _comparison_facts, build_trace, reviewed_conditions
from thinking_chain import DEFAULT_PROFILE, YIMAO_PROFILE


def _read(lines, day, question="这笔货款能收回来吗", **options):
    board = chart("manual", question, yao=",".join(lines), datetime_str=f"2026-12-{day:02d} 09:00")
    return analyze(board, **options)


def _ids(reading):
    return {r["rule_id"] for r in reading["rule_trace"]}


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
