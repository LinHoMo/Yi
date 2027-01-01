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


from yishu_core.symbols import (  # noqa: E402  象数基元唯一真值源
    ADVANCE_PAIRS,
    BRANCH_ELEMENTS,
    HEXAGRAM_TRIGRAMS,
    KE_CYCLE,
    NAJIA_BRANCHES,
)


import json
import re


from pathlib import Path

from chain_tables import (
    _CHART_TAIL,
    _HEX_NAMES,
    _QUESTION_USE_GOD_BASIS,
    _QUESTION_USE_GOD_MAP,
    _USE_GOD_LAYER_CITATIONS,
    JUE_MAP,
    USE_GOD_RELATIONSHIPS,
    question_context,
    substantive_question,
    PARTNER_KEYS,
)


from util import (  # noqa: E402  通用工具（原 narrative_utils，311 批拆分）
    _branch_element,
    _is_chong,
    _pos_to_name,
    get_changed_hexagram_branch,
    get_elements_for_relation,
    get_palace_first_hexagram,
    get_relation_from_element,
    safe_get,
    static_day_clash,
)

# ─── 全局变量 ───
_USE_GOD_RULES: list[dict] | None = None

# ═══ chain_step2.py ═══


def step2_identify_use_god(r: dict) -> dict:
    """
    Step 2: 定用神 — 根据问题类型确定用神（规则驱动，非模式匹配）。

    规则来源：《增删卜易》《卜筮正宗》《黄金策》

    关键规则（581 批按实订正，**行为已改：世/应一格**）：
    1. 用神两现：明动 > 旬空逢冲/暗动 > 世（持世）> 应（仅当应自带空/破/临月建）> 临月/日 >
       静而完整 > 动空/空破
       （581 批把对账样本从六例扩到全库 31 例后改判：单维「应 > 世」只在应爻自带
       病/权标记时成立，其余应爻属书所谓「闲爻」，让位于持世——书证《卜筮正宗》
       第十七问源L3560「舍其闲爻而用持世，舍其无权而用月日」；证据见
       references/liuyao_use_god_two_present.md §五）
    2. 用神不现：查伏藏（从本宫首卦）
    3. 用神多现：取世爻所在、取动爻、取临月建（与两现同一序）
    """
    # 获取分析上下文
    hex_info = safe_get(r, "original_hexagram", default={})
    yao_lines = safe_get(hex_info, "yao_lines", default=[])
    palace = safe_get(hex_info, "palace", default="")
    palace_element = safe_get(hex_info, "palace_element", default="")

    # 获取问题类型（兼容多种字段名）
    question = safe_get(r, "question", default="")
    question_category = substantive_question(safe_get(r, "question_category", default="") or question)
    question_text = substantive_question(safe_get(r, "question_text", default="") or question)

    # 问事归类单一结构枚举（缺陷 D 修复，2026-10-09）：与 _decide_use_god 同一
    # normalize 归一口径，判类关键词表在 data/rules/domain/question_classes.json（§三）。
    # （858 批更正路径：旧注释写 data/rules/question_classes.json，该路径不存在。）
    # 下游唯一消费者：step5.compute_classical_adjustment 与 timing.
    # _rank_candidates——两处不再对问题自由文本做子串嗅探。
    context = question_context(_question_text(question_category, question_text))

    # 获取日月建信息
    div_time = safe_get(r, "divination_time", default={})
    month_stem_branch = safe_get(div_time, "month_stem_branch", default="")
    day_stem_branch = safe_get(div_time, "day_stem_branch", default="")
    month_branch = month_stem_branch[1:] if len(month_stem_branch) >= 2 else ""
    day_branch = day_stem_branch[1:] if len(day_stem_branch) >= 2 else ""

    # 获取旬空
    empty = safe_get(r, "empty_branches", default=[])

    # ---------- 2.1: 确定用神类别 ----------
    decision = _decide_use_god(question_category, question_text, context=context)
    use_god_category, meta = decision
    use_god_basis = _use_god_basis(question_category, question_text, use_god_category, decision=decision)
    policy = _use_god_policy(question_category, question_text, meta=meta)
    # 「他」「亲属」不足以定亲疏。时间词和多人并列也不能替代对象身份。
    if meta.get("label") == "所问人未明":
        use_god_basis = "尚未明确唯一的所问对象及双方关系"
        policy = {"kind": "relationship_unclear", "layer": "关系未明",
                  "why": use_god_basis, "affects_score": False,
                  "advice": "请先说明问的是哪一位，以及你和这位当事人的关系。沿用原卦。"}
    if context["scenario"] == "marriage" and (
        meta.get("label") == "婚恋称谓未明" or
        # 婚恋题退到世爻（如「今年能脱单吗」）同样属称谓未明，不能直接按世爻断。
        meta.get("source") == "兜底" or
        (meta.get("source") == "词典" and not any(
            w in question_text for w in ("妻", "夫", "嫁", "娶", "对象是男", "对象是女")))
    ):
        use_god_basis = "尚未明确所问关系，暂不指定婚恋双方的取用"
        policy = {"kind": "relationship_unclear", "layer": "关系未明",
                  "why": use_god_basis, "affects_score": False,
                  "advice": "请说明是自己问伴侣还是代人问，以及对方的关系称谓。补充后沿用原卦。"}
    # 气温冷暖不属卦象可确定项；泛问天气未分雨晴时则先请用户补明所问天气。
    if context.get("focus") == "天气" and any(
            k in question_text for k in ("冷", "热", "降温", "升温", "气温", "寒潮", "炎热", "酷暑")):
        use_god_basis = "气温冷暖不按卦象判断"
        policy = {"kind": "weather_temperature", "layer": "天气边界",
                  "why": use_god_basis, "affects_score": False,
                  "advice": "气温冷暖请查看当地气象预报；卦象不用于判断具体温度或寒潮。"}
    elif context.get("focus") == "天气" and not any(
            k in question_text for k in ("雨", "晴", "雪", "风", "雾", "霾", "雷", "云")):
        use_god_basis = "问天气但未分雨晴"
        policy = {"kind": "weather_unclear", "layer": "天气未分",
                  "why": use_god_basis, "affects_score": False,
                  "advice": "请说明想看下雨、放晴还是出行天气（例如明天会下雨吗），补充后沿用原卦。"}

    # ---------- 2.2: 定位用神在卦中的位置 ----------
    use_god_positions = _find_use_god_positions(
        yao_lines, use_god_category, palace_element, month_branch, empty
    )
    # 577 批：补 `is_at_day`。候选只带 `is_at_month`，而排序层读 `is_at_day`——
    # 该键此前恒不存在，于是《卜筮正宗》第十七问「舍其无权而用月日」里的**日辰**
    # 一格从未生效（原文月、日并举）。此处按日支补标记，不改任何别的字段。
    for _p in use_god_positions:
        _p.setdefault("is_at_day", _p.get("earthly_branch") == day_branch)

    # ---------- 2.3: 确定原神、忌神、仇神 ----------
    # 用神五行（根据用神类别 + 宫五行推导；世爻取实际地支五行）
    use_god_elements = get_elements_for_relation(use_god_category, palace_element)
    if use_god_category in ("世爻", "应爻") and use_god_positions:
        # 世爻五行从实际地支反推
        world_branch = use_god_positions[0].get("earthly_branch", "")
        use_god_element = BRANCH_ELEMENTS.get(world_branch, palace_element)
    else:
        use_god_element = use_god_elements[0] if use_god_elements else "未知"

    relationships = USE_GOD_RELATIONSHIPS.get(use_god_element, {})
    yuan_shen_element = relationships.get("原神", "")
    ji_shen_element = relationships.get("忌神", "")
    chou_shen_element = relationships.get("仇神", "")

    # 找到原神/忌神/仇神所在爻位
    yuan_shen_positions = _find_relation_positions(yao_lines, yuan_shen_element, palace_element)
    ji_shen_positions = _find_relation_positions(yao_lines, ji_shen_element, palace_element)
    chou_shen_positions = _find_relation_positions(yao_lines, chou_shen_element, palace_element)

    # ---------- 2.3b: 伏藏查找（原神/忌神/仇神不在本卦时） ----------
    yuan_shen_fu = None
    ji_shen_fu = None
    chou_shen_fu = None

    if not yuan_shen_positions and yuan_shen_element:
        # 从本宫首卦查找伏藏
        first_hex_name = get_palace_first_hexagram(palace)
        if first_hex_name:
            trigrams_fu = HEXAGRAM_TRIGRAMS.get(first_hex_name)
            if trigrams_fu:
                upper_fu, lower_fu = trigrams_fu
                base_branches = NAJIA_BRANCHES[lower_fu]["inner"] + NAJIA_BRANCHES[upper_fu]["outer"]
                target_rel = _element_to_relation(yuan_shen_element, palace_element)
                for pos_idx, br in enumerate(base_branches):
                    if _branch_to_relation(br, palace_element) == target_rel:
                        yuan_shen_fu = {
                            "position": pos_idx + 1,
                            "branch": br,
                            "element": _branch_element(br),
                            "six_relation": target_rel,
                        }
                        break

    if not ji_shen_positions and ji_shen_element:
        first_hex_name = get_palace_first_hexagram(palace)
        if first_hex_name:
            trigrams_fu = HEXAGRAM_TRIGRAMS.get(first_hex_name)
            if trigrams_fu:
                upper_fu, lower_fu = trigrams_fu
                base_branches = NAJIA_BRANCHES[lower_fu]["inner"] + NAJIA_BRANCHES[upper_fu]["outer"]
                target_rel = _element_to_relation(ji_shen_element, palace_element)
                for pos_idx, br in enumerate(base_branches):
                    if _branch_to_relation(br, palace_element) == target_rel:
                        ji_shen_fu = {
                            "position": pos_idx + 1,
                            "branch": br,
                            "element": _branch_element(br),
                            "six_relation": target_rel,
                        }
                        break

    if not chou_shen_positions and chou_shen_element:
        first_hex_name = get_palace_first_hexagram(palace)
        if first_hex_name:
            trigrams_fu = HEXAGRAM_TRIGRAMS.get(first_hex_name)
            if trigrams_fu:
                upper_fu, lower_fu = trigrams_fu
                base_branches = NAJIA_BRANCHES[lower_fu]["inner"] + NAJIA_BRANCHES[upper_fu]["outer"]
                target_rel = _element_to_relation(chou_shen_element, palace_element)
                for pos_idx, br in enumerate(base_branches):
                    if _branch_to_relation(br, palace_element) == target_rel:
                        chou_shen_fu = {
                            "position": pos_idx + 1,
                            "branch": br,
                            "element": _branch_element(br),
                            "six_relation": target_rel,
                        }
                        break

    # ---------- 2.4: 处理用神两现/伏藏 ----------
    has_fu_cang = use_god_category not in [
        yao.get("six_relation", "") for yao in yao_lines
    ] if yao_lines else True

    # ---------- 构建输出 ----------
    # 用神位置选择优先级（581 批现行序，逐例对账见 references/liuyao_use_god_two_present.md）：
    # 1. 动爻位置的用神（发动者为主，《增删卜易》两现章「舍其静爻而用动爻」）
    # 2. 旬空逢日冲／旺相静爻逢日冲暗动
    # 3. 世爻位置的用神（「持世」为权：《卜筮正宗》第十七问源L3560「舍其闲爻而用持世」）
    # 4. 应爻位置的用神——**仅当应爻自带病/权标记**（旬空／月破／临月建）时压过持世，
    #    否则属书所谓「闲爻」，让位于持世
    # 5. 临月建、临日辰 → 静而完整 → 动空/空破 → 末位
    #
    # 577 批曾据五例把世、应判为「不是单维常量」而维持「应 > 世」；581 批把样本
    # 扩到**全库 31 例**（用神≥2 现且有书载用神支）后发现：应爻若不带任何病/权标记，
    # 书（BZ0361／BZ0491）恰恰取持世之爻；应爻带标记时书才取应（BZ0812 旬空、
    # HO001 临月建、BZ0792 明动）。全库一致数 27/31 → 28/31（唯一新增反例 BZ0862：
    # 其断语原文以「应爻旬空」为据，而本库该盘旬空推算与断语不合，属另一类缺陷）。
    # 计算世/应位置
    world_position = None
    for yao in yao_lines:
        if yao.get("is_world"):
            world_position = yao.get("position")
            break
    response_position = None
    if world_position:
        from yishu_core.najia import response_position as _resp_of
        response_position = _resp_of(world_position)

    def _use_god_priority(pos_info):
        p = pos_info.get("position", 99)
        brk = pos_info.get("earthly_branch", "")

        def _changed_branch_of(pos):
            try:
                ch_name = (r.get("changed_hexagram") or {}).get("name")
                if ch_name:
                    cb = get_changed_hexagram_branch(ch_name, pos)
                    if cb:
                        return cb
                for y in yao_lines:
                    if isinstance(y, dict) and y.get("position") == pos:
                        for k in ("changed_earthly_branch", "changed_branch"):
                            if y.get(k):
                                return y.get(k)
            except Exception:
                pass
            return ""

        def _self_hurt(pos, branch):
            cb = _changed_branch_of(pos)
            if not branch or not cb:
                return False
            be = BRANCH_ELEMENTS.get(branch)
            ce = BRANCH_ELEMENTS.get(cb)
            if not be or not ce:
                return False
            # 变爻克动爻
            return KE_CYCLE.get(ce) == be or JUE_MAP.get(be) == cb

        # 0 明动有力（动而不空且非自伤回头克/化绝，事之主）
        # 635 批：化出用神同为「动象之主」（书 L1006 变出卯财即以之为用神），排 0 档
        if pos_info.get("huachu"):
            return 0
        if pos_info.get("is_moving") and not pos_info.get("is_empty"):
            if _self_hurt(p, brk):
                # 动而自伤：劣于「静而完整」（数值更大=优先级更低）
                # 580 批试过「动而自伤也按动爻优先」（书「舍其静爻而用动爻」未给例外），
                # 逐例看 BZ0541 用神归位到书取之寅，但**方向集 77.2→76.7 净负**，已回退。
                # 630 探针：自伤者若正持世，「持世为权」（《卜筮正宗》第十七问「舍其闲爻而用持世」）
                # 不应被「自伤」剥掉——若按 8 返回，下面第 3 档的世权根本走不到。
                import os as _os630
                if _os630.environ.get("YI_CHISHI_ZISHANG", "1") != "0" and p == world_position:
                    return 3
                return 8
            # 0 明动有力之内的二级：化进神者先于其他明动者。
            # 703 批书据《卜筮正宗》BZ0962 逐字「未土子孙化进神，辰土子孙化回头相生，卦象既吉也」——
            # 两现俱动时书以「化进神」者为用神（同批全库 A/B 实测：见 CHANGELOG）。
            cb0 = _changed_branch_of(p)
            if cb0 and ADVANCE_PAIRS.get(brk) == cb0:
                return 0
            return 0.2
        # 0.5 动而旬空非自伤（两现章野鹤反法：「捨其不空，而用旬空」——动而空者应验）
        if pos_info.get("is_moving") and not _self_hurt(p, brk):
            return 2.5
        # 1 旬空逢日冲填实（空亡反被激活）
        if pos_info.get("is_empty") and _is_chong(brk, day_branch):
            return 1
        # 《增删卜易》833、1396 行。日破不能借暗动抢先，仍按世应、临值等条件参选。
        if static_day_clash(pos_info, month_branch, day_branch) == "hidden":
            return 2
        # 3 世爻位置（持世为「权」：《卜筮正宗》第十七问「舍其闲爻而用持世」）
        if p == world_position:
            return 3
        # 3.5 应爻位置：应爻自带「病／权」标记（旬空／月破／临月建）时才压过持世，
        #     否则属书所谓「闲爻」，让位于持世（581 批逐例对账，见
        #     references/liuyao_use_god_two_present.md 的全库 31 例标记表）
        if p == response_position:
            if (pos_info.get("is_empty") or pos_info.get("is_month_break")
                    or pos_info.get("is_at_month")):
                return 2.8
            return 4
        # 5 临月建
        if pos_info.get("is_at_month"):
            return 5
        # 6 临日辰
        if pos_info.get("is_at_day"):
            return 6
        # 7 静而不空不破（完整有气）—— 优先于动而自伤/动空
        if (not pos_info.get("is_moving")) and (not pos_info.get("is_empty")) and (not pos_info.get("is_month_break")):
            return 7
        # 8 动而空 / 空破 / 动而自伤
        if pos_info.get("is_moving") or pos_info.get("is_empty") or pos_info.get("is_month_break"):
            return 8
        return 9 + p

    if use_god_positions:
        # 707 批：此处原连写两行完全相同的 sorted(...)，后一行覆盖前一行（稳定排序+同 key，
        # 结果逐格相同，只是白做一次排序）。704 批已登记为待清理，本批删掉重复行。
        use_god_positions_sorted = sorted(use_god_positions, key=_use_god_priority)
        selected_use_god = use_god_positions_sorted[0]
    elif has_fu_cang:
        # 伏藏用神：构建一个虚拟的 use_god_position 信息以便 downstream 使用
        fu_detail_tmp = _check_fu_cang(r, use_god_category, palace_element)
        if fu_detail_tmp and fu_detail_tmp.get("results"):
            fu_entry = fu_detail_tmp["results"][0]
            fu_shen_tmp = fu_entry.get("fu_shen", {})
            selected_use_god = {
                "position": fu_shen_tmp.get("position", 0),
                "name": fu_shen_tmp.get("name", "伏藏用神"),
                "earthly_branch": fu_shen_tmp.get("branch", ""),
                "element": fu_shen_tmp.get("element", use_god_element),
                "six_relation": use_god_category,
                "is_fu_cang": True,
                "is_month_break": _is_chong(fu_shen_tmp.get("branch"), month_branch),
                "is_moving": False,
                "is_world": False,
                "is_at_month": bool(month_branch and fu_shen_tmp.get("branch") == month_branch),
                "is_at_day": bool(day_branch and fu_shen_tmp.get("branch") == day_branch),
                # 638 批：伏藏用神不作空论——《卜筮全书》源L3398 逐字「空在旁宫不断空，
                # （即伏藏不论空亡也）」。伏神本在旁宫，旬空不折其力。
                "is_empty": (fu_shen_tmp.get("branch", "") in (r.get("empty_branches") or []))
                            and (__import__("os").environ.get("YI_FU_NOT_EMPTY", "1") == "0"),
            }
        else:
            selected_use_god = None
    else:
        selected_use_god = None

    return {
        "question_category": question_category,
        "question_class": context["class"],
        "question_context": context,
        # 362 批：现代问法政策标记（只标记不取值：不改用神、不进评分）
        "use_god_policy": policy,
        "use_god_category": use_god_category,
        "use_god_basis": use_god_basis,
        "use_god_element": use_god_element,
        "use_god_positions": use_god_positions,
        "selected_use_god": selected_use_god,
        "has_use_god_in_hexagram": len(use_god_positions) > 0,
        "use_god_count": len(use_god_positions),
        "has_fu_cang": has_fu_cang,
        "fu_cang_detail": _check_fu_cang(r, use_god_category, palace_element) if has_fu_cang else None,
        "yuan_shen": {
            "category": _element_to_relation(yuan_shen_element, palace_element),
            "element": yuan_shen_element,
            "positions": yuan_shen_positions,
            "fu_cang": yuan_shen_fu,
        },
        "ji_shen": {
            "category": _element_to_relation(ji_shen_element, palace_element),
            "element": ji_shen_element,
            "positions": ji_shen_positions,
            "fu_cang": ji_shen_fu,
        },
        "chou_shen": {
            "category": _element_to_relation(chou_shen_element, palace_element),
            "element": chou_shen_element,
            "positions": chou_shen_positions,
            "fu_cang": chou_shen_fu,
        },
        "world_position": world_position,
        # OPT-zengshan_buyi_dz-04，2026-10-07 新增：野鹤反法结构标签——只标象、不打分、不改用神主判。
        "wild_crane_reverse": _detect_wild_crane_reverse(use_god_positions, empty),
        "summary_text": (
            f"问的是「{question_category}」，用神取{use_god_category}（五行{use_god_element}）。"
            f"{'卦中用神在 ' + '、'.join(str(p.get('position','')) + '爻' for p in use_god_positions) if use_god_positions else '本卦用神不现，须查伏神'}。"
            f"原神{_element_to_relation(yuan_shen_element, palace_element)}（{yuan_shen_element}）"
            f"{'现于' + ''.join(str(p.get('position','')) + '爻 ' for p in yuan_shen_positions) if yuan_shen_positions else '伏藏' + ('（' + yuan_shen_fu['branch'] + '·' + _pos_to_name(yuan_shen_fu['position']) + '）' if yuan_shen_fu else '（无）')}，"
            f"忌神{_element_to_relation(ji_shen_element, palace_element)}（{ji_shen_element}）"
            f"{'现于' + ''.join(str(p.get('position','')) + '爻 ' for p in ji_shen_positions) if ji_shen_positions else '伏藏' + ('（' + ji_shen_fu['branch'] + '·' + _pos_to_name(ji_shen_fu['position']) + '）' if ji_shen_fu else '（无）')}，"
            f"仇神{_element_to_relation(chou_shen_element, palace_element)}（{chou_shen_element}）"
            f"{'现于' + ''.join(str(p.get('position','')) + '爻 ' for p in chou_shen_positions) if chou_shen_positions else '伏藏' + ('（' + chou_shen_fu['branch'] + '·' + _pos_to_name(chou_shen_fu['position']) + '）' if chou_shen_fu else '（无）')}。"
        ),
    }


