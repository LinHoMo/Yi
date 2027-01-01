# -*- coding: utf-8 -*-
"""六爻纳甲·推演（analyze 段）—— 结构推演 + 定性结论，不含成段正文（CONTRACT §一）。

读 chart 段输出的排盘 JSON，跑既有 `thinking_chain.run_thinking_chain`
与 `advice_framework.generate_advice`，输出带 conclusion 的 analyze JSON：
供 narrate/render 消费——本段是唯一产出 `conclusion` 的地方（CONTRACT §四）。

993 批起可在原盘上独立运行两种口径，输出逐步差异及实际触发的规则。

797 批起顶层含 `profile` 口径元数据块（id/source/implemented/decisions）；`--profile`
未登记或登记未实现一律 rc=2 拒绝，不回落默认、不混用。
第八百零八批起顶层另含 `warnings`（结构化告警数组，无告警给 `[]`）、`rule_set_version`
（规则集内容哈希版本）、`lineage`（engine_revision／rule_set_version／sources_revision 三元组）；
既有键名/类型/语义不变。
"""
from __future__ import annotations

import argparse
from copy import deepcopy
import json
import sys
# 第八十六批：本文件是门面入口，实测在 cp936（GBK）控制台上 `print(text)` 因正文里的
# 「•」直接 UnicodeEncodeError 崩溃——修法是重定向 stdout 编码，不是删字符。
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from thinking_chain import DEFAULT_PROFILE, YIMAO_PROFILE, run_thinking_chain  # noqa: E402
from chain_verdicts import verdict_polarity  # noqa: E402
from chain_tables import substantive_question  # noqa: E402
from rule_trace import build_trace, compare_readings, reviewed_conditions  # noqa: E402
from bing_yao_shensha import evaluate_bing_yao, attach_shensha  # noqa: E402
from lineage import build_lineage, make_warning  # noqa: E402

_DISC = Path(__file__).resolve().parent.parent
_SCHOOLS_PATH = _DISC / "data" / "rules" / "schools.json"


class ProfileSelectionError(Exception):
    """口径 profile 选择失败：未登记 id／登记未实现被显式选用／注册面不一致。

    CLI 一律 rc=2：不回落默认口径、不与默认口径混用、不产出 analyze JSON。
    """


def _load_schools_registry() -> dict:
    try:
        return json.loads(_SCHOOLS_PATH.read_text(encoding="utf-8"))
    except OSError as exc:
        raise ProfileSelectionError(
            f"口径注册表读取失败：data/rules/schools.json：{exc}") from exc
    except json.JSONDecodeError as exc:
        raise ProfileSelectionError(
            f"口径注册表解析失败：data/rules/schools.json：{exc}") from exc


