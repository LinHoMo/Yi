# -*- coding: utf-8 -*-
"""六爻科三级评测薄入口（第八百零九批）。

    python eval/tiered_eval.py --split tune
    python eval/tiered_eval.py --split holdout
    python eval/tiered_eval.py --split all

三级骨架（L0 闸门 / L2 扫描 / 对拍 / 报告装配）在共享层 `devkit/tiered_eval.py`；
本入口只做六爻侧适配：案例装载（`case_runner`）、引擎跑批、L0 规格、把既有
`eval/evaluate.py` 的对齐分接进 L1。**给分口径、expected、split 一律复用既有
evaluator，本入口不复制第二套计分逻辑。**

## 形状说明（为何 L0 白名单按评分投影键面对表，而不套 analyze 契约）

`case_runner.run_case` 产出的是**评分投影扁平 dict**（供 `evaluate.score_case` 取
字段），不是 analyze 段全量 JSON；故 L0 必填键／白名单按 `run_case` 返回键面登记，
analyze 段契约（含 conclusion/thinking_chain/lineage/warnings 等）作用于 analyze
交付面，不套在投影形状上。`profile` 块不在投影形状内，L0 只记 `profile_absent`
观察、不否决。

口径（SKILL.md 铁律三）：L1 读数是古籍案例对齐分，不是现实预测命中率；报告随分数
给出集合名、n、是否 holdout。
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EVAL_DIR = Path(__file__).resolve().parent
for _p in (str(ROOT / "scripts"), str(EVAL_DIR), str(ROOT / "core"),
           str(ROOT.parent / "devkit")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from yishu_core.runtime import force_utf8_stdio  # noqa: E402

import case_runner  # noqa: E402
import evaluate as existing  # noqa: E402
import tiered_eval  # noqa: E402

OUT_DIR = ROOT / "data" / "cache" / "tiered_eval"

# 与 `case_runner.run_case` 返回键面对表；新增投影键须先改此表，否则 L0 白名单判红。
SCORING_SURFACE_KEYS = (
    "id", "question", "assembled_time", "time_source", "time_notes", "hour_assumed",
    "four_pillars", "hexagram", "changed_hexagram", "use_god_category",
    "use_god_branch", "use_god_element", "use_god_position", "strength_level",
    "final_score", "verdict", "special_pattern", "yingqi", "yingqi_branches",
    "yingqi_months", "yingqi_years", "yingqi_dates", "reasoning_chain",
    "pattern_tags", "empty_branches", "extra", "classical_quotes",
    "human_narrative", "human_markdown", "_full",
)

REQUIRED_KEYS = (
    "id", "hexagram", "use_god_category", "use_god_branch", "use_god_position",
    "verdict", "yingqi", "extra", "reasoning_chain", "pattern_tags",
    "empty_branches", "assembled_time", "question",
)


def build_spec() -> dict:
    # 定用原文会被推理链、过程和 Markdown 转述。只登记完整题面所在的行首模板。
    use_god = "问的是「{}」，用神取"
    chain = ("[定用] " + use_god,)
    return {
        "required": list(REQUIRED_KEYS),
        "allowed": list(SCORING_SURFACE_KEYS),
        "profile_key": "profile",
        "source_pointer": ["classical_quotes", "time_source"],
        "question_echoes": {
            "reasoning_chain[]": chain,
            "human_narrative.reasoning_chain[]": chain,
            "human_narrative.process[].text": (use_god,),
            "human_markdown": ("问：{}\n", "**定用**：" + use_god),
        },
    }


def run(split: str, verbose: bool = False) -> dict:
    ids, label = case_runner.load_ids(split), split
    engine_out = case_runner.run_ids(ids, verbose=verbose)
    spec = build_spec()

    # ── L0 结构否决 ──
    l0_results: list[dict] = []
    for case in engine_out.get("cases", []):
        gate = tiered_eval.l0_gate(case, spec)
        l0_results.append({"id": case.get("id"), **gate})
    pass_ids = [r["id"] for r in l0_results if r["ok"]]

    # ── L1 机械对齐（既有 evaluator 原口径；strict 作对拍主模型，legacy 并列读数）──
    res_existing = existing.evaluate(engine_out, "strict", label, ids, verbose)
    res_tiered = existing.evaluate(engine_out, "strict", f"{label}(tiered-L1)",
                                   pass_ids, verbose)
    res_legacy = existing.evaluate(engine_out, "legacy", label, ids, verbose)
    cross = tiered_eval.cross_check(res_existing["rows"], res_tiered["rows"], pass_ids)

    # ── L2 措辞卫生（只扫 L0 通过集）──
    by_id = {c.get("id"): c for c in engine_out.get("cases", [])}
    l2_results = [{"id": cid, "l2": tiered_eval.l2_hygiene(by_id[cid], spec)}
                  for cid in pass_ids]

    cmd = f"python liuyao/eval/tiered_eval.py --split {split}"
    report = tiered_eval.assemble_report(
        subject="liuyao", split=label, generated_command=cmd,
        l0_results=l0_results, l1_existing=res_existing, l1_tiered=res_tiered,
        l2_results=l2_results, cross=cross,
        notes=[f"legacy 并列读数（既有 evaluator 旧口径，不可与 strict 跨口径比较）："
               f"avg={res_legacy.get('avg')}% n={res_legacy.get('n')}",
               "L0 键面按 case_runner 评分投影登记，不套 analyze 段契约。",
               "split=all 为 tune/holdout/外部集混合聚合，不标 holdout；分集合读数以既有 "
               "data/cache/eval_*.json 为准。"])
    return report


def main() -> int:
    force_utf8_stdio()
    ap = argparse.ArgumentParser(description="六爻三级评测（L0 否决 / L1 古籍对齐 / L2 措辞卫生；非现实命中率）")
    ap.add_argument("--split", default="all",
                    help="分片名（同 eval/evaluate.py：tune/holdout/all/各 *_holdout 等）")
    ap.add_argument("--verbose", action="store_true")
    ap.add_argument("--out", type=Path, help="报告落盘路径（默认 data/cache/tiered_eval/liuyao.json）")
    args = ap.parse_args()

    report = run(args.split, verbose=args.verbose)
    out = args.out or (OUT_DIR / "liuyao.json")
    tiered_eval.write_report(report, out)

    c = report["counts"]
    l1e, l1t = report["l1"]["existing_evaluator"], report["l1"]["tiered"]
    print(f"=== 六爻 [{report['meta']['set']}] "
          f"holdout={report['meta']['is_holdout']} ===")
    print(f"  n_total={c['n_total']}  L0 否决={c['n_l0_veto']}  进入 L1={c['n_l1']}")
    print(f"  L0 否决原因分布：{c['l0_veto_reason_distribution'] or '无'}")
    print(f"  L1 既有 evaluator（strict）：avg={l1e and l1e['avg']}% n={l1e and l1e['n']}")
    print(f"  L1 tiered（L0 通过集，strict）：avg={l1t and l1t['avg']}% n={l1t and l1t['n']}")
    print(f"  L2 禁用词违规={report['l2']['violation_count']}；"
          f"缺来源指针 {report['l2']['cases_missing_source_pointer']} 例")
    print(f"  对拍：compared={report['cross_check']['compared']}，"
          f"不一致={len(report['cross_check']['mismatches'])}")
    print(f"  口径提示：{report['meta']['disclaimer']}")
    print(f"  明细 → {out}")
    return 1 if report["cross_check"]["mismatches"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
