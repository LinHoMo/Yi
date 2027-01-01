"""从匿名配对四格及未核人数复算确认区间。汇总表无法核实名单、训练、封存或独立性。"""
if __package__:
    from . import confirmation_bounds as intervals, confirmation_design as admission, transport_metrics
    from .study_common import check_rejection, require
else:
    import confirmation_bounds as intervals
    import confirmation_design as admission
    import transport_metrics
    from study_common import check_rejection, require


def _fallback_diagnostic(split):
    """仅披露回退净差在全员净差中的占比，不把它变成新的判定门。"""
    total = split["net"] + split["fallback_net"]
    if total <= 0:
        return dict(fallback_net_share=None, fallback_net_share_numerator=None,
                    fallback_net_share_denominator=None, fallback_dominates=False)
    return dict(fallback_net_share=split["fallback_net"] / total,
                fallback_net_share_numerator=split["fallback_net"],
                fallback_net_share_denominator=total,
                fallback_dominates=split["fallback_net"] > split["net"])


ARMS = ("primary", "joint")
FIELDS = {"cells", "missing", "missing_discordant"}


def _arm(row, *, project=False):
    require(type(row) is dict and (FIELDS <= row.keys() if project else row.keys() == FIELDS),
            "每组只取配对四格、未核人数及未核异向人数")
    cells = row["cells"]
    require(type(cells) is dict and cells.keys() == transport_metrics.CELLS, "须有完整且仅有标准四格")
    missing, unknown = row["missing"], row["missing_discordant"]
    require(all(type(v) is int and v >= 0 for v in (*cells.values(), missing, unknown)),
            "各格人数须为非负整数")
    require(unknown <= missing, "未核异向人数超过未核人数")
    return dict(cells=cells.copy(), missing=missing, missing_discordant=unknown)


def from_audit(audit):
    """从逐人审计结果摘取计数。不会导出个体、收据、分组或衍生估计。"""
    require(type(audit) is dict and all(k in audit for k in ARMS), "缺少含回退主项或共同作答项")
    return {k: _arm(audit[k], project=True) for k in ARMS}


def verify(counts, design):
    """逐格核对共同作答是否为主项子集。覆盖看共同作答全体，核验看主项全体。"""
    admission.validate_design(design)
    require(type(counts) is dict and counts.keys() == set(ARMS), "只接受主项与共同作答项计数")
    primary, joint = (_arm(counts[k]) for k in ARMS)
    for arm in (primary, joint):
        arm["verified"] = sum(arm["cells"].values())
    n = primary["verified"] + primary["missing"]
    require(n == design["target_n"], "主项已核与未核人数之和须等于事前目标人数")
    split = transport_metrics.decompose(primary, joint)
    # 仅比较未核总数会漏掉把主项的异向缺失错记为共同作答同向缺失的情形。
    require(joint["missing_discordant"] <= primary["missing_discordant"]
            and joint["missing"] - joint["missing_discordant"]
            <= primary["missing"] - primary["missing_discordant"],
            "共同作答未核同向、异向人数均不得超过对应主项")
    net = split["net"] + split["fallback_net"]
    interval = intervals.bounds(n, net, primary["missing_discordant"], design["delta_bp"])
    answered = joint["verified"] + joint["missing"]
    flags = []
    if 10000 * answered < design["min_coverage_bp"] * n:
        flags.append("below_min_coverage")
    if 10000 * primary["verified"] < design["min_verified_bp"] * n:
        flags.append("below_min_verified")
    if not primary["verified"]:
        flags.append("no_verified_outcomes")
    if not joint["verified"]:
        flags.append("no_joint_verified")
    return dict(scope="counts_only", real_world_gain="not_established", n=n, net=net,
                coverage=answered/n, verified_fraction=primary["verified"]/n,
                decomposition=split, fallback_diagnostic=_fallback_diagnostic(split),
                interval=interval, quality_flags=flags)


