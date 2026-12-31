# -*- coding: utf-8 -*-
"""命·因子推演（analyze 段）—— 机械格局/强弱/大运，不写命运断语。

输出契约（字面以 CONTRACT.md 为准；八字侧 layer_contract.json 第三百一十一批补）：
  {question, pillars, factors, shensha,
   conclusion: {方向: "", verdicts: [机械标签], 说明, 所本,
                strength, pattern, useful_gods, dayun},
   chart_summary}
  638 批：`ming_shen_gong` 不再出现在本段输出（它是 chart 层字段，本段只在建 chart_summary 的
  命宫/身宫时读它两次）；797 批起顶层含 `profile` 口径元数据块（id/source/implemented/decisions），
  第八百零八批起顶层另含 `warnings`（结构化告警数组，无告警给 `[]`）、`rule_set_version`
  （规则集内容哈希版本）、`lineage`（engine_revision／rule_set_version／sources_revision 三元组），
  顶层键面 32 键；既有键名/类型/语义不变。
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

CORE = Path(__file__).resolve().parents[1] / "core"
for _p in (str(CORE), str(Path(__file__).resolve().parent)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

_DATA = Path(__file__).resolve().parent.parent / "data"
_SCHOOLS_PATH = _DATA / "rules" / "schools.json"
_STATUS_TPL = json.loads(
    (_DATA / "narrative_templates.json").read_text(encoding="utf-8")
)["input_status"]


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
    """解析口径 profile，返回 analyze 顶层 `profile` 块。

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
        if isinstance(pid, str):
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
    if not implemented:
        ev_lines = []
        for ev in selected.get("evidence") or []:
            book = ev.get("book") or ""
            ref = ev.get("ref") or ""
            anchor = ev.get("anchor") or ""
            ev_lines.append(f"{book} {ref}（锚点：{anchor}）")
        raise ProfileSelectionError(
            f"该口径尚未实现，不能选用：{explicit_id}（status=registered，未实现）。"
            + ("书证：" + "；".join(ev_lines) if ev_lines else "")
            + "。不得回落默认口径，亦不得与默认口径混用。")

    if selected["id"] not in {"bazi.profile.engine_default", qianli.PROFILE}:
        raise ProfileSelectionError(f"该口径没有实现分支：{selected['id']}")
    decisions = [d.get("divergence") for d in (selected.get("decisions") or [])
                 if isinstance(d, dict) and d.get("divergence")]
    block = {"id": selected["id"], "source": source, "implemented": implemented, "decisions": decisions}
    if selected.get("maturity"):
        block["maturity"] = selected["maturity"]
    return block

from yishu_core.runtime import force_utf8_stdio  # noqa: E402
from yishu_core.relations import LIUQIN_TO_SHISHEN  # noqa: E402  单源：官鬼=夫星、子孙=子星
from yishu_core.ming_tables import nayin_xiangge_matched  # noqa: E402  纳音取象物性标签旁证
from yishu_core.conflict_resolution import resolve_tiaohou_vs_fuyi  # noqa: E402  调候与扶抑冲突仲裁层
from bazi_factors import (  # noqa: E402
    strength_and_pattern,
    dayun_table,
    liunian_table,
    dayun_liunian_interactions,
    dayun_ming_yindong,
    liunian_ming_yindong,
    judge_dayun_cheng_bai,
    san_hui_present,
    pillar_relations,
    tai_yuan,
    liuyue_table,
    xiao_yun_table,
    tian_ke_di_chong,
    ten_god_combos,
    tong_guan,
    bing_yao,
)
from bazi_factors import qianli, rule_trace  # noqa: E402
from bazi_factors.dayun import calendar_segments  # noqa: E402
from input_normalize import (  # noqa: E402
    PRECISION_UNKNOWN,
    default_status,
    requested_year,
    question_calendar,
)
from lineage import build_lineage, make_warning  # noqa: E402