def resolve_profile(explicit_id: str | None = None) -> dict:
    """解析口径 profile，返回 analyze 顶层 `profile` 块（与八字科同口径）。

    - 未传 `explicit_id`：取注册面 `default_profile`（唯一且 implemented），`source` 记 **default**；
    - 显式传入：id 必须在注册面内；`status=registered`（未实现）一律拒绝，rc=2，
      不静默回落默认、不混用；
    - 注册面缺失／默认不唯一／`default_profile` 与 `is_default` 不符：fail-loud，rc=2。
    """
    schools = _load_schools_registry()
    profiles = schools.get("profiles")
    if not isinstance(profiles, list) or not profiles:
        raise ProfileSelectionError("口径注册表缺失 profiles 条目：data/rules/schools.json")
    by_id: dict[str, dict] = {}
    for prof in profiles:
        pid = prof.get("id")
        if not isinstance(pid, str) or not pid or pid in by_id:
            raise ProfileSelectionError(f"口径注册表 id 缺失或重复：{pid!r}")
        by_id[pid] = prof
    default_field = schools.get("default_profile")
    defaults = [p for p in profiles if p.get("is_default")]
    if len(defaults) != 1:
        raise ProfileSelectionError(
            f"默认口径不唯一：is_default=true 共 {len(defaults)} 条（注册面须恰一条）")
    default_pid = defaults[0].get("id")
    if (not isinstance(default_field, str) or default_field not in by_id
            or default_field != default_pid):
        raise ProfileSelectionError(
            "注册面不一致：default_profile 字段与 is_default 条目不符（须唯一且互相指向）")

    if explicit_id is None:
        selected = defaults[0]
        source = "default"
    else:
        if explicit_id not in by_id:
            raise ProfileSelectionError(
                f"未登记口径：{explicit_id!r}；可选 id：" + "、".join(sorted(by_id)))
        selected = by_id[explicit_id]
        source = "explicit"

    implemented = selected.get("status") == "implemented"
    if selected["id"] not in (DEFAULT_PROFILE, YIMAO_PROFILE) and implemented:
        raise ProfileSelectionError(f"口径缺少推演实现：{selected['id']}")
    if source == "explicit" and not implemented:
        ev_lines = []
        for ev in selected.get("evidence") or []:
            book = ev.get("book") or ""
            ref = ev.get("ref") or ""
            ev_lines.append(f"{book} {ref}")
        raise ProfileSelectionError(
            f"该口径尚未实现，不能选用：{explicit_id}（status=registered，未实现）。"
            + ("书证：" + "；".join(ev_lines) if ev_lines else "")
            + "。不得回落默认口径，亦不得与默认口径混用。")

    decisions = [d.get("divergence") for d in (selected.get("decisions") or [])
                 if isinstance(d, dict) and d.get("divergence")]
    return {"id": selected["id"], "source": source,
            "implemented": implemented, "decisions": decisions}


