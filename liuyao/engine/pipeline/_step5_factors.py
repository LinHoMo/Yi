# -*- coding: utf-8 -*-
"""可解释性因子贡献构建（T31 第四步提取）。"""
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


from chain_verdicts import strength_reason, strength_polarity, STEP5_FACTOR_REASONS as FREASON
from step4 import _user_reason, net_effect_sign


def build_factor_contributions(adj: dict, r: dict) -> list:
    """5.13 可解释性因子贡献（SHAP 风格）。adj 为各调整项的名→(分值, 理由)映射。"""
    base_score = adj.get("base_score", 0.0)
    # 克神待解已加进 step5 净效，逐项核算时按原始动变与解救量分别列一次。
    change_net_effect = round(adj.get("change_net_effect", 0.0) - adj.get("ke_resolved", 0.0), 2)
    hex_adjustment = adj.get("hex_adjustment", 0.0)
    hex_adjustment_reason = adj.get("hex_adjustment_reason", "")
    spirit_adjustment = adj.get("spirit_adjustment", 0.0)
    spirit_adjustment_reasons = adj.get("spirit_adjustment_reasons", []) or []
    dmb_adjustment = adj.get("dmb_adjustment", 0.0)
    dmb_reason = adj.get("dmb_reason", "")
    sb_adjustment = adj.get("sb_adjustment", 0.0)
    sb_reason = adj.get("sb_reason", "")
    combo_break_adjustment = adj.get("combo_break_adjustment", 0.0)
    combo_break_reason = adj.get("combo_break_reason", "")
    yuan_shen_bond_adjustment = adj.get("yuan_shen_bond_adjustment", 0.0)
    yuan_shen_bond_reason = adj.get("yuan_shen_bond_reason", "")
    officer_tomb_adjustment = adj.get("officer_tomb_adjustment", 0.0)
    officer_tomb_reason = adj.get("officer_tomb_reason", "")
    fu_shen_adjustment = adj.get("fu_shen_adjustment", 0.0)
    fu_shen_note = adj.get("fu_shen_note", "")
    pattern_adjustment = adj.get("pattern_adjustment", 0.0)
    pattern_verdict_note = adj.get("pattern_verdict_note", "")
    classical_adj = adj.get("classical_adj", 0.0)
    classical_notes = adj.get("classical_notes", []) or []
    bing_yao_adjustment = adj.get("bing_yao_adjustment", 0.0)
    bing_yao_reasons = adj.get("bing_yao_reasons", []) or []

    factor_contributions = []
    strength_level = str(adj.get("strength_level") or "")
    factor_contributions.append({
        "name": "用神旺衰",
        "factor": "base",
        "score": round(base_score, 2),
        "reason": strength_reason(strength_level),
        "polarity": strength_polarity(strength_level),
    })
    change_sign = net_effect_sign(change_net_effect)
    factor_contributions.append({
        "name": "动变效应",
        "polarity": {"positive": 1, "neutral": 0, "negative": -1}[change_sign],
        "factor": "change",
        "score": round(change_net_effect, 2),
        "reason": (
            FREASON["change_sheng"]["text"] if change_sign == "positive" else
            FREASON["change_ke"]["text"] if change_sign == "negative" else
            FREASON["change_balance"]["text"]
        )
    })
    if adj.get("ke_resolved", 0.0) > 0:
        factor_contributions.append({
            "name": "克神待解",
            "factor": "change_resolved",
            "score": round(adj["ke_resolved"], 2),
            "reason": _user_reason("", FREASON["change_ke_resolved"]["text"]),
        })
    if hex_adjustment != 0:
        factor_contributions.append({
            "name": "合冲卦性",
            "factor": "hexagram",
            "score": round(hex_adjustment, 2),
            "reason": _user_reason(hex_adjustment_reason, FREASON["hex_liuhe"]["text"] if hex_adjustment > 0 else FREASON["hex_liuchong"]["text"])
        })
    # 579 批：用神旬空时六神落空归零（书证见 step5 5.4b），分值虽 0 但必须留一条
    # 「为何不计」的断语——否则六神段在这个卦上整段消失（冒烟门 s5_03 即此形态）。
    if spirit_adjustment != 0 or spirit_adjustment_reasons:
        _cleaned_reasons = []
        for _r in spirit_adjustment_reasons:
            _cleaned_reasons.append(_r.split("(x")[0].strip() if "(x" in _r else _r)
        _reason_text = "；".join(_cleaned_reasons) or FREASON["spirit_fallback"]["text"]
        factor_contributions.append({
            "name": "六神辅助",
            "factor": "spirit",
            "score": round(spirit_adjustment, 2),
            "reason": _reason_text,
        })
    if dmb_adjustment != 0:
        factor_contributions.append({
            "name": "日月合用神",
            "factor": "day_month_bond",
            "score": round(dmb_adjustment, 2),
            "reason": _user_reason(dmb_reason, FREASON["day_month_bond"]["text"])
        })
    if sb_adjustment != 0:
        factor_contributions.append({
            "name": "六破损伤",
            "factor": "six_breaks",
            "score": round(sb_adjustment, 2),
            "reason": _user_reason(sb_reason, FREASON["six_break"]["text"])
        })
    if combo_break_adjustment != 0:
        factor_contributions.append({
            "name": "三合受损",
            "factor": "combo",
            "score": round(combo_break_adjustment, 2),
            "reason": _user_reason(combo_break_reason, FREASON["combo_break"]["text"])
        })
    if yuan_shen_bond_adjustment != 0:
        factor_contributions.append({
            "name": "原神贪合忘生",
            "factor": "yuan_shen_bond",
            "score": round(yuan_shen_bond_adjustment, 2),
            "reason": _user_reason(yuan_shen_bond_reason, FREASON["yuanshen_bond"]["text"])
        })
    if officer_tomb_adjustment != 0:
        factor_contributions.append({
            "name": "随官入墓",
            "factor": "tomb",
            "score": round(officer_tomb_adjustment, 2),
            "reason": _user_reason(officer_tomb_reason, FREASON["officer_tomb"]["text"])
        })
    if fu_shen_adjustment != 0:
        # 单项阻力不等于合评禁出。缺合评的旧档只标注局部作用。
        can_emerge = adj.get("fu_can_emerge")
        if fu_shen_adjustment < 0:
            name = ("伏神不得出" if can_emerge is False else
                    "伏神有引拨但受阻" if can_emerge is True else "伏神受阻")
        else:
            name = "伏神得出" if can_emerge is True else "伏神得助"
        factor_contributions.append({
            "name": name,
            "factor": "fu_shen",
            "score": round(fu_shen_adjustment, 2),
            "reason": _user_reason(
                fu_shen_note,
                name,
            )
        })
    if pattern_adjustment != 0:
        factor_contributions.append({
            "name": "特殊格局",
            "factor": "pattern",
            "score": round(pattern_adjustment, 2),
            "reason": _user_reason(pattern_verdict_note, FREASON["special_pattern"]["text"])
        })
    if classical_adj != 0:
        factor_contributions.append({
            "name": "古籍格局加减",
            "factor": "classical",
            "score": round(classical_adj, 2),
            "reason": "；".join(_user_reason(n) for n in classical_notes[:2]) if classical_notes else FREASON["classical_fallback"]["text"]
        })
    # 持世是推演上下文，若有加减已经进专门规则，不另配一套虚拟分数。
    if adj.get("self_ke_adjustment"):
        factor_contributions.append({
            "name": "世爻自克", "factor": "self_ke",
            "score": round(adj["self_ke_adjustment"], 2),
            "reason": _user_reason(adj["self_ke_note"]),
        })
    if bing_yao_adjustment != 0:
        factor_contributions.append({
            "name": "病药",
            "factor": "bing_yao",
            "score": round(bing_yao_adjustment, 2),
            "reason": "；".join(bing_yao_reasons) if bing_yao_reasons else "病药平衡",
        })
    factor_contributions.sort(key=lambda x: abs(x["score"]), reverse=True)
    return factor_contributions
