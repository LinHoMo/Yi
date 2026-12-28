from __future__ import annotations

# 第五百零八批升格：本文件在 <学科根>/engine/ 下，已不在 scripts/。
# 定位只走 _bootstrap 一份实现（向上搜 scripts/kernel_path.py，不按层数硬算），
# 依次配好 本目录／scripts／学科根 三处 sys.path，再交给 kernel_path 定位内核。
import os as _ks_os, sys as _ks_sys

_ks_d = _ks_os.path.dirname(_ks_os.path.abspath(__file__))
if _ks_d not in _ks_sys.path:
    _ks_sys.path.insert(0, _ks_d)

# _bootstrap 在 engine/ 根（本文件的上层）：先入该目录，本文件才不依赖调用方替它配路径。
_ks_engine = _ks_os.path.dirname(_ks_d)
if _ks_engine not in _ks_sys.path:
    _ks_sys.path.insert(0, _ks_engine)

from _bootstrap import setup as _ks_setup  # noqa: E402

_ks_setup(__file__)
import labels_loader as _labels  # noqa: E402  210批 §一.1 断语外置
_S4 = _labels.load("step4")


from yishu_core.symbols import (  # noqa: E402  象数基元唯一真值源
    BRANCH_ELEMENTS,
    CHONG_PAIRS,
    EARTHLY_BRANCHES,
    HE_PAIRS,
    HEXAGRAM_KIND_LIUCHONG,
    HEXAGRAM_KIND_LIUHE,
    KE_CYCLE,
    RETREAT_PAIRS,
    SHENG_CYCLE,
    TOMB_MAP,
    hexagram_branches,
    hexagram_he_chong_kind,
    SAN_HUI_GROUPS,
)


import re
from datetime import date, datetime


from chain_tables import _BRANCH_CLASH_MAP, _HE_MAP, _HEXAGRAM_HARMONY_SET
from timing import requested_window


from util import (  # noqa: E402  311批拆分：纯工具归 util（CONTRACT §六-6）
    _branch_element,
    _pos_to_name,
    element_strength_in_month,
    get_changed_hexagram_branch,
    get_relation_from_element,
    motion_kind,
    safe_get,
    source_binding,
    yuan_can_generate,
    yuan_tomb,
)
from chain_verdicts import PATTERN_NOTES_EXTRA  # noqa: E402  断语表装载

# ─── 全局变量 ───
_USE_GOD_RULES: list[dict] | None = None

from step2 import _element_to_relation  # 跨文件引用

# ═══ chain_step4.py ═══


def current_change_effect(net_effect: float, details: list[dict]) -> float:
    """本位仍有力的合住原神，须冲开才能生用。日月合绊已经计入净分。"""
    bound_strength = sum(
        row["effect_score"] for row in details
        if row.get("support_bound") and not row.get("generates_use") and row.get("effect_score", 0) > 0
    )
    return round(net_effect - bound_strength, 2)


def _deferred_change(r: dict, original: str, changed: str, month: str, day: str, kind: str) -> tuple[str, str, str]:
    """《增删卜易》1287、1182 行。进退遇空破先候填，近事得时暂不退。"""
    strength = r.get("_step3_data") or {}
    empty = r.get("empty_branches") or []
    pending = []
    for label, branch in (("本爻", original), ("变爻", changed)):
        # 692、991 行。冲空为实，破临日建另辨本爻有无旁克。
        if branch in empty and _BRANCH_CLASH_MAP.get(day) != branch:
            pending.append(f"{label}{branch}旬空")
        if _BRANCH_CLASH_MAP.get(month) == branch:
            if branch != day or (branch == original and strength.get("month_break_modifier") != 1.0):
                pending.append(f"{label}{branch}月破")
    if pending:
        key = "advance_await_fill" if kind == "化进神" else "retreat_await_fill"
        reason = _S4[key].format(conditions="、".join(pending))
        support = ""
        # 《增删》1238 与《卜筮正宗》3068。保留后续可进的条件，不预支即时分。
        if kind == "化进神":
            if changed == day:
                support = "advance_change_on_day"
            elif _BRANCH_CLASH_MAP.get(month) == changed and day in _HE_MAP.get(changed, ()):
                support = "advance_change_join"
        return "await_fill", reason + (_S4[support] if support else ""), support
    # 进退均为同五行，月、日的旺相判据共用旺衰步骤。明暗生扶只取实际能传生者。
    supported = (strength.get("god_month_strength") in ("旺", "相")
                 or strength.get("god_day_strength") in ("旺", "相")
                 or strength.get("moving_births_use") or strength.get("hidden_births_use"))
    if kind == "化进神":
        if not supported and strength.get("god_month_strength") and strength.get("god_day_strength"):
            return "await_strength", _S4["advance_await_strength"], ""
        return "", "", ""
    context = (r.get("_step2_data") or {}).get("question_context") or {}
    if not supported or context.get("ask") == "地点":
        return "", "", ""
    instant = (r.get("divination_time") or {}).get("datetime")
    window = requested_window(r.get("question"), instant, time_question=context.get("ask") == "时间")
    # 972 行按日时、年月分近远。本实现只认明确的日、周短窗，七日为工程取界。
    if (window and not re.search(r"[年月季]", window["原词"])
            and 0 <= (date.fromisoformat(window["止"]) - datetime.fromisoformat(instant).date()).days <= 7):
        return "near_supported", _S4["retreat_near_supported"], ""
    return "", "", ""


