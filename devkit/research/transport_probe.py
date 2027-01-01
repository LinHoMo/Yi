"""留一来源重训的合成反例。仅检验算法，不使用个人记录或现实结局。"""
from copy import deepcopy
from datetime import timedelta, timezone
from itertools import product

if __package__:
    from . import event_pilot
    from .study_common import check_rejection, require, timestamp
else:
    import event_pilot
    from study_common import check_rejection, require, timestamp


def _analysis(template, subject, z):
    """只改变合成投影的结构位 Z。每行深拷贝，便于逐人篡改测试。"""
    row = deepcopy(template)
    if subject == "bazi" and z:
        strength = row["strength"]
        strength["details"][1]["w"] += 0.25
        strength["sheng_fu"] += 0.25
        score = round(strength["sheng_fu"] - strength["ke_xie_hao"], 2)
        strength["strength_score"] = row["conclusion"]["strength_score"] = score
    if subject == "liuyao" and not z:
        conclusion = row["conclusion"]
        conclusion["方向"] = conclusion["verdict"] = "凶"
        conclusion["judgment"].update(direction="不成", cell="不成·高", base_cell="不成·高", verdict_now="凶")
        row["thinking_chain"]["step5_synthesis"].update(verdict="凶", present_verdict="凶", rescue_verdict="凶")
    return row


def _plan(subject):
    require(subject in event_pilot.PILOTS, "无效科别")
    template, _ = event_pilot.fixture(subject, learned_reply=subject == "liuyao")
    plan = dict(template, social_context=True, history=[], predict=[])
    key, = plan["features"]
    axes = {}
    # 三源各有等大的 2×2 背景 X、结构 Z 格。合并后两系数皆正，留 A 或 B 后皆负。
    for source, x, z in product("ABC", range(2), range(2)):
        bx, bz = (2, 5) if source != "C" else (-3, -8)
        positives = 12 + bx * (2*x - 1) + bz * (2*z - 1)
        for partition, size in (("history", 24), ("predict", 5)):
            base = template[partition][0]
            for j in range(size):
                uid = f"{partition[0]}{x}{z}{j:02}{source}"
                row = dict(unit_id=uid, source=source, cluster="g" + uid, sealed_at=base["sealed_at"],
                           x={key: x}, analysis=_analysis(base["analysis"], subject, z))
                if partition == "history":
                    row.update(outcome=int(j < positives), observed_at=base["observed_at"])
                else:
                    axes[uid] = source, x, z, j
                plan[partition].append(row)
    # 同一批中故意混用两个等价时区表示，检查封存时点是否以 UTC 比较。
    first = plan["predict"][0]
    first["sealed_at"] = timestamp(first["sealed_at"]).astimezone(timezone(timedelta(hours=9))).isoformat()
    return plan, axes


def _reveal(plan, axes, sealed):
    outcomes = {k: plan[k] for k in ("subject", "topic", "version")}
    outcomes["results"] = []
    for uid, receipt in zip(sorted(axes), sealed["unit_receipts"], strict=True):
        source, x, z, j = axes[uid]
        label = (1-x if j < 4 else z) if source != "C" else (x if j < 4 else 1-z)
        outcomes["results"].append(dict(unit_id=uid, receipt=receipt, resolved_at=plan["analysis_at"],
                                        state="occurred" if label else "not_occurred"))
    return outcomes


def _runner():
    if __package__:
        from .transport import run
    else:
        from transport import run
    return run


def fixture(subject):
    """按专用试验协议先锁三折与合并对照，再构造候验标签。"""
    plan, axes = _plan(subject)
    sealed = _runner()(plan)
    return plan, _reveal(plan, axes, sealed)


def _check_fallback(run, plan, axes):
    # 每源只留一格有结构的候验。共同作答者全输，回退者净胜 10/15。
    kept = {uid for uid, (s, x, z, _) in axes.items() if (x, z) == ((1, 0) if s == "C" else (0, 1))}
    subset = dict(plan, predict=[r if r["unit_id"] in kept else dict(r, analysis=None) for r in plan["predict"]])
    sealed = run(subset)
    outcomes = _reveal(subset, axes, sealed)
    for lost in (False, True):
        rows = [dict(r, state="lost" if lost and r["unit_id"] in kept else "occurred")
                for r in outcomes["results"]]
        report = run(subset, outcomes=dict(outcomes, results=rows), sealed_sha256=sealed["sealed_sha256"])
        audit = report["audit"]
        primary = 2/3 if lost else 1/4
        require(report["answered"] == 15 and audit["person"]["observed_delta"] == primary
                and all(f["answered"] == 5 and f["audit"]["observed_delta"] == primary
                        and f["joint"]["verified"] == (0 if lost else 5) for f in report["folds"]),
                "失访不改变作答数，含回退的主项须按已核人数重算")
        for result, sources in [(audit, 3), *((fold, 1) for fold in report["folds"])]:
            d = result["decomposition"]
            verified = 0 if lost else 5 * sources
            require(d["verified"] == verified and d["net"] == -verified
                    and d["observed_delta"] == (None if lost else -1)
                    and d["fallback_verified"] == 15 * sources and d["fallback_net"] == 10 * sources
                    and set(d["flags"]) == {"gain_requires_fallback",
                                           "no_joint_verified" if lost else "joint_opposes_primary"},
                    "共同作答与回退净差未分离，或漏报反向和整组缺失")


