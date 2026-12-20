# -*- coding: utf-8 -*-
"""六爻叙述层：唯一正文出口（CONTRACT §一）。输入 analyze JSON，只做正文装配，
不 import analyze/step 模块、不重算象数；文案表读不到即抛错。
"""
from __future__ import annotations

import os as _ks_os, sys as _ks_sys

_ks_d = _ks_os.path.dirname(_ks_os.path.abspath(__file__))
if _ks_d not in _ks_sys.path:
    _ks_sys.path.insert(0, _ks_d)

from kernel_path import ensure_kernel_on_path as _ensure_kernel, load_data_json

_ensure_kernel(__file__)


import re

from chain_verdicts import NARRATIVE_HINTS  # noqa: E402

try:
    from advice_framework import ensure_section_advice
except ImportError:
    from scripts.advice_framework import ensure_section_advice

from narrative_assembly import build_reasoning_chain, build_summary  # noqa: E402  355 批 fact builder

_NARRATIVE_TPL = load_data_json("narrative_templates.json", required=("reading", "verdict_openings"))

def _pos_name(p) -> str:
    try:
        p = int(p)
    except Exception:
        return str(p or "")
    return {1: "初爻", 2: "二爻", 3: "三爻", 4: "四爻", 5: "五爻", 6: "上爻"}.get(p, f"{p}爻")


def _reading_status(result: dict) -> tuple[str, str]:
    """将已算方向置于原问题下。地点、期限和取用未明的问句不能拿吉凶代答。"""
    chain = result.get("thinking_chain") or {}
    s2 = chain.get("step2_use_god_identification") or {}
    con = result.get("conclusion") or {}
    verdict = con.get("方向") or (chain.get("step5_synthesis") or {}).get("verdict") or "未定"
    context = s2.get("question_context") or {}
    focus = context.get("focus") or "所问之事"
    policy = s2.get("use_god_policy") or {}
    window = con.get("应期窗口") or {}
    tpl = _NARRATIVE_TPL["reading"]
    if "价势" in str((con.get("judgment") or {}).get("cell") or ""):
        return "价势", tpl["price_axis"].format(focus=focus, verdict=verdict)
    if context.get("advice") == "寻人":
        return "寻人", tpl["missing_person"]
    if context.get("advice") in ("疾病", "胎产"):
        return "健康问题", tpl["health"]
    if policy:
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
    if re.search(r"春节|中秋|端午|清明|除夕|元宵|七夕|中元|重阳|腊八",
                 str(result.get("question") or "")) and not window.get("所问时段"):
        return "期限待换算", tpl["lunar_holiday"]
    if window.get("候选月") and not window.get("候选"):
        return "月份参考", f"{focus}暂时只能按月看，无法定到具体日子。"
    if window.get("所问时段") and not window.get("候选"):
        return "期内无候选", tpl["no_match"]
    if context.get("ask") == "时间":
        return "应期参考", tpl["time"].format(focus=focus)
    if context.get("advice") == "天气":
        signal = con.get("说明") or (chain.get("step5_synthesis") or {}).get("verdict_description")
        if signal:
            return "天气", tpl["weather"].format(signal=signal.rstrip("。"))
    opening = _NARRATIVE_TPL["verdict_openings"].get(verdict)
    answer = f"{focus}方面，{opening}。" if opening else f"{focus}的卦象倾向为「{verdict}」。"
    # 判定表只供并行复核，不让其覆盖原 verdict（CONTRACT §四）。
    direction = (con.get("judgment") or {}).get("direction")
    if (direction in ("滞", "不成") and "吉" in verdict) or (direction == "成" and "凶" in verdict):
        judgment = con["judgment"]
        # 按实际命中的条件解释，不照搬古籍中的绝对断语。
        why = tpl["overlay_reasons"].get(judgment.get("overlay"), "")
        if not why:
            why = (judgment.get("why") or "").removeprefix("题类覆盖：")
        return "判断有分歧", tpl["disagreement"].format(
            focus=focus, verdict=verdict, direction=direction, why=f"（{why}）" if why else "")
    return verdict, answer