def _use_god_rules() -> list[dict]:
    """装载规则表；读不到就返回空表（宁可退回词典，也不硬编一份"假装有出处"的规则）。"""
    global _USE_GOD_RULES
    if _USE_GOD_RULES is None:
        # 不假定脚本深度：从本文件向上找到含 data/rules/domain 的学科根（liuyao/）——
        # 508 批升格后本文件在 <学科根>/engine/pipeline/，仍在学科根之下，故此搜索式不必改算式。
        _root = Path(__file__).resolve().parent
        while not (_root / "data" / "rules" / "domain").is_dir():
            _up = _root.parent
            if _up == _root:
                break
            _root = _up
        path = _root / "data" / "rules" / "domain" / "use_god_relations.json"
        try:
            _USE_GOD_RULES = json.loads(path.read_text(encoding="utf-8")).get("rules") or []
        except (OSError, ValueError):
            _USE_GOD_RULES = []
    return _USE_GOD_RULES


_USE_GOD_RULES: list[dict] | None = None


def _strip_hex_names(text: str) -> str:
    """从待匹配文本里剥掉六十四卦名。

    卦名里的字不是问事内容："益之小畜"的"畜"会让"凡占六畜皆以子孫為用"误触发，
    "归妹"的"妹"会让"占兄弟姐妹→兄弟"误触发。用神只由问的事决定，不由起的卦决定。
    """
    for name in _HEX_NAMES:
        text = text.replace(name, "")
    return text