def _check(subject):
    run = _runner()
    plan, axes = _plan(subject)
    before = run(plan)
    seal = before["sealed_sha256"]
    require(before["enrolled"] == before["answered"] == len(set(before["unit_receipts"])) == 60
            and len(before["folds"]) == 3 and "audit" not in before, "封存前人数、来源或收据异常")
    for fold in before["folds"]:
        require(fold["history_n"] == 192 and fold["enrolled"] == fold["answered"] == 20
                and "audit" not in fold, "每折须剔除本源历史并保留全部候验")
    ordinary = event_pilot.run(plan)
    require(set(before["unit_receipts"]).isdisjoint(ordinary["unit_receipts"]), "与合并试点混用了收据")
    outcomes = _reveal(plan, axes, before)
    rows = outcomes["results"]

    # 合并净胜 10/60。留源后每折净胜 −10/20。若只重训增强或背景，分别为 2/60、−22/60。
    # 顺序翻转仍须按编号配对；翻转结局只改变核验值，不改变预测和封存摘要。
    for sign in (1, -1):
        results = list(reversed(rows)) if sign == 1 else [
            dict(r, state="not_occurred" if r["state"] == "occurred" else "occurred") for r in rows]
        report = run(plan, outcomes=dict(outcomes, results=results), sealed_sha256=seal)
        require(report["sealed_sha256"] == seal and report["unit_receipts"] == before["unit_receipts"]
                and report["audit"]["pooled"]["observed_delta"] == sign * (10/60)
                and report["audit"]["person"]["observed_delta"] == sign * (-30/60)
                and [f["audit"]["observed_delta"] for f in report["folds"]] == [sign * (-10/20)] * 3,
                "合并与留源重训未按预期反向，或结局改变了事前预测")

    missing = [dict(row, state="lost") if axes[row["unit_id"]][0] == "C" else row for row in rows]
    sparse = run(plan, outcomes=dict(outcomes, results=missing), sealed_sha256=seal)
    require(sparse["audit"]["person"]["observed_delta"] == -1/2
            and sparse["audit"]["source"]["observed_delta"] is None
            and sum(f["audit"]["observed_delta"] is None for f in sparse["folds"]) == 1,
            "遗漏整折失访，或把缺失折当作平局")

    history, predict = plan["history"], plan["predict"]
    abstain = [dict(r, analysis=None) if r["source"] == "C" else r for r in predict]
    partial = run(dict(plan, predict=abstain))
    require(partial["enrolled"] == 60 and partial["answered"] == 40
            and sorted(f["answered"] for f in partial["folds"]) == [0, 20, 20],
            "整折结构弃权仍应保留原始分母")
    _check_fallback(run, plan, axes)
    rejected = 0
    # 同一来源内跨阶段复用编号或簇，每一折恰好只看见其中一边。
    for key in ("unit_id", "cluster"):
        collision = [dict(predict[0], **{key: history[0][key]}), *predict[1:]]
        rejected += check_rejection(run, dict(plan, predict=collision))
    for field, units in (("history", history), ("predict", predict)):
        # 同一簇跨来源，但仍处在同一阶段，普通训练/候验隔离检查无法识别。
        crossed = [dict(units[0], cluster=units[-1]["cluster"]), *units[1:]]
        rejected += check_rejection(run, dict(plan, **{field: crossed}))
    # 只有留 A 的历史单类，合并训练仍然两类俱全。
    degenerate = [r if r["source"] == "A" else dict(r, outcome=0) for r in history]
    rejected += check_rejection(run, dict(plan, history=degenerate))
    rejected += check_rejection(run, dict(plan, predict=[r for r in predict if r["source"] != "C"]))
    rejected += check_rejection(run, dict(plan, history=[dict(r, source="A") for r in history],
                                          predict=[dict(r, source="A") for r in predict]))
    earlier = (timestamp(plan["validation_start"]) - timedelta(minutes=1)).isoformat()
    split = [dict(predict[0], sealed_at=earlier, analysis=None), *predict[1:]]
    rejected += check_rejection(run, dict(plan, validation_start=earlier, predict=split))
    rejected += check_rejection(run, dict(plan, source_holdout=True))
    rejected += check_rejection(run, dict(plan, social_context=False))
    rejected += check_rejection(run, plan, outcomes=outcomes)
    rejected += check_rejection(run, plan, outcomes=outcomes, sealed_sha256="0"*64)
    for altered in (history[1:], [dict(history[0], outcome=1-history[0]["outcome"]), *history[1:]]):
        rejected += check_rejection(run, dict(plan, history=altered), outcomes=outcomes, sealed_sha256=seal)
    for bad in (rows[1:], [rows[1], *rows[1:]],
                [dict(rows[0], receipt=rows[1]["receipt"]), *rows[1:]],
                [dict(rows[0], receipt=ordinary["unit_receipts"][0]), *rows[1:]]):
        rejected += check_rejection(run, plan, outcomes=dict(outcomes, results=bad), sealed_sha256=seal)
    return dict(history_n=len(history), enrolled=len(predict), folds=len(before["folds"]), rejected=rejected)


def selftest(subject=None):
    names = event_pilot.PILOTS if subject is None else (subject,)
    return dict(selftest="ok", synthetic=True, checks={name: _check(name) for name in names})
