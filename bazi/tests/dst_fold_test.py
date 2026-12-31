# -*- coding: utf-8 -*-
"""夏令时切换处的钟面歧义与固定偏移双轴回归。

背景（全局审计批次）：两科 `time_tz.resolve_wall_pair` 只做 `dt.replace(tzinfo=zi)`，
fold 默认 0，于是回拨时重复出现的钟面一律按第一次处理、拨快时不存在的钟面被静默套上
偏移，读者看不到任何提示（AGENTS.md §一.3 口径诚实）。

现在：`wall_fold_state` 判歧义，chart 登记 `dst_wall_ambiguous` 告警并把两候选写进
`time_base.dst_fold`；柱位口径不变（仍 fold=0），只是不再沉默。

原生 pytest 风格（无 main()）；不进 bridge_test.py 注册表。
"""
from __future__ import annotations

import sys
from datetime import datetime
from pathlib import Path

import pytest

BAZI = Path(__file__).resolve().parents[1]
for _p in (str(BAZI / "scripts"), str(BAZI / "core")):
    while _p in sys.path:
        sys.path.remove(_p)
sys.path[:0] = [str(BAZI / "core"), str(BAZI / "scripts")]
for _m in ("chart", "analyze", "yishu_core"):
    sys.modules.pop(_m, None)

from chart import chart  # noqa: E402
from time_tz import resolve_wall_pair, resolve_zone, wall_fold_state  # noqa: E402

NY = "America/New_York"


def _codes(doc: dict) -> list[str]:
    return [w["code"] for w in (doc.get("time_input") or {}).get("warnings") or []]


def test_repeated_wall_hour_detected():
    """2023-11-05 01:30 纽约：回拨后该钟面出现两次。"""
    state = wall_fold_state(datetime(2023, 11, 5, 1, 30), resolve_zone(NY))
    assert state and state["kind"] == "repeated"
    assert len(state["candidates"]) == 2
    assert state["candidates"][0]["instant_utc"] != state["candidates"][1]["instant_utc"]
    assert state["chosen_fold"] == 0


def test_nonexistent_wall_hour_detected():
    """2023-03-12 02:30 纽约：拨快后该钟面不存在。"""
    state = wall_fold_state(datetime(2023, 3, 12, 2, 30), resolve_zone(NY))
    assert state and state["kind"] == "nonexistent"
    assert len(state["candidates"]) == 2


def test_ordinary_wall_hour_has_no_ambiguity():
    assert wall_fold_state(datetime(2023, 6, 15, 10, 0), resolve_zone(NY)) is None
    assert wall_fold_state(datetime(1990, 6, 15, 10, 0), resolve_zone("Asia/Shanghai")) is None


def test_wall_pair_carries_fold_state():
    res = resolve_wall_pair(datetime(2023, 11, 5, 1, 30), resolve_zone(NY))
    assert res["fold_state"]["kind"] == "repeated"
    plain = resolve_wall_pair(datetime(2023, 6, 15, 10, 0), resolve_zone(NY))
    assert plain["fold_state"] is None


def test_no_tz_path_has_no_ambiguity_warning():
    """不带 --tz 时不走时区路径，不发本码。"""
    doc = chart("命局排盘", datetime_str="2023-11-05 01:30", gender="男")
    assert "dst_wall_ambiguous" not in _codes(doc)


def _chart_cli(tmp_path, *args: str, rc=0) -> dict:
    """走正式 CLI 路径（时区归一在 main 里装配）。"""
    import json
    import os
    import subprocess
    out = tmp_path / "chart.json"
    env = dict(os.environ, PYTHONUTF8="1", PYTHONIOENCODING="utf-8",
               PYTHONDONTWRITEBYTECODE="1")
    proc = subprocess.run(
        [sys.executable, str(BAZI / "scripts" / "chart.py"), *args,
         "--gender", "男", "-o", str(out)],
        cwd=str(BAZI), capture_output=True, text=True, encoding="utf-8", env=env,
    )
    assert proc.returncode == rc, proc.stderr + proc.stdout
    return json.loads(out.read_text(encoding="utf-8"))


