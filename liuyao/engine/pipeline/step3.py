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
_S3 = _labels.load("step3")


from yishu_core.symbols import BRANCH_ELEMENTS, KE_CYCLE, SHENG_CYCLE  # noqa: E402  象数基元唯一真值源


from chain_tables import _BRANCH_CLASHES


from util import (  # noqa: E402  311批拆分：纯工具归 util（CONTRACT §六-6）
    _branch_element,
    _combined_strength as _combined_strength_for_hm,
    _evaluate_fu_cang_strength,
    _is_chong,
    hidden_births_use,
    month_break_support,
    moving_births_use,
    _pos_to_name,
    _twelve_growth_at_day,
    element_strength_in_month,
    get_twelve_growth_stage,
    safe_get,
    strength_to_score,
)
from chain_verdicts import STRENGTH_SUMMARY_SAY, VOID_KIND_LABELS  # noqa: E402  断语表装载

# ─── 全局变量 ───
_USE_GOD_RULES: list[dict] | None = None

from step2 import _element_to_relation  # 跨文件引用

# ═══ chain_step3.py ═══


def step3_analyze_strength(r: dict) -> dict:
    """Step 3 断旺：旺相休囚死 + 日辰修正（生+1/克-1/同+0.5）+ 旬空/月破/暗动。"""
    # 获取分析上下文
    step1_data = safe_get(r, "_step1_data", default={})
    step2_data = safe_get(r, "_step2_data", default={})
    hex_info = safe_get(r, "original_hexagram", default={})
    yao_lines = safe_get(hex_info, "yao_lines", default=[])
    palace_element = safe_get(hex_info, "palace_element", default="")

    # 获取日月建
    div_time = safe_get(r, "divination_time", default={})
    month_stem_branch = safe_get(div_time, "month_stem_branch", default="")
    day_stem_branch = safe_get(div_time, "day_stem_branch", default="")
    month_branch = month_stem_branch[1:] if len(month_stem_branch) >= 2 else ""
    day_branch = day_stem_branch[1:] if len(day_stem_branch) >= 2 else ""
    month_element = _branch_element(month_branch)
    day_element = _branch_element(day_branch)

    # 获取旬空
    empty = safe_get(r, "empty_branches", default=[])

    # 获取用神信息
    # 从 step2 获取，如果没有则临时计算（self-contained）
    selected_use_god = safe_get(step2_data, "selected_use_god", default=None)
    use_god_category = safe_get(step2_data, "use_god_category", default="世爻")
    use_god_element = safe_get(step2_data, "use_god_element", default="")

    # 如果没有step2数据，临时获取用神
    if not selected_use_god:
        if use_god_category == "世爻":
            for yao in yao_lines:
                if yao.get("is_world"):
                    selected_use_god = {
                        "position": yao.get("position"),
                        "name": _pos_to_name(yao.get("position", 0)),
                        "earthly_branch": yao.get("earthly_branch", ""),
                        "element": _branch_element(yao.get("earthly_branch", "")),
                        "is_moving": yao.get("is_moving", False),
                        "is_empty": yao.get("earthly_branch", "") in empty,
                        "is_month_break": yao.get("is_month_break", False),
                    }
                    use_god_element = _branch_element(yao.get("earthly_branch", ""))
                    break

    # 伏藏用神走独立评估分支（旺衰以伏神飞伏关系为主）
    handled, fu_result = resolve_fu_cang_result(
        selected_use_god, step2_data, use_god_category,
        month_branch, day_branch, empty, month_element, day_element,
        can_emerge=_real_hidden_can_emerge(r, use_god_category),
    )
    if handled:
        # 伏神先过引出条件，再辨临日是否另受动克。飞伏计分仍由本段独立计算。
        if (fu_result.get("month_break_recoverable") and selected_use_god
                and selected_use_god.get("is_at_day") and month_break_support(
                    selected_use_god, day_branch, day_element, fu_result["use_god_element"],
                    yao_lines, month_branch=month_branch) == "on_day"):
            fu_result["month_break_modifier"] = 1.0
            fu_result["month_break_modifier_reason"] = "伏神有引出条件，月冲临日，按不破论"
        fu_result["moving_births_use"] = moving_births_use(
            yao_lines, fu_result.get("use_god_element", ""), month_branch, day_branch)
        fu_result["hidden_births_use"] = hidden_births_use(
            yao_lines, fu_result.get("use_god_element", ""), month_branch, day_branch)
        return fu_result

    # ---------- 3.1: 用神月建旺衰 ----------
    god_month_strength = element_strength_in_month(use_god_element, month_element)
    god_month_score = strength_to_score(god_month_strength)

    # ---------- 3.2: 用神日辰旺衰 ----------
    god_day_strength = element_strength_in_month(use_god_element, day_element)
    god_day_score = strength_to_score(god_day_strength)

    # ---------- 3.3: 日辰修正 ----------
    day_modifier, day_modifier_reason = compute_day_modifier(
        day_element, use_god_element, day_branch,
        (selected_use_god or {}).get("earthly_branch") if isinstance(selected_use_god, dict)
        else str(selected_use_god or ""), yao_lines)

    # ---------- 3.4: 旬空修正 ----------
    effective_source = moving_births_use(yao_lines, use_god_element, month_branch, day_branch)
    hidden_source = hidden_births_use(yao_lines, use_god_element, month_branch, day_branch)
    em = compute_empty_modifier(
        selected_use_god, use_god_element, month_element, day_element,
        day_branch, yao_lines, god_month_score,
        effective_source=effective_source or hidden_source,
        question_class=(step2_data or {}).get("question_class", "")
        if isinstance(step2_data, dict) else "",
    )
    is_empty = em["is_empty"]
    empty_modifier = em["empty_modifier"]
    empty_modifier_reason = em["empty_modifier_reason"]
    chu_xun_bonus = em["chu_xun_bonus"]
    chu_xun_reason = em["chu_xun_reason"]
    is_true_void = em["is_true_void"]
    is_false_void = em["is_false_void"]
    void_kind = em["void_kind"]

    # ---------- 3.5: 月破修正 ----------
    mb = compute_month_break_modifier(
        selected_use_god, day_branch, day_element, use_god_element,
        yao_lines=yao_lines, month_branch=month_branch,
    )
    is_month_break = mb["is_month_break"]
    month_break_modifier = mb["month_break_modifier"]
    month_break_modifier_reason = mb["month_break_modifier_reason"]

    # ---------- 3.6: 暗动修正 ----------
    ad = compute_an_dong(selected_use_god, day_branch, god_month_score)
    is_an_dong = ad["is_an_dong"]
    an_dong_modifier = ad["an_dong_modifier"]
    an_dong_modifier_reason = ad["an_dong_modifier_reason"]

    # ---------- 3.7: 十二长生修正 + 3.7b: 绝处逢生 / 绝地无援 ----------
    use_god_branch = selected_use_god.get("earthly_branch", "")
    tg = compute_twelve_growth(use_god_element, day_branch, step2_data,
                               effective_source=effective_source or hidden_source)
    twelve_growth = tg["twelve_growth"]
    twelve_growth_modifier = tg["twelve_growth_modifier"]
    twelve_growth_reason = tg["twelve_growth_reason"]
    desperate_relief_from_stage_modifier = tg["desperate_relief_from_stage_modifier"]
    desperate_relief_from_stage_reason = tg["desperate_relief_from_stage_reason"]

    # ---------- 3.8: 综合评分 ----------
    # 月日轻重：书上给的是**次序与分工**，不是比例。
    #   《易冒》源L688「月建以旺相休囚死之法为主」——旺衰定性归月令；
    #   《易冒》源L688「日将以长生十二法参之」——日辰另以十二运参，本层单列
    #     twelve_growth_modifier，不混进基础分；
    #   《卜筮全书》源L8895「月建为甚，日辰次之，出现则不可当也」（《黄金策》源L3217 同句）；
    #   《增删卜易》源L1537「用爻休囚又被月建日辰制服，纵遇生扶，亦不济事也」——
    #     月日**双制**才判无救，这一条已在旬空层实现（month_weak 且日克且无一生扶 → 真空）。
    # 下面的 0.6／0.4 **是本仓的工程口径，不是书上的数**：书里唯一见过的比例是
    #   《易冒》源L377「若月将为忌克用，则夺其权十分之二」，但它说的是"月将为忌"时的夺权量，
    #   与"月日两路各占几分"不是同一命题，拿来当 0.6/0.4 的出处就是假托书据。
    # 因此 0.6/0.4 只满足"月建为甚、日辰次之"的次序，其具体数值未经书目定值；
    #   受此影响而旺衰断言悬置的例见 tests/regression_test.py 的 reg_16/reg_17。
    base_score = god_month_score * 0.6 + god_day_score * 0.4
    # 加上日辰修正
    adjusted_score = base_score + day_modifier
    # 应用旬空/月破/暗动修正
    effective_score = adjusted_score * empty_modifier * month_break_modifier
    if chu_xun_bonus != 0.0:
        effective_score += chu_xun_bonus
    # 暗动乘数仅对真暗动（is_an_dong=True）生效。日破（休囚静爻受日冲，
    # is_an_dong=False）只保留结构标记与说明，**现行不扣分**：日破是否扣分、扣多少
    # 均无逐字书证，属引擎口径待裁（见 docs/CHANGELOG.md 2026-11-25 条）。
    # 日破定义见《增删卜易》L692/L833、《断易天机》2836；方案①同轨月破扣分的实验数据
    # 留档 scratch/audit-liuyao-rules-2026-11-25/，不进运行口径。
    if is_an_dong:
        effective_score *= an_dong_modifier
    # 加上十二长生修正
    effective_score += twelve_growth_modifier

    # ---------- 3.8b: 绝处逢生修正（来自 advanced_analysis 和步骤 3.7b 绝地检测）----------
    # 两条路径同判用神日绝。死地只在十二长生常规修正中处理。
    #   《增删卜易》源L1706「大凡世与用神或绝于日或化绝，若得日月动爻生者，谓之绝处逢生」；
    #   《卜筮全书·二、绝处逢生》「用爻属木，木见申则绝…若得水爻发动来相生」。
    # 旧实现把 3.7b 的 stage 修正**先加进 effective_score**，再用 advanced 的
    # score_modifier **覆盖报告变量并再加一次** ⇒ 同一现象被计价两次（且报告值与
    # 实扣分值不一致：变量只留后者）。第两百六十四批改为**只应用一次**：
    # 以 advanced_analysis 为准（它带原神是否发动/旬空/月破的书证判据，粒度更细），
    # 仅在 advanced 未判定（step1 前调用、_step2_data 缺失等）时退回 3.7b 的 stage 档。
    desperate_relief_modifier = 0.0
    desperate_relief_info = None
    advanced = r.get("advanced_analysis") if isinstance(r, dict) else None
    _dr_adv_fired = False
    if isinstance(advanced, dict):
        dr = advanced.get("desperate_relief")
        if isinstance(dr, dict) and dr.get("has_desperate_relief"):
            desperate_relief_modifier = dr.get("score_modifier", 0.0)
            desperate_relief_info = dr
            _dr_adv_fired = True
    if not _dr_adv_fired and desperate_relief_from_stage_modifier != 0.0:
        desperate_relief_modifier = desperate_relief_from_stage_modifier
    if desperate_relief_modifier != 0.0:
        effective_score += desperate_relief_modifier

    # ---------- 3.8c: 随官入墓标记（随官入墓信息，主修正已在 step5 应用）----------
    officer_tomb_ref = None
    if isinstance(advanced, dict):
        ot = advanced.get("officer_tomb")
        if isinstance(ot, dict) and ot.get("has_officer_tomb"):
            officer_tomb_ref = {
                "severity": ot.get("severity", "none"),
                "scenarios": ot.get("scenarios", []),
                "description": ot.get("description", ""),
            }

    # 分数上下限
    effective_score = max(0.5, min(5.0, effective_score))

    # 3.9 定档所用分（本体分：日辰/旬空/月破/暗动乘数/出旬/十二长生/绝处逢生已入，
    # 暗动（卦内静爻受日冲）与三刑两条加成/减分在定档之后才落终分）。
    # B2（本批）：档位与终分不同源是**引擎口径**——档位按此本体分定，终分含后续加成；
    # 两个字段一并落盘显式化，不再混作一个数，属口径显式化，未改档位与终分取值。
    strength_score_before_mod = effective_score

    # ---------- 3.9: 旺衰定性 ----------
    # 古典规则：用神五行在月建处于"相"位(生月令者)时，即使合分因暗动/刑等被压低，旺衰定性仍应不低于"旺"
    #
    # 与《易冒》用神十八法的关系（OPT-yimao_dz-01，2026-10-07 补注记）：
    #   本段六档（极旺/旺/中和/偏弱/弱/极弱）是**连续合分 0.5-5.0 的强度分档**；
    #   书源 L698「盖十有八法焉」是**吉凶结构分类**（全吉八象／半吉三象／凶陷七象），
    #   两套不是同一维度：十八法判「有无玷/有无泄/有无救」，六档判「多旺多弱」。
    #   逐法映射与缺口登记见 liuyao/data/rules/legacy/rule_registry.json
    #   的 liuyao.yimao_shibafafa 条目。**本段分档阈值与判定值零变更。**
    _month_str_for_level = element_strength_in_month(use_god_element, month_element) if use_god_element and month_element else ""
    _xiang_bump = (_month_str_for_level == "相" and effective_score >= 2.5)
    if effective_score >= 4.5:
        strength_level = "极旺"
    elif effective_score >= 3.5:
        strength_level = "旺"
    elif effective_score >= 2.5:
        # "相"位之爻合分在[2.5, 3.5)区间时，定性上调为"旺"而非"中和"
        strength_level = "旺" if _xiang_bump else "中和"
    elif effective_score >= 1.5:
        strength_level = "偏弱"
    elif effective_score >= 0.8:
        strength_level = "弱"
    else:
        strength_level = "极弱"

    # ---------- 3.10b: 暗动检测（全卦静爻） ----------
    yuan_shen_elem = safe_get(step2_data, "yuan_shen", "element", default="")
    ji_shen_elem = safe_get(step2_data, "ji_shen", "element", default="")
    yuan_shen_relation = _element_to_relation(yuan_shen_elem, palace_element) if yuan_shen_elem else ""
    ji_shen_relation = _element_to_relation(ji_shen_elem, palace_element) if ji_shen_elem else ""

    hidden_movement = _detect_hidden_movement(
        day_branch, yao_lines, month_element, day_element
    )
    hidden_movement_modifier = 0.0
    hidden_movement_reason = ""
    if hidden_movement:
        for hm in hidden_movement:
            hm_relation = hm.get("relation", "")
            hm_pos = hm.get("position")
            hm_name = hm.get("name", "")
            hm_branch = hm.get("branch", "")
            hm_weight = hm.get("weight", 0.5)
            if hm_pos == selected_use_god.get("position"):
                hidden_movement_modifier += 0.3 * hm_weight / 0.7
                hidden_movement_reason += f"用神{hm_name}暗动（{hm_branch}受{day_branch}冲），有动意；"
            elif yuan_shen_relation and hm_relation == yuan_shen_relation and hidden_source:
                hidden_movement_modifier += 0.4 * hm_weight / 0.7
                hidden_movement_reason += f"原神{hm_name}暗动（{hm_branch}受{day_branch}冲），暗中生助用神；"
            elif ji_shen_relation and hm_relation == ji_shen_relation:
                hidden_movement_modifier -= 0.8 * hm_weight / 0.7
                hidden_movement_reason += f"忌神{hm_name}暗动（{hm_branch}受{day_branch}冲），暗中克害；"
            else:
                hidden_movement_reason += f"{hm_name}暗动（{hm_branch}，{hm.get('effect_strength', '中')}），"

        effective_score += hidden_movement_modifier

    # ---------- 3.10c: 三刑修正（来自 advanced_analysis）----------
    # P0-4 修正：三刑只计入"用神自身参与"的刑（branches_present 含用神支）。
    # 卦内其他爻的刑（如无关自刑）属于整体格局，不应扣在用神旺衰分上。
    tp = compute_three_punishment(r, use_god_branch)
    tp_modifier = tp["tp_modifier"]
    tp_modifier_reason = tp["tp_modifier_reason"]
    if tp_modifier != 0.0:
        effective_score += tp_modifier

    # 终分：本体分再叠加卦内暗动加成与三刑修正（定档后路径）；不再二次上下限截断，
    # 与旧实现终分口径一致。
    strength_score_final = effective_score

    # ---------- 3.11: 收集所有修正项 ----------
    modifiers, desperate_relief_description = build_strength_modifiers({
        "day_modifier": day_modifier,
        "day_modifier_reason": day_modifier_reason,
        "chu_xun_bonus": chu_xun_bonus,
        "chu_xun_reason": chu_xun_reason,
        "is_empty": is_empty,
        "empty_modifier": empty_modifier,
        "empty_modifier_reason": empty_modifier_reason,
        "is_month_break": is_month_break,
        "month_break_modifier": month_break_modifier,
        "month_break_modifier_reason": month_break_modifier_reason,
        "is_an_dong": is_an_dong,
        "an_dong_modifier": an_dong_modifier,
        "an_dong_modifier_reason": an_dong_modifier_reason,
        "selected_use_god": selected_use_god,
        "twelve_growth_modifier": twelve_growth_modifier,
        "twelve_growth_reason": twelve_growth_reason,
        "hidden_movement": hidden_movement,
        "hidden_movement_modifier": hidden_movement_modifier,
        "hidden_movement_reason": hidden_movement_reason,
        "tp_modifier": tp_modifier,
        "tp_modifier_reason": tp_modifier_reason,
        "desperate_relief_modifier": desperate_relief_modifier,
        "desperate_relief_info": desperate_relief_info,
        "desperate_relief_from_stage_reason": desperate_relief_from_stage_reason,
    })

    return {
        "use_god_position": selected_use_god.get("position"),
        "use_god_name": selected_use_god.get("name"),
        "use_god_branch": use_god_branch,
        "use_god_element": use_god_element,
        "parent_strength_god": use_god_category,
        "month_element": month_element,
        "day_element": day_element,
        "god_month_strength": god_month_strength,
        "god_month_score": god_month_score,
        "god_day_strength": god_day_strength,
        "god_day_score": god_day_score,
        "day_modifier": day_modifier,
        "day_modifier_reason": day_modifier_reason,
        "is_empty": is_empty,
        "empty_modifier": empty_modifier,
        "empty_modifier_reason": empty_modifier_reason,
        "is_true_void": is_true_void,
        "is_false_void": is_false_void,
        "void_kind": void_kind,
        "is_month_break": is_month_break,
        "month_break_recoverable": mb["month_break_recoverable"],
        "month_break_unsupported": mb["month_break_unsupported"],
        "waiting_for_source": mb["waiting_for_source"],
        "moving_births_use": effective_source,
        "hidden_births_use": hidden_source,
        "month_break_modifier": month_break_modifier,
        "month_break_modifier_reason": month_break_modifier_reason,
        "is_an_dong": is_an_dong,
        # 日破分支（is_an_dong=False）不扣分：对外乘数回 1.0，0.3 仅为内部待裁标记，
        # 不进终分、不进格局标签；理由见 an_dong_modifier_reason。
        "an_dong_modifier": an_dong_modifier if is_an_dong else 1.0,
        "an_dong_modifier_reason": an_dong_modifier_reason,
        "twelve_growth_stage": twelve_growth[0] if twelve_growth else None,
        "twelve_growth_modifier": twelve_growth_modifier,
        "twelve_growth_reason": twelve_growth_reason,
        "base_score": round(base_score, 2),
        "adjusted_score": round(adjusted_score, 2),
        "effective_score": round(effective_score, 2),
        "strength_level": strength_level,
        # B2：定档本体分 vs 含暗动/三刑加成的终分，两值显式分列；档位按本体分定，
        # 与终分不同源（引擎口径，非古籍定值）。
        "strength_score_before_mod": round(strength_score_before_mod, 2),
        "strength_score_final": round(strength_score_final, 2),
        "strength_level_basis": "before_modifier",
        "modifiers": modifiers,
        "summary_text": _compose_strength_summary(
            use_god_category=use_god_category,
            selected_use_god=selected_use_god,
            use_god_element=use_god_element,
            month_branch=month_branch,
            month_element=month_element,
            god_month_strength=god_month_strength,
            god_month_score=god_month_score,
            day_branch=day_branch,
            day_element=day_element,
            god_day_strength=god_day_strength,
            god_day_score=god_day_score,
            is_empty=is_empty,
            empty_modifier_reason=empty_modifier_reason,
            void_kind=void_kind,
            is_month_break=is_month_break,
            month_break_modifier_reason=month_break_modifier_reason,
            is_an_dong=is_an_dong,
            an_dong_modifier_reason=an_dong_modifier_reason,
            twelve_growth_reason=twelve_growth_reason,
            twelve_growth_modifier=twelve_growth_modifier,
            hidden_movement=hidden_movement,
            hidden_movement_reason=hidden_movement_reason,
            tp_modifier_reason=tp_modifier_reason,
            tp_modifier=tp_modifier,
            desperate_relief_description=desperate_relief_description,
            desperate_relief_modifier=desperate_relief_modifier,
            effective_score=effective_score,
            strength_level=strength_level,
        ),
        "hidden_movement": hidden_movement,
        "hidden_movement_modifier": round(hidden_movement_modifier, 2),
        "hidden_movement_reason": hidden_movement_reason,
        "three_punishment_modifier": round(tp_modifier, 2),
        "three_punishment_reason": tp_modifier_reason,
        "desperate_relief_modifier": round(desperate_relief_modifier, 2),
        "desperate_relief_info": desperate_relief_info,
        "officer_tomb": officer_tomb_ref,
    }


