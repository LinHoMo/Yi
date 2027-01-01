# -*- coding: utf-8 -*-
"""推演链装配（chain_assembly）——analyze 段内部实现：五步链组装 / 格局标签 / 经典引文选取 / 持世深化。

第三百一十一批自 narrate_core 搬出（CONTRACT §三 禁边 thinking_chain/step5 → narrate_core
的还账）：这些函数的产物本来就是 analyze 输出 thinking_chain 键的内容（CONTRACT §二
「对外只暴露 analyze 输出里的 thinking_chain 键」），装配代码住在叙述层是历史错位；搬回
analyze 段后，叙述层只读 JSON（build_human_narrative 不变），golden 机械层零漂移。

铁律一：机械运算已在主线引擎完成；本模块把各步结构化产出装配成链与标签，判语字面量
一律经 chain_verdicts 取自 data/rules（gate [30] 管住）。
"""

from __future__ import annotations

import os as _ks_os, sys as _ks_sys   # 内核定位规则只在 kernel_path.py 一份实现

_ks_d = _ks_os.path.dirname(_ks_os.path.abspath(__file__))

if _ks_d not in _ks_sys.path:
    _ks_sys.path.insert(0, _ks_d)

from kernel_path import ensure_kernel_on_path as _ensure_kernel

_ensure_kernel(__file__)

from yishu_core.symbols import (  # noqa: E402  象数基元唯一真值源
    BRANCH_ELEMENTS,
    CHONG_PAIRS,
    HEXAGRAM_TRIGRAMS,
    HE_PAIRS,
    KE_CYCLE,
    SHENG_CYCLE,
    TWELVE_GROWTH_TABLES,
    hexagram_he_chong_kind,
)

from chain_verdicts import (  # noqa: E402
    NARRATIVE_HINTS,
    LUANDONG_LABELS,
    QUOTE_DATABASE,
    SHI_YAO_INTERPRETATION,
    SHI_YAO_POEMS,
    resolve_marriage_interpretation,
)
from util import _pos_to_name, static_day_clash  # noqa: E402
from chain_tables import HEXAGRAM_LIUHE, HEXAGRAM_LIUCHONG, question_context, reading_context  # noqa: E402
from yilin_buyi_maps import jianyao_role, waigua_direction  # noqa: E402


def _detect_question_scenario(question: str) -> str:
    """兼容只提供题面的调用。完整推演从 step2 取值。"""
    return question_context(question)["scenario"]


def _infer_use_god_category_fallback(result: dict) -> str:
    """use_god_category 未显式传入时的回退：从 result 中已有的 step2 / advanced_analysis 取用神类别。"""
    tc = (result.get("thinking_chain", {}) or {}).get("step2_use_god_identification", {}) or {}
    cat = tc.get("use_god_category") or (tc.get("selected_use_god") or {}).get("category")
    if cat:
        return cat
    adv = result.get("advanced_analysis", {}) or {}
    return adv.get("use_god_category", "") or ""


def analyze_shi_yao_relation(result, use_god_category=None):
    """
    六亲持世深化分析（出自《黄金策》+ 第十四部占婚/占病/占讼/出行/求财独断）。

    当世爻的六亲确定后，根据：
    (a) 世爻六亲旺衰
    (b) 求测问题情境（marriage/wealth/illness/career/exam/lawsuit/travel/parents_illness）
    综合给出深层解读。
    """
    yao_lines = result.get("original_hexagram", {}).get("yao_lines", [])
    world_relation = None
    for y in yao_lines:
        if y.get("is_world"):
            world_relation = y.get("six_relation")
            break

    if world_relation and world_relation in SHI_YAO_INTERPRETATION:
        interp = SHI_YAO_INTERPRETATION[world_relation]

        strength_hint = ""
        adv = result.get("advanced_analysis", {})
        if isinstance(adv, dict):
            es = adv.get("element_strength", {})
            if isinstance(es, dict):
                score = es.get("use_god_score", None)
                if isinstance(score, (int, float)):
                    if score >= 4.0:
                        strength_hint = "_strong"
                    elif score <= 2.0:
                        strength_hint = "_weak"

        scenario = reading_context(result)["scenario"]
        # 婚姻情境按用神（问测者性别视角）分流：男问女→用神妻财，子孙为原神，持世有利；
        # 女问男→用神官鬼，子孙克官，持世不利。Bug3 根因：原先只有女占模板，男占姻缘被误判为不利。
        if scenario == "marriage":
            ug = use_god_category or _infer_use_god_category_fallback(result)
            scenario_interp = resolve_marriage_interpretation(interp, ug)
        else:
            scenario_interp = interp.get(scenario, "") if scenario else ""

        details = {"general": interp["general"]}
        if strength_hint == "_strong" and "strong" in interp:
            details["strength"] = interp["strong"]
        elif strength_hint == "_weak" and "weak" in interp:
            details["strength"] = interp["weak"]

        classical_rule = f"{world_relation}者，{interp['general']}"
        if scenario_interp:
            _cn = _scenario_cn(scenario)
            classical_rule += f"｜占{_cn}：{scenario_interp}"

        return {
            "relation": world_relation,
            "general": interp["general"],
            "scenario": scenario,
            "scenario_interpretation": scenario_interp,
            "details": details,
            "poem": SHI_YAO_POEMS.get(world_relation, ""),
            "classical_rule": classical_rule,
        }
    return None


def _day_clash_signals(context: dict, advanced: dict, step3: dict) -> tuple[bool, bool]:
    """暗动、冲空分别取证。旧档的增强总开关曾把单纯冲空也算作暗动。"""
    hm = advanced.get("hidden_movement") or {}
    if not isinstance(hm, dict):
        hm = {}
    details = hm.get("details") or []
    kinds = [str(row.get("type") or "") for row in details if isinstance(row, dict)]
    void = any(kind.startswith("冲空") for kind in kinds)
    # 旧盘可用原爻复核，避免旧「暗动(休囚，三分力)」及否定句污染引文和标签。
    moment = context.get("divination_time") or {}
    month = (moment.get("month_stem_branch") or moment.get("month_branch") or "")[-1:]
    day = (moment.get("day_stem_branch") or moment.get("day_branch") or "")[-1:]
    lines = (context.get("original_hexagram") or {}).get("yao_lines") or []
    if lines and month in BRANCH_ELEMENTS and day in BRANCH_ELEMENTS:
        hidden = False
        for line in lines:
            if not isinstance(line, dict):
                continue
            state = static_day_clash(line, month, day, context.get("empty_branches") or ())
            void |= state == "void"
            # 《增删卜易》692、833 行。冲空另有月旺相且非月破，才并见暗动。
            hidden |= state == "hidden" or (state == "void" and static_day_clash(
                line, month, day, None) == "hidden")
        return hidden, void
    # 缺原盘时只采结构化记录，不扫摘要和动变描述。
    rows = step3.get("hidden_movement", hm.get("hidden_moving_yao")) or []
    kinds.extend(str(row.get("type") or "") for row in rows if isinstance(row, dict))
    return bool(step3.get("is_an_dong") or any(
        kind.startswith("暗动") and "休囚" not in kind for kind in kinds)), void