def step4_analyze_changes(r: dict) -> dict:
    """Step 4 察变：动爻六亲 + 动化类型（回头生克/进退/化合/墓绝）+ 用神净效应。"""
    # 获取上下文
    hex_info = safe_get(r, "original_hexagram", default={})
    yao_lines = safe_get(hex_info, "yao_lines", default=[])
    changed = safe_get(r, "changed_hexagram", default={})
    changed_name = safe_get(changed, "name", default=None)
    palace_element = safe_get(hex_info, "palace_element", default="")

    # 获取日月建
    div_time = safe_get(r, "divination_time", default={})
    month_stem_branch = safe_get(div_time, "month_stem_branch", default="")
    day_stem_branch = safe_get(div_time, "day_stem_branch", default="")
    month_branch = month_stem_branch[1:] if len(month_stem_branch) >= 2 else ""
    day_branch = day_stem_branch[1:] if len(day_stem_branch) >= 2 else ""

    # 获取用神信息（从 step2）
    step2_data = safe_get(r, "_step2_data", default={})
    use_god_category = safe_get(step2_data, "use_god_category", default="")
    use_god_element = safe_get(step2_data, "use_god_element", default="")
    yuan_shen_element = safe_get(step2_data, "yuan_shen", "element", default="")
    ji_shen_element = safe_get(step2_data, "ji_shen", "element", default="")
    chou_shen_element = safe_get(step2_data, "chou_shen", "element", default="")

    # ---------- 4.1: 收集所有动爻信息 ----------
    moving_lines = [yao for yao in yao_lines if yao.get("is_moving", False)]

    # Check for 暗动 even in "static" hexagrams (no explicit moving lines)
    step3_hm_data = safe_get(r, "_step3_data", default={})
    hm_lines = step3_hm_data.get("hidden_movement", []) or []

    if not moving_lines and not hm_lines:
        return {
            "has_moving_lines": False,
            "has_hidden_movement": False,
            "moving_count": 0,
            "details": [],
            "favorable_changes": [],
            "unfavorable_changes": [],
            "tan_sheng_wan_ke": [],
            "tan_he_wan_sheng_ke": [],
            "greedy_harmony_issues": [],
            "greedy_harmony_score": 0.0,
            "net_effect": 0.0,
            "current_effect": 0.0,
            "net_effect_description": "静卦无动爻，以用神旺衰论吉凶",
            "summary_text": "静卦，无动爻变化。吉凶专凭用神旺衰断之。",
        }

    # ---------- 4.2: 逐动爻分析 ----------
    details = []
    favorable_changes = []
    unfavorable_changes = []
    net_effect = 0.0

    # 598 批（`YI_CHOU_SHEN=0` 关档）：**仇神发动而原神无救护**。《卜筮正宗》源L1024 逐字
    # 「凡占卦要知仇神，先看制克原神生扶忌神者，即是仇神也．如卦中仇神发动，则原神被伤，
    # 用神无根，忌神倍力，其祸可胜道耶」——仇神动的危害在于「原神被伤」，原神自己动即有救护，
    # 旧实现一律只记 −0.2，书里这一格明显更重。此处只按「原神是否动」分档，不做其它调参。
    _yuan_cat = ""
    if yuan_shen_element:
        try:
            _yuan_cat = get_relation_from_element(yuan_shen_element, palace_element)
        except Exception:
            _yuan_cat = ""
    _yuan_moving = any(
        isinstance(y, dict) and y.get("is_moving") and y.get("six_relation") == _yuan_cat
        for y in yao_lines
    ) if _yuan_cat else False
    # 607 批：仇神同六亲有动爻（用于《增删卜易》源L552 第五款「忌神与仇神同动」）。
    _chou_cat = get_relation_from_element(chou_shen_element, palace_element) if chou_shen_element else ""
    _chou_moving = any(
        isinstance(y, dict) and y.get("is_moving") and y.get("six_relation") == _chou_cat
        for y in yao_lines
    ) if _chou_cat else False
    # 同句还要求「用神无根」；用神自己动（含化临官／回头生者）就不作无根论，故加重档另加此门。
    selected = step2_data.get("selected_use_god") or {}
    _ug_moving = bool(selected.get("is_moving"))
    _chou_heavy = _ks_os.environ.get("YI_CHOU_SHEN", "1") != "0"

    empty = r.get("empty_branches") or []
    relief = step3_hm_data.get("desperate_relief_info") or {}
    for yao in moving_lines:
        pos = yao.get("position", 0)
        orig_branch = yao.get("earthly_branch", "")
        orig_relation = yao.get("six_relation", "")
        orig_element = _branch_element(orig_branch)
        orig_spirit = yao.get("six_spirit", "")

        # 获取变爻地支
        chg_branch = get_changed_hexagram_branch(changed_name, pos) if changed_name else None
        chg_element = _branch_element(chg_branch) if chg_branch else ""
        chg_relation = get_relation_from_element(chg_element, palace_element) if chg_element else ""

        # 取用已在 step2 完成。世应按所选本位识别，伏神和化出不借用飞爻或本爻。
        if _is_selected_line(yao, selected):
            line_role = "用神"
        else:
            line_role = _classify_line_role(
                orig_relation, use_god_category, orig_element, use_god_element,
                yuan_shen_element, ji_shen_element, chou_shen_element, selected=selected,
            )

        # 判断变化类型
        change_type = _determine_change_type(
            orig_branch, chg_branch, orig_element, chg_element,
            month_branch, day_branch
        )

        # 分析对用神的直接/间接影响
        effect_on_usegod = _analyze_effect_on_use_god(
            orig_branch, chg_branch,
            orig_element, chg_element,
            use_god_element,
            change_type,
            line_role,
            month_branch,
            yuan_moving=_yuan_moving,
            chou_heavy=_chou_heavy,
            use_god_moving=_ug_moving,
            day_branch=day_branch,
            chou_moving=_chou_moving,
            active_branches=[yl.get("earthly_branch", "") for yl in moving_lines],
        )

        deferred_state = ""
        advance_support = ""
        kind = change_type["type"]
        if line_role == "用神" and kind in ("化进神", "化退神"):
            deferred_state, reason, advance_support = _deferred_change(
                r, orig_branch, chg_branch, month_branch, day_branch, kind)
            if deferred_state:
                effect_on_usegod = {"score": 0.0, "description": reason}
                change_type["detail"] = f"{orig_branch}化{chg_branch}，{reason}"

        # 本位动变有力与能否立刻向他爻传生是两件事。《增删卜易》539、738、1480 行。
        bound = ""
        can_support = line_role == "原神" and effect_on_usegod["score"] > 0
        if can_support:
            bound = source_binding(yao, yao_lines, use_god_element, month_branch, day_branch)
            if bound and change_type["type"] == "化退神":
                deferred_state = "bound_source"
                # 1287 行的旺相暂不退与 1480 行的合住待冲并存。保留本位旺相，
                # 4.3b 另计日月合绊，仍不向月破、病药传递立即生用。
                effect_on_usegod["description"] = _S4["source_bound_retreat"].format(bound=bound)
                change_type["detail"] = f"{orig_branch}化{chg_branch}退，本位旺相，合住待冲"
            elif bound:
                effect_on_usegod = {"score": 0.0, "description": f"原神与{bound}合住，待冲开后再看生扶"}
            elif change_type["type"] == "化进神" and (orig_branch in empty or chg_branch in empty):
                # 541、542 行旺动临空可用，1287 行进神有一空破须待实。不能先加化进分。
                deferred_state = "await_fill"
                effect_on_usegod = {"score": 0.0, "description": _S4["source_advance_await_fill"]}
                change_type["detail"] = f"{orig_branch}化{chg_branch}，{effect_on_usegod['description']}"
            elif change_type["type"] == "六合" and relief.get("score_modifier", 0) > 0:
                # 本位化扶（738 行）与救绝（1706 行）共用同一动爻，旺衰已计生扶。
                effect_on_usegod = {"score": 0.0, "description": "原神本位化扶，生用已计入绝处逢生"}
        detail = {
            "position": pos,
            "name": _pos_to_name(pos),
            "original_branch": orig_branch,
            "original_element": orig_element,
            "original_relation": orig_relation,
            "original_spirit": orig_spirit,
            "line_role": line_role,
            "support_bound": bound,
            "generates_use": can_support and not bound,
            "changed_branch": chg_branch,
            "changed_element": chg_element,
            "changed_relation": chg_relation,
            "change_type": change_type["type"],
            "change_detail": change_type["detail"],
            "effect_on_usegod": effect_on_usegod["description"],
            "effect_score": effect_on_usegod["score"],
        }
        if deferred_state:
            detail["advance_state" if kind == "化进神" else "retreat_state"] = deferred_state
        if advance_support:
            detail["advance_support"] = advance_support
        details.append(detail)

        net_effect += effect_on_usegod["score"]

        if effect_on_usegod["score"] > 0 and not bound:
            favorable_changes.append(detail)
        elif effect_on_usegod["score"] < 0:
            unfavorable_changes.append(detail)

    # ---------- 4.3: 贪生忘克/贪合忘生克规则 ----------
    # 书源：《增删卜易》「貪生貪合，刑沖克害皆忘……貪合忘克忘沖」——效应减半为工程映射
    tan_sheng_wan_ke = _check_tan_sheng_wan_ke(details, use_god_element, palace_element)
    tan_he_wan_sheng_ke = _check_tan_he_wan_sheng_ke(details, yao_lines, use_god_category)

    # 应用贪生忘克修正
    for rule in tan_sheng_wan_ke:
        detail = next((d for d in details if d["position"] == rule["detail_position"]), None)
        if detail:
            old_score = detail["effect_score"]
            detail["effect_score"] *= 0.5  # 减半效应
            detail["effect_on_usegod"] += f"（贪生忘克：{rule['reason']}）"
            net_effect += (detail["effect_score"] - old_score)

    for rule in tan_he_wan_sheng_ke:
        detail = next((d for d in details if d["position"] == rule["detail_position"]), None)
        if detail:
            old_score = detail["effect_score"]
            detail["effect_score"] *= 0.5
            detail["effect_on_usegod"] += f"（贪合忘生克：{rule['reason']}）"
            net_effect += (detail["effect_score"] - old_score)

    # ---------- 4.3b: 贪合忘生克（日月合绊检查） ----------
    # 书源：《增删卜易》「動逢合而絆住：忌神動逢日月相合則不成凶，元神動逢日月合住則不濟事」
    # Also include 暗动 lines for greedy harmony check
    # Combine moving lines with hidden-moved lines (as virtual moving lines for harmony check)
    all_active_lines = list(moving_lines)
    for hm in hm_lines:
        for yl in yao_lines:
            if yl.get("position") == hm.get("position"):
                all_active_lines.append(yl)
                break

    greedy_harmony_score, greedy_harmony_issues = _check_greedy_harmony(
        yao_lines=all_active_lines,
        moving_lines=all_active_lines,
        day_branch=day_branch,
        month_branch=month_branch,
        use_god_category=use_god_category,
        yuan_shen_element=yuan_shen_element,
        ji_shen_element=ji_shen_element,
        palace_element=palace_element,
        selected=selected,
    )

    net_effect += greedy_harmony_score

    # ---------- 4.3c: 进退神不再另计一次数值（旧实现为重复计分且符号反向）----------
    # 旧块把 advanced_analysis.advance_retreat.details[].advance_score 直接累加进
    # net_effect。而该分数出自 classical_enhancements.analyze_advance_retreat，
    # 它按「化进=+2~3.5、化退=−2~−1.4」定价，**不含爻的角色**。
    # 4.3a/b 的逐爻评分已按角色给进退定价（step4.py:487/522/541）：
    #   原神化进 +1.0 / 化退 −0.5；忌神化进 −1.0 / 化退 +0.5；仇神化退 +0.3。
    # 于是旧块既重复计数，又把忌神化进的符号覆盖成正——忌神越进，分数越高，
    # 方向判词随之翻吉（外部验证集 wikisource_direction 10 例方向失分中 9 例偏吉）。
    # 《增删卜易》源L541 逐字「元神旺动临空化空五也」只让元神旺相/旺动者得力；
    # 《增删卜易》源L551 逐字「元神休囚动化退神三也」又把休囚化退者列为无力生用神——
    #   原文也只让元神旺动加分、元神休囚化退减分，
    # 从无从忌神化进反加之理。进退神的**文字**仍由 advanced_analysis 呈现，
    # 数值只走逐爻这一条通道。

    # ---------- 4.4: 净效应判断 ----------
    net_effect = round(net_effect, 2)
    # 五档描述与「符号」都从 net_effect_band 一处出：以前回归断言里另写了一套
    # ±0.3 的符号阈值，与引擎自述的 ±0.5 中性带互相打架（同一个 -0.4，引擎说中性、
    # 断言算负），见 docs/CHANGELOG.md 第十七批「阈值统一」一条。
    current = current_change_effect(net_effect, details)
    deferred = [d for d in details if d["support_bound"] or d.get("retreat_state") or d.get("advance_state")]
    if deferred:
        net_description = _S4["current_motion"][net_effect_sign(current)]
    else:
        net_description = NET_BAND_TEXT[net_effect_band(net_effect)]

    greedy_harmony_summary = ""
    if greedy_harmony_issues:
        issue_descs = [i["effect"] for i in greedy_harmony_issues if i.get("score_effect", 0) != 0]
        if issue_descs:
            greedy_harmony_summary = "日月合绊：" + "、".join(issue_descs) + "；"

    return {
        "has_moving_lines": bool(moving_lines),
        "has_hidden_movement": bool(hm_lines),
        "moving_count": len(moving_lines),
        "details": details,
        "favorable_changes": favorable_changes,
        "unfavorable_changes": unfavorable_changes,
        "favorable_count": len(favorable_changes),
        "unfavorable_count": len(unfavorable_changes),
        "tan_sheng_wan_ke": tan_sheng_wan_ke,
        "tan_he_wan_sheng_ke": tan_he_wan_sheng_ke,
        "greedy_harmony_issues": greedy_harmony_issues,
        "greedy_harmony_score": greedy_harmony_score,
        "net_effect": net_effect,
        "current_effect": current,
        "net_effect_description": net_description if moving_lines else "无明动，另见暗动",
        "summary_text": "无明动，另见暗动。" if not moving_lines else _compose_change_summary(
            moving_lines, favorable_changes, unfavorable_changes,
            tan_sheng_wan_ke, tan_he_wan_sheng_ke, greedy_harmony_summary,
            current, net_description, deferred=deferred,
        ),
    }


def _user_reason(text: str, fallback: str = "") -> str:
    """将开发者风格的 reason 精练为 ≤15 字的人话描述。"""
    if not text:
        return fallback
    s = re.sub(r'【[^】]*】', '', text)
    s = re.sub(r'\(x[\d.]+\)', '', s)
    s = re.sub(r'[（(]\d+\.?\d*[)）]', '', s)
    s = re.sub(r'（[^）]*）', '', s)
    s = re.sub(r'\s*[+-]\d+\.?\d*$', '', s)
    s = s.strip()
    if len(s) > 15:
        m = re.search(r'[，；、。]', s)
        if m and m.start() >= 4:
            s = s[:m.start()]
        else:
            s = s[:15]
    s = s.strip('，；、。')
    return s if s else fallback


__all__ = [
    "_compose_change_summary",
    "_classify_line_role",
    "net_effect_band",
    "net_effect_sign",
    "_determine_change_type",
    "_analyze_effect_on_use_god",
    "_check_tan_sheng_wan_ke",
    "_check_tan_he_wan_sheng_ke",
    "_detect_classical_illness_pattern",
    "_detect_hexagram_harmony_clash_pattern",
    "_detect_special_pattern",
    "_forms_hexagram_harmony",
    "_check_greedy_harmony",
    "step4_analyze_changes",
    "_user_reason",
]


# ═══ chain_step4_changes.py ═══