def _detect_hidden_movement(
    day_branch: str,
    yao_lines: list[dict],
    month_element: str = "",
    day_element: str = "",
) -> list[dict]:
    """暗动检测（《卜筮正宗》《增删卜易》）：静爻遇日冲 → 旺%70/中%40/衰%30；月休囚+日冲=日破。"""
    if not day_branch or not yao_lines:
        return []

    # 力量等级 → (label, weight) 映射
    STRENGTH_MAP = {
        "旺": ("暗动(旺相，七分布动)", 0.7, "强"),
        "相": ("暗动(旺相，七分布动)", 0.7, "强"),
        "中和": ("暗动(中和，中力)", 0.4, "中"),
        "偏弱": ("暗动(休囚，三分力)", 0.2, "弱"),
        "衰": ("日破(月休逢冲，此爻无用)", 0.0, "无"),
    }

    hidden_moved = []
    for yao in yao_lines:
        if yao.get("is_moving") or yao.get("moving"):
            continue
        yao_branch = yao.get("earthly_branch", "") or yao.get("branch", "")
        if not yao_branch:
            continue
        if _BRANCH_CLASHES.get(yao_branch) == day_branch:
            elem = _branch_element(yao_branch)

            # 计算旺衰等级
            if month_element and day_element:
                overall = _combined_strength_for_hm(elem, month_element, day_element)
            else:
                overall = "中和"  # fallback if no month/day info

            label, weight, effect_strength = STRENGTH_MAP.get(
                overall, ("暗动", 0.5, "中")
            )

            # 日破（weight=0）之爻 → 无任何作用 → 完全跳过
            if weight == 0.0:
                continue

            relation = yao.get("six_relation", "")
            role = relation if relation else "静爻"
            hidden_moved.append({
                "position": yao.get("position"),
                "name": _pos_to_name(yao.get("position", 0)),
                "branch": yao_branch,
                "element": elem,
                "relation": role,
                "type": label,
                "effect_strength": effect_strength,
                "source": "日冲",
                "weight": weight,
            })

    return hidden_moved


