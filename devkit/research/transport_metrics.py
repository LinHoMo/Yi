"""按人及按留出来源等权汇总独立重训后的配对差。训练集可重叠，不作独立折检验。"""
from fractions import Fraction

if __package__:
    from .study_common import check_rejection, require
else:
    from study_common import check_rejection, require


FIELDS = ("n", "verified", "net", "unknown_discordant", "answered")
CELLS = {"both_correct", "both_wrong", "model_only", "baseline_only"}
FLAGS = ("no_joint_verified", "gain_requires_fallback", "joint_opposes_primary")


def _decomposition(verified, net, fallback_verified, fallback_net):
    for n, d in ((verified, net), (fallback_verified, fallback_net)):
        require(type(n) is int and type(d) is int and abs(d) <= n, "分解人数或净差越界")
    primary_net = net + fallback_net
    flags = []
    if not verified:
        flags.append("no_joint_verified")
    if primary_net > 0 and net <= 0:
        flags.append("gain_requires_fallback")
    if net * primary_net < 0:
        flags.append("joint_opposes_primary")
    return dict(verified=verified, net=net, observed_delta=net / verified if verified else None,
                fallback_verified=fallback_verified, fallback_net=fallback_net, flags=flags)


def decompose(primary, joint):
    """把已核主项的净差分成共同作答和至少一臂回退两部分。"""
    for arm in (primary, joint):
        require(type(arm) is dict and type(arm.get("verified")) is int
                and type(arm.get("cells")) is dict and arm["cells"].keys() == CELLS,
                "分解须有已核人数及完整四格")
        cells = arm["cells"]
        require(all(type(n) is int and n >= 0 for n in cells.values())
                and sum(cells.values()) == arm["verified"], "已核人数与四格不符")
    a, b = primary["cells"], joint["cells"]
    require(all(b[k] <= a[k] for k in CELLS), "共同作答各格人数不得超过回退后主项")
    net = b["model_only"] - b["baseline_only"]
    return _decomposition(joint["verified"], net, primary["verified"] - joint["verified"],
                          a["model_only"] - a["baseline_only"] - net)


def combine_decompositions(parts):
    """逐人汇总后重判方向，另列各标志涉及的折数，避免异向来源相抵。"""
    require(type(parts) is list and parts, "至少需要一折分解")
    keys = ("verified", "net", "fallback_verified", "fallback_net")
    totals = dict.fromkeys(keys, 0)
    counts = {flag + "_folds": 0 for flag in FLAGS}
    for part in parts:
        require(type(part) is dict and all(k in part for k in keys), "分解计数缺失")
        checked = _decomposition(*(part[k] for k in keys))
        for key in keys:
            totals[key] += part[key]
        for flag in checked["flags"]:
            counts[flag + "_folds"] += 1
    return dict(_decomposition(**totals), **counts)


def _report(point, low, high):
    """先用有理数区分严格反号与恰好归零，最后才将报告值转为浮点。"""
    flip = None if not point else (low < 0 if point > 0 else high > 0)
    erase = low <= 0 if point is not None and point > 0 else None
    return dict(observed_delta=float(point) if point is not None else None,
                delta_bounds=[float(low), float(high)],
                missing_can_flip=flip, missing_can_erase_gain=erase)


def summarize_transport(rows):
    """一来源一折。net 是已核验者中背景错数减增强错数，正值表示增强少错。

    回退后的两臂同向时，未知结局无论填什么净差都为零。异向时可取 ±1。
    全员界按原入组人数计算，即使某来源全未核验也保留该来源及其等权份额。
    已核点值按实际核验人数计算。任一来源全未核验时，停止来源等权点估计。
    """
    require(type(rows) is list and rows, "至少需要一折来源汇总")
    folds = len(rows)
    total = dict.fromkeys(FIELDS, 0)
    points, lows, highs = [], [], []
    for i, row in enumerate(rows, 1):
        where = f"第 {i} 折"
        require(type(row) is dict and row.keys() == set(FIELDS), where + "汇总字段缺失或多余")
        require(all(type(row[k]) is int for k in FIELDS), where + "计数须为整数")
        n, verified, net, unknown, answered = (row[k] for k in FIELDS)
        require(n > 0 and 0 <= verified <= n and abs(net) <= verified, where + "人数或已核净差越界")
        require(0 <= unknown <= n - verified, where + "未知分歧数超过未核人数或为负")
        # 结构弃权后由历史多数补位，仍可能与背景预测异向。
        require(0 <= answered <= n, where + "结构作答人数越界")
        for key in FIELDS:
            total[key] += row[key]
        if verified:
            points.append(Fraction(net, verified))
        lows.append(Fraction(net - unknown, n))
        highs.append(Fraction(net + unknown, n))

    n, verified, net, unknown = (total[k] for k in FIELDS[:4])
    person = Fraction(net, verified) if verified else None
    complete = len(points) == folds
    source = sum(points) / folds if complete else None
    source_report = _report(source, sum(lows) / folds, sum(highs) / folds)
    source_report["equal_weight_flip"] = person * source < 0 if complete and person else None
    source_report["equal_weight_erases_gain"] = source <= 0 if complete and person > 0 else None
    comparable = complete and folds >= 2
    return dict(**total, missing=n - verified, folds=folds, verified_folds=len(points),
                all_sources_verified=complete, fully_verified=verified == n,
                positive_folds=sum(x > 0 for x in points), negative_folds=sum(x < 0 for x in points),
                tied_folds=sum(x == 0 for x in points),
                consistently_positive=min(points) > 0 if comparable else None,
                robustly_positive=min(lows) > 0 if comparable else None,
                person=_report(person, Fraction(net - unknown, n), Fraction(net + unknown, n)),
                source=source_report, scope="exploratory_only", real_world_gain="not_established",
                reference="background_with_fallback")