def _compose_change_summary(moving_lines, favorable_changes, unfavorable_changes,
                            tan_sheng_wan_ke, tan_he_wan_sheng_ke, greedy_harmony_summary,
                            net_effect, net_description, *, deferred=()) -> str:
    n = len(moving_lines or [])
    if n == 0:
        return _S4["jing_dong"]
    parts = [f"卦中有{n}个动爻。"]
    if deferred:
        parts.extend(f"{d['name']}{d['effect_on_usegod']}。" for d in deferred)
        parts.append(f"{net_description}。")
        return "".join(parts)
    fav, unfav = len(favorable_changes or []), len(unfavorable_changes or [])
    if fav and not unfav:
        parts.append("动处总体是帮事情的。")
    elif unfav and not fav:
        parts.append("动处总体在拖后腿。")
    elif fav and unfav:
        parts.append(f"有帮衬也有牵扯（利{fav}弊{unfav}），不能只看一处。")
    else:
        parts.append("动处影响平淡，主线仍在用神。")
    reasons = []
    for r in (tan_sheng_wan_ke or []):
        reasons.append(str(r.get("reason") or ""))
    for r in (tan_he_wan_sheng_ke or []):
        reasons.append(str(r.get("reason") or ""))
    if greedy_harmony_summary:
        reasons.append(str(greedy_harmony_summary).rstrip("；"))
    reasons = [x.rstrip("；。") for x in reasons if x]
    if reasons:
        parts.append("具体来看：" + "；".join(reasons[:4]) + "。")
    net_desc = str(net_description or "").replace("（动变总体有利）", "").replace("（动变总体不利）", "")
    net_desc = net_desc.replace("（动变利弊参半）", "").strip()
    sign = net_effect_sign(net_effect)
    if sign == "positive":
        parts.append("综合动变，对事情偏有利。")
    elif sign == "negative":
        parts.append("综合动变，对事情偏不利。" + (f"（{net_desc}）" if net_desc and net_desc not in ("中性", "偏吉", "偏凶") else ""))
    else:
        parts.append("综合动变，利弊大致相抵。")
    return "".join(parts)


NET_STRONG = 1.5   # 大吉/大凶 边界
NET_MILD = 0.5     # 偏吉/偏凶 与 中性 的边界——净效应的「符号」也用它，别无二处口径
NET_BAND_TEXT = _labels.load("net_band")  # 键面＝五档标签，值面在 data


def net_effect_band(net) -> str:
    """净效应五档：唯一一份比较链，描述文字与符号都从这里派生。"""
    v = float(net or 0)
    if v >= NET_STRONG:
        return "大吉"
    if v >= NET_MILD:
        return "偏吉"
    if v >= -NET_MILD:
        return "中性"
    if v >= -NET_STRONG:
        return "偏凶"
    return "大凶"


def net_effect_sign(net) -> str:
    """净效应符号（positive/neutral/negative）——测试断言用引擎自述的同一档位，
    不再另立 ±0.3 一套（同一 -0.4 引擎说中性、旧断言算负，见 CHANGELOG 第十七批）。"""
    band = net_effect_band(net)
    if band in ("大吉", "偏吉"):
        return "positive"
    if band in ("偏凶", "大凶"):
        return "negative"
    return "neutral"


def _is_selected_line(line: dict, selected: dict) -> bool:
    return bool(selected and not selected.get("is_fu_cang") and not selected.get("huachu")
                and line.get("position") == selected.get("position")
                and line.get("earthly_branch") == selected.get("earthly_branch"))


def _classify_line_role(
    relation: str,
    use_god_category: str,
    element: str,
    use_god_element: str,
    yuan_shen_element: str,
    ji_shen_element: str,
    chou_shen_element: str,
    *, selected: dict | None = None,
) -> str:
    """动爻身份：用神/用神同气/原神/忌神/仇神/泄用/生用/克用/闲神。"""
    if not selected and relation == use_god_category:
        return "用神"
    if element == use_god_element:
        return "用神同气"
    if element == yuan_shen_element:
        return "原神"
    if element == ji_shen_element:
        return "忌神"
    if element == chou_shen_element:
        return "仇神"
    # 其他：判断与用神关系
    if SHENG_CYCLE.get(element) == use_god_element:
        return "生用神之爻"  # 生用神者
    if KE_CYCLE.get(element) == use_god_element:
        return "克用神之爻"  # 克用神者
    # 五行对用神只有五态：同我、生我、克我、我克、**我生**。前四态上面都有身份，
    # 第五态（我生者）过去落到"闲神"，于是用神去生动爻＝泄气这件事在净效应里
    # 恒等于 0——三例回归（reg_14/17/18）报「动变净效应 实际+0.00」就是同一条漏项。
    if SHENG_CYCLE.get(use_god_element) == element:
        return "泄用之神"
    return "闲神"


def _determine_change_type(
    orig_branch: str,
    chg_branch: str | None,
    orig_element: str,
    chg_element: str,
    month_branch: str,
    day_branch: str,
) -> dict:
    """动爻变化类型：无变/回头生/回头克/六合/化进/化退/化墓/化合/月破/日破。"""
    kind = motion_kind(orig_branch, chg_branch, orig_element, chg_element, month_branch, day_branch)
    if kind == "无变爻":
        return {"type": "无变爻", "detail": "变卦缺失"}
    if kind == "六合":
        return {"type": "六合", "detail": f"{orig_branch}动化{chg_branch}，本位回头相合"}

    # 回头生：变爻五行生动爻五行
    if SHENG_CYCLE.get(chg_element) == orig_element:
        return {"type": "回头生", "detail": f"变爻{chg_element}生动爻{orig_element}，化进"}

    # 回头克：变爻五行克动爻五行
    if KE_CYCLE.get(chg_element) == orig_element:
        return {"type": "回头克", "detail": f"变爻{chg_element}克动爻{orig_element}，不利"}

    # 化进/化退
    if kind == "化进神":
        return {"type": "化进神", "detail": f"{orig_branch}化{chg_branch}进，力量递增"}
    if kind == "化退神":
        return {"type": "化退神", "detail": f"{orig_branch}化{chg_branch}退，力量递减"}

    # 化墓
    if kind == "化墓":
        return {"type": "化墓", "detail": f"{orig_element}化入{chg_branch}墓库，困顿之象"}

    # 化绝
    if kind == "化绝":
        return {"type": "化绝", "detail": f"{orig_element}化入{chg_branch}绝地，气绝之象"}

    # 化破／化散：变爻被月建冲＝月破，被日辰冲＝日散。
    # 642 批书据《增删卜易》源L551／L553 逐字「元神休囚动而化绝、化克、化破、化散六也」
    # 与「忌神动化绝化破、化克、化散六也」——"化破""化散"是与化绝并列的独立变爻态，
    # 旧实现只判到化绝/回头克，无此两档（开关 YI_HUA_PO_SAN，=0 回旧）。
    if kind == "化破":
        return {"type": "化破", "detail": f"变爻{chg_branch}逢{month_branch}月冲，月破无力"}
    if kind == "化散":
        return {"type": "化散", "detail": f"变爻{chg_branch}逢{day_branch}日冲，冲散无力"}

    # 反吟
    if kind == "反吟":
        return {"type": "反吟", "detail": f"{orig_branch}冲{chg_branch}，反复不安"}

    return {"type": "化合", "detail": f"{orig_branch}→{chg_branch}，性质转变（{orig_element}→{chg_element}）"}


