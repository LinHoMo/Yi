"""按执行步骤绑定规则。只取已发布且仍可核对的释义。"""
from __future__ import annotations

import re

from ._common import TEN_GOD_GROUP, _MING_DATA, _role
from yishu_core.review_index import load_rules


def reviewed_rules() -> dict:
    return load_rules(_MING_DATA / "rules" / "reviewed.json", "bazi")


def is_wealth_candidate(sp):
    """只认默认口径已排的真从财标签，不能据标签确认从格取用。"""
    return sp.get("from_type") == "真从" and sp.get("from_kind") == "从财"


def wealth_support_note(sp):
    """从已排会支中照录印局，供当前轨迹和旧档共用，不重判成格。"""
    if not is_wealth_candidate(sp) or not sp.get("strength"):
        return ""
    groups = []
    for row in (sp.get("pattern_hui_zhi") or {}).get("成局") or []:
        if not isinstance(row, dict):
            continue
        god = row.get("十神")
        branches = row.get("branches")
        if (isinstance(god, str) and (_role(god) or god) == "印"
                and isinstance(branches, list) and len(branches) == 3
                and all(isinstance(b, str) and b for b in branches)
                and row.get("kind") and row.get("element")):
            groups.append(f"{''.join(branches)}{row['kind']}（{row['element']}，{god}）")
    if not groups:
        return ""
    return f"会支见{'、'.join(groups)}，强弱判为{sp['strength']}，不能据从财候选认定日主无扶。"


def _dayun_links(rows, useful):
    """按运序筛十神类别。None 表示喜用未定，[] 表示已筛但无相符关系。

    引出原局记录十神细名，入墓、三合等记录组名。只认 shishen_rel，
    不把 value 里的五行、受冲柱位或缺项当作十神，也不改写原关系。
    """
    if not useful:
        return None
    linked = []
    for row in rows:
        for rel in row.get("relations") or []:
            name = rel.get("shishen_rel")
            if isinstance(name, str) and (_role(name) or name) in useful:
                linked.append(row["dayun"])
                break
    return linked


def tiaohou_lookup(out):
    pillars = out.get("pillars") or {}
    th = out.get("tiaohou") or {}
    month = (pillars.get("month") or {}).get("branch")
    day = (pillars.get("day") or {}).get("stem")
    if month and day and th.get("main"):
        return {"month_branch": month, "day_stem": day,
                "main": th["main"], "assist": th.get("assist") or ""}
    return None


def trace_evidence_allowed(entry):
    """《滴天髓阐微》5123–5124 行的假从原理暂只供检索。

    _from_judge 可因从神受冲标为假从。藏透和权重也不能证明比劫暗助、
    财破印或官制劫后日主确实无援。新分析与旧轨迹回放共用此限制。
    """
    return entry.get("claim_id") != "B007-A14"