def _analyze_unknown(chart_json: dict, status: dict, profile_block: dict,
                     lineage_block: dict, warnings: list[dict]) -> dict:
    """时辰未知缩限路径：不跑强弱/格局/大运，依赖时柱的产物一律显式不可用。

    结构口径冻结（规格 §2.5）：``conclusion.strength = {"available": false,
    "reason": "hour_unknown"}``；summary 时柱/命宫/身宫/强弱/格局/喜用为 null 或
    “未知”；不得补造强弱、喜用、命身宫、大运。
    """
    result = dict(chart_json)
    result.pop("ming_shen_gong", None)
    pillars = result.get("pillars") or {}
    day = pillars.get("day") or {}

    # 投影源（只读投影锁）：强弱/格局在 unknown 路径一律不可用，结论仍由本地 sp 投影，
    # 不做独立赋值；conclusion.strength 保持规格冻结的 available/reason 两键口径。
    sp = {"available": False, "reason": "hour_unknown", "strength": None}
    sp["pattern"] = None
    summary = {
        "四柱": {k: (v or {}).get("ganzhi") for k, v in pillars.items()},
        "日主": day.get("stem"),
        "命宫": None,
        "身宫": None,
        "强弱": sp.get("strength"),
        "格局": sp.get("pattern"),
        "喜用": "未知",
        "空亡": result.get("xunkong") or [],
        "胎元": None,
    }
    conclusion = {
        "方向": "",
        "verdicts": [],
        "说明": _STATUS_TPL["unavailable"]["conclusion_note"],
        "所本": "时辰未知，未作强弱/格局/喜用/命身宫推演（阶段 B 缩限路径）",
        "应期": [],
        "timing": [],
        "strength": {"available": False, "reason": "hour_unknown"},
        "strength_score": None,
        "pattern_cheng_bai": "",
        "pattern_cheng_bai_basis": "",
        "useful_gods": [],
        "taboo_gods": [],
        "dayun": [],
        "liunian": [],
        "dayun_liunian": [],
        "san_hui": [],
        "pillar_relations": [],
        "tai_yuan": None,
        "ten_god_combos": [],
        "tian_ke_di_chong": [],
        "tong_guan": [],
        "bing_yao": "",
        "bing_yao_has_medicine": False,
        "female_fu_zi": None,
        "tiaohou_fuyi_conflict": None,
        "nayin_xiangge": None,
    }
    # 只读投影（同 minute 路径口径）：pattern 取本地 sp，不独立赋值。
    conclusion["pattern"] = sp.get("pattern")
    # 时辰未知与交节边界歧义叠加：边界候选仍须显式透出，不在两候选间静默取一边
    # （规格 §C；unknown 路径先于边界分支返回，故在此折叠一次）。
    policy = result.get("calendar_policy") or {}
    unknown_amb = policy.get("boundary_ambiguities") or []
    if unknown_amb:
        conclusion["undetermined_reason"] = [
            "时辰未知，时柱及依赖时柱的产物不可用（hour_unknown）",
            *[a.get("reason", "") for a in unknown_amb],
        ]
        conclusion["candidates"] = [
            {"kind": a.get("kind"), "fields": a.get("fields"), "term": a.get("term"),
             "instant": a.get("instant"), "precision": a.get("precision"),
             "window": a.get("window"), "candidates": a.get("candidates")}
            for a in unknown_amb
        ]
        conclusion["所本"] = ("时辰未知（hour_unknown）；且出生时刻与交节瞬间落在同一不确定窗口，"
                              "年/月柱存在两候选，未在两候选间静默取一边（规格 §C）")
        status["boundary_fields"] = sorted({
            f for a in unknown_amb for f in (a.get("fields") or [])})
    status["unavailable_outputs"] = [
        "hour_pillar", "strength", "pattern", "useful_gods", "taboo_gods",
        "ming_shen_gong", "shen_gong", "dayun", "liunian", "tai_yuan",
    ]
    return {
        **result,
        "chart_summary": summary,
        "conclusion": conclusion,
        "input_status": status,
        "profile": profile_block,
        "warnings": warnings,
        "rule_set_version": lineage_block["rule_set_version"],
        "lineage": lineage_block,
    }