def _compose_strength_summary(**kw) -> str:
    """旺衰步骤：叙述体，分数只作括号备查。"""
    ug = kw.get("use_god_category") or "用神"
    name = (kw.get("selected_use_god") or {}).get("name") or ""
    elem = kw.get("use_god_element") or ""
    mb, me = kw.get("month_branch") or "", kw.get("month_element") or ""
    ms, msc = kw.get("god_month_strength") or "", kw.get("god_month_score")
    db, de = kw.get("day_branch") or "", kw.get("day_element") or ""
    ds, dsc = kw.get("god_day_strength") or "", kw.get("god_day_score")
    level = kw.get("strength_level") or ""
    score = kw.get("effective_score")
    parts = [f"{ug}在{name}，五行{elem}。"]
    parts.append(f"月建{mb}（{me}）对它{ms}，日辰{db}（{de}）对它{ds}。")
    extras = []
    if kw.get("is_empty"):
        _vk = str(kw.get("void_kind") or "")
        _vlabel = VOID_KIND_LABELS.get(_vk) or {}
        if _vk == "false" and (kw.get("selected_use_god") or {}).get("is_moving"):
            extras.append(kw["empty_modifier_reason"])
        elif _vlabel.get("strength_text"):
            extras.append(_vlabel["strength_text"].format(
                month=kw.get("month_branch", ""), day=kw.get("day_branch", "")))
        elif kw.get("empty_modifier_reason"):
            extras.append(str(kw["empty_modifier_reason"]).rstrip("，。"))
    if kw.get("is_month_break") and kw.get("month_break_modifier_reason"):
        extras.append(str(kw["month_break_modifier_reason"]).rstrip("，。"))
    if kw.get("is_an_dong") and kw.get("an_dong_modifier_reason"):
        extras.append(str(kw["an_dong_modifier_reason"]).rstrip("，。"))
    if kw.get("twelve_growth_modifier") and kw.get("twelve_growth_reason"):
        extras.append(str(kw["twelve_growth_reason"]).rstrip("，。"))
    if kw.get("hidden_movement") and kw.get("hidden_movement_reason"):
        extras.append(str(kw["hidden_movement_reason"]).rstrip("，。；"))
    if kw.get("tp_modifier") and kw.get("tp_modifier_reason"):
        extras.append(str(kw["tp_modifier_reason"]).rstrip("，。"))
    if kw.get("desperate_relief_modifier") and kw.get("desperate_relief_description"):
        extras.append(str(kw["desperate_relief_description"]).rstrip("，。"))
    if extras:
        parts.append("另外要留意：" + "；".join(extras) + "。")
    # 口语结论
    # 断语唯一真值源在 data/rules/verdict_texts.json#strength_summary_say；
    # 越界的旺衰档位（历史上没出现过）才在此处退化为机械描述。
    lv = str(level)
    say = STRENGTH_SUMMARY_SAY.get(lv, f"总起来说，用神状态为{lv}。")
    parts.append(say)
    if score is not None:
        parts.append(f"（量化参考 {float(score):.2f} · {lv}）")
    return "".join(parts)


