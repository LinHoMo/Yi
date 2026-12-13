# -*- coding: utf-8 -*-
"""独立导出包（`kernel/sync_kernel.py --standalone`）的运行必需数据回归。

背景（全局审计批次）：standalone 只拷 `data/rules`、`data/golden` 与顶层 `data/*.json`，
漏了 `data/solar_terms`（缺表 → 全年份回退 Meeus 近似）与 `data/runtime_tz`
（缺 → 改用系统时区库），也漏了 `data/lunar`／`data/ontology`。这些缺失都是**静默降级**，
不是报错，所以「拷走能跑」并不等于「拷走读数一致」。

判据：
  ① 导出清单与发布包闭包 `devkit/build_release.py` 的 `INCLUDED_DIRS` 中的 data/* 项同源；
  ② 真导出到系统临时目录后，源里存在的运行必需 data 子目录逐个在导出包里；
  ③ 导出包内 `scripts/chart.py --help` rc=0（单目录可运行）。

【跨科只读】本门读六爻源码并把它导出到**系统临时目录**做自检，不往 liuyao/ 写任何文件。
原生 pytest 风格（无 main()）；不进 bridge_test.py 注册表。
"""
from __future__ import annotations

import importlib.util
import os
import subprocess
import sys
import tempfile
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]


def _load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


@pytest.fixture(scope="module")
def mods():
    return (
        _load("_sync_kernel_probe", ROOT / "kernel" / "sync_kernel.py"),
        _load("_build_release_probe", ROOT / "devkit" / "build_release.py"),
    )


def test_export_data_dirs_match_release_closure(mods):
    sync, release = mods
    want = {d.split("/", 1)[1] for d in release.INCLUDED_DIRS if d.startswith("data/")}
    have = set(sync.STANDALONE_DATA_DIRS)
    assert want, "发布闭包里没有 data/* 项＝解析失效（0 结果 ≠ 通过）"
    assert want <= have, f"导出清单漏了发布包必带的 data 子目录：{sorted(want - have)}"


@pytest.mark.parametrize("disc", ["bazi", "liuyao"])
def test_standalone_export_runs_and_carries_data(mods, disc, tmp_path):
    sync, _release = mods
    out = tmp_path / f"{disc}-standalone"
    assert sync.standalone(disc, out) == 0
    src = ROOT / disc
    for sub in sync.STANDALONE_DATA_DIRS:
        if (src / "data" / sub).is_dir():
            assert (out / "data" / sub).is_dir(), f"导出包缺 data/{sub}（会静默降级）"
    env = dict(os.environ, PYTHONUTF8="1", PYTHONIOENCODING="utf-8",
               PYTHONDONTWRITEBYTECODE="1")
    proc = subprocess.run(
        [sys.executable, str(out / "scripts" / "chart.py"), "--help"],
        cwd=str(out), capture_output=True, text=True, encoding="utf-8", env=env,
    )
    assert proc.returncode == 0, proc.stderr + proc.stdout
