# -*- coding: utf-8 -*-
"""六爻叙述层：唯一正文出口（CONTRACT §一）。输入 analyze JSON，只做正文装配，
不 import analyze/step 模块、不重算象数；文案表读不到即抛错。
"""
from __future__ import annotations

import os as _ks_os, sys as _ks_sys

_ks_d = _ks_os.path.dirname(_ks_os.path.abspath(__file__))
if _ks_d not in _ks_sys.path:
    _ks_sys.path.insert(0, _ks_d)

from kernel_path import ensure_kernel_on_path as _ensure_kernel

_ensure_kernel(__file__)


import re

from chain_verdicts import NARRATIVE_HINTS  # noqa: E402
from chain_tables import question_subject

try:
    from advice_framework import ensure_section_advice
except ImportError:
    from scripts.advice_framework import ensure_section_advice

from narrative_assembly import (  # noqa: E402
    NARRATIVE_TEMPLATES as _NARRATIVE_TPL,
    build_reasoning_chain,
    build_summary,
    material_flip as has_material_flip,
    use_step,
)


def _pos_name(p) -> str:
    try:
        p = int(p)
    except Exception:
        return str(p or "")
    return {1: "初爻", 2: "二爻", 3: "三爻", 4: "四爻", 5: "五爻", 6: "上爻"}.get(p, f"{p}爻")