# ═══ chain_step3_strength.py ═══


def _real_hidden_can_emerge(r: dict, use_god_category: str):
    """伏神「得出/不得出」真实结构判据。

    缺陷 C 修复（2026-10-09）：step2 `_check_fu_cang` 旧写的 `can_emerge = True`
    是恒真占位，凡读它的分支（step3 -0.5 压制、step5「伏而不得出」）永不可达。
    真实判据唯一来源：`classical_enhancements._evaluate_hidden_spirit_emergence`
    （can_emerge = emerge_score > 0，判据即《增删卜易·飞伏神章》源L1055「伏神有用者
    有六」/源L1058「伏神终不得出者有五」），落在
    `advanced_analysis.hidden_spirit_analysis.details[]`（按 missing_relation 匹配用神
    六亲）。advanced 缺席或卦中无该六亲伏藏记录时返回 None，由调用方保留保守默认。
    """
    adv = (r.get("advanced_analysis") or {}) if isinstance(r, dict) else {}
    hs = adv.get("hidden_spirit_analysis") or {}
    if not isinstance(hs, dict) or not hs.get("has_hidden_spirit"):
        return None
    for det in hs.get("details") or []:
        if isinstance(det, dict) and det.get("missing_relation") == use_god_category:
            return bool(det.get("can_emerge"))
    return None


