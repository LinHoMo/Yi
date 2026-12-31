"""合成轨迹检验书证适用范围与大运引动筛选，不给格局推演设古籍期望。"""
from copy import deepcopy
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
from chart import chart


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


def _run_step(trace):
    step, = [s for s in trace if s["rule_id"] == "ming.dayun_yindong" and s["domain"] == "run"]
    return step


def test_run_groups_fine_gods_without_changing_source_or_year():
    out = analyze.analyze(chart("只看大运", datetime_str="2005-11-02 12:30", gender="女"), year=2027)
    assert not out["strength"]["from_kind"] and "官杀" in out["strength"]["useful_gods"]
    ding = next(row for row in out["dayun_ming_yindong"] if row["dayun"] == "丁亥")
    assert [r.get("shishen_rel") for r in ding["relations"]] == ["正官"]
    run = _run_step(out["rule_trace"])
    assert run["use_scope"] == "natal" and run["linked_dayun"] == ["丁亥"]
    assert "丁亥" in run["result"] and "未见" not in run["result"]
    assert any(e["claim_id"] == "B008-A08" for e in run["evidence"])
    annual, = [s for s in out["rule_trace"] if s["domain"] == "year"]
    assert "linked_dayun" not in annual and "use_scope" not in annual and not annual["evidence"]

    # 同运多条相符关系只列一次。纯五行、受冲柱位和空值都不能补成十神。
    out["dayun_ming_yindong"] = [
        {"dayun": "庚午", "relations": [{"shishen_rel": "七杀"}, {"shishen_rel": "官杀"}]},
        {"dayun": "辛未", "relations": [{"value": "财"}, {"shishen_rel": "金"},
                                      {"shishen_rel": ""}, {"shishen_rel": None}]},
        {"dayun": "壬申", "relations": [{"shishen_rel": "正印"}]},
        {"dayun": "癸酉", "relations": [{"shishen_rel": "财"}]},
        {"dayun": "甲戌", "relations": [{"shishen_rel": "劫财"}, {"shishen_rel": "伤官"}]},
    ]
    before = deepcopy(out)
    assert _run_step(analyze.rule_trace.default_trace(out))["linked_dayun"] == ["庚午", "壬申", "癸酉"]
    assert out == before


@pytest.mark.parametrize("useful", [None, [], [None], [""], ["木"], ["正官"], ["官杀", "未知"], "财"])
def test_missing_or_invalid_group_cannot_bind_run_evidence(monkeypatch, useful):
    index = {"ming.dayun_yindong": [_entry("test-run", "大运取用范围")]}
    monkeypatch.setattr(analyze.rule_trace, "reviewed_rules", lambda: index)
    out = {"strength": {"strength": "中和", "useful_gods": useful},
           "conclusion": {"verdicts": [{"code": "strength", "basis": "合成"}]},
           "dayun_ming_yindong": [{"dayun": "丁亥", "relations": [{"shishen_rel": "正官"}]}]}
    monkeypatch.setattr(analyze, "_analyze_one", lambda *_: out)
    step = _run_step(analyze.analyze({})["rule_trace"])
    assert step["use_scope"] == "unresolved" and step["linked_dayun"] is None
    assert not step["evidence"] and "未见" not in step["result"]


@pytest.mark.parametrize("stamp,gender,grade", [
    ("1993-09-13 18:30", "男", "偏弱"), ("1993-09-13 18:30", "女", "偏弱"),
    ("1990-04-02 00:00", "女", "中和"), ("1991-03-18 00:00", "男", "偏旺"),
])
def test_wealth_run_only_checks_regular_use(stamp, gender, grade):
    out = analyze.analyze(chart("只看大运", datetime_str=stamp, gender=gender))
    assert out["strength"]["strength"] == grade
    run = _run_step(out["rule_trace"])
    use, = [s for s in out["rule_trace"] if s["rule_id"] == "ming.strength" and s["domain"] == "use"]
    pattern, = [s for s in out["rule_trace"] if s["rule_id"] == "ming.cong_ge"]
    assert "真从财候选" in pattern["condition"]
    assert use["result"] == "、".join(out["strength"]["useful_gods"])
    for step in (use, run):
        assert step["use_scope"] == "regular_only"
        assert "正格扶抑" in step["condition"] and "从财若成立" in step["limits"]
    assert "正格扶抑" in run["result"]
    if grade == "偏弱":
        assert run["linked_dayun"] == (["壬戌"] if gender == "女" else [])
        assert ("未见" in run["result"]) == (gender == "男")
        assert any(e["claim_id"] == "B008-A08" for e in run["evidence"])
    elif grade == "偏旺":
        assert "亥卯未" in pattern["limits"] and "偏印" in pattern["limits"]
        legacy = dict(out["strength"], pattern_hui_zhi={"成局": [{"十神": "偏印"}]})
        assert not analyze.rule_trace.wealth_support_note(legacy)


def test_run_distinguishes_unresolved_from_no_match_and_other_patterns():
    def read(stamp):
        return analyze.analyze(chart("大运", datetime_str=stamp, gender="男"))

    child = read("1989-01-16 20:00")
    assert child["strength"]["from_kind"] == "从儿" and not child["strength"]["useful_gods"]
    step = _run_step(child["rule_trace"])
    assert step["linked_dayun"] is None and step["use_scope"] == "unresolved"
    assert "未见" not in step["result"] and not step["evidence"]
    for stamp in ("1993-09-13 12:30", "1993-09-13 14:30", "1989-05-25 20:00"):
        assert _run_step(read(stamp)["rule_trace"])["use_scope"] == "natal"
