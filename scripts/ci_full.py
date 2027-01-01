# -*- coding: utf-8 -*-
"""完整档 CI 入口（workflow_dispatch 手动 ＋ 定时每周 ＋ 发布前 tag/release）。

## 覆盖口径（P1-6 完整档清单；是快档的超集，不删任何门）

- 两科 `--full`／全量门禁：案例对齐分下限（tune/holdout）、全测面 [46]/[51]、
  古籍回归与外部集、账台全量对拍。
- 读数账台：`readout_ledger.py` 全量（登记值 vs HEAD 重放值）。
- 候选池复验：两科候选池挖掘、复验与开放池只读检查（见 `--list` 的 C 组）。
- 两科规则书证复核，八字覆盖台账 reconcile/selftest 与 verdict 文本逐字回验。
- 三层同步全量：kernel/devkit 同源 --check、三层物理边界 --full、调候/纳音表同步。
- 许可/闭包/分歧注册面全量：许可登记、发布包闭包、流派分歧注册面、流派索引。
- 三级评测对拍：两科 `eval/tiered_eval.py --split all`（L0 否决/L1 古籍对齐/L2 措辞卫生）。
- 事件研究合成检验：同题背景、非线性分层对照与六爻首次回复的多期限估计。
- 根文档门 full（docs/*.md ＋ 根 README/NOTICE/LICENSE）；根 pytest 全量。

## 用法

    python scripts/ci_full.py                  # 跑全部完整档步
    python scripts/ci_full.py --list
    python scripts/ci_full.py --only bz_full,ledger
    python scripts/ci_full.py --stop-on-error
    python scripts/ci_full.py --no-cache       # 禁用内容寻址缓存，强制实跑
"""
from __future__ import annotations

import argparse
import sys
from dataclasses import replace
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ci_common import Step, parse_only, run_steps  # noqa: E402
from ci_fast import FAST_STEPS  # noqa: E402

