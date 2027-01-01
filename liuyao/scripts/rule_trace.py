"""按本次确实执行的分支附上审定材料。领域名、关键词与书名都不能代替规则编号。"""
from __future__ import annotations

import re

from yishu_core.review_index import load_rules

from chain_tables import question_subject
from kernel_path import data_path
from thinking_chain import YIMAO_PROFILE


def reviewed_rules() -> dict[str, list[dict]]:
    return load_rules(data_path("rules", "reviewed.json"), "liuyao")


def reviewed_conditions(reading: dict) -> list[dict]:
    """自动对照只引用实际触发且仍能回验的判断依据。单有题类或择日书证不够。"""
    index = reviewed_rules()
    rows = [row for row in reading.get("rule_trace") or []
            if row.get("stage") in ("旺衰", "动变", "综合") and (row.get("condition") or "").strip()
            and any(card in index.get(row.get("rule_id"), []) for card in row.get("evidence") or [])]
    # 变支救应有两解才会在自动复核中停判。仅有旺衰旁证不能说明停判的原因。
    if ((reading.get("profile") or {}).get("id") == YIMAO_PROFILE
            and (reading.get("conclusion") or {}).get("方向") == "未定"):
        active = {(row["stage"], row["rule_id"]) for row in rows}
        if not {("动变", "liuyao.yimao.change"), ("综合", "liuyao.yimao.priority")} <= active:
            return []
    return rows


def _effect_label(row: dict) -> str:
    text = row.get("effect_on_usegod") or "作用未定"
    return re.sub(r"（大[吉凶]）|，大[吉凶]", "", text)