def _reading_status(result: dict, conflict: str) -> tuple[str, str]:
    """将已算方向置于原问题下。地点、期限和取用未明的问句不能拿吉凶代答。"""
    chain = result.get("thinking_chain") or {}
    s2 = chain.get("step2_use_god_identification") or {}
    con = result.get("conclusion") or {}
    verdict = con.get("方向") or (chain.get("step5_synthesis") or {}).get("verdict") or "未定"
    context = s2.get("question_context") or {}
    focus = question_subject(context)
    policy = s2.get("use_god_policy") or {}
    window = con.get("应期窗口") or {}
    tpl = _NARRATIVE_TPL["reading"]
    judgment = con.get("judgment") or {}
    if "价势" in str(judgment.get("cell") or "") and not window.get("期限限制"):
        return "价势", tpl["price_axis"].format(focus=focus, verdict=verdict)
    if context.get("advice") == "寻人":
        return "寻人", tpl["missing_person"]
    if context.get("advice") in ("疾病", "胎产"):
        return "健康问题", tpl["health"]
    if policy:
        if policy.get("kind") == "profile_limited":
            return "口径受限", policy["why"]
        if policy.get("kind") == "weather_unclear":
            return "需明确天气", tpl["weather_unclear"]
        if policy.get("kind") == "weather_temperature":
            return "天气边界", tpl["weather_temperature"]
        if policy.get("key"):
            return "取用待确认", tpl["weak"].format(key=policy["key"])
        return "待补充", tpl["limited"]
    if context.get("ask") == "地点":
        image = (result.get("xiang") or {}).get("class_image") or {}
        direction = image.get("search_direction")
        return "寻物线索", tpl["location"] + (tpl["direction"].format(direction=direction) if direction else "")
    if window.get("期限限制"):
        issue = window["期限限制"]
        if issue["限制"] == "holiday":
            return "期限待换算", tpl["lunar_holiday"]
        return "期限待确认", f"「{issue['原词']}」" + tpl["deadline_issue"][issue["限制"]]
    if re.search(r"春节|中秋|端午|清明|除夕|元宵|七夕|中元|重阳|腊八",
                 str(result.get("question") or "")) and not window.get("所问时段"):
        return "期限待换算", tpl["lunar_holiday"]
    if judgment.get("cell") == "不适用·求合范围":
        return "求合范围受限", judgment["why"]
    receipt = context.get("advice") == "回款"
    if (chain.get("step4_change_analysis") or {}).get("rescue_dispute"):
        return "判断有分歧", tpl["rescue_dispute"]
    if window.get("所问单位"):
        unit = window["所问单位"]
        if not window.get("分级候选"):
            return "应期受限", f"本次没有符合条件的{unit}份线索，无法判断具体{unit}份。"
        return f"{unit}份参考", f"{focus}只能按{unit}份核对，不能细定到日。"
    if window.get("候选月") and not window.get("候选"):
        return "月份参考", f"{focus}暂时只能按月看，无法定到具体日子。"
    if window.get("所问时段") and not window.get("候选"):
        if context.get("payer"):
            return "还款进度", tpl["no_match"] + tpl["receipt"]["payer"]
        return "期内无候选", tpl["no_match"]
    if context.get("payer"):
        return "还款进度", tpl["receipt"]["payer"]
    if context.get("ask") == "时间":
        if receipt:
            return "应期参考", tpl["receipt"]["time"] if window.get("候选") else tpl["no_dates"]
        return "应期参考", tpl["time"].format(focus=focus)
    if context.get("advice") == "天气":
        signal = con.get("说明") or (chain.get("step5_synthesis") or {}).get("verdict_description")
        if signal:
            return "天气", tpl["weather"].format(signal=signal.rstrip("。"))
    if has_material_flip(chain):
        step = chain["step5_synthesis"]
        pending = step.get("material_sensitivity") or {}
        fu = step.get("fu_sensitivity") or {}
        parts = []
        if pending.get("flip"):
            parts.append(tpl["material_flip"].format(
                issues="、".join(pending["issues"]), verdict=verdict, other=pending["without_verdict"], pause=""))
        if fu.get("flip"):
            parts.append(tpl["fu_flip"].format(
                support=tpl["fu_support"] if fu.get("can_emerge") is True else "",
                verdict=verdict, other=fu["without_verdict"]))
        return "方向待核", "".join(parts) + ("" if conflict else tpl["material_pause"])
    opening = _NARRATIVE_TPL["verdict_openings"].get(verdict)
    answer = f"{focus}方面，{opening}。" if opening else f"{focus}的卦象倾向为「{verdict}」。"
    # 判定表只供并行复核，不让其覆盖原 verdict（CONTRACT §四）。
    direction = (con.get("judgment") or {}).get("direction")
    if (direction in ("滞", "不成") and "吉" in verdict) or (direction == "成" and "凶" in verdict):
        return "判断有分歧", tpl["conflict"].format(focus=focus, verdict=verdict, direction=direction)
    if conflict:
        return "卦体待核", conflict
    if receipt:
        period = (window.get("所问时段") or {}).get("原词") or ""
        kind = "uncertain"
        if verdict in ("大吉", "吉"):
            kind = "favorable"
        elif verdict == "平吉":
            kind = "mixed"
        elif "凶" in verdict or verdict == "平/不利":
            kind = "unfavorable"
        return "到账判断", tpl["receipt"][kind].format(period=period)
    return verdict, answer


def _strength_sentence(s2: dict, s3: dict) -> str:
    sel = s2.get("selected_use_god") or {}
    cat = s2.get("use_god_category") or "用神"
    if s2.get("use_god_policy"):
        kind = s2["use_god_policy"].get("kind")
        if kind in ("weather_unclear", "weather_temperature", "profile_limited"):
            return ""
        return "用神未定，先核实双方关系。" if kind == "relationship_unclear" else f"暂取{cat}，需先确认取用是否合题。"
    if not sel:
        return f"取{cat}为用，未定位到具体用爻。"
    where = sel.get("name") or _pos_name(sel.get("position"))
    branch = sel.get("earthly_branch") or ""
    element = sel.get("element") or s2.get("use_god_element") or ""
    location = "伏于" if sel.get("is_fu_cang") else "在"
    terms = []
    for k, label in (("god_month_strength", "月令"), ("god_day_strength", "日辰")):
        if s3.get(k):
            terms.append(label + s3[k])
    if s3.get("is_empty"):
        terms.append("旬空" + ("（真空）" if s3.get("is_true_void") else "（假空）" if s3.get("is_false_void") else ""))
    if s3.get("is_month_break"):
        terms.append("月冲临日，按不破论" if s3.get("month_break_modifier") == 1.0 else "月破")
    if s3.get("is_an_dong"):
        terms.append("暗动")
    if s3.get("strength_level"):
        terms.append("综合旺衰为" + s3["strength_level"])
    return f"取{cat}为用，{location}{where}{branch}{element}" + ("，" + "，".join(terms) if terms else "") + "。"