def default_trace(out):
    sp, con = out.get("strength") or {}, out["conclusion"]
    if not sp.get("strength"):
        return []
    wealth = is_wealth_candidate(sp)
    # 强弱层的喜用是十神组名。异常或仅部分可识别时，不拿残缺条件筛大运。
    useful = sp.get("useful_gods") or []
    if not isinstance(useful, list) or any(g not in TEN_GOD_GROUP.values() for g in useful):
        useful = []
    trace = []

    def add(rule, domain, condition, result, limits):
        trace.append({"rule_id": rule, "domain": domain, "condition": condition,
                      "result": result, "limits": limits})

    verdicts = {item["code"]: item for item in con.get("verdicts") or []}
    add("ming.strength", "strength", verdicts["strength"]["basis"], sp["strength"],
        "分值是项目权重，月令、通根和合局变化会影响分档")
    if sp.get("pattern"):
        matched = sp.get("pattern_tou_gan") or {}
        stems = "、".join(row["stem"] for row in matched.get("透出") or [])
        check = "，另核月支所藏透出" + (stems or "未见") if matched else ""
        add("ming.pattern", "pattern", sp["pattern_basis"] + check, sp["pattern"],
            "月令与透干互参，格局成败与救应另判")
    if sp.get("from_kind") or sp.get("hua_kind"):
        condition, limits = "另核从化条件", "外格线索与正格分列"
        if sp.get("from_type") == "假从" and sp.get("from_kind") in ("从财", "从官杀"):
            month = next((d["god"] for d in sp.get("details") or []
                          if d.get("pillar") == "month" and d.get("layer") == "本气"
                          and d.get("god")), "未明")
            condition = f"日主{sp['strength']}，月支本气十神{month}，按项目规则列为假从"
            limits = ("仍需核实财官是否得令成势、印比能否扶身。"
                      "未核实比劫暗助、食神生财破印或官星制劫的实际作用")
        elif wealth:
            condition = "按项目规则列为真从财候选"
            limits = wealth_support_note(sp) + "仍须核实财势及印比能否扶身，从财若成立须另论取用"
        add("ming.cong_ge", "pattern", condition, sp.get("from_kind") or sp["hua_kind"], limits)
    if sp.get("from_type") == "真从" and sp.get("from_kind") == "从儿":
        add("ming.cong_er_use", "use", sp["useful_basis"], "、".join(useful) or "未定",
            "从儿另判。以月支本气和印官透干作初筛是项目约定，藏透力量仍需辨别")
    elif wealth and useful:
        add("ming.strength", "use", sp["strength"] + "，仅按正格扶抑", "、".join(useful),
            "从财若成立，须另核财势与季令，不能沿用正格喜忌")
        trace[-1]["use_scope"] = "regular_only"
    elif useful:
        add("ming.strength", "use", sp["strength"] + "，按命局取喜忌", "、".join(useful),
            "扶抑与调候分别讨论，格局所需仍须另核")
    th = out.get("tiaohou") or {}
    phase = sp.get("tiaohou_phase") or ""
    if th.get("main"):
        p = out["pillars"]
        add("ming.tiaohou", "use", f"{p['month']['branch']}月{p['day']['stem']}日" + ("，" + phase if phase else ""),
            "主取" + th["main"] + ("，佐" + th["assist"] if th.get("assist") else ""),
            "月支或日干变化须重新查表")
        trace[-1]["lookup"] = tiaohou_lookup(out)
    elif "tiaohou" in out:
        p = out["pillars"]
        add("ming.tiaohou", "use", f"{p['month']['branch']}月{p['day']['stem']}日",
            "未列调候主佐", phase or "本月缺少可直接适用的依据，其他月份的条件不能补入")
    runs = out.get("dayun") or []
    if runs and runs[0].get("start_datetime"):
        add("ming.dayun", "run", "按顺逆取节，三日折年", runs[0]["start_datetime"],
            "北京时，余一日折四个公历月是本口径约定")
    if out.get("dayun_ming_yindong"):
        linked = _dayun_links(out["dayun_ming_yindong"], useful)
        limits = "引动只表示结构关系，不能据十神单独定吉凶"
        if linked is None:
            scope, condition, result = "unresolved", "喜用未定", "暂不按喜用筛选大运"
        else:
            scope = "regular_only" if wealth else "natal"
            label = "正格扶抑" if wealth else "本局"
            condition = "对照" + label + "喜用" + "、".join(useful)
            target = "引动" + label + "喜用类别的运"
            result = target + "为" + "、".join(linked) if linked else "未见" + target
            if wealth:
                limits = "仅按正格筛选，从财若成立须另核取用。" + limits
        add("ming.dayun_yindong", "run", condition, result, limits)
        trace[-1].update(use_scope=scope, linked_dayun=linked)
    annual = con.get("liunian") or []
    if len(annual) == 1 and out.get("liunian_ming_yindong"):
        add("ming.dayun_yindong", "year", f"核{annual[0]['year']}年立春至下年立春",
            f"{annual[0]['ganzhi']}，同期大运{len(con.get('dayun_liunian') or [])}步", "交运当年需分段核对")
    return trace


def _steps(out):
    sp, con = out.get("strength") or {}, out["conclusion"]
    runs, annual = out.get("dayun") or [], con.get("liunian") or []
    pillars = " ".join(v for v in out["chart_summary"]["四柱"].values() if v)
    if (out.get("input_status") or {}).get("boundary_fields"):
        pillars = "未定"
    segments = (out.get("question_calendar") or {}).get("segments") or []
    years = " → ".join(dict.fromkeys(row["year_ganzhi"] for row in segments))
    return {
        "四柱": pillars,
        "日主强弱": sp.get("strength"), "取格": con.get("pattern"),
        "格局成败": con.get("pattern_cheng_bai"),
        "扶抑喜用": "、".join(con.get("useful_gods") or []),
        "格局用神": "、".join(sp.get("pattern_use") or []),
        "调候主神": (out.get("tiaohou") or {}).get("main"),
        "见刃": "、".join(b for s in out.get("shensha") or [] if "刃" in s["name"] for b in s["at"]) or ("未取" if sp.get("strength") else ""),
        "首运": runs[0]["ganzhi"] if runs else None,
        "交运时间": runs[0].get("start_datetime") if runs else None,
        "所问流年": years or (annual[0]["ganzhi"] if len(annual) == 1 else None),
        "所问时段": " → ".join(
            f"{s['start'].replace('T', ' ')} {s['month_ganzhi']}月"
            + (f" {s['dayun']}运" if s["dayun"] else " 无同期运") for s in segments),
    }


