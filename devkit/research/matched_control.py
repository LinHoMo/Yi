"""探索性负对照。只在事前固定、可交换的层内置换已补位的模型方向，保留背景和结局。

置换检验只收已核实单位。缺失界用全部到期单位。此处无法验证分层、独立性或层内可交换性，
也不作主检验判定。
"""
from fractions import Fraction
from math import comb

if __package__:
    from .study_common import binary, check_rejection, require
else:
    from study_common import binary, check_rejection, require


MAX_VARIABLE_N = 8192
MAX_TERMS = 500_000


def _weights(n, m, y, lo, hi):
    """K 为同属模型阳性与结局阳性的人数。权重 C(y,K) C(n-y,m-K) 从 lo 起递推。"""
    weight = comb(y, lo) * comb(n - y, m - lo)
    yield weight
    for k in range(lo, hi):
        weight = weight * (y - k) * (m - k) // ((k + 1) * (n - y - m + k + 1))
        yield weight


def _tail(variable, threshold):
    # 小支持集优先，使预算及结果与输入层顺序无关。先核对预算，再生成大整数。
    variable.sort(key=lambda b: b[4] - b[3])
    width, terms = 1, 0
    for _, _, _, lo, hi in variable:
        terms += width * (hi - lo + 1)
        width += hi - lo
    if terms > MAX_TERMS:
        return "budget_exceeded", None
    counts = [1]
    for block in variable:
        combined = [0] * (len(counts) + block[4] - block[3])
        for i, weight in enumerate(_weights(*block)):
            for j, previous in enumerate(counts):
                combined[i + j] += weight * previous
        counts = combined
    p = sum(counts[threshold:]) / sum(counts)
    # 实测排列本身必在右尾。浮点下溢不可写成概率为零。
    return ("ok", p) if p else ("underflow", None)


def matched_control(blocks):
    """每层由 (model, baseline, outcome) 整数三元组构成。效应为背景错判率减模型错判率。"""
    require(isinstance(blocks, (list, tuple)), "分层输入须为数组")
    total = groups = observed = threshold = variable_n = 0
    variable, excess = [], Fraction(0)
    for rows in blocks:
        require(isinstance(rows, (list, tuple)), "每层须为数组")
        if not rows:
            continue
        n = len(rows)
        total += n
        groups += 1
        m = y = overlap = baseline_hits = 0
        for row in rows:
            require(isinstance(row, (list, tuple)) and len(row) == 3 and all(map(binary, row)),
                    "每个单位须提供补位后模型、背景及已核实结局三个二元整数")
            model, baseline, outcome = row
            m += model
            y += outcome
            overlap += model * outcome
            baseline_hits += baseline == outcome
        # 模型正确数为 n-m-y+2K，置换后 E[K]=my/n。超额按分数跨层抵消，避免同分误判。
        observed += n - m - y + 2 * overlap - baseline_hits
        lo, hi = max(0, m + y - n), min(m, y)
        if lo < hi:
            excess += Fraction(2 * (overlap * n - m * y), n)
            variable.append((n, m, y, lo, hi))
            variable_n += n
            threshold += overlap - lo

    p = None
    if not variable:
        status = "no_variation" if total else "empty"
    elif variable_n > MAX_VARIABLE_N:
        status = "budget_exceeded"
    else:
        status, p = _tail(variable, threshold)
    return dict(status=status, n=total, blocks=groups, variable_blocks=len(variable),
                variable_n=variable_n, observed_delta=observed / total if total else None,
                expected_shuffled_delta=float((observed - excess) / total) if total else None,
                excess_delta=float(excess / total) if total else None, p_ge=p)


def excess_bounds(blocks):
    """在全部到期单位内补全未知结局，求 excess_delta 的可达上下界。仅结局可为 None。"""
    require(isinstance(blocks, (list, tuple)), "分层输入须为数组")
    lower = upper = Fraction(0)
    total = 0
    for rows in blocks:
        require(isinstance(rows, (list, tuple)), "每层须为数组")
        if not rows:
            continue
        n = len(rows)
        total += n
        m = y = overlap = 0
        unknown = [0, 0]
        for row in rows:
            require(isinstance(row, (list, tuple)) and len(row) == 3
                    and binary(row[0]) and binary(row[1]) and (row[2] is None or binary(row[2])),
                    "模型和背景须为补位后二元整数，结局须为二元整数或 None")
            model, _, outcome = row
            m += model
            if outcome is None:
                unknown[model] += 1
            elif outcome:
                y += 1
                overlap += model
        # 背景项在相减时抵消。结局的系数为 2(model - m/n)，其中 m、n 含未知单位。
        # 下界仅给模型为 0 的未知单位补 1，上界反之。跨层先按分数求和，避免抵消时误判符号。
        known = overlap * n - m * y
        lower += Fraction(known - m * unknown[0], n)
        upper += Fraction(known + (n - m) * unknown[1], n)
    return [float(2 * lower / total), float(2 * upper / total)] if total else None