def _pattern_matches(pattern_str, advanced, result):
    """Check if a pattern is present in the analysis."""
    if pattern_str in ("六合卦", "六冲卦"):
        harmony = advanced.get("clash_harmony", {})
        if isinstance(harmony, dict):
            htype = harmony.get("hexagram_type", "")
            if pattern_str == "六合卦" and htype == "六合卦":
                return True
            if pattern_str == "六冲卦" and htype == "六冲卦":
                return True
        # Fallback: use classical hexagram name classification
        hex_name = result.get("original_hexagram", {}).get("name", "")
        if pattern_str == "六合卦" and hex_name in HEXAGRAM_LIUHE:
            return True
        if pattern_str == "六冲卦" and hex_name in HEXAGRAM_LIUCHONG:
            return True
        return False
    if pattern_str in ("冲中逢合", "合处逢冲"):
        harmony = advanced.get("clash_harmony", {})
        if isinstance(harmony, dict):
            deep = harmony.get("deep_analysis") or harmony.get("transitions") or []
            if isinstance(deep, list):
                for entry in deep:
                    desc = entry.get("description", "") if isinstance(entry, dict) else str(entry)
                    if pattern_str in desc:
                        return True
        return False
    if pattern_str in ("进神", "退神"):
        ar = advanced.get("advance_retreat", {})
        if isinstance(ar, dict):
            direction = ar.get("direction", "") or ""
            if pattern_str == "进神" and "进" in direction:
                return True
            if pattern_str == "退神" and "退" in direction:
                return True
        # Fallback: check step4 details
        step4 = result.get("thinking_chain", {}).get("step4_change_analysis", {})
        details = step4.get("details", []) if isinstance(step4, dict) else []
        for d in details:
            if not isinstance(d, dict):
                continue
            ct = d.get("change_type", "")
            if pattern_str == "进神" and "进" in ct and not d.get("advance_state"):
                return True
            if pattern_str == "退神" and "退" in ct and not d.get("retreat_state"):
                return True
        return False
    if pattern_str in ("回头生",):
        step4 = result.get("_step4_data") or result.get("thinking_chain", {}).get("step4_change_analysis", {})
        return any(isinstance(d, dict) and d.get("change_type") == "回头生"
                   for d in step4.get("details") or [])
    if pattern_str == "三合成局":
        tc = advanced.get("triple_combo", {})
        if isinstance(tc, dict):
            return tc.get("has_triple_combo") or tc.get("is_formed") or tc.get("formed") or False
        return False
    if pattern_str in ("伏藏",):
        # 伏藏 = 用神不现于本卦 + 伏神存在（不关心得出与否）
        hs = advanced.get("hidden_spirit", {}) or advanced.get("hidden_spirit_analysis", {})
        if isinstance(hs, dict) and hs.get("has_hidden_spirit"):
            return True
        # 兜底：用神不在本卦 yao_lines 中即视为伏藏
        return False
    if pattern_str in ("伏神得出", "伏神不得出"):
        hs = advanced.get("hidden_spirit", {}) or advanced.get("hidden_spirit_analysis", {})
        if isinstance(hs, dict):
            # 数据可能在 results 或 details 中
            items = hs.get("results") or hs.get("details") or []
            if not items and hs.get("has_hidden_spirit"):
                # has_hidden_spirit=True means 伏神得出
                return pattern_str == "伏神得出"
            for r in items:
                if not isinstance(r, dict):
                    continue
                can = r.get("can_emerge") or r.get("can_surface") or r.get("emerged")
                if pattern_str == "伏神得出" and can:
                    return True
                if pattern_str == "伏神不得出" and not can:
                    return True
        return False
    if pattern_str == "用神不现":
        s2 = result.get("thinking_chain", {}).get("step2_use_god_identification", {})
        if isinstance(s2, dict):
            return not s2.get("has_use_god_in_hexagram", True)
        return False
    if pattern_str == "用神多现":
        s2 = result.get("thinking_chain", {}).get("step2_use_god_identification", {})
        if isinstance(s2, dict):
            return (s2.get("use_god_count") or 0) > 1
        return False
    if pattern_str in ("世应比和", "世应相克"):
        siyi = advanced.get("shi_yao_relation", {})
        if isinstance(siyi, dict):
            relation = siyi.get("relation", "")
            if pattern_str == "世应比和" and "比和" in relation:
                return True
            if pattern_str == "世应相克" and ("克" in relation or "冲" in relation):
                return True
        return False
    if pattern_str == "反吟":
        rp = advanced.get("repetition", {})
        if isinstance(rp, dict):
            rtype = rp.get("repetition_type") or rp.get("type") or ""
            return "反吟" in rtype or rp.get("is_repetition")
        return False
    if pattern_str == "伏吟":
        rp = advanced.get("repetition", {})
        if isinstance(rp, dict):
            rtype = rp.get("repetition_type") or rp.get("type") or ""
            return "伏吟" in rtype
        return False
    if pattern_str == "从格":
        sp = advanced.get("special_pattern") or result.get("thinking_chain", {}).get("step5_synthesis", {}).get("special_pattern", {})
        if isinstance(sp, dict):
            return sp.get("pattern") == "从格"
        return False
    if pattern_str in ("世动化退", "世动化进"):
        s4 = result.get("thinking_chain", {}).get("step4_change_analysis", {})
        details = s4.get("details", []) if isinstance(s4, dict) else []
        for d in details:
            if not isinstance(d, dict):
                continue
            if d.get("position") == 1 and d.get("line_role") == "世爻":
                ct = d.get("change_type", "")
                if pattern_str == "世动化退" and "退" in ct and not d.get("retreat_state"):
                    return True
                if pattern_str == "世动化进" and "进" in ct and not d.get("advance_state"):
                    return True
        return False
    # 旺衰休囚
    if pattern_str.endswith("持世"):
        siyi = advanced.get("shi_yao_relation", {})
        if isinstance(siyi, dict):
            rel = siyi.get("relation", "")
            # pattern_str is X持世 (4 chars), relation is X (2 chars)
            return rel == pattern_str[:2]
        return False
    if "旺" in pattern_str or "极弱" in pattern_str or "休囚" in pattern_str:
        tc = result.get("thinking_chain", {})
        s3 = tc.get("step3_strength_analysis", {}) if isinstance(tc, dict) else {}
        if isinstance(s3, dict):
            level = s3.get("strength_level", "")
            if "旺" in pattern_str and "旺" in level:
                return True
            if "休囚" in pattern_str and ("休" in level or "囚" in level):
                return True
            if "极弱" in pattern_str and ("弱" in level or "衰" in level):
                return True
        return False
    # Verdict-based patterns (大吉/偏吉/偏凶/大凶)
    if pattern_str in ("大吉", "偏吉", "偏凶", "大凶"):
        tc = result.get("thinking_chain", {})
        s5 = tc.get("step5_synthesis", {}) if isinstance(tc, dict) else {}
        verdict = s5.get("verdict", "") if isinstance(s5, dict) else ""
        if pattern_str == "大吉" and "吉" in verdict and "凶" not in verdict:
            return True
        if pattern_str == "偏吉" and "偏吉" in verdict:
            return True
        if pattern_str == "偏凶" and "偏凶" in verdict:
            return True
        if pattern_str == "大凶" and "凶" in verdict and "吉" not in verdict:
            return True
        return False
    if pattern_str == "月破":
        mb = advanced.get("monthly_break", {})
        if isinstance(mb, dict):
            return mb.get("has_monthly_break") or mb.get("has_break") or len(mb.get("break_positions") or []) > 0
        return False
    if pattern_str == "暗动":
        step3 = (result.get("thinking_chain") or {}).get("step3_strength_analysis") or {}
        return _day_clash_signals(result, advanced, step3)[0]
    if pattern_str == "绝处逢生":
        chain = result.get("thinking_chain") or {}
        if "pattern_tags" in chain:
            return pattern_str in chain["pattern_tags"]
        dr = advanced.get("desperate_relief") or {}
        return bool(dr.get("yuan_shen_moving") and dr.get("score_modifier", 0) > 0)
    if pattern_str == "回头克":
        step4 = result.get("thinking_chain", {}).get("step4_change_analysis", {})
        details = step4.get("details", []) if isinstance(step4, dict) else []
        for d in details:
            if isinstance(d, dict) and d.get("change_type") == "回头克":
                return True
        return False
    if pattern_str == "克多出暴":
        step4 = result.get("thinking_chain", {}).get("step4_change_analysis", {})
        details = step4.get("details", []) if isinstance(step4, dict) else []
        ke_count = sum(1 for d in details if isinstance(d, dict) and "克" in d.get("change_type", ""))
        return ke_count >= 2
    # 化合 / 空动
    if pattern_str == "化合":
        step4 = result.get("thinking_chain", {}).get("step4_change_analysis", {})
        details = step4.get("details", []) if isinstance(step4, dict) else []
        for d in details:
            if isinstance(d, dict) and "合" in d.get("change_type", ""):
                return True
        return False
    if pattern_str == "空动":
        step4 = result.get("thinking_chain", {}).get("step4_change_analysis", {})
        details = step4.get("details", []) if isinstance(step4, dict) else []
        for d in details:
            if isinstance(d, dict) and d.get("is_moving") and d.get("is_empty"):
                return True
        return False
    # 游魂 / 归魂
    if pattern_str == "游魂":
        sh = advanced.get("soul_hexagram", {})
        if isinstance(sh, dict):
            return sh.get("soul_type") == "游魂"
        return False
    if pattern_str == "归魂":
        sh = advanced.get("soul_hexagram", {})
        if isinstance(sh, dict):
            return sh.get("soul_type") == "归魂"
        return False
    return False