def _analyze_boundary_ambiguous(chart_json: dict, status: dict, profile_block: dict,
                                lineage_block: dict, warnings: list[dict],
                                ambiguities: list[dict]) -> dict:
    """交节边界歧义缩限路径（规格 §C）：不确定时段覆盖交节瞬间，年/月柱有两候选。

    依赖年/月柱的派生字段（强弱、格局、喜用、忌神、大运、流年、胎元、调候）置不可用，
    带 ``undetermined_reason`` 与每边界两候选；已确定的日/时柱不置空。
    """
    result = dict(chart_json)
    result.pop("ming_shen_gong", None)
    pillars = result.get("pillars") or {}
    day = pillars.get("day") or {}
    reasons = [a.get("reason", "") for a in ambiguities]
    affected = sorted({f for a in ambiguities for f in (a.get("fields") or [])})
    # 投影源（只读投影锁）：歧义路径强弱/格局不可用，结论由本地 sp 投影，不做独立赋值。
    sp = {"available": False, "reason": "boundary_ambiguous", "strength": None}
    sp["pattern"] = None

    summary = {
        "四柱": {k: (v or {}).get("ganzhi") for k, v in pillars.items()},
        "日主": day.get("stem"),
        "命宫": None,
        "身宫": None,
        "强弱": sp.get("strength"),
        "格局": sp.get("pattern"),
        "喜用": "未决",
        "空亡": result.get("xunkong") or [],
        "胎元": None,
    }
    conclusion = {
        "方向": "",
        "verdicts": [],
        "说明": "交节边界存在两候选：依赖年/月柱的强弱、格局、喜用、大运等不作唯一判定；"
               "请补充精确钟点或按候选分别复核。",
        "所本": "出生时刻与交节瞬间落在同一不确定窗口（规格 §C 四态歧义）；未在两候选间静默取一边",
        "应期": [],
        "timing": [],
        "strength": {"available": False, "reason": "boundary_ambiguous"},
        "strength_score": None,
        "pattern_cheng_bai": "",
        "pattern_cheng_bai_basis": "",
        "useful_gods": [],
        "taboo_gods": [],
        "dayun": [],
        "liunian": [],
        "dayun_liunian": [],
        "san_hui": [],
        "pillar_relations": [],
        "tai_yuan": None,
        "ten_god_combos": [],
        "tian_ke_di_chong": [],
        "tong_guan": [],
        "bing_yao": "",
        "bing_yao_has_medicine": False,
        "female_fu_zi": None,
        "tiaohou_fuyi_conflict": None,
        "nayin_xiangge": None,
        "undetermined_reason": reasons,
        "candidates": [
            {"kind": a.get("kind"), "fields": a.get("fields"), "term": a.get("term"),
             "instant": a.get("instant"), "precision": a.get("precision"),
             "window": a.get("window"), "candidates": a.get("candidates")}
            for a in ambiguities
        ],
    }
    # 只读投影（同 hour-unknown 路径口径）：pattern 取本地 sp，不独立赋值。
    conclusion["pattern"] = sp.get("pattern")
    status["unavailable_outputs"] = [
        "strength", "pattern", "useful_gods", "taboo_gods", "dayun", "liunian",
        "tai_yuan", "tiaohou",
    ]
    status["boundary_fields"] = affected
    return {
        **result,
        "chart_summary": summary,
        "conclusion": conclusion,
        "input_status": status,
        "profile": profile_block,
        "warnings": warnings,
        "rule_set_version": lineage_block["rule_set_version"],
        "lineage": lineage_block,
    }