def _strip_chart_tail(text: str) -> str:
    """剥掉题面末尾的卦名（"…占投资经营，益之小畜"里的"益之小畜"）。

    用神只该由"问的是什么事"决定。不剥的话，"小畜"的"畜"会去命中"凡占六畜皆以子孫為用"，
    把投资经营判成占牲口——卦名混进问事文本是关键词法的通病，不是一条规则的事。
    """
    m = _CHART_TAIL.search(text)
    if m and m.group("orig") in HEXAGRAM_TRIGRAMS and m.group("chg") in HEXAGRAM_TRIGRAMS:
        return text[:m.start()]
    return text


def _match_use_god_rule(text: str) -> dict | None:
    """命中原书取用法则 → 该条规则。priority 小者优先，同级取更长（更具体）的触发词。

    名分层（第八十八批）：「X占Y」里 **X 是问占者、Y 才是所占之人**，用神随 Y 定。
    《卜筮正宗》源L1123 逐字「用神即如父占子病，吉凶以子孙爻为用神类是也」；
    《卜筮正宗》源L1095 逐字「又如与人代占，必先明说是何名分，方可就其亲疏、上下分别用神以为占验」，
    同条又逐字「假如奴仆代主来占，则以父母爻为用神」——书上把"名分说错"直接判成"用神误差、虽吉无益"。
    实测缺陷：`母占子何日脫厄` 因「母」在句首先命中尊长法则而取父母，所占的却是子。
    做法：先只取「占」之后的子句找法则；子句里有角色可取就用它，没有（如「占婚」「占何日雨」
    非角色宾语）再回到全句，保证 `女家代占婚`（书上女占婚以官鬼为用）一类不受影响。
    """
    from yishu_core.symbols import normalize_question_text
    base = _strip_hex_names(_strip_chart_tail(normalize_question_text(text)))

    def _rule_on(scope: str) -> dict | None:
        best = None
        for rule in _use_god_rules():
            hits = [t for t in rule.get("trigger") or [] if t and t in scope]
            if not hits:
                continue
            ctx = rule.get("context") or []
            if ctx and not any(c in scope for c in ctx):
                continue
            rank = (rule.get("priority", 99), -max(len(h) for h in hits))
            if best is None or rank < best[0]:
                best = (rank, rule)
        return best[1] if best else None

    _ix = base.find("占")
    if _ix >= 0:
        picked = _rule_on(base[_ix + 1:])
        if picked is not None:
            return picked
    return _rule_on(base)


