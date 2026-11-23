# -*- coding: utf-8 -*-
"""八字科三级评测薄入口（第八百零九批）。

    python eval/tiered_eval.py --split tune
    python eval/tiered_eval.py --split holdout --verbose
    python eval/tiered_eval.py --split all

三级骨架（L0 闸门 / L2 扫描 / 对拍 / 报告装配）在共享层 `devkit/tiered_eval.py`；
本入口只做八字侧适配：案例装载、引擎跑批、L0 规格（取自 layer_contract.json）、
把既有 `eval/evaluate.py` 的对齐分接进 L1。**给分口径、expected、split 一律复用
既有 evaluator，本入口不复制第二套计分逻辑。**

口径（SKILL.md 铁律三）：L1 读数是古籍案例对齐分，不是现实预测命中率；报告随分数
给出集合名、n、是否 holdout。
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

DISC = Path(__file__).resolve().parents[1]
ROOT = DISC.parent
CORE = DISC / "core"
for _p in (str(DISC / "scripts"), str(CORE), str(DISC / "eval"), str(ROOT / "devkit")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from yishu_core.runtime import force_utf8_stdio  # noqa: E402

import evaluate as existing  # noqa: E402
import tiered_eval  # noqa: E402

CONTRACT = DISC / "data" / "rules" / "layer_contract.json"
OUT_DIR = DISC / "data" / "cache" / "tiered_eval"


def build_spec() -> dict:
    """L0 规格：必填键／白名单取自 analyze 段契约；id、dayun_direction 是
    `evaluate.run_ids` 补挂的投影键，不属 analyze 交付面，故登记为 extra_allowed。"""
    contract = json.loads(CONTRACT.read_text(encoding="utf-8"))
    spec = tiered_eval.spec_from_contract(
        contract, "analyze", extra_allowed=("id", "dayun_direction"))
    spec["source_pointer"] = ["profile.id", "lineage.engine_revision"]
    return spec


def run(split: str, verbose: bool = False) -> dict:
    ids, label = existing.load_ids(split), split
    engine_out = existing.run_ids(ids)
    base = {c["id"]: c for c in existing.load_cases()}
    spec = build_spec()

    # ── L0 结构否决 ──
    l0_results: list[dict] = []
    for case in engine_out.get("cases", []):
        gate = tiered_eval.l0_gate(case, spec)
        l0_results.append({"id": case.get("id"), **gate})
    pass_ids = [r["id"] for r in l0_results if r["ok"]]

    # ── L1 机械对齐（既有 evaluator 原口径；先全量跑一遍作对拍基准）──
    res_existing = existing.run_eval(
        engine_out, base, ids, existing.WEIGHTS, existing.score_case,
        existing.MODEL, label, verbose)
    res_tiered = existing.run_eval(
        engine_out, base, pass_ids, existing.WEIGHTS, existing.score_case,
        existing.MODEL, f"{label}(tiered-L1)", verbose)
    cross = tiered_eval.cross_check(res_existing["rows"], res_tiered["rows"], pass_ids)

    # ── L2 措辞卫生（只扫 L0 通过集）──
    by_id = {c.get("id"): c for c in engine_out.get("cases", [])}
    l2_results = [{"id": cid, "l2": tiered_eval.l2_hygiene(by_id[cid], spec)}
                  for cid in pass_ids]

    cmd = f"python bazi/eval/tiered_eval.py --split {split}"
    report = tiered_eval.assemble_report(
        subject="bazi", split=label, generated_command=cmd,
        l0_results=l0_results, l1_existing=res_existing, l1_tiered=res_tiered,
        l2_results=l2_results, cross=cross,
        notes=["L0 规格取自 bazi/data/rules/layer_contract.json analyze 段。"])
    return report


def main() -> int:
    force_utf8_stdio()
    ap = argparse.ArgumentParser(description="八字三级评测（L0 否决 / L1 古籍对齐 / L2 措辞卫生；非现实命中率）")
    ap.add_argument("--split", choices=["tune", "holdout", "all", "external_holdout"],
                    default="all")
    ap.add_argument("--verbose", action="store_true")
    ap.add_argument("--out", type=Path, help="报告落盘路径（默认 data/cache/tiered_eval/bazi.json）")
    args = ap.parse_args()

    report = run(args.split, verbose=args.verbose)
    out = args.out or (OUT_DIR / "bazi.json")
    tiered_eval.write_report(report, out)

    c = report["counts"]
    l1e, l1t = report["l1"]["existing_evaluator"], report["l1"]["tiered"]
    print(f"=== 八字 [{report['meta']['set']}] "
          f"holdout={report['meta']['is_holdout']} ===")
    print(f"  n_total={c['n_total']}  L0 否决={c['n_l0_veto']}  进入 L1={c['n_l1']}")
    print(f"  L0 否决原因分布：{c['l0_veto_reason_distribution'] or '无'}")
    print(f"  L1 既有 evaluator：avg={l1e and l1e['avg']}% n={l1e and l1e['n']}")
    print(f"  L1 tiered（L0 通过集）：avg={l1t and l1t['avg']}% n={l1t and l1t['n']}")
    print(f"  L2 禁用词违规={report['l2']['violation_count']}；"
          f"缺来源指针 {report['l2']['cases_missing_source_pointer']} 例")
    print(f"  对拍：compared={report['cross_check']['compared']}，"
          f"不一致={len(report['cross_check']['mismatches'])}")
    print(f"  口径提示：{report['meta']['disclaimer']}")
    print(f"  明细 → {out}")
    return 1 if report["cross_check"]["mismatches"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
