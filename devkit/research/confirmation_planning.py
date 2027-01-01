"""确认试验的事前样本预算。只接受匿名设计与假设，不接收个体、结局或观察到的增量。"""
from decimal import Context, Decimal, ROUND_CEILING, ROUND_FLOOR, localcontext

if __package__:
    from . import confirmation_bounds as intervals
    from .confirmation_design import validate_design
    from .study_common import check_rejection, require
else:
    import confirmation_bounds as intervals
    from confirmation_design import validate_design
    from study_common import check_rejection, require


BP = 10000
RANGES = {"effect_bp": (-BP, BP), "unknown_discordant_bp": (0, BP),
          "discordant_bp": (0, BP), "power_bp": (1, BP-1)}


def _required_n(gap_bp, power_bp, family):
    """严格大于平方后的实数界。用上下界核对整数部分，避免舍入到错误一侧。"""
    if gap_bp <= 0:
        return None

    def integer_part(rounding, step):
        with localcontext(Context(prec=50, rounding=rounding)):
            # Decimal 的 ln / sqrt 自用最近舍入，须向外取邻值。
            def radius(x):
                return step((2 * step(x.ln())).sqrt())
            h = radius(Decimal(40 * family))
            e = radius(Decimal(BP) / (BP - power_bp))
            root = (h + e) * BP / gap_bp
            return int(root * root)

    lower = integer_part(ROUND_FLOOR, Decimal.next_minus)
    upper = integer_part(ROUND_CEILING, Decimal.next_plus)
    require(lower == upper, "样本预算过于接近整数，精度不足以确定严格边界")
    return max(2, upper + 1)


def _scenario(n, discordant, delta, gap, power, family):
    required = _required_n(gap, power, family)
    # 正向沿用确认工具的奇偶网格。反向最有利情形是每位异向者均由背景方胜出。
    positive = intervals.feasibility(n, discordant, delta, family_size=family)
    negative = intervals.bounds(n, -discordant, 0, delta, family_size=family)
    return dict(required_n=required, meets_budget=required is not None and n >= required,
                feasibility=positive, can_rule_below=negative["comparison"] == "below")


def plan_sample(design, assumptions):
    """每科独立计算。异向率只用于固定人数的可达性场景，不参与充分预算。

    未核异向每人最坏可把已补全的全员净差拉回 2/n。若假设均值与门槛的
    距离超过 2r+h+e，在未核异向率不超过 r 的同时仍未严格越界，必有全数据
    样本均值向不利方向偏离至少 e。故两事件的交集有单侧 Hoeffding 上界 β，
    即使失访与结局相关。此处没有按「上限成立」筛人后再计算条件概率。
    """
    validate_design(design)
    require(type(assumptions) is dict and set(assumptions) == {"subject", *RANGES},
            "预算假设字段缺失或多余")
    subject = assumptions["subject"]
    require(type(subject) is str and subject in ("bazi", "liuyao"), "预算只支持单科八字或六爻")
    for key, (lo, hi) in RANGES.items():
        require(type(assumptions[key]) is int and lo <= assumptions[key] <= hi,
                f"{key} 须为 {lo} 至 {hi} 的非布尔整数")
    n, delta = design["target_n"], design["delta_bp"]
    effect, power = assumptions["effect_bp"], assumptions["power_bp"]
    unknown, rate = assumptions["unknown_discordant_bp"], assumptions["discordant_bp"]
    gap = abs(effect - delta) - 2 * unknown
    answered = (n * design["min_coverage_bp"] + BP - 1) // BP
    verified = (n * design["min_verified_bp"] + BP - 1) // BP
    d, cap = n * rate // BP, n * unknown // BP
    flags = []
    if abs(effect) > rate:
        flags.append("effect_exceeds_discordance")
    if unknown > rate:
        flags.append("unknown_cap_exceeds_discordance")
    if cap > n - verified:
        flags.append("unknown_cap_exceeds_allowed_missing")
    # 预期异向率不是硬上限。即使场景取零，最低核验率本身也未必保证未核异向足够少。
    if n - verified > cap:
        flags.append("verification_floor_does_not_enforce_unknown_cap")
    if gap <= 0:
        flags.append("no_positive_gap")
    return dict(
        scope="sample_planning_only", real_world_gain="not_established", subject=subject,
        design=dict(design), assumptions=dict(assumptions), gap_bp=gap,
        direction="above" if effect > delta else "below" if effect < delta else "equal",
        target=dict(n=n, min_answered=answered, max_unanswered=n-answered, min_verified=verified,
                    max_missing=n-verified, max_unknown_discordant=cap, discordant=d),
        single=_scenario(n, d, delta, gap, power, 1),
        simultaneous=_scenario(n, d, delta, gap, power, 2),
        flags=flags,
        limits=("只作事前假设。须冻结开发与比较、固定独立人数，且假设平均效应成立。"
                "达到充分预算时，未核异向率不超上限且区间未在假设方向严格越界的联合事件的无条件概率"
                "至多为 1−power_bp/10000。双科只调整区间同时覆盖，此概率界逐科适用。"
                "不保证招募质量、审核通过或给定失访条件下的检验力。"
                "完全核验场景的 feasibility 只看高于门槛，can_rule_below 只看低于门槛。"))