def female_fu_zi(chart_json: dict) -> dict | None:
    """女命夫子星（机械标注，不批吉凶）。

    《渊海子平》：女命以官杀为夫星（源L487「取官星为夫星；七杀是偏夫」），以食伤为子星
    ——**同书子星两说相反**：源L487「食神是男；伤官是女」vs 源L549「女命取伤官是子，
    食神是女」，本函数取 L549 一侧（食神为女、伤官为男），两说不调和、如实并列。
    机械扫描四柱天干 `ten_god` 与地支藏干 `ten_gods`，
    标出夫星/子星所在柱与位置；不评旺衰吉凶（SKILL.md 铁律三）。男命不调用。
    夫星/子星取法绑定 core.relations.LIUQIN_TO_SHISHEN 单源，不另写字面量。

    ⚠️ 跨书源异说（2026-10-04j 登记）：《滴天髓阐微·女命章》任注持弹性体系——
    「凡女命之夫星，即是用神，女命之子星，即是喜神，不可专论官星为夫、伤食为子」
    （data/sources/di-tian-sui-chan-wei.wikitext.txt 行6254；命例有夫星＝伤官者，行6824）。
    两书两体系，照病药案保留差异、不强行统一；本函数的固定官杀/食伤映射
    是渊海子平系（库外书源）的机械标注实现。
    """
    birth = chart_json.get("birth") or {}
    if birth.get("gender") != "女":
        return None
    pillars = chart_json.get("pillars") or {}
    factors = chart_json.get("factors") or {}
    # 夫星=官鬼(正官/七杀)；子星=子孙(食神/伤官)
    fu_stars = set(LIUQIN_TO_SHISHEN.get("官鬼") or ())
    zi_stars = set(LIUQIN_TO_SHISHEN.get("子孙") or ())
    fu_hits, zi_hits = [], []
    for name, p in pillars.items():
        tg = (p or {}).get("ten_god") or ""
        if tg in fu_stars:
            fu_hits.append({"柱": name, "位": "天干", "十神": tg})
        if tg in zi_stars:
            zi_hits.append({"柱": name, "位": "天干", "十神": tg})
    for name, f in factors.items():
        for cg in (f or {}).get("ten_gods") or []:
            tg = (cg or {}).get("ten_god") or ""
            layer = (cg or {}).get("layer") or ""
            if tg in fu_stars:
                fu_hits.append({"柱": name, "位": f"藏干({layer})", "十神": tg})
            if tg in zi_stars:
                zi_hits.append({"柱": name, "位": f"藏干({layer})", "十神": tg})
    return {
        "gender": "女",
        "夫星": fu_hits,
        "子星": zi_hits,
        "basis": "《渊海子平》源L487 逐字「取官星为夫星；七杀是偏夫」，"
                 "源L549 逐字「女命取伤官是子，食神是女」；同书两说相反——L487 作「食神是男；伤官是女」，"
                 "本引擎取 L549 侧；仅机械标注所在，不评旺衰吉凶",
    }


def analyze(chart_json: dict, profile_id: str | None = None, *,
            year: int | None = None, compare_profile: str | None = None, auto_review: bool = False) -> dict:
    """同一原盘分别计算，两次推演均须通过正式口径校验。"""
    primary = resolve_profile(profile_id)
    other = resolve_profile(compare_profile) if compare_profile is not None else None
    if other and other["id"] == primary["id"]:
        raise ProfileSelectionError("同盘对照必须选择两套不同口径")
    index = rule_trace.reviewed_rules()

    def run(profile):
        result = _analyze_one(chart_json, profile, year)
        annual = result["conclusion"].get("liunian") or []
        target = annual[0]["year"] if len(annual) == 1 else None
        calendar = question_calendar(result.get("question") or "", target)
        segments = calendar_segments(chart_json, calendar, result.get("dayun") or [])
        if segments:
            calendar["segments"] = segments
        result["question_calendar"] = calendar
        if "rule_trace" not in result:
            result["rule_trace"] = rule_trace.default_trace(result)
        if segments:
            # 年度表仍可查，整年引动不能直接套给立春前或交运前的单日。
            result["rule_trace"] = [s for s in result["rule_trace"] if s["domain"] != "year"]
        for step in result["rule_trace"]:
            evidence = [entry for entry in index.get(step["rule_id"], [])
                        if rule_trace.trace_evidence_allowed(entry)]
            if step["rule_id"] == "ming.tiaohou":
                lookup = step.get("lookup")
                evidence = [entry for entry in evidence if lookup and entry.get("lookup") == lookup]
            sp = result.get("strength") or {}
            if step["rule_id"] == "ming.pattern" and not sp.get("pattern_tou_gan"):
                evidence = []
            if step["rule_id"] == "ming.dayun_yindong" and (step["domain"] != "run" or not sp.get("useful_gods")):
                evidence = []
            step["evidence"] = evidence
        return result

    out = run(primary)
    if other:
        out["profile_comparison"] = rule_trace.compare(out, run(other))
    elif auto_review and profile_id is None and (topics := rule_trace.review_topics(out)):
        review = rule_trace.auto_compare(out, run(resolve_profile(qianli.PROFILE)), topics)
        if review:
            out["profile_comparison"] = review
    return out


