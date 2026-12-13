# -*- coding: utf-8 -*-
"""夏令时切换处的钟面歧义回归（重复时刻／不存在时刻）。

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


def _run_chart(tmp_path, dt_str: str, tz: str) -> dict:
    """走正式 CLI 路径（时区归一在 main 里装配）。"""
    import json
    import os
    import subprocess
    out = tmp_path / "chart.json"
    env = dict(os.environ, PYTHONUTF8="1", PYTHONIOENCODING="utf-8",
               PYTHONDONTWRITEBYTECODE="1")
    proc = subprocess.run(
        [sys.executable, str(BAZI / "scripts" / "chart.py"),
         "--datetime", dt_str, "--gender", "男", "--tz", tz, "-o", str(out)],
        cwd=str(BAZI), capture_output=True, text=True, encoding="utf-8", env=env,
    )
    assert proc.returncode == 0, proc.stderr + proc.stdout
    return json.loads(out.read_text(encoding="utf-8"))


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
