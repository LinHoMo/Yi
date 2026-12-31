"""按执行步骤绑定规则。只取已发布且仍可核对的释义。"""
from __future__ import annotations

import json
import re

from ._common import _MING_DATA


def reviewed_rules() -> dict:
    source = _MING_DATA / "rules" / "reviewed.json"
    try:
        index = json.loads(source.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    if (not isinstance(index, dict) or index.get("schema") != "yi-reviewed/1"
            or index.get("subject") != "bazi" or not isinstance(index.get("entries"), list)):
        return {}
    by_rule = {}
    for card in index["entries"]:
        if not isinstance(card, dict) or card.get("kind") != "rule":
            continue
        if card.get("review_status") not in ("external", "independent_model"):
            continue
        if not all(isinstance(card.get(k), str) and card[k].strip()
                   for k in ("rule_id", "claim_id", "summary", "book", "edition")):
            continue
        if not all(re.fullmatch("[0-9a-f]{64}", str(card.get(k))) for k in ("source_sha256", "review_sha256")):
            continue
        refs = card.get("locations")
        if not isinstance(refs, list) or not refs or not all(
                isinstance(loc, dict) and loc.get("anchor") and loc.get("chapter")
                and isinstance(loc.get("line"), int) and loc["line"] > 0 for loc in refs):
            continue
        by_rule.setdefault(card["rule_id"], []).append(card)
    return by_rule


def tiaohou_lookup(out):
    pillars = out.get("pillars") or {}
    th = out.get("tiaohou") or {}
    month = (pillars.get("month") or {}).get("branch")
    day = (pillars.get("day") or {}).get("stem")
    if month and day and th.get("main"):
        return {"month_branch": month, "day_stem": day,
                "main": th["main"], "assist": th.get("assist") or ""}
    return None


def default_trace(out):
    sp, con = out.get("strength") or {}, out["conclusion"]
    if not sp.get("strength"):
        return []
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
        add("ming.cong_ge", "pattern", "另核从化条件", sp.get("from_kind") or sp["hua_kind"],
            "外格线索与正格分列")
    if sp.get("from_type") == "真从" and sp.get("from_kind") == "从儿":
        add("ming.cong_er_use", "use", sp["useful_basis"], "、".join(sp["useful_gods"]) or "未定",
            "从儿另判。以月支本气和印官透干作初筛是项目约定，藏透力量仍需辨别")
    elif sp.get("useful_gods"):
        add("ming.strength", "use", sp["strength"] + "，按命局取喜忌", "、".join(sp["useful_gods"]),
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
        useful = sp.get("useful_gods") or []
        linked = [item["dayun"] for item in out["dayun_ming_yindong"]
                  if any(r.get("shishen_rel") in useful for r in item["relations"])]
        result = "引动本局喜用类别的运为" + ("、".join(linked) or "未见")
        add("ming.dayun_yindong", "run", "对照本局喜用" + ("、".join(useful) or "未定"), result,
            "引动只表示结构关系，不能据十神单独定吉凶")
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


def review_topics(out):
    """只复核原问涉及、且千里专题有可比取法的维度。"""
    status = out.get("input_status") or {}
    if (status.get("boundary_fields") or status.get("time_precision") in ("unknown", "branch")
            or not isinstance((out.get("strength") or {}).get("strength"), str)):
        return set()
    q = out.get("question") or ""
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
