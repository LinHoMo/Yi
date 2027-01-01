"""按来源逐折重训两臂，先封存全部折和合并参照，再统一核验。仅限研究。"""
import argparse
import sys
from pathlib import Path

if __package__:
    from . import event_pilot as pilot, study_common as common, transport_metrics as metrics
else:
    import event_pilot as pilot
    import study_common as common
    import transport_metrics as metrics

require = common.require


def _holdout(plan, source):
    return dict(plan, source_holdout=True,
                history=[r for r in plan["history"] if r["source"] != source],
                predict=[r for r in plan["predict"] if r["source"] == source])


def _receipts(plan, preview):
    ids = sorted(r["unit_id"] for r in plan["predict"])
    return dict(zip(ids, preview["unit_receipts"], strict=True))


def _prepare(plan):
    require(type(plan) is dict and plan.get("social_context") is True and "source_holdout" not in plan
            and plan.get("topic") in ("course_90d", "reply_7d_learned"), "须用完整来源计划及学习型试点")
    # 每折都看不到本源历史与本源候验同时出现，须先全局排除重号、跨期同簇、混用版本等。
    pooled = pilot.run(plan)
    require(pooled["registration"]["batches"] == 1, "全部候验须在同一时点封存")
    sources = {r["source"] for r in plan["history"]}
    require(len(sources) >= 2 and sources == {r["source"] for r in plan["predict"]},
            "历史与候验须覆盖完全相同的至少两个来源")
    owners = {}
    for part in ("history", "predict"):
        for row in plan[part]:
            require(owners.setdefault(row["cluster"], row["source"]) == row["source"], "同簇不能跨来源")

    previews, held = [], {}
    for i, source in enumerate(sorted(sources), 1):
        subset = _holdout(plan, source)
        try:
            preview = pilot.run(subset)
        except ValueError as exc:
            raise ValueError(f"第 {i} 折无法封存，{exc}") from exc
        previews.append(preview)
        held.update(_receipts(subset, preview))

    mapping = pilot._digest(["yi-transport/1", pooled["mapping_sha256"],
                             Path(__file__).read_text("utf-8"), Path(metrics.__file__).read_text("utf-8")])
    batch = pilot._digest([mapping, pooled["sealed_sha256"], [p["sealed_sha256"] for p in previews]])
    receipts = [pilot._digest([batch, receipt, held[uid]]) for uid, receipt in _receipts(plan, pooled).items()]
    report = {k: pooled[k] for k in (*common.GROUP, "real_world_gain", "analysis_at", "hours", "history_n",
                                     "enrolled", "answered", "abstentions", "background_features",
                                     "omitted_background", "candidate_features")}
    folds = [dict(fold=i, history_n=p["history_n"], enrolled=p["enrolled"], answered=p["answered"],
                  abstentions=p["abstentions"], constant_in_training=p["constant_in_training"],
                  support=p["nonlinear"]["support"]) for i, p in enumerate(previews, 1)]
    require(sum(f["answered"] for f in folds) == pooled["answered"], "候验结构覆盖与合并计划不符")
    report.update(scope="exploratory_only", primary="background_with_fallback", folds=folds,
                  mapping_sha256=mapping, sealed_sha256=pilot._digest([batch, receipts]), unit_receipts=receipts,
                  limits=pooled["limits"] + "按来源重训。训练材料可能重叠，各折不能视作独立试验。"
                  "主项含历史多数回退，支持数仅描述分层对照。未证明来源真实、可迁移或结构有独立贡献。")
    return report, pooled, previews, sorted(sources)


