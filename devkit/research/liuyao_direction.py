"""六爻日常回复先导。仅按固定单题协议提取候选方向，不读结局，不补算卦象。"""
from __future__ import annotations

import argparse
from copy import deepcopy
from datetime import date, timedelta, timezone
from math import isfinite
import sys

if __package__:
    from . import study_common as common
else:
    import study_common as common


QUESTION = "这位朋友会在七天内回复我的消息吗？"
FEATURES = ("liuyao_proxy",)
PROFILE = "liuyao.profile.zengshan_yelhe"
USE = "step2_use_god_identification"
CONTEXT = {"class": "其他", "focus": "人际沟通", "ask": "趋势", "scenario": "",
           "domain": "", "advice": "人际", "use_key": None, "payer": False}
_FULL_MARKERS = ("lineage", "rule_set_version", "advanced_analysis")
_HEX_CLAIMS = {"liuyao.hex_liuhe": "六合卦", "liuyao.hex_liuchong": "六冲卦"}


def _skip(reason):
    return {"status": "abstain", "reason": reason, "model": None}


def _clock(analysis, start, end):
    """固定偏移、分钟精度。以 UTC 验证实际时长，再按原盘墙钟核日期。"""
    dt, summary = analysis["divination_time"], analysis["chart_summary"]
    base, policy = dt["time_base"], analysis["calendar_policy"]
    offset = base["utcoffset_min"]
    if (dt["time_basis"] != "local_standard_offset" or dt["notice"] != []
            or type(offset) is not int or not -720 <= offset <= 840
            or type(base["standard_offset_min"]) is not int or base["standard_offset_min"] != offset
            or type(base["dst_min"]) is not int or base["dst_min"] != 0
            or base["tz"] is not None or "dst_fold" in base
            or policy["anchor_uncertainty"] != "minute" or policy["boundary_certainty"] != "certain"
            or start.second or start.microsecond):
        return "ambiguous_clock"
    zone = timezone(timedelta(minutes=offset))
    wall = start.astimezone(zone).replace(tzinfo=None)
    if (base["instant_utc"] != start.replace(tzinfo=None).isoformat(" ")
            or not (wall.isoformat(" ", "minutes") == dt["datetime"]
                    == base["local_standard_datetime"] == summary["时间"])
            or summary["时区口径"] != dt["time_basis"]):
        return "clock_mismatch"
    window = analysis["conclusion"]["应期窗口"]
    first, last = wall.date(), end.astimezone(zone).date()
    if ("期限限制" in window or "所问单位" in window
            or window.get("所问时段") != {"原词": "七天内", "起": str(first), "止": str(last)}):
        return "unbound_period"
    # 遵循原报告的期内无候选停判。首尾两日仅部分在窗内，不替日期补时刻。
    days = window.get("候选")
    if not isinstance(days, list) or not days:
        return "no_timing"
    dates = [date.fromisoformat(d) for d in days]
    if min(dates) < first or max(dates) > last or not any(first < d < last for d in dates):
        return "ambiguous_timing"
    return None


def _use_bound(analysis, use):
    """只收唯一明爻。伏藏构造的虚拟爻也可能有位置。"""
    selected = use["selected_use_god"]
    if (use["use_god_policy"] is not None or not selected or selected.get("is_fu_cang") or selected.get("huachu")
            or use["has_use_god_in_hexagram"] is not True or use["has_fu_cang"] is not False
            or type(use["use_god_count"]) is not int or use["use_god_count"] != 1
            or use["use_god_positions"] != [selected]):
        return False
    lines = analysis["original_hexagram"]["yao_lines"]
    if not isinstance(lines, list) or len(lines) != 6:
        return False
    for i, line in enumerate(lines, 1):
        branch = line["earthly_branch"]
        if (type(line["position"]) is not int or line["position"] != i
                or type(branch) is not str or len(branch) != 1 or not branch.isalpha()
                or type(line["value"]) is not int or line["value"] not in (6, 7, 8, 9)):
            return False
    strength = analysis["thinking_chain"]["step3_strength_analysis"]
    summary = analysis["chart_summary"]
    pos = selected["position"]
    return (use["use_god_category"] == summary["用神"] == "兄弟"
            and all(type(n) is int and n == pos for n in
                    (pos, summary["用神爻"], strength["use_god_position"]))
            and [line["position"] for line in lines if line["six_relation"] == "兄弟"] == [pos]
            and selected["earthly_branch"] == lines[pos-1]["earthly_branch"] == strength["use_god_branch"])


