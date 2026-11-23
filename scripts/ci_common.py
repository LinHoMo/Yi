# -*- coding: utf-8 -*-
"""CI 两层入口的共享运行器（P1-6：快档＋完整档，本地与 CI 同一套口径）。

口径纪律（AGENTS.md §一）：
  · 本模块只做**编排**（串步、计时、汇总 rc），不实现任何判据；门/测试全部调用既有
    dev_tools／eval／devkit 脚本，不在此复制第二份。
  · 快档/完整档的差别只是「何时跑」分层：不删门、不放宽判据（见 scripts/ci_fast.py
    与 scripts/ci_full.py 的清单）。
  · 中文 CLI 编码守卫（AGENTS.md §四.9）写在入口文件自身；子进程默认带 PYTHONUTF8=1。

用法见 ci_fast.py / ci_full.py 的 --help。
"""
from __future__ import annotations

import os
import subprocess
import sys
import time
from dataclasses import dataclass
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parents[1]


@dataclass(frozen=True)
class Step:
    id: str                 # 稳定短名（--only 选择用）
    label: str             # 人读说明
    argv: list[str]         # 相对仓根的命令（解释器占位用 "-python-"，运行期替换）
    group: str = ""         # 分层分组名（对照表用）
    timeout: int = 600      # 单步超时帽（秒）；超时记 rc=124


def _resolve_argv(argv: list[str]) -> list[str]:
    return [sys.executable if a == "-python-" else a for a in argv]


def run_steps(steps: list[Step], *, only: set[str] | None = None,
              stop_on_error: bool = False) -> int:
    """串行跑清单；返回 0 全绿，否则 1。

    - only：只跑给定 id 子集；给了对不上的 id 即退出码 2（不假绿）。
    - stop_on_error：一步失败即停；默认跑完全部步再汇总（与现有 CI 同口径：
      后续步仍执行，job 末尾按汇总 rc 判红）。
    """
    if only is not None:
        known = {s.id for s in steps}
        unknown = sorted(only - known)
        if unknown:
            print(f"× --only 认不出这些步：{unknown}\n可用步：{sorted(known)}")
            return 2
        run_list = [s for s in steps if s.id in only]
    else:
        run_list = list(steps)

    env = dict(os.environ)
    env["PYTHONUTF8"] = "1"

    results: list[tuple[Step, int, float]] = []
    t0_all = time.perf_counter()
    for s in run_list:
        print("\n" + "=" * 72)
        print(f"▶ [{s.id}] {s.label}")
        print(f"  命令：{' '.join(_resolve_argv(s.argv))}")
        print("=" * 72, flush=True)
        t0 = time.perf_counter()
        try:
            proc = subprocess.run(
                _resolve_argv(s.argv), cwd=str(ROOT), env=env,
                timeout=s.timeout, check=False,
            )
            rc = proc.returncode
        except subprocess.TimeoutExpired:
            rc = 124
            print(f"× 步超时：超过 {s.timeout}s 未返回（TimeoutExpired）")
        elapsed = time.perf_counter() - t0
        results.append((s, rc, elapsed))
        mark = "√" if rc == 0 else "×"
        print(f"  {mark} [{s.id}] rc={rc}  耗时 {elapsed:.1f}s")
        if rc != 0 and stop_on_error:
            print(f"\n× 按 --stop-on-error 在第一步失败处停止：{s.id}")
            break

    total = time.perf_counter() - t0_all
    print("\n" + "#" * 72)
    print(f"{'步':<28}{'rc':>5} {'耗时(s)':>10}  说明")
    print("-" * 72)
    for s, rc, elapsed in results:
        print(f"{s.id:<28}{rc:>5} {elapsed:>10.1f}  {s.label}")
    print("-" * 72)
    bad = [(s, rc) for s, rc, _ in results if rc != 0]
    print(f"合计 {len(results)} 步；失败 {len(bad)} 步；总耗时 {total:.1f}s")
    if bad:
        for s, rc in bad:
            print(f"  × {s.id}（rc={rc}）：{s.label}")
        return 1
    print("全部步骤通过。")
    return 0


def parse_only(argv: list[str]) -> set[str] | None:
    """从 --only a,b 解析子集；无该参数返回 None。"""
    if "--only" not in argv:
        return None
    i = argv.index("--only")
    raw = argv[i + 1] if i + 1 < len(argv) else ""
    return {tok.strip() for tok in raw.replace(",", " ").split() if tok.strip()}