def _conclusion_from(chain: dict, result: dict) -> dict:
    """从思维链 step5 装配 conclusion（与 synthesize.normalize_liuyao 对齐）。"""
    step5 = chain.get("step5_synthesis") or {}
    verdict = step5.get("verdict") or ""

    # 应期：dates[].date 为主，speed 为节奏；不取嵌套 dict 原样（保持结论可读）
    yingqi_dates = step5.get("yingqi_dates") or {}
    yingqi_list: list[str] = []
    yingqi_items: list[dict] = []
    if isinstance(yingqi_dates, dict):
        dates = yingqi_dates.get("dates") or []
        if isinstance(dates, list):
            for d in dates:
                if not isinstance(d, dict):
                    continue
                date = d.get("date")
                rule = d.get("rule")
                yingqi_list.append(date if not rule else f"{date}（{rule}）")
                if date:
                    yingqi_items.append({"date": date, "rule": rule or ""})
        speed = yingqi_dates.get("speed")
        if speed and str(speed).strip():
            yingqi_list.append(str(speed))

    # 应期窗口：保留期内前三条。原始近次日期在 step5，日支复现另作显式标记。
    # 不引入新事实、不改任何既有键；断言窗化的结构底座（181 批读数：支池 top-3 对
    # 书载应支覆盖 52.3%/47.6%，top-1 仅 27.3%/33.3%——信息在窗不在点）。
    # 本键是事实容器：无概率、无吉凶、无「必应」措辞（AGENTS.md §一.3 在结构层的落点）。
    from timing import later_branch_dates, ranked_periods, requested_unit, requested_window
    context = (chain.get("step2_use_god_identification") or {}).get("question_context") or {}
    instant = (result.get("divination_time") or {}).get("datetime")
    unit = requested_unit(result.get("question")) if context.get("ask") == "时间" else ""
    limit = None
    if context.get("ask") != "地点":
        limit = requested_window(result.get("question"), instant, chart=result,
                                 time_question=context.get("ask") == "时间")
    rejected = limit if limit and limit.get("限制") else None
    projected = []
    if rejected:
        limit, unit = None, ""
        yingqi_list, yingqi_items = [], []
    elif unit:
        # 问具体年月只投影相应阶梯。日池仍在思维链内，不能拿来填补缺失的月年依据。
        periods = ranked_periods(step5.get("timing") or {}, unit, result.get("divination_time") or {}, limit)
        yingqi_list = [f"{row['token']}（{row['period']}）" for row in periods]
        yingqi_items = []
    elif limit and yingqi_items and not any(limit["起"] <= it["date"] <= limit["止"] for it in yingqi_items):
        projected = later_branch_dates(yingqi_dates["dates"], limit, instant,
                                       time_question=context.get("ask") == "时间")
        if projected:
            yingqi_items = projected
    win_dates: list[str] = []
    _seen_d = set()
    for _it in yingqi_items:
        _d = _it.get("date")
        if limit and _d and not limit["起"] <= _d <= limit["止"]:
            continue
        if _d and _d not in _seen_d:
            win_dates.append(_d)
            _seen_d.add(_d)
        if len(win_dates) >= 3:
            break
    _span = 0
    if win_dates:
        try:
            from datetime import date as _date
            _ds = sorted(_date.fromisoformat(x) for x in win_dates)
            _span = (_ds[-1] - _ds[0]).days + 1
        except ValueError:
            _span = 0
    window = {"候选": win_dates,
              "起": min(win_dates) if win_dates else "",
              "止": max(win_dates) if win_dates else "",
              "跨日": _span}
    if limit:
        window["所问时段"] = limit
        if not unit:
            # 明细保留推演依据（如出旬、出空后的先后），对外摘要只列期内日。
            yingqi_list = [f"{it['date']}（{it['rule']}）" if it["rule"] else it["date"]
                           for it in yingqi_items if it["date"] in win_dates]
    if projected:
        window["日支复现"] = True
    # 月级参考只在没有匹配日，且期限覆盖自然月时作补充，不反推具体日。
    if rejected:
        window["期限限制"] = rejected
    elif unit:
        window.update(所问单位=unit, 分级候选=periods)
    elif not win_dates and isinstance(yingqi_dates, dict):
        from calendar import monthrange
        months = []
        for month in yingqi_dates.get("peak_months") or []:
            last = monthrange(*map(int, month.split("-")))[1]
            if not limit or (limit["起"] <= month + "-01" and month + f"-{last}" <= limit["止"]):
                months.append(month)
        if months:
            window["候选月"] = months

    return {
        "方向": verdict,
        "verdict": verdict,
        "说明": step5.get("verdict_description") or "",
        "最终得分": step5.get("final_score"),
        "信号强度": step5.get("signal_strength", step5.get("confidence")),
        "应期": yingqi_list,
        # 结构化日历依据（date+rule），有期限时反馈与报告均以「应期窗口」为准。
        "应期明细": yingqi_items,
        "应期窗口": window,
        "病药": (result.get("bing_yao") or {}),
        "星煞": (result.get("shensha_panel") or {}),
        "所本": "六爻纳甲·思维链五步（用神·旺衰·动变·月日）+ 病药/星煞结构化",
    }


def _chart_summary(result: dict, chain: dict) -> dict:
    """盘面摘要：卦名/时刻/动爻/用神/旺衰——供 MCP 层与报告层取用。"""
    dt = result.get("divination_time") or {}
    oh = result.get("original_hexagram") or {}
    ch = result.get("changed_hexagram") or {}
    step5 = chain.get("step5_synthesis") or {}
    step2 = chain.get("step2_use_god_identification") or {}
    sel = step2.get("selected_use_god") or {}
    moving = [y for y in (oh.get("yao_lines") or []) if y.get("is_moving")]
    return {
        "卦名": oh.get("name"),
        "变卦": ch.get("name"),
        "时间": dt.get("datetime"),
        "时区口径": dt.get("time_basis"),
        "年柱": dt.get("year_stem_branch"),
        "月柱": dt.get("month_stem_branch"),
        "日柱": dt.get("day_stem_branch"),
        "时柱": dt.get("hour_stem_branch"),
        "旬空": result.get("empty_branches") or [],
        "动爻": [y.get("position") for y in moving],
        "用神": sel.get("category") or step2.get("use_god_category"),
        "用神爻": sel.get("position"),
        "旺衰": step5.get("strength_level"),
    }


