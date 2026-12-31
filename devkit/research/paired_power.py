"""两个换日规则的前瞻配对研究。只计算假设情景，不读仓库数据。"""
from __future__ import annotations

import argparse
import math
import sys
from fractions import Fraction

sys.stdout.reconfigure(encoding="utf-8")
sys.stderr.reconfigure(encoding="utf-8")
ALT = (Fraction(11, 20), Fraction(3, 5), Fraction(13, 20))
MAX_PAIRS = 2500


def lower_weight(m, k, a, b):
    """Bin(m,a/(a+b)) 下的累积概率乘以 (a+b)^m。独立复核临界点。"""
    return sum(math.comb(m, j) * a**j * b**(m-j) for j in range(k+1))


def critical_values():
    """原假设下左右尾各不超过 1/40。整数权重，拒绝域为空时 k=-1。"""
    k = -1
    total = 0
    yield k, total
    for m in range(1, MAX_PAIRS+1):
        # Pascal 递推，同一 k 的左尾权重为旧权重的两倍减旧边界质量。
        total = 2*total - (math.comb(m-1, k) if k >= 0 else 0)
        while 40*(total + math.comb(m, k+1)) <= (1 << m):
            k += 1
            total += math.comb(m, k)
        assert 40*total <= (1 << m)
        yield k, total


def conditional(q, cutoffs):
    """把上尾反射为失败数的左尾，使用整数直接比较 4/5。"""
    a, den = q.numerator, q.denominator
    b = den-a
    power = [0.0]
    ok = [False]
    rejection_weight = 0
    scale = 1
    for m, (k, _) in enumerate(cutoffs[1:], 1):
        last = cutoffs[m-1][0]
        scale *= den
        rejection_weight *= den
        if k == last and k >= 0:
            rejection_weight -= math.comb(m-1, k)*(a**(k+1)*b**(m-1-k)+b**(k+1)*a**(m-1-k))
        elif k > last:
            assert k == last+1
            rejection_weight += math.comb(m-1, k)*(a**k*b**(m-k)+b**k*a**(m-k))
        assert 0 <= rejection_weight <= scale
        ok.append(5*rejection_weight >= 4*scale)
        power.append(rejection_weight/scale)
    first = ok.index(True)
    stable = 1 + max(i for i, passed in enumerate(ok) if not passed)
    # Hoeffding 双侧上界延伸到所有更大的 m。最小效应也有余量。
    margin = (float(q)-0.5)*math.sqrt(MAX_PAIRS) - math.sqrt(math.log(40)/2)
    assert margin > 0 and 2*math.exp(-2*margin**2) < 0.2 and stable <= MAX_PAIRS
    for m in (first-1, first, first+1, stable-1, stable):
        k, mass = cutoffs[m]
        assert lower_weight(m,k,1,1) == mass
        assert 40*mass <= 2**m < 40*lower_weight(m,k+1,1,1)
        exact = (lower_weight(m,k,a,b)+lower_weight(m,k,b,a))/den**m
        assert exact == power[m]
    return first, stable, power


def assurance(n, rate, m):
    """固定 n 登记量下，至少得到 m 个有效不一致对的概率。按众数归一。"""
    p = float(rate)
    peak = int((n+1)*p)
    weights = [0.0]*(n+1)
    weights[peak] = 1.0
    for i in range(peak, 0, -1):
        weights[i-1] = weights[i]*i*(1-p)/((n-i+1)*p)
        if weights[i-1] == 0:
            break
    for i in range(peak, n):
        weights[i+1] = weights[i]*(n-i)*p/((i+1)*(1-p))
        if weights[i+1] == 0:
            break
    total = math.fsum(weights)
    return math.fsum(weights[m:])/total, weights, total


def target_n(rate, m, power):
    """求收足概率至少 0.9 的最小 N。仅对收足概率二分，检验力不二分。"""
    expected = math.ceil(m/rate)
    left, right = 0, 2*expected
    while right-left > 1:
        mid = (right+left)//2
        if assurance(mid, rate, m)[0] >= 0.9:
            right = mid
        else:
            left = mid
    previous = assurance(left, rate, m)[0]
    chance, weights, total = assurance(right,rate,m)
    assert previous < 0.9 <= chance
    # 用精确整数二项左尾再次确认边界，避免依赖浮点比较。
    for n, enough in ((left,False),(right,True)):
        a, den = rate.numerator, rate.denominator
        b = den-a
        term = total_low = b**n
        for j in range(m-1):
            term = term*(n-j)*a//((j+1)*b)
            total_low += term
        assert (10*total_low <= den**n) == enough
    # 固定登记量并使用全部验证结果时的检验力，截断部分贡献可忽略。
    assert math.fsum(weights[len(power):])/total < 1e-12
    mixed = math.fsum(w*pi for w,pi in zip(weights,power))/total
    return expected, right, chance, mixed


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.parse_args()
    if not __debug__:
        parser.error("复核依赖断言，请勿使用 -O")
    cutoffs = list(critical_values())
    assert cutoffs[5][0] == -1 and cutoffs[6] == (0, 1)
    for q in ALT:
        first, stable, power = conditional(q,cutoffs)
        print(f"假设胜率 {float(q):.0%}，首次 {first}，持续 {stable}")
        for m in (first-1,first,first+1,stable-1,stable):
            k, total = cutoffs[m]
            print(f"m={m}  拒绝域 ≤{k} 或 ≥{m-k}，实际 α={2*total/2**m:.7f}，检验力={power[m]:.7f}")
        for rate in (Fraction(1,100),Fraction(1,20),Fraction(1,10),Fraction(1,5),
                     Fraction(3,10),Fraction(1,2),Fraction(9,125)):
            avg, n, prob, mixed = target_n(rate, stable, power)
            print(f"有效分歧率 {float(rate):.1%}  期望折算 {avg}  收足概率≥0.9 的 N={n}  "
                  f"实际收足概率 {prob:.7f}  固定此 N 的检验力 {mixed:.7f}")


if __name__ == "__main__":
    main()