def _analyze_effect_on_use_god(
    orig_branch: str,
    chg_branch: str | None,
    orig_element: str,
    chg_element: str,
    use_god_element: str,
    change_type: dict,
    line_role: str,
    month_branch: str = "",
    yuan_moving: bool = True,
    chou_heavy: bool = True,
    use_god_moving: bool = False,
    day_branch: str = "",
    chou_moving: bool = False,
    active_branches: list | None = None,
) -> dict:
    """动爻变化对用神的净效应 → {description, score}（正=有利/负=不利）。"""
    score = 0.0
    description_parts = []

    # 基于身份和变化类型打分
    if line_role == "用神":
        # 用神自身动变
        ct = change_type["type"]
        if ct == "回头生":
            score = 1.5
            description_parts.append(_S4["huitou_sheng"])
        elif ct == "回头克":
            score = -2.0
            description_parts.append(_S4["huitou_ke"])
        elif ct == "化进神":
            score = 1.4
            description_parts.append("用神化进，势盛")
        elif ct == "化退神":
            score = -1.0
            description_parts.append("用神化退，势衰")
        elif ct == "化墓":
            score = -1.5
            description_parts.append("用神化墓，困顿")
        elif ct == "化绝":
            # 书据《增删卜易》源L551 逐字「元神休囚动而化绝、化克、化破、化散六也」——同篇把
            # 「无力」限定在休囚；源L541 逐字「元神旺相或临日月或日月动爻生扶者一也」即有力。
            # 用神化绝同理：日月有扶者不作「气断」，仅按动变轻损记。
            _ug_state = element_strength_in_month(
                orig_element, _branch_element(month_branch)) if month_branch else ""
            _day_e = _branch_element(day_branch) if day_branch else ""
            _ug_help = (_ug_state in ("旺", "相")) or (bool(day_branch) and (
                day_branch == orig_branch or (_day_e and SHENG_CYCLE.get(_day_e) == orig_element)))
            if _ug_help:
                score = -0.5
                description_parts.append("用神化绝但得日月生扶，气未断，仅受损")
            else:
                score = -1.5
                description_parts.append("用神化绝，气断")
        elif ct == "反吟":
            score = -0.5
            description_parts.append("用神反吟，反复")
        elif ct == "六合":
            # 六合需看是合起还是合绊
            score = -0.3
            description_parts.append("用神合绊，暂时受阻")
        else:
            score = 0.0
            description_parts.append("用神动变平平")

    elif line_role == "用神同气":
        # 《增删卜易》630 行，旁位变爻只对本位起作用。
        description_parts.append("同气爻发动，变支只作用于本位")
    elif line_role == "原神":
        # 原神（用神的源头）动变
        ct = change_type["type"]
        tomb = yuan_tomb(ct, orig_branch, orig_element, day_branch, active_branches or [], month_branch)
        if ct == "回头生":
            score = 1.5
            description_parts.append("原神动化回头生，源源不断生助用神")
        elif ct == "回头克":
            score = -1.0
            description_parts.append("原神动化回头克，源头受损")
        elif ct == "化进神":
            score = 1.0
            description_parts.append("原神化进，生用有力")
        elif ct == "化退神":
            # 《增删卜易·元神章》两款并读：源L541「元神旺相或临日月或日月动爻生扶」
            # 即能生用（列在「能生五者」之首），L551 第三款作无力的是
            # 「元神**休囚**动化退神」。旧实现把化退一律记 −0.5，
            # 使旺相之元神动化退反被扣分（reg_03 原神辰土旺动即被记 −0.5）。
            _yuan_state = element_strength_in_month(
                orig_element, _branch_element(month_branch)) if month_branch else ""
            if _yuan_state in ("旺", "相"):
                score = 1.0
                description_parts.append(
                    f"原神{orig_element}旺相（{_yuan_state}）虽化退，生用之力不衰"
                    "——《增删》惟休囚化退方为无力")
            else:
                score = -0.5
                description_parts.append("原神休囚化退，生力减弱")
        elif ct == "化绝":
            # 书据《增删卜易》源L551 逐字「元神休囚动而化绝、化克、化破、化散六也。以上元神无力
            # 生用神，无用之元神也」——「化绝」被列在**休囚**条件下（与化退同款限定），
            # 故旺相之原神动化绝不按无力论，口径与上方化退支一致（不另设旺衰）。
            _yuan_state_j = element_strength_in_month(
                orig_element, _branch_element(month_branch)) if month_branch else ""
            # 同篇 L541「元神能生用神者有五：元神旺相或临日月或日月动爻生扶者一也」——
            # 日辰生扶或与原神同支（临日）者，虽月令休囚仍属有力，不作「无用之元神」。
            if yuan_can_generate(ct, orig_branch, orig_element, _yuan_state_j, day_branch):
                score = 1.0
                description_parts.append(
                    f"原神{orig_element}得日月生扶（{_yuan_state_j or '日辰'}）虽化绝，生用之力不衰"
                    "——《增删》惟休囚化绝方为无力")
            else:
                score = -1.0
                description_parts.append("原神休囚化绝，无力生用")
        elif ct == "化墓":
            score = -1.0
            description_parts.append("原神化墓，无力生用")
        elif ct == "六合":
            # 《增删卜易》738 行，动爻与本位变爻相合称化扶。日月合绊另查。
            score = 1.0
            description_parts.append("原神动化相合，得本位化扶")
        elif RETREAT_PAIRS.get(orig_branch) == chg_branch:
            # 二次识别：变化类型未被 _determine_change_type 判为化退神，但进退神表匹配化退
            # 同受 L551「休囚」限定约束，口径与上一支一致（不另设一套旺衰）。
            _yuan_state2 = element_strength_in_month(
                orig_element, _branch_element(month_branch)) if month_branch else ""
            if _yuan_state2 in ("旺", "相"):
                score = 1.0
                description_parts.append(
                    f"原神{orig_element}旺相（{_yuan_state2}），进退神表判化退而不失生用之力")
            else:
                score = -0.5
                description_parts.append("原神休囚化退（进退神判），生力减弱为凶")
        elif tomb == "动墓":
            # 644 批：《增删卜易》源L551 逐字「元神入三墓五也」；三墓含日墓、动墓、化墓。
            score = -0.3
            description_parts.append("原神入动墓（他爻动出墓支），生用无力")
        elif tomb == "日墓":
            # 643 批：《增删卜易》源L551 逐字「元神入三墓五也」→「以上元神无力生用神，
            # 无用之元神也，虽有如无」——动墓与化墓在上方分别识别。
            score = -0.3
            description_parts.append("原神入日墓，受困生用无力")
        elif ct in ("化破", "化散"):
            # 642 批：《增删卜易》源L551 逐字「元神休囚动而化绝、化克、化破、化散六也」
            # →「以上元神无力生用神，无用之元神也，虽有如无」；变爻月破/日散即此档。
            _yst = element_strength_in_month(orig_element, _branch_element(month_branch)) if month_branch else ""
            if yuan_can_generate(ct, orig_branch, orig_element, _yst, day_branch):
                score = 0.5
                description_parts.append("原神旺相化破/化散，生力受损未断")
            else:
                score = -0.3
                description_parts.append("原神化破/化散，无力生用（无用之元神）")
        else:
            # 原神动（不论化什么都有一定助用效果）
            # 原神五行生用神 → 生用有力（《增删易》"原神发动，生用有力"）
            if SHENG_CYCLE.get(orig_element) == use_god_element:
                score = 1.0
                description_parts.append("原神发动，其五行生用神，生用有力")
            else:
                score = 0.3
                description_parts.append("原神动，有生用之心")

    elif line_role == "忌神":
        # 忌神（克用神者）动变
        ct = change_type["type"]
        if ct == "回头生":
            score = -1.5
            description_parts.append("忌神动化回头生，克用更甚")
        elif ct == "回头克":
            score = 1.5
            description_parts.append(_S4["ji_ke_fanzhi"])
        elif ct == "化进神":
            score = -1.0
            description_parts.append("忌神化进，克用有力")
        elif ct == "化退神":
            score = 0.5
            description_parts.append("忌神化退，克力渐消")
        elif ct == "化墓":
            score = 1.0
            description_parts.append(_S4["ji_hua_mu"])
        elif ct == "化绝":
            # 书据《增删卜易》源L553 逐字「忌神虽动，不能克用神者有七…忌神动化绝化破、化克、化散六也」
            # ——同句结论「此忌神者乃无力之忌神也，诸占化凶为吉」。旧实现无此档，落到默认 −0.3
            # （「忌神动，有意克用」），与书义相反。
            score = 1.0
            description_parts.append("忌神动化绝，无力克用，诸占化凶为吉")
        elif ct in ("化破", "化散"):
            # 642 批：《增删卜易》源L553 逐字「忌神动化绝化破、化克、化散六也」——同条判
            # 「此忌神者乃无力之忌神也，诸占化凶为吉」。旺相忌神化破/化散者仅损其力。
            _jst = element_strength_in_month(orig_element, _branch_element(month_branch)) if month_branch else ""
            if _jst in ("旺", "相"):
                score = -0.3
                description_parts.append("忌神旺相化破/化散，克力犹存")
            else:
                score = 0.5
                description_parts.append("忌神化破/化散，无力克用（化凶为吉）")
        elif ct == "六合":
            score = 0.3
            description_parts.append(_S4["ji_he_ban"])
        elif yuan_moving:
            # 书据《增删卜易》源L553 逐字「忌神虽动，不能克用神者有七…忌神与元神同动七也。此忌神者
            # 乃无力之忌神也，诸占化凶为吉」；同篇源L541 逐字「元神能生用神者有五…元神与忌神同动四也」
            # ——同一结构在两面都被判作「生用」，故忌神虽动实反生原神，不作克用论。
            score = 0.3
            description_parts.append("忌神与原神同动，忌神反生原神，无力克用（化凶为吉）")
        elif chou_moving:
            # 书据《增删卜易》源L552 逐字「忌神动而克害用神者有五…忌神与仇神同动五也。以上之忌神者
            # 如斧戟之忌神，诸占大凶」——忌神得仇神同动为最有力量之忌神，故重于单动默认档。
            score = -0.8
            description_parts.append("忌神与仇神同动，如斧戟之忌神，力大克用")
        elif (__import__("os").environ.get("YI_RI_MU", "1") != "0"
              and day_branch and orig_branch and TOMB_MAP.get(orig_element) == orig_branch
              and day_branch == orig_branch):
            # 643 批：《增删卜易》源L553 逐字「忌神入三墓三也」；同书源L952 逐字「三墓即用爻入日墓、入动墓、动而化墓，非古法之世墓、身墓、命墓」
            # 「三墓即用爻入日墓、入动墓、动而化墓」——化墓档早已有，日墓/动墓缺。
            # 本档先落日墓：忌神本支即其五行墓支、且恰值日辰。
            score = 1.0
            description_parts.append("忌神入日墓，受困不能克用")
        elif (month_branch and day_branch and orig_element
              and __import__("os").environ.get("YI_JISHEN_RUIQIU_KE", "1") != "0"):
            # 639 批：《增删卜易》源L553 逐字「忌神虽动，不能克用神者有七：忌神休囚不动，
            # 而动休囚被日、月动爻克者一也」——忌神动而五行休囚、又被日或月克制者，属无力之忌神，
            # 该条收尾逐字「此忌神者乃无力之忌神也，诸占化凶为吉」——旧实现落到默认 −0.3
            # （有意克用），与书义相反。
            _js_state = element_strength_in_month(orig_element, _branch_element(month_branch))
            _me_ke = KE_CYCLE.get(_branch_element(month_branch)) == orig_element
            _de_ke = KE_CYCLE.get(_branch_element(day_branch)) == orig_element
            if _js_state in ("休", "囚", "死") and (_me_ke or _de_ke):
                score = 0.3
                description_parts.append("忌神休囚又被日月克制，无力克用（化凶为吉）")
            else:
                score = -0.3
                description_parts.append("忌神动，有意克用")
        else:
            score = -0.3
            description_parts.append("忌神动，有意克用")

    elif line_role == "仇神":
        # 仇神（克原神者）动变
        ct = change_type["type"]
        if ct == "化进神":
            # 书据《易冒》源L296 逐字「（用神元神欲其进，忌神仇神欲其退。）」——仇神化进即背书义。
            # 旧实现无此档，落到默认 −0.2；进神者其势方张，故记比默认更重。
            score = -0.6
            description_parts.append("仇神化进，其势方张，克原神更甚")
        elif ct == "化退神":
            score = 0.3
            description_parts.append("仇神化退，对原神威胁减少")
        elif ct == "化墓":
            score = 0.5
            description_parts.append("仇神化墓，原神得安")
        elif ct == "回头克":
            score = 1.0
            description_parts.append("仇神化回头克，原神得救")
        elif chou_heavy and not yuan_moving and not use_god_moving:
            # 书据《卜筮正宗》源L1024 逐字「如卦中仇神发动，则原神被伤，用神无根」：仇神发动而原神无救护 → 加重
            score = -1.0
            description_parts.append("仇神发动而原神无救护，原神被伤、用神无根")
        else:
            score = -0.2  # 仇神动总体轻微不利
            description_parts.append("仇神动，间接影响原神")

    elif line_role == "泄用之神":
        # 用神去生动爻＝泄尽己气。《增删卜易》源L1662 逐字：「古法相生须宜他生我，
        # 相克还宜我克他。……如世去生助他爻，泄尽自己之气也。」同一"我生他＝泄"的
        # 定价在本科别处早已存在（《卜筮正宗》源L432「木生火谓之伏去生飞，名为泄气」
        # → step5 伏生飞 -0.3；《易隐》源L224「伏生飞曰泄气」），只有动爻这一态漏了。
        # 泄神自己受制时是否"减泄"——**第三十七批逐条查过 13 种底本，书上没有这一条定式**，
        # 因此不编码（曾按忌神／仇神的形状实现过 -0.3→-0.15 的减半，实测
        # wikisource_holdout 对齐分 66.2→64.5，即有一例被这个无书据的推论推歪，已回退）。
        # 书上只给到别处：《卜筮全书》源L3212 逐字「父动生兄，若见财爻动，则父无用而不能生兄矣」
        # 说的是**元神被克则生助之功废**；《卜筮全书》源L3360 逐字「用逢泄气动摇摇」「最喜元辰相救助，忌神发动切须愁」
        # ——给的解法是元辰救助用神，而不是去废掉泄神；
        # 《易冒》源L1213 逐字「泄气动而元神静，升信杳然」同样把关键放在元神动静上。
        # 三条都指向"泄就是泄"，无一条例外说泄神化退／入墓／回头克就不泄。
        score = -0.3
        description_parts.append(f"用神{use_god_element}生{orig_element}动爻，泄尽自己之气")

    else:
        if chg_branch and chg_element == use_god_element:
            # 动爻化出用神（化用）
            score = 0.5
            description_parts.append("动爻化出用神之气")
        elif chg_branch and SHENG_CYCLE.get(chg_element) == use_god_element:
            score = 0.3
            description_parts.append("动爻变化生用神")
        elif chg_branch and KE_CYCLE.get(chg_element) == use_god_element:
            score = -0.3
            description_parts.append("动爻变化克用神")
        else:
            description_parts.append("此动爻与用神关系疏远")

    return {
        "description": "；".join(description_parts) if description_parts else "影响不明显",
        "score": round(score, 2),
    }