def run(plan, *, outcomes=None, sealed_sha256=None):
    """唯一外部凭据是整批摘要和本协议逐人收据。无结局调用时只返回封存信息。"""
    require((outcomes is None) == (sealed_sha256 is None), "须同时给核验表和原始整批摘要")
    report, pooled, previews, sources = _prepare(plan)
    if outcomes is None:
        return report
    require(report["sealed_sha256"] == sealed_sha256, "合并或留源计划偏离封存")
    if isinstance(outcomes, Path):
        outcomes = common.read_study(outcomes)
    require(type(outcomes) is dict and set(outcomes) == {*common.GROUP, "results"}
            and all(outcomes[k] == plan[k] for k in common.GROUP), "核验表与试点分组不符")
    rows = pilot._index(outcomes["results"], {"unit_id", "state", "resolved_at", "receipt"})
    expected = _receipts(plan, report)
    require(rows.keys() == expected.keys(), "核验表必须覆盖全部入组单位")
    require(all(rows[uid]["receipt"] == receipt for uid, receipt in expected.items()), "逐人收据不符")

    def score(subset, preview):
        # 全部专用收据验证成功后，才将同一结局交给已重算的各子计划，不改原表。
        selected = [dict(rows[uid], receipt=receipt) for uid, receipt in _receipts(subset, preview).items()]
        scored = pilot.run(subset, outcomes=dict(outcomes, results=selected),
                           sealed_sha256=preview["sealed_sha256"])
        audit = scored["audit"]
        return audit[report["primary"]], audit["background"]

    reference, reference_joint = score(plan, pooled)
    reference["decomposition"] = metrics.decompose(reference, reference_joint)
    counts = []
    for source, preview, fold in zip(sources, previews, report["folds"], strict=True):
        primary, joint = score(_holdout(plan, source), preview)
        fold.update(audit=primary, joint=joint, decomposition=metrics.decompose(primary, joint))
        cells = primary["cells"]
        counts.append(dict(n=fold["enrolled"], verified=primary["verified"], answered=fold["answered"],
                           net=cells["model_only"] - cells["baseline_only"],
                           unknown_discordant=primary["missing_discordant"]))
    audit = metrics.summarize_transport(counts)
    parts = metrics.combine_decompositions([f["decomposition"] for f in report["folds"]])
    require(parts["net"] + parts["fallback_net"] == audit["net"]
            and parts["verified"] + parts["fallback_verified"] == audit["verified"],
            "共同作答与回退拆分不符")
    audit["decomposition"] = parts
    report["interpretation"] = "正差指标均含回退。须分别核对共同作答、来源分歧与失访范围。"
    if not audit["verified"]:
        report["interpretation"] = "无已核验结局，逐人和来源等权点估计均停判，仅列全员缺失界。"
    elif "no_joint_verified" in parts["flags"]:
        report["interpretation"] = "无已核验的共同作答。主项只反映历史多数回退，无法判断结构增量。"
    elif "joint_opposes_primary" in parts["flags"]:
        report["interpretation"] = "共同作答与含回退主项方向相反，不能将主项归因于结构。"
    elif "gain_requires_fallback" in parts["flags"]:
        report["interpretation"] = "主项正差依赖回退，已核验共同作答没有净改善。"
    x, y = reference["observed_delta"], audit["person"]["observed_delta"]
    audit.update(pooled=reference, pooled_to_held_flip=x*y < 0 if x is not None and y is not None else None)
    report["audit"] = audit
    return report


def selftest(subject=None):
    if __package__:
        from . import transport_probe
    else:
        import transport_probe
    return dict(transport_probe.selftest(subject), metrics=metrics.selftest())


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    mode = ap.add_mutually_exclusive_group(required=True)
    mode.add_argument("--plan", type=Path, help="含全部来源的完整计划")
    mode.add_argument("--selftest", action="store_true", help="仅用合成材料自检")
    ap.add_argument("--subject", choices=pilot.PILOTS, help="仅自检时限定科别")
    ap.add_argument("--outcomes", type=Path, help="全体候验的独立核验表")
    ap.add_argument("--sealed-sha256", help="事前独立留存的整批摘要")
    ap.add_argument("--json", action="store_true", help="紧凑 JSON")
    args = ap.parse_args()
    if (args.selftest and (args.outcomes or args.sealed_sha256 is not None)
            or args.plan and args.subject or (args.outcomes is None) != (args.sealed_sha256 is None)):
        ap.error("自检与计划选项分开使用，核验时须同时给 --outcomes 和 --sealed-sha256")
    try:
        report = selftest(args.subject) if args.selftest else run(
            common.read_study(args.plan, background=True), outcomes=args.outcomes, sealed_sha256=args.sealed_sha256)
        common.print_report(report, args.json)
    except (OSError, ValueError, ArithmeticError) as exc:
        ap.error(str(exc))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    main()
