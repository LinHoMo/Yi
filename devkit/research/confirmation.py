"""独立单位的同题增量核验。事前固定两臂、人数与门槛，保留全部失访和回退。"""
import argparse
from pathlib import Path
import sys

if __package__:
    from . import confirmation_planning as planning
    from . import confirmation_bounds as intervals, confirmation_design as admission
    from . import confirmation_counts as totals, event_pilot as pilot, study_common as common, transport_metrics
else:
    import confirmation_planning as planning
    import confirmation_bounds as intervals
    import confirmation_design as admission
    import confirmation_counts as totals
    import event_pilot as pilot
    import study_common as common
    import transport_metrics

require = common.require


def _prepare(plan, design, *, single=False, protocol_sha256=None):
    admission.validate_design(design)
    require(type(plan) is dict and set(plan) == pilot.PLAN, "须使用独立单位计划，关联群组须另做整簇研究")
    # 同一套训练、输入隔离、弃权和背景复算。不要重新定义事件或把模型概率当作结局。
    preview, study, features, inputs, stratified, _ = pilot._prepare(plan)
    warnings = admission.validate(plan, design, preview, single=single)
    mapping = pilot._digest(["yi-confirmation/1", preview["mapping_sha256"],
                             *[Path(f).read_text(encoding="utf-8") for f in
                               (__file__, admission.__file__, intervals.__file__, totals.__file__,
                                transport_metrics.__file__)]])
    # 逐人登记不依赖任何尚未入组的人。普通试点收据已经包含训练记录和该人的两臂方向。
    protocol = pilot._digest([mapping, design, dict(plan, history=sorted(
        plan["history"], key=lambda r: r["unit_id"]), predict=[])])
    require(protocol_sha256 is None or protocol_sha256 == protocol, "方案与首人入组前独立留存的摘要不符")
    receipts = [pilot._digest([protocol, item]) for item in preview["unit_receipts"]]
    preview.update(scope="conditional_analysis_only", design=dict(design), training_flags=warnings,
                   mapping_sha256=mapping, protocol_sha256=protocol, protocol_checked=protocol_sha256 is not None,
                   unit_receipts=receipts,
                   sealed_sha256=pilot._digest(sorted(receipts)))
    preview["limits"] += ("须由外部保管人核实独立确认集、事前固定规则、完整连续入组、"
                          "盲核和负对照。区间只检验指定流程，不能据此宣布现实增益或更新权重。")
    return preview, study, features, inputs, stratified


def freeze(plan, design):
    """首人入组前先校验并冻结训练历史和分析方案，不出具任何个人收据。"""
    require(type(plan) is dict and set(plan) == pilot.PLAN and plan["predict"] == [],
            "首人入组前的独立单位计划须有空数组 predict")
    fields = {"unit_id", "sealed_at", "x", "analysis", "outcome", "observed_at"}
    history = pilot._index(plan["history"], fields)
    # 既有预检要求至少一个待预测行。仅在内存中用历史背景做空结构检查，
    # 该行既不参与训练与协议摘要，也不进入名单、收据或人数输出。
    uid = "__training_probe"
    while uid in history:
        uid += "_"
    probe = dict(unit_id=uid, x=next(iter(history.values()))["x"],
                 sealed_at=plan["validation_start"], analysis=None)
    preview = _prepare(dict(plan, predict=[probe]), design, single=True)[0]
    fields = (*common.GROUP, "design", "history_n", "training_flags", "mapping_sha256",
              "protocol_sha256", "real_world_gain", "limits")
    return dict(scope="training_only", **{k: preview[k] for k in fields})


def registry_entry(plan, design, *, protocol_sha256=None):
    """滚动登记时只交一名候验者。仍绑定完整设计目标人数。"""
    report = _prepare(plan, design, single=True, protocol_sha256=protocol_sha256)[0]
    row = plan["predict"][0]
    entry = dict(unit_id=row["unit_id"], sealed_at=row["sealed_at"], receipt=report["unit_receipts"][0])
    return dict({k: plan[k] for k in common.GROUP}, entries=[entry])


def verify_counts(counts, design):
    """只核算机构提供的匿名计数。不能用合计表核验封存或来源。"""
    summary = totals.verify(counts, design)
    summary["simultaneous95"] = intervals.bounds(summary["n"], summary["net"],
                                                 counts["primary"]["missing_discordant"],
                                                 design["delta_bp"], family_size=2)
    summary["limits"] = "仅核计数。无法证明名单完整、两臂训练公平、事前登记、盲核或独立性。"
    return summary


