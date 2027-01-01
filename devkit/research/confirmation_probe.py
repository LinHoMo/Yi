"""固定背景确认试验的合成反例。只验证封存、盲核与判据，不使用个人记录。"""
from datetime import timedelta
from itertools import product
from pathlib import Path
from tempfile import TemporaryDirectory

if __package__:
    from . import background, event_pilot, transport_probe
    from .study_common import GROUP, check_rejection, require, timestamp
else:
    import background
    import event_pilot
    import transport_probe
    from study_common import GROUP, check_rejection, require, timestamp


def _plan(subject):
    require(subject in event_pilot.PILOTS, "无效科别")
    template, _ = event_pilot.fixture(subject, learned_reply=subject == "liuyao")
    plan = dict(template, features=list(background.FIELDS[subject]), history=[], predict=[])
    labels = {}
    # 只变既往经历 X，其余背景固定。历史每个 (X, Z) 格 8 人，
    # 阳性数按 00、01、10、11 依次为 0、6、2、8。背景预测 X，增强预测 Z。
    for x, z in product(range(2), repeat=2):
        if subject == "bazi":
            context = dict(age_band=2, enrolled_days=3, course_hours=20, progress_fraction=0.1,
                           prior_completions=x, study_sessions=2, available_hours=5, calendar_month=6)
        else:
            context = dict(channel_flag=1, sent_hour=9, wait_hours=3, message_type_flag=0,
                           prior_contacts=x + 1, prior_reply_hours=8)
        for part, n in (("history", 8), ("predict", 2 if x == z else 10)):
            base = template[part][0]
            for j in range(n):
                uid = f"{part[0]}{len(plan[part]):02}"
                analysis = transport_probe._analysis(base["analysis"], subject, z)
                if subject == "bazi" and j % 2:
                    # 另一结构列在各格均衡交叉，不携带额外标签信息。
                    s = analysis["strength"]
                    s["details"][4]["w"] -= 0.25
                    s["ke_xie_hao"] -= 0.25
                    score = round(s["sheng_fu"] - s["ke_xie_hao"], 2)
                    s["strength_score"] = analysis["conclusion"]["strength_score"] = score
                row = dict(base, unit_id=uid, x=context.copy(), analysis=analysis)
                if part == "history":
                    row["outcome"] = int(j < 2*x + 6*z)
                else:
                    labels[uid] = z
                plan[part].append(row)
    design = dict(delta_bp=1000, min_coverage_bp=9000, min_verified_bp=9000,
                  target_n=len(plan["predict"]))
    return plan, design, labels


def _module():
    if __package__:
        from . import confirmation
    else:
        import confirmation
    return confirmation


def _reveal(plan, labels, sealed):
    outcomes = {k: plan[k] for k in GROUP}
    outcomes["results"] = [
        dict(unit_id=uid, receipt=receipt, resolved_at=plan["analysis_at"],
             state="occurred" if labels[uid] else "not_occurred")
        for uid, receipt in zip(sorted(labels), sealed["unit_receipts"], strict=True)]
    return outcomes


def fixture(subject):
    """先锁定两臂及设计，再把预置的合成结局按匿名编号绑定至专用收据。"""
    plan, design, labels = _plan(subject)
    return plan, design, _reveal(plan, labels, _module().run(plan, design))


def _check_protocol(api, plan, design, before):
    """只冻结训练与方案。原始训练顺序不影响摘要，换候验人只改变个人和整批收据。"""
    history = plan["history"]
    frozen = api.freeze(dict(plan, history=history[::-1], predict=[]), design)
    protocol = frozen["protocol_sha256"]
    require(frozen["scope"] == "training_only" and frozen["history_n"] == len(history)
            and frozen["design"] == design and protocol == before["protocol_sha256"]
            and not {"sealed_sha256", "unit_receipts", "enrolled", "audit"} & frozen.keys()
            and before["protocol_checked"] is False, "首人入组前不应产生入组人数、个人收据或整批摘要")
    predict = plan["predict"]
    changed = [dict(predict[0], unit_id="replacement"), *predict[1:]]
    replacement = api.run(dict(plan, predict=changed), design, protocol_sha256=protocol)
    require(replacement["protocol_checked"] is True and replacement["protocol_sha256"] == protocol
            and replacement["sealed_sha256"] != before["sealed_sha256"],
            "方案摘要与入组名单摘要须分开核对")

    rejected = check_rejection(api.freeze, plan, design)
    revised = [dict(history[0], outcome=1-history[0]["outcome"]), *history[1:]]
    # 让修改后的方案带上本身有效的整批摘要。若漏验原方案或过早读表会抛出文件异常。
    with TemporaryDirectory() as root:
        unopened = Path(root) / "unopened.json"
        for trial, settings in ((dict(plan, history=revised), design),
                                (plan, dict(design, delta_bp=design["delta_bp"]+1))):
            fresh = api.run(trial, settings)
            require(fresh["protocol_sha256"] != protocol, "修改训练或门槛后沿用了旧方案摘要")
            single = dict(trial, predict=predict[:1])
            rejected += check_rejection(api.registry_entry, single, settings, protocol_sha256=protocol)
            rejected += check_rejection(api.run, trial, settings, protocol_sha256=protocol, outcomes=unopened,
                                        sealed_sha256=fresh["sealed_sha256"])
    return rejected