def _strip_internal_scores(text: str) -> str:
    """只删内部数值，不根据数值另算一个旺衰档位。"""
    return re.sub(r"[（(]\s*(?:量化参考[^）)]*|[+-]?\d+(?:\.\d+)?%?)\s*[）)]", "", text or "")


def _line_effect(row: dict) -> str:
    # 保留作用对象和生克，不让单爻的强弱修饰语冒充整卦方向。
    effect = _strip_internal_scores(row.get("effect_on_usegod")).rstrip("。")
    return re.sub(r"(?:，大[吉凶]|（大[吉凶]）)", "", effect)


def _change_sentence(s4: dict) -> str:
    """逐爻保留实际生克对象。仇神受制和动爻直接生用不可混为一谈。"""
    if not s4:
        return ""
    if not s4.get("has_moving_lines") or not s4.get("details"):
        return (s4.get("net_effect_description") or "无明动") + "。"
    bits = []
    for row in s4.get("details") or []:
        name = row.get("name") or _pos_name(row.get("position"))
        rel = row.get("original_relation") or ""
        change = row.get("change_type") or ""
        effect = _line_effect(row)
        bits.append(f"{name}{rel}{change}" + (f"，{effect}" if effect else ""))
    net = s4.get("net_effect_description")
    if net:
        bits.append(f"动变合看，{net}")
    return "。".join(bits) + "。" if bits else ""


def timing_sentence(result: dict, *, comparison: bool = False) -> str:
    """只读 analyze 按所问单位选出的候选。对应规则按同一次序列在研究层。"""
    s2 = (result.get("thinking_chain") or {}).get("step2_use_god_identification") or {}
    context = s2.get("question_context") or {}
    if context.get("advice") in ("疾病", "胎产"):
        return _NARRATIVE_TPL["reading"]["health_timing"]
    if s2.get("use_god_policy") or context.get("ask") == "地点" or context.get("advice") == "寻人":
        return ""
    con = result.get("conclusion") or {}
    window = con.get("应期窗口") or {}
    if window.get("期限限制"):
        return ""
    dates = window.get("候选") or []
    limit = window.get("所问时段")
    prefix = ""
    if limit:
        interval = limit["起"] + (f" 至 {limit['止']}" if limit["起"] != limit["止"] else "")
        prefix = f"所问{limit['原词']}为 {interval}。"
        if "小时" in limit["原词"]:
            prefix += _NARRATIVE_TPL["reading"]["hour_projection"]
    unit = window.get("所问单位")
    periods = window.get("分级候选") or []
    months = window.get("候选月") or []
    tpl = _NARRATIVE_TPL["reading"]["comparison"]
    name = tpl["names"].get((result.get("profile") or {}).get("id")) if comparison else None
    if comparison and not (dates or periods or months):
        # 主盘停取时，只标明有候选的口径和粒度，不移用对照盘的具体时段。
        peer = result.get("profile_comparison") or {}
        other = (peer.get("conclusion") or {}).get("应期窗口") or {}
        peer_name = tpl["names"].get((peer.get("profile") or {}).get("id"))
        if peer_name and other.get("所问单位") == unit and not other.get("期限限制"):
            if unit and other.get("分级候选"):
                return prefix + tpl["timing"].format(name=peer_name, level=unit + "份")
            if not unit and (other.get("候选") or other.get("候选月")):
                level = "日" if other.get("候选") else "月份"
                return prefix + tpl["timing"].format(name=peer_name, level=level)
        if con.get("方向") == "未定":
            return prefix
    if unit:
        if not periods:
            return prefix + "单凭日期线索无法推出相应的月份或年份。"
        items = "、".join(f"{row['token']}（{row['period']}）" for row in periods)
        if name:
            return prefix + tpl["periods"].format(name=name, unit=unit, items=items)
        return prefix + f"按推演优先顺序，各候选地支最近对应的时段为{items}。范围按节气划分，只供核对进展。"
    if not dates:
        if months:
            wording = tpl["months"] if name else _NARRATIVE_TPL["reading"]["months"]
            return prefix + wording.format(name=name, items="、".join(months))
        return prefix or _NARRATIVE_TPL["reading"]["no_dates"]
    if window.get("日支复现"):
        prefix += _NARRATIVE_TPL["reading"]["recurrence"]
    items = "、".join(dates)
    if name:
        return prefix + tpl["dates"].format(name=name, items=items)
    return prefix + _NARRATIVE_TPL["reading"]["dates"].format(items=items)