def _use_god_basis(question_category: str, question_text: str, chosen: str, *, decision=None) -> str:
    """用神所本：消费 _decide_use_god 的决策元信息，四层各说各的实话。

    法则与"词典·有引文族"报「《增刪卜易》：…」并带族标签；覆盖层报「覆盖规则「…」」；
    词典·推断族明说是推断；兜底保留原默认文案。不许把词典猜的说成古籍定论（铁律三）。
    """
    got, meta = decision or _decide_use_god(question_category, question_text)
    if got != chosen:
        # 决策与调用方拿到的用神对不上时不编故事：退回最保守的默认说法。
        return "问题词典默认（无古籍逐条出处，未见过的问法会退化）"
    if meta["source"] == "法则":
        book = "卜筮正宗" if "bushi_zhengzong" in meta.get("book", "") else "增刪卜易"
        return f"《{book}》：{meta.get('citation', '')}"
    if meta["source"] == "覆盖":
        cite = meta.get("citation") or ""
        if cite:
            return f"覆盖规则「{meta['label']}」·《增刪卜易》：{cite}"
        return f"覆盖规则「{meta['label']}」（消歧层，无逐字引文）"
    if meta["source"] == "词典":
        keys = meta.get("keys") or []
        top = max(keys, key=len) if keys else ""
        b = _QUESTION_USE_GOD_BASIS.get(top) or {}
        label = b.get("label") or "问题词典"
        if b.get("kind") == "citation" and b.get("citation"):
            return f"《增刪卜易》：{b['citation']}（问题词典·{label}）"
        return f"问题词典推断（{label}·无古籍逐条出处）"
    return "问题词典默认（无古籍逐条出处，未见过的问法会退化）"


def _use_god_policy(question_category: str, question_text: str, *, meta=None) -> dict | None:
    """362 批：现代问法政策标记——**只标记，不改取值、不进评分**。

    用神取法四层里，语义底座最薄的是两处（use_god_coverage.py 实测 219 条问法：
    法则 69／覆盖 20／词典 86／兜底 44，其中 88 条靠单字键）：
      · 兜底层：没命中任何定式，用神退到世爻；
      · 词典单字键：靠问句里一个字（如「财」「官」）命中。
    这两处此前与「法则·有引文」层在产物面上长得一样——读者无从分辨，也没人
    统计过它们占多少。本标记把「落在哪一层、薄在哪、该怎么办」写出来，
    **不改 use_god_category 的取值**，也不进任何评分项（改动即 [39] 门红）。
    """
    if meta is None:
        _, meta = _decide_use_god(question_category, question_text)
    src = meta.get("source")
    if src == "兜底":
        return {
            "kind": "fallback_shi_yao",
            "layer": "兜底",
            "why": "问法未命中法则／覆盖／词典三层的任何取用神定式，用神退到世爻（权宜口径）",
            "advice": "请补充所问的具体对象、双方关系和想确认的结果，沿用这次的爻值与起卦时间。",
            "affects_score": False,
        }
    if src == "词典":
        keys = meta.get("keys") or []
        top = max(keys, key=len) if keys else ""
        if top and len(top) == 1:
            return {
                "kind": "thin_single_char_key",
                "layer": "词典·单字键",
                "key": top,
                "why": f"用神由问句里的单字「{top}」命中，语义底座薄于多字定式",
                "advice": "请确认这个字是否指所问对象，澄清后沿用原卦。",
                "affects_score": False,
            }
    return None



def __check631() -> bool:
    """631 批开关：YI_BING_SUBJECT=0 时恢复旧行为（只排除原表主体词）。"""
    import os as _os631
    return _os631.environ.get("YI_BING_SUBJECT", "1") != "0"


def _unclear_person(text: str) -> bool:
    from yishu_core.symbols import normalize_question_text
    q = normalize_question_text(text)
    event = r"(?:[归歸][来來]?|返回|回(?:[来來去家复覆信]|消息)|回(?=$|[吗嗎?？。！!，,\s]))"
    if not re.search(event, q):
        return False
    # 消息题若同时出现代问方和另一位收件人，却没有说明谁发出消息、谁在等回复，
    # 不能把「朋友」直接当成唯一所问人。明确写出「我的消息／我发的消息」的题面
    # 保留原有路径，避免把已经绑定发送者的正常题目误判为关系未明。
    message = r"(?:回消息|回信|回复|回覆|答复|答覆)"
    explicit_message = r"(?:我的?(?:消息|信息|信)|我发的|发给我|给我的)"
    family = r"(?:父亲|母亲|爸爸|妈妈|我爸|我妈|父|母|家人|亲属)"
    other = r"(?:朋友|同事|同学|亲戚|对方|他|她)"
    if re.search(message, q) and not re.search(explicit_message, q):
        if (re.search(rf"(?:帮|替).{{0,12}}{family}", q) and re.search(other, q)):
            return True
        if re.search(rf"{family}.{{0,8}}(?:问|代问).{{0,8}}{other}", q):
            return True
    # 「代录人」和「代录的儿子」把录入角色与所问对象混在一句里，不能沿用
    # 代录者被剥离后的清晰问句。纯后缀「仅由某人代录」在 substantive_question
    # 阶段已经去掉，不会命中这里。
    if re.search(r"代[录錄]", q):
        return True
    if re.fullmatch(r"(?:我)?(?:想问|请问|问|占|卜|测)?(?:他|她|这位亲属|亲属|这位亲戚|亲戚)"
                    r"(?:会|能|将|大概|在|何时|何日|几时|几日|哪天|什么时候|多久|才|要|可以|是否)*"
                    rf"{event}(?:我的?|消息|吗|呢)*[？?。]?", q):
        return True
    person = r"(?:父亲|母亲|爸爸|妈妈|孩子|儿子|女儿|丈夫|妻子|哥哥|弟弟|姐姐|妹妹)"
    if (re.search(r"代[录錄]|打字", q) and re.search(r"(?<!其)他|她", q)
            and len(set(re.findall(person, q))) > 1):
        return True
    return bool(re.search(rf"{person}(?:和|与|、|及|还是)(?:我的?)?{person}(?:分别|各自|各|谁|哪位|哪个)", q))


def _question_text(question_category: str, question_text: str) -> str:
    """同一问句经两个字段传入时只匹配一次，且去掉末尾附带的卦名。"""
    cat = substantive_question(question_category or "").strip()
    q = substantive_question(question_text or "").strip()
    return _strip_chart_tail(q if cat in q else f"{cat} {q}".strip())