def _check_tan_sheng_wan_ke(
    details: list[dict],
    use_god_element: str,
    palace_element: str,
) -> list[dict]:
    """贪生忘克（《黄金策》）：原神动且生忌神 → 忌神贪生忘克用。"""
    rules = []
    # 寻找原神动的详情
    yuan_shen_moving = [d for d in details if d["line_role"] == "原神"]
    ji_shen_moving = [d for d in details if d["line_role"] == "忌神"]

    for yuan in yuan_shen_moving:
        for ji in ji_shen_moving:
            # 检查原神和忌神是否相生（火生土类）
            yuan_elem = yuan["original_element"]
            ji_elem = ji["original_element"]
            if SHENG_CYCLE.get(yuan_elem) == ji_elem:
                rules.append({
                    "type": "贪生忘克",
                    "reason": f"原神{yuan['name']}生忌神{ji['name']}，忌神贪生忘克用神",
                    "detail_position": ji["position"],
                    "benefit_or_loss": "favorable",
                })
    return rules


def _check_tan_he_wan_sheng_ke(
    details: list[dict],
    yao_lines: list[dict],
    use_god_category: str,
) -> list[dict]:
    """贪合忘生/克：动爻与变爻六合，或动爻与日月合。"""
    rules = []
    for detail in details:
        if detail["change_type"] == "六合" and detail["line_role"] != "原神":
            pos = detail["position"]
            rules.append({
                "type": "贪合忘生克",
                "reason": f"第{pos}爻动而六合，贪合而忘其生克",
                "detail_position": pos,
                "benefit_or_loss": "neutral",  # 有利有弊，视情况
            })
    return rules


# ═══ chain_step4_patterns.py ═══


def _detect_classical_illness_pattern(question: str, step2_data: dict, step3_data: dict,
                                       empty_branches: list, step4_data: dict = None,
                                       hex_result: dict = None) -> dict:
    """古籍疾厄格局（《增删卜易》《卜筮正宗》）：近病逢空/冲/六冲即愈、逢合为凶；久病反之。"""
    result = {"pattern": None, "description": "", "impact_on_verdict": "", "score_adjustment": 0.0}

    q = question or ""
    is_near_illness = any(kw in q for kw in ["近病", "即愈", "何日愈"])
    # 复病／旧病＝旧疾再发，属久病一档而非近病：近病条文只许「近病」，
    # 《增删卜易》源L1198 逐字「久病逢冲莫治」——故「复病」不得套近病条文。
    is_chronic_illness = any(kw in q for kw in ["久病", "沉疴", "久疾", "复病", "病复", "旧病", "宿疾"])
    # 581 批试验并回退：曾把「裸病」（只写「占母病／弟病」而不带「愈／吉凶／死」的问句）
    # 也纳入占病分支，想让「近病逢空／逢冲即愈」覆盖更多古籍病案。实测**净负**：
    #   全开（空＋冲）→ 方向集 77.2→80.4 但卜筮正宗外部集 67.1→63.9，判向不一致由
    #   37 例升到 42 例（书凶引吉 18→25）；
    #   只放空不放冲 → 方向集回 77.2、外部集 67.1→65.5、不一致 41 例。
    # 结论：书证只对「近病」许「逢空逢冲即愈」（《增删卜易》源L17/L19/L21/L23 皆以
    # 「近病者…」起句、「久病逢冲莫治」源L1198 反向），裸病不能默认为近病；故维持
    # 原门控（须句带「愈／吉凶／死」才入占病分支），不接线。逐案证据见 docs/CHANGELOG.md 581 批。
    is_illness_div = (not is_chronic_illness) and any(kw in q for kw in ["病", "疾", "症"]) \
        and ("愈" in q or "吉凶" in q or "死" in q)

    if not (is_near_illness or is_chronic_illness or is_illness_div):
        return result

    # 获取用神信息
    use_god = step2_data.get("selected_use_god") or {}
    use_god_branch = use_god.get("earthly_branch", "")
    if not use_god_branch:
        # fallback: check use_god_yao_lines
        ug_lines = step2_data.get("use_god_yao_lines") or step2_data.get("use_god_positions") or []
        if ug_lines and isinstance(ug_lines, list):
            first = ug_lines[0]
            if isinstance(first, dict):
                use_god_branch = first.get("earthly_branch", "")

    # 化空检测：从 step3 或 step4 的动爻信息中获取
    transform_to_void = False
    void_branch_hit = ""

    # 优先从 step4_data.details 获取动爻化空（标准数据源）
    if not transform_to_void and step4_data:
        s4_details = step4_data.get("details") or step4_data.get("moving_details") or []
        for m in (s4_details if isinstance(s4_details, list) else []):
            if isinstance(m, dict):
                target = (m.get("changed_branch", "") or m.get("target_earthly_branch", "")
                         or m.get("to_branch", "") or m.get("transformed_branch", ""))
                if target and target in empty_branches:
                    transform_to_void = True
                    void_branch_hit = target
                    break

    # fallback: 检查 step3_data 中的 moving_analysis / dong_analysis / moving_details
    if not transform_to_void and step3_data:
        dong_analysis = (step3_data.get("dong_analysis") or step3_data.get("moving_analysis")
                         or step3_data.get("moving_details") or [])
        for m in (dong_analysis if isinstance(dong_analysis, list) else []):
            if isinstance(m, dict):
                target = (m.get("target_earthly_branch", "") or m.get("to_branch", "")
                          or m.get("changed_branch", "") or m.get("transformed_branch", ""))
                if target and target in empty_branches:
                    transform_to_void = True
                    void_branch_hit = target
                    break

    # --- 近病逢合为凶（优先于逢空：合则病气难退，《卜筮正宗》"近病逢合为凶"）---
    # 仅限用神为静爻时——动爻逢合为"合起"（合而发动），不构成合绊；
    # 静爻逢合方为"合绊"（病气难退）。
    use_god_moving = use_god.get("is_moving", False) or any(
        yl.get("is_moving") for yl in
        (step2_data.get("use_god_yao_lines") or step2_data.get("use_god_positions") or [])
        if isinstance(yl, dict) and yl.get("earthly_branch") == use_god_branch
    )
    if (is_near_illness or is_illness_div) and use_god_branch and not use_god_moving:
        dt6 = hex_result.get("divination_time", {}) or {}
        m_b = (dt6.get("month_stem_branch", "") or "")[1:]
        d_b = (dt6.get("day_stem_branch", "") or "")[1:]
        HE6 = {"子": "丑", "丑": "子", "寅": "亥", "亥": "寅", "卯": "戌", "戌": "卯",
               "辰": "酉", "酉": "辰", "巳": "申", "申": "巳", "午": "未", "未": "午"}
        he_bys = []
        if HE6.get(use_god_branch, "") == m_b:
            he_bys.append(f"月建{m_b}")
        if HE6.get(use_god_branch, "") == d_b:
            he_bys.append(f"日辰{d_b}")
        if he_bys:
            # 582 批：**合处逢冲之解**（本条此前只判「合则病气难退」，书里对同一种合另有解格）。
            # 《卜筮正宗》源L3175 逐字「酉金兄弟为用神，日辰合之，近病不宜逄合，幸明日交卯月，
            # 即可即愈，果验，此亦合逄冲也」——用神被日辰合住，但次月建转而冲之，合逢冲而解；
            # 同书源L3308「凡六合卦有日辰相冲．变爻相冲，谓之合处逄冲」（底本此处用「逄」及
            # 全角「．」分隔，照录不改字，见 §二「引文逐字」条）。
            # 故命中「合」之后必须再判一次「冲」：次月建冲用神、或日辰冲用神，
            # 即不作「病气难退」论。次月建按地支顺行一位取（EARTHLY_BRANCHES 内核真值源）。
            # 本格断语一律走 `scripts_labels.json` 的 step4 分节（§一.1：判语字面量不进结构层）。
            _idx = EARTHLY_BRANCHES.index(m_b) if m_b in EARTHLY_BRANCHES else -1
            next_m = EARTHLY_BRANCHES[(_idx + 1) % 12] if _idx >= 0 else ""
            clash_by = []
            if next_m and _BRANCH_CLASH_MAP.get(next_m, "") == use_god_branch:
                clash_by.append(f"次月建{next_m}")
            if _BRANCH_CLASH_MAP.get(d_b, "") == use_god_branch:
                clash_by.append(f"日辰{d_b}")
            if clash_by and _ks_os.environ.get("YI_HE_CHONG", "1") == "1":
                result["pattern"] = _S4["he_chu_feng_chong_pattern"]
                result["description"] = _S4["he_chu_feng_chong_desc"].format(
                    ug=use_god_branch, he="、".join(he_bys), clash="、".join(clash_by))
                result["impact_on_verdict"] = _S4["he_chu_feng_chong_impact"]
                result["score_adjustment"] = 2.0
                return result
            result["pattern"] = "近病逢合为凶"
            result["description"] = f"用神{use_god_branch}为{'、'.join(he_bys)}所合——近病逢合，病气难退（《卜筮正宗》定法）"
            result["impact_on_verdict"] = _S4["he_bing_nantui"]
            result["score_adjustment"] = -5.5
            return result

    # --- 近病逢空即愈 ---
    # 907 实测项：《增删卜易》源L1190 逐字「兄动化进，神灵莫拘，其妻死于辰日，此乃兄动临月建
    # 而化旬空，亦可谓之不进耶？」——**化空的是克用神之支**（兄化辰土克妻财亥水）时，
    # 书仍断凶、不套「逢空即愈」。故化空须分是谁化空：用神自身空照旧判愈；
    # 动爻化空且该支五行克用神 → 不判愈（继续走下面的六冲／旺衰判定）。
    if (is_near_illness or is_illness_div):
        use_void = use_god_branch and use_god_branch in empty_branches
        _void_ke = False
        if transform_to_void and void_branch_hit and _ks_os.environ.get("YI_VOID_KE", "1") != "0":
            _ve = BRANCH_ELEMENTS.get(void_branch_hit, "")
            _ue = use_god.get("element") or BRANCH_ELEMENTS.get(use_god_branch, "")
            _void_ke = bool(_ve) and bool(_ue) and KE_CYCLE.get(_ve) == _ue
        if (use_void or (transform_to_void and not _void_ke)):
            void_desc = f"用神{use_god_branch}旬空" if use_void else f"用神化空（动爻化{void_branch_hit}旬空）"
            result["pattern"] = "近病逢空即愈"
            result["description"] = f"{void_desc}——近病逢空为病气将退，速愈之象（《增删易》定法）"
            result["impact_on_verdict"] = "近病逢空即愈，强调为吉"
            result["score_adjustment"] = 5.0
            return result

    # --- 近病逢六冲即愈（本卦或变卦六冲皆算）---
    # 四条逐字各配各的锚（一锚一引文同行；跨行会让引文配到下一条锚上，实测被自己判过假红）：
    # 《增删卜易》源L17「近病者世值旬空或世动化空，或卦逢六冲及卦变六冲，不须服药，即许安痊」
    # 《增删卜易》源L19「近病者父爻值旬空，父动化空，或卦逢六冲，不药而痊」
    # 《增删卜易》源L21「近病者，兄爻值旬空及动而化空，卦逢六冲，服药即愈」
    # 《增删卜易》源L23「近病者子孙爻值旬空及动而化空，卦逢六冲，卦变六冲，不药而愈」
    # 《增删卜易》源L539「近病逢冲即愈。此卦乃系六冲」
    # ＋「果于丑日起床」。久病不套此条（书上久病另判），故只在近病/占病分支里生效。
    if (is_near_illness or is_illness_div) and hex_result:
        _orig = str(((hex_result.get("original_hexagram") or {}).get("name")) or "")
        _chg = str(((hex_result.get("changed_hexagram") or {}).get("name")) or "")
        _chong = [f"{lab}{nm}" for lab, nm in (("本卦", _orig), ("变卦", _chg))
                  if nm and hexagram_he_chong_kind(nm) == HEXAGRAM_KIND_LIUCHONG]
        if _chong:
            result["pattern"] = "近病逢六冲即愈"
            result["description"] = (f"{'、'.join(_chong)}为六冲卦——近病逢冲即愈，"
                                     f"病气散而不留（《增删卜易》源L17「或卦逢六冲及卦变六冲，不须服药」/L19/L21/L23）")
            result["impact_on_verdict"] = "近病逢六冲即愈，断为吉"
            result["score_adjustment"] = 5.0
            return result

        # 近病运交any void branch → also 逢空象
        yao_lines = step2_data.get("use_god_yao_lines") or step2_data.get("use_god_positions") or []
        if yao_lines:
            for yl in yao_lines:
                if isinstance(yl, dict) and yl.get("earthly_branch", "") in empty_branches:
                    result["pattern"] = "近病逢空即愈"
                    result["description"] = f"用神{yl['earthly_branch']}临旬空——近病逢空即愈"
                    result["impact_on_verdict"] = "近病逢空为速愈象"
                    result["score_adjustment"] = 5.0
                    return result

    # --- 近病逢合为凶 ---
    if (is_near_illness or is_illness_div) and step3_data:
        combine_info = step3_data.get("combine_info") or {}
        if combine_info.get("is_combined"):
            combined_by = combine_info.get("combined_by", [])
            if combined_by:
                result["pattern"] = "近病逢合为凶"
                result["description"] = f"用神逢合（{'、'.join(str(x) for x in combined_by)}），近病逢合，病气难退（《增删易》定法）"
                result["impact_on_verdict"] = "近病逢合为凶之经典格局"
                result["score_adjustment"] = -3.5
                return result

        # Also check: 用神被日月生合为凶
        day_combine = step3_data.get("day_combine", "")
        month_combine = step3_data.get("month_combine", "")
        if day_combine or month_combine:
            combine_source = "]".join(filter(None, [f"日辰{day_combine}" if day_combine else "", f"月建{month_combine}" if month_combine else ""]))
            result["pattern"] = "近病逢合为凶"
            result["description"] = f"用神为{combine_source}所合——近病逢合为凶（《卜筮正宗》定法）"
            result["impact_on_verdict"] = _S4["he_bing_nantui"]
            result["score_adjustment"] = -3.5
            return result

    # --- 久病逢空/冲为凶 ---
    if is_chronic_illness:
        # 《增删卜易》源L1198 逐字「久病逢冲莫治」，与近病「逢冲即愈」正相反，
        # 故六冲卦在久病档判凶，不套近病条文。
        if hex_result:
            _orig2 = str(((hex_result.get("original_hexagram") or {}).get("name")) or "")
            _chg2 = str(((hex_result.get("changed_hexagram") or {}).get("name")) or "")
            _chong2 = [f"{lab}{nm}" for lab, nm in (("本卦", _orig2), ("变卦", _chg2))
                       if nm and hexagram_he_chong_kind(nm) == HEXAGRAM_KIND_LIUCHONG]
            if _chong2:
                result["pattern"] = "久病逢六冲为凶"
                result["description"] = (f"{'、'.join(_chong2)}为六冲卦——久病逢冲莫治"
                                         f"（《增删卜易》源L1198 逐字「久病逢冲莫治」）")
                result["impact_on_verdict"] = "久病逢六冲，病气散而难聚，断为凶"
                result["score_adjustment"] = -4.5
                return result
        if use_god_branch and use_god_branch in empty_branches:
            result["pattern"] = "久病逢空为凶"
            result["description"] = f"久病用神{use_god_branch}逢空，久病逢空为危"
            result["impact_on_verdict"] = _S4["jiu_bing_kong"]
            result["score_adjustment"] = -4.5
            return result

    return result


