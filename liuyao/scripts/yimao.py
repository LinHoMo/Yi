"""《易冒》专题研究口径。只复用装卦、题意归类及历法基元，规则见 B009。"""
from __future__ import annotations

from datetime import datetime, timedelta

from analysis_steps import step1_read_situation, _check_fu_cang
from _step5_dates import _next_date_with_day_branch
from chain_tables import question_context, question_subject
from judge import is_price_question
from kernel_path import load_data_json
from timing import requested_window, _chong
from util import _is_chong, _pos_to_name, element_strength_in_month, get_twelve_growth_stage
from yishu_core.symbols import BRANCH_ELEMENTS, KE_CYCLE, SHENG_CYCLE, TOMB_MAP, EARTHLY_BRANCHES

RULES = load_data_json("rules", "domain", "yimao.json", required=("topics", "limits", "directions"))


def _situation(branch: str, moving: bool, scene: dict) -> dict:
    """L400、415–418、688–692。动空日冲免散，另辨月破与绝冲的限制。"""
    day, month = scene["day_branch"], scene["month_branch"]
    el = BRANCH_ELEMENTS[branch]
    monthly = element_strength_in_month(el, scene["month_element"])
    daily = get_twelve_growth_stage(el, day)[0]
    clash = _is_chong(day, branch)
    broken = _is_chong(month, branch) and branch != day
    raw_empty = branch in scene["empty_branches"]
    scatter = moving and clash and branch != month and not raw_empty
    absolute = branch in ("寅", "申", "巳", "亥")
    grave = branch in TOMB_MAP.values()
    strong = monthly in ("旺", "相")
    hidden_move = clash and not moving and not raw_empty and not absolute and (grave or strong)
    filled = branch == month or (moving and not broken and not scatter) or (clash and not absolute and not scatter)
    if (moving and broken) or (clash and absolute and branch != month):
        filled = False
    empty = raw_empty and not filled
    day_break = clash and not moving and not raw_empty and not hidden_move and not absolute
    if scatter or broken or empty or day_break:
        strength = "衰"
    elif branch in (month, day) or strong or hidden_move:
        strength = "旺"
    else:
        strength = "衰"
    return {"use_god_branch": branch, "use_god_element": el, "strength_level": strength,
            "god_month_strength": monthly, "god_day_strength": daily,
            "is_empty": empty, "raw_empty": raw_empty, "is_month_break": broken,
            "is_an_dong": hidden_move, "day_break": day_break, "scattered": scatter,
            "day_clash": clash, "on_calendar": branch in (month, day),
            "summary_text": f"{branch}{el}月{monthly}、日{daily}，综合{strength}"}


def _hidden(h: dict, scene: dict, category: str) -> tuple[list[dict], str]:
    """L231–242。复用本宫首卦排伏，不用默认引擎的出伏结论。"""
    if scene["generation"] not in ("一世", "二世", "三世", "四世", "五世"):
        return [], "hidden"
    matches = _check_fu_cang(h, category, scene["palace_element"])["results"]
    options = []
    for pair in matches:
        fu, fei = pair["fu_shen"], pair["fei_shen"]
        flying = next(y for y in h["original_hexagram"]["yao_lines"] if y["position"] == fu["position"])
        state = _situation(fei["branch"], flying["is_moving"], scene)
        hidden = _situation(fu["branch"], False, scene)
        a, b = fu["element"], fei["element"]
        blocked = (KE_CYCLE[b] == a or get_twelve_growth_stage(a, fei["branch"])[0] == "绝"
                   or state["is_month_break"] or state["day_break"] or state["scattered"])
        emerges = (a == b or SHENG_CYCLE[b] == a or KE_CYCLE[a] == b or state["is_empty"])
        usable = (emerges and not blocked and not hidden["is_empty"] and not hidden["is_month_break"])
        options.append({"position": fu["position"], "earthly_branch": fu["branch"], "is_fu_cang": True,
                        "is_moving": False, "flying_branch": fei["branch"], "emerges": usable})
    if len(options) == 1 and not options[0]["emerges"]:
        return options, "blocked"
    return options, "" if options else "hidden"


