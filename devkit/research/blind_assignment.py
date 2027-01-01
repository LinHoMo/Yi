"""本科盲辨位置的单侧精确随机化检验。只读完整汇总数，不接收个人记录。"""
import argparse
from collections import Counter
from fractions import Fraction
from math import comb
from pathlib import Path
import sys

if __package__:
    from .study_common import check_rejection, print_report, read_study, require
else:
    from study_common import check_rejection, print_report, read_study, require


MAX_N = 2048  # 限制整数卷积的规模，精确分母至多 2**2048。
FIELDS = {"subject", "block_id", "n", "assigned_left", "assigned_right", "answered_left", "answered_right", "hits"}


def test_assignment(study):
    """固定所有人的选侧。独立设计不以事后实得的左右人数为条件。"""
    require(type(study) is dict and set(study) == {"subject", "design", "sealed_n", "blind_ok", "blocks"},
            "须给本科封存总数、盲法状态、设计和区块汇总，不接受其他字段")
    subject, design, n, blocks = (study[k] for k in ("subject", "design", "sealed_n", "blocks"))
    require(subject in ("bazi", "liuyao") and design in ("independent", "quota"), "科别或分配设计无效")
    require(study["blind_ok"] is True, "无法确认全批盲法有效，停止检验")
    require(type(n) is int and 1 <= n <= MAX_N, f"封存人数须为 1 至 {MAX_N} 的整数")
    require(type(blocks) is list and 1 <= len(blocks) <= n, "区块数量无效")
    fields = FIELDS | ({"left_quota"} if design == "quota" else set())
    ids, total, hits, threshold, weights = set(), 0, 0, 0, []
    constant_n = constant_hits = 0
    for i, row in enumerate(blocks, 1):
        where = f"第 {i} 区块"
        require(type(row) is dict and set(row) == fields and row["subject"] == subject, where + "字段不符或混科")
        require(all(type(row[k]) is int and row[k] >= 0 for k in fields - {"subject"}), where + "须用非负整数")
        bid = row["block_id"]
        require(bid > 0 and bid not in ids, where + "编号须为不重复的正整数")
        ids.add(bid)
        size, left, a, k = (row[key] for key in ("n", "assigned_left", "answered_left", "hits"))
        total += size
        hits += k
        require(size > 0 and total <= n and k <= size, where + "人数或命中数越界")
        require(left + row["assigned_right"] == size, where + "分配记录不全或超额")
        require(a + row["answered_right"] == size, where + "缺答或作答人数超额")
        # x 人选左且本人文本在左，命中数为 size - a - left + 2*x。
        x, remainder = divmod(k - size + a + left, 2)
        lo, hi = max(0, a + left - size), min(a, left)
        require(not remainder and lo <= x <= hi, where + "命中数与左右边际不相容")
        if design == "quota":
            require(row["left_quota"] == left, where + "实得人数偏离事前配额")
            if lo < hi:
                threshold += x - lo
                weights.append([comb(a, j) * comb(size-a, left-j) for j in range(lo, hi+1)])
            else:
                # 配额或回答全在同侧，允许的每一种分配都给出相同命中数。
                constant_n += size
                constant_hits += k
    require(total == n, "区块人数与原始封存不符")
    if design == "independent":
        p = Fraction(sum(comb(n, j) for j in range(hits, n+1)), 2**n)
        informative = len(blocks)
    else:
        # 对各块的 X 减去各自下界后卷积。恒定块已在阈值和分布两侧同时抵消。
        counts = [1]
        for block in weights:
            combined = [0] * (len(block) + len(counts) - 1)
            for j, w in enumerate(block):
                for h, c in enumerate(counts):
                    combined[h+j] += w*c
            counts = combined
        p = Fraction(sum(counts[threshold:]), sum(counts))
        informative = len(weights)
    return dict(subject=subject, design=design, n=n, hits=hits, blocks=len(blocks),
                informative_blocks=informative, informative_n=n-constant_n,
                constant_n=constant_n, constant_hits=constant_hits,
                status="ok" if informative else "no_variation",
                p_ge=float(p) or None, p_ge_fraction=f"{p.numerator}/{p.denominator}",
                scope="assignment_only", real_world_gain="not_established")