def _build_explain_summary(factor_contribs: list, changes: list | None = None) -> str:
    """方向以显式 polarity 为先。旺衰的正数是量值，不能当作有利的证据。"""
    sides = {1: [], -1: []}
    for fc in sorted(factor_contribs or [], key=lambda f: -abs(f.get("score") or 0)):
        score = fc.get("score") or 0
        polarity = fc.get("polarity")
        if polarity is None:
            polarity = (score > 0) - (score < 0)
        if not polarity or fc.get("factor") == "shi_yao":
            continue
        name = fc.get("name") or ""
        raw = _strip_internal_scores(fc.get("reason"))
        reason = re.split(r"[，。；,;]", re.sub(r"【[^】]*】", "", raw), maxsplit=1)[0].strip()
        if fc.get("factor") == "change" and changes:
            rows = [row for row in changes if not row.get("support_bound")
                    and (row.get("effect_score") or 0) * polarity > 0]
            if rows:
                row = max(rows, key=lambda x: abs(x["effect_score"]))
                reason = _line_effect(row)
                name = row.get("name") or _pos_name(row.get("position"))
            elif polarity > 0 and any(row.get("support_bound") for row in changes):
                # 历史分析的动变因子仍可能按本位正分标为助力。
                continue
        if reason and reason != name:
            name += f"（{reason}）"
        if name and name not in sides[polarity]:
            sides[polarity].append(name)
    return "".join(label + "、".join(sides[sign][:1]) + "。"
                   for sign, label in ((1, "助力在于"), (-1, "阻力在于")) if sides[sign])


def _resolve_bing_yao_shensha(result: dict) -> tuple[dict, dict]:
    """仅读取分析结果，历史记录缺失时省略。"""
    concl = result.get("conclusion") or {}
    bing = result.get("bing_yao") or {}
    if not bing and isinstance(concl.get("病药"), dict):
        bing = concl["病药"]
    shen = result.get("shensha_panel") or {}
    if not shen and isinstance(concl.get("星煞"), dict):
        shen = concl["星煞"]
    return bing or {}, shen or {}


def _line_on_pos(line_name, use_pos) -> bool:
    """爻名（初六/九三/上九…）是否落在用神爻位。"""
    try:
        p = int(use_pos)
    except Exception:
        return False
    mark = {1: "初", 2: "二", 3: "三", 4: "四", 5: "五", 6: "上"}.get(p)
    return bool(mark) and mark in str(line_name or "")


def _line_plain(line_name, tpl: dict) -> str:
    s = str(line_name or "")
    words = (tpl.get("line_words") or {})
    for key, word in words.items():
        if key in s:
            return word
    return s


def _bing_yao_paragraph(result: dict) -> str:
    """病药短段：列出病与药，口吻偏向/有…信号/结构上（口径诚实）。"""
    tpl = _NARRATIVE_TPL.get("bing_yao") or {}
    if not tpl:
        return ""
    bing, _ = _resolve_bing_yao_shensha(result)
    illness = (bing or {}).get("illness") or []
    medicine = (bing or {}).get("medicine") or []
    if not illness and not medicine:
        return ""

    def labels(items):
        return "、".join(dict.fromkeys(x["label"] for x in items if x.get("label")))

    parts = []
    if illness:
        parts.append("制约条件有" + labels(illness))
    if medicine:
        parts.append("可缓解的条件有" + labels(medicine))
    return "病药取象中，" + "。".join(parts) + "。" if parts else ""