# 完整档是快档真超集：共用同一组 Step 对象，避免两份清单各自漂移。
FULL_STEPS: list[Step] = list(FAST_STEPS) + [
    # ── A. 两科全量门禁 ────────────────────────────────────────────────
    Step(
        id="ly_full",
        label="六爻全量门禁（不带 --fast：tune/holdout 对齐分下限＋外部集＋[51] 全测面）",
        argv=["-python-", "liuyao/dev_tools/check.py"],
        group="A 两科全量门禁",
        timeout=600,
        cacheable=True,
    ),
    Step(
        id="bz_full",
        label="八字全量门禁（--full：[46] 全测面 *_test.py ＋ [7] 对齐分下限）",
        argv=["-python-", "bazi/dev_tools/check.py", "--full"],
        group="A 两科全量门禁",
        timeout=900,
        cacheable=True,
    ),

    # ── B. 读数账台全量 ────────────────────────────────────────────────
    Step(
        id="ledger",
        label="读数账台全量（登记值 vs HEAD 重放值；含两科评测与外部集）",
        argv=["-python-", "liuyao/dev_tools/readout_ledger.py"],
        group="B 读数账台",
        timeout=900,
    ),

    # ── C. 候选池复验（沿用现有 CI 命令与旗标，只读/--check/--verify）─────
    Step("cand_yilin", "易林候选池复验",
         ["-python-", "liuyao/dev_tools/verify_yilin_candidates.py"], "C 候选池复验", 300),
    Step("cand_bushi", "卜筮正宗候选池复验",
         ["-python-", "liuyao/dev_tools/verify_bushi_candidates.py"], "C 候选池复验", 300),
    Step("cand_bushi_paiyan", "卜筮排演候选池复验",
         ["-python-", "liuyao/dev_tools/verify_bushi_paiyan_candidates.py"], "C 候选池复验", 300),
    Step("cand_open_yilin", "易林开放池复验",
         ["-python-", "liuyao/dev_tools/open_yilin_candidates.py", "--verify"], "C 候选池复验", 300),
    Step("cand_open_bushi", "卜筮开放池复验",
         ["-python-", "liuyao/dev_tools/open_bushi_candidates.py", "--verify"], "C 候选池复验", 300),
    Step("cand_mine_qianli", "千里命稿候选池对拍",
         ["-python-", "bazi/dev_tools/mine_qianli_candidates.py", "--check"], "C 候选池复验", 300),
    Step("cand_verify_qianli", "千里命稿候选池复验",
         ["-python-", "bazi/dev_tools/verify_qianli_candidates.py"], "C 候选池复验", 300),
    Step("cand_mine_dts", "滴天髓候选挖掘 --check",
         ["-python-", "bazi/dev_tools/mine_dts_candidates.py", "--check"], "C 候选池复验", 300),
    Step("cand_verify_dts", "滴天髓候选复验",
         ["-python-", "bazi/dev_tools/verify_dts_candidates.py"], "C 候选池复验", 300),
    Step("cand_mine_shenfeng", "神峰候选挖掘 --check",
         ["-python-", "bazi/dev_tools/mine_shenfeng_candidates.py", "--check"], "C 候选池复验", 300),
    Step("cand_verify_shenfeng", "神峰候选复验",
         ["-python-", "bazi/dev_tools/verify_shenfeng_candidates.py"], "C 候选池复验", 300),
    Step("cand_open_bazi", "八字开放候选池复验",
         ["-python-", "bazi/dev_tools/open_candidate_pools.py", "--verify"], "C 候选池复验", 300),
    Step("cand_build_dts_manual", "滴天髓人工候选构建 --check",
         ["-python-", "bazi/dev_tools/build_dts_manual_candidates.py", "--check"], "C 候选池复验", 300),
    Step("cand_verify_dts_manual", "滴天髓人工候选复验",
         ["-python-", "bazi/dev_tools/verify_dts_manual_candidates.py"], "C 候选池复验", 300),
    Step("cand_strength_probe", "八字书强度探针自检",
         ["-python-", "bazi/dev_tools/book_strength_probe.py", "--selftest"], "C 候选池复验", 300),
    Step("cand_build_yingqi", "卜筮正宗应期候选构建 --check",
         ["-python-", "liuyao/dev_tools/build_bushi_yingqi_candidates.py", "--check"], "C 候选池复验", 300),
    Step("cand_verify_yingqi", "卜筮正宗应期候选复验",
         ["-python-", "liuyao/dev_tools/verify_bushi_yingqi_candidates.py"], "C 候选池复验", 300),
    Step("cand_open_yingqi", "应期开放池复验",
         ["-python-", "liuyao/dev_tools/open_bushi_yingqi_candidates.py", "--verify"], "C 候选池复验", 300),
    Step("cand_yingqi_order", "应期次序探针自检",
         ["-python-", "liuyao/dev_tools/yingqi_order_probe.py", "--selftest"], "C 候选池复验", 300),

    # ── D. 两科书源对齐门 ──────────────────────────────────────────────
    Step("bz_rule_evidence", "八字执行规则与原文定位复核",
         ["-python-", "bazi/dev_tools/check_rule_evidence.py"], "D 书源对齐", 120),
    Step("bz_rule_evidence_selftest", "八字规则书证负例自证",
         ["-python-", "bazi/dev_tools/check_rule_evidence.py", "--selftest"], "D 书源对齐", 120),
    Step("ly_rule_evidence", "六爻执行规则与原文定位复核",
         ["-python-", "liuyao/dev_tools/check_rule_evidence.py"], "D 书源对齐", 120),
    Step("ly_rule_evidence_selftest", "六爻规则书证负例自证",
         ["-python-", "liuyao/dev_tools/check_rule_evidence.py", "--selftest"], "D 书源对齐", 120),
    Step("book_coverage_reconcile", "八字书源覆盖台账对账",
         ["-python-", "bazi/dev_tools/book_coverage.py", "--reconcile"], "D 书源对齐", 300),
    Step("book_coverage_selftest", "八字书源覆盖台账负例自证",
         ["-python-", "bazi/dev_tools/book_coverage.py", "--selftest"], "D 书源对齐", 300),
    Step("verdict_text", "八字 verdicts 文本逐字回验",
         ["-python-", "bazi/dev_tools/check_verdict_text.py"], "D 书源对齐", 300),
    Step("verdict_text_selftest", "八字 verdict 文本门负例自证",
         ["-python-", "bazi/dev_tools/check_verdict_text.py", "--selftest"], "D 书源对齐", 300),
    # 817 批补挂：这两个 `--reconcile` 的 docstring 一直写着「挂 CI root-gates」，而 root-gates
    # 已随 558 批下线，此后**没有任何 CI 入口调用它们**——文档说的和 CI 做的不一致（AGENTS §六.3）。
    # 两件都是 CAPABILITY ③ 的声明↔现场复算，属同一层，故与书源对齐同组。
    Step("collate_reconcile", "跨版本对勘报表 ↔ CAPABILITY③ 台账对账",
         ["-python-", "bazi/dev_tools/cross_version_collate.py", "--reconcile"], "D 书源对齐", 300),
    Step("sanming_diff_reconcile", "三命通会章节级 diff ↔ CAPABILITY③ 现场复算（k=20 尺）",
         ["-python-", "bazi/dev_tools/diff_siku_sanming.py", "--reconcile"], "D 书源对齐", 600),

    # ── E. 三层同步全量 ────────────────────────────────────────────────
    Step("kernel_sync", "内核同源 --check（kernel/ 唯一真源；两科 core 是产物）",
         ["-python-", "kernel/sync_kernel.py", "--check"], "E 三层同步", 300),
    Step("devkit_sync", "门禁同源 --check（devkit/ 唯一真源；两科共享门是产物）",
         ["-python-", "devkit/sync_devkit.py", "--check"], "E 三层同步", 300),
    Step("three_layers", "三层物理边界门 --full（L1 源码/L2 发布面/L3 运行区）",
         ["-python-", "devkit/check_three_layers.py", "--full"], "E 三层同步", 300),
    Step("sync_tiaohou", "调候表 data↔引擎同步 --check",
         ["-python-", "bazi/dev_tools/sync_tiaohou_engine.py", "--check"], "E 三层同步", 300),
    Step("sync_nayin", "纳音取象表 data↔内核同步 --check --selftest",
         ["-python-", "bazi/dev_tools/sync_nayin_engine.py", "--check", "--selftest"], "E 三层同步", 300),

    # ── F. 许可／闭包／分歧注册面／流派索引 ────────────────────────────
    Step("release_candidate_selftest", "发行阻断项逐一复验",
         ["-python-", "devkit/release_candidate.py", "--selftest"], "F 注册面", 120),
    Step("build_release_selftest", "发布构建器负例自证＋可复现构建（含交付闭包）",
         ["-python-", "devkit/build_release.py", "--selftest"], "F 注册面", 300),
    Step("licenses", "书证转录本许可登记面全量对拍",
         ["-python-", "devkit/check_source_licenses.py"], "F 注册面", 300),
    Step("licenses_selftest", "许可门负例自证",
         ["-python-", "devkit/check_source_licenses.py", "--selftest"], "F 注册面", 300),
    Step("closure", "发布包 references 闭包门 --check",
         ["-python-", "devkit/check_release_closure.py", "--check"], "F 注册面", 300),
    Step("closure_selftest", "闭包门负例自证",
         ["-python-", "devkit/check_release_closure.py", "--selftest"], "F 注册面", 300),
    Step("release_sources", "发布包受保护书源/本机路径扫描（unknown/declared 原文 0 混入）",
         ["-python-", "devkit/check_release_sources.py"], "F 注册面", 300),
    Step("release_sources_selftest", "发布包书源/卫生扫描门负例自证",
         ["-python-", "devkit/check_release_sources.py", "--selftest"], "F 注册面", 300),
    Step("divergence", "流派/异说注册面跨科对拍",
         ["-python-", "devkit/check_divergence_registry.py"], "F 注册面", 300),
    Step("divergence_selftest", "分歧注册面负例自证",
         ["-python-", "devkit/check_divergence_registry.py", "--selftest"], "F 注册面", 300),
    Step("school_index", "流派索引 --check（索引与真源逐字节一致）",
         ["-python-", "devkit/build_school_index.py", "--check"], "F 注册面", 300),
    Step("school_index_selftest", "流派索引负例自证",
         ["-python-", "devkit/build_school_index.py", "--selftest"], "F 注册面", 300),

    # ── G. 三级评测对拍（L0/L1/L2；非现实命中率）────────────────────────
    Step("paired_scores_selftest", "两科同集合配对统计与不可比输入拒绝",
         ["-python-", "devkit/paired_scores.py", "--selftest"], "G 三级评测", 120),
    Step("math_materials", "两科模型说明与研究工具漏件反例",
         ["-python-", "devkit/research_status.py", "--selftest"], "G 三级评测", 120),
    Step("event_pilot", "按科检验事件研究候选的合成输入覆盖与弃权",
         ["-python-", "devkit/research/event_pilot.py", "--selftest", "--json"], "G 三级评测", 120),
    Step("availability_probe", "分科检验资料可用性造成的假增益与结构值正对照",
         ["-python-", "-B", "devkit/research/availability_probe.py", "--selftest", "--json"], "G 三级评测", 120),
    Step("birth_control", "八字原始出生信息对照的代理反例与结构正对照",
         ["-python-", "-B", "devkit/research/birth_control.py", "--selftest", "--json"], "G 三级评测", 120),
    Step("strong_background", "两科改用全部登记背景后的结构增量与背景遗漏诊断",
         ["-python-", "-B", "devkit/research/strong_background.py", "--selftest", "--json"], "G 三级评测", 120),
    Step("transport", "两科留一来源重训的全局隔离、覆盖与同题对照",
         ["-python-", "-B", "devkit/research/transport.py", "--selftest", "--json"], "G 三级评测", 120),
    Step("confirmation", "分科复核事前冻结的背景对照、失访边界与增量阈值",
         ["-python-", "-B", "devkit/research/confirmation.py", "--selftest", "--json"], "G 三级评测", 120),
    Step("clock_audit", "八字分日口径与时刻不确定性边界",
         ["-python-", "devkit/research/calendar_sensitivity.py", "--selftest", "--json"], "G 三级评测", 120),
    Step("blind_assignment", "盲辨独立与分块限额分配的精确上尾、破盲及缺答拒绝",
         ["-python-", "devkit/research/blind_assignment.py", "--selftest", "--json"], "G 三级评测", 120),
    Step("motion_math", "六爻动静的一阶效应、纯交互、零方差与缺格",
         ["-python-", "devkit/research/motion_effects.py", "--selftest"], "G 三级评测", 120),
    Step("kinship", "六爻六亲参照变换与取用次序的穷举核对",
         ["-python-", "-B", "devkit/research/kinship.py", "--selftest", "--json"], "G 三级评测", 120),
    Step("background_model", "背景对照拟合和时间隔离",
         ["-python-", "devkit/research/background.py", "--selftest"], "G 三级评测", 120),
    Step("nonlinear", "两科背景精确分层及结构增量反例",
         ["-python-", "devkit/research/nonlinear.py", "--selftest", "--json"], "G 三级评测", 120),
    Step("horizon", "六爻首次回复的多期限估计与删失边界",
         ["-python-", "devkit/research/horizon.py", "--selftest", "--json"], "G 三级评测", 120),
    Step("forecast_audit", "同题配对、补位、缺失界与非法时间拒绝",
         ["-python-", "devkit/research/forecast_audit.py", "--selftest"], "G 三级评测", 120),
    Step("study_link", "两科分别复算背景方向并核对封存单位",
         ["-python-", "devkit/research/verify_study.py", "--selftest"], "G 三级评测", 120),
    Step("tiered_bazi", "八字三级评测 --split all（L0 否决/L1 古籍对齐/L2 措辞卫生）",
         ["-python-", "bazi/eval/tiered_eval.py", "--split", "all"], "G 三级评测", 600),
    Step("tiered_ly", "六爻三级评测 --split all（L0 否决/L1 古籍对齐/L2 措辞卫生）",
         ["-python-", "liuyao/eval/tiered_eval.py", "--split", "all"], "G 三级评测", 600),

    # ── H. 根文档门 full ＋ 根 pytest ───────────────────────────────────
    Step("root_docs_full", "根文档活引用门 full（docs/*.md ＋ 根 README/NOTICE/LICENSE）",
         ["-python-", "devkit/check_root_docs_refs.py", "--full"], "H 根面", 120),
    Step("root_pytest", "根 pytest 全量（bridge 主式桥接＋分科子进程 runner）",
         ["-python-", "-m", "pytest", "-q"], "H 根面", 900),
    Step("ci_cache_selftest", "CI 步骤选择与缓存判据负例自证",
         ["-python-", "scripts/ci_common.py", "--selftest"], "H 根面", 120),
]