def question_focus(question: str, *, keep_strength: bool = False) -> str:
    """过滤明确排除的分句。其他对象的旺衰不代表在问日主。原问题仍按原样展示。"""
    question = re.sub(r"(?:不问|不看|不谈|别谈|别看|不讨论|不用看|不想看|不想问|不要分析)"
                      r".*?(?=只(?:问|看|说|谈|想|分析)|[，,。；;？！?!\n]|$)", "", question)
    if keep_strength:
        return question
    return re.sub(r"(五行|财星|财运|正财|偏财|印星|印绶|正印|偏印|官杀|官星|七杀|正官|"
                  r"食神|伤官|食伤|比肩|劫财|比劫|事业|运势|大运|流年)(?:的)?(?:旺衰|强弱)", r"\1", question)


def review_topics(out):
    """只复核原问涉及、且千里专题有可比取法的维度。"""
    status = out.get("input_status") or {}
    if (status.get("boundary_fields") or status.get("time_precision") in ("unknown", "branch")
            or not isinstance((out.get("strength") or {}).get("strength"), str)):
        return set()
    q = question_focus(out.get("question") or "")
    topics = set()
    if re.search(r"身[强弱旺衰]|强弱|旺衰|日[主元].{0,4}[旺弱强衰]|扶抑|喜忌|喜用", q):
        topics.add("strength")
    if re.search(r"大运|交运|起运|换运|岁运|行运|走哪.{0,2}运|流年|运势", q) and out.get("dayun"):
        topics.add("run")
    return topics


def _run_focus(out, precise):
    """对照实际运段。首运有折算差异不代表所问年月的同期运不同。"""
    runs = out["dayun"]
    segments = (out.get("question_calendar") or {}).get("segments") or []
    if segments:
        if any(row["run_state"] not in ("active", "before") for row in segments):
            return ""
        # 交节只改变流月，不能制造第二次交运。
        changes = [(s["start"].replace("T", " ")[:16], s["dayun"] or "尚未起运")
                   for i, s in enumerate(segments) if i == 0 or s["dayun"] != segments[i - 1]["dayun"]]
    elif len(out["conclusion"].get("liunian") or []) == 1:
        active = {m["dayun_index"] for m in out["conclusion"].get("dayun_liunian") or []}
        changes = [(r["start_datetime"], r["ganzhi"]) for r in runs if r["index"] in active]
    elif re.search(r"交运|起运|首运", out.get("question") or ""):
        return runs[0]["start_datetime"] or ""
    else:
        return ""
    return " → ".join(f"{start if precise else start[:10]} {name}" if i else name
                      for i, (start, name) in enumerate(changes))


def auto_compare(first, second, topics):
    """日常路径要求两侧均有本次执行条件和对应书证，未覆盖不计分歧。"""
    def backed(out, rule, value):
        return any(s["rule_id"] == rule and s["result"] == value and s.get("evidence")
                   and s["condition"] for s in out["rule_trace"])

    steps, keep = [], set()
    if "strength" in topics:
        a, b = first["strength"]["strength"], second["strength"]["strength"]
        if ({a, b} == {"偏旺", "偏弱"} and backed(first, "ming.strength", a)
                and backed(second, "qianli.strength", b)):
            steps.append({"step": "日主强弱", "primary": a, "secondary": b, "status": "不同"})
            keep.update(("qianli.strength", "qianli.secondary", "qianli.extremes"))
    if "run" in topics and second.get("dayun"):
        exact = bool(re.search(r"何时|几点|时刻|交运|换运|起运", first.get("question") or ""))
        a, b = _run_focus(first, exact), _run_focus(second, exact)
        if (a and b and a != b and backed(first, "ming.dayun", first["dayun"][0]["start_datetime"])
                and backed(second, "qianli.start", second["dayun"][0]["start_datetime"])):
            steps.append({"step": "所问运段", "primary": a, "secondary": b, "status": "不同"})
            keep.add("qianli.start")
    if steps:
        return {"auto_review": True, "profile": second["profile"], "steps": steps,
                "rule_trace": [s for s in second["rule_trace"] if s["rule_id"] in keep]}
    return None


def compare(first, second):
    steps = []
    right = _steps(second)
    for label, value in _steps(first).items():
        other = right[label]
        if not value and not other:
            continue
        status = "相同" if value == other else "不同"
        if not value or not other or "未定" in (value, other):
            status = "条件不足或未覆盖"
        if label == "扶抑喜用" and any(s["rule_id"] == "ming.cong_er_use"
                                   for a in (first, second) for s in a["rule_trace"]):
            label = "喜用取向（从儿与扶抑）"
        steps.append({"step": label, "primary": value, "secondary": other, "status": status})
    return {"profile": second["profile"], "steps": steps, "rule_trace": second["rule_trace"]}