def _decide_use_god(question_category: str, question_text: str, *, context=None) -> tuple[str, dict]:
    """根据问题类型确定用神类别 — 使用打分制，避免顺序依赖。

    返回 (用神类别, 决策元信息 meta)：meta["source"] ∈ 法则|覆盖|词典|兜底，
    另带 label/citation/keys。`use_god_coverage` 的来源矩阵与 `_use_god_basis` 的
    所本文案都直接消费这份元信息，不再各自复刻判断（复刻过的那份把覆盖层命中的
    问法误报成了"兜底"）。`_determine_use_god_category` 只取类别供旧调用方。
    """
    from yishu_core.symbols import normalize_question_text
    layer_cite = _USE_GOD_LAYER_CITATIONS  # data 层装载的覆盖层展示引文（逐字核验过）

    def _layer(label: str, god: str, cite_key: str = "") -> tuple[str, dict]:
        cite = (layer_cite.get(cite_key) or {}).get("citation", "") if cite_key else ""
        return god, {"source": "覆盖", "label": label, "citation": cite, "keys": []}

    # 关键词表按简体写，而问事文本可能是繁体（《增刪卜易》原文、以及任何繁体输入）。
    # 不归一时"占候文書"匹配不上"文书"，用神静默退化成世爻——外部集上错的那 2 例即此。
    # 门类与问句常常是同一串（案例库就把 topic 与 question 同文存两遍）。两者原样拼接后，
    # 下面「背景天气不夺所问天气」的剥离会失效：剥掉「占」前的「晴」后，「占」后仍留着
    # 拼接进来的第二份「因晴占何日雨」，互斥判据 pw & qw 非空 → 剥离不触发，
    # 于是「因晴占何日雨」仍按「晴」取子孙（WS025／WS027 实测）。同文只保留一份即可。
    combined = normalize_question_text(_question_text(question_category, question_text))
    context = context or question_context(combined)
    # 保留与完全缺少关系词时相同的内部兜底。何时、何日等词只定问时，不能把人物改成子孙。
    if _unclear_person(substantive_question(question_text or question_category or "").strip()):
        return "世爻", {"source": "兜底", "label": "所问人未明", "citation": "", "keys": []}
    from predicates import family_illness_target
    patient = family_illness_target(combined)
    # 女朋友不是泛称的「朋友」，也不是「占女」所指的晚辈。先分出名词，
    # 仍让「女朋友的父亲」等关系法则先取问事对象，译词本身不作原书引文。
    partner = next((k for k in PARTNER_KEYS if k in combined), None)
    if partner:
        combined = combined.replace(partner, "伴侣")

    # ── 「X卜Y」按「X占Y」读（第六八六批）──
    # 「卜」与「占」同义，但关系优先法则只认「占Y」句式（占者在前、所问对象在后）。
    # 不归一的话「父卜子回」会把占者「父」当成用神——《易隐》YI030 实证：断语
    # 「二爻午父独发……申金子孙，又绝于岁建……子果本年壬午月甲戌日，客死他乡」，
    # 明明是占子归、以子孙为用（本书体例「如占子孫，取子孫為用神」），引擎却取父母。
    # 只把「亲属词＋卜」替成「占」，不碰「占卜」「卜得」等既有词形。
    for _who in ("父", "母", "子", "女", "兄", "弟", "姐", "妹", "妻", "夫",
                 "翁", "婿", "侄", "孙"):
        if _who + "卜" in combined:
            combined = combined.replace(_who + "卜", _who + "占")

    # ── 背景天气不夺所问天气（第八十七批）──
    # 《增删卜易》源L1953 逐字「觉子曰：占雨用父爻，占晴用子孙爻、财爻」——用神由所占之事定。
    # 实测缺陷：「因連日晴占何日雨」里的「晴」是问事当下的天气背景，却在词典子串匹配里
    # 抢先用神判成子孙；书上这条占雨该取父母。故当「占」之前含天气字、而「占」之后含
    # 另一个不同类天气字时，剥掉前段背景天气再匹配。
    # 只在用神匹配这一步剥：门类判定仍读全文（「久晴／连日雨」本就是识别占雨语境的线索）。
    _WXS = "雨雪晴暄風风云旱陰阴"
    _ix = combined.find("占")
    if _ix >= 0:
        _pre, _post = combined[:_ix], combined[_ix:]
        _pw = {c for c in _pre if c in _WXS}
        _qw = {c for c in _post if c in _WXS}
        if _pw and _qw and not (_pw & _qw):
            combined = "".join(c for c in _pre if c not in _pw) + _post

    # 坟茔丧葬占取世爻为用（第二九六批）：占地/附葬以世爻为穴之主。通则《增删卜易》
    # 源L3609 逐字「所验者，世为穴也，世宜旺相，或临日月，或日月动爻生扶，乃吉地也」。
    # 实案 WS049 源L3634 逐字「世为穴，世临月建，日辰生之，是为吉也」；WS050 源L3694
    # 逐字「断曰：世爻被克，不宜附葬之」。置于法则层之前：题面明示葬事（父柩附葬/
    # 迁坟/占坟）时问的是地之吉凶，关系法则的「父」触发词会把葬的对象误当所占之人
    # 截走（WS050 实测）。
    # 词表不含「风水」二字——卦名「風水渙」会误触发（卦名剥离只在法则层）。
    # 父母爻合局参断不废（dz 源L766「占祖茔、家宅宜父母爻而合局也」），本层只定主用。
    if any(k in combined for k in ("附葬", "安葬", "合葬", "迁坟", "遷墳", "占地", "占坟",
                                    "占墳", "葬地", "祖茔", "祖塋", "坟茔", "墳墓",
                                    "坟墓", "扫墓", "掃墓")):
        return _layer("坟茔丧葬→世爻", "世爻", "坟茔")

    # 夫妻偕老／和睦取妻财（第七百一十五批实验）：《增刪卜易》占夫妻章逐字
    # 「黃金策專以應爻爲妻…占妻財爻爲重，應爻次之」——妻财为主、应爻为次。
    # 修的是「占夫妻偕老否」被关系法则「夫」键截成官鬼（WSD017 实测引擎取官鬼）。
    if any(k in combined for k in ("偕老", "夫妻和睦", "夫妻偕老")):
        return _layer("夫妻偕老→妻财", "妻财")

    # 享国／国祚取世为用（第六八八批）——《易隐》源L1599 逐字「凡天子自占，以世为主也」。
    # 修的是一个误触发：问句「宋太祖即位，召陈搏问享国长短」里的「祖」被下面的关系法则
    # 当成亲属词取成父母（YI012 实测）。天子自占国祚书上以世为主，故须排在关系法则之前。
    if any(k in combined for k in ("享国", "享國", "国祚", "國祚")):
        return _layer("享国→世爻", "世爻")

    # 「占女」取子孙（第六九〇批）：《增刪卜易》用神章「占父母弟兄取用神者皆在用神章內詳之」
    # ——占谁就以谁的六亲为用，女属子孙辈。修的是「父占女久远病」：占者「父」先命中关系法则的
    # 父母键，而「女」不在晚辈称谓表（只收了「女儿」），于是取父母（YLB006 实测）。此处只补
    # 「占女」一类句式（全库仅此 1 例），排在关系法则之前才能不被占者截走。
    # 《增删卜易》男家占女，所问为婚配女方。仍由下方原书关系表取用。
    bride = context["scenario"] == "marriage" and re.search(
        r"男[家方]代?占(?:此)?女[方子]?(?=$|[，,。；;？?\s婚嫁能可])", combined)
    if not bride and any(k in combined for k in ("占女", "占媳", "占婿", "占甥", "占侄", "占孙")):
        return _layer("占晚辈→子孙", "子孙")

    # 【739】「家宅＋人口／平安」取子孙，先于 712 的「家宅」整词层：
    # 712 把「家宅」整词映射到官鬼（书证同上「宅以鬼为祸害」），但该书例 BZ0391 的断语
    # 立论在「申金子孙持世，化午火回头之克」（《卜筮正宗》该例原文）——即问「人口平安」
    # 时看的是子孙，不是宅之祸害之神。两义在同一问句里并存，故按题面分流：
    # 含「人口」「平安」→ 子孙；其余「家宅」仍走官鬼。
    if ("家宅" in combined or "宅" in combined) and any(
            k in combined for k in ("人口", "平安", "人丁", "人口平安")):
        return _layer("家宅人口→子孙", "子孙", "家宅人口")

    # 「家宅」取官鬼（第七百一十二批；OC003 的可测部分）：《卜筮正宗》源L3649 逐字「功名以官鬼为官星，
    # 宅以鬼为祸害」——该书以鬼为宅之祸害，故问「家宅」这一问法取官鬼。
    # 与《易隐》源L1338 逐字「父母为房屋」分轨：易隐那一例的问句是「虑火灾」、不含「宅」字，
    # 仍由关系法则「宅/房/屋→父母」命中，两轨在现有案例集里互不重叠（实测降 0 例）。
    # 本条只收「家宅」整词，不改「宅」「房」「屋」三键——那三个键还担着宅舍本体与火灾之义。
    # 实测（712 批）：BZ1041 取用 0→12、应期 3→11，全库 strict 77.8→78.0，逐例升 1 降 0。
    if "家宅" in combined:
        return _layer("家宅→官鬼", "官鬼", "家宅")

    # 「X为Y…」句式（第六九二批）：Y 才是所问对象，X 是占者。书证同上条（占谁就以谁的六亲为用）；
    # 「父为子择媳」里「父」是占者、「子／媳」是晚辈（BZ035 实测引擎取占者父母@巳，而卦中无巳——
    # 既取错类别也取错支）。同族先例：686 批「X卜Y」、690 批「父占女」。
    for _k in ("父", "母", "兄", "弟", "妻", "夫"):
        if any((_k + "为" + _j) in combined
               for _j in ("子", "女", "媳", "婿", "孙", "侄", "甥")):
            return _layer("X为晚辈→子孙", "子孙")

    # 索还的是钱时，称谓说明欠款人，不能直接把问款项改成问亲友本人。
    # 《增删卜易》源L3154「兄弟爻持世，索财不予」「应财生世，定怀忠」。
    if context.get("payer") or context["focus"] == "偿债能力":
        return _layer("按所偿钱款取妻财", _QUESTION_USE_GOD_MAP["钱"])
    if context["focus"] == "款项收回" and context.get("use_key") == "讨债":
        return _layer("索还款项→妻财", _QUESTION_USE_GOD_MAP["讨债"])
    # 《增删卜易》1458 行，问对方肯否配合与问钱款到账分开。
    if context.get("use_key") == "对方履约":
        return _layer("问对方配合→应爻", "应爻")
    if context["focus"] in ("取回物品", "归还物品") and not context.get("use_key"):
        return "世爻", {"source": "兜底", "label": "物类未明", "keys": []}
    if context["focus"] in ("购买衣物", "购买车船", "购买动物", "求购珠宝", "取回物品", "归还物品", "物品交付", "买卖获利"):
        key = context["use_key"]
        return _layer(f"{context['focus']}按「{key}」取用", _QUESTION_USE_GOD_MAP[key])

    # --- 原书明写的取用法则优先（带引文可核；《增刪卜易·用神章》"占父母弟兄取用神者
    #     皆在用神章內詳之"——关系定了用神就定了，不该由现代问法词典猜） ---
    rule = _match_use_god_rule("男家占婚" if bride else patient or combined)
    if rule:
        return rule["use_god"], {"source": "法则", "label": "关系优先法则",
                                 "book": rule.get("source") or "",
                                 "citation": rule.get("citation", ""),
                                 "keys": list(rule.get("trigger") or [])}

    if partner:
        key = PARTNER_KEYS[partner]
        return _layer(f"现代关系称谓「{partner}」按「{key}」取用", _QUESTION_USE_GOD_MAP[key])
    if context["scenario"] == "marriage":
        # 《增刪卜易》男女两家取用不同。未交代所问对象的现代问法不能默认为男占。
        if any(w in combined for w in ("女问", "女测", "女方问", "我是女", "女生问", "女占")):
            return _layer("女问婚恋→官鬼", _QUESTION_USE_GOD_MAP["丈夫"])
        if any(w in combined for w in ("男问", "男测", "男方问", "我是男", "男生问", "男占")):
            return _layer("男问婚恋→妻财", _QUESTION_USE_GOD_MAP["女友"])
        if any(w in combined for w in ("复合", "前任", "感情", "分手", "相亲", "表白", "挽回", "恋爱", "伴侣")):
            return "世爻", {"source": "兜底", "label": "婚恋称谓未明", "keys": []}

    # --- 特殊优先级覆盖（高于 _QUESTION_USE_GOD_MAP 中的映射） ---
    # 提到具体人（父亲/母亲/儿子/女儿等）时，以该人为用神，优先级高于"出行→世"
    if any(k in combined for k in ("父亲", "母亲", "爸爸", "妈妈", "爹", "娘", "祖父", "祖母", "岳父", "岳母", "公公", "婆婆",
                                    "老人", "长辈", "长者", "老汉", "老太太")):
        return _layer("尊长称谓→父母", "父母")
    if any(k in combined for k in ("儿子", "女儿", "孩子", "孙子", "孙女", "儿媳", "女婿")):
        return _layer("晚辈称谓→子孙", "子孙")
    # 久病占取世爻为用（书名归属《卜筮正宗》，该书原文未入库——覆盖层不挂逐字引文）
    if "久病" in combined:
        return _layer("久病→世爻", "世爻")
    # 自占病（第二九四批）：无六亲主体的纯占病默认自占 → 世爻为用。书证三处
    # （dz 底本逐字）：《增删卜易》源L17「占病者如自占病，若得世爻旺相或日月动爻
    # 生合世爻」、源L436「自占吉凶者以世爻为用神」、源L561「自占病世爻亥水为用
    # 神」。占病取用有书内双轨（问吉凶重世爻旺衰／问愈期重子孙医药，dz L17 总纲
    # 并提），引擎按通则句取世爻为主用，双轨歧义登记在 data/rules/open_conflict.json
    # 的 OC001（696 批建表——此前注释许诺的「裁决表」长期不存在）。
    # 须置于
    # question_category 精确匹配（疾病→官鬼）之前——category 层会先行截走。
    # 带主体词的占病（父病/妻病/子病…）与代占（某人/他人）由关系法则与词典
    # 按六亲取用，不经此层。
    if "病" in combined and not any(
        k in combined for k in ("父亲", "母亲", "父病", "母病", "妻", "子病", "孙",
                                 "兄", "夫", "仆", "奴", "婢", "岳", "翁", "媳", "婿",
                                 "他人", "他占", "某人", "别人") + (
                    # 631 批：晚辈称谓（女儿／孩子／儿子…）与「女病／儿病／幼」同属「有人称主体」，
                    # 旧表只列了「子病／孙」，于是「女病」「孩子病」被当成自占病退成世爻——
                    # 书（《增刪卜易》「如占子孫﹐取子孫為用神」）规定占子孙以子孙为用，与自占病不同轨。
                    ("女儿", "孩子", "儿子", "孙女", "儿病", "女病", "幼", "媳病", "婿病")
                    if __check631() else ()
                )
    ):
        return _layer("自占病→世爻", "世爻")
    if context["focus"] == "出行":
        return _layer("出行行人→世爻", "世爻", "出行")
    # 633 批：交疏之人占以应爻为用——《卜筮正宗》源L2888 逐字
    # 「凡卜至交朋友，以兄弟用，今卜交疏之人当以应爻为用」。置于 category 精确匹配之前：
    # 该案 category 落「行人/归期」会被词典的六亲键截走，取不到应爻。
    if _ying_on() and any(k in combined for k in ("交疏", "泛交", "泛泛之交", "疏遠之人", "疏远之人")):
        return _layer("交疏之人→应爻", "应爻")
    # 出行/行人占取世爻为用（仅当没有提到具体人时生效；出行章"世為出行人"见层引文表）
    if "行人" in combined:
        return _layer("出行行人→世爻", "世爻", "出行")

    # 「在任」不在此处统一取用（第六八七批试过、判负回退）：《易隐》YI024「占在任安否」以
    # 父母（印）为用（断语「丑印化入辰墓」），而《增刪卜易》ZD151「在任平安否」以世为自身
    # （基准 use_god_note「在任平安断自身=世」）——两书体例分歧，且「安否」在两书通用、
    # 字面无判别词。加「在任→父母」实测 ZD151 66/66→11/66（净负 1 降 0 升），故回退。
    # 火灾取父母为用（第六八七批）——《易隐》源L1338 逐字「父母为房屋，必是火起，延烧及邻家也」
    # 房屋为父母，故占火灾以父母为用神。旧引擎在「虑火灾」上退成世爻（YI007 实测）。
    # 全库仅此 1 例，读数不动属预期（该例无取用基准）。
    if any(k in combined for k in ("火灾", "火災", "失火", "遭火", "火厄")):
        return _layer("火灾→父母", "父母")
    # 「占坟」不在此处另立取用（第六八七批试过、判负回退）：《易隐》源L1513「占坟喜官鬼旺静，今有气而动」以官鬼为亡人，
    # 而《增刪卜易》源L3609「世为穴也，世宜旺相」以世为穴（上方 296 批的坟茔丧葬→世爻才是现行体例，
    # WS049／WS050 两案实案支撑）。两书体例冲突、问面占坟茔无法判别，属需拍板的 A 类（见 closed_levers）。
    # 「坟茔丧葬→世爻」才是现行体例，WS049/WS050 两案实案支撑）。两书体例冲突、
    # 问面「占坟茔」无法判别，属需求拍板的 A 类（见 closed_levers）。


    # 功名占取官鬼为用（原书驳"子动反为用"仍看官爻，引文见层引文表；优先级高于考试/学业→父母）
    if "功名" in combined:
        return _layer("功名→官鬼", "官鬼", "功名")

    # 精确匹配优先
    if question_category in _QUESTION_USE_GOD_MAP:
        return _QUESTION_USE_GOD_MAP[question_category], {
            "source": "词典", "label": "", "citation": "", "keys": [question_category]}

    # 特殊复合语义（高优先级覆盖）：语境歧义消解
    # "见贵求财"：主体是"见贵"（求官）而非"求财" → 官鬼
    if "见贵" in combined and "求财" in combined:
        return _layer("见贵求财→官鬼", "官鬼", "见贵")
    # "占子病"/"子病"/"痘症"系列：直接取子孙为用神
    # （痘疹=儿科传染病，占痘即占孩子病——ZD029「子痘症」expected 子孙巳火；
    #   全库仅此一例含「痘」，痘是儿科专属词，无地支/卦名歧义）
    if "占子病" in combined or ("子病" in combined) or "痘" in combined:
        return _layer("占子病/痘症→子孙", "子孙", "占子")
    # 胎孕：以子孙为胎息，优先于句中「妻」
    if context["focus"] == "胎产" or any(k in combined for k in ("孕", "胎儿", "胎息", "胎安", "分娩", "生产儿")):
        return _layer("胎孕→子孙", "子孙", "胎孕")
    # 久病/自身/自占病：以世爻为己身（自占病无主体判定已上移至覆盖层区，见前）
    if any(k in combined for k in ("久病", "自占病", "自身", "自测")) or (
        "病" in combined and any(k in combined for k in ("半年", "多月", "已久", "沉重"))
    ):
        return _layer("自占/久病→世爻", "世爻")
    # 科举功名：文书父母为主用（官鬼为录取参考，双用神）
    if any(k in combined for k in ("科举", "中第", "考试", "功名", "学业", "文书领取", "候文书")):
        return _layer("科举文书→父母", "父母", "文书")
    # 官司：官鬼为官方
    if any(k in combined for k in ("官司", "官非", "诬告", "诉讼", "官事")) and "师尊" not in combined:
        return _layer("司法官讼→官鬼", "官鬼")

    # 按类别统计匹配关键词数和优先级得分
    # 六亲 → [(category, matched_weight)]
    category_scores = {}
    # 记录每个类别首次出现位置（用于同分时的优先判断）
    category_first_pos = {}
    matched_pairs: list[tuple[str, str]] = []

    # 核心用神关键词加权
    # 注意：单字"财"/"官"容易在复合词中误匹配（如"见贵求财"中的财），已在特殊语义层处理
    CORE_USE_GOD_KEYWORDS = {"仆", "奴", "婢", "婚", "父", "兄",
                              "妻", "失", "疾病", "官事", "功名", "行人", "买卖",
                              "雇佣", "占仆", "占奴", "桑叶", "价格",
                              "求财", "求官", "见贵"}
    GENERIC_KEYWORDS = {"回", "何时", "何日", "归来", "何时愈", "何日愈", "成否",
                        "吉凶", "结局", "有否", "可得", "冲中逢合", "六合卦", "逢冲",
                        # 天干地支单字（避免在日期串中误匹配）
                        "子", "亥", "酉", "戌", "巳", "未", "申", "辰", "卯", "午", "寅", "丑",
                        "甲", "乙", "丙", "丁", "戊", "己", "庚", "辛", "壬", "癸",
                        # 单字多义词降权（跨语境易误匹配）
                        "财", "官",
                        # 其他弱关联/高频误匹配词
                        "归", "见", "贵", "日", "月", "时"}

    for keyword, relation in _QUESTION_USE_GOD_MAP.items():
        if relation == "应爻" and not _ying_on():
            continue  # 633 批开关：应爻类别关闭时该键不参与（否则取到无位置类别）
        if keyword in combined:
            matched_pairs.append((keyword, relation))
            # 关键词越长越具体，得分越高
            weight = len(keyword) ** 2
            if keyword in CORE_USE_GOD_KEYWORDS:
                weight *= 3
            elif keyword in GENERIC_KEYWORDS:
                weight *= 0.3
            if relation not in category_scores:
                category_scores[relation] = 0
                category_first_pos[relation] = combined.index(keyword)
            category_scores[relation] += weight

    # 有据优先：同一问句里若已命中**带古籍逐字引文**的键，则纯推断键（何日／何时／归来…「弱时间键」族，
    # basis.kind=inference）不再参与定用神——书上从不以疑问时间词取用。修「占何日雨」被「何日」
    # 定成子孙之误（《增删卜易》源L1953 逐字「占雨用父爻，占晴用子孙爻、财爻」，第七十二批）。
    _cited = [(k, rel) for k, rel in matched_pairs
              if (_QUESTION_USE_GOD_BASIS.get(k) or {}).get("kind") == "citation"]
    # 明确的有据整词优先。只有宽泛单字、时间词或推断词时，才用问法补足语境。
    key = context.get("use_key")
    if key and key not in combined and not any(len(k) > 1 and k not in GENERIC_KEYWORDS for k, _ in _cited):
        return _layer(f"现代问法「{context['focus']}」按「{key}」取用", _QUESTION_USE_GOD_MAP[key])
    if _cited:
        category_scores = {}
        category_first_pos = {}
        matched_pairs = []
        for keyword, relation in _cited:
            weight = len(keyword) ** 2
            if keyword in CORE_USE_GOD_KEYWORDS:
                weight *= 3
            elif keyword in GENERIC_KEYWORDS:
                weight *= 0.3
            matched_pairs.append((keyword, relation))
            if relation not in category_scores:
                category_scores[relation] = 0
                category_first_pos[relation] = combined.index(keyword)
            category_scores[relation] += weight

    if category_scores:
        max_score = max(category_scores.values())
        # 获取所有最高分的类别
        candidates = [cat for cat, s in category_scores.items() if s == max_score]
        if len(candidates) == 1:
            got = candidates[0]
        else:
            # 同分时，选择在问题中出现位置最靠前的（即更早被提及=更核心主题）
            got = min(candidates, key=lambda c: category_first_pos[c])
        deciding = [k for k, rel in matched_pairs if rel == got]
        return got, {"source": "词典", "label": "", "citation": "", "keys": deciding}

    # 默认：自测 → 世爻
    return "世爻", {"source": "兜底", "label": "", "citation": "", "keys": []}


