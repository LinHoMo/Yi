# -*- coding: utf-8 -*-
"""命·报告（render 段）—— 薄层：因子表 + narrate 正文。

阶段 C（790 批）：在默认报告（`render()`）之外，
新增同一 analyze JSON 的三视图 `summary`／`evidence`／`audit`。三视图只读既有
结构事实，不调 analyze、不二次计算、不新增吉凶断语；四类标注（书源原句／引擎映射／
解释／未知）由 `_classify_source` 按既有文案确定性归类，不另造事实。
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

CORE = Path(__file__).resolve().parents[1] / "core"
if str(CORE) not in sys.path:
    sys.path.insert(0, str(CORE))

_DATA = Path(__file__).resolve().parent.parent / "data"
_TEMPLATES = json.loads((_DATA / "narrative_templates.json").read_text(encoding="utf-8"))
_STATUS_TPL = _TEMPLATES["input_status"]
_LIMITS_TEXT = _STATUS_TPL["limits_text"]
_SEVERITY_TEXT = _STATUS_TPL.get("severity_text", {})
_VIEWS_TPL = _TEMPLATES["report_views"]
_LABELS = _VIEWS_TPL["labels"]

from _bazi_cli import _OnceAction, _fail  # noqa: E402
from yishu_core.runtime import force_utf8_stdio  # noqa: E402

from narrate import (_topics, boundary_lines, brief, comparison_lines, narrate, report_clashes,
                     report_years, wealth_candidate_strength, wealth_use_lines)
from bazi_factors.rule_trace import reviewed_rules, tiaohou_lookup, trace_evidence_allowed, wealth_support_note
from yishu_core.report.html import report_page_from_markdown

PRECISION_UNKNOWN = "unknown"
PRECISION_BRANCH = "branch"
_PRECISION_LABEL = {
    "minute": "minute（精确时刻）",
    "branch": "branch（仅知时辰，近似）",
    "unknown": "unknown（仅日期，时辰未知）",
}

_ENGINE_RE = re.compile(
    r"core\.[a-z_]+|STEM_WUHE|symbols\.|relations\.|月令本气十神|core\.ming_tables|十神="
)
_INTERP_RE = re.compile(r"概述改写|结构标签|旁证|口径|解释性")

# 顶层字段 → 审计视图的来源归类（机械映射自内核/规则表；解释层来自 analyze 口径装配）
_FIELD_SOURCE = {
    "pillars": "engine", "factors": "engine", "shensha": "engine",
    "xunkong": "engine", "tiaohou": "engine", "dayun": "engine",
    "liu_yue": "engine", "xiao_yun": "engine", "tian_ke_di_chong": "engine",
    "san_hui": "engine", "pillar_relations": "engine", "tai_yuan": "engine",
    "ten_god_combos": "engine", "tong_guan": "engine", "bing_yao": "engine",
    "dayun_ming_yindong": "engine", "liunian_ming_yindong": "engine",
    "dayun_cheng_bai": "engine", "female_fu_zi": "engine", "strength": "engine",
    "rule_trace": "engine", "question_calendar": "engine", "profile_comparison": "engine",
    "chart_summary": "interpretation", "conclusion": "interpretation",
    "xiang": "interpretation", "input_status": "engine", "time_input": "engine",
}


def _limits(analyze_out: dict) -> list[str]:
    return list((analyze_out.get("input_status") or {}).get("limits") or [])


def _classify_source(text: object) -> str:
    """机械、解释、未知三类标注，书证单独走审定索引。"""
    if text is None:
        return "unknown"
    t = str(text).strip()
    if not t or "未知" in t or "不可用" in t:
        return "unknown"
    if _INTERP_RE.search(t):
        return "interpretation"
    if _ENGINE_RE.search(t):
        return "engine"
    return "interpretation"


def _label(tag: str) -> str:
    return _LABELS.get(tag, tag)


def _profile_brief(analyze_out: dict) -> str:
    """人类视图口径行：profile.id 与 source（default/explicit）；旧 JSON 无 profile 时如实标注。"""
    prof = analyze_out.get("profile") or {}
    pid = prof.get("id") or "未携带"
    source = prof.get("source") or "未知"
    scope = "。《千里命稿》专题研究，未覆盖的条件留空" if prof.get("maturity") == "research" else ""
    return f"口径：{pid}（来源：{source}）{scope}"


def _profile_decisions_count(analyze_out: dict) -> int:
    prof = analyze_out.get("profile") or {}
    return len(prof.get("decisions") or [])


# ---------------------------------------------------------------- 默认报告
def _age_range(run):
    if not run.get("start_datetime"):
        return "缺出生时刻，起止岁未定"
    return f"{run.get('start_age')}–{run.get('end_age')}"


def _trace_lines(trace, topics=None, *, analysis=None, answer=""):
    if trace is None:
        return ["旧记录未保存生效规则和独立复核定位。"]
    lines = []
    shown = set()
    current = reviewed_rules()
    wealth = wealth_candidate_strength(analysis or {})
    support = wealth_support_note(wealth)
    for step in trace:
        if topics and step["domain"] not in topics:
            continue
        explanation = step["condition"].replace("=", "为") if step["domain"] == "pattern" else step["condition"]
        key = step["rule_id"], step["domain"]
        run = key == ("ming.dayun_yindong", "run")
        scope = step.get("use_scope")
        # 显式对照的另一侧只保存轨迹，不能拿主盘的格局限制另一侧。
        regular = bool(wealth) or (analysis is None and scope == "regular_only")
        if run and scope != "unresolved" and (
                scope != ("regular_only" if regular else "natal") or not isinstance(step.get("linked_dayun"), list)):
            # 旧档没有按十神归组的筛选结果。保留原盘、运序，不把旧筛选的漏项当成未见。
            label = "正格扶抑" if regular else "本局喜用"
            lines.append(f"- ming.dayun_yindong · 旧档未保存{label}的十神归组结果，暂不列引动名单。"
                         + ("从财若成立须另核取用。" if regular else ""))
            continue
        if wealth and not scope:
            if key == ("ming.strength", "use"):
                explanation = "仅按正格扶抑，" + explanation
            elif key == ("ming.cong_ge", "use"):
                lines.append("- ming.cong_ge · 旧档从格取用依据不足，真从财仅作备参。")
                continue
            elif key == ("ming.cong_ge", "pattern") and "候选" not in explanation:
                explanation = "真从财仅作候选"
        # 简答已经逐字列出的引动名单和会支反证，不在同份报告重列。保留筛选条件和书证。
        result = "" if run and wealth and step["result"] in answer else f" → {step['result']}"
        lines.append(f"- {step['rule_id']} · {explanation}{result}。")
        limits = step.get("limits") or ""
        if support and key == ("ming.cong_ge", "pattern"):
            limits = ("" if support in answer else support) + limits.removeprefix(support)
        if limits:
            lines.append("  " + limits.rstrip("。") + "。")
        if not step.get("evidence"):
            lines.append("  暂无已复核书证。")
        for entry in step.get("evidence") or []:
            if not trace_evidence_allowed(entry):
                lines.append("  该条释义仅供检索，不能作为本盘的已复核书证。")
                continue
            lookup = step.get("lookup")
            if (entry not in current.get(step["rule_id"], [])
                    or (step["rule_id"] == "ming.tiaohou" and (
                        not lookup or entry.get("lookup") != lookup
                        or (analysis is not None and lookup != tiaohou_lookup(analysis))))):
                lines.append("  原复核凭证已失效或缺失。")
                continue
            if entry["claim_id"] in shown:
                continue
            shown.add(entry["claim_id"])
            refs = "、".join(f"{loc['chapter']} 第{loc['line']}行（{loc['anchor']}）" for loc in entry["locations"])
            method = "独立模型" if entry["review_status"] == "independent_model" else "外部"
            lines.extend(["", f"{method}复核释义 {entry['claim_id']} · {entry['summary']}",
                          f"{entry['book']}，{entry['edition']}，{refs}。", ""])
    return lines


def _research(analyze_out, *, focused=False, answer=""):
    topics = _topics(analyze_out) if focused else set()
    if re.search("全盘|完整|全面|综合|整体", analyze_out.get("question") or ""):
        topics = set()
    if "use" in topics:
        topics.add("strength")
    comparison = analyze_out.get("profile_comparison")
    automatic = comparison and comparison.get("auto_review")
    if automatic:
        # 日常复核只保留原问所涉的分歧，详细对照由显式 --compare-profile 请求。
        comparison = None
    if comparison:
        topics = set()
    rows = _trace_lines(analyze_out.get("rule_trace"), topics, analysis=analyze_out, answer=answer)
    lines = ["", "## 规则与依据", "", _profile_brief(analyze_out), "", *rows] if rows else []
    if automatic and not focused:
        differences = comparison_lines(analyze_out)
        if differences:
            lines += ["", "## 关键分歧", "", *differences]
    if comparison:
        other = comparison["profile"]["id"]
        scope = "（专题研究，未覆盖的条件留空）" if comparison["profile"].get("maturity") == "research" else ""
        lines += ["", "## 同盘对照", "", f"对照口径：{other}{scope}", "",
                  "| 判断步骤 | 本次 | 对照 | 结果 |", "|---|---|---|---|"]
        for step in comparison["steps"]:
            lines.append(f"| {step['step']} | {step['primary'] or '未列'} | {step['secondary'] or '未列'} | {step['status']} |")
        lines += ["", "### 对照口径依据", "", *_trace_lines(comparison["rule_trace"])]
    return lines


def _boundary_report(analyze_out: dict, view: str | None = None) -> str:
    """两套口径共用交节限制，不能把比较表里的代表时刻四柱当成定盘。"""
    comparison = analyze_out.get("profile_comparison")
    if view in ("time", "audit"):
        text = _VIEW_BUILDERS[view](analyze_out) + "\n" + "\n\n".join(boundary_lines(analyze_out)) + "\n"
    else:
        text = narrate(analyze_out)
        if view == "evidence":
            text += "\n| 字段 | 来源 |\n|---|---|\n| 交节候选 | 交节瞬间与出生时间精度窗口 |\n"
        if view and not comparison:
            text += "\n" + _profile_brief(analyze_out) + "\n"
    if not comparison:
        return text

    lines = ["", "## 同盘对照", ""]
    for role, branch in (("本次", analyze_out), ("对照", comparison)):
        lines.append(f"- {role}{_profile_brief(branch)}。停判。")
    conclusion = analyze_out.get("conclusion") or {}
    reasons = conclusion.get("undetermined_reason") or conclusion.get("说明") or "交节候选未定。"
    lines.extend(["", "共同限制：" + (" ".join(reasons) if isinstance(reasons, list) else reasons)])
    return text + "\n".join(lines) + "\n"


def render(analyze_out: dict) -> str:
    if _view_status(analyze_out).get("boundary_fields"):
        return _boundary_report(analyze_out)
    answer = brief(analyze_out)
    lines = ["# 八字命局", "", answer.replace("\n", "\n\n"), ""]
    if _view_status(analyze_out).get("time_precision") != PRECISION_UNKNOWN:
        details = narrate(analyze_out, details_only=True)
        if details:
            lines.append(details.replace("# 命局因子说明", "## 命局依据", 1))
    pillars = analyze_out.get("pillars") or {}
    lines += ["", "## 机械因子", "", "| 柱 | 干支 | 纳音 |", "|---|---|---|"]
    for k, label in (("year", "年"), ("month", "月"), ("day", "日"), ("hour", "时")):
        p = pillars.get(k) or {}
        if p:
            lines.append(f"| {label} | {p.get('ganzhi') or '—'} | {p.get('nayin') or '—'} |")
    lines += _research(analyze_out, focused=True, answer=answer)
    return "\n".join(lines) + "\n"


# ---------------------------------------------------------------- 视图装配
def _view_status(analyze_out: dict) -> dict:
    return analyze_out.get("input_status") or {}


def render_summary(analyze_out: dict) -> str:
    """摘要视图：输入质量 → 核心结构 → 关键依据 → 边界提醒（先结论后依据）。"""
    v = _VIEWS_TPL["summary"]
    status = _view_status(analyze_out)
    s = analyze_out.get("chart_summary") or {}
    con = analyze_out.get("conclusion") or {}
    unknown = status.get("time_precision") == PRECISION_UNKNOWN
    unavailable = v["unavailable"]

    lines = [f"# {v['title']}", ""]

    # 输入质量
    lines += [f"## {v['sec_quality']}", ""]
    pillars_only = (analyze_out.get("birth") or {}).get("datetime_source") == "ganzhi"
    if pillars_only:
        lines.append("- " + _tier("quality_ganzhi_only"))
    else:
        lines.append("- " + v["precision"].format(
            precision=_PRECISION_LABEL.get(status.get("time_precision"), status.get("time_precision") or "—")))
    for w in status.get("warnings") or []:
        sev = _SEVERITY_TEXT.get(w.get("severity"), w.get("severity") or "—")
        msg = w.get("message") or _LIMITS_TEXT.get(w.get("code"), w.get("code")) or "—"
        lines.append(f"- 警告：{msg}（{sev}）")
    limits = status.get("limits") or []
    if limits:
        for code in limits:
            lines.append("- " + v["limit_line"].format(
                text=_LIMITS_TEXT.get(code, code)))
    elif not pillars_only:
        lines.append("- " + v["no_limit"])
    lines.append(f"- {_profile_brief(analyze_out)}")

    # 核心结构
    dayun = analyze_out.get("dayun") or []
    if unknown or not dayun:
        # 缺性别时不是「不可用」而是「未排」——说清原因，别让读者以为此人无大运。
        if not dayun and not ((analyze_out.get("birth") or {}).get("gender") or ""):
            dayun_line = ("大运：**未排**（缺性别；顺逆＝年干阴阳×性别，缺一不可判。"
                          "补 `--gender` 即得）")
        else:
            dayun_line = f"大运：{unavailable}"
    elif pillars_only:
        dayun_line = f"大运 {dayun[0]['ganzhi']}→{dayun[-1]['ganzhi']}（仅列运序）"
    else:
        dayun_line = v["dayun_skeleton"].format(
            first=dayun[0].get("ganzhi") or "—", last=dayun[-1].get("ganzhi") or "—")

    # 格局主次：正格是**主**，从格/化格只是**备参**（引擎未定论）。
    # 旧写法把两者并列成「格局：伤官格」＋「从官杀·真从 —— …」，读者不知道信哪个。
    layers = _pattern_layers(analyze_out)
    pattern_line = f"- 格局：{unavailable if unknown else s.get('格局')}"
    if not unknown and layers.get("backup"):
        names = "、".join(b["label"] for b in layers["backup"])
        pending = "（引擎标为未定论，按正格论）" if layers.get("pending") else "（备参）"
        pattern_line += f"；另有从格/化格试探：{names}{pending}"
    wealth = [] if unknown else wealth_use_lines(analyze_out)
    lines += ["", f"## {v['sec_structure']}", "",
              f"- 强弱档：{unavailable if unknown else s.get('强弱')}",
              pattern_line,
              *([f"- {line}" for line in wealth] if wealth else
                [f"- 喜用：{unavailable if unknown else s.get('喜用') or '未定'}"]),
              f"- {dayun_line}"]

    # 关键依据
    lines += ["", f"## {v['sec_basis']}", ""]
    if unknown:
        lines.append(f"- {unavailable}：时辰未知，未作强弱／格局／喜用／命身宫推演。")
    else:
        # 摘要视图只给「结论 + 一句依据」。旧写法把 basis 整串照抄，而 basis 里常含
        # 上百字的古籍原文引证——实测 summary 4078B > default 1947B，"摘要"比"默认"
        # 还长一倍。摘要层要的是可扫读，长引文属 evidence 视图的职责。
        for verdict in con.get("verdicts") or []:
            if wealth and verdict.get("code") == "special_pattern":
                # 从格局部筛选的「失令」与上面强弱项的得令口径不同，不能截成全盘事实。
                continue
            label = (verdict.get("label") or "").split("《", 1)[0].rstrip("（， ")
            if pillars_only and verdict.get("code") == "tian_ke_di_chong":
                clashes = report_clashes(analyze_out)
                if not clashes:
                    continue
                label = f"天克地冲 {len(clashes)} 处"
            basis = _brief_basis(verdict.get("basis") or "")
            tag = _label(_classify_source(verdict.get("basis") or label))
            lines.append(f"- {label} —— {basis}〔{tag}〕" if basis
                         else f"- {label}〔{tag}〕")

    # 边界提醒
    lines += ["", f"## {v['sec_boundary']}", "", _VIEWS_TPL["boundary"]]
    return "\n".join(lines) + "\n"


# 摘要层单条依据的字数上限（超出即截断并标「详见证据视图」）
_BRIEF_BASIS_MAX = 42


def _brief_basis(basis: str) -> str:
    """把 basis 压成一句可扫读的短依据：切掉书证引文，只留判据主干。

    规则（纯字符串，不做语义判断）：
      1. 在第一个「——《」或「——『」之前截断（其后是书证原文引证）；
      2. 再按「；」取第一句；
      3. 仍超 _BRIEF_BASIS_MAX 字则截断加省略号。
    """
    s = (basis or "").strip()
    if not s:
        return ""
    s = re.split(r"——《|——「|（《|《|源L|逐字", s, maxsplit=1)[0]
    s = s.split("；")[0].strip()
    if len(s) > _BRIEF_BASIS_MAX:
        s = s[:_BRIEF_BASIS_MAX].rstrip("，、, ") + "…"
    return s


def _evidence_table(columns: list[str]) -> list[str]:
    head = "| " + " | ".join(columns) + " |"
    sep = "|" + "|".join("---" for _ in columns) + "|"
    return [head, sep]


def render_evidence(analyze_out: dict, *, answer: str = "") -> str:
    """证据视图：四柱／藏干十神／强弱格局／调候／大运流年／神煞，逐项标来源。"""
    v = _VIEWS_TPL["evidence"]
    status = _view_status(analyze_out)
    unknown = status.get("time_precision") == PRECISION_UNKNOWN
    pillars = analyze_out.get("pillars") or {}
    factors = analyze_out.get("factors") or {}

    lines = [f"# {v['title']}", ""]
    lines.append(f"- 口径决策：{_profile_decisions_count(analyze_out)} 条分歧登记")
    lines.append("")

    # 四柱
    lines += [f"## {v['sec_pillars']}", ""]
    lines += _evidence_table([v["col_item"], v["col_value"], v["col_source"]])
    for k in ("year", "month", "day", "hour"):
        p = pillars.get(k) or {}
        if not p:
            continue
        val = (f"{p.get('ganzhi') or '—'}（纳音 {p.get('nayin') or '—'}，"
               f"天干十神 {p.get('ten_god') or '—'}）")
        lines.append(f"| {k} | {val} | {_label('engine')} |")

    # 藏干十神
    lines += ["", f"## {v['sec_hidden']}", ""]
    lines += _evidence_table([v["col_item"], v["col_value"], v["col_source"]])
    for k, f in factors.items():
        cells = [f"{g.get('stem')}={g.get('ten_god')}（{g.get('layer')}）"
                 for g in f.get("ten_gods") or []]
        lines.append(f"| {k} | {'、'.join(cells) or '—'} | {_label('engine')} |")

    # 强弱评分
    sp = analyze_out.get("strength") or {}
    lines += ["", f"## {v['sec_strength']}", ""]
    lines += _evidence_table([v["col_item"], v["col_value"], v["col_source"]])
    if unknown:
        lines.append(f"| 强弱评分 | {_VIEWS_TPL['summary']['unavailable']} | {_label('unknown')} |")
    else:
        for item, key in (("强弱档", "strength"), ("评分", "strength_score"),
                          ("生扶", "sheng_fu"), ("克泄耗", "ke_xie_hao"),
                          ("得令加权", "decree_bonus")):
            lines.append(f"| {item} | {sp.get(key) if sp.get(key) is not None else '—'} | {_label('engine')} |")

        if sp.get("ju_bonus"):
            lines.append(f"| 合局加项 | {sp['ju_bonus']['total']} | {_label('engine')} |")

    # 格局与成败
    con = analyze_out.get("conclusion") or {}
    lines += ["", f"## {v['sec_pattern']}", ""]
    lines += _evidence_table([v["col_item"], v["col_value"], v["col_source"]])
    if unknown:
        lines.append(f"| 格局与成败 | {_VIEWS_TPL['summary']['unavailable']} | {_label('unknown')} |")
    else:
        basis = con.get("pattern_cheng_bai_basis") or ""
        tag = _label(_classify_source(basis or con.get("pattern")))
        lines.append(f"| 格局 | {con.get('pattern') or '—'} | {tag} |")
        lines.append(f"| 成败 | {con.get('pattern_cheng_bai') or '—'} | {tag} |")
        lines.append(f"| 所本 | {basis or '—'} | {tag} |")

    # 调候
    th = analyze_out.get("tiaohou") or {}
    lines += ["", f"## {v['sec_tiaohou']}", ""]
    lines += _evidence_table([v["col_item"], v["col_value"], v["col_source"]])
    lines.append(f"| 调候主神 | {th.get('main') or '—'} | {_label('engine')} |")
    lines.append(f"| 调候佐神 | {th.get('assist') or '—'} | {_label('engine')} |")

    # 大运
    dayun = analyze_out.get("dayun") or []
    lines += ["", f"## {v['sec_dayun']}", ""]
    lines += _evidence_table(["步", "干支", "起止岁", "十神", "来源"])
    if unknown or not dayun:
        lines.append(f"| — | {_VIEWS_TPL['summary']['unavailable']} | — | — | {_label('unknown')} |")
    else:
        for d in dayun:
            approx = "（近似）" if d.get("approximate") and d.get("start_datetime") else ""
            lines.append(f"| {d.get('index')} | {d.get('ganzhi')} | "
                         f"{_age_range(d)} | {d.get('ten_god') or '—'}{approx} | "
                         f"{_label('engine')} |")

    # 流年（取前 6 步）
    liunian = report_years(analyze_out)
    lines += ["", f"## {v['sec_liunian']}", ""]
    lines += _evidence_table(["年", "干支", "十神", "来源"])
    if unknown or not liunian:
        lines.append(f"| — | {_VIEWS_TPL['summary']['unavailable']} | — | {_label('unknown')} |")
    else:
        for ln in liunian[:6]:
            lines.append(f"| {ln.get('year')} | {ln.get('ganzhi')} | {ln.get('ten_god') or '—'} | "
                         f"{_label('engine')} |")

    # 神煞
    shensha = analyze_out.get("shensha") or []
    lines += ["", f"## {v['sec_shensha']}", ""]
    lines += _evidence_table(["神煞", "位置", "来源"])
    if not shensha:
        lines.append(f"| — | 无 | {_label('unknown')} |")
    for sh in shensha:
        tag = _label(_classify_source(sh.get("basis")))
        lines.append(f"| {sh.get('name')} | {'、'.join(sh.get('at') or []) or '—'} | {tag} |")

    lines += ["", "## 书源依据", "", "按执行规则列复核释义，书源原句请循定位查阅。"]
    lines += _research(analyze_out, answer=answer)

    return "\n".join(lines) + "\n"


def _contract_batch() -> str:
    try:
        contract = json.loads((_DATA / "rules" / "layer_contract.json").read_text(encoding="utf-8"))
        return str(contract.get("batch") or "—")
    except Exception:
        return "—"


def render_audit(analyze_out: dict) -> str:
    """审计视图：输入假设／warnings／引文位置／字段来源／版本信息／不可给结论。"""
    v = _VIEWS_TPL["audit"]
    status = _view_status(analyze_out)
    lines = [f"# {v['title']}", ""]

    # 输入假设
    lines += [f"## {v['sec_assumptions']}", ""]
    assumptions = status.get("assumptions") or []
    if not assumptions:
        lines.append("- 无额外默认假设。")
    for a in assumptions:
        lines.append(f"- {a.get('key')}：{a.get('text')}（影响：{'、'.join(a.get('impact') or [])}）")

    # warnings 逐条
    lines += ["", f"## {v['sec_warnings']}", ""]
    warns = status.get("warnings") or []
    if not warns:
        lines.append("- 无警告。")
    else:
        lines += _evidence_table([v["col_code"], v["col_severity"], v["col_fields"], v["col_message"]])
        for w in warns:
            fields = "、".join(w.get("affected_fields") or [])
            lines.append(f"| {w.get('code')} | {w.get('severity')} | {fields} | {w.get('message')} |")

    lines += ["", f"## {v['sec_citations']}", "", *_trace_lines(analyze_out.get("rule_trace"), analysis=analyze_out)]

    # 字段来源
    lines += ["", f"## {v['sec_field_sources']}", ""]
    lines += _evidence_table(["字段", "来源归类"])
    for key in analyze_out.keys():
        tag = _label(_FIELD_SOURCE.get(key, "interpretation"))
        lines.append(f"| {key} | {tag} |")

    # 版本信息
    policy = analyze_out.get("calendar_policy") or {}
    lines += ["", f"## {v['sec_version']}", ""]
    lines.append(f"- 学科：{analyze_out.get('discipline') or 'bazi'}")
    lines.append(f"- 契约 schema：1；契约 batch：{_contract_batch()}")
    lines.append(f"- 历法：{status.get('date_calendar') or 'solar'}")
    lines.append(f"- 日界／子时口径：boundary={policy.get('boundary')}，zi_hour={policy.get('zi_hour')}")
    moment = policy.get("moment")
    if moment:
        lines.append(
            f"- 交节信息：{moment.get('month_of_jie') or '—'}"
            f"（交节时刻 {moment.get('month_jie_instant') or '—'}）；"
            f"当日交节日={'是' if moment.get('day_of_jie') else '否'}；"
            f"near_midnight={bool(moment.get('near_midnight'))}")
        if policy.get("instant_caliber") == "not_exposed":
            lines.append("- 历法口径：当前未暴露按交节时刻精算（instant）口径，按日界（day）口径排盘。")
    else:
        lines.append("- 交节信息：无出生时刻可溯，交节时刻不参与本盘。")
    lines.append(f"- {_profile_brief(analyze_out)}")

    # 不可给结论
    unavailable = status.get("unavailable_outputs") or []
    lines += ["", f"## {v['sec_unavailable']}", ""]
    if not unavailable:
        lines.append("- 无因输入不确定而扣减的产物。")
    for item in unavailable:
        lines.append(f"- {item}")

    return "\n".join(lines) + "\n"


# ---------------------------------------------------------------- 三档分层视图（P0-3）
def _tier(key: str) -> str:
    return _VIEWS_TPL["tiers"].get(key, key)


#: 条件短语被摘残后可能悬空的连接词／否定词（末段以这些字收尾即视为残句）
_DANGLING_TAIL = ("非", "而", "但", "则", "且", "或", "未", "不", "无", "亦")


def _drop_dangling_tail(head: str) -> str:
    """截去末尾悬空的残段：末段以连接词／否定词收尾、其后无谓语，判为摘残。"""
    parts = re.split(r"[，,；;]", head)
    while len(parts) > 1 and parts[-1].strip().endswith(_DANGLING_TAIL):
        parts.pop()
    out = "，".join(p.strip() for p in parts if p.strip())
    return out.strip("；; ，,。 ")


def _short_reason(basis: object) -> str:
    """备参原因的首屏短摘：去掉书名行号与 ``——`` 后的书证，保留内联条件短语；不二次计算。

    此前把 head 内联 ``「…」`` 一并摘除，条件短语（如「并旺」）丢失后留下
    ``杀势成党非，`` 这类悬空残句；现保留内联 ``「」``，只剥书证定位串，并对
    摘残的悬空连接词段做兜底截除。
    """
    t = str(basis or "").strip()
    if not t:
        return _tier("line_backup_pending")
    head = re.split(r"——", t)[0]
    head = re.sub(r"《[^》]+》源L\d+", "", head)
    head = re.sub(r"源L\d+", "", head)
    head = _drop_dangling_tail(head)
    return head or _tier("line_backup_pending")


def _useful_method(sp: dict) -> str:
    """用神取法标签：只从既有 ``useful_basis`` 文案派生，不二次计算、不另造口径。"""
    b = str(sp.get("useful_basis") or "")
    if "从旺" in b or "从强" in b:
        return "顺势（从旺/从强）"
    if "从儿顺势" in b:
        return "从儿顺势"
    if "流通" in b:
        return "中和流通"
    if "pattern_use" in sp:
        return sp.get("useful_basis") or "未定"
    if "扶抑" in b:
        return "扶抑"
    return _VIEWS_TPL["tiers"]["na"]


def _pattern_layers(analyze_out: dict) -> dict:
    """格局分层：主判＝``conclusion.pattern``（月令本气定格）；备参＝从格／从化试探层。

    只读 analyze JSON 既有字段，不二次计算；引擎未给并列标记时不伪造唯一结论。
    """
    con = analyze_out.get("conclusion") or {}
    sp = analyze_out.get("strength") or {}
    main = con.get("pattern") or ""
    backup: list[dict] = []
    fk = sp.get("from_kind") or ""
    ft = sp.get("from_type") or ""
    label = sp.get("tentative_special") or ""
    if fk:
        if not label:
            label = fk + (f"·{ft}" if ft else "")
        backup.append({"kind": "cong", "label": label, "reason": sp.get("from_basis") or ""})
    hk = sp.get("hua_kind") or ""
    ht = sp.get("hua_type") or ""
    if hk:
        backup.append({"kind": "hua", "label": f"{hk}·{ht}" if ht else hk,
                       "reason": sp.get("hua_reason") or ""})
    pending = False
    for vd in con.get("verdicts") or []:
        if vd.get("code") == "special_pattern":
            b = str(vd.get("basis") or "")
            if "未作定论" in b or "需人工复核" in b:
                pending = True
    return {"main": main, "backup": backup, "pending": pending}


def _risk_signals(analyze_out: dict) -> list[str]:
    """机械结构信号（病药／冲克／关隔／调候冲突）；只列标签，不批吉凶。"""
    signals: list[str] = []
    bing = analyze_out.get("bing_yao") or {}
    bing_b = bing.get("bing") or {}
    if bing_b.get("病"):
        signals.append(f"病药：{bing_b['病']}（药 {bing_b.get('药') or '未取'}）")
    tkd = report_clashes(analyze_out)
    if isinstance(tkd, dict):
        for side in ("天克", "地冲"):
            for item in tkd.get(side) or []:
                signals.append(f"{side}：{item.get('pair') or item.get('text') or '—'}")
    elif isinstance(tkd, list):
        for item in tkd:
            if isinstance(item, dict) and item.get("text"):
                signals.append(f"天克地冲：{item['text']}")
    for rel in analyze_out.get("pillar_relations") or []:
        if rel.get("text"):
            signals.append(f"干支关系：{rel['text']}")
    for tg in analyze_out.get("tong_guan") or []:
        if tg.get("label"):
            signals.append(f"通关/关隔：{tg['label']}")
    for vd in (analyze_out.get("conclusion") or {}).get("verdicts") or []:
        if vd.get("code") == "tiaohou_fuyi_conflict" and vd.get("label"):
            signals.append(vd["label"])
    return signals


def _quality_lines(analyze_out: dict) -> list[str]:
    status = analyze_out.get("input_status") or {}
    birth = analyze_out.get("birth") or {}
    policy = analyze_out.get("calendar_policy") or {}
    lines: list[str] = []
    prec = status.get("time_precision")
    if birth.get("datetime"):
        if prec:
            lines.append(_tier("quality_precision").format(
                precision=_PRECISION_LABEL.get(prec, prec)))
    else:
        lines.append(_tier("quality_ganzhi_only"))
    for w in status.get("warnings") or []:
        sev = _SEVERITY_TEXT.get(w.get("severity"), w.get("severity") or "—")
        msg = w.get("message") or _LIMITS_TEXT.get(w.get("code"), w.get("code")) or "—"
        lines.append(_tier("quality_warning").format(message=msg, severity=sev))
    for al in status.get("assumptions") or []:
        if al.get("text"):
            lines.append(_tier("quality_assumption").format(text=al["text"]))
    # 交节信息（F4）：moment 为内核字段透传；无时刻可溯时如实标注，不补造交节信息。
    moment = policy.get("moment")
    if moment:
        if moment.get("day_of_jie"):
            lines.append(_tier("quality_jie_day").format(
                month_of_jie=moment.get("month_of_jie") or "—",
                month_jie_instant=moment.get("month_jie_instant") or "—"))
        else:
            lines.append(_tier("quality_jie_normal").format(
                month_of_jie=moment.get("month_of_jie") or "—",
                month_jie_instant=moment.get("month_jie_instant") or "—"))
        if policy.get("instant_caliber") == "not_exposed":
            lines.append(_tier("quality_instant_note"))
    else:
        lines.append(_tier("quality_moment_unavailable"))
    for lim in status.get("limits") or []:
        code = lim if isinstance(lim, str) else (lim.get("code") or "")
        text = _LIMITS_TEXT.get(
            code, lim if isinstance(lim, str) else (lim.get("text") or code or "—"))
        lines.append(_tier("quality_limit").format(text=text))
    for item in status.get("unavailable_outputs") or []:
        text = item if isinstance(item, str) else (item.get("code") or item.get("name") or "—")
        lines.append(_tier("quality_unavailable").format(item=text))
    return lines


def render_tier_default(analyze_out: dict, *, show_score: bool = True) -> str:
    """默认档：结论在前、证据在后。首屏只给四柱／日主强弱／格局主判／喜用／
    结构信号／输入质量与边界；古籍长引文与机械因子明细退到 full／evidence 档。

    ``show_score=False`` 供默认档在 branch（仅时辰）精度下隐藏小数强弱得分与推导依据；
    full／evidence 档以 ``show_score=True`` 调用，分值仍完整保留（F5）。
    """
    t = _VIEWS_TPL["tiers"]
    status = _view_status(analyze_out)
    unknown = status.get("time_precision") == PRECISION_UNKNOWN
    branch = status.get("time_precision") == PRECISION_BRANCH
    hide_score = branch and not show_score
    s = analyze_out.get("chart_summary") or {}
    con = analyze_out.get("conclusion") or {}
    sp = analyze_out.get("strength") or {}
    birth = analyze_out.get("birth") or {}
    summary_pillars = s.get("四柱") or {}
    pillars = analyze_out.get("pillars") or {}

    lines = [f"# {t['title_default']}", "", t["note_tier"], ""]

    # ① 四柱与出生信息
    lines += [f"## {t['sec_pillars']}", ""]
    gz = [summary_pillars.get(k) or (pillars.get(k) or {}).get("ganzhi")
          for k in ("year", "month", "day", "hour")]
    gz = [x for x in gz if x]
    lines.append(t["line_pillars"].format(pillars="　".join(gz) if gz else t["na"]))
    policy = analyze_out.get("calendar_policy") or {}
    cal = policy.get("calendar") or status.get("date_calendar")
    if cal:
        lines.append(t["line_calendar"].format(calendar=cal))
    gender = birth.get("gender") or "—"
    dt = birth.get("datetime") or ""
    if dt:
        lines.append(t["line_birth"].format(
            gender=gender, datetime=dt,
            precision=_PRECISION_LABEL.get(
                status.get("time_precision"), status.get("time_precision") or "—")))
    else:
        lines.append(t["line_birth_unknown"].format(gender=gender))

    # ② 日主与强弱
    lines += ["", f"## {t['sec_daymaster']}", ""]
    dm = s.get("日主") or (pillars.get("day") or {}).get("stem") or t["na"]
    strength = con.get("strength") or sp.get("strength")
    score = con.get("strength_score")
    if score is None:
        score = sp.get("strength_score")
    if unknown or not strength:
        lines.append(f"日主：{dm}；强弱：{_VIEWS_TPL['unknown_marker']}（{t['unknown_hour_note']}）")
    elif "strength_basis" in sp:
        lines.append(f"日主：{dm}，强弱：{strength}。{sp['strength_basis']}。{sp['limits']}")
    elif hide_score:
        # branch 精度：只给定性档位 + 精度受限说明；小数得分与推导依据退到 full／evidence。
        lines.append(t["line_daymaster_branch"].format(daymaster=dm, strength=strength))
    else:
        lines.append(t["line_daymaster"].format(
            daymaster=dm, strength=strength,
            score=score if score is not None else t["na"]))
        sbasis = next((vd.get("basis") for vd in con.get("verdicts") or []
                       if vd.get("code") == "strength"), None)
        if sbasis:
            lines.append(t["line_strength_basis"].format(basis=sbasis))

    # ③ 格局主判（主判／备参分层；不伪造唯一结论）
    lines += ["", f"## {t['sec_pattern']}", ""]
    layers = _pattern_layers(analyze_out)
    if unknown or not layers["main"]:
        lines.append(f"格局：{_VIEWS_TPL['unknown_marker']}（{t['unknown_hour_note']}）")
    else:
        lines.append(t["line_main_pattern"].format(pattern=layers["main"]))
        cb = con.get("pattern_cheng_bai")
        if cb:
            lines.append(t["line_cb"].format(cheng_bai=cb))
        pbasis = sp.get("pattern_basis")
        if pbasis:
            lines.append(t["line_cb_basis"].format(basis=pbasis))
    for b in layers["backup"]:
        if b["kind"] == "cong":
            basis = ("从格筛选与强弱判定对会支的处理不同"
                     if wealth_support_note(wealth_candidate_strength(analyze_out)) else _short_reason(b["reason"]))
            lines.append(t["line_backup"].format(
                label=b["label"], basis=basis))
        else:
            lines.append(t["line_backup_hua"].format(
                label=b["label"], reason=b.get("reason") or t["na"]))
    if layers["pending"]:
        lines.append(t["line_backup_pending"])
    if not layers["main"] and len(layers["backup"]) >= 2:
        lines.append(t["line_tied"].format(
            a=layers["backup"][0]["label"], b=layers["backup"][1]["label"]))

    # ④ 喜用
    lines += ["", f"## {t['sec_useful']}", ""]
    ug = con.get("useful_gods") or sp.get("useful_gods") or []
    tg = con.get("taboo_gods") or sp.get("taboo_gods") or []
    wealth = [] if unknown else wealth_use_lines(analyze_out)
    if wealth:
        lines.extend(wealth)
    elif not ug and sp.get("from_kind") == "从儿" and sp.get("useful_basis"):
        lines.append("喜用未定。" + sp["useful_basis"] + "。")
    elif unknown or not ug:
        lines.append(t["line_useful_empty"])
    else:
        lines.append(t["line_useful"].format(
            useful="、".join(ug), taboo="、".join(tg) or t["na"],
            method=_useful_method(sp)))

    # ⑤ 结构信号与偏向
    lines += ["", f"## {t['sec_risk']}", ""]
    signals = _risk_signals(analyze_out)
    if signals:
        lines.append(t["risk_prefix"] + "；".join(signals) + "。")
    else:
        lines.append(t["risk_empty"])

    # ⑥ 输入质量与边界
    lines += ["", f"## {t['sec_quality']}", ""]
    for ln in _quality_lines(analyze_out):
        lines.append(ln)
    lines.append(f"- {_profile_brief(analyze_out)}")
    lines.append(t["boundary"])
    return "\n".join(lines) + "\n"


def _factor_lines(analyze_out: dict) -> list[str]:
    """完整档追加的机械因子与推导明细；只列结构标签与读数，不贴古籍长引文。"""
    t = _VIEWS_TPL["tiers"]
    status = _view_status(analyze_out)
    unknown = status.get("time_precision") == PRECISION_UNKNOWN
    sp = analyze_out.get("strength") or {}
    pillars = analyze_out.get("pillars") or {}
    factors = analyze_out.get("factors") or {}
    con = analyze_out.get("conclusion") or {}
    lines = ["", f"## {t['sec_factors']}", ""]

    # 四柱与藏干十神
    lines += ["### 四柱与藏干十神", ""]
    lines += _evidence_table(["柱", "干支", "纳音", "天干十神", "藏干十神"])
    for k in ("year", "month", "day", "hour"):
        p = pillars.get(k) or {}
        f = factors.get(k) or {}
        hidden = "、".join(
            f"{g.get('stem')}={g.get('ten_god')}（{g.get('layer')}）"
            for g in f.get("ten_gods") or []) or "—"
        lines.append(f"| {k} | {p.get('ganzhi') or '—'} | {p.get('nayin') or '—'} | "
                     f"{p.get('ten_god') or '—'} | {hidden} |")

    # 强弱分项
    lines += ["", "### 强弱分项", ""]
    lines += _evidence_table(["项", "值"])
    for item, key in (("强弱档", "strength"), ("强弱得分", "strength_score"),
                      ("生扶", "sheng_fu"), ("克泄耗", "ke_xie_hao"),
                      ("得令加权", "decree_bonus"), ("局聚", "ju_bonus")):
        val = sp.get(key)
        if isinstance(val, dict):
            val = f"合计 {val.get('total')}" if "total" in val else "—"
        lines.append(f"| {item} | {val if val is not None else '—'} |")

    # 调候
    th = analyze_out.get("tiaohou") or {}
    lines += ["", "### 调候", ""]
    lines.append(f"- 调候主神：{th.get('main') or '—'}；佐神：{th.get('assist') or '—'}")

    # 大运
    dayun = analyze_out.get("dayun") or []
    lines += ["", "### 大运", ""]
    lines += _evidence_table(["步", "干支", "起止岁", "十神"])
    if unknown or not dayun:
        lines.append(f"| — | {_VIEWS_TPL['summary']['unavailable']} | — | — |")
    else:
        for d in dayun:
            approx = "（近似）" if d.get("approximate") and d.get("start_datetime") else ""
            lines.append(f"| {d.get('index')} | {d.get('ganzhi')} | "
                         f"{_age_range(d)} | "
                         f"{d.get('ten_god') or '—'}{approx} |")

    # 流年（前六）
    liunian = report_years(analyze_out)
    lines += ["", "### 流年（前六）", ""]
    lines += _evidence_table(["年", "干支", "十神"])
    if unknown or not liunian:
        lines.append(f"| — | {_VIEWS_TPL['summary']['unavailable']} | — |")
    else:
        for ln in liunian[:6]:
            lines.append(f"| {ln.get('year')} | {ln.get('ganzhi')} | {ln.get('ten_god') or '—'} |")

    # 神煞
    shensha = analyze_out.get("shensha") or []
    lines += ["", "### 神煞", ""]
    if not shensha:
        lines.append("- 无")
    for sh in shensha:
        lines.append(f"- {sh.get('name')}（{'、'.join(sh.get('at') or []) or '—'}）")

    # 其他结构因子
    lines += ["", "### 其他结构因子", ""]
    xk = analyze_out.get("xunkong") or []
    if xk:
        lines.append(f"- 空亡：{'、'.join(xk)}")
    ty = analyze_out.get("tai_yuan") or {}
    if ty.get("ganzhi"):
        lines.append(f"- 胎元：{ty['ganzhi']}")
    for side, label in (("san_hui", "三会"), ("ten_god_combos", "十神组合"),
                         ("tian_ke_di_chong", "天克地冲")):
        items = report_clashes(analyze_out) if side == "tian_ke_di_chong" else analyze_out.get(side) or []
        if items:
            lines.append(f"- {label}：{len(items)} 项（明细见证据档）")
    for tg in analyze_out.get("tong_guan") or []:
        if tg.get("label"):
            lines.append(f"- 通关/关隔：{tg['label']}")
    bing = analyze_out.get("bing_yao") or {}
    bb = bing.get("bing") or {}
    if bb.get("病"):
        lines.append(f"- 病药：{bb['病']}（药 {bb.get('药') or '未取'}；"
                     f"药在局中：{'是' if bb.get('药在局中') else '否'}）")
    ffz = analyze_out.get("female_fu_zi") or con.get("female_fu_zi")
    if ffz:
        for star in ("夫星", "子星"):
            positions = [f"{item['柱']} {item['位']} {item['十神']}" for item in ffz.get(star) or []]
            lines.append(f"- 女命{star}：" + ("、".join(positions) or "未见"))
    ly = analyze_out.get("liu_yue") or []
    if ly and not (analyze_out.get("question_calendar") or {}).get("segments"):
        lines.append(f"- 流月：{len(ly)} 步（首月 {ly[0].get('ganzhi') or '—'}）")
    xy = analyze_out.get("xiao_yun") or []
    if xy:
        lines.append(f"- 小运：{len(xy)} 步（首运 {xy[0].get('ganzhi') or '—'}）")
    ydb = analyze_out.get("dayun_cheng_bai") or []
    if ydb:
        lines.append(f"- 行运成格变格：{len(ydb)} 步有裁决（明细见证据档）")
    nm = con.get("nayin_xiangge")
    if isinstance(nm, dict):
        lines.append(f"- 纳音性质名：{nm.get('label') or nm.get('性质名') or '—'}")
    elif nm:
        lines.append(f"- 纳音性质名：{nm}")
    xiang = analyze_out.get("xiang") or {}
    if xiang:
        lines.append(f"- 象层素材：{'、'.join(k for k in xiang.keys() if k != 'basis')}"
                     "（象意提示，非医学诊断）")
    return lines


def render_tier_full(analyze_out: dict) -> str:
    """完整档：默认档 + 机械因子与推导明细；同一 analyze JSON，不二次计算。

    分值与推导依据在完整档／证据档完整保留（F5：仅默认 branch 档隐藏小数得分）。
    """
    t = _VIEWS_TPL["tiers"]
    base_lines = render_tier_default(analyze_out, show_score=True).rstrip("\n").splitlines()
    base_lines[0] = f"# {t['title_full']}"
    lines = base_lines + [""]
    lines += _factor_lines(analyze_out)
    return "\n".join(lines) + "\n"


def render_tier_evidence(analyze_out: dict) -> str:
    """证据档：完整档加实际执行规则与复核释义。"""
    t = _VIEWS_TPL["tiers"]
    base_lines = render_tier_full(analyze_out).rstrip("\n").splitlines()
    base_lines[0] = f"# {t['title_evidence']}"
    classic = render_evidence(analyze_out, answer="\n".join(base_lines)).rstrip("\n").splitlines()
    body = [ln for ln in classic if not ln.startswith("# ")]
    lines = base_lines + ["", f"## {t['sec_evidence_app']}", ""]
    lines += body
    return "\n".join(lines) + "\n"


def _kv_table(rows: list[tuple[str, object]]) -> list[str]:
    lines = ["| 项 | 值 |", "|---|---|"]
    for k, v in rows:
        lines.append(f"| {k} | {v if v is not None else '—'} |")
    return lines


def render_time(analyze_out: dict) -> str:
    """时间基准视图：历法／闰月、转换结果、时间基准、时区／经度／均时差／真太阳时、跨日警告。

    只读 analyze 透传的 ``time_input`` 块，不二次计算；旧盘无该块时如实标注默认民用公历。
    """
    t = _VIEWS_TPL["time"]
    ti = analyze_out.get("time_input")
    status = _view_status(analyze_out)
    lines = [f"# {t['title']}", ""]

    if (analyze_out.get("birth") or {}).get("datetime_source") == "ganzhi":
        return "\n".join([*lines, _tier("quality_ganzhi_only"), ""])
    if status.get("time_precision"):
        lines.append(f"时间精度：{_PRECISION_LABEL.get(status['time_precision'], status['time_precision'])}")
        lines.append("")

    if not ti:
        lines.append(t["no_block"])
        lines.append("")
        return "\n".join(lines)

    basis = t["basis_apparent"] if ti.get("basis") == "apparent_solar" else t["basis_civil"]
    cal = t["cal_lunar"] if ti.get("calendar") == "lunar" else t["cal_solar"]
    lines += [f"## {t['sec_basis']}", ""]
    lines += _kv_table([
        ("时间基准", basis),
        ("输入历法", cal),
    ])
    lines.append("")

    lunar = ti.get("lunar")
    if lunar:
        lines += [f"## {t['sec_lunar']}", ""]
        lines += _kv_table([
            (t["row_raw"], lunar.get("raw")),
            (t["row_leap"], t["leap_yes"] if lunar.get("is_leap") else t["leap_no"]),
            (t["row_converted"], lunar.get("converted_solar")),
            (t["row_version"], lunar.get("table_version")),
            (t["row_range"], lunar.get("support_range")),
        ])
        lines.append("")

    sun = ti.get("true_sun")
    if sun and sun.get("enabled"):
        crossed = t["crossed_yes"] if sun.get("day_crossed") else t["crossed_no"]
        rows = [
            (t["row_offset"], sun.get("utc_offset")),
            (t["row_meridian"], sun.get("standard_meridian_deg")),
            (t["row_longitude"], sun.get("longitude")),
            (t["row_diff"], sun.get("longitude_diff_min")),
            (t["row_eot"], sun.get("equation_of_time_min")),
            (t["row_mean"], sun.get("local_mean_time")),
            (t["row_apparent"], sun.get("apparent_solar_time")),
            (t["row_crossed"], crossed),
            (t["row_algorithm"], sun.get("algorithm")),
            (t["row_source"], sun.get("source")),
        ]
        note = sun.get("note")
        if note:
            rows.append(("备注", note))
        lines += [f"## {t['sec_sun']}", ""]
        lines += _kv_table(rows)
        lines.append("")

    warnings = ti.get("warnings") or []
    if warnings:
        lines += [f"## {t['sec_warnings']}", ""]
        for w in warnings:
            lines.append(f"- {w.get('message') or w.get('code')}")
        lines.append("")

    return "\n".join(lines) + "\n"


_VIEW_BUILDERS = {
    "summary": render_summary,
    "evidence": render_tier_evidence,
    "audit": render_audit,
    # 默认档在 branch 精度下隐藏小数得分；full／evidence 经各自构建器以 show_score=True 保留分值。
    "default": lambda a: render_tier_default(a, show_score=False),
    "full": render_tier_full,
    "time": render_time,
}


def render_view(analyze_out: dict, view: str) -> str:
    if view not in _VIEW_BUILDERS:
        raise ValueError(f"未知视图：{view}")
    if _view_status(analyze_out).get("boundary_fields"):
        return _boundary_report(analyze_out, view)
    text = _VIEW_BUILDERS[view](analyze_out)
    if analyze_out.get("profile_comparison") and view != "evidence":
        text += "\n".join(_research(analyze_out, answer=text)) + "\n"
    return text


# ---------------------------------------------------------------- 校验（内存负例自证用）
def validate_view(view: str, text: str, analyze_out: dict) -> list[str]:
    """结构化校验：返回判红问题清单；空表即通过。只读文本与既有状态，不二次计算。"""
    problems: list[str] = []
    status = _view_status(analyze_out)
    unknown = status.get("time_precision") == PRECISION_UNKNOWN

    for phrase in _VIEWS_TPL["forbidden_phrases"]:
        if phrase in text:
            problems.append(f"出现结构外／禁忌措辞：{phrase!r}")

    if view == "evidence":
        if _VIEWS_TPL["evidence"]["col_source"] not in text:
            problems.append("evidence 视图缺『来源』列（所本／来源整列丢失）")
    if view == "audit":
        if _VIEWS_TPL["audit"]["sec_warnings"] not in text:
            problems.append("audit 视图缺警告逐条段")

    if unknown:
        if _VIEWS_TPL["unknown_marker"] not in text:
            problems.append("unknown 盘视图缺『未知』标注")
        for level in ("偏弱", "偏强", "中和", "从旺", "从强", "从气", "从势"):
            if f"强弱档：{level}" in text:
                problems.append(f"unknown 盘出现强弱结论档：{level}")
    return problems


def main() -> int:
    force_utf8_stdio()
    ap = argparse.ArgumentParser(description="命·报告（render 段）")
    ap.add_argument("analyze_json", nargs="?")
    ap.add_argument("--fmt", choices=("md", "html"), default="md", action=_OnceAction,
                    help="报告格式，默认 Markdown，可导出独立 HTML")
    ap.add_argument("--view", choices=("summary", "audit", "default", "full", "evidence", "time"), default=None, action=_OnceAction,
                    help="报告视图；不传则输出正文报告。default/full/evidence 为三档分层视图（结论→机械因子→证据）；time 为时间基准视图")
    ap.add_argument("--print-brief", action="store_true", help="写报告的同时把解读要点输出到终端")
    ap.add_argument("-o", "--out", type=Path, action=_OnceAction)
    args = ap.parse_args()

    if args.analyze_json:
        try:
            a = json.loads(Path(args.analyze_json).read_text(encoding="utf-8"))
        except FileNotFoundError:
            return _fail(f"输入文件不存在或读不到：{args.analyze_json}；请先跑 analyze 段产出该文件，或核对路径")
        except json.JSONDecodeError as exc:
            return _fail(f"输入 JSON 解析失败：{args.analyze_json}（{exc.msg}，行 {exc.lineno}）；"
                         "该文件可能不是 analyze 段产物")
        except OSError as exc:
            return _fail(f"读取输入失败：{args.analyze_json}：{exc.strerror or exc}；请核对文件权限与路径")
    else:
        from analyze import analyze as _analyze
        from chart import chart as _chart

        # 样例常量，非当前时刻（CLI 自测兜底，不回落到 now()）。
        a = _analyze(_chart(datetime_str="1990-05-20 10:30"))

    text = render_view(a, args.view) if args.view else render(a)
    if args.fmt == "html":
        title, _, body = text.partition("\n")
        text = report_page_from_markdown(title=title.removeprefix("# "), markdown=body)
    try:
        if args.out:
            args.out.parent.mkdir(parents=True, exist_ok=True)
            args.out.write_text(text, encoding="utf-8")
            if args.print_brief:
                print(brief(a))
        else:
            print(text)
    except OSError as exc:
        return _fail(f"写出失败：{args.out}：{exc.strerror or exc}；目标目录只读或不可写时，请改用 -o 指定可写路径")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