def _assess(report, result, sensitivity):
    design = report["design"]
    primary, joint = result[result["primary"]], result["background"]
    n = report["enrolled"]
    require(n == result["mature"] == primary["joint"] and result["not_due"] == 0
            and report["answered"] == joint["joint"], "全部观察窗须已结束，回退与作答分母须一致")
    counts = totals.from_audit(dict(primary=primary, joint=joint))
    summary = verify_counts(counts, design)
    split, net, interval = summary["decomposition"], summary["net"], summary["interval"]
    require(interval["delta_bounds"] == primary["delta_bounds"], "两次全员缺失界计算不符")
    require(primary["discordant"] + primary["missing_discordant"] == report["feasibility"]["discordant"],
            "核验前后分歧人数不符")
    quality = summary["quality_flags"]
    control = result["matched_control"]
    flags = set(quality + split["flags"] + control["flags"] + report["training_flags"])
    attribution = set(report["concentration"]["flags"])
    if result["historical"]["verified"] and result["historical"]["observed_delta"] <= 0:
        attribution.add("not_above_historical")
    if control["excess_delta"] is not None and control["excess_delta"] <= design["delta_bp"] / 10000:
        attribution.add("shuffle_excess_not_above_margin")
    if control["status"] != "ok":
        flags.add("control_unavailable")
    if "opposes_primary" in sensitivity["flags"]:
        flags.add("nonlinear_opposes_primary")
    # 回退可能带来全部超出实用门槛的差值，即使共同作答仍有微弱正差。
    if (net * 10000 > design["delta_bp"] * primary["verified"]
            and split["net"] * 10000 <= design["delta_bp"] * split["verified"]):
        flags.add("margin_requires_fallback")

    def decision(bound):
        if quality:
            return "insufficient_quality"
        if bound["comparison"] == "below":
            return "below_margin"
        if bound["comparison"] != "above":
            return "inconclusive"
        if flags or attribution - {"repeated_predictor_inputs"}:
            return "review_required"
        return "above_margin_pending_external_checks"

    return dict(decision=decision(interval), simultaneous_decision=decision(summary["simultaneous95"]),
                flags=sorted(flags), interval=interval, primary=primary,
                simultaneous95=summary["simultaneous95"], attribution_flags=sorted(attribution), counts=counts,
                joint=joint, decomposition=split, historical=result["historical"],
                matched_control=control, nonlinear=sensitivity, states=result["states"],
                coverage=joint["joint"] / n, verified_fraction=primary["verified"] / n,
                net=net, n=n, comparison_basis=result["primary"],
                fallback_diagnostic=summary["fallback_diagnostic"])


def run(plan, design, *, outcomes=None, sealed_sha256=None, registry=None, protocol_sha256=None):
    """先复原事前方案及全体收据，核对通过后才读核验文件。"""
    require(outcomes is not None or sealed_sha256 is None, "摘要须与核验表同给")
    require(outcomes is None or registry is not None or sealed_sha256 is not None, "核验须有原始摘要或逐人登记")
    report, study, features, inputs, stratified = _prepare(plan, design, protocol_sha256=protocol_sha256)
    pairs = study["pairs"]
    batches = len({common.timestamp(row["sealed_at"]) for row in pairs})
    matched = pilot._match_registry(registry, report, pairs) if registry is not None else None
    report["registration"] = dict(batches=batches, matched=matched)
    report["concentration"] = admission.concentration(plan)
    majority = common.history_summary(len(study["history"]), sum(h["outcome"] for h in study["history"]))["majority"]
    d = sum((r["model"] if r["model"] is not None else majority) != r["baseline"] for r in pairs)
    report["feasibility"] = dict(
        discordant=d, single=intervals.feasibility(len(pairs), d, design["delta_bp"]),
        simultaneous=intervals.feasibility(len(pairs), d, design["delta_bp"], family_size=2))
    if outcomes is None:
        return report
    require(batches == 1 or matched is not None, "跨时点必须逐人核对原始登记，不接受事后总摘要")
    if sealed_sha256 is not None:
        require(sealed_sha256 == report["sealed_sha256"], "研究设计、材料或映射偏离事前封存")
    if isinstance(outcomes, Path):
        outcomes = common.read_study(outcomes)
    require(type(outcomes) is dict and set(outcomes) == {*common.GROUP, "results"}
            and all(outcomes[k] == plan[k] for k in common.GROUP), "核验表分组不符")
    rows = pilot._index(outcomes["results"], {"unit_id", "state", "resolved_at", "receipt"})
    require(rows.keys() == {r["unit_id"] for r in pairs}, "核验须保留全部入组单位")
    for pair, receipt in zip(pairs, report["unit_receipts"], strict=True):
        row = rows[pair["unit_id"]]
        require(row["receipt"] == receipt, "核验行与专用收据不符")
        pair.update(state=row["state"], resolved_at=row["resolved_at"])
    # 主区间只用全员计数。不额外做三次仅限已核者的重抽样和零差检验。
    # descriptive 只用于取配对计数，仍按独立单位的完整方案复算分层错配。
    result = pilot.verify_study.verify(study, features, plan["analysis_at"],
                                       sealed_sha256=inputs, descriptive=True)
    result["matched_control"] = pilot.verify_study._diagnostics(study, features, result)
    sensitivity = pilot._sensitivity(pairs, stratified, result[result["primary"]])
    report["audit"] = _assess(report, result, sensitivity)
    return report


