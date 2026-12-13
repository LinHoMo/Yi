# -*- coding: utf-8 -*-
"""L3 性能测量器：测 L3 全链（--inproc）并写读数供 devkit/check_repo_budget.py 读。

为什么测量在 L3 而不在 L1 门里：
  - 三层门判据 4 禁 L1 源码硬编码回指 L3 `workspace/`；
  - 门禁应保持只读，不把引擎测量混进门禁时长。

用法（在运行区根或 bin/ 下均可）：

    python bin/bench.py            # 3 次，写 state/budget/last_bench.json
    python bin/bench.py --runs 5   # 指定次数

退出码：成功 0；测量失败 2。
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
import time
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

WORKSPACE = Path(__file__).resolve().parents[1]
BENCH_FILE = WORKSPACE / "state" / "budget" / "last_bench.json"


def main() -> int:
    ap = argparse.ArgumentParser(description="L3 全链性能测量")
    ap.add_argument("--runs", type=int, default=3, help="测量次数（取中位）")
    args = ap.parse_args()

    entry = WORKSPACE / "bin" / "yi.py"
    if not entry.is_file():
        print(f"× 找不到运行区入口：{entry}")
        return 2

    cmd = [sys.executable, str(entry), "liuyao", "--mode", "manual",
           "--yao", "7,8,9,7,6,8", "--question", "budget-bench", "--inproc"]
    times: list[float] = []
    for i in range(args.runs):
        t0 = time.perf_counter()
        r = subprocess.run(cmd, cwd=str(WORKSPACE), capture_output=True, text=True,
                           encoding="utf-8", errors="replace")
        dt = time.perf_counter() - t0
        if r.returncode != 0:
            print(f"× 第 {i + 1} 次失败 rc={r.returncode}: {r.stderr[-300:]}")
            return 2
        times.append(dt)

    times.sort()
    result = {
        "schema": "yi-budget-bench/1",
        "measured": "l3_inproc_liuyao",
        "runs": [round(t, 4) for t in times],
        "median_seconds": round(times[len(times) // 2], 4),
    }
    BENCH_FILE.parent.mkdir(parents=True, exist_ok=True)
    BENCH_FILE.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n",
                          encoding="utf-8")
    print(f"√ 测量完成：{result['runs']} 中位 {result['median_seconds']}s → "
          f"{BENCH_FILE.relative_to(WORKSPACE).as_posix()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