def _analyze_one(chart_json: dict, profile_block: dict, year: int | None) -> dict:
    lineage_block, warnings = build_lineage()
    status = dict(chart_json.get("input_status") or default_status())
    if profile_block["id"] == qianli.PROFILE:
        chart_json = {**chart_json, "shensha": []}
    if status.get("time_precision") == PRECISION_UNKNOWN:
        return _analyze_unknown(chart_json, status, profile_block, lineage_block, warnings)

    policy = chart_json.get("calendar_policy") or {}
    ambiguities = policy.get("boundary_ambiguities") or []
    if policy.get("boundary_certainty") == "ambiguous" and ambiguities:
        return _analyze_boundary_ambiguous(
            chart_json, status, profile_block, lineage_block, warnings, ambiguities)

    result = dict(chart_json)
    pillars = result.get("pillars") or {}
    if profile_block["id"] == qianli.PROFILE:
        year = requested_year(result.get("question") or "", year)
        result.update(qianli.analyze_factors(chart_json, year))
        result.pop("ming_shen_gong", None)
        if not (result.get("birth") or {}).get("gender"):
            warnings.append(make_warning("DAYUN_SKIPPED_NO_GENDER", evidence="dayun"))
        status["unavailable_outputs"] = ["tiaohou", "xiao_yun", "ming_shen_gong", "xiang"]
        result.update(profile=profile_block, input_status=status, warnings=warnings,
                      lineage=lineage_block, rule_set_version=lineage_block["rule_set_version"])
        return result
    sp = strength_and_pattern(result)
    dayun = dayun_table(result)
    # 缺性别 → 大运顺逆无法判定，dayun 为空。**必须显式告警**：
    # 旧行为是静默产出空数组，用户拿到一份没有大运的报告却看不出为什么
    # （2026-12-14 实测：dayun=0 条，warnings 里只有一条与性别无关的书源告警）。
    # 这与「未知时间不伪造、按受限读法标注」同一条纪律：缺输入要说话。
    if not dayun and not ((result.get("birth") or {}).get("gender") or ""):
        warnings.append(make_warning("DAYUN_SKIPPED_NO_GENDER", evidence="dayun"))
    year = requested_year(result.get("question") or "", year)
    liunian = liunian_table(result, year=year)
    # 展示运年交互时只取时间上有交集的组合。没有出生日期的干支盘不能确定同期。
    interactions = dayun_liunian_interactions(
        result, dayun=dayun, liunian=liunian, concurrent=True
    ) if dayun and dayun[0].get("start_datetime") else []
    # 行运引动（#31②）：运↔本命四柱的结构标签，独立成列，不参与本命判档、不覆写任何本命结论
    yindong = dayun_ming_yindong(result, dayun=dayun)
    sui_dong = liunian_ming_yindong(result, liunian=liunian)
    # 行运成格变格裁决层（#31③，363 批）：把结构引动标签命名为 成格引动/变格引动/填实引动/守局，
    # 纯分列读数，不赋吉凶分、不覆写本命格局成败结论（CONTRACT §五-bis）。
    cheng_bai = judge_dayun_cheng_bai(result, dayun=dayun, yindong=yindong)
    # 调候用神（《穷通宝鉴》查表结果透出到 analyze 顶层；无明文的格为 None）
    result["tiaohou"] = sp.get("tiaohou")

    # 四柱结构补充因子（三会方局 / 胎元 / 流月 / 小运 / 天克地冲 / 十神组合）——
    # 均为机械结构标签，只出结构名与依据，不批吉凶（SKILL.md 铁律三）。
    month_gz = (pillars.get("month") or {}).get("ganzhi") or ""
    year_stem = (pillars.get("year") or {}).get("stem") or ""
    day_stem = (pillars.get("day") or {}).get("stem") or ""
    san_hui = san_hui_present(pillars)
    pillar_rel = pillar_relations(result)
    tai = tai_yuan(month_gz)
    month_year_stem = liunian[0]["ganzhi"][0] if year is not None else year_stem
    liuyue = liuyue_table(month_year_stem, day_stem, 12)
    xiaoyun = xiao_yun_table(result, 12)
    tkdc = tian_ke_di_chong(result, dayun=dayun, liunian=liunian)
    combos = ten_god_combos(result, strength=sp.get("strength") or "")
    tg = tong_guan(result)
    # 病药（《神峰通考·病药说类》）：病＝原所害之神，药＝得一字以去之
    by = bing_yao(result, strength=sp.get("strength") or "")
    # 女命夫子星（机械标注；男命返回 None）
    ffz = female_fu_zi(result)
    # 纳音取象格物性标签旁证（《五行精纪》纳音性质名；不计格、不评分）
    _day_gz_nx = (pillars.get("day") or {}).get("ganzhi") or ""
    nxq = nayin_xiangge_matched(_day_gz_nx)
    # 调候与扶抑冲突仲裁登记层（只登记差异、不自动选优，交 LLM 转述）
    day_stem = (pillars.get("day") or {}).get("stem") or ""
    tpc = resolve_tiaohou_vs_fuyi(sp, day_stem) if sp.get("useful_gods") else None

    summary = {
        "四柱": {k: (v or {}).get("ganzhi") for k, v in pillars.items()},
        "日主": (pillars.get("day") or {}).get("stem"),
        "命宫": (result.get("ming_shen_gong") or {}).get("ming_gong"),
        "身宫": (result.get("ming_shen_gong") or {}).get("shen_gong"),
        "强弱": sp.get("strength"),
        "格局": sp.get("pattern"),
        "喜用": "、".join(sp.get("useful_gods") or []),
        "空亡": result.get("xunkong") or [],
        "胎元": (tai or {}).get("ganzhi"),
    }

    # sheng_fu 在合局奖励之前取值，得令已计入生扶或克泄耗，不能再加一次。
    bonus = (sp.get("ju_bonus") or {}).get("total")
    bonus_term = f" + 合局{bonus}" if bonus else ""
    verdicts = [
        {
            "code": "strength",
            "label": sp.get("strength"),
            "basis": f"生扶{sp.get('sheng_fu')}{bonus_term} − 克泄耗{sp.get('ke_xie_hao')} = {sp.get('strength_score')}"
                     f"（得令加权 {sp.get('decree_bonus')}）",
        },
        {
            "code": "pattern",
            "label": sp.get("pattern"),
            "basis": sp.get("pattern_basis") or "",
        },
    ]
    if sp.get("tentative_special"):
        verdicts.append({
            "code": "special_pattern",
            "label": sp.get("tentative_special"),
            "basis": sp.get("from_basis") or "仅条件识别，未作定论；需人工复核",
        })
    if dayun:
        verdicts.append({
            "code": "dayun",
            "label": f"大运 8 步（{dayun[0]['ganzhi']}→{dayun[-1]['ganzhi']}）",
            "basis": "顺逆按年干阴阳×性别；起运岁≈距节气日数/3（三日=一年，一日=四月）",
        })
    if result.get("xunkong"):
        verdicts.append({
            "code": "xunkong",
            "label": "空亡 " + "、".join(result["xunkong"]),
            "basis": "日柱所在旬之空亡（core.symbols.xunkong_of）",
        })
    if san_hui:
        verdicts.append({
            "code": "san_hui",
            "label": "三会 " + "、".join(f"{x['element']}局" for x in san_hui),
            "basis": san_hui[0]["basis"],
        })
    if pillar_rel:
        verdicts.append({
            "code": "pillar_relations",
            "label": "四柱干支关系 " + "、".join(r["text"] for r in pillar_rel),
            "basis": pillar_rel[0]["basis"],
        })
    if tai:
        verdicts.append({"code": "tai_yuan", "label": f"胎元 {tai['ganzhi']}",
                         "basis": tai["basis"]})
    if combos:
        verdicts.append({
            "code": "ten_god_combo",
            "label": "十神组合 " + "、".join(c["name"] for c in combos),
            "basis": "；".join(c["basis"] for c in combos),
        })
    if tkdc:
        verdicts.append({
            "code": "tian_ke_di_chong",
            "label": f"天克地冲 {len(tkdc)} 处",
            "basis": "运/年柱与日柱天干相克且地支相冲（《滴天髓阐微》源L7508 逐字「最凶者天克地冲」）；"
                     "只标记不批吉凶",
        })
    if tg:
        verdicts.append({
            "code": "tong_guan",
            "label": "通关/关隔 " + "、".join(t["name"] for t in tg),
            "basis": tg[0]["basis"],
        })
    if ffz:
        verdicts.append({
            "code": "female_fu_zi",
            "label": f"女命夫星 {len(ffz['夫星'])} 处 / 子星 {len(ffz['子星'])} 处",
            "basis": ffz["basis"],
        })
    if by:
        _b = by["bing"]
        verdicts.append({
            "code": "bing_yao",
            "label": f"病药 {_b['病']}（药 {_b['药']}"
                     f"{'·在局中' if _b['药在局中'] else '·局中未见'}）",
            "basis": _b["basis"],
        })
        if by["medicines"]:
            verdicts.append({
                "code": "bing_yao_medicine",
                "label": "得药 " + "、".join(
                    (m.get("药神") and "、".join(m["药神"])) or m.get("药", "")
                    for m in by["medicines"]),
                "basis": by["basis"],
            })
    if nxq:
        verdicts.append({
            "code": "nayin_xiangge",
            "label": f"纳音性质名 {nxq['性质名']}（{nxq['出处']}）",
            "basis": "纳音取象·物性标签旁证，不计格、不评分；与子平格局层并列",
        })
    if tpc:
        method = "从儿" if sp.get("from_type") == "真从" and sp.get("from_kind") == "从儿" else "扶抑"
        verdicts.append({
            "code": "tiaohou_fuyi_conflict",
            "label": f"调候{method}关系：{tpc['label']}",
            "basis": tpc["detail"],
        })

    result["female_fu_zi"] = ffz

    # 362 批：象层——宫位象／六亲象／五行脏腑象。纪律（CONTRACT §五-bis）：
    # 象层只呈现素材，不进 strength/pattern/verdict 评分；装配失败整块不产。
    try:
        from xiang import build_xiang
        # `by`（病药）在 return 处才并入返回面，此处显式补上：象层的脏腑象
        # 要读 element_counts，同源同一份（不另算一遍五行）。
        _xiang = build_xiang({**result, "bing_yao": by})
        if _xiang:
            result["xiang"] = _xiang
    except Exception as exc:  # pragma: no cover - 象层失败不得拖垮推演
        import logging
        logging.getLogger(__name__).warning(
            "八字象层装配失败：跳过（推演与结论不受影响）：%s", exc, exc_info=True)
        warnings.append(make_warning("XIANG_LAYER_SKIPPED", evidence="xiang"))

    out = {
        **result,
        "chart_summary": summary,
        "profile": profile_block,
        "warnings": warnings,
        "rule_set_version": lineage_block["rule_set_version"],
        "lineage": lineage_block,
        "strength": sp,
        "dayun": dayun,
        "san_hui": san_hui,
        "pillar_relations": pillar_rel,
        "tai_yuan": tai,
        "liu_yue": liuyue,
        "xiao_yun": xiaoyun,
        "tian_ke_di_chong": tkdc,
        "dayun_ming_yindong": yindong,
        "liunian_ming_yindong": sui_dong,
        "dayun_cheng_bai": cheng_bai,
        "ten_god_combos": combos,
        "tong_guan": tg,
        "bing_yao": by,
        "conclusion": {
            "方向": "",
            "verdicts": verdicts,
            "说明": (
                f"机械推演：{sp.get('strength')}·{sp.get('pattern')}；"
                f"喜用={'、'.join(sp.get('useful_gods') or []) or '未定'}。"
                "不含命运吉凶断言；大运干支为近似起运。"
            ),
            "所本": ("从儿取用条件 + 月令本气十神定格 + core.ming_tables"
                   if sp.get("from_type") == "真从" and sp.get("from_kind") == "从儿"
                   else "扶抑用神通行口径 + 月令本气十神定格 + core.ming_tables"),
            "应期": [],
            "timing": [],
            "strength": sp.get("strength"),
            "strength_score": sp.get("strength_score"),
            "pattern": sp.get("pattern"),
            "pattern_cheng_bai": sp.get("pattern_cheng_bai") or "",
            "pattern_cheng_bai_basis": sp.get("pattern_cheng_bai_basis") or "",
            "useful_gods": sp.get("useful_gods") or [],
            "taboo_gods": sp.get("taboo_gods") or [],
            "dayun": dayun,
            "liunian": liunian,
            "dayun_liunian": interactions,
            "san_hui": san_hui,
            "pillar_relations": [r["text"] for r in pillar_rel],
            "tai_yuan": (tai or {}).get("ganzhi"),
            "ten_god_combos": [c["name"] for c in combos],
            "tian_ke_di_chong": [t["text"] for t in tkdc],
            "tong_guan": [t["label"] for t in tg],
            "bing_yao": (_b["病"] if (_b := (by or {}).get("bing")) else ""),
            "bing_yao_has_medicine": bool((by or {}).get("has_medicine")),
            "female_fu_zi": ffz,
            "tiaohou_fuyi_conflict": {
                "conflict": tpc["conflict"] if tpc else False,
                "label": tpc["label"] if tpc else "",
                "scope": tpc["scope"] if tpc else "tiaohou_vs_fuyi",
                "tiaohou_perspective": tpc["tiaohou_perspective"] if tpc else "",
                "fuyi_perspective": tpc["fuyi_perspective"] if tpc else "",
                "detail": tpc["detail"] if tpc else "",
                "basis": "调候与扶抑冲突仲裁层（只登记差异、不自动选优）；"
                         "口径依据：《穷通宝鉴》源L11 逐字「所以贵在折衷，归於中道」未给两层排先后",
            } if tpc else None,
            "nayin_xiangge": {
                "性质名": nxq["性质名"] if nxq else "",
                "出处": nxq["出处"] if nxq else "",
                "label": nxq["label"] if nxq else "",
                "basis": "纳音取象·物性标签旁证（《五行精纪》源L215 逐字「甲子从革之金，其气散」），"
                         "不计格、不评分，与子平格局层并列",
            } if nxq else None,
        },
    }
    # 638 批：`ming_shen_gong` 是 `chart_summary.命宫/身宫` 的第二份副本（内容逐项相同），
    # 交付路径零读者（636 批实测 0 处），故不进 analyze 顶层键面。
    # chart 层仍产出该键（chart 白名单 9 键不变），本函数只在 `chart_summary` 里取它两次（上 139/140 行）；
    # 删副本不改任何读数：金标双指纹与两集分数均未动。
    out.pop("ming_shen_gong", None)
    # 阶段 B：透传同名 input_status；精确/时辰路径无不可用产物（unavailable_outputs 为空）。
    status.setdefault("unavailable_outputs", [])
    out["input_status"] = status
    return out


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
    force_utf8_stdio()
    ap = argparse.ArgumentParser(description="命·因子推演（analyze 段）")
    ap.add_argument("chart_json", nargs="?", help="chart 段输出")
    ap.add_argument("--year", type=int, action=_OnceAction,
                    help="仅列所问流年（以该年立春至下年立春为界）与同期大运")
    ap.add_argument("-o", "--out", type=Path, action=_OnceAction)
    ap.add_argument("--auto-review", action="store_true", help="未指定口径时，只提示原问涉及的有据强弱相反或同期运差异")
    ap.add_argument("--compare-profile", metavar="<profile_id>", action=_OnceAction,
                    help="以同一原盘独立计算第二套口径，列出异同与依据")
    ap.add_argument("--profile", metavar="<profile_id>", action=_OnceAction,
                    help="流派口径 id（注册面 data/rules/schools.json）；缺省取默认口径；"
                         "未登记或登记未实现的口径拒绝选用（rc=2，不回落默认）")
    args = ap.parse_args()

    if args.chart_json:
        try:
            data = json.loads(Path(args.chart_json).read_text(encoding="utf-8"))
        except FileNotFoundError:
            return _fail(f"输入文件不存在或读不到：{args.chart_json}；请先跑 chart 段产出该文件，或核对路径")
        except json.JSONDecodeError as exc:
            return _fail(f"输入 JSON 解析失败：{args.chart_json}（{exc.msg}，行 {exc.lineno}）；"
                         "该文件可能不是 chart 段产物")
        except OSError as exc:
            return _fail(f"读取输入失败：{args.chart_json}：{exc.strerror or exc}；请核对文件权限与路径")
    else:
        from chart import chart as _chart

        # 样例常量，非当前时刻（CLI 自测兜底，不回落到 now()）。
        data = _chart(datetime_str="1990-05-20 10:30", gender="男")

    try:
        out = analyze(data, profile_id=args.profile, year=args.year, compare_profile=args.compare_profile,
                      auto_review=args.auto_review)
    except ProfileSelectionError as exc:
        print(f"× 口径选择失败：{exc}", file=sys.stderr)
        return 2
    except ValueError as exc:
        return _fail(f"推演失败：{exc}")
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


if __name__ == "__main__":
    raise SystemExit(main())
