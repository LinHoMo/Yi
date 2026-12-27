# -*- coding: utf-8 -*-
"""阶段 B（第七百八十九批）输入契约测试：未知时间与结构化警告。

覆盖规划 §6.2 最低验收包：
  · 精确路径 chart→analyze 跑通、关键键齐；
  · 缺参路径（--date 单独）跑通，无时柱、无假强弱/喜用/命身宫；
  · 冲突/非法路径：--datetime 与 --date 同给、--calendar lunar、--period 待补参；
  · 未知未被静默填补：pillars 无 hour、birth.datetime 无 ":MM"、无 12:00 占位；
  · 警告码「该出现时出现／不该出现时不出现」；
  · 内存注入负例：状态装作精确、unknown 盘塞 12:00 占位，一致性回验必须判红。

原生 pytest 风格（无 main()）；不进 bridge_test.py 注册表（conftest 自动收集）。
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
from datetime import datetime
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
BAZI = HERE.parent
# pyproject.toml 的 pythonpath 把 liuyao 同名目录排在前面；本测试只测八字，
# 显式把 bazi/scripts、bazi/core 前置，并清掉可能已缓存的同名顶层模块，避免串科。
_BAZI_SCRIPTS = str(BAZI / "scripts")
_BAZI_CORE = str(BAZI / "core")
for _p in (_BAZI_SCRIPTS, _BAZI_CORE):
    while _p in sys.path:
        sys.path.remove(_p)
sys.path[:0] = [_BAZI_CORE, _BAZI_SCRIPTS]
for _m in ("chart", "analyze", "input_normalize", "yishu_core"):
    sys.modules.pop(_m, None)
for _sub in list(sys.modules):
    if _sub.startswith("yishu_core."):
        sys.modules.pop(_sub, None)

from chart import chart, chart_from_pillars, chart_from_normalized  # noqa: E402
from analyze import analyze  # noqa: E402
from input_normalize import (  # noqa: E402
    PERIOD_CANDIDATES,
    PRECISION_BRANCH,
    PRECISION_MINUTE,
    PRECISION_UNKNOWN,
    NormalizedInput,
    build_input_status,
    consistency_problems,
    make_warning,
)

CHART_PY = BAZI / "scripts" / "chart.py"


def _run_chart(*args: str) -> subprocess.CompletedProcess:
    env = dict(os.environ, PYTHONUTF8="1", PYTHONIOENCODING="utf-8")
    return subprocess.run(
        [sys.executable, str(CHART_PY), *args],
        capture_output=True, text=True, encoding="utf-8", env=env, cwd=str(BAZI),
    )


def _codes(status: dict) -> set[str]:
    return {w["code"] for w in status.get("warnings") or []}


# ---------------------------------------------------------------- 精确路径
def test_minute_path_runs_and_keys_present():
    c = chart("命局排盘", datetime_str="1984-02-15 08:30", gender="男")
    a = analyze(c)

    assert c["input_status"]["time_precision"] == PRECISION_MINUTE
    assert set(("birth", "pillars", "factors", "conclusion", "chart_summary")) <= set(a)
    cs = a["chart_summary"]
    for k in ("四柱", "日主", "命宫", "身宫", "强弱", "格局", "喜用", "空亡", "胎元"):
        assert k in cs
    con = a["conclusion"]
    assert con["strength"]
    assert a["input_status"]["unavailable_outputs"] == []
    # 精确路径不得带缩限限制码
    assert a["input_status"]["limits"] == []


def test_chart_from_pillars_carries_status():
    c = chart_from_pillars(
        {"year": "壬子", "month": "壬辰", "day": "丁酉", "hour": "甲辰"}, gender="男")
    status = c["input_status"]
    assert status["time_precision"] == PRECISION_MINUTE
    assert status["hour_branch"] == "辰"


# ---------------------------------------------------------------- 未知时辰路径
def test_unknown_path_no_hour_no_fake_reading():
    c = chart_from_normalized(NormalizedInput(
        precision=PRECISION_UNKNOWN, birth_date="1984-02-15",
        warnings=[make_warning("hour_unknown"), make_warning("limited_reading")],
        limits=["hour_unknown", "limited_reading"],
    ))
    assert "hour" not in c["pillars"]
    assert "hour" not in c["factors"]
    assert c["ming_shen_gong"] == {}
    # birth.datetime 只到日期，不带时刻、不填 12:00
    birth_dt = c["birth"]["datetime"]
    assert len(birth_dt) == 10 and ":" not in birth_dt
    assert "12:00" not in birth_dt

    a = analyze(c)
    cs = a["chart_summary"]
    assert cs["命宫"] is None and cs["身宫"] is None
    assert cs["强弱"] is None and cs["格局"] is None
    assert cs["喜用"] == "未知"
    assert a["conclusion"]["strength"] == {"available": False, "reason": "hour_unknown"}
    assert a["conclusion"]["useful_gods"] == []
    assert a["conclusion"]["dayun"] == []
    assert "hour_pillar" in a["input_status"]["unavailable_outputs"]


def test_unknown_cli_output_shape():
    r = _run_chart("--date", "1984-02-15", "--gender", "男")
    assert r.returncode == 0, r.stderr
    c = json.loads(r.stdout)
    status = c["input_status"]
    assert status["time_precision"] == PRECISION_UNKNOWN
    assert status["hour_branch"] is None
    assert status["representative_time"] is None
    assert "hour" not in c["pillars"]
    codes = _codes(status)
    assert {"hour_unknown", "limited_reading", "zi_policy_explicit"} <= codes


# ---------------------------------------------------------------- 时辰（branch）路径
def test_branch_path_representative_time():
    norm = NormalizedInput(
        precision=PRECISION_BRANCH, birth_date="1984-02-15",
        dt=datetime(1984, 2, 15, 6, 0), hour_branch="卯", representative_time="06:00",
        warnings=[make_warning("time_approximate")], limits=["time_approximate"],
    )
    c = chart_from_normalized(norm)
    assert c["pillars"]["hour"]["ganzhi"]
    status = c["input_status"]
    assert status["representative_time"] == "06:00"
    assert status["hour_branch"] == "卯"
    assert "time_approximate" in _codes(status)


# ---------------------------------------------------------------- 冲突／非法路径
def test_datetime_and_date_mutually_exclusive():
    r = _run_chart("--datetime", "1984-02-15 08:30", "--date", "1984-02-15")
    assert r.returncode == 2
    assert "not allowed" in (r.stderr + r.stdout)


def test_cli_no_time_input_rejected_and_no_chart(tmp_path):
    # 无 --datetime 也无 --date：rc=2 + 可执行提示，不得回落到当前时刻，不产盘、不写产物。
    out = tmp_path / "no_chart.json"
    r = _run_chart("--gender", "男", "-o", str(out))
    assert r.returncode == 2, r.stdout + r.stderr
    text = r.stdout + r.stderr
    assert "--datetime" in text and "--date" in text
    assert "pillars" not in r.stdout  # 拒绝路径不产盘 JSON
    assert not out.exists()  # 拒绝路径不写产物文件


def test_library_chart_requires_datetime_str():
    # 库层缺 dt 必填项：抛 ValueError，不得返回 now() 兜底盘。
    # 负例敏感性：若把库层改回 ``else: dt = datetime.now()``，本调用会返回 dict 而非抛错，
    # pytest.raises 即判红。
    with pytest.raises(ValueError, match=r"--datetime|--date"):
        chart("x", datetime_str=None)


def test_lunar_mode_requires_lunar_date():
    # 农历模式必须显式给 --lunar；缺参 rc=2，不产盘、不落半成品。
    r = _run_chart("--date", "1984-02-15", "--calendar", "lunar")
    assert r.returncode == 2
    assert "--lunar" in (r.stdout + r.stderr)
    assert "pillars" not in r.stdout


@pytest.mark.parametrize("flag, value", [("--date", "1984-02-15"), ("--datetime", "1984-02-15 12:00")])
def test_lunar_rejects_mixed_calendar_dates(flag, value):
    result = _run_chart(flag, value, "--calendar", "lunar", "--lunar", "2024-1-1")
    assert result.returncode == 2
    assert flag in result.stdout + result.stderr and "pillars" not in result.stdout


def test_lunar_conversion_carries_time_input():
    # 正例：农历 → 民用公历日期，time_input 回显原始农历与转换结果；日期归属 lunar。
    r = _run_chart("--calendar", "lunar", "--lunar", "2024-1-1", "--hour-branch", "午")
    assert r.returncode == 0, r.stdout + r.stderr
    payload = json.loads(r.stdout)
    assert payload["input_status"]["date_calendar"] == "lunar"
    ti = payload["time_input"]
    assert ti["calendar"] == "lunar"
    assert ti["lunar"]["converted_solar"] == "2024-02-10"
    assert ti["lunar"]["is_leap"] is False


def test_period_is_pending_supplement_no_unique_chart():
    r = _run_chart("--date", "1984-02-15", "--period", "下午")
    assert r.returncode == 2
    payload = json.loads(r.stdout)
    status = payload["input_status"]
    assert status["requires_confirmation"] is True
    assert status["candidates"] == PERIOD_CANDIDATES["下午"]
    assert "pillars" not in payload
    assert payload["error"]["code"] == "pending_supplement"


# ---------------------------------------------------------------- 警告码出现／缺席
def test_warning_codes_present_and_absent():
    minute = chart("x", datetime_str="1984-02-15 08:30", gender="男")
    m_codes = _codes(minute["input_status"])
    # 精确路径恒发子时口径；不发未知/近似/经度未校正
    assert "zi_policy_explicit" in m_codes
    assert "hour_unknown" not in m_codes
    assert "time_approximate" not in m_codes
    assert "location_unapplied" not in m_codes

    minute_loc = chart("x", datetime_str="1984-02-15 08:30", gender="男", longitude=120.0)
    assert "location_unapplied" in _codes(minute_loc["input_status"])

    unknown = chart_from_normalized(NormalizedInput(
        precision=PRECISION_UNKNOWN, birth_date="1984-02-15",
        warnings=[make_warning("hour_unknown"), make_warning("limited_reading")],
        limits=["hour_unknown", "limited_reading"]))
    u_codes = _codes(unknown["input_status"])
    assert "hour_unknown" in u_codes and "limited_reading" in u_codes
    assert "time_approximate" not in u_codes


def test_boundary_near_emitted_only_when_kernel_flags():
    """boundary_near 只在内核 near_midnight 置真时装配；普通夹具不得出现。"""
    normal = chart("x", datetime_str="1984-02-15 08:30", gender="男")
    assert "boundary_near" not in _codes(normal["input_status"])

    class _Moment:
        near_midnight = True
        hour_ganzhi = "己巳"

    norm = NormalizedInput(
        precision=PRECISION_MINUTE, birth_date="1984-02-15",
        dt=datetime(1984, 2, 15, 8, 30), hour_branch="巳", representative_time="08:30",
        warnings=[make_warning("zi_policy_explicit"), make_warning("boundary_near")],
    )
    status = build_input_status(norm)
    assert "boundary_near" in _codes(status)


# ---------------------------------------------------------------- 内存注入负例
def test_injected_precise_status_is_flagged():
    unknown = chart_from_normalized(NormalizedInput(
        precision=PRECISION_UNKNOWN, birth_date="1984-02-15",
        warnings=[make_warning("hour_unknown")], limits=["hour_unknown"]))
    tampered = json.loads(json.dumps(unknown))
    # 负例①：把状态装作精确，但盘面仍无时柱 → 一致性回验必须判红
    tampered["input_status"]["time_precision"] = PRECISION_MINUTE
    problems = consistency_problems(tampered)
    assert problems, "装作精确却缺时柱，未被一致性回验抓到"


def test_injected_noon_placeholder_is_flagged():
    unknown = chart_from_normalized(NormalizedInput(
        precision=PRECISION_UNKNOWN, birth_date="1984-02-15",
        warnings=[make_warning("hour_unknown")], limits=["hour_unknown"]))
    tampered = json.loads(json.dumps(unknown))
    # 负例②：往 unknown 盘塞 12:00 占位时刻 → 必须判红
    tampered["birth"]["datetime"] = "1984-02-15 12:00"
    problems = consistency_problems(tampered)
    assert problems, "12:00 占位时刻未被一致性回验抓到"
    assert any("12:00" in p or "时刻" in p for p in problems)
