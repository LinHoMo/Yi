# -*- coding: utf-8 -*-
"""scratch 滚动预算门（2026-12-13 · R0 治理批）。

背景：scratch/ 是 gitignore 的一次性工作目录（AGENTS.md §三：调试脚本放各科 scratch/），
但 2026-11 实测堆积 12,493 件 / 308MB——批次交付单、探针、门禁日志、venv 抓取件混居，
L1 源码树被过程残留污染。本批按 7 天窗清扫（快照与补记见
workspace/archive/2026-12/scratch-sweep-2026-12-13.json 与 -NOTES.md），本门把
「scratch 是临时的」从纪律变成机器判据，防止再次失控。

判据（纯函数 audit，内存可测；只读 scratch/ 的文件名/大小/mtime，不读内容）：

  1. **件数预算**：scratch 下文件总数 ≤ 200（清扫后基线 16 件）；
  2. **字节预算**：scratch 下文件总字节 ≤ 10 MB（基线 0.65MB）；
  3. **年龄窗口**：任一文件 mtime 距今不得超过 30 天——一次性件 30 天未动即属残留，
     应清理或升格（升格＝迁 dev_tools/library 并在 CHANGELOG 登记，原地留档走
     workspace/archive/ 可逆移动）。

口径：
  - 门只看 scratch/（仓库根），两科各自 scratch/ 由各科 check.py 自治，本门不越界；
  - 预算值是**上限**不是配额：不清空、不强制删除——超线时由人按上述三选一处置；
  - 「0 文件」不豁免判据 3（空 scratch 自然通过，不误报）；
  - mtime 读不了（文件消失竞态）按残留计，不静默放过。

用法：

    python devkit/check_scratch_budget.py            # 实盘扫描
    python devkit/check_scratch_budget.py --selftest # 内存负例自证（不写盘）

退出码：全绿 0；任一判据失败 1；参数/用法错误 2。
"""
from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parents[1]
SCRATCH = ROOT / "scratch"

MAX_FILES = 200
MAX_BYTES = 10 * 1024 * 1024  # 10 MB
MAX_AGE_DAYS = 30

MB = 1024 * 1024


# ---------------------------------------------------------------------------
# 纯函数：给一批文件记录，返回问题明细（内存可测）
# ---------------------------------------------------------------------------

def audit(records: list[tuple[str, int, float]], now: float | None = None) -> list[str]:
    """records: [(相对路径, 字节数, mtime 时间戳)] → 问题明细列表。"""
    problems: list[str] = []
    now = time.time() if now is None else now

    total = sum(size for _, size, _ in records)
    if len(records) > MAX_FILES:
        problems.append(
            f"判据1 件数超预算：scratch 文件 {len(records)} > {MAX_FILES}"
            f"（应清理/归档/升格）")
    if total > MAX_BYTES:
        problems.append(
            f"判据2 字节超预算：scratch 合计 {total / MB:.1f}MB > "
            f"{MAX_BYTES / MB:.0f}MB（应清理/归档/升格）")

    cutoff = now - MAX_AGE_DAYS * 86400
    stale = [(rel, size, mtime) for rel, size, mtime in records if mtime < cutoff]
    if stale:
        shown = ", ".join(f"{rel}({(now - mtime) / 86400:.0f}天)" for rel, _, mtime
                          in sorted(stale, key=lambda r: r[2])[:5])
        more = "" if len(stale) <= 5 else f" 等 {len(stale)} 件"
        problems.append(
            f"判据3 年龄超窗：{len(stale)} 件超过 {MAX_AGE_DAYS} 天未动 → {shown}{more}"
            "（应清理或升格登记）")
    return problems


def scan_disk() -> list[tuple[str, int, float]]:
    """实盘扫描 scratch/；mtime 缺失按 0（残留）计。"""
    records: list[tuple[str, int, float]] = []
    if not SCRATCH.is_dir():
        return records
    for p in SCRATCH.rglob("*"):
        if p.is_file():
            try:
                mtime = p.stat().st_mtime
            except OSError:
                mtime = 0.0
            records.append((p.relative_to(ROOT).as_posix(), p.stat().st_size, mtime))
    return records


def main() -> int:
    ap = argparse.ArgumentParser(description="scratch 滚动预算门（件数/字节/30天年龄窗）")
    ap.add_argument("--selftest", action="store_true", help="内存负例自证（不写盘）")
    args = ap.parse_args()

    if args.selftest:
        now = time.time()
        fresh = now - 86400 * 3          # 3 天前
        old = now - 86400 * 45           # 45 天前
        fails: list[str] = []

        ok = audit([("scratch/a.txt", 100, fresh)], now=now)
        if ok:
            fails.append(f"正例误报：{ok}")

        p1 = audit([f"scratch/v2x_{i}.txt", 100, old] if False else
                   [("scratch/_old.log", 100, old)], now=now)
        if not any("判据3" in p for p in p1):
            fails.append(f"负例①陈旧文件未判红：{p1}")

        p2 = audit([(f"scratch/f{i}.txt", 100, fresh) for i in range(MAX_FILES + 1)],
                   now=now)
        if not any("判据1" in p for p in p2):
            fails.append(f"负例②件数超限未判红：{p2}")

        p3 = audit([("scratch/big.bin", MAX_BYTES + 1, fresh)], now=now)
        if not any("判据2" in p for p in p3):
            fails.append(f"负例③字节超限未判红：{p3}")

        # 0 结果兜底：空 scratch 必须全绿（判据 3 对空集不报）
        if audit([], now=now):
            fails.append("空集语义：空 scratch 不应报任何问题")

        if fails:
            print("× selftest 失败：")
            for f in fails:
                print(f"  - {f}")
            return 1
        print(f"√ selftest 通过：陈旧/件数/字节三类负例全部判红，正例与空集不误伤")
        return 0

    problems = audit(scan_disk())
    if problems:
        print(f"× scratch 预算门 {len(problems)} 项失败：")
        for p in problems:
            print(f"  - {p}")
        print("  处置三选一：删除 / 可逆移 workspace/archive/<日期>/ / 升格入库并登记 CHANGELOG")
        return 1
    records = scan_disk()
    print(f"√ scratch 预算门全绿：{len(records)} 件 / "
          f"{sum(s for _, s, _ in records) / MB:.2f}MB，无超 30 天残留"
          f"（预算 ≤{MAX_FILES} 件 / ≤{MAX_BYTES // MB}MB）")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