def _check_registry(plan, design):
    """两人相隔一分钟入组。单人收据必须能复原整份名单，整组摘要不能取代登记。"""
    api = _module()
    a, b = plan["predict"][:2]
    earlier = (timestamp(a["sealed_at"]) - timedelta(minutes=1)).isoformat()
    plan = dict(plan, validation_start=earlier, predict=[dict(a, sealed_at=earlier, analysis=None), b])
    design = dict(design, target_n=2)
    protocol = api.freeze(dict(plan, predict=[]), design)["protocol_sha256"]
    items = [api.registry_entry(dict(plan, predict=[row]), design, protocol_sha256=protocol)
             for row in plan["predict"]]
    entries = [item["entries"][0] for item in items]
    registry = dict(items[0], entries=entries[::-1])
    pre = api.run(plan, design)
    labels = {r["unit_id"]: 0 for r in plan["predict"]}
    outcomes = _reveal(plan, labels, pre)
    replay = api.run(plan, design, outcomes=outcomes, registry=registry, protocol_sha256=protocol)
    require(replay["protocol_checked"] is True and pre["protocol_sha256"] == protocol
            and pre["sealed_sha256"] == replay["sealed_sha256"]
            and replay["audit"]["primary"]["verified"] == 2, "单人登记未能复原跨批核验")
    rejected = check_rejection(api.run, plan, design, outcomes=outcomes, sealed_sha256=pre["sealed_sha256"])
    for bad in (entries[:1], [dict(entries[0], sealed_at=b["sealed_at"]), entries[1]],
                [dict(entries[0], receipt=entries[1]["receipt"]), entries[1]]):
        rejected += check_rejection(api.run, plan, design, registry=dict(registry, entries=bad), outcomes=outcomes)
    return rejected


def _check_quality(run, plan, design, before, outcomes):
    rows = outcomes["results"]
    # 前四人中两人两臂同向、两人异向。未核同向者仍贡献零差。
    for count, unknown in ((4, 2), (24, 20)):
        masked = [dict(r, state="lost") for r in rows[:count]] + rows[count:]
        audit = run(plan, design, outcomes=dict(outcomes, results=masked),
                    sealed_sha256=before["sealed_sha256"])["audit"]
        require(audit["primary"]["verified"] == 24-count
                and audit["interval"]["delta_bounds"] == [(20-2*unknown)/24, 20/24]
                and audit["decision"] == audit["simultaneous_decision"] == "insufficient_quality"
                and "below_min_verified" in audit["flags"]
                and ("no_verified_outcomes" in audit["flags"]) == (count == 24),
                "失访后应保留原分母，核验不足时须暂停判断")

    # 历史多数类打平取 1，所有人固定 X=0 且结局为 1。纯回退可以全胜。
    first = plan["predict"][0]
    fallback = dict(plan, predict=[dict(r, x=first["x"].copy(), analysis=None) for r in plan["predict"]])
    pre = run(fallback, design)
    reveal = _reveal(fallback, {r["unit_id"]: 1 for r in fallback["predict"]}, pre)
    audit = run(fallback, design, outcomes=reveal, sealed_sha256=pre["sealed_sha256"])["audit"]
    require(audit["primary"]["observed_delta"] == 1 and audit["joint"]["verified"] == 0
            and audit["interval"]["comparison"] == "above"
            and audit["decision"] == "insufficient_quality"
            and {"no_joint_verified", "below_min_coverage"} <= set(audit["flags"]),
            "纯回退即使全胜也不得视作结构通过确认")