def _material_reason(synthesis, advanced):
    """只核对原盘记载，不重算分数。无待用明细的旧投影无法证明是否已做撤项复算。"""
    combo = advanced.get("triple_combo", {})
    issues = None
    if "pending_details" in combo:
        pending, formed = combo["pending_details"], combo.get("details", [])
        if not isinstance(pending, list) or not isinstance(formed, list):
            return "invalid_structure"
        # 已成破局优先，二者不重复扣分。否则只核第一条实际有损的待用材料。
        if not any(c.get("combo_status") == "破局" and c.get("combo_issues") for c in formed):
            issues = next((c["material_issues"] for c in pending if c.get("material_issues")), None)
    if "material_sensitivity" not in synthesis:
        return "invalid_structure" if issues else None
    sensitivity = synthesis["material_sensitivity"]
    if not isinstance(sensitivity, dict) or type(sensitivity.get("flip")) is not bool:
        return "invalid_structure"
    if issues:
        score = sensitivity.get("without_score")
        if (not isinstance(issues, list) or not all(common.valid_name(s) for s in issues)
                or sensitivity.get("issues") != issues or type(score) not in (int, float)
                or not isfinite(score) or "without_verdict" not in sensitivity):
            return "invalid_structure"
    if "without_verdict" in sensitivity:
        other = sensitivity["without_verdict"]
        if other not in ("大吉", "吉", "平吉", "平凶", "凶", "大凶"):
            return "invalid_structure"
        if ("凶" in other) != ("凶" in synthesis["verdict"]):
            return "conflict"
    return "conflict" if sensitivity["flip"] else None


def _direction(chain, conclusion, advanced=None):
    synthesis = chain["step5_synthesis"]
    reason = _material_reason(synthesis, advanced or {})
    if reason:
        return _skip(reason)
    judgment = conclusion["judgment"]
    direction = judgment["direction"]
    if direction not in ("成", "不成"):
        return _skip("undecided")
    confidence = judgment["confidence"]
    if (judgment["domain"] != "" or judgment["overlay"] != ""
            or confidence not in ("高", "中", "低")
            or not (judgment["base_cell"] == judgment["cell"] == f"{direction}·{confidence}")):
        return _skip("judgment_mismatch")
    primary = synthesis["verdict"]
    if primary not in ("吉", "大吉", "凶", "大凶"):
        return _skip("unclear_primary")
    # 默认口径的三处主判同源。精简投影可省略分支，显式分歧不能压成单一特征。
    if (chain["step4_change_analysis"].get("rescue_dispute")
            or any(synthesis.get(key, primary) != primary for key in ("present_verdict", "rescue_verdict"))
            or not (primary == conclusion["方向"] == conclusion["verdict"] == judgment["verdict_now"])
            or (direction == "成") != (primary in ("吉", "大吉"))):
        return _skip("conflict")
    return {"status": "ok", "reason": "proxy_only", "model": int(direction == "成")}


def _warning_reason(analysis, synthesis):
    """核对原盘记录。旧版空告警表不能排除调分规则与卦体明文相反。"""
    if "warnings" not in analysis and any(k in analysis for k in _FULL_MARKERS):
        return "missing_warnings"
    warnings = analysis.get("warnings", [])
    if isinstance(warnings, list) and any(isinstance(w, dict) and w.get("code") == "HEXAGRAM_CLASS_CONFLICT"
                                          for w in warnings):
        return "hexagram_class_conflict"
    if warnings != []:
        return "restricted"
    if "advanced_analysis" in analysis and "direction_caps" in synthesis:
        kind = analysis["advanced_analysis"]["clash_harmony"]["hexagram_type"]
        caps = synthesis["direction_caps"]
        if not isinstance(caps, list):
            return "invalid_structure"
        for row in caps:
            claimed = _HEX_CLAIMS.get(row["rule_id"])
            if claimed and claimed != kind:
                return "hexagram_class_conflict"
    return None