def resolve_fu_cang_result(
    selected_use_god,
    step2_data: dict,
    use_god_category: str,
    month_branch: str,
    day_branch: str,
    empty: list,
    month_element: str,
    day_element: str,
    can_emerge=None,
) -> tuple:
    """伏藏用神早退分支，返回 (handled, result)。"""
    if not (not selected_use_god or selected_use_god.get("is_fu_cang")):
        return False, None

    # 伏藏用神特殊评估（用神伏藏时，旺衰以伏神飞伏关系为主）
    if step2_data.get("has_fu_cang"):
        fu_detail = step2_data.get("fu_cang_detail", {})
        fu_score = _evaluate_fu_cang_strength(
            fu_detail, month_branch, day_branch, empty, can_emerge=can_emerge)

        # 构建伏神对应的基本信息
        fu_results = fu_detail.get("results", [])
        fu_entry = fu_results[0] if fu_results else {}
        fu_shen_info = fu_entry.get("fu_shen", {})
        fei_shen_info = fu_entry.get("fei_shen") or {}
        # 真实结构判据（advanced 缺席时退回 entry 值：step2 已不再写 can_emerge，
        # 故退回默认等价于「不作不得出压制」，与修复前的占位行为一致，不新增猜测）
        can_emerge_val = (can_emerge if can_emerge is not None
                          else fu_entry.get("can_emerge", True))
        # 《增删卜易》1055、1058 行，月冲查伏支。飞伏计分已计入不得出，勿再乘一次明爻系数。
        broken = _is_chong(fu_shen_info.get("branch"), month_branch)
        recoverable = broken and can_emerge is True
        break_reason = ""
        if broken:
            break_reason = "伏神月破，另有引出条件" if recoverable else "伏神月破，未见足够引出条件"

        return True, {
            "use_god_position": fu_shen_info.get("position"),
            "use_god_name": fu_shen_info.get("name", ""),
            "use_god_branch": fu_shen_info.get("branch", ""),
            "use_god_element": fu_shen_info.get("element", ""),
            "parent_strength_god": use_god_category,
            "month_element": month_element,
            "day_element": day_element,
            "god_month_strength": element_strength_in_month(
                fu_shen_info.get("element", ""), month_element
            ) if fu_shen_info.get("element") else "未知",
            "god_month_score": strength_to_score(
                element_strength_in_month(fu_shen_info.get("element", ""), month_element)
            ) if fu_shen_info.get("element") else 0,
            "god_day_strength": element_strength_in_month(
                fu_shen_info.get("element", ""), day_element
            ) if fu_shen_info.get("element") else "未知",
            "god_day_score": strength_to_score(
                element_strength_in_month(fu_shen_info.get("element", ""), day_element)
            ) if fu_shen_info.get("element") else 0,
            "is_empty": fu_shen_info.get("branch", "") in empty,
            "is_month_break": broken,
            "month_break_recoverable": recoverable,
            "month_break_unsupported": broken and not recoverable,
            "month_break_modifier_reason": break_reason,
            "is_an_dong": False,
            "twelve_growth_stage": _twelve_growth_at_day(
                fu_shen_info.get("element", ""), day_branch
            ),
            "base_score": fu_score["score"],
            "adjusted_score": fu_score["score"],
            "effective_score": fu_score["score"],
            "strength_level": fu_score["level"],
            "modifiers": [{
                "type": "伏藏飞伏关系",
                "value": fu_score["score"],
                "reason": fu_score["analysis"],
            }],
            "summary_text": fu_score["analysis"],
            "has_fu_cang": True,
            "fu_cang_detail": fu_detail,
            "can_emerge": can_emerge_val,
            "fu_cang_analysis": fu_score["analysis"],
            "hidden_movement": [],
            "hidden_movement_modifier": 0.0,
            "hidden_movement_reason": "",
        }
    return True, {"error": "无法定位用神"}


def compute_day_modifier(day_element: str, use_god_element: str,
                         day_branch: str = "", use_god_branch: str = "",
                         yao_lines: list | None = None) -> tuple:
    """3.3 日辰修正：同气/生/泄/克/制。

    「同气」一档按书拆成两式（第九十七批）：《黄金策》源L124 逐字「并不并、冲不冲，因多字眼」
    的夹注 源L125 逐字「并，日辰与卦中爻相同为并」「如卦中子爻衰弱，因日辰并之，则为旺论」，
    并给出**唯一性条件**逐字「卦中只有一位子爻与日辰子才能为并，如卦中有两个子爻，而不能成并」。
    ⇒ 日辰与用神**同支**才是书上的"并"；而该支在卦中现两位以上，书明言"不能成并"，
    这一档 +0.5 不该给。同五行而不同支（如寅日用神卯木）书上未在此条论及，
    维持现行同气处理，不因本条改动（无据不收紧，也无处称已按书收紧）。
    """
    day_modifier = 0.0
    day_modifier_reason = ""
    if day_element == use_god_element:
        day_modifier = 0.5
        day_modifier_reason = "日辰与用神同气（同性相助）"
        if day_branch and day_branch == use_god_branch:
            _cnt = sum(1 for y in (yao_lines or [])
                       if isinstance(y, dict)
                       and (y.get("earthly_branch") or y.get("branch")) == day_branch)
            if _cnt >= 2:
                day_modifier = 0.0
                day_modifier_reason = (f"日辰{day_branch}与用神同支，但卦中该支现 {_cnt} 位"
                                       f"——书注明言两位不能成并，故不以并助论")
    elif SHENG_CYCLE.get(day_element) == use_god_element:
        day_modifier = 1.0
        day_modifier_reason = "日辰生用神"
    elif SHENG_CYCLE.get(use_god_element) == day_element:
        day_modifier = -1.0
        day_modifier_reason = "用神生日辰（泄气）"
    elif KE_CYCLE.get(day_element) == use_god_element:
        day_modifier = -1.0
        day_modifier_reason = "日辰克用神（克伤）"
    elif KE_CYCLE.get(use_god_element) == day_element:
        day_modifier = 0.5
        day_modifier_reason = "用神克日辰（制日）"
    return day_modifier, day_modifier_reason