def _select(h: dict, scene: dict) -> dict:
    """题意映射是工程归类。L1290 求财、L1425 谋事、L1195 试文、L1213 仕途。"""
    question = h.get("question") or ""
    ctx = question_context(question)
    focus = ctx["focus"]
    category = RULES["topics"].get(focus)
    if focus in ("取回物品", "归还物品", "物品交付"):
        category = RULES["objects"].get(ctx.get("use_key"))
    if focus == "项目进展":
        if any(key in question for key in ("托人", "委托", "请人", "托付")):
            category = "应爻"
        elif any(key in question for key in ("自办", "自己", "独自")):
            category = "世爻"
    if ctx.get("ask") == "地点" or is_price_question(question, ctx):
        category = None
    reason = ""
    options = []
    sought_hidden = False
    lines = h["original_hexagram"]["yao_lines"]
    if not category:
        reason = "scope"
    elif not scene.get("day_branch") or not scene.get("month_branch") or any(
            y["is_moving"] and not y.get("changed_branch") for y in lines):
        reason = "input"
    else:
        for y in lines:
            if (category == y["six_relation"] or (category == "应爻" and y["is_response"])
                    or (category == "世爻" and y["is_world"])):
                options.append({k: y[k] for k in ("position", "earthly_branch", "is_moving")})
        if not options:
            sought_hidden = True
            options, reason = _hidden(h, scene, category)
        if len(options) > 1:
            reason = "multiple"  # 冻结争点 liuyao.usegod_two_present，不按位置或动静代选。
    sel = {} if reason else options[0].copy()
    if sel:
        sel.update(category=category, name=_pos_to_name(sel["position"]),
                   element=BRANCH_ELEMENTS[sel["earthly_branch"]])
    policy = {}
    if reason:
        policy = {"kind": "profile_limited", "reason": reason, "why": RULES["limits"][reason]}
    return {"question_context": ctx, "question_class": ctx["class"], "use_god_category": category,
            "use_god_element": sel.get("element"), "selected_use_god": sel, "use_god_policy": policy,
            "use_god_count": len(options), "candidates": options, "has_fu_cang": sought_hidden,
            "summary_text": policy.get("why") or f"{question_subject(ctx)}取{category}，{sel['name']}{sel['earthly_branch']}"}


def _effect(src: str, target: str) -> int:
    if SHENG_CYCLE[src] == target:
        return 1
    if KE_CYCLE[src] == target:
        return -1
    return 0


def _collection(lines: list[dict], use: dict) -> dict:
    """《易冒》1290、1309 行。追索旧欠兼察应世，本项不代替财爻旺衰。"""
    ctx = use["question_context"]
    if not ctx.get("collecting") or ctx.get("payer") or use["use_god_category"] != "妻财":
        return {}
    world = next((y for y in lines if y.get("is_world")), None)
    response = next((y for y in lines if y.get("is_response")), None)
    if not world or not response:
        return {}
    source, target = response["earthly_branch"], world["earthly_branch"]
    controls = KE_CYCLE[BRANCH_ELEMENTS[source]] == BRANCH_ELEMENTS[target]
    return {"response": source, "world": target, "response_position": response["position"],
            "world_position": world["position"], "controls": controls}


def _change_relation(element: str, branch: str) -> tuple[int, str, str]:
    """《易冒》462–473 行。只求本动爻和自身所化的关系。"""
    phase = get_twelve_growth_stage(element, branch)[0]
    if phase == "长生":
        return 1, "动化长生", phase
    if phase == "绝":
        return -1, "动化绝", phase
    reverse = _effect(BRANCH_ELEMENTS[branch], element)
    return reverse, {1: "化回头生", -1: "化回头克", 0: "动变"}[reverse], ""


def _rescue_dispute(state: dict, scene: dict) -> str:
    """469、684 行。只有日死绝、无空破且临月或月生才需并核两种解释。"""
    if state["is_empty"] or state["is_month_break"] or state["god_day_strength"] not in ("死", "绝"):
        return ""
    if state["use_god_branch"] == scene["month_branch"]:
        return "临月能否解救存疑"
    if SHENG_CYCLE[scene["month_element"]] == state["use_god_element"]:
        return "月生能否解救存疑"
    return ""


def _changed_effect(element: str, branch: str, scene: dict) -> tuple[int, str, str]:
    """《易冒》392、408、469、684–685 行。变支空破独立于死绝得救争点。"""
    state = _situation(branch, False, scene)
    limits = []
    if state["is_empty"]:
        limits.append("旬空")
    if state["is_month_break"]:
        limits.append("月破")
    if state["god_day_strength"] in ("死", "绝"):
        limits.append("日" + state["god_day_strength"])
        dispute = _rescue_dispute(state, scene)
        if dispute:
            limits.append(dispute)
    if limits:
        return 0, "变爻" + branch + "、".join(limits) + "，暂不作用于本爻", ""
    return _change_relation(element, branch)