# 六冲/六合对的无序集合（由内核 CHONG_PAIRS / HE_PAIRS 派生，不另抄一份表）
_CHONG_PAIRS_SET = {frozenset(p) for p in CHONG_PAIRS}
_HE_PAIRS_SET = {frozenset(p) for p in HE_PAIRS}


def _hexagram_he_chong_kind(name: str) -> str:
    """卦名 → 六合/六冲卦种类（转发内核 hexagram_he_chong_kind）。"""
    return hexagram_he_chong_kind(name)


def _detect_hexagram_harmony_clash_pattern(question: str, hex_result: dict, step4_data: dict) -> dict:
    """六合/六冲交互格局（《黄金策》）：冲中逢合可解、合处逢冲则散；本卦定始、变卦定终。"""
    result = {"pattern": None, "description": "", "impact_on_verdict": "", "score_adjustment": 0.0}

    q = question or ""
    hex_name = hex_result.get("original_hexagram", {}).get("name", "")
    if not hex_name:
        return result

    hex_advanced = hex_result.get("advanced_analysis", {}) or {}
    hex_type = hex_advanced.get("hexagram_type", "")

    # 卦体六合/六冲：**只用引擎自己的结构判据**（core `hexagram_he_chong_kind`，按对应位
    # (1,4)(2,5)(3,6) 三对地支皆合/皆冲算，与 advanced_analysis.hexagram_type 同源）。
    # 此处曾并列一份手写卦名白名单，它与同一次 analyze 的 `clash_harmony.hexagram_type`
    # 直接冲突（如 `晋` 被判六冲而结构层判「无明确合冲」，`离` 同时进六合与六冲名单），
    # 会被 report_faithfulness 判为 contradicted——白名单已删，唯一真值源在 core。
    hex_kind = _hexagram_he_chong_kind(hex_name)
    is_he = hex_kind == HEXAGRAM_KIND_LIUHE or "六合" in hex_type
    is_chong = hex_kind == HEXAGRAM_KIND_LIUCHONG or "六冲" in hex_type

    # Empty branches (for checking if world/response is void)
    empty = hex_result.get("empty_branches", [])

    # --- 冲中逢合可解 ---
    if is_chong:
        div_time = hex_result.get("divination_time", {}) or {}
        month_branch = (div_time.get("month_stem_branch", "") or "")[1:]
        day_branch = (div_time.get("day_stem_branch", "") or "")[1:]
        # 世应爻地支（从爻标志取，original_hexagram 无 world_position 字段）
        yao_lines = hex_result.get("original_hexagram", {}).get("yao_lines", [])
        world_branch = ""
        response_branch = ""
        for y in yao_lines:
            if y.get("is_world"):
                world_branch = y.get("earthly_branch", "")
            if y.get("is_response"):
                response_branch = y.get("earthly_branch", "")
        # 六合：由 core.HE_PAIRS 派生的 _HE_MAP（chain_tables），不另抄
        def _he_with(b: str) -> bool:
            partners = _HE_MAP.get(b) or []
            return month_branch in partners or day_branch in partners
        world_he = world_branch and _he_with(world_branch)
        response_he = response_branch and _he_with(response_branch)
        # 动爻化合（化出之爻与月日成合，或化出之爻生合用神）方可解冲
        details = step4_data.get("details", []) if step4_data else []
        def _is_helpful_he(d):
            if "化合" not in d.get("change_type", "") and "六合" not in d.get("change_type", ""):
                return False
            chg_branch = d.get("changed_branch", "")
            # 化出之支与日月成合 → 解冲
            if chg_branch and (month_branch in (_HE_MAP.get(chg_branch) or [])
                               or day_branch in (_HE_MAP.get(chg_branch) or [])):
                return True
            return False
        moving_he = any(_is_helpful_he(d) for d in details)

        if world_he or response_he or moving_he:
            he_target = "世爻" if world_he else ("应爻" if response_he else "动爻")
            result["pattern"] = "冲中逢合可解"
            result["description"] = f"六冲本主散，然月日/动爻合{he_target}（{'世' if world_he else ''}{'应' if response_he else ''}），冲中逢合可解"
            result["impact_on_verdict"] = "冲处逢合可解冲散，转危为安"
            result["score_adjustment"] = 2.5
            return result

        # 六冲无合解 → 事散之象（合伙/婚姻/出行/交易/官讼/谋事类；近病六冲速愈除外）
        SCATTER_KEYWORDS = ["合伙", "合作", "婚姻", "婚", "出行", "外出", "交易", "买卖",
                            "生意", "官讼", "官司", "求财", "谋事", "开店", "签约", "合同"]
        if any(k in q for k in SCATTER_KEYWORDS):
            # 用神旺衰门（第两百八十七批）：《增删卜易》源L780 逐字「冲者散也，凡占
            # 凶事宜于冲散、占吉事而不宜，必兼用神而言，用神旺虽冲不破，用神失陷
            # 凶而又凶」——六冲卦性散害必兼用神旺衰：用神旺相（月令旺相档）虽冲
            # 不破，散害不计；失陷维持旧计。同书源L692 逐字「独余屡试不验，偏不应乎散」、
            # 源L692 逐字「旺相者冲之愈强，休囚无气者，间乎有散，亦百中仅一二也」；
            # 源L844 逐字「予屡试之，旺相者冲之不散，有气者冲之不散」——野鹤对冲散通则的实证收缩。
            _ug3 = (hex_result.get("thinking_chain", {}) or {}).get("step3_strength_analysis", {}) or {}
            _ug_el = str(_ug3.get("use_god_element", "") or "")
            _ug_strength = str(_ug3.get("god_month_strength", "") or "")
            if _ug_el and _ug_strength in ("旺", "相"):
                result["pattern"] = "六冲用神旺不破"
                result["description"] = (f"六冲卦{hex_name}本主散，然用神{_ug_el}临{_ug_strength}"
                                         f"，用神旺虽冲不破，散害不计")
                result["impact_on_verdict"] = "冲者散也必兼用神而言，用神旺虽冲不破"
                result["score_adjustment"] = 0.0
                return result
            result["pattern"] = "六冲主散"
            result["description"] = f"六冲卦主散，{hex_name}卦世应相冲，事难成合"
            result["impact_on_verdict"] = "六冲事散，合伙/婚恋/出行/交易类不利"
            result["score_adjustment"] = -2.0
            return result

    # --- 合处逢冲则散 ---
    if is_he:
        div_time = hex_result.get("divination_time", {}) or {}
        month_branch = (div_time.get("month_stem_branch", "") or "")[1:]
        day_branch = (div_time.get("day_stem_branch", "") or "")[1:]
        world_branch = ""
        response_branch = ""

        yao_lines = hex_result.get("original_hexagram", {}).get("yao_lines", [])
        for y in yao_lines:
            if y.get("is_world"):
                world_branch = y.get("earthly_branch", "")
            if y.get("is_response"):
                response_branch = y.get("earthly_branch", "")

        # Check if world/response is being clashed by month or day（_BRANCH_CLASH_MAP 由 core 派生）
        def _clashed_by(b: str) -> bool:
            partner = _BRANCH_CLASH_MAP.get(b, "")
            return partner and partner in (month_branch, day_branch)
        world_clashed = world_branch and _clashed_by(world_branch)
        response_clashed = response_branch and _clashed_by(response_branch)

        if (world_clashed or response_clashed):
            SCATTER2 = ["婚姻", "婚", "占婚", "合伙", "合作", "出行", "外出", "交易", "买卖",
                        "生意", "官讼", "官司", "求财", "谋事", "开店", "签约", "合同"]
            if any(k in q for k in SCATTER2):
                result["pattern"] = "合处逢冲则散"
                result["description"] = f"六合本利事成，然{'世爻' if world_clashed else '应爻'}逢冲，合处逢冲则散"
                result["impact_on_verdict"] = "婚姻六合不可解冲，先成后散；散事类同"
                result["score_adjustment"] = -2.0
                return result

    # --- 双卦对比：本卦定始、变卦定终 ---
    # 出处改挂（OPT-huangjince_dz-03，2026-10-07）：原挂《黄金策》属误挂——黄金策两源
    # （huangjince_dz.dz.txt／huangjin_ce.wikitext.txt）全 0 命中「冲中逢合」八字。
    # 正源为《卜筮正宗》：
    #   目录 源L32「合处逢冲冲中逢合论第十五    绝处逢生克处逢生论第十六」
    #   目录 源L55「第十一问冲中逢合合处逢冲　计答占验八卦」
    #   正文 源L3102「第十一问：	冲中逄合，合处逄冲，何以断其吉凶？」
    #   正文 源L3103「答曰：合者聚也，冲者散也．冲中逄合先散后聚，先失后得，先淡后浓．」
    #   正文 源L3104「合处逄冲，反是．」（「逄」为「逢」异体，逐字照录不改字）
    # 引擎八字「合处逢冲事已散／冲中逢合事迟成」是正文之义约；方向与正文一致
    # （冲中逢合＝先散后聚＝终局有成；合处逢冲反之＝终局散），判定值 ±1.5 零变更。
    changed_name = (hex_result.get("changed_hexagram") or {}).get("name") or ""
    if changed_name and changed_name != hex_name:
        # 同一口径（对应位三对地支）分别判本卦与变卦，两个 kind 才可比
        orig_kind = _hexagram_he_chong_kind(hex_name)
        chg_kind = _hexagram_he_chong_kind(changed_name)
        orig_he, orig_chong = orig_kind == "六合卦", orig_kind == "六冲卦"
        chg_he, chg_chong = chg_kind == "六合卦", chg_kind == "六冲卦"
        if orig_he and chg_chong:
            result["pattern"] = "合处逢冲事已散"
            result["description"] = (
                f"本卦{hex_name}六合（始合），变卦{changed_name}六冲（终冲）——"
                f"合处逢冲，事已散（《卜筮正宗》冲中逢合合处逢冲论第十五）"
            )
            result["impact_on_verdict"] = "先合后散：开头顺、终局散，先成后败之象"
            result["score_adjustment"] = -1.5
            return result
        if orig_chong and chg_he:
            result["pattern"] = "冲中逢合事迟成"
            result["description"] = (
                f"本卦{hex_name}六冲（始散），变卦{changed_name}六合（终合）——"
                f"冲中逢合，事迟成（《卜筮正宗》冲中逢合合处逢冲论第十五）"
            )
            result["impact_on_verdict"] = "先散后合：开头受阻、终局有成，成之迟而非不成"
            result["score_adjustment"] = 1.5
            return result

    return result