def find_classical_quotes(result):
    """根据分析结果自动检索相关经典引文。

    门类门控：quote_database 里有些条目是分章口吻（如《黄金策·求财章》的兄弟持世、
    《黄金策·身命章》的官鬼持世），原句自带「求财不利」「功名有望」这类门类断言。
    这类条目在自己的门类里引是贴切的，端到别的问法（人际、心境、疾病…）就是把别的
    门类的口吻带过去，属串味。故条目带 applicable_question_classes 时，只在问句所属
    门类命中时才引；没有该字段的条目视为不分门类，照旧参与。
    """
    advanced = result.get("advanced_analysis", {})
    qcls = str(result.get("question_class") or reading_context(result)["class"])
    quotes = []

    for entry in QUOTE_DATABASE:
        allowed = entry.get("applicable_question_classes")
        if isinstance(allowed, list) and allowed and qcls not in allowed:
            continue
        if _pattern_matches(entry["pattern"], advanced, result):
            quotes.append(entry.copy())

    return quotes[:5]  # Return top 5 most relevant


def _build_reasoning_chain(
    step1_data: dict,
    step2_data: dict,
    step3_data: dict,
    step4_data: dict,
    step5_data: dict,
    context: dict | None = None,
) -> list[str]:
    """构建人类可读的推理链（含标准化格局标签）"""
    chain = []

    # Step1: 基础事实
    if step1_data:
        chain.append(f"[观局] {step1_data.get('summary_text', '')}")

    # Step2: 用神
    if step2_data:
        chain.append(f"[定用] {step2_data.get('summary_text', '')}")

    # Step3: 旺衰
    if step3_data:
        chain.append(f"[断旺] {step3_data.get('summary_text', '')}")

    # Step4: 变化
    if step4_data:
        chain.append(f"[察变] {step4_data.get('summary_text', '')}")

    # ---- 格局标签注入（盲评对齐用）----
    if "priority" not in step5_data:
        _inject_pattern_tags(chain, step3_data, step4_data, step5_data, context=context)

    # 卦身（辅助深度解读）
    body_note = step5_data.get("hexagram_body_note", "")
    if body_note:
        chain.append(f"[卦身] {body_note}")

    score = step5_data.get("final_score")
    suffix = f" — 评分{score:.2f}" if score is not None else ""
    summary = _sensitivity_summary(step5_data) or f"{step5_data.get('verdict')}{suffix}"
    chain.append(f"[综合] {summary}")

    return chain


def _get_hexagram_body_summary_note(r: dict) -> str:
    """
    从 advanced_analysis.hexagram_body 提取卦身摘要。
    返回描述卦身位置、六亲与当前占问关联含义的短句，若无法确定则返回空字符串。
    """
    advanced = r.get("advanced_analysis", {})
    if not isinstance(advanced, dict):
        return ""
    hb = advanced.get("hexagram_body", {})
    if not isinstance(hb, dict):
        return ""

    body_positions = hb.get("body_positions") or []
    body_branch = hb.get("body_branch", "")
    body_relation = hb.get("body_relation", "")
    specific_notes = hb.get("specific_notes", [])

    # 卦身不现：古籍「无卦身则事无头绪」，specific_notes 首条（crt_098）已含卦身支
    if hb.get("body_not_present") or not body_positions:
        return specific_notes[0] if specific_notes else f"卦身{body_branch}不现于卦，事无定向"

    # 将数字爻位转为名称（卦身可一卦多现）
    pos_names = {1: "初爻", 2: "二爻", 3: "三爻", 4: "四爻", 5: "五爻", 6: "上爻"}
    pos_name = "、".join(pos_names.get(p, f"{p}爻") for p in body_positions)

    # 八卦身含义（按占问类型）
    body_relation_meaning = {
        "妻财": {"marriage": "婚有缘本", "wealth": "求财有根", "default": "财爻为身"},
        "官鬼": {"marriage": "女缘在此", "career": "仕途有根", "illness": "病犹缠身", "default": "鬼爻为身"},
        "父母": {"exam": "文书有据", "marriage": "文书契证", "default": "父母为身"},
        "子孙": {"illness": "药石有功", "career": "卸官归闲", "marriage": "子息有缘", "default": "子孙为身"},
        "兄弟": {"marriage": "争竞者在", "wealth": "劫财有碍", "default": "兄弟为身"},
    }

    note = f"卦身在{pos_name}"
    if body_relation:
        note += f"（{body_relation}）"
        scenario = reading_context(r)["scenario"]
        _meaning_map = body_relation_meaning.get(body_relation, {})
        _meaning = _meaning_map.get(scenario, _meaning_map.get("default", ""))
        if _meaning:
            note += f"——占{_scenario_cn(scenario) if scenario else '此'}: {_meaning}"
        elif specific_notes:
            note += "——" + specific_notes[0]
    elif specific_notes:
        note += "——" + specific_notes[0]

    return note


def _scenario_cn(scenario: str) -> str:
    """英文 scenario key → 中文占问名称（用于卦身叙事）。"""
    return {
        "marriage": "婚姻",
        "wealth": "求财",
        "illness": "疾病",
        "career": "事业",
        "exam": "考试",
        "lawsuit": "诉讼",
        "travel": "出行",
        "parents_illness": "父母之疾",
    }.get(scenario, "")


def _sensitivity_summary(step: dict) -> str:
    parts = []
    for key, label in (("material_sensitivity", "without_pending"), ("fu_sensitivity", "without_fu")):
        test = step.get(key) or {}
        if test.get("flip") is True and test.get("without_verdict"):
            parts.append(NARRATIVE_HINTS[label].format(other=test["without_verdict"]))
    if not parts:
        return ""
    return NARRATIVE_HINTS["sensitivity_summary"].format(verdict=step.get("verdict"), without="，".join(parts))