def selftest():
    def block(n, left, a, k, bid=1):
        return dict(subject="bazi", block_id=bid, n=n, assigned_left=left, assigned_right=n-left,
                    answered_left=a, answered_right=n-a, hits=k, left_quota=left)

    def plan(*rows, design="quota"):
        return dict(subject="bazi", design=design, sealed_n=sum(r["n"] for r in rows), blind_ok=True, blocks=list(rows))

    def result(*rows, independent=False):
        if independent:
            rows = [{k: v for k, v in r.items() if k != "left_quota"} for r in rows]
        return test_assignment(plan(*rows, design="independent" if independent else "quota"))

    def probability(*rows, independent=False):
        return Fraction(result(*rows, independent=independent)["p_ge_fraction"])

    # 固定选侧向量，穷举每个可能的正确侧向量。相同选左人数只需一种排列。
    checked = 0
    for n in range(1, 7):
        for a in range(n+1):
            scores = [(key.bit_count(), n - (key ^ ((1 << a)-1)).bit_count()) for key in range(2**n)]
            for left, k in Counter(scores):
                row = block(n, left, a, k)
                for independent in (False, True):
                    valid = [h for l, h in scores if independent or l == left]
                    out = result(row, independent=independent)
                    require(Fraction(out["p_ge_fraction"]) == Fraction(sum(h >= k for h in valid), len(valid)),
                            "小样本穷举不一致")
                    fixed = len(set(valid)) == 1
                    require((out["informative_n"], out["constant_n"], out["constant_hits"]) ==
                            ((0, n, k) if fixed else (n, 0, 0)), "恒定区块计数与穷举不符")
                    checked += 1
    first, second = block(3, 1, 1, 3), block(4, 3, 2, 1, 2)
    require(probability(first, second) == probability(second, first) == Fraction(2, 3), "区块卷积错误")
    require(test_assignment(plan(block(8, 4, 8, 4)))["status"] == "no_variation", "恒定分配未识别")
    mixed = result(block(8, 4, 4, 8), block(2000, 2000, 2000, 2000, 2))
    require(mixed["n"] == mixed["hits"] == 2008 and mixed["informative_blocks"] == 1
            and mixed["informative_n"] == 8 and mixed["constant_n"] == mixed["constant_hits"] == 2000
            and mixed["p_ge_fraction"] == "1/70", "恒定区块不得增加随机化证据")
    for n, a, k, numerator, denominator in ((8, 4, 8, 1, 70), (24, 12, 18, 52901, 2704156),
                                            (64, 8, 40, 325, 136762)):
        row = block(n, n//2, a, k)
        require(probability(row) == Fraction(numerator, denominator)
                and (probability(row) <= Fraction(1, 80)) != (probability(row, independent=True) <= Fraction(1, 80)),
                "位置设计反例未复现")
    bad = [dict(plan(first, second), blind_ok=False), dict(plan(first), sealed_n=4), plan(first, first),
           plan(first, design="independent"), plan(block(8, 4, 4, 7)), plan(block(8, 4, 8, 8))]
    for patch in (dict(subject="liuyao"), dict(assigned_left=0), dict(answered_left=0), dict(left_quota=0),
                  dict(hits=True), dict(n=-1), dict(name="extra")):
        bad.append(plan(dict(first, **patch)))
    rejected = sum(check_rejection(test_assignment, doc) for doc in bad)
    return dict(selftest="ok", synthetic=True, exhaustive=checked, rejected=rejected)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--study", type=Path, help="单科分配汇总 JSON")
    source.add_argument("--selftest", action="store_true", help="仅运行合成对照与负例")
    parser.add_argument("--json", action="store_true", help="紧凑 JSON")
    args = parser.parse_args()
    try:
        print_report(selftest() if args.selftest else test_assignment(read_study(args.study)), args.json)
    except (ValueError, OSError, RecursionError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    main()
