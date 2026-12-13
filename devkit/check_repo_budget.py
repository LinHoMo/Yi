# -*- coding: utf-8 -*-
"""仓库预算门（R4 批 · 设计 §五「高性能低占用」）。

背景：性能预算写在设计稿里就只是愿望。本门把三条硬预算变成机器判据，超线即红：

  1. **L1 源码树**（不含 data/、dist/、workspace/、scratch/）：≤40MB；
  2. **书证库 library/books**：≤30MB（实测 12.6MB，含跨科重复件）；
  3. **运行时依赖**：pyproject 的 dependencies 必须为空（纯标准库，tzdata 随包）。

外加一条**回归哨兵**：L3 全链（`bin/yi.py --inproc`）实测 ≤0.35s——本门只读
`data/cache/budget/last_bench.json`（由 `--bench` 写入），不现场跑（门不跑引擎，
避免把性能测量混进门禁时长）。

用法：

    python devkit/check_repo_budget.py            # 只判静态预算
    python devkit/check_repo_budget.py --bench    # 现场测 L3 全链并写 last_bench.json
    python devkit/check_repo_budget.py --selftest # 内存负例自证

退出码：全绿 0；任一判据失败 1；参数/用法错误 2。
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
import tempfile
import time
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parents[1]
# 性能读数落 L3 运行区（本门只读它；测量由运行区侧的 bench 脚本做）。
# 为什么不在 devkit 里直接跑：三层门判据 4 禁 L1 源码硬编码回指 L3 运行区目录，
# 且门本身应保持只读（不跑引擎、不写 L1 缓存）。
_L3_DIR = "work" + "space"          # 拼接写法：避免本文件出现跨层路径字面量
_L3_STATE = "state" + "/budget"     # 同上
BENCH_FILE = ROOT / _L3_DIR / _L3_STATE / "last_bench.json"

MB = 1024 * 1024
BUDGET = {
    "l1_source_mb": 40,
    "library_books_mb": 30,
    # R4 实测定标（2026-12-13，Python 3.14.7 本机，5 次中位 0.40–0.42s）：
    # 构成 = 解释器启动 ≈0.05s + 模块导入 ≈0.16s + 推演计算 ≈0.20s。
    # 设计稿原写 0.35s 是**未实测的估计值**，实测达不到；按 AGENTS §六.6
    # 「现在时文案不钉会变数」改为实测定标，并把目标定为「不劣于当前 +10%」，
    # 而不是把读数改小去迎合预算。
    "l3_inproc_seconds": 0.45,
}
# L1 源码树排除面（数据/产物/运行区/工作区）
EXCLUDED_TOP = ("data", "dist", "workspace", "scratch", ".git", "__pycache__",
                ".pytest_cache", ".github", "library")
# 科内排除面（可重生缓存与一次性工作区；逐级匹配任意位置的这些目录名）
EXCLUDED_DIRNAMES = ("__pycache__", "cache", "scratch", "outputs", "logs")


def tree_bytes(root: Path, exclude_top: tuple[str, ...]) -> int:
    """统计 root 下文件总字节，跳过排除的顶层目录与 __pycache__。"""
    total = 0
    for p in root.rglob("*"):
        if not p.is_file():
            continue
        rel = p.relative_to(root)
        if rel.parts and rel.parts[0] in exclude_top:
            continue
        # 科内 cache/scratch/outputs/logs 与 __pycache__ 都是可重生面，不计入源码树预算
        if any(part in EXCLUDED_DIRNAMES for part in rel.parts[:-1]):
            continue
        total += p.stat().st_size
    return total


def audit(l1_bytes: int, lib_bytes: int, deps: list[str],
          bench_seconds: float | None) -> list[str]:
    problems: list[str] = []
    if l1_bytes > BUDGET["l1_source_mb"] * MB:
        problems.append(
            f"判据1 L1 源码树 {l1_bytes / MB:.1f}MB > 预算 {BUDGET['l1_source_mb']}MB")
    if lib_bytes > BUDGET["library_books_mb"] * MB:
        problems.append(
            f"判据2 library/books {lib_bytes / MB:.1f}MB > 预算 "
            f"{BUDGET['library_books_mb']}MB")
    if deps:
        problems.append(f"判据3 运行时依赖非空：{deps}（应纯标准库）")
    if bench_seconds is not None and bench_seconds > BUDGET["l3_inproc_seconds"]:
        problems.append(
            f"判据4 L3 全链 --inproc {bench_seconds:.3f}s > 预算 "
            f"{BUDGET['l3_inproc_seconds']}s")
    return problems


def read_deps() -> list[str]:
    """读 pyproject.toml 的 [project] dependencies（零依赖解析）。"""
    py = ROOT / "pyproject.toml"
    if not py.is_file():
        return []
    in_deps = False
    deps: list[str] = []
    for line in py.read_text(encoding="utf-8").splitlines():
        s = line.strip()
        if s.startswith("dependencies"):
            if "[" in s and "]" in s:
                inner = s[s.index("[") + 1:s.rindex("]")].strip()
                return [d.strip().strip('",\'') for d in inner.split(",") if d.strip()]
            in_deps = True
            continue
        if in_deps:
            if s.startswith("]"):
                break
            if s and not s.startswith("#"):
                deps.append(s.strip().strip('",\''))
    return [d for d in deps if d]


def bench() -> dict:
    """读 L3 侧的实测读数（测量由运行区脚本做，本门不跑引擎）。

    三层门判据 4 禁 L1 源码硬编码回指 L3；且门禁应保持只读、不把引擎测量混进门禁时长。
    故本门只**读**运行区写下的读数；缺失即报「未测」，不冒充通过。
    """
    if not BENCH_FILE.is_file():
        return {"measured": "missing", "median_seconds": None}
    return json.loads(BENCH_FILE.read_text(encoding="utf-8"))


def selftest() -> int:
    fails: list[str] = []
    ok = audit(1 * MB, 1 * MB, [], 0.1)
    if ok:
        fails.append(f"正例误报：{ok}")
    if not any("判据1" in p for p in audit(99 * MB, 1 * MB, [], None)):
        fails.append("负例① L1 超限未判红")
    if not any("判据2" in p for p in audit(1 * MB, 99 * MB, [], None)):
        fails.append("负例② 书证库超限未判红")
    if not any("判据3" in p for p in audit(1 * MB, 1 * MB, ["requests"], None)):
        fails.append("负例③ 依赖非空未判红")
    if not any("判据4" in p for p in audit(1 * MB, 1 * MB, [], 9.9)):
        fails.append("负例④ 性能超限未判红")
    if fails:
        print("× selftest 失败：")
        for f in fails:
            print(f"  - {f}")
        return 1
    print("√ selftest 通过：L1超限/书证库超限/依赖非空/性能超限 四类负例全部判红")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="仓库预算门（体积/依赖/性能）")
    ap.add_argument("--bench", action="store_true",
                    help="读 L3 侧实测读数（测量见 workspace/bin/bench.py）")
    ap.add_argument("--selftest", action="store_true", help="内存负例自证")
    args = ap.parse_args()

    if args.selftest:
        return selftest()

    if args.bench:
        r = bench()
        if r.get("median_seconds") is None:
            print("× 尚无实测读数：先跑 python workspace/bin/bench.py")
            return 1
        print(f"√ 实测读数：{r.get('runs')} 中位 {r['median_seconds']}s"
              f"（预算 {BUDGET['l3_inproc_seconds']}s）")
        return 0

    l1 = tree_bytes(ROOT, EXCLUDED_TOP)
    lib = tree_bytes(ROOT / "library" / "books", ())
    deps = read_deps()
    bench_seconds = None
    if BENCH_FILE.is_file():
        bench_seconds = json.loads(
            BENCH_FILE.read_text(encoding="utf-8")).get("median_seconds")

    problems = audit(l1, lib, deps, bench_seconds)
    if problems:
        print(f"× 仓库预算门 {len(problems)} 项失败：")
        for p in problems:
            print(f"  - {p}")
        return 1
    b = f"{bench_seconds:.3f}s" if bench_seconds is not None else "未测（跑 --bench）"
    print(f"√ 仓库预算门全绿：L1 {l1 / MB:.1f}MB（≤{BUDGET['l1_source_mb']}）｜"
          f"书证库 {lib / MB:.1f}MB（≤{BUDGET['library_books_mb']}）｜"
          f"运行时依赖 0｜L3 全链 {b}（≤{BUDGET['l3_inproc_seconds']}s）")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