def _strength_sentence(s2: dict, s3: dict) -> str:
    sel = s2.get("selected_use_god") or {}
    cat = s2.get("use_god_category") or "用神"
    if s2.get("use_god_policy"):
        kind = s2["use_god_policy"].get("kind")
        if kind in ("weather_unclear", "weather_temperature"):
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
        terms.append("月破")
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
        bits.append(f"动变合看为{net}")
    return "。".join(bits) + "。" if bits else ""


def timing_sentence(result: dict) -> str:
    """只读 analyze 选出的候选日和对应规则，不在解读层另推日期。"""
    s2 = (result.get("thinking_chain") or {}).get("step2_use_god_identification") or {}
    context = s2.get("question_context") or {}
    if context.get("advice") in ("疾病", "胎产"):
        return _NARRATIVE_TPL["reading"]["health_timing"]
    if s2.get("use_god_policy") or context.get("ask") == "地点" or context.get("advice") == "寻人":
        return ""
    con = result.get("conclusion") or {}
    window = con.get("应期窗口") or {}
    dates = window.get("候选") or []
    limit = window.get("所问时段")
    prefix = ""
    if limit:
        interval = limit["起"] + (f" 至 {limit['止']}" if limit["起"] != limit["止"] else "")
        prefix = f"所问{limit['原词']}为 {interval}。"
    if not dates:
        if window.get("候选月"):
            return prefix + _NARRATIVE_TPL["reading"]["months"].format(items="、".join(window["候选月"]))
        return prefix or _NARRATIVE_TPL["reading"]["no_dates"]
    rules = {}
    for item in con.get("应期明细") or []:
        rule = item.get("rule") or ""
        # 旧规则名中的“实空”指填实动作，不是对本盘真空/假空的又一次判定。
        if rule.startswith("出旬之日（"):
            rule = "出旬之日"
        rules.setdefault(item.get("date"), rule.replace("填实(实空)", "用神值日填实"))
    items = "、".join(d + (f"（{rules[d]}）" if rules.get(d) else "") for d in dates)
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
            rows = [row for row in changes if (row.get("effect_score") or 0) * polarity > 0]
            if rows:
                row = max(rows, key=lambda x: abs(x["effect_score"]))
                reason = _line_effect(row)
                name = row.get("name") or _pos_name(row.get("position"))
        if reason and reason != name:
            name += f"（{reason}）"
        if name and name not in sides[polarity]:
            sides[polarity].append(name)
    return "".join(label + "、".join(sides[sign][:1]) + "。"
                   for sign, label in ((1, "助力在于"), (-1, "阻力在于")) if sides[sign])


def _special_sentence(special, s3, s2, question: str) -> str:
    if not isinstance(special, dict):
        return ""
    tpl = _NARRATIVE_TPL.get("special_sentences") or {}
    pat = str(special.get("pattern") or "")
    desc = _strip_internal_scores(str(special.get("description") or ""))
    focus = (s2.get("question_context") or {}).get("focus") or "所问之事"
    empty = bool(s3.get("is_empty")) if s3 else False
    strength = str((s3 or {}).get("strength_level") or "")

    def _g(key: str, **kw) -> str:
        return (tpl.get(key) or "").format(**kw)

    if "近病逢空" in pat or "近病逢空" in desc:
        return (_NARRATIVE_TPL.get("strength_phrases") or {}).get("near_illness_void") or ""
    if "近病逢合" in pat:
        return (_NARRATIVE_TPL.get("change_sentences") or {}).get("near_he") or ""
    if "合处逢冲" in pat:
        if "婚" in focus or "婚姻" in focus:
            return _g("he_then_scatter_marriage")
        return _g("he_then_scatter", focus=focus)
    if "冲中逢合" in pat:
        return _g("chong_then_he")
    if "反吟" in pat:
        return _g("fan_yin")
    if "六冲" in pat:
        return _g("liu_chong", focus=focus)
    if "六合" in pat:
        return _g("liu_he", focus=focus)
    if "伏吟" in pat:
        return _g("fu_yin", focus=focus)
    if "游魂" in pat:
        return _g("you_hun", focus=focus)
    if "归魂" in pat:
        return _g("gui_hun", focus=focus)
    if "归禄" in pat or "禄" in pat:
        return _g("lu", focus=focus)
    if pat:
        text = _g("other_pattern_desc", pat=pat, desc=desc) if desc else _g("other_pattern", pat=pat)
        return text.rstrip("。") + "。" if text else ""
    if empty and any(x in strength for x in ("旺", "相", "中和")):
        return _g("void_but_rooted")
    return ""


