"""开发层书证、执行依赖与独立复算。不给任何发行目标授予审定状态。"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import tempfile
from collections import Counter, defaultdict
from itertools import product
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
sys.dont_write_bytecode = True
BASE = Path(__file__).resolve().parent.parent
BOOKS = BASE.parent / "library/books"
TABLE = Path(__file__).with_name("rule_evidence.json")
# 固定规则与原文的组合，防同书真句互换或整条删除。变更时须重新核对。
PIN = "a537729b51e0cffe15457a736b87d767ae3a91c16620fc63be56caa65d564cd9"


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def require(ok, message):
    if not ok:
        raise ValueError(message)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def verify(path):
    data = read(path)
    require(data["scope"] == "development_only", "开发层范围错误")
    books = {b["file"]: b["sha256"] for b in read(BOOKS / "registry.json")["books"]
             if b["subject"] == "bazi"}
    lines = {}
    for key, book in data["books"].items():
        name = book["file"]
        require(name in books, f"非本科底本 {name}")
        raw = (BOOKS / "bazi" / name).read_bytes()
        require(sha(raw) == books[name] == book["sha256"], f"版本漂移 {name}")
        lines[key] = raw.decode("utf-8").splitlines()
    reg = read(BASE / "data/rules/rule_registry.json")
    registry = {r["rule_id"]: r for r in reg["rules"] + reg["profile_rules"]}
    seen, quotes = set(), {}
    for row in data["rules"]:
        rid = row["rule_id"]
        require(rid not in seen and rid in registry, f"重复或无登记 {rid}")
        seen.add(rid)
        r = registry[rid]
        require((row["impl"], row["claim_id"]) == (r["impl"].split("（")[0], r.get("claim_id")),
                f"执行绑定漂移 {rid}")
        for e in row["evidence"]:
            k, n, q = e["book"], e["line"], e["quote"]
            require(type(n) is int and 1 <= n <= len(lines[k]) and q.strip() and q in lines[k][n-1],
                    f"{rid} 原文漂移 {k}{n}")
            quotes[f"{k}{n}"] = q
    require("ming.shensha" in seen, "缺 ming.shensha")
    checks = next(row["checks"] for row in data["rules"] if row["rule_id"] == "ming.shensha")
    names = {item["name"] for item in checks}
    require(len(names) == len(checks), "重复神煞分项")
    for item in checks:
        name = item["name"]
        gap = name in ("天医", "童子煞")
        require(item["support"] == ("engineering_only" if gap else "text"), f"{name} 证据越界")
        require((gap or item["refs"]) and set(item["refs"]) <= quotes.keys(), f"{name} 缺分项原文")
    require(sha(json.dumps(data, sort_keys=True, ensure_ascii=False).encode()) == PIN,
            "规则、引文或依赖清单与核对范围不符")
    for rel, digest in data["execution"].items():
        require(sha((BASE / rel).read_text(encoding="utf-8").encode()) == digest,
                f"执行文件漂移 {rel}")
    return quotes, names


def selftest(path):
    with tempfile.TemporaryDirectory() as folder:
        temp = Path(folder) / "negative.json"
        for tag, mutate in [
            ("行号", lambda rows: next(e for e in rows[0]["evidence"] if e["book"] == "M" and e["line"] == 731).update(line=732)),
            ("异文替换", lambda rows: next(e for e in rows[0]["evidence"] if e["book"] == "M" and e["line"] == 731).update(quote="乙庚鼠猴乡")),
            ("真句错绑", lambda rows: rows[0]["evidence"].__setitem__(0, rows[1]["evidence"][0])),
            ("同文件错函数", lambda rows: rows[0].update(impl="core/yishu_core/shensha.py:shensha_at_branches")),
            ("无据冒认", lambda rows: rows[0]["checks"][-1].update(support="text")),
            ("跨项伪引", lambda rows: rows[0]["checks"][1].update(refs=["M999999"])),
            ("缺项", lambda rows: rows.pop(0)),
            ("重复", lambda rows: rows.append(rows[0])),
        ]:
            data = read(path)
            mutate(data["rules"])
            temp.write_text(json.dumps(data), encoding="utf-8")
            try:
                verify(temp)
            except ValueError as exc:
                print(f"拒绝 {tag} · {exc}")
            else:
                raise ValueError(f"漏过负例 {tag}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--table", type=Path, default=TABLE, help="证据表路径")
    parser.add_argument("--selftest", action="store_true", help="另验临时负例")
    parser.add_argument("--impact", action="store_true", help="另跑从财合成时刻普查及下游报告对照")
    args = parser.parse_args()
    try:
        quotes, names = verify(args.table)
        if args.selftest:
            selftest(args.table)
        run_probes(quotes, names)
        if args.impact:
            impact()
    except (ValueError, OSError, KeyError, IndexError, TypeError, AttributeError) as exc:
        print(f"FAIL {exc}", file=sys.stderr)
        return 1
    print(f"OK · {len(quotes)} 处书证定位，开发复算完成，未作审定")
    return 0


def stem_tables(q, stems, branches, blade):
    # 由底本解析生肖、禄位与对冲，不读安星常量表。
    animals = {a: b for b, a in re.findall(f"([{branches}])(.)", q["M36"])}
    animals.update(re.findall(r"(.)为(.)", q["W3535"]))
    glyphs = "".join(animals)
    wen = dict(re.findall(f"故([{stems}])亦?以([{branches}])为文昌", q["M747"]))
    for group, animal in re.findall(f"([{stems}]+)(?:逢|人见)?([{glyphs}])", q["M743"]):
        for stem in group:
            require(stem not in wen or wen[stem] == animals[animal], "文昌歌与按语冲突")
            wen[stem] = animals[animal]
    other = {s: animals.get(g, g) for s, g in
             re.findall(f"([{stems}])(?:人|向|逢)?([{glyphs}{branches}])", q["S584"])}
    lu = re.findall(f"([{stems}]+)禄在([{branches}])", q["W2220"] + q["W2221"])
    carriage = {s: branches[(branches.index(b) + 2) % 12] for group, b in lu for s in group}
    song = {s: animals[g] for group, g in re.findall(f"([{stems}]+)逢?([{glyphs}])", q["M781"])
            for s in group}
    require(all(set(table) == set(stems) for table in (wen, other, carriage)), "十干起例缺项")
    require(song == carriage, "金舆歌与禄前二辰分歧")
    opposite = {}
    for a, b in re.findall(f"([{branches}])([{branches}])相冲", q["M202"]):
        opposite.update({a: b, b: a})
    return wen, other, carriage, {s: opposite[b] for s, b in blade.items()}


def child_hits(year, bs, branches):
    """只检民间口诀在程序中的展开。年纳音取基础内核，无古籍背书。"""
    from yishu_core.symbols import nayin_of

    spring_or_autumn = (branches.index(bs[1]) - branches.index("寅")) % 6 < 3
    season = "寅子" if spring_or_autumn else "卯未辰"
    element = nayin_of(year)[-1]
    annual = "午卯" if element in "金木" else "酉戌" if element in "水火" else "辰巳"
    return list(dict.fromkeys(b for b in bs[2:] if b in season + annual))


def compare_hits(result, expected, context):
    seen = set()
    for row in result:
        name = row["name"]
        require(name in expected and name not in seen and row["at"], f"{context} 未登记、重复或空项 {name}")
        seen.add(name)
        actual, wanted = row["at"], expected[name]
        require(actual == wanted if name == "童子煞" else sorted(actual) == sorted(wanted),
                f"{context} {name} 应得{sorted(wanted)} 实得{actual}")
    missing = {k for k, v in expected.items() if v} - seen
    require(not missing, f"{context} 缺报 {sorted(missing)}")
    return seen


def stars(q, stems, branches, names):
    from yishu_core.ganzhi_calendar import ganzhi_pair
    from yishu_core.shensha import shensha_of_chart

    noble = defaultdict(set)
    for stem, first, second in re.findall(
            f"([{stems}])(?:以阳土助甲成功，故亦)?得([{branches}])([{branches}]?)", q["M739"]):
        noble[stem].update(first + second)
    require(all(len(noble[s]) == 2 for s in stems), "天乙昼夜支不全")
    mismatch_days = set(re.findall(f"[{stems}][{branches}]", q["S730"]))
    require(len(mismatch_days) == 12, "差错日提取不全")
    yang = re.search(f"([{stems}]+)五阳干有刃", q["S1768"])[1]
    blade = {s: b for group, b in re.findall(f"([{stems}]+)日羊刃在(.)", q["M863"])
             for s in group if s in yang}
    require(len(blade) == 5, "阳刃缺组")
    groups = {}
    for name, line in zip(("华盖", "将星", "驿马", "桃花", "劫煞", "亡神"), (751, 759, 765, 855, 831, 839)):
        rows = re.findall(f"([{branches}]{{3}})(?:见|马在)([{branches}])", q[f"M{line}"])
        groups[name] = {b: (g, target) for g, target in rows for b in g}
        require(len(groups[name]) == 12, f"{name} 缺组")

    wen, other, carriage, flying = stem_tables(q, stems, branches, blade)
    lonely = {}
    for group, single, widow in re.findall(f"([{branches}]{{3}})，孤(.)、寡(.)", q["W3539"] + q["W3540"]):
        for b in group:
            lonely[b] = {"孤辰": single, "寡宿": widow}
    require(set(lonely) == set(branches), "孤辰寡宿缺组")
    count = differences = variants = 0
    hits = Counter()
    for i, m in product(range(60), branches):
        day, year = ganzhi_pair(i), ganzhi_pair((i + 1) % 60)
        stem = day[0]
        for y, bs in [(year, [year[1], m, day[1]]), (day, [day[1], m, day[1], m])]:
            present = set(bs)
            targets = {"天乙贵人": noble[stem], "羊刃": set(blade.get(stem, "")),
                       "文昌贵人": {wen[stem]}, "金舆": {carriage[stem]}, "飞刃": set(flying.get(stem, "")),
                       "天医": {branches[branches.index(m)-1]},
                       "阴差阳错": {day[1]} if day in mismatch_days else set(),
                       "天乙贵人(年干)": noble[y[0]] if y[0] != stem else set()}
            variants += ({wen[stem]} & present != {other[stem]} & present)
            for label, b in (("年支", y[1]), ("日支", day[1])):
                for name, branch in lonely[b].items():
                    targets[f"{name}({label})"] = {branch}
                for name, mapping in groups.items():
                    group, target = mapping[b]
                    if name == "将星":
                        differences += ({target} & present != {group[1]} & present)
                        target = group[1]  # M761 三合中位，与 M759 原诀分计
                    targets[f"{name}({label})"] = {target}
            expected = {k: present & v for k, v in targets.items()}
            expected["童子煞"] = child_hits(y, bs, branches)
            result = shensha_of_chart(stem, y[0], y[1], day[1], bs)
            hits.update(compare_hits(result, expected, f"年{y} 日{day} 支{bs}"))
            count += 1
    require(set(k.split("(")[0] for k in expected) == names, "分项与实测标签不符")
    require(all(0 < hits[k] < count for k in expected), "缺神煞阳性或阴性对照")
    require(differences and variants, "异文未能区分")
    print(f"神煞 · {count} 组合，将星按起点与 M759 分歧 {differences} 次，文昌按盘与 S584 分歧 {variants} 次")
    print("各标签命中次数", dict(sorted(hits.items())))
    # 月支轮转和日时去重专测。首个具该年纳音的干支作代表。
    from yishu_core.symbols import nayin_of
    years = {nayin_of(ganzhi_pair(i))[-1]: ganzhi_pair(i) for i in reversed(range(60))}
    require(len(years) == 5, "纳音五行未覆盖")
    for y, m, d, h in product(years.values(), branches, branches, branches):
        bs = [y[1], m, d, h]
        result = shensha_of_chart(ganzhi_pair(branches.index(d))[0], y[0], y[1], d, bs)
        selected = [r for r in result if r["name"] in ("童子煞", "天医")]
        compare_hits(selected, {"童子煞": child_hits(y, bs, branches),
                                "天医": {branches[branches.index(m)-1]} & set(bs)}, f"{y} {bs}")
    print("仅验程序约定 · 天医与童子煞按五类年纳音、月日时支穷举，不作书证")


def wealth_boundaries():
    """仅跟踪合成输入在 _from_judge 返回时的分支，不改引擎对象。"""
    from chart import chart
    from bazi_factors.congrge import _from_judge
    from bazi_factors.strength import strength_and_pattern

    blockers = ("ling_effective", "day_root_strong", "hidden_benqi_yin", "three_bijie_rooted",
                "dry_yinbi_zhongqi", "yin_zhongqi_hidden", "support_strong")
    for stamp in ("1993-09-13 12:30", "1993-09-13 14:30", "1993-09-13 18:30",
                  "1990-04-02 00:00", "1991-03-18 00:00", "1990-01-17 08:00", "1990-01-31 22:00"):
        c = chart(datetime_str=stamp)
        local = {}

        def capture(frame, event, arg):
            if event == "return" and frame.f_code is _from_judge.__code__:
                local.update(frame.f_locals)
                local["line"] = frame.f_lineno

        previous = sys.getprofile()
        try:
            sys.setprofile(capture)
            sp = strength_and_pattern(c)
        finally:
            sys.setprofile(previous)
        roles = local["role_score"]
        margin = roles["财"] - max(roles["食伤"], roles["官杀"])
        blocked = [k for k in blockers if local.get(k)]
        weak_support = [k for k in ("strong_yinbi", "dry_yinbi_youqi") if local[k]]
        if sp["from_kind"] == "从财":
            require(not blocked and local["from_weight"] >= 4 and margin >= 0.8,
                    f"{stamp} 不满足从财分支")
            require((sp["from_type"] == "假从") == bool(weak_support), f"{stamp} 真假从条件不符")
        print(stamp, f"L{local['line']}", sp["from_type"], sp["from_kind"], sp["strength"],
              sp["strength_score"], "月令", sp["decree_bonus"], "合局", sp["ju_bonus"]["total"],
              "总权", local["from_weight"], roles, "财领先", margin, "阻断", blocked,
              "假从因素", weak_support, "正格忌财", "财" in sp["taboo_gods"])


def impact():
    """限定样本的可达性观察。计数和正反例不能转作古籍真值。"""
    from datetime import datetime, timedelta
    from chart import chart
    from analyze import analyze
    from bazi_factors._common import _role
    from bazi_factors.strength import strength_and_pattern
    from render import render_tier_evidence, render_summary

    counts, excluded = Counter(), 0
    start, stop = datetime(1993, 1, 1, 0, 30), datetime(1994, 1, 1, 0, 30)
    for offset in range((stop - start).days * 12):
        instant = start + timedelta(hours=offset * 2)
        c = chart(datetime_str=instant.strftime("%Y-%m-%d %H:%M"))
        if c["calendar_policy"]["boundary_certainty"] != "certain":
            excluded += 1
            continue
        sp = strength_and_pattern(c)
        if sp["from_kind"] != "从财":
            counts["非从财"] += 1
            continue
        key = (sp["from_type"], sp["strength"], "喜财" if "财" in sp["useful_gods"] else "",
               "忌财" if "财" in sp["taboo_gods"] else "")
        counts[" ".join(key).strip()] += 1
    print("合成时刻 1993 年每两小时，边界排除", excluded, "实算", sum(counts.values()), dict(counts))

    # 直接呈现当前工作树各出口。报告层在并行开发，单列版本，不将措辞固定成真值。
    for f in ("scripts/narrate.py", "scripts/render.py", "data/narrative_templates.json"):
        print(f, sha((BASE / f).read_text(encoding="utf-8").encode()))
    for stamp, gender in (("1993-09-13 18:30", "男"), ("1993-09-13 18:30", "女"),
                          ("2005-11-02 12:30", "女")):
        c = chart("大运", datetime_str=stamp, gender=gender)
        a = analyze(c, profile_id="bazi.profile.engine_default", year=2026)
        con, sp = a["conclusion"], a["strength"]
        print(stamp, gender, a["chart_summary"]["四柱"], sp["tentative_special"], con["pattern"],
              con["useful_gods"], con["taboo_gods"], (con.get("tiaohou_fuyi_conflict") or {}).get("detail"))
        links = {item["dayun"]: [r.get("shishen_rel") for r in item["relations"]]
                 for item in a["dayun_ming_yindong"]}
        groups = {k: {_role(r) or r for r in v} for k, v in links.items()}
        print("原始引动", links, "按组命中正格喜用", [k for k, g in groups.items() if g.intersection(con["useful_gods"])],
              "含财类", [k for k, g in groups.items() if "财" in g])
        print("摘要", [s for s in render_summary(a).splitlines() if "从财" in s or "喜用" in s][:4])
        print("大运单问", [s for s in render_tier_evidence(a).splitlines() if "ming.dayun_yindong" in s])
        if gender == "男":
            other = analyze(c, profile_id="bazi.profile.qianli_minggao", year=2026)["strength"]
            print("千里对照", other["strength"], other["tentative_special"], other["useful_gods"])


def strength():
    from chart import chart
    from bazi_factors.strength import strength_and_pattern
    from yishu_core.ming_tables import hidden_stems
    from yishu_core.relations import element_of, wuxing_relation
    from yishu_core.symbols import twelve_growth, SAN_HE_GROUPS, SAN_HUI_GROUPS

    for stamp in ("1993-09-13 12:30", "1993-09-13 18:30", "1972-04-03 14:00",
                  "1972-04-03 22:00", "1966-04-05 10:00", "1972-09-30 22:00"):
        c = chart(datetime_str=stamp)
        p = c["pillars"]
        day = element_of(p["day"]["stem"])
        bs = [v["branch"] for v in p.values()]
        require(not any(set(g) <= set(bs) for t in (SAN_HE_GROUPS, SAN_HUI_GROUPS)
                        for g in t.values()), f"{stamp} 超出无合局样本")
        # 独立按五行关系累计二十分之一单位，避开十神归组、细项输出及浮点阈值。
        units = [0, 0]
        for b in bs:
            for weight, s in zip((20, 10, 5), hidden_stems(b)):
                rel = wuxing_relation(day, element_of(s))
                if rel == "同我" and day != "土":
                    weight = 20 if twelve_growth(day, b) in ("长生", "临官", "帝旺") else 5
                units[rel not in ("同我", "生我")] += weight
        units[wuxing_relation(day, element_of(bs[1])) not in ("同我", "生我")] += 24
        net = units[0] - units[1]
        band = "偏旺" if net >= 30 else "偏弱" if net <= -30 else "中和"
        result = strength_and_pattern(c)
        actual = tuple(result[k] for k in ("sheng_fu", "ke_xie_hao", "strength_score", "strength"))
        require(actual == (units[0]/20, units[1]/20, net/20, band), f"{stamp} {units} 与 {actual} 不符")
        print(stamp, *actual, result["from_kind"] or "普通", result["useful_gods"])
        if result["from_type"] == "真从" and result["from_kind"] == "从财" and "财" in result["taboo_gods"]:
            print("范围限制 · 从财为备参，普通忌财不能作为 D4906 从财取用")


def qianli_checks(q, stems, branches):
    from bazi_factors import qianli as engine
    from chart import _build_from_gzs

    pairs = set(re.findall(r"(.)日(.)月", q["Q1812"]))
    require(len(pairs) == 3, "月刃三组不全")
    for d, m in product(stems, branches):
        p = {"day": {"stem": d, "branch": m}, "month": {"stem": "丙", "branch": m},
             "year": {"stem": "甲", "branch": m}, "hour": {"stem": "己", "branch": m}}
        pattern = engine.pattern({"pillars": p, "factors": {"month": {"ten_gods": []}}}, [])[0]
        require((pattern == "月刃格") == ((d, m) in pairs), f"月刃 {d}{m}")
        if (d, m) in pairs or (d, m) in (("乙", "寅"), ("丙", "午"), ("戊", "午")):
            require(engine.blade(p, []), f"见刃 {d}{m}")
    trips = set(re.findall(r"(.)日(.)(时|月)", q["Q1751"]))
    months = re.search(r"生(.+)月，", q["Q1751"])[1]
    for d, m, pos, s in product(stems, branches, ("年", "月", "时"), stems):
        p = {k: {"stem": s if label == pos else "甲"} for k, label in zip(("year", "month", "hour"), "年月时")}
        p["day"] = {"stem": d}
        p["month"]["branch"] = m
        trace = []
        got = engine.special({"pillars": p}, {"strength": "中和"}, {}, {}, trace)
        eligible = (d, s, pos) in trips
        require(bool(trace) == eligible and got == ("丁壬化木待辨" if eligible and m in months else ""),
                f"化木 {d}{m}{pos}{s}")
    # 固定支气，只变七字的作用类别数量，独立检验计数边界与外格停止条件。
    for month, role, band, grade in (("甲寅", "印", "偏旺", "最强"), ("庚申", "食伤", "偏弱", "最弱")):
        c = _build_from_gzs("甲子", month, "甲子", "辛酉", {})
        for n in (3, 4):
            roles = Counter({role: n, "财": 7-n})
            sp = engine.strength(c, roles, [])
            require((sp["strength"], sp["grade"]) == ((band, grade) if n == 4 else ("未定", "")),
                    f"千里强弱 {month} {role}{n}")
            for flag in ("", "外格待辨"):
                use = engine.useful(dict(sp, pattern="", tentative_special=flag), roles, [])[0]
                wanted = {"印", "比劫"} if band == "偏弱" else {"官杀", "食伤", "财"}
                require(set(use) == (wanted if n == 4 and not flag else set()), "扶抑边界漂移")
    print("千里 · 月刃 120 格、化木 3600 组、强弱与扶抑边界已核")


def run_probes(q, names):
    sys.path[:0] = [str(BASE / "scripts"), str(BASE / "core")]
    from yishu_core.symbols import HEAVENLY_STEMS, EARTHLY_BRANCHES
    stems, branches = "".join(HEAVENLY_STEMS), "".join(EARTHLY_BRANCHES)
    stars(q, stems, branches, names)
    strength()
    wealth_boundaries()
    qianli_checks(q, stems, branches)


if __name__ == "__main__":
    sys.exit(main())
