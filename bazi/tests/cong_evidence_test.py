"""合成轨迹只检验书证适用范围，不给格局推演设古籍期望。"""
from pathlib import Path
import sys

import pytest

BAZI = Path(__file__).resolve().parent.parent
# 同名内核可能已由前面的测试载入。仅移除来自本科目录之外的缓存。
for _folder in (str(BAZI / "scripts"), str(BAZI / "core")):
    while _folder in sys.path:
        sys.path.remove(_folder)
    sys.path.insert(0, _folder)
for _name, _module in tuple(sys.modules.items()):
    if _name.split(".", 1)[0] in {"yishu_core", "chart", "analyze", "render", "narrate", "input_normalize", "rule_trace"}:
        _file = getattr(_module, "__file__", None)
        if _file and not Path(_file).resolve().is_relative_to(BAZI):
            sys.modules.pop(_name, None)

import analyze
import render


def _entry(claim, summary):
    return {"claim_id": claim, "summary": summary, "locations": [],
            "review_status": "independent_model", "book": "测试", "edition": "合成"}


@pytest.mark.parametrize("kind,classification,month", [
    ("从财", "假从", "正财"), ("从官杀", "假从", "正官"),
    ("从官杀", "假从", "七杀"), ("从财", "假从", None),
    ("从财", "真从", "偏财"), ("从官杀", "真从", "正官"),
    ("从儿", "假从", "食神"), ("从势", "假从", "伤官"),
    ("润下", "真从", "劫财"), (None, None, "正财"),
])
def test_principle_is_not_case_evidence(monkeypatch, kind, classification, month):
    principle = _entry("B007-A14", "假从原理")
    other = _entry("test-other", "独立的其他规则")
    index = {"ming.cong_ge": [principle, other]}
    monkeypatch.setattr(analyze.rule_trace, "reviewed_rules", lambda: index)
    details = [{"pillar": "month", "layer": "本气", "god": month}] if month else []
    strength = {"strength": "偏弱", "from_kind": kind, "from_type": classification,
                "hua_kind": "" if kind else "化火", "details": details}
    result = {"strength": strength, "conclusion": {
        "verdicts": [{"code": "strength", "basis": "合成"}]}}
    monkeypatch.setattr(analyze, "_analyze_one", lambda *_: result)

    out = analyze.analyze({})
    step, = [s for s in out["rule_trace"] if s["rule_id"] == "ming.cong_ge"]
    assert step["result"] == (kind or "化火")
    assert step["evidence"] == [other]
    assert index["ming.cong_ge"] == [principle, other]
    if classification == "假从" and kind in ("从财", "从官杀"):
        assert (month or "未明") in step["condition"]
        assert "假从" in step["condition"]
        assert "印比能否扶身" in step["limits"]
        assert "未核实" in step["limits"]
    else:
        assert "官星制劫" not in step["limits"]


@pytest.mark.parametrize("still_indexed", [False, True])
def test_old_trace_cannot_reinstate_principle(monkeypatch, still_indexed):
    principle = _entry("B007-A14", "不得回放的假从原理")
    stale = _entry("test-expired", "不得回放的过期卡")
    other = _entry("test-other", "仍可引用的其他释义")
    current = [other, principle] if still_indexed else [other]
    monkeypatch.setattr(render, "reviewed_rules", lambda: {"ming.cong_ge": current})
    trace = [{"rule_id": "ming.cong_ge", "domain": "pattern", "condition": "合成",
              "result": "从财", "evidence": [principle, stale, other]}]
    text = "\n".join(render._trace_lines(trace))
    assert "仅供检索" in text and "失效或缺失" in text
    assert "不得回放" not in text and "B007-A14" not in text
    assert other["summary"] in text
