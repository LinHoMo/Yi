"""每科冻结一项比较后，独立确认单位的配对错判降幅界。只做条件计算，不核实研究设计。"""
from decimal import Context, Decimal, localcontext
from fractions import Fraction
from math import inf, nextafter

if __package__:
    from .study_common import check_rejection, require
else:
    from study_common import check_rejection, require


def _half_width(n, family_size):
    # 单位差值在 [-1, 1]，双侧尾界为 2 exp(-n h² / 2)。用独立上下文，
    # 在对数、除法、开方后逐次向上取邻值，最后覆盖转为二进制浮点的舍入。
    with localcontext(Context(prec=50)):
        # 两科各冻结一项时，各用 0.025 的双侧尾界，并集界不要求两科相互独立。
        log_term = Decimal(40 * family_size).ln().next_plus()
        squared = (2 * log_term / n).next_plus()
        return nextafter(float(squared.sqrt().next_plus()), inf)


def _outward(value, direction):
    rounded = float(value)
    if (direction < 0 and rounded > value) or (direction > 0 and rounded < value):
        return nextafter(rounded, direction)
    return rounded


def _comparison(low, high, threshold):
    if low > threshold:
        return "above"
    if high < threshold:
        return "below"
    return "inconclusive"


def bounds(n, net, unknown, delta_bp, *, family_size=1):
    """n 为全入组数，net 为已核背景错数减增强错数，unknown 仅含未核异向者。

    未核同向者的差恒为零。先以全员为分母，允许每个未核异向者各取 ±1，
    再向两侧扩展 Hoeffding 半宽。无需假定随机失访。阈值按万分之一计。
    family_size=2 仅用于两科各一项的同时覆盖，每科只代入本科的独立确认单位。
    """
    require(all(type(x) is int for x in (n, net, unknown, delta_bp)), "人数、净差和阈值须为整数")
    require(n > 0 and unknown >= 0 and abs(net) + unknown <= n, "入组数、净差与未核分歧数不相容")
    require(0 <= delta_bp <= 9999, "事前增量阈值须为 0 至 9999 基点")
    require(type(family_size) is int and family_size in (1, 2), "仅支持一项或两科各一项事前比较")
    low, high = Fraction(net - unknown, n), Fraction(net + unknown, n)
    width = _half_width(n, family_size)
    margin = Fraction(width)
    ci = [_outward(max(-1, low - margin), -inf), _outward(min(1, high + margin), inf)]
    # 按对外区间判定。显示精度下与阈值重合也不算严格越过。
    design = "single_frozen_comparison" if family_size == 1 else "two_frozen_comparisons_one_per_subject"
    return dict(delta_bounds=[float(low), float(high)], ci95=ci, half_width=width, family_size=family_size,
                comparison=_comparison(*ci, delta_bp / 10000),
                assumptions=[design, "prespecified_endpoint_and_threshold",
                             "independent_confirmation_units", "fixed_sample_size"],
                real_world_gain="not_established")


def feasibility(n, discordant, delta_bp, *, family_size=1):
    """假定完整核验，固定两臂异向人数。只检查严格越界是否可能，不估计检验力。"""
    require(type(discordant) is int and discordant >= 0, "异向人数须为非负整数")
    best = bounds(n, discordant, 0, delta_bp, family_size=family_size)
    possible = best["comparison"] == "above"
    required = None
    if possible:
        # 同向者贡献零。异向者每有一人从负转正，净胜数增加 2。
        lo, hi = 0, discordant
        while lo < hi:
            wins = (lo + hi) // 2
            net = 2 * wins - discordant
            if bounds(n, net, 0, delta_bp, family_size=family_size)["comparison"] == "above":
                hi = wins
            else:
                lo = wins + 1
        required = 2 * lo - discordant
    return dict(comparison=best["comparison"], required_net=required, can_clear=possible,
                family_size=family_size)