def _detect_special_pattern(step3_data: dict, step2_data: dict, step4_data: dict, hex_result: dict) -> dict:
    """特殊格局识别：从格/专旺格/两神成象/化格（旺衰逆转时触发）。"""
    # --- 优先检查古籍经典格局（这些格局优先于从格等高级格局） ---
    question = hex_result.get("question", "")
    empty_branches = hex_result.get("empty_branches", [])

    # 疾厄格局（近病逢空/逢合/逢冲）— 传入 step4_data 以增强动爻化空检测
    illness_pattern = _detect_classical_illness_pattern(question, step2_data, step3_data, empty_branches, step4_data=step4_data, hex_result=hex_result)
    if illness_pattern["pattern"]:
        return illness_pattern

    # 六合/六冲交互格局（冲中逢合/合处逢冲）
    harmony_clash_pattern = _detect_hexagram_harmony_clash_pattern(question, hex_result, step4_data)
    if harmony_clash_pattern["pattern"]:
        # 六冲主散 + 合伙类问题 + 用神旺 → 追加减分（用神虽旺但合伙难持久）
        if (harmony_clash_pattern.get("pattern") == "六冲主散"
                and ("合伙" in question)):
            try:
                ug_score_s5 = float(step3_data.get("effective_score", 2.5))
            except (TypeError, ValueError):
                ug_score_s5 = 2.5
            if ug_score_s5 >= 3.5:
                harmony_clash_pattern["score_adjustment"] -= 0.5
                harmony_clash_pattern["description"] += "（用神虽旺，合伙六冲终难持久）"
                harmony_clash_pattern["impact_on_verdict"] = (
                    (harmony_clash_pattern.get("impact_on_verdict") or "")
                    + "——用神虽旺而合伙难持久，额外减分"
                )
        return harmony_clash_pattern

    use_god_score = step3_data.get("effective_score", 2.5)
    hex_info = hex_result.get("original_hexagram", {})
    yao_lines = hex_info.get("yao_lines", [])
    try:
        use_god_score = float(use_god_score)
    except (TypeError, ValueError):
        use_god_score = 2.5

    # ── Count elements in hexagram ──
    elem_counts: dict[str, int] = {}
    for yao in yao_lines:
        elem = yao.get("element", "")
        if not elem:
            branch = yao.get("earthly_branch", "")
            elem = _branch_element(branch)
        if elem:
            elem_counts[elem] = elem_counts.get(elem, 0) + 1

    # ── Check 1: 从格 (Following Pattern) ──
    # Condition: 用神极弱(<-1.0), 原神无援(<1.5), 忌神极旺(>3.5) or absent,
    #            all moving lines trend toward 忌神, NO 冲中逢合救应
    # 从格为极端罕见格局，必须严格判定，避免误判正常弱卦
    if use_god_score < -1.0:
        yuan_shen = step2_data.get("yuan_shen", {}) or {}
        ji_shen = step2_data.get("ji_shen", {}) or {}
        yuan_positions = yuan_shen.get("positions", []) or []
        ji_positions = ji_shen.get("positions", []) or []

        # 原神评估：无位置或位置少则视为无援
        yuan_shen_weak = len(yuan_positions) == 0
        if not yuan_shen_weak and yuan_positions:
            yuan_moving = [p for p in yuan_positions if p.get("is_moving")]
            yuan_shen_weak = len(yuan_moving) == 0 and len(yuan_positions) <= 1

        # 忌神评估：有多个位置视为极旺
        ji_shen_strong = len(ji_positions) >= 2

        # 若有"冲中逢合"、"化合"等明显救应模式，不从格
        step4_details = step4_data.get("details", []) if step4_data else []
        has_rescue = False
        for m in step4_details:
            ct = m.get("change_type", "")
            if ct in ("化合", "六合", "三合", "化进神"):
                has_rescue = True
                break
        if has_rescue:
            pass  # skip 从格
        elif ji_shen_strong and yuan_shen_weak:
            return {
                "pattern": "从格",
                "description": f"用神极弱（{use_god_score:.2f}）原神无援，忌神独旺（{len(ji_positions)}位），顺势从之",
                "impact_on_verdict": "反转标准判断——本应判凶反为吉，用神弃命从强",
                "rule_applied": "《增删易》'弱极反旺，从格为用'",
                "score_adjustment": 3.0,
            }

    # ── Check 1b: 原神绝位·用神失源 (绝处逢生反断为凶) ──
    # 条件：用神偏弱(score<2.0) + 原神不现或极弱(无实际爻位) + 无动变救援 → 大凶
    # 区别于从格：不反转方向(不加分)，而是强化凶断(减分)
    # 《增删易》"绝处逢生反断为凶"：原神无援→用神气绝→断凶不疑
    if use_god_score < 2.0:
        yuan_shen2 = step2_data.get("yuan_shen", {}) or {}
        yuan_positions2 = yuan_shen2.get("positions", []) or []
        yuan_fucang2 = yuan_shen2.get("fu_cang", None)
        # 原神不现：完全无位置，或仅有伏藏(飞神下的隐藏原神)
        _yuan_absent = len(yuan_positions2) == 0
        # 无动变内生救援(step4无正面力量)
        step4_details2 = step4_data.get("details", []) if step4_data else []
        _has_positive_change = any(
            isinstance(m, dict) and m.get("effect_score", 0) > 0.3
            for m in step4_details2
        )
        net_effect2 = step4_data.get("net_effect", 0) if step4_data else 0
        # 触发条件：原神完全不现 + 用神偏弱 + 无动变正面效应 + net_effect不显著正
        if _yuan_absent and not _has_positive_change and (isinstance(net_effect2, (int, float)) and net_effect2 <= 0.1):
            return {
                "pattern": "原神绝位·用神失源",
                "description": f"用神弱（{use_god_score:.2f}" + _S4["frag_yuan_shen"],
                "impact_on_verdict": _S4["yuan_shen_jue"],
                "rule_applied": "《增删易》'原神无援，用神气绝，断凶不疑'",
                "score_adjustment": -2.0,
            }

    # ── Check 2: 专旺格 (Dominant Element Pattern) ──
    # Condition: one element >= 4 of 6 yao, score >= 4.0
    if elem_counts:
        max_elem = max(elem_counts, key=elem_counts.get)
        max_count = elem_counts[max_elem]
        if max_count >= 4:
            return {
                "pattern": "专旺格",
                "description": f"{max_elem}气独旺（{max_count}/6爻）",
                "impact_on_verdict": _S4["zhuan_wang"],
                "rule_applied": "《卜筮正宗》'专旺喜泄不喜克'",
                "score_adjustment": 0.0,  # 不直接加分，而是降低忌神惩罚
            }

    # ── Check 3: 两神成象格 (Two Element Coexistence) ──
    # Condition: exactly 2 elements, each ~3 yao, no major 相克 in moving lines
    if len(elem_counts) == 2:
        elems = list(elem_counts.keys())
        if abs(elem_counts[elems[0]] - elem_counts[elems[1]]) <= 1:
            has_major_attack = False
            for m in moving_analysis:
                ct = m.get("change_type", "")
                if ct in ("回头克", "化墓", "化绝"):
                    has_major_attack = True
                    break
            if not has_major_attack:
                return {
                    "pattern": "两神成象",
                    "description": f"{elems[0]}（{elem_counts[elems[0]]}）与{elems[1]}（{elem_counts[elems[1]]}）各据一方，势均力敌",
                    "impact_on_verdict": "视用神所在方之旺衰定吉凶——用神方旺则吉",
                    "rule_applied": "《增删易》'两象平衡以用神方取'",
                    "score_adjustment": 0.0,
                }

    # ── Check 3b: 三会方局（优先于三合；《三命通会》寅卯辰会东方木、巳午未会南方火、
    #    申酉戌会西方金、亥子丑会北方水）──
    # 一季三支之气全，力大于三合（三合是隔三之支：长生-帝旺-墓）。判据只认"三支俱现
    # 于本卦"（含日辰/月建补一字）；三会成立时不再按三合破局论——三会不是三合，
    # 拿三合的破局条件去套三会属误判（本函数在化格之前先认三会，即为此）。
    # 分类只给象（用神会入／会成他气），寒暖燥湿为通行取象，不作为本条加减依据。
    _bl = hexagram_branches(hex_info.get("name", "")) or []
    _dt = hex_result.get("divination_time", {}) or {}
    _m_br = (_dt.get("month_stem_branch", "") or "")[1:]
    _d_br = (_dt.get("day_stem_branch", "") or "")[1:]
    for _hui_elem, _hui_branches in SAN_HUI_GROUPS.items():
        _missing = [b for b in _hui_branches if b not in _bl]
        if len(_missing) == 1 and _missing[0] in (_m_br, _d_br):
            _via = "月建" if _missing[0] == _m_br else "日辰"
        elif not _missing:
            _via = "本卦三支俱现"
        else:
            continue
        _hui_desc = f"{''.join(_hui_branches)}会{_hui_elem}方局（{_via}）"
        if use_god_score >= 3.5:
            return {
                "pattern": "三会局",
                "description": f"{_hui_desc}{PATTERN_NOTES_EXTRA['sanhui_use_strong']}",
                "impact_on_verdict": "三会力大于三合，用神旺则局助其势，事有可成之基",
                "rule_applied": "《三命通会》三会方局：寅卯辰会木、巳午未会火、申酉戌会金、亥子丑会水",
                "score_adjustment": 0.5,
            }
        if use_god_score <= 1.5:
            return {
                "pattern": "三会局",
                # 断语尾巴的唯一真值_source 在 pattern_notes_extra，此处只做拼装
                "description": f"{_hui_desc}{PATTERN_NOTES_EXTRA['sanhui_use_weak']}",
                "impact_on_verdict": _S4["ju_qi_wu_yuan"],
                "rule_applied": "《三命通会》三会方局；用神衰则不受局助",
                "score_adjustment": -0.5,
            }
        return {
            "pattern": "三会局",
            "description": f"{_hui_desc}，用神中和，随局而尚未定",
            "impact_on_verdict": "三会成局而不偏枯，成事之机在用神得力之时",
            "rule_applied": "《三命通会》三会方局",
            "score_adjustment": 0.0,
        }

    # ── Check 4: 化格 (Transformation Pattern) ──
    # Condition: 用神本身的动爻参与三合化才算真正化格
    # 化格是极端罕见格局，普通三合但不涉及用神动爻时不触发
    advanced = hex_result.get("advanced_analysis", {})
    if advanced and isinstance(advanced, dict):
        tc_data = advanced.get("triple_combo", {})
        if isinstance(tc_data, dict) and tc_data.get("has_triple_combo"):
            use_god_elem = step2_data.get("use_god_element", "土")
            # 获取用神动爻位置列表（用神发动才算化）
            use_god_moving_positions = set()
            for d in (step4_data.get("details") or step4_data.get("moving_details") or []):
                if isinstance(d, dict):
                    d_pos = d.get("position") or d.get("from_position") or 0
                    d_rel = d.get("change_type", "")
                    if d_pos and d_rel and "化合" not in d_rel and "六合" not in d_rel:
                        # 检查这条动爻是否是用神
                        d_orig_branch = d.get("original_branch", d.get("from_branch", ""))
                        if d_orig_branch:
                            d_orig_elem = _branch_element(d_orig_branch)
                            if d_orig_elem == use_god_elem:
                                use_god_moving_positions.add(d_pos)
            details = tc_data.get("details", []) or []
            for combo in details:
                target_elem = combo.get("element", "")
                positions = combo.get("positions", []) or []
                if target_elem and target_elem != use_god_elem:
                    # 严格条件: 用神动爻本身在三合中，且化出非用神元素
                    involved = use_god_moving_positions & set(positions or [])
                    if involved:
                        return {
                            "pattern": "化格",
                            "description": f"三合化{target_elem}，用神动爻{involved}随局而化",
                            "impact_on_verdict": f"用神随三合化{target_elem}，+0.5",
                            "rule_applied": "三合化气，用神发动随局而变",
                            "score_adjustment": +0.5,
                        }

    # ── No special pattern ──
    return {
        "pattern": None,
        "description": "无特殊格局，按常规断法",
        "impact_on_verdict": "无调整",
        "rule_applied": "常规旺衰断法",
        "score_adjustment": 0.0,
    }