def selftest(subject=None):
    if __package__:
        from . import confirmation_probe
    else:
        import confirmation_probe
    return dict(confirmation_probe.selftest(subject), design=admission.selftest(subject),
                bounds=intervals.selftest(), counts=totals.selftest(), planning=planning.selftest())


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    mode = ap.add_mutually_exclusive_group(required=True)
    mode.add_argument("--selftest", action="store_true", help="只用合成记录测试")
    mode.add_argument("--plan", type=Path, help="完整背景及两臂输入")
    mode.add_argument("--counts", type=Path, help="只复算匿名合计数，不做封存或归因判断")
    mode.add_argument("--planning", type=Path, help="只用事前假设试算独立单位数")
    ap.add_argument("--design", type=Path, help="事前登记的目标人数、实用门槛及核验要求")
    ap.add_argument("--subject", choices=pilot.PILOTS, help="仅用于单科自检")
    ap.add_argument("--outcomes", type=Path, help="独立保管的盲核表")
    stage = ap.add_mutually_exclusive_group()
    stage.add_argument("--freeze", action="store_true", help="首人入组前校验训练计划并生成方案摘要")
    stage.add_argument("--registry-entry", action="store_true", help="单人入组时生成登记条目")
    ap.add_argument("--protocol-sha256", help="核对首人入组前独立留存的方案摘要")
    ap.add_argument("--registry", type=Path, help="事前逐人登记表")
    ap.add_argument("--sealed-sha256", help="事前独立留存的整批摘要")
    ap.add_argument("--json", action="store_true", help="紧凑 JSON")
    args = ap.parse_args()
    checking = args.registry or args.outcomes or args.sealed_sha256 is not None
    registering = args.registry_entry or args.freeze
    protocol = args.protocol_sha256 is not None
    if args.selftest and (checking or protocol or args.design or registering):
        ap.error("自检不接受研究文件、登记选项或摘要")
    if (args.counts or args.planning) and (not args.design or checking or protocol or registering or args.subject):
        ap.error("匿名复算或预算只接受 --counts 或 --planning、--design 以及可选的 --json")
    if args.plan and (args.subject or not args.design or (registering and checking) or (args.freeze and protocol)):
        ap.error("须同时给 --plan 与 --design，冻结或登记单人时不能传核验选项，科别由计划确定")
    try:
        if args.selftest:
            report = selftest(args.subject)
        elif args.counts:
            report = verify_counts(common.read_study(args.counts), common.read_study(args.design))
        elif args.planning:
            report = planning.plan_sample(common.read_study(args.design), common.read_study(args.planning))
        else:
            plan = common.read_study(args.plan, background=True)
            design = common.read_study(args.design)
            if args.freeze:
                report = freeze(plan, design)
            elif args.registry_entry:
                report = registry_entry(plan, design, protocol_sha256=args.protocol_sha256)
            else:
                report = run(plan, design, outcomes=args.outcomes, sealed_sha256=args.sealed_sha256,
                             registry=args.registry, protocol_sha256=args.protocol_sha256)
        common.print_report(report, args.json)
    except (OSError, ValueError, ArithmeticError) as exc:
        ap.error(str(exc))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    main()