def selftest():
    """独立穷举模型标签的全部排列。保留相同排列的重复次数。"""
    from itertools import permutations, product

    def brute(blocks):
        scores = []
        for rows in blocks:
            scores.append([sum((b != y) - (a != y) for a, (_, b, y) in zip(order, rows))
                           for order in permutations(row[0] for row in rows)])
        all_scores = [sum(combo) for combo in product(*scores)]
        observed = all_scores[0]
        n = sum(map(len, blocks))
        result = matched_control(blocks)
        varying = [len(rows) for rows, values in zip(blocks, scores) if len(set(values)) > 1]
        require(result["n"] == n and result["blocks"] == sum(bool(b) for b in blocks)
                and result["variable_blocks"] == len(varying) and result["variable_n"] == sum(varying),
                "置换分母自检失败")
        count, score = len(all_scores), sum(all_scores)
        delta = (observed * count - score) / (n * count)
        require(result["observed_delta"] == observed / n
                and result["expected_shuffled_delta"] == score / (n * count)
                and result["excess_delta"] == delta, "置换均值自检失败")
        p = sum(v >= observed for v in all_scores) / len(all_scores) if varying else None
        require(result["p_ge"] == p and result["status"] == ("ok" if varying else "no_variation"),
                "置换右尾自检失败")
        return delta

    zero = matched_control([[]])
    require(zero["status"] == "empty" and zero == matched_control([])
            and all(zero[k] is None for k in ("observed_delta", "expected_shuffled_delta",
                                               "excess_delta", "p_ge")), "空样本自检失败")
    positive = [(0, 0, 0), (1, 0, 1)]
    reverse = [(1, 1, 0), (0, 1, 1)]
    brute([positive])
    brute([reverse])
    brute([[(1, 0, 0)], [], [(1, 0, 1), (1, 1, 0)]])
    brute([positive * 2 + [(1, 1, 1)], reverse * 2])
    # 三层各少 2/3 人，末层多 2 人。旧版逐层转浮点后留下正残差，误报缺失可抹平优势。
    tied = [reverse + [(0, 1, 0)]] * 3 + [[(1, 1, 1), (0, 1, 0)] * 2]
    require(brute(tied) == 0 and excess_bounds(tied) == [0, 0], "错配同分与无缺失界不一致")
    checked = 5
    for rows in product(product((0, 1), repeat=3), repeat=3):
        brute([rows, positive, reverse, [(0, 0, 1)]])
        checked += 1

    require(excess_bounds([]) is None and excess_bounds([[]]) is None, "空样本缺失界自检失败")
    require(excess_bounds([[(0, 0, None), (1, 0, None)]]) == [-0.5, 0.5]
            and excess_bounds([positive]) == [0.5, 0.5], "全缺失或无缺失的界限自检失败")
    bounds_checked = 0
    exact = {}
    # 枚举缺失位置与全部二元补全。每种补全再独立枚举层内排列，直接求得效应极值。
    for rows in product(product((0, 1), (0, 1), (0, 1, None)), repeat=3):
        blocks = [rows, [], [(0, 1, None), (1, 1, 1)]]
        count = sum(y is None for group in blocks for _, _, y in group)
        values = []
        for fill in product((0, 1), repeat=count):
            it = iter(fill)
            complete = tuple(tuple((a, b, next(it) if y is None else y) for a, b, y in group)
                             for group in blocks)
            if complete not in exact:
                exact[complete] = brute(complete)
            values.append(exact[complete])
        require(excess_bounds(blocks) == [min(values), max(values)], "缺失界与完整枚举不符")
        bounds_checked += 1

    # 仅漏掉模型和背景同向的 25 人，主效应界不动，但已核验集会出现很小的置换 p 值。
    verified = [(0, 0, 0)] * 20 + [(0, 0, 1)] * 5 + [(1, 0, 0)] * 380 + [(1, 0, 1)] * 570
    full = verified + [(0, 0, 1)] * 25
    require(matched_control([verified])["p_ge"] < 0.0001 and matched_control([full])["p_ge"] > 0.5
            and excess_bounds([full]) == [0, 0]
            and excess_bounds([verified + [(0, 0, None)] * 25]) == [0, 0.0475],
            "选择性失访反例自检失败")
    for blocks in ([positive * (MAX_VARIABLE_N // 2 + 1)], [positive * 710] * 2):
        bounded = matched_control(blocks)
        require(bounded["status"] == "budget_exceeded" and bounded["p_ge"] is None
                and bounded["observed_delta"] == bounded["excess_delta"] == 0.5
                and bounded["expected_shuffled_delta"] == 0, "预算自检失败")
    tiny = matched_control([positive * 1024])
    require(tiny["status"] == "underflow" and tiny["p_ge"] is None, "右尾下溢自检失败")
    invalid = (None, [None], [[(1, 0)]], [[(True, 0, 1)]], [[(1, 1.0, 1)]],
               [[(1, None, 0)]], [[(1, 0, 2)]], [[(1, 0, None)]])
    rejected = sum(check_rejection(matched_control, bad) for bad in invalid)
    for bad in (*invalid[:-1], [[(None, 0, 1)]], [[(1, 0, False)]], [[(1, 0, 0.0)]]):
        rejected += check_rejection(excess_bounds, bad)
    return dict(selftest="ok", exhaustive=checked, bounds_exhaustive=bounds_checked, rejected=rejected)