def _run_chart(tmp_path, dt_str: str, tz: str) -> dict:
    return _chart_cli(tmp_path, "--datetime", dt_str, "--tz", tz)


def test_chart_tz_path_warns(tmp_path):
    """带 --tz 的正式路径：告警与两候选都要出现。"""
    doc = _run_chart(tmp_path, "2023-11-05 01:30", NY)
    ti = doc.get("time_input") or {}
    codes = [w["code"] for w in ti.get("warnings") or []]
    assert "dst_wall_ambiguous" in codes
    fold = (ti.get("time_base") or {}).get("dst_fold")
    assert fold and fold["kind"] == "repeated" and len(fold["candidates"]) == 2


def test_chart_nonexistent_hour_warns(tmp_path):
    doc = _run_chart(tmp_path, "2023-03-12 02:30", NY)
    ti = doc.get("time_input") or {}
    assert "dst_wall_ambiguous" in [w["code"] for w in ti.get("warnings") or []]
    assert (ti.get("time_base") or {}).get("dst_fold", {}).get("kind") == "nonexistent"


def test_normal_tz_path_has_no_fold_block(tmp_path):
    """无歧义时不新增 dst_fold 块（默认路径零漂移）。"""
    doc = _run_chart(tmp_path, "2023-06-15 10:00", NY)
    ti = doc.get("time_input") or {}
    assert "dst_fold" not in (ti.get("time_base") or {})
    assert "dst_wall_ambiguous" not in [w["code"] for w in ti.get("warnings") or []]


@pytest.mark.parametrize("stamp,beijing,certainty", [
    ("1988-02-04 23:10", "1988-02-04 22:10", "certain"),
    ("1988-02-04 23:42", "1988-02-04 22:42", "ambiguous"),
    ("1988-02-05 00:05", "1988-02-04 23:05", "certain"),
])
def test_fixed_and_tokyo_share_instant_near_lichun(tmp_path, stamp, beijing, certainty):
    from analyze import analyze

    args = ("--datetime", stamp, "--true-sun", "--longitude", "135")
    fixed = _chart_cli(tmp_path, *args, "--utc-offset", "9")
    tokyo = _chart_cli(tmp_path, *args, "--tz", "Asia/Tokyo")
    base = fixed["time_input"]["time_base"]
    assert base["instant_beijing_datetime"] == beijing and base["local_standard_datetime"] == stamp
    assert base["tz"] is None and base["standard_offset_min"] == 540 and base["dst_min"] == 0
    assert fixed["time_input"]["true_sun"] == tokyo["time_input"]["true_sun"]
    assert fixed["pillars"] == tokyo["pillars"]
    assert fixed["calendar_policy"] == tokyo["calendar_policy"]
    assert fixed["calendar_policy"]["boundary_certainty"] == certainty
    # 用同一瞬间的北京钟面复核年月。真太阳时即使跨日，也不能移动交节点。
    bj = chart("命局排盘", datetime_str=beijing, gender="男")
    for key in ("year", "month"):
        assert fixed["pillars"][key]["ganzhi"] == bj["pillars"][key]["ganzhi"]
    if certainty == "certain":
        runs = analyze(fixed)["dayun"]
        assert runs and runs == analyze(tokyo)["dayun"]