def selftest():
    """合成折汇总，不要求逐人数据。"""
    def fold(n, verified, net, unknown=0, answered=None):
        return dict(n=n, verified=verified, net=net, unknown_discordant=unknown,
                    answered=n if answered is None else answered)

    big, small = fold(8, 8, 4), fold(2, 2, -2)
    mixed = summarize_transport([big, small])
    require(mixed["person"]["observed_delta"] == 1/5 and mixed["source"]["observed_delta"] == -1/4
            and mixed["source"]["equal_weight_flip"] and mixed["source"]["equal_weight_erases_gain"]
            and mixed["fully_verified"] and mixed["positive_folds"] == mixed["negative_folds"] == 1
            and not mixed["consistently_positive"], "逐人正差在来源等权后应反号")

    # 一折全未核，三人中仅两人两臂异向。唯一已核来源不能独占等权点估计。
    empty = fold(3, 0, 0, 2, 1)
    sparse = summarize_transport([big, empty])
    require(sparse["person"]["observed_delta"] == 1/2 and sparse["source"]["observed_delta"] is None
            and sparse["person"]["delta_bounds"] == [2/11, 6/11]
            and sparse["source"]["delta_bounds"] == [-1/12, 7/12]
            and sparse["verified_folds"] == 1 and sparse["folds"] == 2 and sparse["answered"] == 9
            and not sparse["all_sources_verified"] and sparse["tied_folds"] == 0
            and sparse["consistently_positive"] is sparse["robustly_positive"] is None,
            "整折未核时误报点估计、平局或丢失全员界")
    none = summarize_transport([empty, fold(1, 0, 0, 0, 0)])
    require(none["verified_folds"] == 0 and none["person"]["observed_delta"] is None
            and none["person"]["delta_bounds"] == [-1/2, 1/2]
            and none["source"]["delta_bounds"] == [-1/3, 1/3], "全未核时分母错误")

    # 1/6 - 1/2 + 1/3 精确为零，逐项先转浮点会误判为负。
    tied = [fold(6, 6, 1), fold(2, 2, -1), fold(3, 3, 1)]
    zero = summarize_transport(tied)
    require(zero == summarize_transport(tied[::-1]) and zero["source"]["observed_delta"] == 0
            and zero["source"]["delta_bounds"] == [0, 0] and zero["source"]["equal_weight_erases_gain"]
            and not zero["source"]["equal_weight_flip"], "来源等权归零误判为反号")
    erased = summarize_transport([fold(3, 2, 1, 1), fold(2, 1, 1, 1)])
    require(erased["consistently_positive"] and not erased["robustly_positive"]
            and erased["person"]["delta_bounds"] == [0, 4/5]
            and erased["source"]["delta_bounds"] == [0, 5/6]
            and all(erased[k]["missing_can_erase_gain"] and not erased[k]["missing_can_flip"]
                    for k in ("person", "source")), "缺失恰好抹平正差时不应报反号")
    require(summarize_transport([big, fold(4, 3, 2, 1)])["robustly_positive"], "下界全正未识别")
    fallback = summarize_transport([fold(3, 1, 1, 2, 0)])
    require(fallback["person"]["missing_can_flip"] and fallback["consistently_positive"] is None,
            "忽略回退分歧或用单折证明跨来源一致")

    invalid = [[], None, [None], [{}], [dict(big, outcome=1)], [fold(0, 0, 0)],
               [fold(1, -1, 0)], [fold(1, 2, 0)], [fold(2, 1, -2)], [fold(1, 0, 1)],
               [fold(3, 2, 1, 2)], [fold(3, 1, 0, -1)], [fold(2, 1, 1, 0, -1)],
               [fold(2, 1, 1, 0, 3)]]
    invalid.extend([big, dict(small, **{key: value})] for key in FIELDS for value in (True, 0.0))
    rejected = sum(check_rejection(summarize_transport, rows) for rows in invalid)
    def arm(wins, losses):
        return dict(verified=wins + losses, cells=dict(model_only=wins, baseline_only=losses,
                                                       both_correct=0, both_wrong=0))

    opposed = decompose(arm(10, 5), arm(0, 5))
    abstained = decompose(arm(3, 0), arm(0, 0))
    require(opposed["net"] == -5 and opposed["fallback_net"] == 10
            and opposed["flags"] == ["gain_requires_fallback", "joint_opposes_primary"]
            and abstained["observed_delta"] is None
            and abstained["flags"] == ["no_joint_verified", "gain_requires_fallback"],
            "未识别共同作答反向或只靠回退的正差")
    combined = combine_decompositions([opposed, abstained, decompose(arm(5, 0), arm(5, 0))])
    require(combined == dict(verified=10, net=0, observed_delta=0, fallback_verified=13, fallback_net=13,
                             flags=["gain_requires_fallback"], no_joint_verified_folds=1,
                             gain_requires_fallback_folds=2, joint_opposes_primary_folds=1),
            "共同作答汇总归零或逐折标志计数错误")
    for a, b in ((arm(0, 1), arm(1, 0)), (arm(-1, 1), arm(0, 0)), (arm(1, 1), arm(True, 0)),
                 (dict(arm(1, 0), verified=2), arm(0, 0))):
        rejected += check_rejection(decompose, a, b)
    for parts in ([], [dict(opposed, fallback_verified=-1)], [dict(opposed, net=True)]):
        rejected += check_rejection(combine_decompositions, parts)
    return dict(selftest="ok", synthetic=True, rejected=rejected, weighting_flip=True,
                unverified_source=True, exact_zero=True)