def _resolve_bing_yao_shensha(result: dict) -> tuple[dict, dict]:
    """取 analyze 已有 bing_yao / shensha_panel；缺失时从思维链机械补算。"""
    concl = result.get("conclusion") or {}
    bing = result.get("bing_yao") or {}
    if not bing and isinstance(concl.get("病药"), dict):
        bing = concl["病药"]
    shen = result.get("shensha_panel") or {}
    if not shen and isinstance(concl.get("星煞"), dict):
        shen = concl["星煞"]
    if bing and shen:
        return bing, shen

    tc = result.get("thinking_chain") or {}
    s2 = tc.get("step2_use_god_identification") or {}
    s3 = tc.get("step3_strength_analysis") or {}
    if not s3:
        for v in tc.values():
            if isinstance(v, dict) and "strength_level" in v:
                s3 = v
                break
    try:
        from bing_yao_shensha import attach_shensha, evaluate_bing_yao
        if not bing and (s2 or s3):
            bing = evaluate_bing_yao(s2, s3, tc.get("step5_synthesis") or {})
        if not shen and result.get("divination_time"):
            shen = attach_shensha(result, s3)
    except Exception:
        pass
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


def _jiazhai_paragraph(result: dict) -> str:
    """家宅爻位取象短段（《黄金策·千金赋》家宅章）。

    出处（逐字，行号=data/sources/huangjince_dz.dz.txt）：
      L2533 夹注「凡内卦初爻为宅基，二爻为宅舍，三爻为门外，外卦四爻为父母，
            五爻为兄弟，六爻为妻财。内卦宅生人吉，外卦宅克人凶。」
      源L2536「合为门，冲为路，不论卦内之有无。」

    口径（SKILL.md 铁律三）：只说「看哪个爻」，**不断宅吉凶**；
    本段不进评分、不作吉凶断语来源（OPT-huangjince_dz-07）。
    """
    tpl = _NARRATIVE_TPL.get("jiazhai_take_image") or {}
    if not tpl:
        return ""
    question = str(result.get("question") or result.get("topic") or "")
    if not question:
        return ""
    if not any(k in question for k in (tpl.get("触发问法词") or [])):
        return ""

    yao_map = tpl.get("爻位取象_简") or tpl.get("爻位取象") or {}
    hexa = result.get("original_hexagram") or {}
    yao_lines = hexa.get("yao_lines") or []
    if not yao_lines:
        return ""
    world_pos = None
    for y in yao_lines:
        if isinstance(y, dict) and y.get("is_world"):
            world_pos = y.get("position")
            break
    try:
        world_pos = int(world_pos)
    except (TypeError, ValueError):
        world_pos = None

    pos_name = {1: "初爻", 2: "二爻", 3: "三爻", 4: "四爻", 5: "五爻", 6: "上爻"}
    parts = []
    for i in sorted(yao_map):
        mark = "，今世爻正在此位" if world_pos == int(i) else ""
        parts.append(f"{yao_map[i]}{mark}")
    inner_outer = tpl.get("内外生克_叙述") or ""
    door_road = tpl.get("门路取象_叙述") or ""
    tpl_str = tpl.get("段落模板") or ""
    if not tpl_str:
        return ""
    return tpl_str.format(yao_map="；".join(parts), inner_outer=inner_outer, door_road=door_road)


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

def _extract_pattern_tags(tc: dict) -> set:
    """提取标准化格局标签集合（含所有「格局-」前缀 tag）。

    第三百五十一批：优先读 analyze 产出的结构化 `thinking_chain.pattern_tags`
    （CONTRACT §六-7 第一半）；只有旧输入没有该键时才回落正则解析
    `reasoning_chain` 的 `[格局] A|B` 串（兼容历史 analyze JSON）。
    """
    tags: set = set()
    structured = tc.get("pattern_tags")
    if structured:
        for token in structured:
            t = str(token).strip()
            if not t:
                continue
            tags.add(t)
            if t.startswith("格局-"):
                tags.add(t[3:])
            else:
                tags.add("格局-" + t)
    else:
        chain = tc.get("reasoning_chain") or []
        for entry in chain:
            s = str(entry)
            if "[格局]" in s:
                try:
                    body = s.split("]", 1)[1].strip()
                    for token in body.split("|"):
                        t = token.strip()
                        if not t:
                            continue
                        tags.add(t)
                        if t.startswith("格局-"):
                            tags.add(t[3:])
                        else:
                            tags.add("格局-" + t)
                except Exception:
                    continue
            elif "[格局要点]" in s:
                try:
                    body = s.split("]", 1)[1].strip()
                    for token in body.split("|"):
                        t = token.strip()
                        if t:
                            tags.add(t)
                except Exception:
                    continue
    sp = (tc.get("step5_synthesis") or {}).get("special_pattern") or {}
    if isinstance(sp, dict) and sp.get("pattern"):
        tags.add(str(sp["pattern"]))
    return tags