def _determine_use_god_category(question_category: str, question_text: str) -> str:
    """（薄包装）取用神类别；决策与来源标签一并返回的版本见 _decide_use_god。"""
    return _decide_use_god(question_category, question_text)[0]



def _ying_on() -> bool:
    """633 批开关：YI_YING_YAO=0 时关闭「应爻」用神类别（回落到六亲取用）。"""
    import os as _os633
    return _os633.environ.get("YI_YING_YAO", "1") != "0"


def _find_use_god_positions(
    yao_lines: list[dict],
    use_god_category: str,
    palace_element: str,
    month_branch: str,
    empty: list[str],
) -> list[dict]:
    """
    在卦中查找用神所在位置。
    处理用神两现或多现的情况，返回候选列表。
    """
    if use_god_category == "世爻":
        # 世爻为用
        for yao in yao_lines:
            if yao.get("is_world"):
                return [{
                    "position": yao.get("position"),
                    "name": _pos_to_name(yao.get("position", 0)),
                    "earthly_branch": yao.get("earthly_branch", ""),
                    "element": _branch_element(yao.get("earthly_branch", "")),
                    "is_moving": yao.get("is_moving", False),
                    "is_empty": yao.get("earthly_branch", "") in empty,
                    "is_month_break": _is_chong(yao.get("earthly_branch"), month_branch),
                    "reason": "世爻为用",
                }]
        return []

    if use_god_category == "应爻" and _ying_on():
        # 633 批：应爻为用（镜像世爻）——《卜筮正宗》世应论用神第二「世为自己，应作他人」；
        # 书案 BZ0632 逐字「今卜交疏之人当以应爻为用」。仅有明确「以应爻为用」的问法落到此处。
        from yishu_core.najia import response_position as _resp_pos
        wpos = next((y.get("position") for y in yao_lines if y.get("is_world")), None)
        rpos = _resp_pos(wpos) if wpos else None
        for yao in yao_lines:
            if yao.get("position") == rpos:
                return [{
                    "position": yao.get("position"),
                    "name": _pos_to_name(yao.get("position", 0)),
                    "earthly_branch": yao.get("earthly_branch", ""),
                    "element": _branch_element(yao.get("earthly_branch", "")),
                    "is_moving": yao.get("is_moving", False),
                    "is_empty": yao.get("earthly_branch", "") in empty,
                    "is_month_break": _is_chong(yao.get("earthly_branch"), month_branch),
                    "reason": "应爻为用",
                }]
        return []

    # 普通六亲查找
    positions = []
    for yao in yao_lines:
        if yao.get("six_relation") == use_god_category:
            branch = yao.get("earthly_branch", "")
            positions.append({
                "position": yao.get("position"),
                "name": _pos_to_name(yao.get("position", 0)),
                "earthly_branch": branch,
                "element": _branch_element(branch),
                "is_moving": yao.get("is_moving", False),
                "is_empty": branch in empty,
                "is_month_break": yao.get("is_month_break", False),
                "is_at_month": branch == month_branch,
                "reason": "",
            })

    # 635 批：变爻见用神——《卜筮正宗》源L1005「如卦中变爻见有用神及卦身者，已有用神不必再查伏」、
    # 源L1006「此论变出卯财时便以卯木妻财为用神」。动爻变出之六亲若是用神类别，该变出之支即为一候选
    # （书案 BZ0942「世化申金父母用神生世」，取申而不取本卦静爻父母酉）。
    import os as _os635
    _wpos635 = next((y.get("position") for y in yao_lines if y.get("is_world")), None)
    # 前提：本卦用神不多现（候选 ≤1）。HO011 书断「父母丑未两现，取临月/得势者」，
    # 并未把世化出的戌也算一个用神——化出用神只在「本卦仅一见」时才补进来。
    _base_cnt635 = len(positions)
    if _os635.environ.get("YI_HUA_CHU_YONGSHEN", "1") != "0":
        for yao in yao_lines:
            if not yao.get("is_moving"):
                continue
            # 收窄（635 批 A/B）：只认「世爻化出用神」——书句本身是「世化申金父母用神生世」；
            # 放开到任何动爻的变出用神，全库 2 升 8 降（ZS008/HO001/HO008/HO011/BZ0491/WS003/WS040/ZD194），净负。
            if _base_cnt635 > 1:
                continue
            if yao.get("position") != _wpos635:
                continue
            if yao.get("changed_six_relation") != use_god_category:
                continue
            cb = yao.get("changed_branch") or yao.get("changed_earthly_branch") or ""
            if not cb:
                continue
            # 再收窄：还须「变出之支生世」（书句「世化申金父母用神生世」＝回头生）。
            # 只到「世化用神」仍 2 升 2 降且 HO011／WS040 方向翻转，判负。
            _wb = next((y.get("earthly_branch") for y in yao_lines if y.get("is_world")), "")
            from yishu_core.symbols import SHENG_CYCLE as _SC635
            if _SC635.get(BRANCH_ELEMENTS.get(cb)) != BRANCH_ELEMENTS.get(_wb):
                continue
            positions.append({
                "position": yao.get("position"),
                "name": _pos_to_name(yao.get("position", 0)),
                "earthly_branch": cb,
                "element": _branch_element(cb),
                "is_moving": False,
                "is_empty": cb in empty,
                "is_month_break": _is_chong(cb, month_branch),
                "is_at_month": cb == month_branch,
                "reason": "化出用神",
                "huachu": True,
            })

    # 用神筛选（《卜筮正宗》）：不做任何预过滤，全部候选交排序层统一决策。
    # 说明（P0-3 修正）：
    #   1) 旬空逢日冲则"填实"有力，动而空须出空方应——空亡候选不可剔除；
    #   2) 旺相静爻逢日冲为暗动，可能优于明动而空的候选；
    #   3) 应位/世位用神在古籍断法中权重极高。
    return positions