def _judgment_block_with_warn(chain: dict, result: dict) -> tuple[dict, str | None]:
    """判定块：九格判定的结构化产出（第三百二十批）。

    失败不静默：判定器导入不了或内部出错，就**不产出该键**并在日志里说明，
    绝不塞一个看起来像结论的空块。第八百零八批起失败同时返回告警码，由 analyze
    装配进顶层 `warnings`。返回 ``(块, 告警码或 None)``。
    """
    try:
        from judge import judge_with_overlay
    except Exception:  # pragma: no cover - 导入失败路径
        import logging
        logging.getLogger(__name__).warning(
            "judge 导入失败：判定块跳过（verdict 不受影响）。排查 sys.path 是否含 scripts/。",
            exc_info=True)
        return {}, "JUDGMENT_BLOCK_SKIPPED"
    try:
        j = judge_with_overlay({
            "thinking_chain": chain,
            "question": result.get("question"),
            "original_hexagram": result.get("original_hexagram"),
            "changed_hexagram": result.get("changed_hexagram"),
        })
    except Exception:  # pragma: no cover - 运行失败路径
        import logging
        logging.getLogger(__name__).warning("判定块生成失败：跳过（verdict 不受影响）。", exc_info=True)
        return {}, "JUDGMENT_BLOCK_SKIPPED"
    ov = j.get("overlay") or {}
    return {
        "direction": j.get("direction"),
        "confidence": j.get("confidence"),
        "cell": j.get("cell"),
        "base_cell": j.get("base_cell"),
        "why": j.get("why"),
        "cites": j.get("cites") or [],
        "support": j.get("support") or [],
        "dissent": j.get("dissent") or [],
        "domain": j.get("domain") or "",
        "overlay": ov.get("id") or "",
        "verdict_now": (chain.get("step5_synthesis") or {}).get("verdict") or "",
    }, None


def _judgment_block(chain: dict, result: dict) -> dict:
    """旧签名兼容：只返回判定块（不带告警码）；金标准等既有调用方按此取块。"""
    block, _warn = _judgment_block_with_warn(chain, result)
    return block


def _reviewable(reading: dict) -> bool:
    use = reading["thinking_chain"]["step2_use_god_identification"]
    ctx = use.get("question_context") or {}
    win = reading["conclusion"]["应期窗口"]
    return bool(use.get("selected_use_god") and not use.get("use_god_policy")
                and ctx.get("advice") not in ("疾病", "寻人", "胎产", "天气")
                and ctx.get("ask") != "地点" and not win.get("期限限制")
                and not any(row["stage"] == "限制" for row in reading["rule_trace"])
                and reviewed_conditions(reading))


def _material_difference(primary: dict, other: dict) -> bool:
    """同盘已取用后才比较。等级、称谓或候选日期不同，不能独自触发复核提示。"""
    if not _reviewable(other):
        return False
    if other["thinking_chain"]["step4_change_analysis"].get("rescue_dispute"):
        return True

    a, b = (verdict_polarity(reading["conclusion"]["方向"]) for reading in (primary, other))
    if not a or not b:
        return False
    if a != b:
        return True
    # 取用不同，仅在直接影响时间问题能否给日期时提示，不以名次不同为冲突。
    ctx = primary["thinking_chain"]["step2_use_god_identification"]["question_context"]
    key = ("用神", "用神爻")
    windows = [r["conclusion"]["应期窗口"] for r in (primary, other)]
    return (ctx.get("ask") == "时间" and not windows[0].get("所问单位")
            and any(primary["chart_summary"][k] != other["chart_summary"][k] for k in key)
            and bool(windows[0]["候选"]) != bool(windows[1]["候选"]))


