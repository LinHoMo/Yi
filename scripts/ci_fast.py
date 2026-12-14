# -*- coding: utf-8 -*-
"""快档 CI 入口（push / PR 触发；Windows cp936 红线环境）。

## 覆盖口径（P1-6 快档清单）

| 快档要求项 | 落点 |
|---|---|
| 冒烟（两科既有 smoke／四段接线） | 两科 `check.py --fast` 内 [2] 冒烟 / 八字 [1][2][3] |
| 四段契约（chart→analyze→narrate→render）两科 | 两科 `check.py --fast` 内 [32]／[28] 分层契约门 |
| 核心 golden 两科 | 两科 `check.py --fast` 内 [8]／[4] 金标准指纹 |
| 两科文档活引用 | 两科 `check.py --fast` 内 [11] doc_refs |
| 两科 CLI 编码红线（cp936） | 两科 `check.py --fast` 内 [20]／[24]（不再重复复跑，witness 随 check 输出） |
| 根文档门 fast | `devkit/check_root_docs_refs.py --fast`（仅扫 docs/*.md） |

## 显式**不**进快档（完整档独有，见 ci_full.py）

案例对齐分下限（tune/holdout）、全测面 [46]/[51]、读数账台、候选池复验、
三级评测对拍、三层同步全量、许可/闭包/分歧注册面、根 pytest、根文档 full。
这些不是被删除，只是改到完整档触发（workflow_dispatch／定时／发布前）。

## 用法

    python scripts/ci_fast.py                  # 跑全部快档步
    python scripts/ci_fast.py --list           # 列清单
    python scripts/ci_fast.py --only ly_fast  # 只跑某步（逗号/空格分隔）
    python scripts/ci_fast.py --stop-on-error  # 一步失败即停（默认跑完全部再汇总）
    python scripts/ci_fast.py --no-cache       # 禁用内容寻址缓存，强制实跑
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ci_common import ROOT, Step, parse_only, run_steps  # noqa: E402

FAST_STEPS: list[Step] = [
    Step(
        id="ly_fast",
        label="六爻快档门禁（--fast：冒烟/golden/契约/文档/编码/静态面；跳过对齐分下限）",
        argv=["-python-", "liuyao/dev_tools/check.py", "--fast"],
        group="学科快档",
        timeout=300,
        parallel_group="fast_readonly",
        cacheable=True,
    ),
    Step(
        id="bz_fast",
        label="八字快档门禁（--fast：四段冒烟/golden/契约/文档/编码/静态面；跳过对齐分下限）",
        argv=["-python-", "bazi/dev_tools/check.py", "--fast"],
        group="学科快档",
        timeout=300,
        parallel_group="fast_readonly",
        cacheable=True,
    ),
    Step(
        id="root_docs_fast",
        label="根文档活引用门 fast（仅 docs/*.md）",
        argv=["-python-", "devkit/check_root_docs_refs.py", "--fast"],
        group="根文档门",
        timeout=120,
        parallel_group="fast_readonly",
        cacheable=True,
    ),
    Step(
        id="reading_pipeline",
        label="阅读流水线门（试点定界重跑一致＋资产四门全绿）",
        argv=["-python-", "devkit/check_reading_pipeline.py"],
        group="根文档门",
        timeout=120,
        parallel_group="fast_readonly",
        cacheable=True,
    ),
    Step(
        id="dsh_plugin",
        label="DSH 插件包门（产物齐备／案例隔离／口径措辞／引擎真跑／负例自证）",
        argv=["-python-", "devkit/check_dsh_plugin.py"],
        group="插件门",
        timeout=600,
        parallel_group="fast_readonly",
        cacheable=True,
    ),
    Step(
        id="holdout_vectors",
        label="holdout 共享向量导出面（白名单／禁出字段／零用例；dry-run 不写盘）",
        argv=["-python-", "devkit/export_holdout_vectors.py", "--check"],
        group="插件门",
        timeout=180,
        parallel_group="fast_readonly",
        cacheable=True,
    ),
]


def main() -> int:
    ap = argparse.ArgumentParser(description="快档 CI 入口（push/PR；Windows）")
    ap.add_argument("--only", help="只跑指定步 id（逗号/空格分隔；对不上即退出 2）")
    ap.add_argument("--list", action="store_true", help="列出快档步清单后退出")
    ap.add_argument("--stop-on-error", action="store_true", help="一步失败即停止")
    ap.add_argument("--no-cache", action="store_true", help="禁用内容寻址缓存，强制实跑")
    args = ap.parse_args()

    if args.list:
        for s in FAST_STEPS:
            print(f"{s.id:<22} {s.group:<10} {s.label}")
        return 0

    only = parse_only(["--only", args.only] if args.only else [])
    return run_steps(FAST_STEPS, only=only, stop_on_error=args.stop_on_error,
                     use_cache=not args.no_cache)


if __name__ == "__main__":
    raise SystemExit(main())