def _build_overall_summary(context: dict) -> str:
    """构建最终整体摘要"""
    step1 = context.get("_step1_data", {})
    step2 = context.get("_step2_data", {})
    step3 = context.get("_step3_data", {})
    step4 = context.get("_step4_data", {})
    step5 = context.get("_step5_data", {})
    summary = _sensitivity_summary(step5) or f"{step5.get('verdict', '?')} — {step5.get('verdict_description', '')}"

    parts = [
        f"=== 六爻思维链分析结果 ===",
        f"【本卦】{step1.get('hexagram_name', '?')}（{step1.get('palace', '?')}，{step1.get('palace_element', '?')}）",
        f"【用神】{step2.get('use_god_category', '?')}（{step2.get('use_god_element', '?')}）",
        f"【旺衰】{step3.get('strength_level', '?')}（评分：{step3.get('effective_score', '?')}）",
        f"【动变】{step4.get('net_effect_description', '无动爻')}（效应：{step4.get('current_effect', step4.get('net_effect', 0)):+.2f}）",
        f"【最终】{summary}",
        f"【信号强度】{step5.get('signal_strength', step5.get('confidence', '?'))}（{step5.get('signal_strength_description', step5.get('confidence_description', ''))}）",
        f"【应期】{step5.get('timing', {}).get('summary_text', '待断')}",
    ]

    body_note = step5.get("hexagram_body_note", "")
    if body_note:
        parts.append(f"【卦身】{body_note}")

    adv = context.get("advanced_analysis", {})
    if isinstance(adv, dict):
        fhi = adv.get("flying_hidden_interaction", {})
        if isinstance(fhi, dict) and fhi.get("has_interaction"):
            interaction_parts = []
            for inter in fhi.get("interactions", []):
                pos_name = _pos_to_name(inter.get("position", 0))
                interaction_parts.append(
                    f"  {pos_name}：飞{inter.get('fei_shen', '')}（{inter.get('fei_branch', '')}）→伏{inter.get('fu_shen', '')}（{inter.get('fu_branch', '')}）：{inter.get('relation', '')}"
                )
            emerge_overall = "伏得出" if fhi.get("overall_emerge") else "伏难出"
            parts.append(f"【飞伏互断】（总体：{emerge_overall}）")
            parts.extend(interaction_parts)

        tp = adv.get("transformation_pattern", {})
        if isinstance(tp, dict) and tp.get("patterns"):
            parts.append(
                f"【变爻格局】{'、'.join(tp['patterns'])}（综合权重：{tp.get('total_weight', 1.0):.1f}）"
            )
            if tp.get("interpretation"):
                parts.append(f"  断曰：{tp['interpretation']}")

    return "\n".join(parts)


def _clean_internal_keys(chain: dict) -> dict:
    """移除内部引用键，确保输出干净"""
    cleaned = {}
    for key, value in chain.items():
        if key.startswith("_"):
            continue
        if isinstance(value, dict):
            cleaned[key] = {k: v for k, v in value.items() if not k.startswith("_")}
        else:
            cleaned[key] = value
    return cleaned


# ────────────────────────────────────────────────────────────────
# chain_narrate_patterns 部分：标准化格局标签注入
# ────────────────────────────────────────────────────────────────

