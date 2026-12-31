# -*- coding: utf-8 -*-
"""G4（第八百零二批）：`--view` 默认值与合法／非法视图校验（八字科）。

审计变异实验暴露的缺口：此前没有门盯 `--view` 的**默认值**与**取值域**——
默认视图被悄悄改成某个具名视图、或合法视图集合被改动，既有三视图要素测试
（`report_views_test.py`）未必会红。本文件把两件事钉死：

  ① 默认值锁定：从 `render.py` 源码实读 `--view` 的 `default=` 字面量，必须仍是
     `None`（不传 `--view` 走既有默认报告 `render(a)`）；行为上 CLI 不传旗标的
     产出必须与进程内 `render(a)` 逐字一致；
  ② 取值域锁定：`summary｜audit｜default｜full｜evidence` 均可解析（进程内 + CLI rc=0）；
  ③ 非法视图必须被拒：CLI 传非法值 rc≠0；进程内 `render_view` 抛 `ValueError`。

原生 pytest 风格（无 main()）；不进 `bridge_test.py`；除临时 analyze JSON（用后即删）
外不写盘。六爻科无报告视图旗标（仅 `--fmt md/html` 格式选择），本文件不涉六爻。
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
BAZI = HERE.parent
_BAZI_SCRIPTS = str(BAZI / "scripts")
_BAZI_CORE = str(BAZI / "core")
for _p in (_BAZI_SCRIPTS, _BAZI_CORE):
    while _p in sys.path:
        sys.path.remove(_p)
sys.path[:0] = [_BAZI_CORE, _BAZI_SCRIPTS]
for _m in ("chart", "analyze", "narrate", "render", "input_normalize", "yishu_core"):
    sys.modules.pop(_m, None)
for _sub in list(sys.modules):
    if _sub.startswith("yishu_core."):
        sys.modules.pop(_sub, None)

from chart import chart  # noqa: E402
from analyze import analyze  # noqa: E402
from render import render, render_view  # noqa: E402

RENDER_PY = BAZI / "scripts" / "render.py"
VIEW_CHOICES = ("summary", "audit", "default", "full", "evidence", "time")
_TMP_JSON = HERE / "_report_views_default_tmp.json"


def _minute() -> dict:
    c = chart("x", datetime_str="1984-02-15 08:30", gender="男")
    return analyze(c)


def test_true_wealth_distinguishes_regular_and_conditional_use():
    from copy import deepcopy
    from narrate import brief, narrate

    def report(hour, **kwargs):
        return analyze(chart("喜用神和忌神是什么？", datetime_str=f"1993-09-13 {hour}:30"), **kwargs)

    a = report(18, auto_review=True)
    before = deepcopy(a)
    assert a["strength"]["from_type"] == "真从" and a["strength"]["from_kind"] == "从财"
    for text in (brief(a), narrate(a), render(a),
                 *(render_view(a, view) for view in ("default", "summary", "full", "evidence"))):
        assert "若印比能扶身" in text and "正格扶抑" in text
        assert "真从财在本盘仅作备参" in text and "以财为主" in text and "从象第4906行" in text
        assert "按扶抑看，日主偏弱" not in text and "从儿" not in text
    assert a == before
    for hour, kind in ((12, None), (14, "假从")):
        regular = report(hour)
        assert regular["strength"]["from_type"] == kind
        assert "按扶抑看，日主偏弱" in brief(regular) and "从象第4906行" not in render(regular)
    assert "从象第4906行" not in brief(report(18, profile_id="bazi.profile.qianli_minggao"))
    a["rule_trace"].append({"rule_id": "ming.cong_ge", "domain": "use",
                            "condition": "旧档", "result": "从财"})
    assert "从儿" not in render(a)


def test_wealth_run_only_and_legacy_replay():
    from copy import deepcopy
    from narrate import brief

    for sex in ("男", "女"):
        a = analyze(chart("大运如何？", datetime_str="1993-09-13 18:30", gender=sex))
        step = next(x for x in a["rule_trace"] if x["rule_id"] == "ming.dayun_yindong"
                    and x["domain"] == "run")
        before = deepcopy(a)
        for text in (brief(a), render(a), render_view(a, "audit"), render_view(a, "evidence")):
            assert "正格扶抑" in text and "从财" in text
            assert "引动本局喜用" not in text and "对照本局喜用" not in text
            assert "仅按正格扶抑，仅按正格扶抑" not in text
        assert step["result"] in brief(a)
        assert render(a).count(step["result"]) == 1
        assert a == before

        # 旧档仅保留当时的字面筛选，回放不能重算，亦不能把「未见」充作按组核过。
        a.pop("profile")
        step.pop("use_scope")
        step.pop("linked_dayun")
        step.update(condition="对照本局喜用印、比劫", result="引动本局喜用类别的运为未见")
        for item in a["rule_trace"]:
            if item["domain"] == "use" and item["rule_id"] == "ming.strength":
                item.pop("use_scope")
                item["condition"] = "偏弱，按命局取喜忌"
        before = deepcopy(a)
        assert "这里只列运序" in brief(a)
        for text in (render(a), render_view(a, "audit"), render_view(a, "evidence")):
            assert "旧档未保存正格扶抑的十神归组结果" in text
            assert "对照本局喜用" not in text and step["result"] not in text
        assert a == before


def test_legacy_run_does_not_restate_an_ungrouped_negative():
    a = analyze(chart("大运", datetime_str="2005-11-02 12:30", gender="女"))
    step = next(x for x in a["rule_trace"] if x["rule_id"] == "ming.dayun_yindong"
                and x["domain"] == "run")
    assert "丁亥" in step["linked_dayun"]
    step.pop("linked_dayun")
    step.pop("use_scope")
    step["result"] = "引动本局喜用类别的运为未见"
    for text in (render(a), render_view(a, "audit"), render_view(a, "evidence")):
        assert "旧档未保存本局喜用的十神归组结果" in text
        assert step["result"] not in text and "真从财" not in text


def test_wealth_screen_on_secondary_profile_uses_its_own_trace():
    a = analyze(chart("大运", datetime_str="1993-09-13 18:30", gender="女"),
                profile_id="bazi.profile.qianli_minggao", compare_profile="bazi.profile.engine_default")
    text = render(a)
    assert "引动正格扶抑喜用类别的运为壬戌" in text and "旧档" not in text


def test_wealth_candidate_with_supporting_group():
    from narrate import brief, narrate

    a = analyze(chart("喜用与调候", datetime_str="1991-03-18 00:00", gender="女"))
    assert "调候与正格扶抑" in brief(a)
    for text in (brief(a), narrate(a), render(a),
                 *(render_view(a, view) for view in ("default", "summary", "full", "audit", "evidence"))):
        assert "亥卯未三合局" in text and "偏印" in text and "偏旺" in text
        assert text.count("不能据从财候选认定日主无扶") == 1
        assert "日主失令无本气根" not in text and "若日主确无生扶" not in text
    run = analyze(chart("大运", datetime_str="1991-03-18 00:00", gender="女"))
    assert "亥卯未三合局" in brief(run) and "真从财仅为备参" in brief(run)
    timing = analyze(chart("几岁起运？", datetime_str="1991-03-18 00:00", gender="女"))
    assert "正格扶抑" not in brief(timing) and "从财" not in brief(timing)


def _run_cli(*args: str) -> subprocess.CompletedProcess:
    env = dict(os.environ, PYTHONUTF8="1", PYTHONIOENCODING="utf-8")
    return subprocess.run(
        [sys.executable, str(RENDER_PY), *args],
        capture_output=True, text=True, encoding="utf-8", env=env, cwd=str(BAZI),
    )


def _view_arg_spec() -> tuple[str, tuple[str, ...]]:
    """从 `render.py` 源码实读 `--view` 的 default 字面量与 choices 元组。"""
    src = RENDER_PY.read_text(encoding="utf-8")
    m = re.search(r'add_argument\(\s*"--view"[^\n]*', src)
    assert m, "render.py 找不到 `--view` 参数注册"
    body = m.group(0)
    dm = re.search(r"default\s*=\s*([A-Za-z_0-9]+)", body)
    assert dm, "`--view` 未声明 default"
    cm = re.search(r"choices\s*=\(([^)]*)\)", body)
    assert cm, "`--view` 未声明 choices"
    choices = tuple(re.findall(r'"([^"]+)"', cm.group(1)))
    return dm.group(1), choices


def test_view_default_source_locked_to_none() -> None:
    """默认值必须仍是源码实读的 `None`；改成任一具名视图即判红。"""
    default_literal, choices = _view_arg_spec()
    assert default_literal == "None", (
        f"`--view` 默认值被改为 {default_literal!r}（预期 None：不传走默认报告）"
    )
    assert choices == VIEW_CHOICES, f"合法视图集合被改动：{choices}"


def test_default_cli_output_matches_inprocess_default_render() -> None:
    """不传 `--view`：CLI 产出必须与进程内默认报告 `render(a)` 逐字一致。"""
    a = _minute()
    expected = render(a)
    try:
        _TMP_JSON.write_text(json.dumps(a, ensure_ascii=False), encoding="utf-8")
        r = _run_cli(str(_TMP_JSON))
    finally:
        if _TMP_JSON.exists():
            _TMP_JSON.unlink()
    assert r.returncode == 0, f"默认路径 rc={r.returncode}: {r.stderr}"
    # CLI `print(text)` 会在文本末尾再补一个换行，比较前统一剥尾部换行。
    assert r.stdout.rstrip("\n") == expected.rstrip("\n"), (
        "不传 --view 的 CLI 产出与进程内默认报告不一致"
    )


def test_named_views_parse_inprocess_and_cli() -> None:
    """三个合法视图：进程内可渲染、CLI rc=0 且有产出。"""
    a = _minute()
    for view in VIEW_CHOICES:
        text = render_view(a, view)
        assert text.strip(), f"{view} 进程内产出为空"
    try:
        _TMP_JSON.write_text(json.dumps(a, ensure_ascii=False), encoding="utf-8")
        for view in VIEW_CHOICES:
            r = _run_cli(str(_TMP_JSON), "--view", view)
            assert r.returncode == 0, f"{view} CLI rc={r.returncode}: {r.stderr}"
            assert r.stdout.strip(), f"{view} CLI 无产出"
    finally:
        if _TMP_JSON.exists():
            _TMP_JSON.unlink()


def test_illegal_view_is_rejected() -> None:
    """非法视图：CLI rc≠0（命令行参数 choices 拦截）；进程内抛 ValueError。"""
    a = _minute()
    try:
        _TMP_JSON.write_text(json.dumps(a, ensure_ascii=False), encoding="utf-8")
        r = _run_cli(str(_TMP_JSON), "--view", "bogus_view")
    finally:
        if _TMP_JSON.exists():
            _TMP_JSON.unlink()
    assert r.returncode != 0, "非法视图 `bogus_view` 未被 CLI 拒绝（rc=0）"
    try:
        render_view(a, "bogus_view")
        raise AssertionError("进程内 render_view 对非法视图未抛 ValueError")
    except ValueError:
        pass