def _shensha_paragraph(result: dict, use_pos=None) -> str:
    """星煞短提及：仅临爻/临日，不吉凶夸张；无命中不硬造段。"""
    tpl = _NARRATIVE_TPL.get("shensha") or {}
    if not tpl:
        return ""
    _, shen = _resolve_bing_yao_shensha(result)
    stars = (shen or {}).get("shensha") or []
    if not stars:
        return ""

    max_items = int(tpl.get("max_items") or 3)
    joiner = tpl.get("joiner") or "；"
    seen: set[str] = set()
    mentions: list[str] = []

    def _push(text: str, key: str) -> None:
        if text and key not in seen and len(mentions) < max_items:
            mentions.append(text)
            seen.add(key)

    for s in stars:
        if not isinstance(s, dict):
            continue
        name = str(s.get("name") or "")
        if not name:
            continue
        on_lines = s.get("on_lines") or []
        if any(_line_on_pos(ln, use_pos) for ln in on_lines):
            _push((tpl.get("on_use_god") or "{name}临用爻").format(name=name), name)
    for s in stars:
        if not isinstance(s, dict):
            continue
        name = str(s.get("name") or "")
        if not name or name in seen:
            continue
        on_lines = [ln for ln in (s.get("on_lines") or []) if not _line_on_pos(ln, use_pos)]
        if on_lines:
            line = _line_plain(on_lines[0], tpl)
            _push((tpl.get("on_line") or "{name}临{line}").format(name=name, line=line), name)
    for s in stars:
        if not isinstance(s, dict):
            continue
        name = str(s.get("name") or "")
        if not name or name in seen:
            continue
        if s.get("on_day"):
            _push((tpl.get("on_day") or "{name}临日").format(name=name), name)

    if not mentions:
        return ""
    lead = tpl.get("lead") or ""
    tail = tpl.get("tail") or ""
    core = f"{lead}{joiner.join(mentions)}"
    return f"{core}。{tail}".strip() if tail else f"{core}。"


# ────────────────────────────────────────────────────────────────
# human_narrative 部分：解读正文编排与导出
# ────────────────────────────────────────────────────────────────

def _ensure_thinking_chain(result: dict) -> dict:
    """已停用——铁律一合规清理。"""
    raise RuntimeError(
        "thinking_chain 缺失，不应在交付路径外就地重建——"
        "请检查上游 analyze / run_thinking_chain 是否执行成功；"
        "铁律一（SKILL.md）要求机械运算统一由主线引擎完成。"
    )


