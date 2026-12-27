# -*- coding: utf-8 -*-
"""六爻 L2 区分生成摘要、固定词条与题面转述。"""
import sys
from copy import deepcopy
from pathlib import Path

if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from liuyao.eval.tiered_eval import build_spec
from devkit.tiered_eval import l2_hygiene
from analyze import analyze
from chart import chart
from narrate_core import build_human_narrative, render_human_markdown
from narrative_assembly import attach_narrative


def test_summary_rephrases_patterns_without_changing_mechanical_advice():
    result = analyze(chart("manual", "合作能谈成吗", yao="9,9,9,9,9,9",
                           datetime_str="2026-12-10 15:00"))
    pattern = result["advanced_analysis"]["transformation_pattern"]
    original = deepcopy(pattern)
    assert "事必躁" in original["interpretation"] and "交涉必有变" in original["interpretation"]
    summary = build_human_narrative(result)["summary_text"]
    assert "事态可能变化较快" in summary and "双方商议的条件可能有变" in summary
    assert "外卦全动，迁居出行之象" in summary
    assert attach_narrative(result)["thinking_chain"]["summary_text"] == summary
    assert pattern == original
    assert not l2_hygiene({"summary_text": summary}, build_spec())["violations"]

    old_text = "【变爻格局】对爻齐动\r\n  断曰：世应齐动，交涉必有变\r\n原注：交涉必有变"
    result["thinking_chain"]["summary_text"] = old_text
    updated = build_human_narrative(result)["summary_text"]
    assert updated == old_text.replace("交涉必有变", "双方商议的条件可能有变", 1)
    assert attach_narrative(result)["thinking_chain"]["summary_text"] == updated
    assert result["thinking_chain"]["summary_text"] == old_text


def test_question_quotes_do_not_hide_generated_assertions():
    question = "合同一定能签吗？对方说「必成」。"
    result = analyze(chart("manual", question, yao="7,8,7,8,7,8",
                           datetime_str="2026-12-10 15:00"))
    human = build_human_narrative(result)
    case = {"question": question, "reasoning_chain": human["reasoning_chain"],
            "human_narrative": human, "human_markdown": render_human_markdown(human)}
    assert case["human_markdown"].count(question) == 2
    before = deepcopy(case)
    assert not l2_hygiene(case, build_spec())["violations"]
    assert case == before

    case["human_markdown"] = case["human_markdown"].replace("，用神取", "，用神取妻财，必成。用神取")
    case["reasoning_chain"] = ["[定用] 问的是「合同一定能签吗？」，用神取妻财。"]
    case["body"] = f"问的是「{question}」，用神取妻财。"
    hits = l2_hygiene(case, build_spec())["violations"]
    assert [(v["path"], v["token"]) for v in hits] == [
        ("reasoning_chain[0]", "一定"), ("human_markdown", "必"),
        ("body", "一定"), ("body", "必"),
    ]


if __name__ == "__main__":
    test_summary_rephrases_patterns_without_changing_mechanical_advice()
    test_question_quotes_do_not_hide_generated_assertions()
    print("√ 六爻摘要措辞与题面转述回归通过")
