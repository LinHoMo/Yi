"""枚举六亲参照变换和取用次序。仅查六爻原卦，不取案例、实际结局或个人输入。"""
import argparse
from collections import Counter
from itertools import combinations, product
from pathlib import Path
import sys

if __package__:
    from .study_common import check_rejection, print_report, require
else:
    from study_common import check_rejection, print_report, require


def _coordinates(cycle, relation):
    """沿相生方向编号。任选起点只影响绝对坐标，不影响相对差。"""
    require(len(cycle) == 5 and set(cycle) == set(cycle.values()), "相生表须封闭")
    start = next(iter(cycle))
    index, current = {}, start
    for i in range(len(cycle)):
        require(current not in index, "相生提前闭环")
        index[current] = i
        current = cycle[current]
    require(current == start, "相生未成一环")
    names = [relation(start, x) for x in index]
    require(None not in names and len(set(names)) == len(index), "相对位置和六亲未一一对应")
    return index, names


def _algebra(cycle, relation):
    index, names = _coordinates(cycle, relation)
    n = len(index)

    def offset(a, b):
        label = relation(a, b)
        require(label in names, "出现未知六亲")
        return names.index(label)

    for a, b in product(index, repeat=2):
        ab = offset(a, b)
        require(ab == (index[b] - index[a]) % n, "同一相对差对应了不同关系")
        require((ab + offset(b, a)) % n == 0, "交换参照后方向不互逆")
        require(offset(cycle[a], cycle[b]) == ab, "两端同步平移后关系改变")
    for a, b, c in product(index, repeat=3):
        require((offset(a, b) + offset(b, c)) % n == offset(a, c), "经第三点换参照不一致")
    return index, names


def _identity(charts):
    """给定完整本卦，只遮住目标位置。固定提示只看位置，顺序提示还要读本卦。"""
    conflicts = Counter()
    singleton = adaptive = 0
    for labels in charts:
        singleton += sum(labels.count(x) == 1 for x in labels)
        conflicts.update((i, j) for i, j in combinations(range(6), 2) if labels[i] == labels[j])
        adaptive += len({(x, x in labels[:i]) for i, x in enumerate(labels)})
    scores = {"".join(map(str, bits)): sum(n for (i, j), n in conflicts.items() if bits[i] == bits[j])
              for bits in product((0, 1), repeat=6)}
    perfect = sorted(code for code, v in scores.items() if not v)
    require(set(conflicts) == set(product(range(3), range(3, 6)))
            and perfect == ["000111", "111000"] and adaptive == 384,
            "单层同名分布与内外卦辨位条件不符")
    return dict(positions=6*len(charts), label_singletons=singleton, same_label_pairs=sum(conflicts.values()),
                fixed_codes=len(scores), perfect_fixed_codes=perfect,
                next_best_unresolved_pairs=min(v for v in scores.values() if v),
                parity_unresolved_pairs=scores["010101"], adaptive_unique=adaptive)


def _charts(chart, relations, index, names):
    """取同一原卦的六个位置。虚拟参照仅作反事实计算，不重装卦、不改宫。"""
    seen = set()
    charts = []
    pairs = changed = collisions = comparisons = mismatch = 0
    example = None
    for values in product((7, 8), repeat=6):
        original = chart("manual", "合成结构检验", yao=",".join(map(str, values)),
                         datetime_str="2026-06-15 12:00", utc_offset_min=480)["original_hexagram"]
        seen.add(original["name"])
        palace = original["palace_element"]
        rows = original["yao_lines"]
        require(len(rows) == 6 and [x["position"] for x in rows] == list(range(1, 7)), "爻位缺失或乱序")
        elements = [relations.element_of(x["earthly_branch"]) for x in rows]
        fixed = [x["six_relation"] for x in rows]
        require(fixed == [relations.six_relation(palace, x) for x in elements], "原卦六亲未按卦宫装配")
        charts.append(fixed)
        collisions += len(set(fixed)) < len(fixed)
        for anchor, basis in enumerate(elements, 1):
            # 先按卦宫定位目标再换视角，保留原爻位。先换视角再按同一个词找人则可能换了对象。
            relative = [relations.six_relation(basis, x) for x in elements]
            shift = (index[basis] - index[palace]) % len(names)
            expected = [names[(names.index(label) - shift) % len(names)] for label in fixed]
            require(relative == expected, "平移模型和逐爻复算不一致")
            pairs += len(rows)
            changed += sum(x != y for x, y in zip(fixed, relative))
            for target in sorted(set(fixed)):
                by_id = [i for i, k in enumerate(fixed, 1) if k == target]
                by_name = [i for i, k in enumerate(relative, 1) if k == target]
                comparisons += 1
                mismatch += by_id != by_name
                if example is None and by_id != by_name and len(by_id) == len(by_name) == 1:
                    example = dict(hexagram=original["name"], lines=values, anchor=anchor, target=target,
                                   original_positions=by_id, reselected_positions=by_name,
                                   original_target_after_shift=relative[by_id[0]-1])
    require(len(seen) == collisions == 64 and pairs == 64*6*6 and 0 < changed < pairs
            and 0 < mismatch < comparisons and example is not None, "未覆盖重复标签、变与不变的情形")
    return dict(hexagrams=len(seen), repeated_labels=collisions, reference_target_pairs=pairs,
                label_changes=changed, selection_comparisons=comparisons, position_changes=mismatch,
                identity=_identity(charts), example=example)


def selftest():
    root = Path(__file__).resolve().parent.parent.parent
    sys.path.insert(0, str(root / "liuyao" / "scripts"))
    from chart import chart
    from yishu_core import relations
    require(Path(relations.__file__).resolve().is_relative_to(root / "liuyao" / "core"), "非本科内核")
    cycle, relation = relations.SHENG_CYCLE, relations.six_relation
    index, names = _algebra(cycle, relation)
    require(set(names) == set(relations.LIUQIN_NAMES), "六亲集合和内核不一致")
    a, b = list(index)[1:3]
    bad = dict(cycle)
    bad[a] = a
    rejected = check_rejection(_algebra, bad, relation)
    rejected += check_rejection(_algebra, cycle, lambda x, y: relation(x, x) if (x, y) == (a, b) else relation(x, y))
    rejected += check_rejection(_algebra, cycle, lambda x, y: relation(x, x))
    rejected += check_rejection(_identity, [[names[0]]*6]*64)
    return dict(selftest="ok", synthetic=True, subject="liuyao", real_world_gain="not_established",
                labels_by_offset=names, ordered_pairs=len(index)**2, ordered_triples=len(index)**3,
                rejected=rejected, charts=_charts(chart, relations, index, names),
                limits="只验证相对标签、单层辨位和选取次序。换视角不授权换用神，不能据此推断现实因果。")


def main():
    ap = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    ap.add_argument("--selftest", action="store_true", required=True, help="穷举关系和全部静卦")
    ap.add_argument("--json", action="store_true", help="紧凑 JSON")
    args = ap.parse_args()
    try:
        print_report(selftest(), args.json)
    except ValueError as exc:
        ap.error(str(exc))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    main()