def analyze(chart_json: dict, judgment_enabled: bool = True,
            profile_id: str | None = None, compare_profile_id: str | None = None, *,
            auto_review: bool = False) -> dict:
    """chart JSON → analyze JSON（含 thinking_chain + conclusion）。

    `judgment_enabled`（第三百二十批）：是否在 `conclusion` 里附上**判定块**
    （方向 × 置信的九格判定，与 `verdict` 并列对照）。
    默认开＝产物里有；关＝**该键整个不出现**（不是空块），契约面随之少一维。
    接线期 `verdict` 仍由现行引擎产出——两者并列，是为了能逐例对拍，
    不是因为判定器已经取代判词（`judgment_table.json.implementation.verdict` 在册）。

    `profile_id`（第七百九十七批）：显式口径 id；缺省取注册面默认口径。
    未登记／登记未实现／注册面不一致由 `resolve_profile` 抛 `ProfileSelectionError`（CLI rc=2）。
    """
    profile_block = resolve_profile(profile_id)
    second = resolve_profile(compare_profile_id) if compare_profile_id is not None else None
    if second and second["id"] == profile_block["id"]:
        raise ProfileSelectionError("同盘对照须指定两套不同口径")
    primary = _analyze_one(chart_json, judgment_enabled, profile_block)
    if second:
        other = _analyze_one(chart_json, judgment_enabled, second)
        primary["profile_comparison"] = compare_readings(primary, other)
    elif auto_review and profile_id is None and profile_block["id"] == DEFAULT_PROFILE and _reviewable(primary):
        other = _analyze_one(chart_json, judgment_enabled, resolve_profile(YIMAO_PROFILE))
        if _material_difference(primary, other):
            primary["profile_comparison"] = {**compare_readings(primary, other), "auto_review": True}
    return primary


def _analyze_one(chart_json: dict, judgment_enabled: bool, profile_block: dict) -> dict:
    # 第八百零八批：版本血缘 + 结构化告警；只增键，不改既有键面。
    lineage_block, warnings = build_lineage()
    if not profile_block["implemented"] and profile_block["source"] == "default":
        warnings.append(make_warning(
            "PROFILE_REGISTERED_NOT_IMPLEMENTED",
            evidence="profile.id=%s" % profile_block["id"]))
    result = deepcopy(chart_json)
    # 原问保留在外层，完整推演、应期与两套口径使用同一题意。
    originals = {k: result[k] for k in ("question", "question_category", "question_text")
                 if isinstance(result.get(k), str)}
    result.update({k: substantive_question(v) for k, v in originals.items()})
    is_default_engine = profile_block["id"] == DEFAULT_PROFILE
    # 交节口径告警：day 口径无古籍明文；歧义时两候选并列、不静默取一边。
    _policy = result.get("calendar_policy") or {}
    if _policy.get("boundary") == "day":
        warnings.append(make_warning(
            "boundary_day_no_source", evidence="calendar_policy.boundary=day"))
    if _policy.get("boundary_certainty") == "ambiguous":
        warnings.append(make_warning(
            "JIEQI_MONTH_AMBIGUOUS", evidence="calendar_policy.boundary_ambiguities"))
    # C1：DST 回拨属跨时区口径告警，提升到顶层 warnings；默认 assumed_tz_cn 只留
    # divination_time.notice 标记，不逐盘进顶层告警（默认路径 warnings 仍为 []）。
    _dt = result.get("divination_time") or {}
    if "dst_normalized" in (_dt.get("notice") or []):
        warnings.append(make_warning(
            "dst_normalized", evidence="divination_time.time_base.dst_min"))
    if "dst_wall_ambiguous" in (_dt.get("notice") or []):
        warnings.append(make_warning(
            "dst_wall_ambiguous", evidence="divination_time.time_base.dst_fold"))
    chain_full = run_thinking_chain(result, profile_id=profile_block["id"])
    chain = chain_full.get("thinking_chain", chain_full)

    # 第三百五十批：chart 段不再产 `trigram_interpretation`（CONTRACT §六-1）；
    # 由 analyze 段补出。362 批：category 不再恒 `general`——改由 step2 的
    # `question_class` 推导（映射表 data/rules/xiang_layer.json），故装配点
    # 必须移到 chain 之后。graceful degradation 照旧：失败记 None，不阻塞推演。
    _cat = "general"
    try:
        from xiang import resolve_xiang_category
        _step2 = chain.get("step2_use_god_identification") or {}
        _cat = resolve_xiang_category(
            _step2.get("question_class", ""), result.get("question", ""),
            context=_step2.get("question_context"))
        from trigram_symbolism import build_trigram_interpretation
        result["trigram_interpretation"] = build_trigram_interpretation(
            result, category=_cat)
    except Exception:
        result["trigram_interpretation"] = None
        warnings.append(make_warning(
            "TRIGRAM_INTERPRETATION_SKIPPED", evidence="trigram_interpretation"))
    # 362 批：象层——把卦爻辞/互体/六神象义/类象/方位收成一处带出处的块。
    # 纪律（CONTRACT §五-bis）：象层不进评分、不参与 verdict；失败即整块不产。
    try:
        from xiang import build_xiang
        _xiang = build_xiang(result, chain, category=_cat)
        if _xiang:
            result["xiang"] = _xiang
    except Exception as exc:  # pragma: no cover - 象层失败不得拖垮推演
        import logging
        logging.getLogger(__name__).warning(
            "象层装配失败：跳过（推演与 verdict 不受影响）：%s", exc, exc_info=True)
        warnings.append(make_warning("XIANG_LAYER_SKIPPED", evidence="xiang"))

    step2 = chain.get("step2_use_god_identification") or {}
    step3 = chain.get("step3_strength_analysis") or {}
    if not step3:
        # 兼容键名差异
        for k, v in chain.items():
            if isinstance(v, dict) and "strength_level" in v:
                step3 = v
                break
    if is_default_engine:
        result["bing_yao"] = evaluate_bing_yao(step2, step3, chain.get("step5_synthesis") or {})
        result["shensha_panel"] = attach_shensha(result, step3)
        _warn_hexagram_class(result, warnings, step2.get("question_class"))
    # 354 批：`section_advice` 从 analyze 迁呈现层（render/output 用
    # advice_framework.ensure_section_advice 补出）；analyze 不再产这段成句。

    conclusion = _conclusion_from(chain, result)
    if not is_default_engine:
        conclusion["所本"] = "《易冒》专题研究口径，日月、动变、空破与刻期分层判读"
    elif judgment_enabled:
        jb, jb_warn = _judgment_block_with_warn(chain, result)
        if jb_warn:
            warnings.append(make_warning(jb_warn, evidence="conclusion.judgment"))
        if jb:
            conclusion["judgment"] = jb
    return {
        **result,
        **originals,
        "thinking_chain": chain,
        "chart_summary": _chart_summary(result, chain),
        "conclusion": conclusion,
        "profile": profile_block,
        "rule_trace": build_trace(chain, conclusion, profile_block["id"]),
        "warnings": warnings,
        "rule_set_version": lineage_block["rule_set_version"],
        "lineage": lineage_block,
    }