def _births(branch_or_element: str, use_god_element: str) -> bool:
    """该支（或五行）是否生用神五行。空/未知一律 False。"""
    if not branch_or_element or not use_god_element:
        return False
    elem = BRANCH_ELEMENTS.get(branch_or_element, branch_or_element)
    return SHENG_CYCLE.get(elem) == use_god_element


def _branch_ke(branch_or_element: str, use_god_element: str) -> bool:
    """该支（或五行）是否克用神五行（日克用神）。"""
    if not branch_or_element or not use_god_element:
        return False
    elem = BRANCH_ELEMENTS.get(branch_or_element, branch_or_element)
    return KE_CYCLE.get(elem) == use_god_element


def compute_empty_modifier(
    selected_use_god: dict,
    use_god_element: str,
    month_element: str,
    day_element: str,
    day_branch: str,
    yao_lines: list,
    god_month_score: float,
    question_class: str = "",
    effective_source: bool | None = None,
) -> dict:
    """3.4 旬空：有气论70%/休囚论30% + 真空/假空标签（互斥，宁缺勿滥）。"""
    is_empty = selected_use_god.get("is_empty", False)
    empty_modifier = 1.0
    empty_modifier_reason = ""
    chu_xun_bonus = 0.0
    chu_xun_reason = ""
    is_false_void = False
    is_true_void = False
    void_kind = ""
    if is_empty:
        # 有生源检测（月建/日辰/动爻生用神 → 空亡有气，出旬有验）
        month_births_use = _births(month_element, use_god_element)
        day_births_use = _births(day_element, use_god_element)
        if effective_source is None:
            effective_source = moving_births_use(yao_lines, use_god_element, "", day_branch)
        # 月建/日辰的旺相（"相"亦为旺，见旺相休囚死：生月令者为相）
        month_prosperous = element_strength_in_month(use_god_element, month_element) in ("旺", "相")
        day_prosperous = element_strength_in_month(use_god_element, day_element) in ("旺", "相")
        month_weak = element_strength_in_month(use_god_element, month_element) in ("休", "囚", "死")
        _ugb = (selected_use_god or {}).get("earthly_branch", "")
        # 日辰冲用神 → 旬空逢冲为填实（《卜筮正宗》冲空则实）：空而逢冲不作空论
        day_clashes_use = bool(day_branch) and bool(_ugb) and _is_chong(_ugb, day_branch)
        births = month_births_use or day_births_use or effective_source

        # 假空：旺相待出——旺相或有生扶，皆非真亡
        # 《增删卜易》893、1478 行，明动逢空仍可候冲实。
        moving_void = bool(selected_use_god.get("is_moving"))
        if month_prosperous or day_prosperous or births or day_clashes_use or moving_void:
            is_false_void = True
            void_kind = "false"
        # 真空：休囚难起——月建休囚、日辰克用、又无一生扶
        elif month_weak and _branch_ke(day_element, use_god_element) and not births:
            is_true_void = True
            void_kind = "true"
        # 旺衰权重（口径未变，保持既有读数可比）
        void_label = VOID_KIND_LABELS.get(void_kind, {})
        if god_month_score >= 4 or effective_source or moving_void:
            empty_modifier = 0.7  # 有气论
            if effective_source:
                empty_modifier_reason = "用神旬空但得动爻生之（动空），出旬即应，论70%"
            else:
                empty_modifier_reason = "用神旺相旬空，论70%（有气空亡，出空可应）"
            if day_clashes_use:
                empty_modifier_reason = "用神旺相旬空，逢日辰冲为填实（冲空则实，出空即应），论70%"
            if births:
                chu_xun_bonus = 1.0
                chu_xun_reason = "用神旬空有气且得生扶（月/日/动爻），出旬有验，断吉倾向"
            if moving_void:
                empty_modifier_reason = "用神发动逢旬空，待冲空或填实，论70%"
            elif is_false_void and void_label.get("reason"):
                empty_modifier_reason = void_label["reason"]
        else:
            # 第两百八十三批：久远类占题的空亡不作真死——《增删卜易》近远分层
            # 书证链：L524「占近事豈可曰退？若占久遠之事，待休囚之時而退者得也」
            # （近/远分层的通则句）；L823「近病逢空卽愈，出空之日也」（空亡在近占
            # 侧是应期而非死凶）；L1415「目下𨿽破入墓，明年三月沖開戌墓…當時
            # 不破不空，旺相而生世矣」（远占功名的应期化实案）；L1358 久远类清单
            # 「凡占身命、家宅、功名、墳墓、貿易等事，欲其久遠者」（判类映射取
            # 功名科举/终身财福两类；贸易属目下/久远双断，保守不收）。
            # 幅度：休囚空 0.3 → 0.55（待出空中途档，仍弱于有气空 0.7）。
            if question_class in ("功名科举", "终身财福"):
                empty_modifier = 0.55  # 远占空亡待出空，不作真死
                empty_modifier_reason = (
                    "用神休囚旬空，然占属久远（功名/终身财福），空亡待出空而不作真死，论55%"
                    "——近应日远应年月（L249），出空冲空之年月应之（L524/L1415）"
                )
            else:
                empty_modifier = 0.3  # 休囚论
                empty_modifier_reason = void_label.get("reason") or "用神休囚旬空，论30%"
    return {
        "is_empty": is_empty,
        "empty_modifier": empty_modifier,
        "empty_modifier_reason": empty_modifier_reason,
        "chu_xun_bonus": chu_xun_bonus,
        "chu_xun_reason": chu_xun_reason,
        # 真空/假空标签（《增删卜易》"旺空待出，真空难起"）
        "is_true_void": is_true_void,
        "is_false_void": is_false_void,
        "void_kind": void_kind,
    }