def _check_varying_background(run, plan, design, labels):
    # 每项原来恒定的背景字段只在一对互补历史行中改变，两行同值、结局相反。
    # 由此训练背景列线性独立，原有候验格的对照与支持量均保留。
    history = plan["history"].copy()
    for key in plan["features"]:
        if key in ("prior_completions", "prior_contacts"):
            continue
        for base in (history[0], history[24]):  # (X,Z)=(0,0) 和 (1,1)
            x = base["x"].copy()
            if key.endswith("_flag"):
                x[key] = 1 - x[key]
            else:
                x[key] += 0.1 if key == "progress_fraction" else 1
            history.append(dict(base, x=x, unit_id=f"h{len(history)}"))
    trial = dict(plan, history=history)
    pre = run(trial, design)
    outcomes = _reveal(trial, labels, pre)
    report = run(trial, design, outcomes=outcomes, sealed_sha256=pre["sealed_sha256"])
    audit = report["audit"]
    require(not audit["flags"] and audit["primary"]["observed_delta"] == 20/24
            and "repeated_predictor_inputs" in audit["attribution_flags"]
            and audit["decision"] == audit["simultaneous_decision"] == "above_margin_pending_external_checks"
            and report["real_world_gain"] == "not_established",
            "完整变动背景下的合成越界仍须外部核查")
    # 独立构造一个门槛在两条下界之间的方案。两次核验各用本方案的事前收据。
    separate = dict(design, delta_bp=2500)
    pre = run(trial, separate)
    results = _reveal(trial, labels, pre)
    audit = run(trial, separate, outcomes=results, sealed_sha256=pre["sealed_sha256"])["audit"]
    require(audit["interval"]["comparison"] == "above" and audit["simultaneous95"]["comparison"] == "inconclusive"
            and audit["decision"] == "above_margin_pending_external_checks"
            and audit["simultaneous_decision"] == "inconclusive", "单科过线不能代替双科同时过线")
    _check_attribution(run, trial, design)


def _check_attribution(run, trial, design):
    # 历史各列仍有独立变化，确认组却只有 X=0。重复两个模板，不能据此认定样本独立。
    # Z=1 组 82/90 阳性，Z=0 组 8/10 阳性。打乱结构对应关系仍预期净胜 72 人。
    predict, labels = [], {}
    for template, n, positives in ((trial["predict"][2], 90, 82), (trial["predict"][0], 10, 8)):
        for j in range(n):
            uid = f"p{len(predict):02}"
            predict.append(dict(template, unit_id=uid))
            labels[uid] = int(j < positives)
    plan, design = dict(trial, predict=predict), dict(design, target_n=len(predict))
    pre = run(plan, design)
    outcomes = _reveal(plan, labels, pre)
    audit = run(plan, design, outcomes=outcomes, sealed_sha256=pre["sealed_sha256"])["audit"]
    require(audit["primary"]["observed_delta"] == 74/100 and audit["interval"]["comparison"] == "above"
            and audit["matched_control"]["excess_delta"] == 2/100
            and audit["historical"]["observed_delta"] == -6/100
            and audit["decision"] == "review_required"
            and {"repeated_predictor_inputs", "single_validation_background", "not_above_historical",
                 "shuffle_excess_not_above_margin"} <= set(audit["attribution_flags"]),
            "主项超过门槛但未胜历史多数且仅略优于错配，须暂停结构归因")