CANDIDATE_IDS = {s.id for s in FULL_STEPS if s.group == "C 候选池复验"}
BOOK_SOURCE_IDS = {s.id for s in FULL_STEPS if s.group == "D 书源对齐"}
REGISTRY_IDS = {s.id for s in FULL_STEPS
                if s.group == "F 注册面" and s.id != "build_release_selftest"}
TIERED_IDS = {s.id for s in FULL_STEPS if s.group == "G 三级评测"}
SUBJECT_FULL_IDS = {"ly_full", "bz_full"}


def _tag(s: Step) -> Step:
    if s.id in SUBJECT_FULL_IDS:
        # 两科全量门**串行**（842 批）：它们各自跑 [46] 全测面（*_test.py）与
        # [7] 对齐分下限，都写 `data/cache/` 与系统临时目录。并排跑会互相踩：
        # 实测同批 ci_full 里 bz_full rc=1，而单独跑 `--only bz_full` 与
        # `check.py --full` 都 rc=0——**并行竞争造成的假红**，与 828 批那条缓存缺陷同族。
        # 各给独立组名 ⇒ 不同组不并发，两科依次执行。
        return replace(s, parallel_group=f"subject_full_{s.id}")
    if s.id in CANDIDATE_IDS:
        return replace(s, parallel_group="candidates", cacheable=True)
    if s.id in BOOK_SOURCE_IDS:
        return replace(s, parallel_group="book_source", cacheable=True)
    if s.id in REGISTRY_IDS:
        return replace(s, parallel_group="registry", cacheable=True)
    if s.id in TIERED_IDS:
        return replace(s, parallel_group="tiered")
    return s


FULL_STEPS = [_tag(s) for s in FULL_STEPS]


def main() -> int:
    ap = argparse.ArgumentParser(description="完整档 CI 入口（dispatch/定时/发布前）")
    ap.add_argument("--only", type=parse_only, help="只跑指定步 id（逗号/空格分隔；空值或未知步骤退出 2）")
    ap.add_argument("--list", action="store_true", help="列出完整档步清单后退出")
    ap.add_argument("--stop-on-error", action="store_true", help="一步失败即停止")
    ap.add_argument("--no-cache", action="store_true", help="禁用内容寻址缓存，强制实跑")
    args = ap.parse_args()

    if args.list:
        for s in FULL_STEPS:
            print(f"{s.id:<24} {s.group:<14} {s.label}")
        return 0

    return run_steps(FULL_STEPS, only=args.only, stop_on_error=args.stop_on_error,
                     use_cache=not args.no_cache)


if __name__ == "__main__":
    raise SystemExit(main())