def build_trace(chain: dict, con: dict, profile_id: str) -> list[dict]:
    use = chain["step2_use_god_identification"]
    strength = chain["step3_strength_analysis"]
    changes = chain["step4_change_analysis"]
    synth = chain["step5_synthesis"]
    scene = chain["step1_situational_reading"]
    context = use.get("question_context") or {}
    sel = use.get("selected_use_god") or {}
    policy = use.get("use_god_policy") or {}
    alternate = profile_id == YIMAO_PROFILE
    reviewed = reviewed_rules()
    trace = []

    def add(stage: str, condition: str, key: str = "", limit: str = "") -> None:
        rid = "liuyao." + key if key else None
        evidence = reviewed.get(rid, [])
        if not evidence and rid:
            limit = (limit + "。" if limit else "") + "本条无已审书证"
        trace.append({"stage": stage, "rule_id": rid, "condition": condition,
                      "limitation": limit, "evidence": evidence})

    if policy.get("kind") == "relationship_unclear":
        add("限制", "取用未定", limit=policy["why"])
        return trace
    category = use.get("use_god_category") or "未定"
    focus = question_subject(context)
    rule = ""
    if category == "妻财" and context.get("advice") in ("回款", "还款", "薪酬", "投资"):
        rule = "yimao.wealth" if alternate else "wealth_use"
    elif not alternate and category == "妻财" and context.get("use_key") == "珠宝":
        rule = "wealth_use"  # 《增删卜易》用神章 528 行明确包含珠宝。
    elif alternate and category != "未定" and focus in ("项目进展", "合同签署", "文书进度"):
        rule = "yimao.plan"
    where = f"，{sel['name']}{sel['earthly_branch']}" if sel.get("name") and sel.get("earthly_branch") else ""
    note = "按所偿钱款取用，属于项目归纳" if context.get("payer") or focus == "偿债能力" else "现代问法由程序归类"
    add("取用", f"{focus}取{category}{where}", rule, note)
    if alternate and use.get("has_fu_cang") and use.get("candidates"):
        add("取用", "本卦缺用，查本宫首卦伏爻", "yimao.hidden")
    if policy or context.get("advice") in ("疾病", "寻人", "胎产") or context.get("ask") == "地点":
        candidates = "、".join(f"第{o['position']}爻{o['earthly_branch']}" for o in use.get("candidates", []))
        add("限制", candidates or focus, limit=policy.get("why") or "此问不以通占判词或日期作答")
        return trace
    issue = con["应期窗口"].get("期限限制")
    if issue:
        add("限制", issue["原词"], limit="所问期限未能确定，暂不定日")
        return trace
    if not alternate and (use.get("use_god_count") or 0) > 1:
        add("取用", "用神多现，按默认口径选择", "use_god_multi", "两现异说仍待裁定")
    if not alternate and sel.get("is_fu_cang"):
        add("取用", "取伏神", "fucang")
    collection = synth.get("collection") if alternate else None
    if collection:
        relation = "应克世" if collection["controls"] else "未见应克世"
        add("兼看", f"追收旧欠，应爻在第{collection['response_position']}爻{collection['response']}，"
            f"世爻在第{collection['world_position']}爻{collection['world']}，{relation}",
            "yimao.collection", "只核履约阻力，收款与否须合看财爻")
    if strength:
        calendar = f"{scene.get('month_branch', '')}月{scene.get('day_branch', '')}日"
        status = f"月{strength.get('god_month_strength') or '未定'}、日{strength.get('god_day_strength') or '未定'}"
        if alternate and strength.get("use_god_branch") == scene.get("day_branch"):
            status += "，用神临日"
        add("旺衰", f"{calendar}，{status}，综合{strength.get('strength_level') or '未定'}",
            "yimao.strength" if alternate else "")
        if alternate and strength.get("raw_empty"):
            add("旺衰", "旬空未解" if strength["is_empty"] else "旬空填实", "yimao.void")
        if not alternate:
            for k, label, rid in (("is_month_break", "月破", "yuepo"), ("is_an_dong", "暗动", "andong"),
                                  ("is_empty", "旬空", "xunkong_zhenjia")):
                if strength.get(k):
                    if k == "is_month_break" and strength.get("month_break_modifier_reason"):
                        label = strength["month_break_modifier_reason"]
                    add("旺衰", label, rid)
    rows = changes.get("details") or []
    if not rows:
        add("动变", changes.get("net_effect_description") or "无明动")
    for row in rows:
        name = row.get("name") or ""
        kind = row.get("change_type") or ""
        rule = ""
        if alternate and row.get("moving_day_clash"):
            add("动变", name + "日冲，" + row["moving_day_clash"], "yimao.scatter")
        if alternate and row.get("changed_branch"):
            rule = "yimao.change"
            if row.get("change_growth"):
                add("动变", f"{name}{row['original_branch']}化{row['changed_branch']}，本位取{row['change_growth']}",
                    "yimao.growth", "只记本位生绝关系，临建免伤和旁爻传生另判")
        elif not alternate and kind in ("化进神", "化退神"):
            rule = "jintui_shen"
        branches = row.get("original_branch") or ""
        if row.get("changed_branch"):
            branches += "变" + row["changed_branch"]
        add("动变", f"{name}{branches}，{kind}，{_effect_label(row)}", rule)

    # 旁证只解释已触发的局部关系，既不作自动复核依据，也不占用同盘对照的“兼看”。
    from thinking_chain import DEFAULT_PROFILE
    if profile_id == DEFAULT_PROFILE:
        from util import _is_he

        # 《增删卜易》738、1480 行。step4 的日月检查还包括暗动和变支，
        # 此处只取与明动明细同位、同支的本动爻。泛称“化合”也不等于本位六合。
        for row in rows:
            pos, branch = row.get("position"), row.get("original_branch")
            if not pos or not branch:
                continue
            label = row.get("name") or f"第{pos}爻"
            for hit in changes.get("greedy_harmony_issues") or []:
                if (hit.get("position") != pos or hit.get("branch") != branch
                        or hit.get("type") not in ("原神贪合忘生", "忌神贪合忘克", "用神被合", "合绊")):
                    continue
                for when, partner in (("日辰", scene.get("day_branch")), ("月建", scene.get("month_branch"))):
                    if partner and hit.get("harmony_with") == when + partner and _is_he(branch, partner):
                        add("旁证", f"{label}{branch}发动，逢{when}{partner}合绊", "heban",
                            "只说明本动爻受合，后逢冲开另看，分值为项目设定")
            # 只有原神分支明确按本位化扶解释。其他角色的贪合修正不借此作证。
            changed = row.get("changed_branch")
            if row.get("line_role") == "原神" and row.get("change_type") == "六合" and _is_he(branch, changed):
                add("旁证", f"原神{label}{branch}动化{changed}，本位回头相合，称化扶", "heban",
                    "只说明本位关系，能否立即生用另看")

        # 419、1593、3012、3025 行。先核实同名规则命中，另排除世化财、兄子同动和官动。
        # 久病专用的 yuan_shen_wu_li 已在限制处返回，泛用的缺源标志不能代替它。
        caps = {cap.get("rule_id") for cap in synth.get("direction_caps") or []}
        if ("liuyao.qiu_cai_xiong_chi_shi" in caps and use.get("question_class") == "求财"
                and category == "妻财" and focus in ("款项收回", "薪酬", "买卖获利", "财务往来")
                and context.get("use_key") != "价格"):
            world = next((line for line in scene.get("yao_lines_detail") or []
                          if line.get("is_world") and line.get("position") == scene.get("world_position")), {})
            active = {row.get("original_relation") for row in rows}
            to_wealth = any(row.get("position") == world.get("position") and row.get("changed_relation") == "妻财"
                            for row in rows)
            if (world.get("six_relation") == "兄弟" and world.get("earthly_branch") and world.get("name")
                    and world.get("position") and not to_wealth
                    and "官鬼" not in active and not {"兄弟", "子孙"} <= active):
                add("旁证", f"占求财，{world['name']}兄弟{world['earthly_branch']}持世", "qiu_cai_xiong_chi_shi",
                    "只取争财受阻之象，动静分档不据此条，不能据此断定得失")
    if alternate and synth.get("priority"):
        priority = synth["priority"]
        description = synth["verdict_description"]
        if not description.startswith(priority):
            description = priority + "，" + description
        add("综合", description, "yimao.priority", "轻重分档属工程归并")
    window = con["应期窗口"]
    if window.get("所问单位"):
        unit = window["所问单位"]
        periods = window["分级候选"]
        if not periods:
            add("应期", f"缺少符合条件的{unit}级候选", limit="不从日级候选推算")
        for rank, row in enumerate(periods, 1):
            key = ""
            if (not alternate and strength.get("is_month_break") and strength.get("month_break_recoverable")
                    and row["token"] == strength.get("use_god_branch", "") + unit
                    and row["rule"].startswith("月破出月")):
                key = "yingqi_rules"
            add("应期", f"候选{rank}，{row['token']}，{row['rule'] or '原记录缺少规则名'}", key)
        return trace
    days = window.get("候选") or []
    if not days:
        add("应期", "没有匹配的候选日", limit="有月份线索" if window.get("候选月") else "暂缓定日")
    for rank, day in enumerate(days, 1):
        name = next((it["rule"] for it in con["应期明细"] if it["date"] == day), "")
        key = ""
        if alternate:
            key = "yimao.timing" if category == "妻财" else "yimao.general_timing"
        elif (strength.get("is_month_break") and strength.get("month_break_recoverable")
              and name.startswith(("月破填实", "月破逢值", "月破逢合"))):
            key = "yingqi_rules"
        add("应期", f"候选{rank}，{name or '原记录缺少规则名'}", key)
    return trace