def _screen(analysis, sealed_at, window_end):
    """仅作结构覆盖探针，通用方向不能送入审计。"""
    try:
        start, end = common.timestamp(sealed_at), common.timestamp(window_end)
    except ValueError:
        return _skip("invalid_timestamp")
    if end - start != timedelta(hours=168):
        return _skip("wrong_duration")
    try:
        chain = analysis["thinking_chain"]
        use, profile = chain[USE], analysis["profile"]
        if analysis["question"] != QUESTION or use["question_category"] != QUESTION:
            return _skip("wrong_question")
        if (profile["id"] != PROFILE or profile["implemented"] is not True
                or use["question_class"] != "其他" or use["question_context"] != CONTEXT):
            return _skip("unsupported_topic")
        reason = _warning_reason(analysis, chain["step5_synthesis"])
        if reason:
            return _skip(reason)
        trace = analysis["rule_trace"]
        if ("profile_comparison" in analysis
                or not isinstance(trace, list) or not trace or any(r["stage"] == "限制" for r in trace)):
            return _skip("restricted")
        reason = _clock(analysis, start, end)
        if reason:
            return _skip(reason)
        if not _use_bound(analysis, use):
            return _skip("unresolved_use")
        return _direction(chain, analysis["conclusion"], analysis.get("advanced_analysis"))
    except (KeyError, TypeError, AttributeError, ValueError, OverflowError):
        return _skip("invalid_structure")


def extract(analysis: dict, *, sealed_at: str, window_end: str) -> dict:
    """近事化退修正和候选日均不能证明已对人工回复作出 168 小时专项判断。"""
    result = _screen(analysis, sealed_at, window_end)
    if result["status"] == "abstain":
        return result
    return _skip("unbound_horizon")


def research_feature(analysis: dict, *, sealed_at: str, window_end: str) -> dict:
    """仅供独立历史训练的通用方向特征，禁止直接填入事件方向。"""
    result = _screen(analysis, sealed_at, window_end)
    x = {"liuyao_proxy": result["model"]} if result["status"] == "ok" else None
    return {"status": result["status"], "reason": result["reason"], "x": x}


def fixture_analysis() -> tuple[dict, str, str]:
    """合成手动爻 777777 的原生字段投影，省去正文、引文和未用字段。"""
    local, basis = "2026-06-15 12:00", "local_standard_offset"
    lines = [dict(position=i, value=7, earthly_branch=b, six_relation=r)
             for i, (b, r) in enumerate(zip("子寅辰午申戌", ("子孙", "妻财", "父母", "官鬼", "兄弟", "父母")), 1)]
    sel = dict(position=5, name="五爻", earthly_branch="申", element="金", is_moving=False,
               is_empty=False, is_month_break=False, is_at_month=False, reason="", is_at_day=True)
    use = dict(question_category=QUESTION, question_class="其他", question_context=CONTEXT.copy(),
               use_god_category="兄弟", use_god_policy=None, has_use_god_in_hexagram=True,
               has_fu_cang=False, use_god_count=1, selected_use_god=sel, use_god_positions=[sel.copy()])
    window = {"所问时段": {"原词": "七天内", "起": "2026-06-15", "止": "2026-06-22"},
              "候选": ["2026-06-17", "2026-06-21", "2026-06-19"],
              "起": "2026-06-17", "止": "2026-06-21", "跨日": 5}
    result = {
        "question": QUESTION, "method": "manual", "profile": dict(id=PROFILE, implemented=True, source="default"),
        "warnings": [], "rule_trace": [{"stage": s} for s in ("取用", "旺衰", "动变", "应期", "应期", "应期")],
        "calendar_policy": dict(anchor_uncertainty="minute", boundary_certainty="certain"),
        "divination_time": dict(datetime=local, time_basis=basis, notice=[], time_base=dict(
            tz=None, utcoffset_min=480, dst_min=0, standard_offset_min=480,
            instant_utc="2026-06-15 04:00:00", local_standard_datetime=local)),
        "original_hexagram": dict(name="乾", yao_lines=lines),
        "chart_summary": {"时间": local, "时区口径": basis, "用神": "兄弟", "用神爻": 5},
        "thinking_chain": {USE: use, "step3_strength_analysis": dict(use_god_position=5, use_god_branch="申"),
                           "step4_change_analysis": dict(has_moving_lines=False),
                           "step5_synthesis": dict(verdict="吉", present_verdict="吉", rescue_verdict="吉")},
        "conclusion": {"方向": "吉", "verdict": "吉", "应期窗口": window,
                       "judgment": dict(direction="成", confidence="高", cell="成·高", base_cell="成·高",
                                        domain="", overlay="", verdict_now="吉")},
    }
    return result, "2026-06-15T12:00:00+08:00", "2026-06-22T12:00:00+08:00"


