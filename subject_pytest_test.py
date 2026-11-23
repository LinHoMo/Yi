# -*- coding: utf-8 -*-
"""根级分科子进程 runner（第七百九十批）。

## 为什么根级不能单进程混跑两科测试

- `bazi/tests/` 与 `liuyao/tests/` 各有 `__init__.py`，同名顶层包都叫 `tests`；
  两科内核裸包 `yishu_core`（以及 `chart`／`analyze`／`render`）同样同名，
  在同一个 Python 进程内 `sys.modules` 先绑先赢：一科先导入并缓存自己的变体后，
  另一科的专有子模块就会 `ModuleNotFoundError`，调换收集顺序则反向污染。
- 因此根级 `python -m pytest -q` 不直接收集两科原生测试，而是由本文件各起一个
  **独立子进程**分别跑 `pytest bazi` 与 `pytest liuyao`，进程间缓存互不污染；
  main() 式测试仍由 `bridge_test.py` 的子进程桥接，两条隔离路径互不重叠。

## 断言口径

每个分科子进程必须 `rc == 0`，且输出解析到的 `N passed` 必须大于 `MIN_PASSED`。
**为什么下限必须 >0**：空收集（0 个用例）在 pytest 下也可能 rc=0，若只断言退出码，
分科路径失效／测试被全部忽略会被静默放过；`N > 0` 保证该科确实有测试被执行。
"""
from __future__ import annotations

import re
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent

# 分科至少要跑出多少个用例才算有效收集；0 结果 ≠ 通过。
MIN_PASSED = 1

_PASSED_RE = re.compile(r"(\d+)\s+passed")


def _run_subject(subject: str) -> tuple[int, int, float, str]:
    """起子进程跑一科 pytest，返回 (rc, passed 数, 秒数, 合并输出)。"""
    started = time.perf_counter()
    # `-o addopts=` 清掉根 ini 继承的 addopts：实测 ini 注入的 `-q` 会让汇总行
    # （`N passed`）不落捕获流，分科用例数无法解析；显式 `-q` 再由 CLI 传入。
    proc = subprocess.run(
        [sys.executable, "-m", "pytest", subject, "-o", "addopts=", "-q"],
        cwd=str(ROOT),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    elapsed = time.perf_counter() - started
    output = (proc.stdout or "") + (proc.stderr or "")
    match = _PASSED_RE.search(output)
    passed = int(match.group(1)) if match else 0
    return proc.returncode, passed, elapsed, output


def _assert_subject(subject: str) -> None:
    rc, passed, elapsed, output = _run_subject(subject)
    print(f"[{subject}] rc={rc} passed={passed} elapsed={elapsed:.2f}s")
    assert rc == 0, f"{subject} 子进程退出码 {rc}，输出尾部：\n{output[-1500:]}"
    assert passed > MIN_PASSED, (
        f"{subject} 解析到 {passed} 个 passed（下限 {MIN_PASSED}），"
        "疑似空收集，分科路径可能未生效"
    )


def test_bazi_subject_in_subprocess() -> None:
    _assert_subject("bazi")


def test_liuyao_subject_in_subprocess() -> None:
    _assert_subject("liuyao")
