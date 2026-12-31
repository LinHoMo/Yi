"""《千里命稿》专题口径。只共享历法、藏干、十神和干支关系。"""
from __future__ import annotations

from collections import Counter
from datetime import datetime, timedelta

from input_normalize import birth_side_of_boundary
from yishu_core.ganzhi_calendar import qualified_term
from yishu_core.relations import element_of, wuxing_relation
from yishu_core.symbols import THREE_PUNISHMENTS_CYCLIC, TWELVE_GROWTH_STAGES
from ._common import (
    CHONG_PAIRS, EARTHLY_BRANCHES, HARM_PAIRS, HE_PAIRS,
    PATTERN_BY_MONTH_GOD, SHENG_CYCLE, STEM_ELEMENTS, _role,
    _role_of_elem, sanxing_hits, stems_wuhe, twelve_growth_stem,
)
from .dayun import _add_months, _birth_instant_dt, dayun_table, liunian_table, liuyue_table

PROFILE = "bazi.profile.qianli_minggao"
_POSITIONS = ("year", "month", "day", "hour")


def _record(trace, rule, domain, condition, result, limits=""):
    trace.append({"rule_id": rule, "domain": domain, "condition": condition,
                  "result": result, "limits": limits})


def season(chart, trace):
    """四立前十八天取土。仅知干支时，四季末月的土旺界无从定位。"""
    pillars = chart["pillars"]
    month = pillars["month"]["branch"]
    day = pillars["day"]["stem"]
    instant = _birth_instant_dt(chart)
    index = (EARTHLY_BRANCHES.index(month) - 2) % 12
    element = "木火金水"[index // 3]
    if index % 3 == 2:
        if instant is None:
            element = None
        else:
            next_start = ("立夏", "立秋", "立冬", "立春")[index // 3]
            term = qualified_term(instant.year, next_start)
            side = birth_side_of_boundary(chart, term["instant"] - timedelta(days=18),
                                          approximate=term["precision"] == "approx_meeus")
            if side is None:
                element = None
            elif side == "after":
                element = "土"
    roots = {k: twelve_growth_stem(day, pillars[k]["branch"]) for k in ("year", "day", "hour")}
    strong = _strong_roots(roots)
    summary = f"{element}旺" if element else "土旺界待定"
    _record(trace, "qianli.season", "strength", f"{day}日、{month}月，年日时支依次为" + "、".join(roots.values()),
            f"{summary}，三支中有{strong}支得气", "季末须核四立前十八日，时辰跨界时保留两种可能")
    return element, roots


def _strong_roots(roots):
    return sum(stage in TWELVE_GROWTH_STAGES[:5] for stage in roots.values())


def strength(chart, roles, trace):
    day = STEM_ELEMENTS[chart["pillars"]["day"]["stem"]]
    season_element, roots = season(chart, trace)
    support = roles["比劫"] + roles["印"]
    drain = roles["食伤"] + roles["官杀"]
    band, grade = "未定", ""
    in_season = None
    branch_reason = ""
    if season_element:
        in_season = day in (season_element, SHENG_CYCLE[season_element])
        # 强弱篇 981–983、1009–1011。三支同向还须合看透干，不能只凭支气
        # 把当令但三干都不帮扶的中强例（978–980）改判次弱。
        stem_help = sum(_role(chart["pillars"][k]["ten_god"]) in ("印", "比劫")
                        for k in ("year", "month", "hour"))
        if not in_season and support < 4 and not stem_help and _strong_roots(roots) == 3:
            band, grade = "偏旺", "次强"
            branch_reason = "三干无助，但年日时三支均得气"
        elif in_season and drain < 4 and stem_help == 3 and all(
                stage in ("病", "死", "绝") for stage in roots.values()):
            band, grade = "偏弱", "次弱"
            branch_reason = "三干均有帮扶，但年日时三支均在病、死、绝，支失气"
        elif SHENG_CYCLE[season_element] == day and roles["印"] >= 4 and roles["官杀"]:
            # 1090–1092、1143–1145。印旺又见官杀，不能仅凭帮扶过半就断身强。
            grade = "印重待辨"
            branch_reason = "印当令且多，官杀又能生印，需另辨日主能否受生"
        elif in_season and support >= 4:
            band, grade = "偏旺", "最强"
        elif not in_season and drain >= 4:
            band, grade = "偏弱", "最弱"
    reason = "季令待核" if in_season is None else ("当令" if in_season else "失令")
    reason += f"，帮扶{support}字，克泄{drain}字，财{roles['财']}字"
    limits = "项目以日干外三干及四支本气过半暂记为多，财另列。原书未定数值门槛。"
    if grade == "印重待辨":
        reason += f"。{branch_reason}，暂不定强弱"
        limits += "印多也有身弱的情形，暂缓按身强列喜忌。"
    elif branch_reason:
        reason += f"。{branch_reason}，取{grade}"
        limits += "次档按三干与三支取向相反的书例归纳，三干同向为本项目的保守条件。"
    elif not grade:
        limits += "条件交叉，保留支气供复核。"
    _record(trace, "qianli.strength", "strength", reason, band, limits)
    if grade in ("最强", "最弱"):
        _record(trace, "qianli.extremes", "strength", reason, grade, "只在季令和数量同向时取极端档")
    elif grade in ("次强", "次弱"):
        _record(trace, "qianli.secondary", "strength", branch_reason, grade, limits)
    return {"strength": band, "strength_score": None, "grade": grade, "season": season_element,
            "roots": roots, "strength_basis": reason, "limits": limits, "roles": dict(roles)}


def blade(pillars, trace):
    day = pillars["day"]["stem"]
    hits = [p["branch"] for p in pillars.values() if twelve_growth_stem(day, p["branch"]) == "帝旺"]
    if hits:
        _record(trace, "qianli.blade", "shensha", f"{day}日，按天干顺逆取帝旺", "见刃于" + "、".join(hits),
                "见刃和取月刃格分判")
        return [{"name": "羊刃", "at": hits, "basis": "日干帝旺"}]
    return []


def pattern(chart, trace):
    pillars = chart["pillars"]
    day, month = pillars["day"]["stem"], pillars["month"]["branch"]
    stage = twelve_growth_stem(day, month)
    # 《千里命稿》1319 列十干禄，1382 排除禄刃，1798 以月支得禄立建禄。
    # 先查干级临官，含阴干逆行和戊己寄禄。不能删去比劫后再取月内其他藏干。
    if stage == "临官":
        info = f"月支{month}为日干{day}之禄，归外格，不另取八格"
        _record(trace, "qianli.pattern", "pattern", info, "建禄格",
                "仅核建禄结构，建禄格用神另核。从化等外格不据此确定")
        return "建禄格", info, []
    if stage == "帝旺":
        eligible = day in "甲庚壬"
        _record(trace, "qianli.month_blade", "pattern", f"{day}日、{month}月见刃",
                "月刃格" if eligible else "另查月支藏干")
        if eligible:
            return "月刃格", "月支为帝旺，列入三组月刃", []
    stems = {pillars[k]["stem"] for k in ("year", "month", "hour")}
    rows = [row for row in chart["factors"]["month"]["ten_gods"] if _role(row["ten_god"]) != "比劫"]
    shown = [row for row in rows if row["stem"] in stems]
    main = [row for row in shown if row["layer"] == "本气"]
    candidates = main or shown or rows
    names = [PATTERN_BY_MONTH_GOD[row["ten_god"]] for row in candidates]
    info = "月支" + month + "，排除比劫后"
    info += ("透" + "、".join(row["stem"] for row in shown)) if shown else "未见透干"
    if len(candidates) == 1:
        info += "，取" + candidates[0]["layer"] + candidates[0]["stem"]
    name = names[0] if len(names) == 1 else "未定"
    limits = "并透或多藏皆不透，须复核力量与克合" if len(names) > 1 else ""
    if not names:
        limits = "月内只有比劫，八格条件不足"
    _record(trace, "qianli.pattern", "pattern", info, name, limits)
    return name, info, names


def _month_xing(month, other):
    """《千里命稿》2476–2482：两支可刑，循环中相冲的两支单列冲。"""
    if sanxing_hits([month, other]):  # 子卯及自刑
        return True
    pair = {month, other}
    return (len(pair) == 2
            and any(pair.issubset(cycle) for cycle in THREE_PUNISHMENTS_CYCLIC.values())
            and not any(pair == set(clash) for clash in CHONG_PAIRS))


def official(pillars, sp, gods, roles, trace):
    """只列正官已能检验的成败条件，成破并见不强裁。"""
    good, bad = [], []
    if sp["strength"] == "偏旺" and roles["财"]:
        good.append("身强见财生官")
    if sp["strength"] == "偏弱" and gods["正官"] >= 4 and roles["印"]:
        good.append("身弱，正官过半，见印生身")
    if not gods["七杀"]:
        good.append("未见七杀混杂")
    if gods["伤官"] and not roles["印"]:
        bad.append("伤官无印")
    if gods["七杀"]:
        bad.append("杀混")
    branches = [p["branch"] for p in pillars.values()]
    month = pillars["month"]["branch"]
    # 底本第1540行只并举刑冲破害，地支篇未列相破配对。
    for kind, pairs in (("冲", CHONG_PAIRS), ("害", HARM_PAIRS)):
        if any(month in pair and set(pair) <= set(branches) for pair in pairs):
            bad.append(f"月支逢{kind}")
    # 1540 并举刑冲破害，2482 又说刑力轻。只作反证，不单凭刑判破。
    # 逐支核月支，以免局中已有同名的刑时漏掉该月支。
    involved = [k for k in ("year", "day", "hour") if _month_xing(month, pillars[k]["branch"])]
    caution = []
    if involved:
        extent = "仅与时支相隔而刑，作用尤轻" if involved == ["hour"] else "刑力轻"
        caution.append(f"月支涉刑（{extent}，不单凭刑判破）")
    label = "未定"
    if good and not bad and not caution:
        label = "有成格条件"
    elif bad and not good:
        label = "有破格条件"
    reason = "、".join(good + bad + caution) or "所核成破条件均未见"
    _record(trace, "qianli.official", "pattern", reason, label,
            "透干与本气为检验范围，正官重暂按过半。底本未列地支相破的配对，破这一项留待核实。"
            "成破并见或条件不足不定成败，救应另核")
    return label, reason


def special(chart, sp, gods, roles, trace):
    pillars = chart["pillars"]
    candidates = []
    if sp["strength"] == "偏弱" and gods["七杀"] >= 4:
        if not roles["印"]:
            candidates.append("从杀待辨")
        _record(trace, "qianli.special", "pattern", "身弱，七杀过半",
                "有印，不取从杀" if roles["印"] else "从杀待辨", "仍须核杀旺与日主是否能任杀")
    day = pillars["day"]["stem"]
    month = pillars["month"]["branch"]
    if day in "丁壬" and any(stems_wuhe(day, pillars[k]["stem"]) for k in ("month", "hour")):
        if month in "亥卯未寅":
            candidates.append("丁壬化木待辨")
        _record(trace, "qianli.hua", "pattern", f"丁壬贴合，{month}月",
                "化木待辨" if month in "亥卯未寅" else "月令不合", "尚须复核妒合、破化等条件")
    return "、".join(candidates)


def useful(sp, roles, trace):
    """分列普通扶抑方向与八格举例所定的用神，不以一层代替另一层。"""
    band, name = sp["strength"], sp["pattern"]
    if band == "未定" or sp.get("tentative_special"):
        return [], [], "强弱或外格待辨", []
    help_roles, control = ["印", "比劫"], ["官杀", "食伤", "财"]
    weak = band == "偏弱"
    helpful, taboo = (help_roles, control) if weak else (control, help_roles)
    reason = "常规身弱喜扶" if weak else "常规身强喜抑"
    _record(trace, "qianli.fuyi", "use", reason, "、".join(helpful), "外格另判")
    # 取用看单一十神组是否明显多于其余各组，区别于强弱的合计数。
    leading = roles.most_common(2)
    dominant = leading[0][0] if len(leading) == 1 or leading[0][1] > leading[1][1] else None
    chosen, rule = [], ""
    if name == "正官格" and weak:
        if dominant == "财":
            chosen = ["比劫"] if roles["比劫"] else ["印"]
        elif dominant == "食伤":
            chosen = ["印"]
        rule = "qianli.use"
    elif name in {"正财格", "偏财格", "正印格", "偏印格", "食神格", "偏官格", "伤官格"}:
        if weak and dominant in {"财", "官杀"}:
            chosen = ["比劫"] if dominant == "财" else ["印"]
            rule = "qianli.eight_use"
        elif not weak and dominant == "印":
            chosen, rule = ["财"], "qianli.strong_use"
    if chosen:
        _record(trace, rule, "use", f"{name}，{band}，{dominant}最多", "格局用神取" + chosen[0],
                "八格举例中多、重暂按单组独多，须另核力量")
    return helpful, taboo, reason, chosen


def decades(chart, trace):
    runs = dayun_table(chart, remainder_in_days=True)
    if not runs:
        return []
    _record(trace, "qianli.direction", "run", f"{chart['pillars']['year']['stem']}年，{chart['birth']['gender']}命",
            f"从月建排首运{runs[0]['ganzhi']}", "女命总述与举例有异，按四例取向")
    if not runs[0]["start_datetime"]:
        return []
    start = runs[0]["start_datetime"]
    _record(trace, "ming.dayun", "run", "按顺逆取节，三日折年", start, "北京时，误差随出生时刻与节气精度变化")
    _record(trace, "qianli.start", "run", "余一日折一百二十天", start, "不足时辰按比例折算为工程约定")
    for run in runs:
        begin = datetime.fromisoformat(run["start_datetime"])
        run["switch_datetime"] = _add_months(begin, 60).strftime("%Y-%m-%d %H:%M")
    _record(trace, "qianli.decades", "run", "以交运起点为界", "前五年干七支三，后五年干三支七", "分量表示侧重")
    return runs


def _pair_text(left, right, relation):
    """以左方为我，保留生、克的方向。"""
    return {"同我": f"{left}与{right}同类", "生我": f"{right}生{left}", "克我": f"{right}克{left}",
            "我生": f"{left}生{right}", "我克": f"{left}克{right}"}[relation]


def _year_links(sources, targets, scope):
    """流年篇 1985–1999。只取来源对目标的作用，克合并列，未裁力量或合化。"""
    links = []
    for source, a in sources.items():
        for target, b in targets.items():
            # 天干篇、地支篇均列干支之间的生克（如 405、702 行），合只查干合、六合。
            effects = []
            if stems_wuhe(a, b) or any(set(pair) == {a, b} for pair in HE_PAIRS):
                effects.append(("合", f"{target}与{source}合"))
            rel = wuxing_relation(element_of(b), element_of(a))
            if rel == "克我" or (scope != "natal" and rel in ("生我", "同我")):
                effects.append((rel[0], _pair_text(target, source, rel)))
            for effect, text in effects:
                links.append({"kind": "克合" if effect in ("克", "合") else "生助", "scope": scope,
                              "source": source, "target": target, "effect": effect, "text": text})
    return links


def years(chart, sp, runs, annual, trace):
    day = STEM_ELEMENTS[chart["pillars"]["day"]["stem"]]
    natal = {f"原局{name}{axis}": char for k, name in zip(_POSITIONS, "年月日时")
             for axis, char in zip("干支", chart["pillars"][k]["ganzhi"])}
    # 八格取用给出十神组，按日干反查五行。不能用扶抑喜用代填格局用神。
    use = next((e for e in SHENG_CYCLE if _role_of_elem(day, e) in sp["pattern_use"]), None)
    matches = []
    for row in annual:
        year, gz = row["year"], row["ganzhi"]
        start = qualified_term(year, "立春")["instant"]
        stop = qualified_term(year + 1, "立春")["instant"]
        annual_chars = {"岁干": gz[0], "岁支": gz[1]}
        elements = [element_of(symbol) for symbol in gz]
        signs = [_role_of_elem(day, elem) for elem in elements]
        row["roles"] = signs
        row["use_hits"] = [axis for axis, sign in zip(("干", "支"), signs) if sign in sp["pattern_use"]]
        row["use_element"] = use
        row["use_relations"] = [_pair_text(axis, "用神", wuxing_relation(elem, use))
                                for axis, elem in zip(annual_chars, elements)] if use else []
        row["stem_branch_relation"] = _pair_text("岁干", "岁支", wuxing_relation(*elements))
        constraints = _year_links(natal, annual_chars, "natal")
        row["natal_relations"] = constraints
        # 同一个字既克又合时，取其所在位置一次。不同位置即便同字也须分别保留。
        blockers = {link["source"]: natal[link["source"]] for link in constraints}
        for run in runs:
            begin = datetime.fromisoformat(run["start_datetime"])
            mid = datetime.fromisoformat(run["switch_datetime"])
            end = _add_months(datetime.fromisoformat(runs[0]["start_datetime"]), 120 * run["index"])
            if stop <= begin or start >= end:
                continue
            periods = []
            for lo, hi, weights in ((begin, mid, [7, 3]), (mid, end, [3, 7])):
                if stop > lo and start < hi:
                    periods.append({"start": max(start, lo).isoformat(timespec="minutes"),
                                    "stop": min(stop, hi).isoformat(timespec="minutes"), "weights": weights})
            run_chars = {"运干": run["ganzhi"][0], "运支": run["ganzhi"][1]}
            direct = _year_links(run_chars, annual_chars, "run_year")
            indirect = _year_links(run_chars, blockers, "run_natal")
            matches.append({"year": year, "liunian": gz, "dayun": run["ganzhi"], "dayun_index": run["index"],
                            "periods": periods, "relations": constraints + direct + indirect})
            if use:
                facts = row["use_relations"] + [row["stem_branch_relation"]]
                facts.extend(link["text"] for link in constraints + direct + indirect)
                _record(trace, "qianli.years", "year", f"{year}年{gz}，{run['ganzhi']}运，取{sp['pattern_use'][0]}",
                        "年干支依次为" + "、".join(signs) + "，" + "、".join(facts),
                        "仅列天干与地支本气的关系。克合能否成立、轻重与救应另核")
    return matches


def analyze_factors(chart: dict, year: int | None) -> dict:
    pillars, factors = chart["pillars"], chart["factors"]
    trace = []
    gods = Counter(pillars[k]["ten_god"] for k in ("year", "month", "hour"))
    gods.update(factors[k]["ten_gods"][0]["ten_god"] for k in _POSITIONS)
    roles = Counter()
    for god, count in gods.items():
        roles[_role(god)] += count
    sp = strength(chart, roles, trace)
    stars = blade(pillars, trace)
    sp["pattern"], sp["pattern_basis"], sp["candidates"] = pattern(chart, trace)
    if sp["pattern"] == "正官格":
        sp["pattern_cheng_bai"], sp["pattern_cheng_bai_basis"] = official(pillars, sp, gods, roles, trace)
    sp["tentative_special"] = special(chart, sp, gods, roles, trace)
    sp["useful_gods"], sp["taboo_gods"], sp["useful_basis"], sp["pattern_use"] = useful(sp, roles, trace)
    runs = decades(chart, trace)
    if year is not None and not _birth_instant_dt(chart):
        raise ValueError("指定流年需要出生日期，不能从四柱占位纪元推算")
    annual = liunian_table(chart, year=year) if _birth_instant_dt(chart) else []
    matches = years(chart, sp, runs, annual, trace)
    day = pillars["day"]["stem"]
    summary = {"四柱": {k: row["ganzhi"] for k, row in pillars.items()}, "日主": day,
               "强弱": sp["strength"], "格局": sp["pattern"], "喜用": "、".join(sp["useful_gods"]) or "未定",
               "空亡": chart.get("xunkong") or []}
    conclusion = {k: sp.get(k) for k in ("strength", "strength_score", "pattern", "pattern_cheng_bai",
                                        "pattern_cheng_bai_basis", "useful_gods", "taboo_gods")}
    conclusion.update({"方向": "", "说明": sp["limits"], "所本": PROFILE, "dayun": runs,
                       "liunian": annual, "dayun_liunian": matches,
                       "verdicts": [{"code": key, "label": sp[key], "basis": sp[key + "_basis"]}
                                    for key in ("strength", "pattern")]})
    month_stem = annual[0]["ganzhi"][0] if year is not None and annual else pillars["year"]["stem"]
    return {"strength": sp, "chart_summary": summary, "conclusion": conclusion, "shensha": stars,
            "rule_trace": trace, "dayun": runs, "liu_yue": liuyue_table(month_stem, day), "tiaohou": None}