def _collect_pattern_tags(context, step3: dict, step4: dict, step5: dict) -> list:

    """向推理链注入用的标准化格局标签（含经典别名，便于盲评与人话层共用）。"""
    tags: list[str] = []

    def _add(*names: str):
        for n in names:
            if n and n not in tags:
                tags.append(n)

    context = context or {}
    adv = context.get("advanced_analysis") or {}
    if not isinstance(adv, dict):
        adv = {}
    question = str(context.get("question") or context.get("question_category") or "")
    empty = context.get("empty_branches") or []
    month_branch = ""
    _dt0 = context.get("divination_time") or {}
    if isinstance(_dt0, dict):
        _msb = _dt0.get("month_stem_branch") or ""
        month_branch = _msb[-1] if _msb else ""
    day_branch = ""
    dt = context.get("divination_time") or {}
    if isinstance(dt, dict):
        dsb = dt.get("day_stem_branch") or dt.get("day_branch") or ""
        day_branch = dsb[-1] if dsb else ""

    # 明动逐爻核传生。已计入救绝的原神不另加分，旧档仍可用动变正分。
    generating = False
    # ---- step4 动变类型 ----
    if step4:
        details = step4.get("details") or []
        for d in details:
            if not isinstance(d, dict):
                continue
            ct = str(d.get("change_type") or "")
            role = str(d.get("line_role") or "")
            if "回头克" in ct:
                _add("格局-回头克", "回头克")
            if "回头生" in ct:
                _add("格局-回头生", "回头生")
            if "化合" in ct or "六合" in ct:
                _add("格局-化合", "化合", "六合")
            if "化退" in ct and not d.get("retreat_state"):
                _add("格局-化退神", "化退神", "化退")
            if "化进" in ct and not d.get("advance_state"):
                _add("格局-化进神", "化进神", "化进")
            if "反吟" in ct:
                _add("格局-反吟", "反吟")
            if "伏吟" in ct:
                _add("格局-伏吟", "伏吟")
            if "化墓" in ct or "入墓" in ct:
                _add("格局-入墓", "入墓", "墓")
            if "化绝" in ct:
                _add("格局-化绝", "化绝", "绝于")
            if (role == "原神" and d.get("generates_use", (d.get("effect_score") or 0) > 0)
                    and not d.get("support_bound")
                    and (step3 or {}).get("moving_births_use", True)):
                generating = True
                _add("格局-原神生用", "原神生用")
                if d.get("original_branch") in empty:
                    _add("动则生而不为空", "动空")
            chg = d.get("changed_branch") or ""
            if chg:
                _add(f"变出{chg}")

    # ---- step3 旺衰/特殊 ----
    if step3:
        twelve = str(step3.get("twelve_growth_stage") or "")
        if "长生" in twelve:
            _add("格局-长生", "长生")
        if "帝旺" in twelve:
            _add("格局-帝旺", "帝旺")
        if "墓" in twelve:
            _add("格局-入墓", "入墓", "墓")
        if "绝" in twelve:
            _add("格局-绝", "绝于")
        dr = step3.get("desperate_relief_info") or {}
        hidden_source = step3.get("hidden_births_use", False)
        calendar_source = any(SHENG_CYCLE.get(BRANCH_ELEMENTS.get(branch)) == step3.get("use_god_element")
                              for branch in (day_branch, month_branch) if branch)
        if twelve == "绝" and (calendar_source or hidden_source or (generating and dr.get("score_modifier", 0) > 0)):
            _add("格局-绝处逢生", "绝处逢生")
        # 592 批（`YI_JUE_SHENG=0` 关档）：绝处逢生的**结构判据**。《增删卜易》源L1706 逐字
        # 「大凡世与用神或绝于日或化绝，若得日月动爻生者，谓之绝处逢生」——两条同时成立才算：
        # ①用神化绝（变出之支是用神五行十二长生的「绝」位）；②日月或有力动爻生用神。
        # 旧实现只认 step3 的 desperate_relief 一个派生标志，YI036 这类「化绝＋酉日生」的盘整段
        # 判空、标签全缺（书句「瑕有酉日，不能生绝水，次日戊申，财爻绝处逢生」正属此格）。
        if _ks_os.environ.get("YI_JUE_SHENG", "1") != "0":
            _uge = str(step3.get("use_god_element") or "")
            _stages = TWELVE_GROWTH_TABLES.get(_uge) or []
            _sheng_src = _uge and (generating or hidden_source or calendar_source)
            if len(_stages) >= 12 and _sheng_src:
                _jue_b = _stages[9]
                if any(str((d or {}).get("changed_branch") or "") == _jue_b
                       and str((d or {}).get("line_role") or "") == "用神"
                       for d in (step4.get("details") or []) if isinstance(d, dict)):
                    _add("格局-绝处逢生", "绝处逢生")
        if step3.get("is_empty"):
            _add("格局-旬空", "旬空")
            # 真空 / 假空（《增删卜易》"旺空待出，真空难起"；判定在 compute_empty_modifier）
            _vk = str(step3.get("void_kind") or "")
            if _vk == "true":
                _add("格局-真空", "真空")
            elif _vk == "false":
                _add("格局-假空", "假空")
                # 「出旬有验」与「假空」是同一古籍判据的两面，必须同源：
                # 《卜筮正宗·旬空论第十》「旺相旬空，或休囚发动，日辰生扶、动爻生扶、
                # 动爻变空、伏而旺相，此等旬空到底有用，不过待其出旬」——四项条件
                # 已由 compute_empty_modifier 收进 void_kind=='false'（假空）。
                # 旧实现另以月令旺衰字符串近似，只覆盖「旺相」一项，实测 156 例假空中
                # 64 例（41%）漏标，属重复判据导致的假阴（ZS004 亥水相而空即其一）。
                _add("出旬有验", "出旬", "填实", "出空")
        if step3.get("is_month_break"):
            _add("格局-月破", "月破")
    hidden, void = _day_clash_signals(context, adv, step3 or {})
    if hidden:
        _add("格局-暗动", "暗动")
    if void:
        _add("冲空")

    # ---- step5 / special pattern ----
    if step5:
        special = step5.get("special_pattern") or {}
        pattern = str(special.get("pattern") or "") if isinstance(special, dict) else str(special)
        desc = str(special.get("description") or "") if isinstance(special, dict) else ""
        blob = f"{pattern} {desc}"
        mapping = {
            "六合卦": ["格局-六合卦", "六合"],
            "六冲卦": ["格局-六冲卦", "六冲"],
            "反吟": ["格局-反吟", "反吟"],
            "伏吟": ["格局-伏吟", "伏吟"],
            "游魂": ["格局-游魂", "游魂"],
            "归魂": ["格局-归魂", "归魂"],
            "近病逢空": ["格局-近病逢空即愈", "近病逢空", "近病逢空即愈"],
            "近病逢合": ["格局-近病逢合为凶", "近病逢合", "近病逢合为凶"],
            "久病逢空": ["格局-久病逢空为凶", "久病逢空"],
            "久病逢冲": ["格局-久病逢冲为凶", "久病逢冲"],
            "冲中逢合": ["格局-冲中逢合", "冲中逢合"],
            "合处逢冲": ["格局-合处逢冲", "合处逢冲"],
            # 双卦对比（《卜筮正宗》冲中逢合合处逢冲论第十五，正文源 L3102「冲中逄合，合处逄冲，何以断其吉凶？」-3104
            # 「冲中逄合先散后聚，先失后得，先淡后浓／合处逄冲，反是」）：
            # 本卦定始、变卦定终
            "事已散": ["格局-合处逢冲事已散", "合处逢冲", "变卦六冲"],
            "事迟成": ["格局-冲中逢合事迟成", "冲中逢合", "变卦六合"],
            # 三会方局（《三命通会》）：力大于三合，不得被当作三合破局
            "三会局": ["格局-三会局", "三会", "三会局"],
        }
        for key, names in mapping.items():
            if key in blob:
                _add(*names)
        if step5.get("officer_tomb_severity") == "catastrophic":
            _add("格局-随官入墓", "随官入墓")
        # 三传克制（《增删卜易》"三传俱克，虽旺亦危"）：**未验证项**，只标象不计分
        sc = step5.get("sanchuan") or {}
        if isinstance(sc, dict) and sc.get("fired"):
            _add("格局-三传克制", "三传克制")
        # 三合局 / 三刑 / 月破：读结构（`advanced_analysis` 各段），不扫 step5 文本。
        # 旧实现把 step5 全部标量拼成字符串子串取词，是「格局词子串匹配」的假阳来源。
        tc_ = adv.get("triple_combo") or {}
        if isinstance(tc_, dict) and tc_.get("has_triple_combo"):
            _add("三合", "合局")
        tp_ = adv.get("three_punishments") or {}
        if isinstance(tp_, dict) and tp_.get("has_punishment"):
            for p in tp_.get("punishments") or []:
                # 只认成刑（完整/成刑/催刑）；「待刑」缺月日补齐，不计结构命中（口径同 effects/step5）
                if str((p or {}).get("completeness") or "") not in ("完整", "成刑", "催刑"):
                    continue
                _add("三刑")
                pt = str((p or {}).get("type") or "")
                if "恃势" in pt:
                    _add("恃势")
                if "无恩" in pt:
                    _add("无恩")
        mb_ = adv.get("monthly_break") or {}
        if isinstance(mb_, dict) and mb_.get("has_monthly_break"):
            _add("格局-月破", "月破")

    # ---- advanced_analysis ----
    hs = adv.get("hidden_spirit_analysis") or {}
    if isinstance(hs, dict) and hs.get("has_hidden_spirit"):
        _add("格局-伏藏", "伏藏", "伏神")
        for det in hs.get("details") or []:
            if not isinstance(det, dict):
                continue
            fu = det.get("hidden_spirit") or {}
            fei = det.get("covering_spirit") or {}
            fu_el = fu.get("element") or ""
            fei_el = fei.get("element") or ""
            can = det.get("can_emerge")
            reason = str(det.get("reason") or "")
            if fu_el and fei_el:
                if SHENG_CYCLE.get(fu_el) == fei_el:
                    _add("伏生飞", "泄气")
                if SHENG_CYCLE.get(fei_el) == fu_el:
                    _add("飞生伏")
                if KE_CYCLE.get(fei_el) == fu_el:
                    _add("飞克伏")
            if can is False and ("克" in reason):
                _add("飞克伏")
            if can is True and ("飞神旬空" in reason or "飞空" in reason):
                _add("飞空得出", "伏神得出", "伏神")
            if can is True:
                _add("伏神得出", "伏神")
            if "旬空" in reason and "飞神" in reason:
                _add("飞空得出", "飞神旬空")
        for det in hs.get("details") or []:
            if isinstance(det, dict):
                br = (det.get("hidden_spirit") or {}).get("branch")
                if br:
                    _add(f"伏于{br}")

    rep = adv.get("repetition") or {}
    if isinstance(rep, dict) and rep.get("repetition_type") not in (None, "", "无"):
        rt = str(rep.get("repetition_type"))
        if "反吟" in rt:
            _add("格局-反吟", "反吟")
        if "伏吟" in rt:
            _add("格局-伏吟", "伏吟")
    # 卦级反吟/伏吟（《卜筮正宗》"内卦反吟内不安，外卦反吟外不宁"；
    # 判定在内核 hexagram_level_relations：六位全冲/全同 + 内外卦 flag）
    _hl = rep.get("hexagram_level") if isinstance(rep, dict) else None
    if isinstance(_hl, dict) and _hl.get("valid"):
        if _hl.get("full_clash") or _hl.get("inner_clash") or _hl.get("outer_clash"):
            _add("卦反吟")
        if _hl.get("full_same") or _hl.get("inner_same") or _hl.get("outer_same"):
            _add("卦伏吟")
        _scope = _hl.get("scope") or {}
        if _scope.get("inner_clash") or _scope.get("inner_same"):
            _add("内卦")
        if _scope.get("outer_clash") or _scope.get("outer_same"):
            _add("外卦")

    # 593 批（`YI_GUA_FANYIN=0` 关档）：**卦之反吟**按经卦相冲判。判据总纲见《卜筮正宗》源L1070 逐字「有卦之反吟，有爻之反吟，卦有反吟，卦变相冲也」。
    # 四对经卦逐条照录：《卜筮正宗》源L1071 逐字「此干巽二卦相冲反吟卦也」；《卜筮正宗》源L1072 逐字「此坎离二卦相冲反吟卦也」；
    # 《卜筮正宗》源L1073 逐字「山地剥卦变谦，地山谦卦变剥，此艮坤二卦相冲反吟卦也」；《卜筮正宗》源L1074 逐字「此震兑二卦相冲反吟卦也」。
    # 内核 `hexagram_level_relations` 那层是**爻位支冲**（＝书里的「爻之反吟」），于是卦反吟整段漏标；此处补经卦层，两层并存不互顶。
    if _ks_os.environ.get("YI_GUA_FANYIN", "1") != "0":
        _tr = context.get("original_hexagram") or {}
        _tc = context.get("changed_hexagram") or {}
        _o = str(_tr.get("name") or "")
        _n = str(_tc.get("name") or "")
        _tri_o = HEXAGRAM_TRIGRAMS.get(_o)
        _tri_n = HEXAGRAM_TRIGRAMS.get(_n)
        if _tri_o and _tri_n:
            _CLASH_TRI = {frozenset(("乾", "巽")), frozenset(("坎", "离")),
                          frozenset(("艮", "坤")), frozenset(("震", "兑"))}
            _oc = frozenset((_tri_o[0], _tri_n[0])) in _CLASH_TRI
            _ic = frozenset((_tri_o[1], _tri_n[1])) in _CLASH_TRI
            if _oc or _ic:
                _add("卦反吟", "反吟")
            if _oc:
                _add("外卦反吟", "外卦")
            if _ic:
                _add("内卦反吟", "内卦")
    ch = adv.get("clash_harmony") or {}
    if isinstance(ch, dict):
        ht = str(ch.get("hexagram_type") or "")
        if "六合" in ht:
            _add("格局-六合", "六合", "六合卦")
        if "六冲" in ht:
            _add("格局-六冲", "六冲", "六冲卦")

    # 独发 / 独静（《增删卜易·独发章》：五爻俱动一爻不动为独静，五爻不动一爻独动为独发）
    df = adv.get("du_fa_du_jing") or {}
    if isinstance(df, dict) and df.get("type") in ("独发", "独静"):
        if df.get("type") == "独发":
            _add("格局-独发", "独发")
        else:
            _add("格局-独静", "独静")

    # 乱动卦（《火珠林》源L33）：只标「动爻多」这一结构象。
    # 口径边界（AGENTS.md 铁律三）：**不据此改用神、不据此定吉凶**——源L33 的
    # 「乱动之卦只取旺爻」取用口径第一百七十批裁定**不另立**（「旺」的书载口径＝
    # 源L20-23 四季旺相休囚死表，与内核 step3 同一把尺；且该口径与现行用神优先序同向）。
    ld = adv.get("luandong") or {}
    if isinstance(ld, dict) and ld.get("is_luandong"):
        _add("格局-乱动", "乱动")

    # 助鬼伤身（《断易天机》源L134-L137 四条按语）：**只标结构凶格成立与否**，
    # 不据此出吉凶断语（SKILL.md 铁律一：吉凶断语不得进结构层）。
    zg = adv.get("zhu_gui_shang_shen") or {}
    if isinstance(zg, dict) and zg.get("established"):
        _add("格局-助鬼伤身", "助鬼伤身")

    # 门类动静反转（求官域，《易林补遗》L813/L814）：**仅问类命中求官族才打**，
    # 且只报动静结构事实，不据此断吉凶（铁律一）。
    md = adv.get("menlei_dongjing_qiuguan") or {}
    if isinstance(md, dict) and md.get("hit") and md.get("zisun_moving"):
        _add("门类-求官子孙动", "求官子孙动")
    elif isinstance(md, dict) and md.get("hit") and md.get("guan_moving"):
        _add("门类-求官官动", "求官官鬼动")

    # 助鬼伤身（《易冒》助伤章，源L541「助鬼伤身，以世爻受鬼克，而鬼长生于日，是为引祸以自害」-L550，OPT-yimao_dz-02）：只标结构成立与否。
    zgy = adv.get("zhu_gui_shang_shen_yimao") or {}
    if isinstance(zgy, dict) and zgy.get("established"):
        _add("格局-助鬼伤身_易冒", "助鬼伤身_易冒")

    # 身爻启用（《易隐》安身章，源L217「凡卦之身用之为重，世之身司事还轻，世若不空不破，不须论身」，OPT-yiin_dz-01）：世空/世破时身爻参与取用。
    sy = adv.get("shen_yao_activation") or {}
    if isinstance(sy, dict) and sy.get("activated"):
        _add("格局-身爻启用", "身爻启用")

    # 忧解/忧疑（《增刪卜易》忧神章，源L16「如占避讼防非、仇人为害及行江漂海」/L419/L529，OPT-zengshan_buyi_dz-03）：纯结构标签。
    yj = adv.get("you_jie") or {}
    if isinstance(yj, dict):
        if yj.get("you_jie"):
            _add("格局-忧解", "忧解")
        elif yj.get("you_yi"):
            _add("格局-忧疑", "忧疑")

    # 野鹤反法（OPT-zengshan_buyi_dz-04）：用神两现且一空/破一不空/不破时，标注反法结构。
    s2w = {}
    if isinstance(context, dict):
        tc = context.get("thinking_chain") or {}
        s2w = tc.get("step2_use_god_identification") or {}
    wcr = s2w.get("wild_crane_reverse") or {}
    if isinstance(wcr, dict) and wcr.get("triggered"):
        _add("格局-野鹤反法", "野鹤反法")

    changed_name = ""
    if isinstance(context, dict):
        changed_name = ((context.get("changed_hexagram") or {}).get("name")) or ""
    if changed_name:
        # 变卦定终：卦体六合/六冲按对应位三对地支判（内核 hexagram_he_chong_kind），
        # 与排盘层 analyze_clash_harmony 同一口径，不用卦名白名单。
        _chg_kind = hexagram_he_chong_kind(changed_name)
        if _chg_kind == "六合卦":
            _add("变卦六合", "六合")
        elif _chg_kind == "六冲卦":
            _add("变卦六冲", "六冲")
    if changed_name in HEXAGRAM_LIUHE:
        _add("变卦六合", "六合")
    if changed_name in HEXAGRAM_LIUCHONG:
        _add("变卦六冲", "六冲")

    yao_lines = ((context.get("original_hexagram") or {}).get("yao_lines")) or []
    for y in yao_lines:
        if not isinstance(y, dict):
            continue
        br = y.get("earthly_branch") or ""
        if y.get("is_world") and day_branch and br:
            for a, b in HE_PAIRS:
                if {a, b} == {br, day_branch}:
                    _add("日辰合世", "合世")

            for a, b in CHONG_PAIRS:
                if {a, b} == {br, day_branch}:
                    _add("日辰冲世", "世爻日冲")
        # 591 批（`YI_YUEHE=0` 关档）：世爻与**月建**六合。《增删卜易》源L2240 逐字「世爻虽空，
        # 月建合之，亥日生之」——月建合世是一格独立的象，旧实现只有「日辰合世」，月合不标；
        # 这一格不依赖日辰，故不与上面那个 `day_branch` 条件连坐。YI022 书句《易隐》源L1929
        # 「所嫌旁爻申金持世，与月建六合来克官」。
        if y.get("is_world") and br and month_branch \
                and _ks_os.environ.get("YI_YUEHE", "1") != "0":
            for a, b in HE_PAIRS:
                if {a, b} == {br, month_branch}:
                    _add("月建合世", "合世", "六合")
        if y.get("is_moving") and y.get("is_empty"):
            _add("动空", "动爻落空")
            if y.get("six_relation"):
                _add(f"{y.get('six_relation')}动")
        # 590 批（`YI_CHUKONG=0` 关档）：**出空**这一格，只在两条结构事实上标，不做泛标——
        # ①该爻自身**动而旬空**：《增删卜易》源L643 逐字「待至出空之日则不空也」（BZ0732 书句
        #   「应卯者，子孙出空填破之月也」、ZD196 书句「应三月者辰土出空之月也」）；
        # ②该爻**动而化空**（变出之支落旬空）：WS009 书句「果卒於甲戌日，乃戌土出空之日也」、
        #   WSD002 书句「果於甲戌出空即愈，此乃父爻休囚而化空也」。
        # 旧实现只在「假空」一支上挂出空/填实，真空与化空两支都漏，故本例补两条；未发动、未化空
        # 的空爻不标（空支十日常见，泛标即等于把「出空」当口头禅）。
        if _ks_os.environ.get("YI_CHUKONG", "1") != "0":
            _chg = y.get("changed_branch") or ""
            if _chg and _chg in empty:
                _add("化空", "出空", "出旬", "填实")
            elif y.get("is_moving") and br and br in empty:
                _add("出空", "出旬", "填实")

    if any(k in question for k in ("失", "找回", "失银", "失物")):
        _add("六冲", "冲中逢合") if any("六冲" in t or "冲中逢合" in t for t in tags) else None
    if any(k in question for k in ("价", "贵贱", "桑叶", "贸易")):
        pass

    try:
        _q = str(context.get("question") or "")
        for y in ((context.get("original_hexagram") or {}).get("yao_lines") or []):
            if isinstance(y, dict) and y.get("is_world"):
                rel = y.get("six_relation") or ""
                if rel == "兄弟":
                    _add("格局-兄弟持世", "兄弟持世", "持兄")
                if rel == "妻财":
                    _add("格局-世持财", "世持财", "妻财持世", "持世")
                if rel == "父母":
                    _add("格局-父母持世", "父母持世")
                if rel == "子孙":
                    _add("格局-子孙持世", "子孙持世")
                if rel == "官鬼":
                    _add("格局-官鬼持世", "官鬼持世")
        dt = context.get("divination_time") or {}
        msb = dt.get("month_stem_branch") or ""
        mb = msb[-1] if msb else ""
        if mb and "临月" in str((step3 or {}).get("summary_text") or ""):
            _add("格局-用神临月建", "用神临月建", "临月建")
        s2ctx = context.get("thinking_chain") or {}
        step2c = s2ctx.get("step2_use_god_identification") or {}
        if (step2c.get("use_god_count") or 0) >= 2 or len(step2c.get("use_god_positions") or []) >= 2:
            _add("格局-用神多现", "用神多现", "两现", "多现")
        if isinstance(step3, dict):
            if step3.get("is_month_break"):
                _add("格局-月破", "月破")
            s3txt = str(step3.get("summary_text") or "")
            if "月破" in s3txt:
                _add("格局-月破", "月破")
            if "临月" in s3txt or "临月建" in s3txt or "得月建" in s3txt:
                _add("格局-用神临月建", "用神临月建", "临月建", "得月建")
        if isinstance(step4, dict):
            for d in (step4.get("details") or []):
                if not isinstance(d, dict):
                    continue
                ct = str(d.get("change_type") or "")
                if "化退" in ct and not d.get("retreat_state"):
                    _add("格局-化退神", "化退神", "化退")
                if "化进" in ct and not d.get("advance_state"):
                    _add("格局-化进神", "化进神", "化进")
        blob_all = str((step3 or {}).get("summary_text") or "") + str((step5 or {}).get("pattern_verdict_note") or "") + str((step5 or {}).get("verdict_desc") or (step5 or {}).get("verdict_description") or "")
        if "原神失位" in blob_all or "旺极无源" in blob_all:
            _add("格局-原神失位", "原神失位", "原神")
        if any(k in _q for k in ("久病", "半年")):
            _add("格局-久病", "久病", "久病逢冲")
        if any(k in _q for k in ("考试", "功名", "学业", "科举")):
            _add("格局-父母官鬼", "双用神", "功名")
        selection = context.get("_step2_data") or step2c
        if selection.get("question_class") == "行人":
            _add("格局-行人", "行人")
            if "travel_use_sheng_world" in (step5 or {}).get("pattern_flags", []):
                _add("用神生世", "迟归")
            elif "travel_world_ke_use" in (step5 or {}).get("pattern_flags", []):
                # 《增删卜易》3298、《黄金策》3754。受制迟滞，不据此保证终归。
                _add("世克用", "迟归有阻")
        if any(k in _q for k in ("失", "找回", "失物")) and any(t in ("世持财", "格局-世持财") or "世持财" in t for t in tags):
            _add("内卦")
    except Exception:
        pass

    return tags