def _comparison_note(result: dict) -> tuple[str, bool]:
    """返回原盘对照说明及是否已明确主判或停判。旧档不补算，等级差不作反向。"""
    peer = result.get("profile_comparison") or {}
    diff = {item["stage"] for item in peer.get("differences") or []}
    if "判断" not in diff and not {"取用", "应期"} <= diff:
        return "", False
    tpl = _NARRATIVE_TPL["reading"]["comparison"]
    notes = []
    labels = []
    pending = False
    covers_primary = False
    for side in (result, peer):
        name = tpl["names"].get((side.get("profile") or {}).get("id"))
        trace = side.get("rule_trace") or []
        if peer.get("auto_review"):
            from rule_trace import reviewed_conditions
            trace = reviewed_conditions(side)
        direction = (side.get("conclusion") or {}).get("方向")
        if not name or not trace or not direction:
            return "", False
        restriction = next((r.get("limitation") for r in trace if r.get("stage") == "限制"), "")
        if restriction:
            return tpl["limit"].format(name=name, reason=restriction.rstrip("。") + "。"), False
        labels.append((name, direction))
        evidence = {}
        for row in trace:
            if row.get("condition"):
                evidence.setdefault(row["stage"], []).append(row["condition"].rstrip("。"))
        facts = []
        if "取用" in diff and evidence.get("取用"):
            facts.append(evidence["取用"][0])
        if evidence.get("综合"):
            facts.append(evidence["综合"][0])
        else:
            strength = evidence.get("旺衰") or []
            if strength:
                facts.append(strength[-1])
            if "动变" in diff or not strength:
                moves = evidence.get("动变") or []
                if moves:
                    # 旁爻也会提及用神。仅从本侧可用的记录中优先取用神本爻。
                    pos = _pos_name((side.get("chart_summary") or {}).get("用神爻"))
                    facts.append(next((m for m in moves if pos and m.startswith(pos)), moves[0]))
        if not facts:
            return "", False
        paused = direction == "未定"
        pending |= paused
        key = "pause" if paused else "side"
        # 已存综合条件中带有停判句。只将这句提到书名旁，保留前后条件及附注。
        pause = tpl["pause_marker"]
        if paused and pause in facts[-1]:
            key = "pause_dates"
            facts[-1] = facts[-1].removeprefix("变支待裁，").replace(pause, "", 1)
        if side is result:
            covers_primary = key in ("side", "pause_dates")
        notes.append(tpl[key].format(name=name, direction=direction, facts="，".join(facts)))
    (left, a), (right, b) = labels
    same = a == b or any(k in a and k in b for k in ("吉", "凶"))
    if same and a != b:
        notes = [tpl["same"].format(left=left, a=a, right=right, b=b)]
    elif not pending and not same:
        notes.append(tpl["different"])
    return "".join(notes), covers_primary