def _moving_clash(branch: str, changed: str | None, scene: dict, state: dict) -> tuple[bool, str]:
    """255–256、367–368、376、416 行。动爻临建或变支空破不作真反。"""
    if state["scattered"]:
        return True, "动爻逢日冲"
    if not changed or not _is_chong(branch, changed):
        return False, ""
    if state["on_calendar"]:
        return False, "化冲，本爻临建不散"
    transformed = _situation(changed, False, scene)
    if transformed["is_empty"] or transformed["is_month_break"]:
        return False, "化冲，变支空破不散"
    return True, "动化冲"


def _mutual_scatter(states: dict[int, dict]) -> set[int]:
    """《易冒》514、690 行。只比较仍能施力的明动本爻，逐对判断，免受爻序影响。"""
    active = [pos for pos, state in states.items()
              if not (state["scattered"] or state["is_month_break"] or state["is_empty"])]
    scattered = set()
    for index, pos in enumerate(active):
        first = states[pos]
        for other in active[index + 1:]:
            second = states[other]
            if not _is_chong(first["use_god_branch"], second["use_god_branch"]):
                continue
            for current, opponent in ((pos, other), (other, pos)):
                own = states[current]
                if own["on_calendar"]:
                    continue
                if own["strength_level"] == "衰" or states[opponent]["strength_level"] == "旺":
                    scattered.add(current)
    return scattered


def _apply_motion_chain(active: list[dict], scene: dict) -> None:
    """211–213、419、698 行。先定旁动之间的制伏，再取通往用神的生路。"""
    # 同五行并列只取一个位置说明来路，不重复给中转加分。用神自身不入旁动，不能绕回自救。
    if len(active) < 2:
        return
    ordered = sorted(active, key=lambda d: d["position"])
    elements = {row["position"]: BRANCH_ELEMENTS[row["original_branch"]] for row in ordered}
    emitters = set(elements.values())

    # 若两爻间有同动之爻可转生，依 213 行先看连续相生。缺一对应的桥才出现制伏边，
    # 从无上游制约的动爻开始处理，已受制者不能再制他爻。每轮至少移去一个位置。
    controls = {KE_CYCLE[el]: el for el in emitters if SHENG_CYCLE[el] not in emitters}
    pending = {row["position"]: row for row in ordered}
    available = {}
    while pending:
        remaining = {elements[pos] for pos in pending}
        free = [pos for pos, row in pending.items() if controls.get(elements[pos]) not in remaining
                or row["original_branch"] in (scene["day_branch"], scene["month_branch"])]
        if not free:
            break
        for pos in free:
            available.setdefault(elements[pos], pending.pop(pos))
        for pos in list(pending):
            attacker = available.get(controls.get(elements[pos]))
            if attacker:
                row = pending.pop(pos)
                row["effect_score"] = 0
                row["effect_on_usegod"] = f"受{attacker['name']}{attacker['original_branch']}制，暂不传递生克"

    for source in active:
        bridge = available.get(SHENG_CYCLE[elements[source["position"]]])
        if source["effect_score"] < 0 and bridge:
            # 忌神生元神，元神再生用。明动与暗动都可续生，末段只计一次。
            source["effect_score"] = 0
            source["effect_on_usegod"] = f"转生{bridge['name']}{bridge['original_branch']}，经此爻生用"