def compute_month_break_modifier(
    selected_use_god: dict,
    day_branch: str,
    day_element: str = "",
    use_god_element: str = "",
    ji_shen_moving: bool = False,
    yao_lines: list | None = None,
    month_branch: str = "",
) -> dict:
    """3.5 月破修正（第两百八十批：救法集条件化，书证逐字在库）。

    通则（《增删卜易》月破章总论 zengshan_buyi_dz.dz.txt L990-991）：
    野鹤曰「惟而不动又无日辰动爻生助者则到底而破矣」——反面即：不动而得
    日辰或动爻生助者，不到底破。故救法集合（强→弱）：
    - 用神临日建而不破（1.0）——月破章例文 L708「亥水财爻为用神，亥为
      月破，临日建而不破」；
    - 月破逢日合，可救（0.5）——现行；
    - 月破逢日辰生扶（0.5）——L692「逢月破而不破」＋ L999「而破者又无
      日辰动爻之生」（无生才真废，反证有生可救）。

    例外条件（本批新增）：卦中有忌神类动爻克伤用神时，救法一律不给，
    破亦为破——L692「动出忌神之金，破亦为破（寡不敌众）」；书内自记
    实案 L1911「卯木子孙临月破，又动出申金伤克，虽值日辰，难过酉月卯日」
    （临日辰仍凶，因忌神发动）。占父寿巽之姤案（L2563-2570，亥父月破而
    四爻未土忌神动）书断「不许长年」，同此口径。

    L991、1014、1493：明动、化出与日辰动爻生扶另列。半效沿用日合工程档，
    不是书载量值。回头克只看本位，旁爻变支不直接生克用神。
    """
    is_month_break = selected_use_god.get("is_month_break", False)
    month_break_modifier = 1.0
    month_break_modifier_reason = ""
    support = ""
    if is_month_break:
        support = month_break_support(selected_use_god, day_branch, day_element, use_god_element,
                                      yao_lines or [], opposed=ji_shen_moving, month_branch=month_branch)
        if support == "self_controlled":
            month_break_modifier = 0.3
            month_break_modifier_reason = "用神月破又动化回头克，破亦为破"
        elif support == "opposed":
            # 例外：忌神动爻伤用，救法不给（寡不敌众，破亦为破）
            month_break_modifier = 0.3
            month_break_modifier_reason = (
                "月破且忌神发动克伤，救法不给，破亦为破（寡不敌众）"
            )
        elif support == "on_day":
            # 救法一：临日建（日支＝用神支）——书文明言「而不破」，全额解除
            month_break_modifier = 1.0
            month_break_modifier_reason = "月破临日建而不破（增删卜易月破章例文）"
        elif support == "day_join":
            # 救法二：月破逢日合可救
            month_break_modifier = 0.5
            month_break_modifier_reason = "月破逢日合，可救"
        elif support == "day_support":
            # 救法三：日辰生扶——L692「逢月破而不破」/ L999 反证
            month_break_modifier = 0.5
            month_break_modifier_reason = "月破逢日辰生扶，犹可救（破而不破）"
        elif support == "moving_support":
            month_break_modifier = 0.5
            month_break_modifier_reason = "月破得动爻生扶，可候值合"
        elif support == "hidden_support":
            month_break_modifier = 0.5
            month_break_modifier_reason = "月破得旺相原神暗动生扶，可候值合"
        elif support == "bound_support":
            month_break_modifier = 0.3
            month_break_modifier_reason = "用神静而月破，原神合住，须先候冲开"
        elif support == "moving":
            month_break_modifier = 0.5
            month_break_modifier_reason = "月破而动或化出，仍有作用，可候值合"
        else:
            month_break_modifier = 0.3  # 几乎失效
            month_break_modifier_reason = "月破且无救，力量近乎消亡"
    return {
        "is_month_break": is_month_break,
        "month_break_recoverable": is_month_break and support not in ("opposed", "self_controlled", "unsupported", "bound_support"),
        "waiting_for_source": support == "bound_support",
        "month_break_unsupported": support == "unsupported",
        "month_break_modifier": month_break_modifier,
        "month_break_modifier_reason": month_break_modifier_reason,
    }


def compute_an_dong(selected_use_god: dict, day_branch: str, god_month_score: float) -> dict:
    """3.6 暗动识别：旺相受日冲为暗动（乘数 0.7）；休囚受日冲为日破（结构标记，不扣分）。"""
    is_an_dong = False
    an_dong_modifier = 1.0
    an_dong_modifier_reason = ""
    # 暗定义：旺相之爻受日冲
    if not selected_use_god.get("is_moving", False):  # 不是动爻才是暗动
        if _is_chong(selected_use_god.get("earthly_branch", ""), day_branch):
            if god_month_score >= 4:  # 旺相受日冲为暗动
                is_an_dong = True
                an_dong_modifier = 0.7
                an_dong_modifier_reason = "旺爻受日冲为暗动，有动意而力稍逊"
            else:  # 休囚受日冲为日破：只标记，现行不扣分（口径待裁，见 CHANGELOG 2026-11-25）
                is_an_dong = False
                an_dong_modifier = 0.3
                an_dong_modifier_reason = "休囚之爻受日冲为日破；是否扣分及幅度无逐字书证，现行不扣分"
    return {
        "is_an_dong": is_an_dong,
        "an_dong_modifier": an_dong_modifier,
        "an_dong_modifier_reason": an_dong_modifier_reason,
    }


def compute_twelve_growth(use_god_element: str, day_branch: str, step2_data: dict,
                          *, effective_source: bool | None = None) -> dict:
    """3.7 十二长生 + 3.7b 绝处逢生/绝地无援（同进同出）。"""
    twelve_growth = get_twelve_growth_stage(use_god_element, day_branch)
    twelve_growth_modifier = 0.0
    twelve_growth_reason = ""
    desperate_relief_from_stage_modifier = 0.0
    desperate_relief_from_stage_reason = ""
    if twelve_growth:
        stage_name, stage_idx = twelve_growth
        if stage_name == "帝旺":
            twelve_growth_modifier = 0.5
            twelve_growth_reason = "用神临帝旺，极盛之象"
        elif stage_name in ("临官", "长生"):
            twelve_growth_modifier = 0.3
            twelve_growth_reason = f"用神处于{stage_name}，得气之象"
        elif stage_name in ("墓", "绝", "死"):
            twelve_growth_modifier = -1.0
            twelve_growth_reason = f"用神临{stage_name}，入{stage_name}之地，力微"
        elif stage_name in ("沐浴",):
            twelve_growth_modifier = -0.3
            twelve_growth_reason = f"用神临{stage_name}，初生而气弱"

        # ---------- 3.7b: 绝处逢生 / 绝地无援 ----------
        # 用神临绝地（十二长生"绝"位）：原神发动来生 → 绝处逢生（凶中反吉）；无原神救援 → 绝地无援（额外减分）
        if stage_name == "绝":
            if effective_source is None:
                positions = safe_get(step2_data, "yuan_shen", "positions", default=[])
                effective_source = any(p.get("is_moving", False) for p in positions or [])
            if effective_source:
                desperate_relief_from_stage_modifier = 1.0
                desperate_relief_from_stage_reason = _S3["jue_chu_feng_sheng"]
            else:
                desperate_relief_from_stage_modifier = -1.0
                desperate_relief_from_stage_reason = "绝地无援：用神临绝地，原神不动/无救援，险上加险"

    return {
        "twelve_growth": twelve_growth,
        "twelve_growth_modifier": twelve_growth_modifier,
        "twelve_growth_reason": twelve_growth_reason,
        "desperate_relief_from_stage_modifier": desperate_relief_from_stage_modifier,
        "desperate_relief_from_stage_reason": desperate_relief_from_stage_reason,
    }


