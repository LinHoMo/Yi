# -*- coding: utf-8 -*-
"""L3 入口 yi.py 八字旗标透传回归（B-1 收口）。

背景：``runtime_template/bin/yi.py`` 一度只转发旧八字旗标，``--tz`` 与
``--boundary`` 在 L3 端到端口径被 argparse 拒绝（rc=2），八字新能力在运行区不可用。
本测试用发布构建器现打一份 bazi 技能包到临时运行区，经 ``yi.py`` 真实子进程跑
chart→analyze→render 链路：

  · ``--tz Asia/Shanghai``（1988-06-15 15:30，中国夏令时窗内）：出盘 rc=0，
    ``time_input.warnings`` 透出 ``dst_normalized``，``time_base`` 记
    ``dst_min=60``／``standard_offset_min=480``；
  · ``--boundary day``（2024-02-04 16:28）：出盘 rc=0，``input_status.warnings``
    透出 ``boundary_day_no_source``，``calendar_policy.boundary=day``；
  · 负例：``--tz`` 与 ``--utc-offset`` 同给——互斥校验留在 chart 侧，yi.py 只透传，
    rc=2 原样上抛。

互斥／校验语义不在 yi.py 另写一套（避免两处口径漂移）；本测试只验透传与警告透出。
原生 pytest 风格（无 main()）；不进 bridge_test.py 注册表。
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import pytest

if sys.stdout.encoding and sys.stdout.encoding.lower() not in ("utf-8", "utf8"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parents[2]
BUILDER = ROOT / "devkit" / "build_release.py"
YI_TEMPLATE = ROOT / "runtime_template" / "bin" / "yi.py"


def _make_workspace(ws: Path) -> None:
    release = ws / "release"
    proc = subprocess.run(
        [sys.executable, str(BUILDER), "--subject", "bazi",
         "--out", str(release), "--allow-outside"],
        capture_output=True, text=True, encoding="utf-8", errors="replace",
    )
    assert proc.returncode == 0, proc.stderr + proc.stdout
    (ws / "bin").mkdir(parents=True)
    (ws / "config").mkdir(parents=True)
    shutil.copyfile(YI_TEMPLATE, ws / "bin" / "yi.py")
    shutil.copytree(release / "bazi-skill", ws / "skills" / "bazi")
    (ws / "config" / "local.json").write_text(
        json.dumps({"skills_dir": "../skills", "out_dir": "out", "logs_dir": "logs"},
                   ensure_ascii=False),
        encoding="utf-8",
    )


def _run_yi(ws: Path, *args: str) -> subprocess.CompletedProcess:
    env = dict(os.environ, PYTHONUTF8="1", PYTHONIOENCODING="utf-8")
    return subprocess.run(
        [sys.executable, str(ws / "bin" / "yi.py"), *args],
        cwd=str(ws), capture_output=True, text=True,
        encoding="utf-8", errors="replace", env=env,
    )


def _latest_chart(ws: Path) -> dict:
    files = sorted((ws / "out").glob("*/bazi_chart.json"),
                   key=lambda p: p.stat().st_mtime)
    assert files, "yi.py 未产出 bazi_chart.json"
    return json.loads(files[-1].read_text(encoding="utf-8"))


def _warning_codes(doc: dict) -> list[str]:
    codes = [w.get("code") for w in doc.get("input_status", {}).get("warnings", [])]
    codes += [w.get("code") for w in doc.get("time_input", {}).get("warnings", [])]
    return codes


@pytest.fixture(scope="module")
def workspace() -> Path:
    ws = Path(tempfile.mkdtemp(prefix="yi-entry-")) / "ws"
    _make_workspace(ws)
    return ws


def test_bazi_tz_passthrough_emits_dst_normalized(workspace: Path) -> None:
    r = _run_yi(workspace, "bazi", "--datetime", "1988-06-15 15:30",
                "--tz", "Asia/Shanghai", "--gender", "男")
    assert r.returncode == 0, r.stderr + r.stdout
    doc = _latest_chart(workspace)
    assert "dst_normalized" in _warning_codes(doc)
    base = doc["time_input"]["time_base"]
    assert base["dst_min"] == 60
    assert base["standard_offset_min"] == 480


def test_bazi_boundary_day_passthrough_emits_warning(workspace: Path) -> None:
    r = _run_yi(workspace, "bazi", "--datetime", "2024-02-04 16:28",
                "--boundary", "day", "--gender", "男")
    assert r.returncode == 0, r.stderr + r.stdout
    doc = _latest_chart(workspace)
    assert "boundary_day_no_source" in _warning_codes(doc)
    assert doc["calendar_policy"]["boundary"] == "day"


def test_bazi_tz_and_utc_offset_mutually_exclusive(workspace: Path) -> None:
    r = _run_yi(workspace, "bazi", "--datetime", "1988-06-15 15:30",
                "--tz", "Asia/Shanghai", "--utc-offset", "8", "--gender", "男")
    assert r.returncode == 2, r.stderr + r.stdout