class _OnceAction(argparse.Action):
    """单值旗标只接受一次：重复给出即报错 rc=2（parser.error），不再静默取后者。"""

    def __call__(self, parser, namespace, values, option_string=None):
        seen = getattr(parser, "_once_seen", None)
        if seen is None:
            seen = set()
            parser._once_seen = seen
        if self.dest in seen:
            parser.error(f"参数 {option_string or self.dest} 重复指定：该参数只能给出一次")
        seen.add(self.dest)
        setattr(namespace, self.dest, values)


def _fail(msg: str) -> int:
    print(f"× {msg}", file=sys.stderr)
    return 2


def main() -> int:
    ap = argparse.ArgumentParser(description="六爻纳甲推演（analyze 段）")
    ap.add_argument("chart_json", nargs="?", help="chart 段输出的 JSON 文件（缺省跑演示）")
    ap.add_argument("-o", "--out", type=Path, action=_OnceAction,
                    help="写出 analyze JSON（缺省打印 stdout）")
    ap.add_argument("--no-judgment", action="store_true",
                    help="不产出结论里的判定块（conclusion.judgment 整个不出现）")
    ap.add_argument("--profile", metavar="<profile_id>", action=_OnceAction,
                    help="流派口径 id（注册面 data/rules/schools.json）；缺省取默认口径；"
                         "未登记或登记未实现的口径拒绝选用（rc=2，不回落默认）")
    ap.add_argument("--compare-profile", metavar="<profile_id>", action=_OnceAction,
                    help="在同一原盘独立运行第二套口径，对照取用、旺衰、动变与结论")
    ap.add_argument("--auto-review", action="store_true",
                    help="未指定口径时对同盘复核，只提示有据的关键分歧")
    args = ap.parse_args()

    if args.chart_json:
        try:
            chart_data = json.loads(Path(args.chart_json).read_text(encoding="utf-8"))
        except FileNotFoundError:
            return _fail(f"输入文件不存在或读不到：{args.chart_json}；请先跑 chart 段产出该文件，或核对路径")
        except json.JSONDecodeError as exc:
            return _fail(f"输入 JSON 解析失败：{args.chart_json}（{exc.msg}，行 {exc.lineno}）；"
                         "该文件可能不是 chart 段产物")
        except OSError as exc:
            return _fail(f"读取输入失败：{args.chart_json}：{exc.strerror or exc}；请核对文件权限与路径")
    else:
        from chart import chart as _chart
        chart_data = _chart("coin", "占当前所问之事", seed=42)

    try:
        out = analyze(chart_data, judgment_enabled=not args.no_judgment,
                      profile_id=args.profile, compare_profile_id=args.compare_profile,
                      auto_review=args.auto_review)
    except ProfileSelectionError as exc:
        print(f"× 口径选择失败：{exc}", file=sys.stderr)
        return 2
    text = json.dumps(out, ensure_ascii=False, indent=2, default=str)
    try:
        if args.out:
            args.out.parent.mkdir(parents=True, exist_ok=True)
            args.out.write_text(text, encoding="utf-8")
        else:
            print(text)
    except OSError as exc:
        return _fail(f"写出失败：{args.out}：{exc.strerror or exc}；目标目录只读或不可写时，请改用 -o 指定可写路径")
    return 0