def selftest():
    design = dict(target_n=2035, delta_bp=1000, min_coverage_bp=7500, min_verified_bp=9000)
    a = dict(subject="bazi", effect_bp=2200, unknown_discordant_bp=100,
             discordant_bp=6000, power_bp=8000)
    result = plan_sample(design, a)
    require(result["direction"] == "above" and result["gap_bp"] == 1000
            and result["single"]["required_n"] == 2035 and result["single"]["meets_budget"]
            and result["simultaneous"]["required_n"] == 2261 and not result["simultaneous"]["meets_budget"]
            and result["flags"] == ["verification_floor_does_not_enforce_unknown_cap"],
            "单科或双科样本预算与未核上限提示错误")
    require(result["target"] == dict(n=2035, min_answered=1527, max_unanswered=508, min_verified=1832,
                                     max_missing=203, max_unknown_discordant=20, discordant=1221),
            "作答、核验或失访的整数边界错误")
    reverse = plan_sample(design, dict(a, subject="liuyao", effect_bp=-200))
    require(reverse["direction"] == "below" and reverse["single"] == result["single"]
            and reverse["simultaneous"] == result["simultaneous"], "反向等距预算不同")
    for name, n in (("single", 2035), ("simultaneous", 2261)):
        require(plan_sample(dict(design, target_n=n), a)[name]["meets_budget"]
                and not plan_sample(dict(design, target_n=n-1), a)[name]["meets_budget"],
                "少一名仍被判足额")
    for effect in (800, 1000, 1200):
        no_gap = plan_sample(design, dict(a, effect_bp=effect))
        require(no_gap["single"]["required_n"] is None and not no_gap["simultaneous"]["meets_budget"]
                and "no_positive_gap" in no_gap["flags"], "失访可抵消全部距离时误给预算")
    sparse = plan_sample(dict(design, min_verified_bp=10000), dict(a, discordant_bp=0))
    require(sparse["single"]["required_n"] == 2035 and not sparse["single"]["feasibility"]["can_clear"]
            and sparse["single"]["can_rule_below"] and sparse["flags"] == [
                "effect_exceeds_discordance", "unknown_cap_exceeds_discordance",
                "unknown_cap_exceeds_allowed_missing"], "异向情景被用于压低预算或影响方向")
    require("verification_floor_does_not_enforce_unknown_cap" in
            plan_sample(design, dict(a, discordant_bp=0))["flags"], "预期异向率不能替代未核上限")
    require(_required_n(1, 9999, 2) == 5259652870 and _required_n(19999, 1, 1) == 2,
            "极端把握程度、效应或人数错误")
    bad = [None, [], dict(a, outcome=1), dict(a, subject="both"), dict(a, subject=[])]
    bad.extend({k: v for k, v in a.items() if k != key} for key in a)
    for key, (lo, hi) in RANGES.items():
        bad.extend(dict(a, **{key: v}) for v in (lo-1, hi+1, True, False, 1.0, "1"))
    rejected = sum(check_rejection(plan_sample, design, x) for x in bad)
    rejected += check_rejection(plan_sample, dict(design, target_n=True), a)
    return dict(selftest="ok", synthetic=True, rejected=rejected)