def selftest():
    """人工构造计数，含相关记录当独立单位时的反例。"""
    base = bounds(200, 60, 0, 1000)
    missing = bounds(200, 60, 5, 1000)
    reverse = bounds(200, -60, 5, 0)
    require(base["comparison"] == "above" and missing["comparison"] == "inconclusive"
            and missing["delta_bounds"] == [55/200, 65/200]
            and reverse["comparison"] == "below"
            and reverse["ci95"] == [-x for x in reversed(missing["ci95"])],
            "未核异向者的极端补全或两臂互换错误")
    require(0.192 < base["half_width"] < 0.193
            and bounds(800, 240, 0, 1000)["half_width"] == base["half_width"] / 2,
            "双侧半宽或样本量缩放错误")
    for u in range(1, 141):
        wider = bounds(200, 60, u, 1000)
        require(wider["ci95"][0] <= base["ci95"][0] <= base["ci95"][1] <= wider["ci95"][1],
                "增加未核分歧不能缩窄区间")
        base = wider
    require(bounds(1, 1, 0, 0)["ci95"] == [-1, 1]
            and bounds(1000, 0, 1000, 9999)["delta_bounds"] == [-1, 1]
            and bounds(1000, 0, 1000, 9999)["comparison"] == "inconclusive",
            "极端入组或全员异向失访处理错误")
    require(_comparison(0.1, 0.2, 0.1) == _comparison(0, 0.1, 0.1) == "inconclusive"
            and bounds(10**40, 10**39, 0, 1000)["comparison"] == "inconclusive"
            and bounds(29, 29, 0, 5000)["comparison"] == "inconclusive"
            and bounds(30, 30, 0, 5000)["comparison"] == "above",
            "阈值等号、浮点近邻或基点换算错误")
    # 同一随机符号复制 16 次，错当 16 个独立单位会越过零。实际仅一个单位。
    copies = bounds(16, 16, 0, 0)
    require(copies["comparison"] == "above" and bounds(1, 1, 0, 0)["comparison"] == "inconclusive"
            and "independent_confirmation_units" in copies["assumptions"]
            and copies["real_world_gain"] == "not_established", "独立性反例或推论边界缺失")
    invalid = [(0, 0, 0, 0), (-1, 0, 0, 0), (2, 0, -1, 0), (2, 0, 3, 0),
               (2, 1, 2, 0), (2, -3, 0, 0), (2, 0, 0, -1), (2, 0, 0, 10000)]
    for i in range(4):
        for bad in (True, 0.0):
            row = [1, 0, 0, 0]
            row[i] = bad
            invalid.append(row)
    rejected = sum(check_rejection(bounds, *row) for row in invalid)
    paired = bounds(200, 60, 0, 1000, family_size=2)
    require(paired["comparison"] == "inconclusive" and paired["family_size"] == 2
            and 0.209 < paired["half_width"] < 0.210
            and "two_frozen_comparisons_one_per_subject" in paired["assumptions"],
            "双科并集界或预设范围错误")
    for family, minimum in ((1, 59), (2, 62)):
        tie = feasibility(10**40, 10**39, 1000, family_size=family)
        require(tie["comparison"] == "inconclusive" and not tie["can_clear"]
                and tie["required_net"] is None, "最优净差恰好等于阈值也不能判越界")
        short = feasibility(200, minimum - 1, 1000, family_size=family)
        require(not short["can_clear"] and short["required_net"] is None, "动用不可达的净胜数")
        for extra in (0, 1, 2):
            test = feasibility(200, minimum + extra, 1000, family_size=family)
            require(test["can_clear"] and test["required_net"] == minimum + extra % 2,
                    "严格越界所需净胜数未遵循异向人数的奇偶性")
    require(feasibility(200, 0, 5000)["comparison"] == "below"
            and feasibility(8, 8, 0)["can_clear"] and not feasibility(8, 8, 0, family_size=2)["can_clear"],
            "无分歧或只有单科能越界的情形未识别")
    for bad in (False, 0, 1.0, 3):
        rejected += check_rejection(bounds, 2, 0, 0, 0, family_size=bad)
        rejected += check_rejection(feasibility, 2, 0, 0, family_size=bad)
    for bad in (True, -1, 1.0, 3):
        rejected += check_rejection(feasibility, 2, bad, 0)
    return dict(selftest="ok", synthetic=True, rejected=rejected, independence_counterexample=True,
                family_coverage=True, parity_grid=True)