def _changes(lines: list[dict], scene: dict, sel: dict, *, restored: frozenset[int] = frozenset()) -> dict:
    """L212、214、416、684–685。先辨每爻，再看本动爻对主象的作用。"""
    moving, clashes = {}, {}
    for y in lines:
        if y["is_moving"]:
            pos, branch = y["position"], y["earthly_branch"]
            state = _situation(branch, True, scene)
            state["scattered"], clashes[pos] = _moving_clash(branch, y.get("changed_branch"), scene, state)
            moving[pos] = state
    mutual = _mutual_scatter(moving)
    details = []
    active = []
    for y in lines:
        branch = y["earthly_branch"]
        pos = y["position"]
        state = moving.get(pos) or _situation(branch, False, scene)
        main = pos == sel["position"] and not sel.get("is_fu_cang")
        if not y["is_moving"] and not state["is_an_dong"]:
            continue
        el = BRANCH_ELEMENTS[branch]
        changed = y.get("changed_branch") if y["is_moving"] else None
        reverse, change_type, growth = (0, "暗动", "")
        scattering = state["scattered"] or pos in mutual
        if pos in mutual:
            change_type = "明动两爻自冲"
        elif clashes.get(pos):
            change_type = clashes[pos]
        elif changed:
            if pos in restored:
                reverse, change_type, growth = _change_relation(el, changed)
            else:
                reverse, change_type, growth = _changed_effect(el, changed, scene)
            # 367、376、688 行。变支仍属本位的生绝关系，临建的原动爻免受其伤。
            if reverse < 0 and state["on_calendar"]:
                reverse = 0
                change_type += "，本爻临建免伤"
        effect = reverse if main else _effect(el, sel["element"])
        if scattering:
            effect, label = 0, "冲散"
        elif main and growth == "绝" and state["on_calendar"]:
            label = "本位临建，绝而不绝"
        elif main and growth:
            label = "本位得生" if growth == "长生" else "本位临绝，作用受限"
        elif not main and (state["is_month_break"] or state["is_empty"]):
            # 392、501、684、692 行。本位得变生，不等于破散之爻可以向外传生克。
            obstacle = "月破" if state["is_month_break"] else "旬空"
            if state["is_empty"] and state["is_month_break"]:
                obstacle = "旬空兼月破"
            effect, label = 0, f"本爻{obstacle}，暂不传递生克"
        elif not main and reverse < 0:
            effect, label = 0, "本爻受制，暂不传递生克"
        else:
            label = {1: "生用", -1: "克用", 0: "未直接生克用爻"}[effect]
        day_effect = "冲散" if state["scattered"] else "临月建，日冲例外"
        if state["raw_empty"] and state["day_clash"]:
            day_effect = "动空日冲免散，空破或绝冲限制仍在" if state["is_empty"] else "动空日冲免散，填实"
        details.append({"position": pos, "name": _pos_to_name(pos), "original_branch": branch,
                        "original_relation": y["six_relation"], "changed_branch": changed,
                        "line_role": "用神" if main else "旁爻", "change_type": change_type,
                        "change_growth": growth,
                        "effect_score": effect, "effect_on_usegod": label, "scattered": scattering,
                        "moving_day_clash": day_effect if y["is_moving"] and state["day_clash"] else ""})
        if not (main or scattering or state["is_empty"] or state["is_month_break"] or reverse < 0):
            active.append(details[-1])
    _apply_motion_chain(active, scene)
    signs = {d["effect_score"] for d in details} - {0}
    desc = "生克并见" if len(signs) > 1 else "生用" if 1 in signs else "克用" if -1 in signs else "未见直接生克"
    if any(d["change_growth"] == "绝" and d["line_role"] == "用神" and d["effect_score"] < 0 for d in details):
        desc = "用神化绝，另有生助" if 1 in signs else "用神化绝，作用受限"
    return {"has_moving_lines": bool(details), "details": details, "net_effect_description": desc,
            "net_effect": sum(d["effect_score"] for d in details), "summary_text": desc}


def _priority(scene: dict, strength: dict, changes: dict) -> str:
    """L698 通占轻重的工程归并。不同来源的生克并存保留分歧，不折算为概率。"""
    element = strength["use_god_element"]
    influences = {_effect(scene[k], element) for k in ("month_element", "day_element")}
    limited = any(d.get("change_growth") == "绝" and d["line_role"] == "用神" and d["effect_score"] < 0
                  for d in changes["details"])
    influences.update(d["effect_score"] for d in changes["details"]
                      if not (d.get("change_growth") == "绝" and d["line_role"] == "用神"))
    if any(d["line_role"] == "用神" and d["scattered"] for d in changes["details"]):
        return "散"
    if strength["is_empty"] and -1 in influences:
        return "克空"
    if strength["is_empty"] or strength["is_month_break"] or strength["day_break"]:
        return "空破"
    if strength["on_calendar"]:
        return "临建"
    supported = 1 in influences or element in (scene["day_element"], scene["month_element"])
    if -1 in influences:
        return "有玷" if supported else "受克"
    if limited:
        return "化绝有扶" if supported else "化绝"
    return "生扶" if supported else "待扶"


