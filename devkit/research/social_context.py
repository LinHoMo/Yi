"""相关簇与来源敏感性。仅复核已校验的研究，不估计独立人显著性。"""
from collections import defaultdict
from fractions import Fraction
import re

if __package__:
    from . import forecast_audit, study_common as common
else:
    import forecast_audit
    import study_common as common


_TAG = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]{0,63}")


def validate_units(study, units):
    """仅核 history、pairs 的名单，返回内部索引，不读结局。不得把索引附入报告。"""
    labels = {}
    for where, row in common.checked_rows(units, "units", {"unit_id", "cluster", "source"}, study, set()):
        tags = row["cluster"], row["source"]
        common.require(all(isinstance(x, str) and _TAG.fullmatch(x) for x in tags), where + "匿名标签无效")
        labels[row["unit_id"]] = tags
    history, pairs = ({r["unit_id"] for r in study[key]} for key in ("history", "pairs"))
    common.require(labels.keys() == history | pairs, "分组须与历史和候验名单逐人一致")
    trained = {labels[i][0] for i in history}
    common.require(trained.isdisjoint(labels[i][0] for i in pairs), "同一相关簇不可跨训练和验证")
    return labels


def source_counts(history, pairs, labels):
    """只统计各来源是否出现。未到期和弃权者也在名单上，不看结局。"""
    training, enrolled = ({labels[r["unit_id"]][1] for r in rows} for rows in (history, pairs))
    return dict(training=len(training), validation=len(enrolled), overlap=len(training & enrolled))


def _mean(items):
    return sum(items, Fraction()) / len(items) if items else None


def _range(items):
    return [float(min(items)), float(max(items))] if items else None


def _flip(delta, alternatives):
    return any(delta * x < 0 for x in alternatives) if delta and alternatives else None


def _erases_gain(delta, alternatives):
    if delta is None or delta <= 0 or not alternatives:
        return None
    return min(alternatives) <= 0


def _weighted(groups):
    """仅有已核者的组参与点估计。敏感性界包括所有到期组，各组人数固定。"""
    points, lows, highs = [], [], []
    for n, verified, net, unknown in groups:
        if verified:
            points.append(Fraction(net, verified))
        lows.append(Fraction(net - unknown, n))
        highs.append(Fraction(net + unknown, n))
    point = _mean(points)
    bounds = [_mean(lows), _mean(highs)] if lows else []
    return point, dict(observed_delta=float(point) if point is not None else None,
                       delta_bounds=list(map(float, bounds)) or None,
                       missing_can_flip=_flip(point, bounds))


def diagnose(study, as_of, *, units):
    """调用方先通过 forecast_audit.audit。权重敏感性沿用主比较的到期窗和双臂补位。"""
    labels = validate_units(study, units)
    cutoff = common.timestamp(as_of)
    history = study["history"]
    majority = common.history_summary(len(history), sum(r["outcome"] for r in history))["majority"]
    # 每行依次为到期人数、已核人数、已核净胜数、未知结局中两臂分歧人数。
    total = [0, 0, 0, 0]
    clusters, sources = (defaultdict(lambda: [0, 0, 0, 0]) for _ in range(2))
    for row in study["pairs"]:
        if common.timestamp(row["window_end"]) > cutoff:
            continue
        c, s = labels[row["unit_id"]]
        a, b = (majority if row[k] is None else row[k] for k in ("model", "baseline"))
        y = forecast_audit.OUTCOMES.get(row["state"])
        for counts in (total, clusters[c], sources[s]):
            counts[0] += 1
            counts[1] += y is not None
            counts[2] += (a == y) - (b == y)
            counts[3] += y is None and a != b

    mature, verified, net, unknown = total
    delta, person = _weighted([total] if mature else [])
    report = dict(scope="exploratory_only", real_world_gain="not_established",
                  reference="background_with_fallback", mature=mature, verified=verified,
                  source_counts=source_counts(history, study["pairs"], labels),
                  missing=mature-verified, missing_discordant=unknown, not_due=len(study["pairs"])-mature,
                  person=person, note="仅检查权重和逐组删除的敏感性。无法排除混杂或证明独立性、因果关系及真实增益。")
    for key, groups in (("cluster", clusters), ("source", sources)):
        equal, stats = _weighted(groups.values())
        # 固定预测下，只有实际剔除已核者且仍有可比记录才算一次。未核验组仍参与缺失界。
        leave = [Fraction(net-d, verified-k) for _, k, d, _ in groups.values() if 0 < k < verified]
        alternative = [equal] if equal is not None else []
        verified_groups = sum(k > 0 for _, k, _, _ in groups.values())
        report[key] = dict(stats, groups=len(groups), verified_groups=verified_groups,
                           insufficient_groups=verified_groups < 2,
                           equal_weight_flip=_flip(delta, alternative),
                           equal_weight_erases_gain=_erases_gain(delta, alternative),
                           leave_one_out_n=len(leave), leave_one_out_person_range=_range(leave),
                           leave_one_out_erases_gain=_erases_gain(delta, leave),
                           leave_one_out_flip=_flip(delta, leave))
    return report