def _find_relation_positions(
    yao_lines: list[dict],
    target_element: str,
    palace_element: str,
) -> list[dict]:
    """查找指定五行（对应某六亲）在卦中的位置"""
    if not target_element:
        return []

    result = []
    for yao in yao_lines:
        branch = yao.get("earthly_branch", "")
        if _branch_element(branch) == target_element:
            result.append({
                "position": yao.get("position"),
                "name": _pos_to_name(yao.get("position", 0)),
                "earthly_branch": branch,
                "six_relation": yao.get("six_relation", ""),
                "six_spirit": yao.get("six_spirit", ""),
                "is_moving": yao.get("is_moving", False),
                "is_empty": yao.get("is_empty", False),
            })
    return result


def _element_to_relation(element: str, palace_element: str) -> str:
    """五行转六亲"""
    return get_relation_from_element(element, palace_element)


def _branch_to_relation(branch: str, palace_element: str) -> str:
    """根据地支五行确定六亲"""
    return get_relation_from_element(_branch_element(branch), palace_element)


def _check_fu_cang(
    r: dict,
    use_god_category: str,
    palace_element: str,
) -> dict | None:
    """
    检查伏藏：用神不现时，从本宫首卦查找伏神位置。
    《黄金策》：「用神伏藏，查伏于何爻之下」
    """
    hex_info = safe_get(r, "original_hexagram", default={})
    yao_lines = safe_get(hex_info, "yao_lines", default=[])
    palace = safe_get(hex_info, "palace", default="")

    if not palace or not yao_lines:
        return None

    # 获取本宫首卦名
    first_hex_name = get_palace_first_hexagram(palace)
    if not first_hex_name:
        return None

    # 获取本宫首卦的地支排列
    trigrams = HEXAGRAM_TRIGRAMS.get(first_hex_name)
    if not trigrams:
        return None

    upper_name, lower_name = trigrams
    first_hex_branches = NAJIA_BRANCHES[lower_name]["inner"] + NAJIA_BRANCHES[upper_name]["outer"]

    # 查找本宫首卦中对应用神的六亲位置
    target_positions = []
    for idx, branch in enumerate(first_hex_branches):
        relation = get_relation_from_element(_branch_element(branch), palace_element)
        if relation == use_god_category:
            pos = idx + 1
            target_positions.append({
                "position": pos,
                "name": _pos_to_name(pos),
                "branch": branch,
                "element": _branch_element(branch),
            })

    if not target_positions:
        return None

    # 对于每个伏神位置，检查飞神
    results = []
    for target in target_positions:
        pos = target["position"]
        # 获取当前卦对应位置的数据（飞神）
        fei_shen = None
        for yao in yao_lines:
            if yao.get("position") == pos:
                fei_shen = {
                    "position": pos,
                    "branch": yao.get("earthly_branch", ""),
                    "six_relation": yao.get("six_relation", ""),
                    "element": _branch_element(yao.get("earthly_branch", "")),
                }
                break

        # 本层不判伏神得出与否（旧占位 `can_emerge = True` 恒真且被下游当真值读，
        # 是缺陷 C 的病灶之一，2026-10-09 删除）。真实判据唯一来源：
        # classical_enhancements._evaluate_hidden_spirit_emergence →
        # advanced_analysis.hidden_spirit_analysis.details[].can_emerge；
        # 消费方（step3/step5/timing/narrate）一律从那份结构值读。
        results.append({
            "fu_shen": target,
            "fei_shen": fei_shen,
            "position": pos,
        })

    return {
        "palace_first_hexagram": first_hex_name,
        "results": results,
    }