def fixture_later() -> tuple[dict, str, str]:
    """另一次合成手动爻 777777 的投影。各日期取自原生分析。"""
    row, _, _ = fixture_analysis()
    dt = row["divination_time"]
    dt["datetime"] = dt["time_base"]["local_standard_datetime"] = row["chart_summary"]["时间"] = "2026-06-27 12:00"
    dt["time_base"]["instant_utc"] = "2026-06-27 04:00:00"
    row["conclusion"]["应期窗口"] = {
        "所问时段": {"原词": "七天内", "起": "2026-06-27", "止": "2026-07-04"},
        "候选": ["2026-06-29", "2026-07-03", "2026-06-30"],
        "起": "2026-06-29", "止": "2026-07-03", "跨日": 5}
    return row, "2026-06-27T12:00:00+08:00", "2026-07-04T12:00:00+08:00"


def selftest():
    analysis, seal, end = fixture_analysis()
    original = deepcopy(analysis)
    for direction, primary, bit in (("成", "吉", 1), ("不成", "凶", 0)):
        row = deepcopy(analysis)
        con = row["conclusion"]
        con["方向"] = con["verdict"] = primary
        con["judgment"].update(direction=direction, cell=direction+"·高", base_cell=direction+"·高",
                               verdict_now=primary)
        row["thinking_chain"]["step5_synthesis"].update(
            verdict=primary, present_verdict=primary, rescue_verdict=primary)
        proxy = research_feature(row, sealed_at=seal, window_end=end)
        common.require(proxy == dict(status="ok", reason="proxy_only", x={"liuyao_proxy": bit})
                       and type(proxy["x"]["liuyao_proxy"]) is int, "通用方向映射错误")
        common.require(extract(row, sealed_at=seal, window_end=end) == _skip("unbound_horizon"),
                       "通用方向被误作限时事件主判")
        row["thinking_chain"]["step5_synthesis"] = {"verdict": primary}
        del row["warnings"]
        common.require(research_feature(row, sealed_at=seal, window_end=end) == proxy,
                       "精简投影省略同源主判或警告键时应保持原映射")
    common.require(extract(analysis, sealed_at="2026-06-15T04:00Z", window_end="2026-06-21T23:00-05:00")
                   == _skip("unbound_horizon"), "等价偏移表示不一致")
    common.require(analysis == original, "输入被改写")
    # 兼容无版本的精简投影；完整盘即使只剩一种识别字段，也不能将丢失的告警视作空列表。
    alert_cases = []
    for marker in _FULL_MARKERS:
        row = dict(analysis, **{marker: {}})
        del row["warnings"]
        alert_cases.append((row, "missing_warnings"))
    recorded = deepcopy(analysis)
    recorded["advanced_analysis"] = {"clash_harmony": {"hexagram_type": "六冲卦"}}
    recorded["thinking_chain"]["step5_synthesis"]["direction_caps"] = [{"rule_id": "liuyao.hex_liuchong"}]
    common.require(research_feature(recorded, sealed_at=seal, window_end=end)["status"] == "ok",
                   "一致的原盘合冲记录被误拒")
    pending = deepcopy(recorded)
    combo = {"details": [], "pending_details": [{"material_issues": []}, {"material_issues": ["子月破"]},
                                                 {"material_issues": ["寅日破"]}]}
    pending["advanced_analysis"]["triple_combo"] = combo
    alert_cases.append((pending, "invalid_structure"))
    sensitivity = dict(issues=["子月破"], without_score=1.97, without_verdict="吉", flip=False)
    consistent = deepcopy(pending)
    consistent["thinking_chain"]["step5_synthesis"]["material_sensitivity"] = sensitivity
    formed = deepcopy(pending)
    formed["advanced_analysis"]["triple_combo"]["details"] = [{"combo_status": "破局", "combo_issues": ["破"]}]
    for sample in (consistent, formed):
        common.require(research_feature(sample, sealed_at=seal, window_end=end)["status"] == "ok",
                       "待用取首条受损记录，已成破局不重复减力")
    for patch, reason in (({"issues": ["寅日破"]}, "invalid_structure"), ({"without_score": False}, "invalid_structure"),
                          ({"without_verdict": None}, "invalid_structure"), ({"without_verdict": "平凶"}, "conflict"),
                          ({"flip": True, "without_verdict": "凶"}, "conflict")):
        row = deepcopy(pending)
        row["thinking_chain"]["step5_synthesis"]["material_sensitivity"] = dict(sensitivity, **patch)
        alert_cases.append((row, reason))
    weather = deepcopy(pending)
    weather["thinking_chain"][USE]["question_class"] = "天气·占雨"
    alert_cases.append((weather, "unsupported_topic"))
    for sample in (analysis, recorded):
        row = deepcopy(sample)
        row["thinking_chain"]["step5_synthesis"]["material_sensitivity"] = {"flip": False}
        common.require(research_feature(row, sealed_at=seal, window_end=end) ==
                       dict(status="ok", reason="proxy_only", x={"liuyao_proxy": 1})
                       and extract(row, sealed_at=seal, window_end=end) == _skip("unbound_horizon"),
                       "未翻转时应保留通用方向但不代答限时事件")
        row["thinking_chain"]["step5_synthesis"]["material_sensitivity"]["flip"] = True
        alert_cases.append((row, "conflict"))
        for value in (None, [], False, {}, {"flip": None}, {"flip": 0}, {"flip": 1}, {"flip": "false"}):
            invalid = deepcopy(sample)
            invalid["thinking_chain"]["step5_synthesis"]["material_sensitivity"] = value
            alert_cases.append((invalid, "invalid_structure"))
    for key in _HEX_CLAIMS:
        row = deepcopy(recorded)
        row["advanced_analysis"]["clash_harmony"]["hexagram_type"] = "无明确合冲"
        row["thinking_chain"]["step5_synthesis"]["direction_caps"][0]["rule_id"] = key
        alert_cases.append((row, "hexagram_class_conflict"))
    for row, reason in alert_cases:
        common.require(extract(row, sealed_at=seal, window_end=end) == _skip(reason)
                       and research_feature(row, sealed_at=seal, window_end=end) ==
                       dict(status="abstain", reason=reason, x=None), "原盘告警、合冲矛盾或分档翻转漏检")
    later, a, b = fixture_later()
    common.require(common.timestamp(a) - common.timestamp(seal) >= timedelta(days=10)
                   and research_feature(later, sealed_at=a, window_end=b)["x"] == {"liuyao_proxy": 1}
                   and extract(later, sealed_at=a, window_end=b) == _skip("unbound_horizon"), "第二时点错误")
    cases = [
        ("question", "这位朋友会在七天内回电话吗？", "wrong_question"),
        ("thinking_chain."+USE+".question_context.focus", "行人归期", "unsupported_topic"),
        ("thinking_chain."+USE+".selected_use_god", None, "unresolved_use"),
        ("thinking_chain."+USE+".use_god_policy", {"kind": "relationship_unclear"}, "unresolved_use"),
        ("thinking_chain."+USE+".use_god_count", 2, "unresolved_use"),
        ("chart_summary.用神爻", True, "unresolved_use"),
        ("original_hexagram.yao_lines", [], "unresolved_use"),
        ("rule_trace", [{"stage": "限制"}], "restricted"),
        ("warnings", [{"code": "HEXAGRAM_CLASS_CONFLICT"}], "hexagram_class_conflict"),
        ("warnings", [{"code": "OTHER"}, {"code": "HEXAGRAM_CLASS_CONFLICT"}], "hexagram_class_conflict"),
        ("warnings", [{"code": "OTHER"}], "restricted"),
        ("warnings", None, "restricted"),
        ("profile_comparison", {}, "restricted"),
        ("divination_time.time_base.instant_utc", "2026-06-15 04:01:00", "clock_mismatch"),
        ("divination_time.time_base.standard_offset_min", 480.0, "ambiguous_clock"),
        ("divination_time.time_base.utcoffset_min", 480.0, "ambiguous_clock"),
        ("divination_time.time_base.dst_min", False, "ambiguous_clock"),
        ("divination_time.time_basis", "assumed_asia_shanghai", "ambiguous_clock"),
        ("conclusion.应期窗口.所问时段.止", "2026-06-21", "unbound_period"),
        ("conclusion.应期窗口.期限限制", {"限制": "ambiguous"}, "unbound_period"),
        ("conclusion.应期窗口.候选", [], "no_timing"),
        ("conclusion.应期窗口.候选", ["2026-06-22"], "ambiguous_timing"),
        ("conclusion.judgment.direction", "滞", "undecided"),
        ("conclusion.judgment.base_cell", "不成·高", "judgment_mismatch"),
        ("conclusion.judgment.verdict_now", "凶", "conflict"),
        ("thinking_chain.step4_change_analysis.rescue_dispute", True, "conflict"),
        ("thinking_chain.step5_synthesis.verdict", "平吉", "unclear_primary"),
        ("thinking_chain.step5_synthesis.present_verdict", "凶", "conflict"),
        ("thinking_chain.step5_synthesis.rescue_verdict", "凶", "conflict"),
        ("thinking_chain.step5_synthesis.rescue_verdict", None, "conflict"),
        ("conclusion.judgment", None, "invalid_structure"),
    ]
    for path, value, reason in cases:
        row = deepcopy(analysis)
        target, keys = row, path.split(".")
        for key in keys[:-1]:
            target = target[key]
        target[keys[-1]] = value
        common.require(extract(row, sealed_at=seal, window_end=end) == _skip(reason), path)
        common.require(research_feature(row, sealed_at=seal, window_end=end) ==
                       dict(status="abstain", reason=reason, x=None), path)
    bad_branches = (["申"], "申申", "1")
    for branch in bad_branches:
        row = deepcopy(analysis)
        chain = row["thinking_chain"]
        use = chain[USE]
        for item in (use["selected_use_god"], use["use_god_positions"][0],
                     row["original_hexagram"]["yao_lines"][4]):
            item["earthly_branch"] = branch
        chain["step3_strength_analysis"]["use_god_branch"] = branch
        common.require(research_feature(row, sealed_at=seal, window_end=end) ==
                       dict(status="abstain", reason="unresolved_use", x=None), "同值错型爻支穿透筛查")
    for stop, reason in (("2026-06-22T12:00", "invalid_timestamp"),
                         ("2026-06-22T11:59:59+08:00", "wrong_duration"),
                         ("2026-06-22T12:00:01+08:00", "wrong_duration")):
        common.require(extract(analysis, sealed_at=seal, window_end=stop) == _skip(reason), stop)
    return dict(selftest="ok", synthetic=True, proxy_directions=2, event_directions=0,
                rejected_negative=len(cases)+len(bad_branches)+len(alert_cases)+3)


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--selftest", action="store_true", help="只用内存合成记录自检")
    mode.add_argument("--input", help="显式指定单份六爻 analyze JSON")
    parser.add_argument("--sealed-at", help="带时区的 ISO 封存时刻")
    parser.add_argument("--window-end", help="带时区的 ISO 截止时刻")
    parser.add_argument("--json", action="store_true", help="输出紧凑 JSON")
    args = parser.parse_args()
    try:
        if args.selftest:
            if args.sealed_at is not None or args.window_end is not None:
                parser.error("自检不接受外部时间")
            result = selftest()
        else:
            if not args.sealed_at or not args.window_end:
                parser.error("--input 需要 --sealed-at 和 --window-end")
            result = extract(common.read_study(args.input, background=True),
                             sealed_at=args.sealed_at, window_end=args.window_end)
        common.print_report(result, args.json)
    except (ValueError, OSError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    main()