def _warn_hexagram_class(result: dict, warnings: list[dict], question_class: str | None) -> None:
    """核对本卦调分及婚姻题六冲变合的名单依据，不以单对合冲判整卦。"""
    from chain_tables import HEXAGRAM_LIUHE, HEXAGRAM_LIUCHONG
    from yishu_core.symbols import (
        HEXAGRAM_KIND_LIUHE, HEXAGRAM_KIND_LIUCHONG, HEXAGRAM_KIND_UNKNOWN,
        hexagram_he_chong_kind,
    )

    classes = {HEXAGRAM_KIND_LIUHE: HEXAGRAM_LIUHE, HEXAGRAM_KIND_LIUCHONG: HEXAGRAM_LIUCHONG}
    messages, evidence = [], []

    def check(key: str, label: str, name: str | None, actual: str | None, source: str) -> None:
        if not name or not actual or actual == HEXAGRAM_KIND_UNKNOWN:
            return
        listed = [kind for kind, names in classes.items() if name in names]
        if listed == ([actual] if actual in classes else []):
            return
        registered = "、".join(listed) or "未列合冲"
        messages.append(f"{label}{name}，推演名单为{registered}，对应爻支为{actual}。")
        evidence.append(f"{key}.name={name}，chain_tables={registered}，{source}={actual}")

    original = (result.get("original_hexagram") or {}).get("name")
    harmony = (result.get("advanced_analysis") or {}).get("clash_harmony") or {}
    check("original_hexagram", "本卦", original, harmony.get("hexagram_type"),
          "advanced_analysis.clash_harmony.hexagram_type")
    # T29 只查婚姻、本卦在六冲表、变卦在六合表。漏列也会改变规则是否命中，
    # 不能只查已触发的方向规则。变卦仅在六冲表有异时，不影响此判据。
    changed = (result.get("changed_hexagram") or {}).get("name")
    if question_class == "婚姻" and original in HEXAGRAM_LIUCHONG and changed:
        kind = hexagram_he_chong_kind(changed)
        if (changed in HEXAGRAM_LIUHE) != (kind == HEXAGRAM_KIND_LIUHE):
            check("changed_hexagram", "变卦", changed, kind, "hexagram_he_chong_kind")
    if messages:
        warnings.append(make_warning(
            "HEXAGRAM_CLASS_CONFLICT",
            message="卦体合冲依据冲突，暂不据此断成败。" + "".join(messages),
            evidence="；".join(evidence)))


if __name__ == "__main__":
    sys.exit(main())