def _forms_hexagram_harmony(branch1: str, branch2: str) -> bool:
    """Check if two branches form 六合."""
    if not branch1 or not branch2:
        return False
    key = f"{branch1}{branch2}"
    return key in _HEXAGRAM_HARMONY_SET


def _check_greedy_harmony(
    yao_lines: list[dict],
    moving_lines: list[dict],
    day_branch: str,
    month_branch: str,
    use_god_category: str,
    yuan_shen_element: str,
    ji_shen_element: str,
    palace_element: str,
    *, selected: dict | None = None,
) -> tuple[float, list[dict]]:
    """贪合忘生克（《增删卜易》）：六合 → 原神忘生/忌神忘克。"""
    if not moving_lines:
        return 0.0, []

    issues = []
    score_adjustment = 0.0
    yuan_shen_relation_name = _element_to_relation(yuan_shen_element, palace_element) if yuan_shen_element else ""
    ji_shen_relation_name = _element_to_relation(ji_shen_element, palace_element) if ji_shen_element else ""

    for yao in moving_lines:
        pos = yao.get("position", 0)
        orig_branch = yao.get("earthly_branch", "") or yao.get("branch", "")
        orig_relation = yao.get("six_relation", "")
        orig_element = _branch_element(orig_branch) if orig_branch else ""
        changed_branch = yao.get("changed_branch", "")

        # 《增删卜易》630、738、1480 行：变爻遇合只记其本位关系，
        # 不能套用本动爻贪合忘生克的分值。暗动也没有本位变爻。
        for when, branch in (("日辰", day_branch), ("月建", month_branch)):
            if not branch:
                continue
            if (yao.get("is_moving") and changed_branch and changed_branch != orig_branch
                    and _forms_hexagram_harmony(changed_branch, branch)):
                issues.append({
                    "type": "变爻逢合", "position": pos, "name": _pos_to_name(pos),
                    "relation": get_relation_from_element(_branch_element(changed_branch), palace_element),
                    "branch": changed_branch, "harmony_with": when + branch,
                    "effect": f"{_pos_to_name(pos)}变支{changed_branch}与{when}{branch}合",
                    "benefit_or_loss": "neutral", "score_effect": 0.0,
                })
            if not _forms_hexagram_harmony(orig_branch, branch):
                continue
            daily = when == "日辰"
            if orig_relation == yuan_shen_relation_name or orig_element == yuan_shen_element:
                kind, polarity = "原神贪合忘生", "unfavorable"
                score = -0.3 if daily else -0.2
                effect = "原神贪合，暂不能生用神（减力）" if daily else "原神与月合绊，暂不能生用神"
            elif orig_relation == ji_shen_relation_name or orig_element == ji_shen_element:
                kind, polarity = "忌神贪合忘克", "favorable"
                score = 0.2 if daily else 0.15
                effect = _S4["tan_he" if daily else "yue_he_ban"]
            elif daily and (_is_selected_line(yao, selected) if selected else orig_relation == use_god_category):
                kind, polarity = "用神被合", "neutral"
                score, effect = -0.2, "用神被合绊，暂受阻滞"
            else:
                kind, polarity = "合绊", "neutral"
                score, effect = 0.0, f"{orig_relation}{_pos_to_name(pos)}与{when[0]}合绊"
            issues.append({
                "type": kind, "position": pos, "name": _pos_to_name(pos),
                "relation": orig_relation, "branch": orig_branch, "harmony_with": when + branch,
                "effect": effect, "benefit_or_loss": polarity, "score_effect": score,
            })
            score_adjustment += score

    return round(score_adjustment, 2), issues


__all__ = [
    "step4_analyze_changes",
    "_user_reason",
    "_compose_change_summary",
    "_classify_line_role",
    "net_effect_band",
    "net_effect_sign",
    "_determine_change_type",
    "_analyze_effect_on_use_god",
    "_check_tan_sheng_wan_ke",
    "_check_tan_he_wan_sheng_ke",
    "_detect_classical_illness_pattern",
    "_detect_hexagram_harmony_clash_pattern",
    "_detect_special_pattern",
    "_forms_hexagram_harmony",
    "_check_greedy_harmony",
]