def _dates(h: dict, step2: dict, strength: dict, branch_case: str) -> list[dict]:
    """L700、1314 先择条件，再按历法找日期。单一条件下同类地支按就近排序。"""
    when = h["divination_time"].get("datetime")
    if not when or branch_case in ("散", "克空", "受克", "化绝"):
        return []
    wealth = step2["use_god_category"] == "妻财"
    branch, el = strength["use_god_branch"], strength["use_god_element"]
    if strength["is_empty"]:
        rule, targets = ("财空待填", [branch]) if wealth else ("主象空候冲", [_chong(branch)])
    elif strength["is_month_break"]:
        if not wealth:
            return []
        rule, targets = "财破待补", [branch]
    elif strength["god_day_strength"] == "绝":
        rule, targets = "绝待生", [b for b in EARTHLY_BRANCHES if SHENG_CYCLE[BRANCH_ELEMENTS[b]] == el]
    elif strength["strength_level"] == "旺":
        rule, targets = "旺待墓库", [TOMB_MAP[el]]
    else:
        rule, targets = "衰待扶", [b for b in EARTHLY_BRANCHES if BRANCH_ELEMENTS[b] == el]
    start = datetime.fromisoformat(when)
    limit = requested_window(h.get("question"), when, chart=h, time_question=step2["question_context"]["ask"] == "时间")
    if limit and limit.get("限制"):
        return []
    if limit:
        first = datetime.fromisoformat(limit["起"]).replace(tzinfo=start.tzinfo)
        start = max(start, first - timedelta(days=1))
    dates = []
    for target in targets:
        day = _next_date_with_day_branch(start, target)
        if day and (not limit or day.date().isoformat() <= limit["止"]):
            dates.append({"rule": rule, "date": day.date().isoformat(), "branch": target})
    return sorted(dates, key=lambda d: d["date"])[:3]


def study_chain(h: dict) -> dict:
    scene = step1_read_situation(h)
    use = _select(h, scene)
    sel = use["selected_use_god"]
    strength, changes, dates = {}, {}, []
    branch_case, verdict = "", "未定"
    description = use["use_god_policy"].get("why")
    if sel:
        strength = _situation(sel["earthly_branch"], sel["is_moving"], scene)
        lines = h["original_hexagram"]["yao_lines"]
        changes = _changes(lines, scene, sel)
        branch_case = _priority(scene, strength, changes)
        # 469 行的死绝得救能否恢复 684 行受限的变支，未见专条。各变支同受日月，
        # 分别按两种解释重走同一动变链。只有两者判向分档不一致时才停断、停取日期。
        disputed = frozenset(row["position"] for row in changes["details"]
                             if row["changed_branch"] and not row["scattered"]
                             and _rescue_dispute(_situation(row["changed_branch"], False, scene), scene))
        if disputed:
            alternate = _changes(lines, scene, sel, restored=disputed)
            other = _priority(scene, strength, alternate)
            if other != branch_case:
                changes["rescue_dispute"] = {"positions": sorted(disputed), "without_relief": branch_case,
                                              "with_relief": other}
                branch_case = "变支待裁"
        verdict, description = RULES["directions"][branch_case]
        if branch_case == "变支待裁":
            description = description.format(**changes["rescue_dispute"])
        else:
            dates = _dates(h, use, strength, branch_case)
    timing = {"key_branches": [d["branch"] + "日" for d in dates],
              "summary_text": "、".join(d["rule"] + d["branch"] + "日" for d in dates)}
    synthesis = {"verdict": verdict, "verdict_description": description, "priority": branch_case,
                 "final_score": None, "strength_level": strength.get("strength_level"),
                 "timing": timing, "yingqi_dates": {"dates": dates}, "classical_quotes": []}
    if sel:
        relation = _collection(h["original_hexagram"]["yao_lines"], use)
        if relation:
            synthesis["collection"] = relation
            if relation["controls"]:
                synthesis["collection_note"] = RULES["collection_note"]
                synthesis["verdict_description"] = description + "。" + synthesis["collection_note"]
    return {"step1_situational_reading": scene, "step2_use_god_identification": use,
            "step3_strength_analysis": strength, "step4_change_analysis": changes,
            "step5_synthesis": synthesis, "pattern_tags": [], "pattern_lines": []}