@pytest.mark.parametrize("zone,offset,longitude,args,certainty", [
    ("Asia/Tokyo", "9", "135", ("--date", "1988-02-04", "--hour-branch", "子"), "ambiguous"),
    ("Asia/Tokyo", "9", "135", ("--date", "1988-02-04", "--hour-branch", "亥"), "certain"),
    ("Asia/Kolkata", "5.5", "82.5", ("--date", "1988-02-04", "--hour-branch", "戌"), "ambiguous"),
    ("Asia/Tokyo", "9", "135", ("--date", "2024-12-07"), "ambiguous"),
    ("UTC", "0", "0", ("--date", "2024-02-04", "--hour-branch", "辰"), "ambiguous"),
])
def test_fixed_offset_uses_local_window_for_terms(tmp_path, zone, offset, longitude, args, certainty):
    from input_normalize import birth_side_of_boundary
    from true_solar import equation_of_time_min
    from yishu_core.ganzhi_calendar import qualified_term

    if "--hour-branch" in args:
        # 抵消当日均时差，让真太阳时区间与原始时支一致，单独检验交节候选。
        longitude = str(float(longitude) - equation_of_time_min(datetime.fromisoformat(args[1])) / 4)
    args = (*args, "--true-sun", "--longitude", longitude)
    fixed = _chart_cli(tmp_path, *args, "--utc-offset", offset)
    named = _chart_cli(tmp_path, *args, "--tz", zone)
    assert named["pillars"] == fixed["pillars"]
    assert named["calendar_policy"] == fixed["calendar_policy"]
    assert fixed["calendar_policy"]["boundary_certainty"] == certainty
    if "--hour-branch" in args:
        cutoff = qualified_term(int(args[1][:4]), "立春")["instant"]
        assert birth_side_of_boundary(fixed, cutoff) == birth_side_of_boundary(named, cutoff)
    else:
        assert "hour" not in fixed["pillars"]
        assert fixed["time_input"]["time_base"]["instant_beijing_datetime"] is None


def test_fixed_standard_time_does_not_apply_historical_dst(tmp_path):
    args = ("--datetime", "1988-06-15 10:30", "--true-sun", "--longitude", "120")
    fixed = _chart_cli(tmp_path, *args, "--utc-offset", "8")
    named = _chart_cli(tmp_path, *args, "--tz", "Asia/Shanghai")
    assert "dst_review_cn" in _codes(fixed) and "dst_normalized" not in _codes(fixed)
    assert "dst_normalized" in _codes(named)
    assert fixed["time_input"]["time_base"]["instant_beijing_datetime"] == "1988-06-15 10:30"
    assert named["time_input"]["time_base"]["instant_beijing_datetime"] == "1988-06-15 09:30"


@pytest.mark.parametrize("zone", [("--tz", "Asia/Shanghai"), ("--utc-offset", "8")])
def test_true_sun_branch_requires_clock_when_corrected_window_splits(tmp_path, zone):
    flags = ("--true-sun", "--longitude", "105", *zone)
    raw = ("--date", "2025-02-10", "--hour-branch", "午")
    pending = _chart_cli(tmp_path, *raw, *flags, rc=2)
    status = pending["input_status"]
    assert "pillars" not in pending and pending["error"]["code"] == "pending_supplement"
    assert status["hour_branch"] == "午" and status["requires_confirmation"]
    assert status["candidates"] == ["巳", "午"] and status["representative_time"] is None
    assert "具体时分" in pending["error"]["message"]
    assert any(not w["allow_continue"] for w in status["warnings"])
    for minute, branch in (("12:14", "巳"), ("12:15", "午")):
        exact = _chart_cli(tmp_path, "--datetime", "2025-02-10 " + minute, *flags)
        assert exact["pillars"]["hour"]["branch"] == branch
    assert _chart_cli(tmp_path, *raw)["pillars"]["hour"]["branch"] == "午"


def test_true_sun_checks_both_parts_of_same_day_zi(tmp_path):
    pending = _chart_cli(tmp_path, "--date", "2025-02-10", "--hour-branch", "子",
                         "--true-sun", "--longitude", "105", "--utc-offset", "8", rc=2)
    message = pending["error"]["message"]
    assert "2025-02-09" in message and "2025-02-10" in message
    assert "pillars" not in pending and pending["input_status"]["requires_confirmation"]
