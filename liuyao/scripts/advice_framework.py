# -*- coding: utf-8 -*-
"""
趋避建议 — 沿用取用时确定的主题。

断语文案在 data/rules/domain/advice_rules.json，此处只加载与组装。
"""
from __future__ import annotations

from kernel_path import load_data_json
from chain_tables import question_context

ADVICE_RULES = load_data_json("rules", "domain", "advice_rules.json",
                             required=("advice_rules",))["advice_rules"]


def match_advice_category(question: str, fallback: str = "通用") -> str:
    return question_context(question)["advice"] or fallback


def _bucket_of(verdict: str) -> str:
    v = str(verdict or "")
    if "凶" in v or "跌" in v:
        return "inauspicious"
    if "吉" in v and "凶" not in v:
        return "auspicious"
    return "neutral"


def generate_advice(verdict: str, category: str, result: dict, *, factual_only: bool = False) -> list:
    """先看取用是否可靠。日期统一由应期窗口呈现，不在建议中重排。"""
    s2 = (result.get("thinking_chain") or {}).get("step2_use_god_identification") or {}
    policy = s2.get("use_god_policy") or {}
    context = s2.get("question_context") or question_context(category)
    if context.get("payer"):
        from narrative_assembly import NARRATIVE_TEMPLATES
        return [NARRATIVE_TEMPLATES["reading"]["receipt"]["payer_action"]]
    matched = context.get("advice") or "通用"
    if matched == "失物" and any(word in (result.get("question") or category)
                              for word in ADVICE_RULES[matched]["documents"]):
        return [ADVICE_RULES[matched]["lost_document"], *ADVICE_RULES[matched]["common"]]
    if policy.get("advice") and matched not in ("寻人", "疾病", "胎产"):
        return [policy["advice"]]
    rules = ADVICE_RULES.get(matched, ADVICE_RULES["通用"])
    if matched == "求职":
        question = str(result.get("question") or category).casefold()
        if any(t in question for t in rules["search_terms"]) and not any(t in question for t in rules["result_terms"]):
            return list(rules["search"])
    if factual_only:
        return list(rules.get("common") or [])
    return list(rules.get(_bucket_of(verdict)) or rules["common"])


def ensure_section_advice(result: dict, *, factual_only: bool = False) -> list:
    """第三百五十四批：`section_advice` 从 analyze 迁到呈现层后的统一补出。

    `analyze` 不再产这段成句（CONTRACT §六-7）；`render`/报告需要时调用本函数。
    已存在原样返回，缺失则按 step5 verdict 和题类生成。规则异常由调用方处理。
    """
    # 合冲依据冲突时不沿用按吉凶生成的旧建议，仍保留就医、报警、核验凭据等题类常规提示。
    if not factual_only and isinstance(result, dict) and isinstance(result.get("section_advice"), list) and result["section_advice"]:
        use = (result.get("thinking_chain") or {}).get("step2_use_god_identification") or {}
        # 老版按收款类别生成的建议与明确付款人相反，只替换该版本的自动文案。
        if (not (use.get("question_context") or {}).get("payer")
                or result["section_advice"] != ADVICE_RULES["回款"]["common"]):
            return result["section_advice"]
    verdict = ""
    if isinstance(result, dict):
        tc = result.get("thinking_chain") or {}
        s5 = tc.get("step5_synthesis") or {} if isinstance(tc, dict) else {}
        verdict = str(s5.get("verdict") or (result.get("conclusion") or {}).get("verdict") or "")
    items = generate_advice(verdict, str((result or {}).get("question") or ""), result or {}, factual_only=factual_only)
    if not factual_only and isinstance(result, dict):
        result["section_advice"] = items
    return items