def _select_relevant_quotes(tc: dict) -> list:
    """只列与本卦标签直接对应的一条。持世歌诀和单爻生克不作全卦结论。"""
    tags = _extract_pattern_tags(tc)
    for q in (tc.get("step5_synthesis") or {}).get("classical_quotes") or []:
        tag = q.get("pattern") or ""
        if q.get("quote") and tag in tags and "持世" not in tag and "回头" not in tag:
            return [{k: q.get(k) for k in ("source", "quote", "quote_kind")}]
    return []


def _ensure_thinking_chain(result: dict) -> dict:
    """已停用——铁律一合规清理。"""
    raise RuntimeError(
        "thinking_chain 缺失，不应在交付路径外就地重建——"
        "请检查上游 analyze / run_thinking_chain 是否执行成功；"
        "铁律一（SKILL.md）要求机械运算统一由主线引擎完成。"
    )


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
    s2 = tc.get("step2_use_god_identification") or {}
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
    focus = context.get("focus") or "所问之事"
    limited = bool(s2.get("use_god_policy")) or context.get("advice") in ("疾病", "胎产", "寻人", "天气")
    if context.get("ask") == "地点":
        limited = True
    reading_label, answer = _reading_status(result)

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
    timing_plain = timing_sentence(result)
    advice = ensure_section_advice(dict(result))
    caveat = NARRATIVE_HINTS["disclaimer"]
    conf_note = ""
    body = [p1, scene, p2]
    explain_summary = ""
    quotes = []
    if not limited:
        if rescue_verdict != present_verdict:
            body.append(f"当前为「{present_verdict}」，若救应条件成立，倾向可转为「{rescue_verdict}」。")
        explain_summary = _build_explain_summary(factor_contribs, s4.get("details"))
        change = s5.get("verdict_change") or {}
        if (change.get("reason") and change.get("before") != change.get("after")
                and reading_label in (verdict, "判断有分歧")):
            reason = _strip_internal_scores(change["reason"]).rstrip("。")
            explain_summary += f"由「{change['before']}」调到「{change['after']}」的依据是{reason}。"
        detail = _special_sentence(special, s3, s2, question) if context.get("advice") not in ("疾病", "胎产") else ""
        body.extend(x for x in (_change_sentence(s4), detail,
                                explain_summary, _bing_yao_paragraph(result), _jiazhai_paragraph(result),
                                _shensha_paragraph(result, use_pos=use_pos)) if x)
        quotes = _select_relevant_quotes(tc)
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
    summary_text = tc.get("summary_text") or build_summary(result)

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
        "classical_quotes": quotes,
        "process": process,
        "plain_summary": body[0] if body else "",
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
    if narrative.get("classical_quotes"):
        # 引导句外置 narrative_templates.json#narrate_shell.quote_lead（此前与 narrate.py
        # 各内联一份字面量，语料审计判该键零消费——两处合一后单一出处）
        lines += ["", _NARRATIVE_TPL.get("narrate_shell", {}).get("quote_lead", "古人类似情境也说过：")]
        for q in narrative["classical_quotes"]:
            tag = "（今译）" if q.get("quote_kind") == "paraphrase" else ""
            lines.append(f"- （{q['source']}）{tag}{q['quote']}")
    process = narrative.get("process") or []
    if process:
        lines += ["", "---", "", "## 推演过程（备查）", ""]
        for p in process:
            lines.append(f"**{p['label']}**：{p['text']}")
    lines += ["", "---", narrative.get("caveat") or ""]
    return "\n".join(lines)


build_reading = build_human_narrative