def _detect_wild_crane_reverse(use_god_positions, empty_branches):
    """野鹤反法结构检测（《增刪卜易》用神两现章，源 L1396「用神两现，如占父母卦中两爻父母者是也」）。**只标象、不打分、不改用神主判**。

    古法（源L1396 上段）：「舍其休囚，用其旺相，舍其静爻，而用动爻，舍其月破，
    而用不破，舍其旬空，用其不空，舍其被伤，用其不伤。」——即取旺/动/不破/不空者。

    反法（源L1396 下段逐字）：「得其验者，应乎旬空月破，舍其不空，而用旬空，
    舍其不破，而用月破。」——即两现中有一空/破而另一不空/不破时，
    反取空/破者。本函数仅**检测是否触发反法条件**，不改主判选择。

    返回 {triggered, candidates, reversed_choice, classical_quote}。
    triggered 只表示「结构上是否满足反法适用前提」，不含吉凶判断。
    """
    classical = (
        "用神两现，如占父母卦中两爻父母者是也。舍其休囚，用其旺相，舍其静爻，而用动爻，"
        "舍其月破，而用不破，舍其旬空，用其不空，舍其被伤，用其不伤。此古法也。"
        "得其验者，应乎旬空月破，舍其不空，而用旬空，舍其不破，而用月破。"
    )
    out = {"triggered": False, "candidates": [], "reversed_choice": None, "classical_quote": classical}
    if not use_god_positions or len(use_god_positions) < 2:
        return out

    # 检测是否有「一空/一不空」或「一破/一不破」结构
    has_empty_one = any(p.get("is_empty") for p in use_god_positions)
    has_non_empty = any(not p.get("is_empty") for p in use_god_positions)
    has_break = any(p.get("is_month_break") for p in use_god_positions)
    has_non_break = any(not p.get("is_month_break") for p in use_god_positions)

    triggered = (has_empty_one and has_non_empty) or (has_break and has_non_break)
    if not triggered:
        return out

    out["triggered"] = True
    candidates_info = []
    for p in use_god_positions:
        flags = []
        if p.get("is_empty"):
            flags.append("旬空")
        if p.get("is_month_break"):
            flags.append("月破")
        candidates_info.append({
            "position": p.get("position"),
            "name": p.get("name", ""),
            "branch": p.get("earthly_branch", ""),
            "flags": flags,
        })
    out["candidates"] = candidates_info
    # 反法取舍：取空/破者
    for p in use_god_positions:
        if p.get("is_empty") or p.get("is_month_break"):
            out["reversed_choice"] = {
                "position": p.get("position"),
                "name": p.get("name", ""),
                "branch": p.get("earthly_branch", ""),
                "reason": "舍不空而用旬空，舍不破而用月破（野鹤反法）",
            }
            break
    return out


__all__ = [
    "step2_identify_use_god",
    "_use_god_rules",
    "_strip_hex_names",
    "_strip_chart_tail",
    "_match_use_god_rule",
    "_use_god_basis",
    "_decide_use_god",
    "_determine_use_god_category",
    "_find_use_god_positions",
    "_find_relation_positions",
    "_element_to_relation",
    "_branch_to_relation",
    "_check_fu_cang",
    "_detect_wild_crane_reverse",
]