def _comparison_facts(result: dict) -> dict:
    chain = result["thinking_chain"]
    use = chain["step2_use_god_identification"]
    sel = use.get("selected_use_god") or {}
    changes = chain["step4_change_analysis"].get("details") or []
    con = result["conclusion"]
    limited = next((t["limitation"] for t in result["rule_trace"] if t["stage"] == "限制"), None)
    facts = {
        "取用": (use.get("use_god_category") or "未定") + (sel.get("name") or "") + (sel.get("earthly_branch") or ""),
        "旺衰": result["chart_summary"].get("旺衰") or "未定",
        "动变": "、".join(f"{r.get('name')} {_effect_label(r)}" for r in changes) or "无明动",
        "判断": limited or con["方向"],
        "应期": [] if limited else (con["应期"] if con["应期窗口"].get("所问单位") else con["应期窗口"]["候选"]),
    }
    facts["兼看"] = next((t["condition"] for t in result["rule_trace"] if t["stage"] == "兼看"), "无此专项")
    return facts


def compare_readings(primary: dict, other: dict) -> dict:
    left, right = _comparison_facts(primary), _comparison_facts(other)
    differences = [{"stage": k, "primary": v, "other": right[k]} for k, v in left.items() if v != right[k]]
    return {k: other[k] for k in ("profile", "chart_summary", "conclusion", "rule_trace")} | {
        "differences": differences}