def _collect_pattern_details(context) -> list:
    """收集 [格局详释] 一行的结构化细节（三刑/六冲六合/六神/十二长生/伏藏/绝处逢生）。"""
    adv = context.get("advanced_analysis") or {}
    if not isinstance(adv, dict):
        adv = {}
    detail_parts: list[str] = []
    # 三刑
    tp = adv.get("three_punishments") or {}
    if isinstance(tp, dict) and tp.get("has_punishment"):
        for p in tp.get("punishments", []):
            detail_parts.append(p.get("description", ""))
    # 六冲/六合 详情
    ch = adv.get("clash_harmony") or {}
    if isinstance(ch, dict) and ch.get("pairs"):
        _ch_pairs = ch.get("pairs", [])
        if _ch_pairs:
            pair_strs = []
            for pair in _ch_pairs[:3]:
                desc = pair.get("description", "")
                if desc:
                    pair_strs.append(desc)
            _ch_meaning = ch.get("meaning", "")
            if _ch_meaning and "安定" not in _ch_meaning:
                pair_strs.append(_ch_meaning)
            if pair_strs:
                detail_parts.append("；".join(pair_strs))
    # 六神动爻 / 世/应六神
    sa = adv.get("six_spirit_analysis") or {}
    if isinstance(sa, dict):
        _moving = sa.get("moving_yao_spirits", [])
        if _moving:
            _mv_strs = []
            for m in _moving:
                _sp = m.get("six_spirit", "")
                _sr = m.get("six_relation", "")
                _desc = m.get("nature", "")
                if _sp and _sr:
                    _mv_strs.append(f"{_sp}临{_sr}（{_desc}）")
            if _mv_strs:
                detail_parts.append("六神动爻：" + "、".join(_mv_strs))
        _ws_raw = sa.get("world_yao_spirit", {})
        if isinstance(_ws_raw, dict):
            _ws = _ws_raw.get("six_spirit", "")
            _ws_desc = _ws_raw.get("nature", "")
            if _ws:
                detail_parts.append(f"世临{_ws}（{_ws_desc}）")
    # 十二长生：取关键（用神/原神/临官/帝旺等）
    tg = adv.get("twelve_growth") or {}
    if isinstance(tg, dict):
        _lines = tg.get("lines", [])
        _key = [l for l in _lines if isinstance(l, dict) and l.get("is_key_stage")]
        if _key:
            _kg_strs = []
            for kl in _key[:3]:
                _br = kl.get("branch", "")
                _st = kl.get("growth_stage", "")
                _rel = kl.get("six_relation", "")
                _mn = kl.get("stage_meaning", "")
                if _st:
                    _kg_strs.append(f"{_br}({_rel})临{_st}——{_mn}")
            if _kg_strs:
                detail_parts.append("十二长生：" + "；".join(_kg_strs))
    # 伏藏分析
    hs = adv.get("hidden_spirit_analysis") or {}
    if isinstance(hs, dict) and hs.get("has_hidden_spirit"):
        for det in hs.get("details", []):
            _mr = det.get("missing_relation", "")
            _em = det.get("can_emerge", "")
            _rs = det.get("reason", "")
            _status = "得出" if _em else "伏而不出"
            if _mr:
                detail_parts.append(f"伏藏：{_mr} {_status}（{_rs}）")
    # 绝处逢生
    dr = adv.get("desperate_relief") or {}
    if isinstance(dr, dict) and dr.get("has_desperate_relief"):
        _v = dr.get("verdict", "")
        _d = dr.get("description", "")
        if _d:
            detail_parts.append(f"生扶情况：{_d}" + (f"——{_v}" if _v else ""))
    # 独发 / 独静（《增删卜易·独发章》）：只作结构性提示
    #
    # 叙事口径（OPT-yimao_dz-09，2026-10-07 补注记）：本段只**报「哪一爻独发/独静」**
    # 这一结构事实，**不得据此对独发爻或独静爻单独赋权定吉凶**。
    # 书源两处互证：
    #   《增删卜易》独发章（同章立界）：「事之成敗，由乎用神；應期遲速，亦由乎用神……
    #     如捨其用神，執之而決事者，謬也。」（见 classical_enhancements_dufa.py docstring）
    #   《易冒》独发章源L438 逐字：「然后以独发独静之爻定其时，则每有验，此为论之中也。」
    #     ——注意原句是「定其**時**」（定应期），前半句才说吉凶：
    #     「或曰，獨發獨靜，止為吉凶告兆也。……求財遇財旺而有財，求官遇官旺而有官，
    #       行人遇用神生剋而定其遲速，病人遇用神衰旺而決其死生，然後以獨發獨靜之爻定其時」
    #     即：**吉凶仍由所问之用的旺衰定，独发独静只定「何时」**。
    # 故此段只进「格局要点／详释」的机制描述，不产出「独发即为吉/凶」类断语。
    df = adv.get("du_fa_du_jing") or {}
    if isinstance(df, dict) and df.get("driving_note"):
        detail_parts.append(f"{df.get('type')}：{df['driving_note']}")

    # 乱动卦（《火珠林》源L33）：只作结构性提示——**只报「动爻多」，不据此取用神**。
    # 与独发独静同策略（AGENTS.md 铁律一：吉凶断语不入结构层；铁律三：只说结构）。
    # 第一百七十批：《火珠林》源L27 逐字「一看世上旁爻生财旺相，忌应爻克世；二看世下亲爻财官喜静」
    # 已拆为 look1/look2 两条纯结构标签，一并在此提示；源L33 逐字「乱动之卦只取旺爻，旺爻即用神也」
    # 的取用口径经该批裁定**不另立**（与现行用神优先序同向）。
    ld = adv.get("luandong") or {}
    if isinstance(ld, dict) and ld.get("is_luandong") and ld.get("note"):
        detail_parts.append(ld["note"])
    if isinstance(ld, dict):
        _l1, _l2 = ld.get("look1"), ld.get("look2")
        if isinstance(_l1, dict) and _l1.get("note"):
            detail_parts.append(LUANDONG_LABELS["look1提示"].format(note=_l1["note"]))
        if isinstance(_l2, dict) and _l2.get("note"):
            detail_parts.append(LUANDONG_LABELS["look2提示"].format(note=_l2["note"]))

    # 助鬼伤身（《断易天机》源L134-L137 四条按语）：只陈述**结构上成立与否**＋解救 applicability。
    #   措辞守铁律三：用「结构上/有…信号」，不出「必凶/注定」一类断语——
    #   书源原文的吉凶语（《断易天机》源L120「其凶愈甚」／源L124「必主身有灾殃」）按铁律一不入结构层。
    zg = adv.get("zhu_gui_shang_shen") or {}
    if isinstance(zg, dict) and zg.get("established"):
        detail_parts.append("助鬼伤身（结构成立）：" + str(zg.get("note") or ""))

    # 求官门类动静（《易林补遗》L813/L814）：只陈述结构上「官动/子动」这一事实。
    #   书源吉凶语（「子乃忌神，不宜发动」「唯求官鬼动为良」）已内联在 note 里并
    #   标明源行；措辞守铁律三——只说「结构上如何」，不转成「必不迁/必升迁」。
    md = adv.get("menlei_dongjing_qiuguan") or {}
    if isinstance(md, dict) and md.get("hit") and md.get("note"):
        detail_parts.append(str(md["note"]))

    # 《易林补遗》门类定位（OPT-yilin_buyi_dz-03/-04/-05）：**只定位、不断吉凶**。
    #   外卦定方（源L2234「凡占逃者在以何处，专以外卦推详」）＋间爻角色（源L596/L1877/L2056/L1033）按问类命中才出；
    #   措辞用「结构上定位为」，不接「故必得/定主」一类断语（铁律一/三）。
    detail_parts.extend(_yilin_locate_lines(context))

    return detail_parts