def compute_three_punishment(r: dict, use_god_branch: str) -> dict:
    """3.10c 三刑修正：只计用神自身参与的刑（不含无关自刑）。"""
    tp_modifier = 0.0
    tp_issues = []
    advanced_for_tp = r.get("advanced_analysis", {})
    if advanced_for_tp and isinstance(advanced_for_tp, dict):
        tp_data = advanced_for_tp.get("three_punishments", {})
        if isinstance(tp_data, dict) and tp_data.get("has_punishment"):
            # 优先使用已乘倍数后的 total_score（classical_analysis 内部对多刑叠加用了1.5x/2.0x）
            total_tp = tp_data.get("total_score", None)
            if total_tp is not None and total_tp < 0:
                tp_modifier = total_tp
            else:
                for p in tp_data.get("punishments", []):
                    bp = p.get("branches_present", [])
                    if use_god_branch and use_god_branch not in bp:
                        continue
                    tp_modifier += p.get("score", 0.0)
            # 描述仍加所有已成立的刑
            for p in tp_data.get("punishments", []):
                comp = p.get("completeness", "")
                ptype = p.get("type", "")
                if comp == "待刑":
                    missing = p.get("missing", [])
                    tp_issues.append(f"{ptype}待刑(缺{','.join(missing)})")
                elif comp == "完整":
                    tp_issues.append(f"{ptype}(完整三刑)")
                elif comp == "成刑":
                    tp_issues.append(f"{ptype}(成刑)")
                elif comp == "催刑":
                    tp_issues.append(f"{ptype}(催刑)")
                else:
                    tp_issues.append(ptype)
    tp_modifier_reason = "、".join(tp_issues) if tp_issues else ""
    return {"tp_modifier": tp_modifier, "tp_modifier_reason": tp_modifier_reason}


def build_strength_modifiers(m: dict) -> tuple:
    """3.11 收集所有修正项。返回 (modifiers, desperate_relief_description)。"""
    day_modifier = m.get("day_modifier", 0.0)
    day_modifier_reason = m.get("day_modifier_reason", "")
    chu_xun_bonus = m.get("chu_xun_bonus", 0.0)
    chu_xun_reason = m.get("chu_xun_reason", "")
    is_empty = m.get("is_empty", False)
    empty_modifier = m.get("empty_modifier", 1.0)
    empty_modifier_reason = m.get("empty_modifier_reason", "")
    is_month_break = m.get("is_month_break", False)
    month_break_modifier = m.get("month_break_modifier", 1.0)
    month_break_modifier_reason = m.get("month_break_modifier_reason", "")
    is_an_dong = m.get("is_an_dong", False)
    an_dong_modifier = m.get("an_dong_modifier", 1.0)
    an_dong_modifier_reason = m.get("an_dong_modifier_reason", "")
    selected_use_god = m.get("selected_use_god") or {}
    twelve_growth_modifier = m.get("twelve_growth_modifier", 0.0)
    twelve_growth_reason = m.get("twelve_growth_reason", "")
    hidden_movement = m.get("hidden_movement")
    hidden_movement_modifier = m.get("hidden_movement_modifier", 0.0)
    hidden_movement_reason = m.get("hidden_movement_reason", "")
    tp_modifier = m.get("tp_modifier", 0.0)
    tp_modifier_reason = m.get("tp_modifier_reason", "")
    desperate_relief_modifier = m.get("desperate_relief_modifier", 0.0)
    desperate_relief_info = m.get("desperate_relief_info")
    desperate_relief_from_stage_reason = m.get("desperate_relief_from_stage_reason", "")

    modifiers = []
    desperate_relief_description = ""
    if day_modifier != 0:
        modifiers.append({"type": "日辰", "value": day_modifier, "reason": day_modifier_reason})
    if chu_xun_bonus != 0.0:
        modifiers.append({"type": "出旬有验", "value": chu_xun_bonus, "reason": chu_xun_reason})
    if is_empty:
        modifiers.append({"type": "旬空", "value": empty_modifier, "reason": empty_modifier_reason})
    if is_month_break:
        modifiers.append({"type": "月破", "value": month_break_modifier, "reason": month_break_modifier_reason})
    if is_an_dong:
        modifiers.append({"type": "暗动", "value": an_dong_modifier, "reason": an_dong_modifier_reason})
    elif an_dong_modifier_reason and not selected_use_god.get("is_moving", False):
        modifiers.append({"type": "日破", "value": an_dong_modifier, "reason": an_dong_modifier_reason})
    if twelve_growth_modifier != 0:
        modifiers.append({
            "type": "十二长生",
            "value": twelve_growth_modifier,
            "reason": twelve_growth_reason,
        })
    if hidden_movement:
        modifiers.append({
            "type": "暗动",
            "value": hidden_movement_modifier,
            "reason": hidden_movement_reason,
            "details": hidden_movement,
        })
    if tp_modifier != 0.0:
        modifiers.append({
            "type": "三刑",
            "value": tp_modifier,
            "reason": tp_modifier_reason,
        })

    # ---------- 绝处逢生修正项 ----------
    if desperate_relief_modifier != 0.0 and (desperate_relief_info or desperate_relief_from_stage_reason):
        # 理由与 3.8b 实际采用的那一路分值同源。
        dr = desperate_relief_info or {}
        dr_reason = dr.get("description") or dr.get("verdict") or desperate_relief_from_stage_reason
        label = "绝处逢生" if desperate_relief_modifier > 0 else "绝地无援"
        if dr and desperate_relief_modifier > 0 and not dr.get("yuan_shen_moving"):
            label = dr.get("verdict") or "绝地待援"
        modifiers.append({
            "type": label,
            "value": desperate_relief_modifier,
            "reason": dr_reason,
        })
        desperate_relief_description = dr_reason

    return modifiers, desperate_relief_description


__all__ = [
    "step3_analyze_strength",
    "_combined_strength_for_hm",
    "_detect_hidden_movement",
    "_compose_strength_summary",
    "resolve_fu_cang_result",
    "compute_day_modifier",
    "compute_empty_modifier",
    "compute_month_break_modifier",
    "compute_an_dong",
    "compute_twelve_growth",
    "compute_three_punishment",
    "build_strength_modifiers",
]
