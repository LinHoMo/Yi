# -*- coding: utf-8 -*-
"""叙述装配（第三百五十五批）：从 analyze JSON 的 step fact 重建叙述链。

为什么需要它：CONTRACT §六-7 要求 `analyze` 不再产 `reasoning_chain` 9 条成句与
`summary_text` 354 字——这两段是**叙述**，不是结构事实。355 批把生成时机移到
narrate／呈现层：本模块只接收 analyze JSON（chart + `thinking_chain` 的 step1–5 事实），
用 `chain_assembly` 的事实装配器重建同一串文本；**不 import `analyze.py`、不写
analyze 的输出键**。`narrate_core` / `output.py` / `case_runner` / portal / refactor_guard
在需要旧字段时调用本模块。变爻格局的固定词条只在摘要中换成叙述用语。

边界说明：`chain_assembly` 是事实装配库（step1–5 的摘要与格局标签），不是 analyze
阶段入口；本模块消费它，但 narrative 层不回调 analyze 的输出。该方向在 CONTRACT §三
以「narrate → narrative_assembly（fact builder）」登记。
"""
from __future__ import annotations

import re

from chain_assembly import _build_overall_summary, _build_reasoning_chain
from chain_tables import use_description
from chart_tables import TRANSFORMATION_PATTERNS
from kernel_path import load_data_json


NARRATIVE_TEMPLATES = load_data_json(
    "narrative_templates.json", required=("reading", "verdict_openings", "transformation_readings")
)
_READINGS_BY_ADVICE = {
    TRANSFORMATION_PATTERNS[name]["advice"]: text
    for name, text in NARRATIVE_TEMPLATES["transformation_readings"].items()
}


def context_from_result(result: dict) -> dict:
    """analyze JSON → `_build_*` 需要的 context（chart 字段 + `_step*` + advanced）。"""
    tc = (result or {}).get("thinking_chain") or {}
    ctx = dict(result or {})
    ctx["_step1_data"] = tc.get("step1_situational_reading") or {}
    ctx["_step2_data"] = use_step(tc)
    ctx["_step3_data"] = tc.get("step3_strength_analysis") or {}
    ctx["_step4_data"] = tc.get("step4_change_analysis") or {}
    ctx["_step5_data"] = tc.get("step5_synthesis") or {}
    return ctx


def material_flip(chain):
    """只读撤项复算，不从单项负分猜测方向。"""
    step = (chain or {}).get("step5_synthesis") or {}
    return any((step.get(k) or {}).get("flip") is True for k in ("material_sensitivity", "fu_sensitivity"))


def use_step(chain: dict) -> dict:
    """仅在旧版定用摘要需要更正称谓时生成副本。"""
    step = chain.get("step2_use_god_identification") or {}
    text = step.get("summary_text") or ""
    display = use_description(step.get("question_context") or {}, text)
    return dict(step, summary_text=display) if display != text else step


def build_reasoning_chain(result: dict) -> list[str]:
    """按 analyze JSON 的 step 事实重建 9 条叙述链（与 355 批前同源同序）。"""
    ctx = context_from_result(result)
    return _build_reasoning_chain(
        ctx["_step1_data"],
        ctx["_step2_data"],
        ctx["_step3_data"],
        ctx["_step4_data"],
        ctx["_step5_data"],
        context=ctx,
    )


def _pattern_reading(match: re.Match) -> str:
    prefix, advice = match.groups()
    return prefix + "；".join(_READINGS_BY_ADVICE.get(item, item) for item in advice.split("；"))


def build_summary(result: dict) -> str:
    """新旧摘要共用同一套格局措辞，仅改写变爻格局下的整条断语。"""
    saved = ((result or {}).get("thinking_chain") or {}).get("summary_text")
    summary = saved or _build_overall_summary(context_from_result(result))
    return re.sub(r"^(【变爻格局】[^\r\n]*\r?\n  断曰：)([^\r\n]*)",
                  _pattern_reading, summary, flags=re.MULTILINE)


def attach_narrative(result: dict) -> dict:
    """返回带 `thinking_chain.reasoning_chain/summary_text` 的副本（供呈现层格式化）。"""
    if not isinstance(result, dict):
        return result
    tc = result.get("thinking_chain")
    if not isinstance(tc, dict):
        return result
    tc = dict(tc)
    if "reasoning_chain" not in tc:
        tc["reasoning_chain"] = build_reasoning_chain(result)
    tc["summary_text"] = build_summary(result)
    out = dict(result)
    out["thinking_chain"] = tc
    return out