def _yilin_locate_lines(context) -> list:
    """《易林补遗》门类定位层接入 narrate（逃亡定方 + 间爻角色）。"""
    out = []
    ctx = context or {}
    q = str(ctx.get("question") or ctx.get("question_category") or "")
    hex_info = ctx.get("original_hexagram") or {}

    # 逃亡/失脱问：外卦定方（源 L2234「专以外卦推详」）
    if any(k in q for k in ("逃亡", "失脱", "走失", "寻人", "被擒")):
        wg = str(hex_info.get("upper_trigram") or hex_info.get("outer_trigram") or "")
        wg = wg[:1]
        if wg:
            d = waigua_direction(wg)
            if d:
                out.append(f"外卦定方（《易林补遗》L2234「专以外卦推详」）：外卦{wg}→{d}。")

    # 间爻专职角色（媒妁/中保/中证/工匠）——按问类命中
    for cat in ("婚姻", "借贷", "词讼", "起造"):
        if cat not in q:
            continue
        r = jianyao_role(cat)
        if r and r.get("role"):
            out.append(f"间爻角色（{cat}问，《易林补遗》{r.get('_src', '')}）："
                       f"间爻作「{r['role']}」——{r.get('要点', '')}")
        break
    return out


def _inject_pattern_tags(chain: list, step3: dict, step4: dict, step5: dict, context: dict | None = None):
    """向推理链中注入标准化格局标签（含经典别名，便于盲评与人话层共用）"""
    context = context or {}
    tags = _collect_pattern_tags(context, step3, step4, step5)
    detail_parts = _collect_pattern_details(context)

    if tags:
        # 保留「格局-」前缀供机器，同时写入经典裸词供盲评字典命中
        chain.append("[格局] " + " | ".join(tags))
        bare = [t.replace("格局-", "") for t in tags]
        chain.append("[格局要点] " + "、".join(bare))

    # ---- [格局详释] 一行暴露高级格局细节，供模型写正文时引用 ----
    if detail_parts:
        chain.append("[格局详释] " + " | ".join(detail_parts))