def selftest():
    design = dict(target_n=20, delta_bp=1000, min_coverage_bp=6000, min_verified_bp=8000)
    a = dict(cells=dict(both_correct=5, both_wrong=3, model_only=6, baseline_only=2),
             missing=4, missing_discordant=1)
    b = dict(cells=dict(both_correct=4, both_wrong=2, model_only=1, baseline_only=2),
             missing=3, missing_discordant=1)
    counts = dict(primary=a, joint=b)
    exported = from_audit(dict(primary=dict(a, verified=16), joint=dict(b, verified=9), flags=[]))
    require(exported == counts and exported["primary"]["cells"] is not a["cells"], "投影夹带派生信息或共享原表")
    report = verify(exported, design)
    require(report["scope"] == "counts_only" and report["real_world_gain"] == "not_established"
            and "decision" not in report and report["quality_flags"] == []
            and report["n"] == 20 and report["net"] == 4 and report["coverage"] == 12/20
            and report["verified_fraction"] == 16/20 and report["interval"]["delta_bounds"] == [3/20, 5/20]
            and report["decomposition"]["net"] == -1 and report["decomposition"]["fallback_net"] == 5,
            "共同作答反向、回退净差、全员缺失界或基点等号不符")
    positive = verify(dict(
        primary=dict(cells=dict(both_correct=70, both_wrong=40, model_only=70, baseline_only=20),
                     missing=0, missing_discordant=0),
        joint=dict(cells=dict(both_correct=30, both_wrong=20, model_only=35, baseline_only=15),
                   missing=0, missing_discordant=0)),
        dict(target_n=200, delta_bp=1000, min_coverage_bp=1, min_verified_bp=1))
    require(positive["net"] == 50 and positive["decomposition"]["net"] == 20
            and positive["decomposition"]["fallback_net"] == 30
            and positive["fallback_diagnostic"] == dict(
                fallback_net_share=0.6, fallback_net_share_numerator=30,
                fallback_net_share_denominator=50, fallback_dominates=True),
            "回退占主项净差多数时须显式披露诊断，不得静默混入增量")
    no_gain = verify(dict(
        primary=dict(cells=dict(both_correct=20, both_wrong=20, model_only=10, baseline_only=20),
                     missing=0, missing_discordant=0),
        joint=dict(cells=dict(both_correct=20, both_wrong=20, model_only=5, baseline_only=15),
                   missing=0, missing_discordant=0)),
        dict(target_n=70, delta_bp=1000, min_coverage_bp=1, min_verified_bp=1))
    require(no_gain["net"] == -10 and no_gain["fallback_diagnostic"] == dict(
        fallback_net_share=None, fallback_net_share_numerator=None,
        fallback_net_share_denominator=None, fallback_dominates=False),
            "非正全员净差不得伪造回退占比")
    higher = dict(design, min_coverage_bp=6001, min_verified_bp=8001)
    require(verify(counts, higher)["quality_flags"] == ["below_min_coverage", "below_min_verified"],
            "覆盖或核验略低于门槛时漏报")
    zero = dict(cells=dict.fromkeys(a["cells"], 0), missing=0, missing_discordant=0)
    lost = verify(dict(primary=dict(zero, missing=20, missing_discordant=20), joint=zero), design)
    require(lost["interval"]["delta_bounds"] == [-1, 1]
            and lost["quality_flags"] == ["below_min_coverage", "below_min_verified",
                                          "no_verified_outcomes", "no_joint_verified"],
            "全员未核异向与零覆盖须保留全部限制")
    # 低于一半恰好一人，直接用浮点比例会把两个门槛都判成等号。
    half = 10**20
    almost = dict(zero, cells=dict(zero["cells"], both_correct=half-1))
    precise = verify(dict(primary=dict(almost, missing=half+1), joint=almost),
                     dict(design, target_n=2*half, min_coverage_bp=5000, min_verified_bp=5000))
    require(precise["quality_flags"] == ["below_min_coverage", "below_min_verified"],
            "不能用显示舍入后的比例判断是否达标")
    bad = [None, {}, dict(counts, unit_id="extra"), dict(primary=a),
           dict(counts, primary=dict(a, missing=5)), dict(counts, joint=dict(b, verified=9)),
           dict(counts, joint=dict(b, cells=dict(b["cells"], extra=0))),
           dict(counts, joint=dict(b, cells={})), dict(counts, primary=dict(a, missing_discordant=5)),
           dict(counts, joint=dict(b, missing_discordant=2)),
           dict(counts, joint=dict(b, missing=4, missing_discordant=0))]
    for key in a["cells"]:
        for value in (True, 0.0, -1, a["cells"][key]+1):
            bad.append(dict(counts, joint=dict(b, cells=dict(b["cells"], **{key: value}))))
    for key in ("missing", "missing_discordant"):
        for value in (False, 1.0, -1):
            bad.append(dict(counts, joint=dict(b, **{key: value})))
    rejected = sum(check_rejection(verify, item, design) for item in bad)
    rejected += check_rejection(verify, counts, dict(design, delta_bp=True))
    return dict(selftest="ok", synthetic=True, rejected=rejected)
