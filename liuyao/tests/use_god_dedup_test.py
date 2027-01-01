"""668 批：取用匹配文本去重（门类与问句同文时不再拼两遍）回归齿。

背景：案例库把 topic 与 question 同文存两遍，拼接后「背景天气不夺所问天气」的
剥离去重判据失效，「因晴占何日雨」仍按「晴」取子孙（WS025／WS027）。
断言：同文两参数与单参数必须同解；背景天气仍让位于所问天气。
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.stdout.reconfigure(encoding="utf-8")

from engine.pipeline.step2 import _decide_use_god  # noqa: E402
from chain_tables import substantive_question  # noqa: E402
from predicates import divination_role, family_illness_target  # noqa: E402


def _god(cat, q):
    return _decide_use_god(cat, q)[0]


CHECKS = [
    ("因晴占何日雨，同文两参 → 父母（所问是雨）", _god("因晴占何日雨", "因晴占何日雨"), "父母"),
    ("因晴占何日雨，只给问句 → 父母", _god("", "因晴占何日雨"), "父母"),
    ("占何日雨，同文两参 → 父母", _god("占何日雨", "占何日雨"), "父母"),
    ("占何日阴 → 子孙（占晴用子孙）", _god("占何日阴", "占何日阴"), "子孙"),
    ("纯占病无主体 → 世爻（自占病）", _god("疾病", "占病"), "世爻"),
    ("占父病 → 父母（关系法则）", _god("疾病", "占父病"), "父母"),
]

def test_roles():
    from chart import chart
    from analyze import analyze
    from narrate import brief
    from render import render
    from judge import overlay

    def signature(q):
        c = chart("manual", q, datetime_str="2026-06-15 12:00", yao="7,7,7,9,9,9", utc_offset_min=480)
        a = analyze(c, auto_review=True)
        assert a["question"] == c["question"] == q
        if "女友" in q:
            assert overlay(a)["id"] == a["conclusion"]["judgment"]["overlay"]
        s = a["thinking_chain"]
        return (a["chart_summary"]["用神"], s["step2_use_god_identification"]["question_context"],
                s["step5_synthesis"]["final_score"], a["conclusion"], a.get("profile_comparison"),
                c.get("analysis_hints"), brief(a).splitlines()[1:])

    for q, target in [("我问父亲何时回来？", "父母"), ("我问儿子何时回来？", "子孙"),
                      ("我和女友能结婚吗？", "妻财"), ("我代占父亲的病情如何？", "父母")]:
        base = signature(q)
        assert base[0] == target
        for test in ("仅由我的儿子代录。" + q, q + "仅由我的医生代录。", q + "（只是让父亲打字）"):
            assert signature(test) == base, test
    for q in ("父亲代录的儿子病历在哪里？", "我问代录的儿子何时回来？", "父亲代占。", "父亲打字，谁校对？",
              "谁代录？", "父问子病，并非仅由我的儿子代录。", "父问子病，儿子代录并代占。",
              "我父亲代录，他何时回来？", "我父亲代录，问这位代录人何时回来？", "儿子代录，今天能录完吗？"):
        assert substantive_question(q) == q
    assert substantive_question("我問父親何時回來？僅由我的兒子代錄。") == "我問父親何時回來？"
    for question in ("父问子病", "父亲占孩子病", "母親問女兒病", "母卜子病"):
        assert _god("疾病", question) == "子孙" and divination_role(question) == "代占"
    for question in ("子问父病", "女儿问母病", "兒子卜父親病", "孩子问爸爸的病"):
        assert _god("", question) == "父母" and divination_role(question) == "代占"
    for question in ("父问子宫疾病", "子问父病后能否复工", "父问妻子病", "父问子和母的病"):
        assert not family_illness_target(question)
    assert _god("", "占交疏之人何日归（行人）") == "应爻"
    assert _god("", "男家代占女，婚事能成吗？") == "妻财"
    assert _god("", "男家代占女儿的婚姻") == "子孙"
    assert _god("", "男家代占女方，婚事能成吗？") == "妻财"
    assert _god("", "我明天出行去见一位交疏之人，我自己一路平安吗？") == "世爻"
    for q in ("他何时归", "他几时归", "我问这位亲属哪天回复消息", "我问这位亲属何日回复消息",
              "我问父亲和儿子分别何时回来？", "今年能脱单吗？",
              "我问父亲何时回来？仅由我的儿子代录。他什么时候抵达？"):
        a = analyze(chart("manual", q, datetime_str="2026-06-15 12:00", yao="7,7,7,7,7,7"), auto_review=True)
        assert a["rule_trace"][0]["condition"] == "取用未定", q
        for report in (brief(a), render(a), render(a, fmt="html")):
            assert "待补充" in report and "候选日按" not in report, q

    # 关系未明的跨层对抗集：代问方、消息对象和代录人混在同一句时，
    # brief/markdown/html 都必须停在补充信息，不得泄出方向或候选日期。
    ambiguous = (
        "我帮我妈问她朋友会不会回消息",
        "我帮我妈问她朋友会不会回复",
        "母亲问朋友会回消息吗",
        "我父亲代录，问这位代录人何时回来？",
        "父亲代录的儿子何时归？",
        "我父亲代录，他何时返回？",
        "父亲代录的儿子何时回？",
    )
    for q in ambiguous:
        a = analyze(chart("manual", q, datetime_str="2026-06-15 12:00", yao="7,8,9,7,6,8"), auto_review=True)
        s2 = a["thinking_chain"]["step2_use_god_identification"]
        assert s2["use_god_policy"]["kind"] == "relationship_unclear", q
        assert a["conclusion"]["judgment"]["cell"] == "不适用·取用未定", q
        assert a["conclusion"]["judgment"]["direction"] is None, q
        for report in (brief(a), render(a), render(a, fmt="html")):
            assert "待补充" in report and "候选日按" not in report, q

    # 明确写出「我的消息」时仍走原有沟通题路径，避免安全停判吞掉清晰问法。
    clear = analyze(chart("manual", "朋友会回复我的消息吗", datetime_str="2026-06-15 12:00",
                          yao="7,8,9,7,6,8"), auto_review=True)
    assert not clear["thinking_chain"]["step2_use_god_identification"].get("use_god_policy")
    assert clear["conclusion"]["judgment"]["direction"] is not None


if __name__ == "__main__":
    test_roles()
    ok = 0
    for name, got, want in CHECKS:
        if got == want:
            ok += 1
        else:
            print(f"FAIL {name}: 实得 {got} 期望 {want}")
    print(f"Passed: {ok}/{len(CHECKS)}")
    sys.exit(0 if ok == len(CHECKS) else 1)