def build_human_narrative(result: dict) -> dict:
    """
    生成完整解读正文（唯一交付口吻）。
    兼容旧字段名，便于报告/门户复用。
    """
    if not result.get("thinking_chain"):
        result = dict(result)  # 浅拷贝避免污染原始数据
        result["thinking_chain"] = _ensure_thinking_chain(result)

    tc = result.get("thinking_chain") or {}
    s1 = tc.get("step1_situational_reading") or {}
    s2 = use_step(tc)
    s3 = tc.get("step3_strength_analysis") or {}
    s4 = tc.get("step4_change_analysis") or {}
    s5 = tc.get("step5_synthesis") or {}

    question = result.get("question") or ""
    hex_name = (result.get("original_hexagram") or {}).get("name") or s1.get("hexagram_name") or ""
    changed_name = ((result.get("changed_hexagram") or {}).get("name")) or ""
    palace = (result.get("original_hexagram") or {}).get("palace") or s1.get("palace") or ""
    generation = (result.get("original_hexagram") or {}).get("generation") or ""
    dt = result.get("divination_time") or {}
    empty = result.get("empty_branches") or []

    verdict = s5.get("verdict") or "未知"
    # T29 第二批：读三段 verdict 新字段（旧 verdict 作为 fallback）
    present_verdict = s5.get("present_verdict") or verdict
    rescue_verdict = s5.get("rescue_verdict") or verdict
    score = s5.get("final_score")
    conf = s5.get("signal_strength", s5.get("confidence"))
    use_cat = s2.get("use_god_category") or "用神"
    use_el = s2.get("use_god_element") or ""
    use_br = (s2.get("selected_use_god") or {}).get("earthly_branch") or s3.get("use_god_branch") or ""
    use_pos = (s2.get("selected_use_god") or {}).get("position")
    strength = s3.get("strength_level") or ""
    special = s5.get("special_pattern") or {}
    special_pat = special.get("pattern") if isinstance(special, dict) else ""
    factor_contribs = s5.get("factor_contributions") or []
    context = s2.get("question_context") or {}
    focus = question_subject(context)
    limited = bool(s2.get("use_god_policy")) or context.get("advice") in ("疾病", "胎产", "寻人", "天气")
    if context.get("ask") == "地点":
        limited = True
    conflict = next((w["message"] for w in result.get("warnings") or []
                     if w.get("code") == "HEXAGRAM_CLASS_CONFLICT" and w.get("message")), "")
    reading_label, answer = _reading_status(result, conflict)
    # 期限、问时和取用边界可先回答，但不能在长文或建议中暗用不稳定方向。
    material_flip = has_material_flip(tc)
    if reading_label == "求合范围受限" or material_flip:
        limited = True
    note, covers_primary = "", False
    if not limited and reading_label not in ("价势", "期限待确认", "期限待换算", "应期受限"):
        note, covers_primary = _comparison_note(result)
    if covers_primary and reading_label == "判断有分歧":
        # 对照已经说明主判和暂停条件，只补题类反证。单侧受限时仍需保留原答。
        tpl = _NARRATIVE_TPL["reading"]["comparison"]
        if s4.get("rescue_dispute"):
            answer = ""
        else:
            answer = tpl["conflict"].format(focus=focus, direction=result["conclusion"]["judgment"]["direction"])
    # 期限、健康或题类反证优先，但仍要交代合冲冲突，后文也不能继续按原判词推断。
    if conflict:
        limited = True
        if reading_label != "卦体待核":
            answer += conflict
    # 用神的推进条件只说明后续机会，不能替代当下综合判词或推定日期。
    if not limited and context.get("ask") == "趋势" and not context.get("payer"):
        advance = next((row for row in s4.get("details", [])
                        if row.get("line_role") == "用神" and row.get("advance_state")), None)
        if advance and reading_label not in ("期内无候选", "期限待换算", "期限待确认", "应期受限"):
            key = "day_support" if advance.get("advance_support") else advance["advance_state"]
            outlook = _NARRATIVE_TPL["reading"]["advance_outlook"].get(key, "")
            if reading_label == "判断有分歧" and outlook:
                answer = outlook
            else:
                answer += outlook
    if not limited and not context.get("payer"):
        answer += s5.get("collection_note") or ""
    answer += note

    title_bits = []
    if question:
        title_bits.append(focus)
    if hex_name:
        title_bits.append(hex_name + ("之" + changed_name if changed_name else "卦"))
    title = " · ".join(title_bits) if title_bits else "六爻解读"

    hex_desc = f"{hex_name}"
    if palace or generation:
        hex_desc += f"（{palace}宫{('·' + generation) if generation else ''}）"
    if changed_name:
        hex_desc += f"，变卦{changed_name}"
    time_desc = ""
    if dt:
        time_desc = f"{dt.get('month_stem_branch','')}月 {dt.get('day_stem_branch','')}日".strip()
    empty_desc = f"旬空{('、'.join(empty))}" if empty else ""

    p1 = answer
    scene = f"本卦{hex_desc}"
    if time_desc:
        scene += f"，{time_desc}"
    if empty_desc:
        scene += f"，{empty_desc}"
    scene += "。"
    p2 = _strength_sentence(s2, s3)
    timing_plain = "" if reading_label == "求合范围受限" else timing_sentence(result, comparison=bool(note))
    if timing_plain and timing_plain in answer:
        timing_plain = ""
    advice = [] if reading_label == "求合范围受限" else ensure_section_advice(dict(result), factual_only=bool(conflict) or material_flip)
    plain_reason = ""
    if not limited and context.get("advice") == "回款" and not context.get("payer"):
        plain_reason = _NARRATIVE_TPL["reading"]["receipt"]["conditional"]
    caveat = NARRATIVE_HINTS["disclaimer"]
    conf_note = ""
    body = [p1, scene, p2]
    explain_summary = ""
    if not limited:
        if reading_label == "判断有分歧" and s4.get("rescue_dispute"):
            body.append(s5["verdict_description"])
        elif reading_label == "判断有分歧":
            judgment = result["conclusion"]["judgment"]
            tpl = _NARRATIVE_TPL["reading"]
            why = tpl["overlay_reasons"].get(judgment.get("overlay"), "")
            body.append(tpl["disagreement"].format(focus=focus, verdict=verdict,
                        direction=judgment["direction"], why=f"（{why}）" if why else ""))
        elif reading_label in ("到账判断", "应期参考"):
            body.append(f"综合判词为「{verdict}」。")
        if rescue_verdict != present_verdict:
            body.append(f"当前为「{present_verdict}」，若救应条件成立，倾向可转为「{rescue_verdict}」。")
        explain_summary = _build_explain_summary(factor_contribs, s4.get("details"))
        change = s5.get("verdict_change") or {}
        if (change.get("reason") and change.get("before") != change.get("after")
                and reading_label in (verdict, "判断有分歧")):
            reason = _strip_internal_scores(change["reason"]).rstrip("。")
            explain_summary += f"由「{change['before']}」调到「{change['after']}」的依据是{reason}。"
        detail = _NARRATIVE_TPL["special_sentences"]["other_pattern"].format(pat=special_pat) if special_pat else ""
        body.extend(x for x in (_change_sentence(s4), detail,
                                explain_summary, _bing_yao_paragraph(result),
                                _shensha_paragraph(result, use_pos=use_pos)) if x)
    lead = p1

    process = []
    for label, text in (
        ("观局", s1.get("summary_text") or ""),
        ("定用", s2.get("summary_text") or ""),
        ("断旺", s3.get("summary_text") or ""),
        ("察变", s4.get("summary_text") or ""),
        ("综合", s5.get("summary_text") or ""),
    ):
        if text:
            process.append({"label": label, "text": str(text)})

    # 355 批：analyze 不再产叙述链/总摘要；从同一批 step 事实重建（旧 JSON 仍优先原键）
    rc_lines = tc.get("reasoning_chain") or build_reasoning_chain(result)
    summary_text = build_summary(result)

    return {
        "title": title,
        "question": question,
        "hexagram": hex_name,
        "changed_hexagram": changed_name,
        "verdict": verdict,
        "final_score": score,
        "signal_strength": conf,
        "confidence": conf,
        "headline": answer,
        "reading_label": reading_label,
        "limited": limited,
        "lead": lead,
        "body": body,
        "reading": "\n\n".join(body),
        "timing_plain": timing_plain,
        "advice": list(advice)[:4],
        "caveat": caveat,
        "confidence_note": conf_note,
        "classical_quotes": [],
        "process": process,
        "plain_summary": body[0] if body else "",
        "plain_reason": plain_reason,
        "what_it_means": explain_summary,
        "use_god": {
            "category": use_cat,
            "element": use_el,
            "branch": use_br,
            "position": use_pos,
            "strength": strength,
            "strength_plain": p2,
        },
        "special_pattern": special_pat or "",
        "reasoning_chain": rc_lines,
        "summary_text": summary_text,
        "factor_contributions": factor_contribs,
        "explain_summary": explain_summary,
    }


def render_human_markdown(narrative: dict) -> str:
    """导出为一篇完整解读，而不是「人话章节 + 附录」两张皮。"""
    if not narrative:
        return ""
    lines = [f"# {narrative.get('title') or narrative.get('headline') or '六爻解读'}", ""]
    if narrative.get("question"):
        lines += [f"问：{narrative['question']}", ""]
    for para in narrative.get("body") or []:
        lines += [para, ""]
    if narrative.get("timing_plain"):
        lines += [f"**应期**：{narrative['timing_plain']}", ""]
    lines += ["**可以这样做**："]
    for i, a in enumerate(narrative.get("advice") or [], 1):
        lines.append(f"{i}. {a}")
    if narrative.get("confidence_note"):
        lines += ["", narrative["confidence_note"]]
    process = narrative.get("process") or []
    if process:
        lines += ["", "---", "", "## 推演过程（备查）", ""]
        for p in process:
            lines.append(f"**{p['label']}**：{p['text']}")
    lines += ["", "---", narrative.get("caveat") or ""]
    return "\n".join(lines)


build_reading = build_human_narrative