def _check(subject):
    api = _module()
    run = api.run
    plan, design, labels = _plan(subject)
    before = run(plan, design)
    rejected = _check_protocol(api, plan, design, before)
    ordinary = event_pilot.run(plan)
    seal, receipts = before["sealed_sha256"], before["unit_receipts"]
    require(before["real_world_gain"] == "not_established" and "audit" not in before
            and len(set(receipts)) == 24 and set(receipts).isdisjoint(ordinary["unit_receipts"])
            and ordinary["nonlinear"]["support"]["model_with_contrast"] == 24,
            "须逐人绑定确认试验专用收据，且每个背景格都有结构对照")
    outcomes = _reveal(plan, labels, before)
    rejected += check_rejection(run, plan, design, outcomes=outcomes, protocol_sha256=before["protocol_sha256"])
    rows = outcomes["results"]
    for sign in (1, -1):
        results = rows[::-1] if sign == 1 else [
            dict(r, state="not_occurred" if r["state"] == "occurred" else "occurred") for r in rows]
        shuffled = dict(plan, predict=plan["predict"][::-1]) if sign == 1 else plan
        report = run(shuffled, design, outcomes=dict(outcomes, results=results),
                     protocol_sha256=before["protocol_sha256"], sealed_sha256=seal)
        audit = report["audit"]
        aggregate = api.verify_counts(audit["counts"], design)
        require(all(aggregate[k] == audit[k] for k in ("interval", "simultaneous95"))
                and aggregate["interval"]["family_size"] == 1
                and aggregate["simultaneous95"]["family_size"] == 2
                and aggregate["interval"]["half_width"] < aggregate["simultaneous95"]["half_width"],
                "匿名汇总须复现逐人核验的主区间与同时区间")
        require(report["protocol_checked"] is True
                and report["sealed_sha256"] == seal and report["unit_receipts"] == receipts
                and report["real_world_gain"] == "not_established"
                and audit["primary"]["observed_delta"] == audit["joint"]["observed_delta"] == sign * 20/24
                and "constant_background" in audit["flags"]
                and audit["decision"] == ("review_required" if sign > 0 else "below_margin")
                and audit["interval"]["comparison"] == ("above" if sign > 0 else "below"),
                "翻转盲核结果只应反转净差，不应改变事前判据或收据")
    _check_quality(run, plan, design, before, outcomes)
    _check_varying_background(run, plan, design, labels)
    rejected += _check_registry(plan, design) + _check_rejections(run, plan, design, before, ordinary, outcomes)
    return dict(history_n=len(plan["history"]), enrolled=len(plan["predict"]), rejected=rejected)


def _check_rejections(run, plan, design, before, ordinary, outcomes):
    history, predict = plan["history"], plan["predict"]
    seal, receipts = before["sealed_sha256"], before["unit_receipts"]
    rows = outcomes["results"]
    rejected = 0
    # 弱背景计划的 x 也同步去掉对应列，确保拒收原因不是表头和数据不符。
    weak = dict(plan, features=plan["features"][1:])
    for part in ("history", "predict"):
        weak[part] = [dict(r, x={k: r["x"][k] for k in weak["features"]}) for r in plan[part]]
    grouped = dict(plan, social_context=True)
    for part in ("history", "predict"):
        grouped[part] = [dict(r, source="A", cluster=r["unit_id"]) for r in plan[part]]
    excluded = [weak, grouped]
    if plan["subject"] == "liuyao":
        direct = [{k: v for k, v in row.items() if k != "analysis"} for row in history]
        excluded.append(dict(plan, topic="reply_7d", history=direct))
    for trial in excluded:
        event_pilot.run(trial)
        rejected += check_rejection(run, trial, design)
    collision = [dict(predict[0], unit_id=history[0]["unit_id"]), *predict[1:]]
    rejected += check_rejection(run, dict(plan, predict=collision), design)
    rejected += check_rejection(run, plan, design, outcomes=outcomes)
    rejected += check_rejection(run, plan, design, outcomes=outcomes, sealed_sha256=ordinary["sealed_sha256"])
    revised = [dict(history[0], outcome=1-history[0]["outcome"]), *history[1:]]
    rejected += check_rejection(run, dict(plan, history=revised), design, outcomes=outcomes, sealed_sha256=seal)
    for name in ("delta_bp", "min_coverage_bp", "min_verified_bp"):
        changed = dict(design, **{name: design[name]+1})
        altered = run(plan, changed)
        require(altered["sealed_sha256"] != seal and set(receipts).isdisjoint(altered["unit_receipts"]),
                "门槛变动必须使原摘要和所有逐人收据失效")
        rejected += check_rejection(run, plan, changed, outcomes=outcomes, sealed_sha256=seal)
    # 只缩短名单及目标数，剩余人员的普通试点收据与原来一致，确认收据必须更新。
    smaller = run(dict(plan, predict=predict[:-1]), dict(design, target_n=23))
    require(set(receipts).isdisjoint(smaller["unit_receipts"]), "删人并改目标人数后仍沿用了旧收据")
    rejected += check_rejection(run, plan, dict(design, target_n=23))
    rejected += check_rejection(run, plan, dict(design, delta_bp=True))
    for bad in (rows[1:], [rows[1], *rows[1:]], [dict(rows[0], receipt=receipts[1]), *rows[1:]],
                [dict(rows[0], receipt=ordinary["unit_receipts"][0]), *rows[1:]]):
        rejected += check_rejection(run, plan, design, outcomes=dict(outcomes, results=bad), sealed_sha256=seal)
    return rejected


def selftest(subject=None):
    names = event_pilot.PILOTS if subject is None else (subject,)
    return dict(selftest="ok", synthetic=True, checks={name: _check(name) for name in names})