def selftest():
    """集中于单簇的五次净胜会被逐人比较放大。两科分别验算，无真实记录。"""
    def t(day):
        return f"2026-01-{day:02d}T00:00Z"

    require = common.require
    for subject in ("liuyao", "bazi"):
        group = dict(subject=subject, topic="synthetic", version="test")
        history = [dict(group, unit_id=f"h{i}", observed_at=t(1), outcome=i) for i in (0, 1)]
        pairs = []
        units = [dict(unit_id=r["unit_id"], cluster="private_train", source="private_source") for r in history]
        for i in range(11):
            state = "occurred" if i < 8 else ("lost" if i == 8 else "pending")
            pairs.append(dict(group, unit_id=str(i), sealed_at=t(3), window_start=t(3),
                              window_end=t(5 if i == 10 else 4), state=state,
                              resolved_at=t(4) if i < 9 else None, model=None if i < 5 or i == 9 else 0,
                              baseline=0 if i < 5 else None))
            units.append(dict(unit_id=str(i), cluster="private_large" if i < 5 else f"g{min(i, 8)}",
                              source="private_source" if i < 5 else ("s2" if i < 7 else f"s{min(i, 8)}")))
        study = dict(group, history=history, pairs=pairs, train_end=t(1), registered_at=t(2),
                     validation_start=t(3), validation_end=t(5), unit_definition="合成单位", event_definition="合成事件")
        blind = group | {k: [dict(unit_id=r["unit_id"]) for r in study[k]] for k in ("history", "pairs")}
        require(len(validate_units(blind, units)) == len(units), "封存前须能只按名单检查")
        result = diagnose(study, t(4), units=units)
        primary = forecast_audit.audit(study, t(4))["background_with_fallback"]
        require(result["person"]["observed_delta"] == primary["observed_delta"] == 1/4
                and result["person"]["delta_bounds"] == primary["delta_bounds"] == [1/10, 3/10]
                and result["missing"] == 2 and result["not_due"] == 1, "补位、到期或缺失界错误")
        for key, effect, high in (("cluster", -1/2, 3/7), ("source", -1/3, 2/3)):
            stats = result[key]
            require(stats["observed_delta"] == effect and stats["equal_weight_flip"]
                    and stats["leave_one_out_flip"] and stats["leave_one_out_person_range"] == [-1, high],
                    "未检出群组权重和留一翻转")
        require("private_" not in str(result) and result == diagnose(study, t(4), units=units[::-1]),
                "泄漏标签或依赖行序")
        require(diagnose(study, t(3), units=units)["person"]["observed_delta"] is None, "未到期即比较")
        # 只在一处完成核验，删除没有已核者的来源不能充当稳定性证据。
        sparse = [dict(r, source="only") if r["unit_id"] in set("01234567") else r for r in units]
        single = diagnose(study, t(4), units=sparse)["source"]
        require(single["insufficient_groups"] and single["leave_one_out_n"] == 0
                and single["leave_one_out_flip"] is None and single["leave_one_out_person_range"] is None,
                "没有有效删组比较时误报稳定")
        tie = [dict(r, source="second") if r["unit_id"] in ("5","6","7") else r for r in units]
        equal = diagnose(study, t(4), units=tie)["source"]
        require(equal["observed_delta"] == 0 and equal["equal_weight_erases_gain"]
                and not equal["equal_weight_flip"], "等权归零与反号混淆")
    rejected = 0
    for patch in ({"cluster": "private_train"}, {"source": "空"}, {"cluster": "a b"}, {"source": None},
                  {"unit_id": "h0"}, {"unit_id": "replacement"}, {"outcome": 1}):
        rejected += common.check_rejection(diagnose, study, t(4), units=units[:-1]+[dict(units[-1], **patch)])
    rejected += common.check_rejection(diagnose, study, t(4), units=units[:-1])
    return dict(selftest="ok", synthetic=True, rejected=rejected, weighting_flip=True)
