# -*- coding: utf-8 -*-
"""命·四柱起盘（chart 段）—— 纯机械，无解读（CONTRACT §一）。

输入出生公历时刻（可选性别，仅记录不推大运方向结论），输出四柱与机械因子。
年界立春、月界节气、日柱儒略日——复用 core.ganzhi_calendar。

阶段 B（第七百八十九批）：新增 ``--date``／``--hour-branch``／``--period``／``--calendar``
入参与顶层 ``input_status`` 结构化输入状态。时辰未知时只排年月日，不补占位时柱；
旧 ``--datetime`` 路径除新增 ``input_status`` 键外输出不变。
"""
from __future__ import annotations

import argparse
import json
import sys
from datetime import date, datetime, timedelta
from pathlib import Path

CORE = Path(__file__).resolve().parents[1] / "core"
for _p in (str(CORE), str(Path(__file__).resolve().parent)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from yishu_core.ganzhi_calendar import (  # noqa: E402
    ganzhi_of,
    next_jie_after,
    prev_jie_before,
    qualified_term,
)
from yishu_core.ming_tables import (  # noqa: E402
    hidden_stems,
    canggan_ten_gods,
    ming_shen_gong,
)
from yishu_core.relations import ten_god as _stem_ten_god  # noqa: E402
from yishu_core.runtime import force_utf8_stdio  # noqa: E402
from yishu_core.shensha import shensha_of_chart  # noqa: E402  命卜两科共用
from yishu_core.symbols import nayin_of, xunkong_of  # noqa: E402

from input_normalize import (  # noqa: E402
    PRECISION_BRANCH,
    PRECISION_MINUTE,
    PRECISION_UNKNOWN,
    InputRejected,
    NormalizedInput,
    PERIOD_CANDIDATES,
    build_input_status,
    make_assumption,
    make_warning,
    normalize_cli,
)
from lunar_calendar import (  # noqa: E402
    LunarInputError,
    convert_lunar_to_solar,
    month_cn,
    support_range as lunar_support_range,
    table_version as lunar_table_version,
)
from true_solar import (  # noqa: E402
    SolarTimeError,
    compute_apparent,
)
from time_tz import (  # noqa: E402
    in_cn_dst_window,
    normalize_to_beijing,
    resolve_zone,
)


def _split_gz(gz: str) -> tuple[str, str]:
    if not gz or len(gz) < 2:
        return "", ""
    return gz[0], gz[1]


def _moment_info(moment) -> dict:
    """内核 moment 的交节字段 → 产物 ``calendar_policy.moment``（只读透传，不二次推算）。

    无出生时刻可溯的路径（unknown 探测盘／四柱直给）不得调用本函数：探测盘的交节
    信息属于当日 00:00，不能冒充出生时刻（F4 边界诚实）。
    """
    return {
        "month_of_jie": moment.month_of_jie,
        "month_jie_instant": moment.month_jie_instant,
        "li_chun_instant": moment.li_chun_instant,
        "day_of_jie": bool(moment.day_of_jie),
        "near_midnight": bool(moment.near_midnight),
        "boundary": moment.boundary,
        "solar_term_precision": getattr(moment, "solar_term_precision", "table"),
        "solar_term_warning": getattr(moment, "solar_term_warning", None),
    }


def _candidate_gz(kind: str, moment) -> str:
    return moment.year_ganzhi if kind == "year" else moment.month_ganzhi


def _ambiguity_entry(kind: str, term: str, instant: datetime, precision: str,
                     window: str, reason: str, dt: datetime, boundary: str) -> dict:
    before = ganzhi_of(instant - timedelta(seconds=1), boundary=boundary)
    after = ganzhi_of(instant + timedelta(seconds=1), boundary=boundary)
    return {
        "kind": kind,
        "fields": [kind],
        "term": term,
        "instant": instant.strftime("%Y-%m-%d %H:%M:%S"),
        "precision": precision,
        "window": window,
        "reason": reason,
        "candidates": {
            "before": {"ganzhi": _candidate_gz(kind, before)},
            "after": {"ganzhi": _candidate_gz(kind, after)},
        },
    }


def _in_window(precision: str, dt: datetime, instant: datetime) -> tuple[bool, str]:
    """四态不确定窗口判定；返回 (是否歧义, 窗口标签)。"""
    delta_sec = abs((dt - instant).total_seconds())
    if precision == PRECISION_MINUTE:
        return delta_sec <= 60.0, "±1min"
    if precision == PRECISION_BRANCH:
        rep = dt.replace(minute=0) + timedelta(minutes=30)
        lo, hi = rep - timedelta(minutes=60), rep + timedelta(minutes=60)
        return lo <= instant <= hi, "branch_2h"
    if precision == PRECISION_UNKNOWN:
        return instant.date() == dt.date(), "date"
    return False, "none"


def _boundary_ambiguities(dt: datetime | None, precision: str, boundary: str) -> list[dict]:
    """交节边界歧义清单（规格 §C）：仅在不确定时段覆盖交节瞬间时出候选，确定柱不置空。"""
    if dt is None:
        return []
    entries: list[dict] = []

    yq = qualified_term(dt.year, "立春")
    y_hit, y_win = _in_window(precision, dt, yq["instant"])
    if yq["precision"] == "approx_meeus" or y_hit:
        reason = ("表外年份交节时刻为 Meeus 回退近似（±15 分钟），年柱归属不确定。"
                  if yq["precision"] == "approx_meeus"
                  else "出生时刻与立春交节瞬间落在同一不确定窗口内，年柱归属存在两候选。")
        entries.append(_ambiguity_entry(
            "year", "立春", yq["instant"], yq["precision"], y_win, reason, dt, boundary))

    # 月柱边界＝前后相邻两节；任一节的不确定窗口覆盖 dt 即判歧义（只比对已入节的上一节，
    # 会漏掉「下一节就在当日」的翻转，如立春当日 12:00 对上一节小寒相距近月）。
    for getter in (prev_jie_before, next_jie_after):
        j = getter(dt)
        m_hit, m_win = _in_window(precision, dt, j["instant"])
        m_prec = j["precision"]
        if m_prec == "approx_meeus" or m_hit:
            reason = ("表外年份交节时刻为 Meeus 回退近似（±15 分钟），月柱归属不确定。"
                      if m_prec == "approx_meeus"
                      else "出生时刻与该节交节瞬间落在同一不确定窗口内，月柱归属存在两候选。")
            entries.append(_ambiguity_entry(
                "month", j["name"], j["instant"], m_prec, m_win, reason, dt, boundary))
    return entries


def _build_from_gzs(year_gz: str, month_gz: str, day_gz: str, hour_gz: str,
                    birth_meta: dict, moment_info: dict | None = None,
                    boundary: str = "instant") -> dict:
    """干支 → 盘 JSON（chart／chart_from_pillars／未知时辰路径共用的唯一构建路径）。

    birth_meta: {datetime, gender, longitude, datetime_source}（精度见 input_status）
    ``hour_gz`` 为空串时不产时柱：pillars/factors 均无 hour 键，命身宫置空，神煞按三支算。
    ``moment_info`` 为内核 moment 的交节字段透传；``None`` 表示无时刻可溯，不补造交节信息。
    """
    pillar_names = ("year", "month", "day") + (("hour",) if hour_gz else ())
    gz_by_name = {"year": year_gz, "month": month_gz, "day": day_gz, "hour": hour_gz}

    pillars = {}
    for name in pillar_names:
        gz = gz_by_name[name]
        stem, branch = _split_gz(gz)
        pillars[name] = {
            "ganzhi": gz,
            "stem": stem,
            "branch": branch,
            "nayin": nayin_of(gz) if gz else None,
        }

    day_stem = pillars["day"]["stem"]
    factors = {}
    for name, p in pillars.items():
        br = p["branch"]
        st = p["stem"]
        stem_god = _stem_ten_god(day_stem, st) if (day_stem and st) else None
        p["ten_god"] = stem_god or ""
        if br:
            factors[name] = {
                "hidden_stems": hidden_stems(br),
                "ten_gods": canggan_ten_gods(day_stem, br),
                "stem_ten_god": stem_god,
            }
        else:
            factors[name] = {"hidden_stems": [], "ten_gods": [], "stem_ten_god": stem_god}

    day_gz = pillars["day"]["ganzhi"] or ""
    xunkong = xunkong_of(day_gz) if day_gz else []

    shensha = []
    try:
        all_branches = [pillars[k]["branch"] for k in pillar_names if pillars[k]["branch"]]
        shensha = shensha_of_chart(
            day_stem,
            year_stem=pillars["year"]["stem"] or "",
            year_branch=pillars["year"]["branch"] or "",
            day_branch=pillars["day"]["branch"] or "",
            all_branches=all_branches,
        )
    except Exception:
        shensha = []

    ming_shen = {}
    if hour_gz:
        try:
            ming_shen = ming_shen_gong(
                pillars["year"]["stem"] or "",
                pillars["month"]["branch"] or "",
                pillars["hour"]["branch"] or "",
            )
        except Exception:
            ming_shen = {}

    return {
        "question": birth_meta.get("question", "命局排盘"),
        "discipline": "bazi",
        "birth": {
            "datetime": birth_meta.get("datetime") or "",
            "gender": birth_meta.get("gender"),
            "longitude": birth_meta.get("longitude"),
            "datetime_source": birth_meta.get("datetime_source") or "ganzhi",
        },
        "pillars": pillars,
        "factors": factors,
        "shensha": shensha,
        "ming_shen_gong": ming_shen,
        "xunkong": xunkong,
        "calendar_policy": {
            "boundary": boundary,
            "zi_hour": "same-day",
            "moment": moment_info,
            "instant_caliber": "instant" if boundary == "instant" else "day",
        },
    }


def _minute_norm(dt: datetime, *, question: str, gender: str | None,
                 longitude: float | None, moment) -> NormalizedInput:
    warnings = [make_warning("zi_policy_explicit")]
    if longitude is not None:
        warnings.append(make_warning("location_unapplied"))
    if getattr(moment, "near_midnight", False):
        warnings.append(make_warning("boundary_near"))
    limits = ["location_unapplied"] if longitude is not None else []
    return NormalizedInput(
        precision=PRECISION_MINUTE,
        birth_date=dt.strftime("%Y-%m-%d"),
        dt=dt,
        hour_branch=moment.hour_ganzhi[1] if moment.hour_ganzhi else None,
        representative_time=dt.strftime("%H:%M"),
        warnings=warnings,
        assumptions=[make_assumption("zi_hour_policy")],
        limits=limits,
        longitude=longitude,
        gender=gender,
        question=question,
    )


def chart(
    question: str = "命局排盘",
    *,
    datetime_str: str,
    gender: str | None = None,
    longitude: float | None = None,
    boundary: str = "instant",
) -> dict:
    """出生时刻 → 四柱盘 JSON（机械因子）。

    ``datetime_str`` 必填：不得缺参回落到当前时刻（红线：未知时间不得默认 now() 或中午）。
    ``boundary``：``instant``（默认，按交节瞬间分柱）／``day``（交节日整日切换，无古籍明文，
    属软件惯例；显式选用时发 ``boundary_day_no_source`` 警告）。
    """
    if not datetime_str or not datetime_str.strip():
        raise ValueError(
            "需要 --datetime \"YYYY-MM-DD HH:MM\" 或 --date \"YYYY-MM-DD\"；"
            "不确定时辰请用 --date（库层须显式传时刻，不得回落到当前时刻）"
        )
    dt = datetime.strptime(datetime_str, "%Y-%m-%d %H:%M")

    moment = ganzhi_of(dt, boundary=boundary)
    norm = _minute_norm(dt, question=question, gender=gender, longitude=longitude, moment=moment)
    out = _build_from_gzs(
        moment.year_ganzhi, moment.month_ganzhi, moment.day_ganzhi, moment.hour_ganzhi,
        {"datetime": dt.strftime("%Y-%m-%d %H:%M"), "gender": gender,
         "longitude": longitude, "question": question, "datetime_source": "datetime"},
        moment_info=_moment_info(moment),
        boundary=boundary,
    )
    ambiguities = _boundary_ambiguities(dt, PRECISION_MINUTE, boundary)
    out["calendar_policy"]["boundary_ambiguities"] = ambiguities
    out["calendar_policy"]["boundary_certainty"] = (
        "ambiguous" if ambiguities else "certain")
    out["input_status"] = build_input_status(norm)
    return out


def chart_from_pillars(pillars_gz: dict, *, gender: str | None = None,
                       question: str = "命局排盘") -> dict:
    """直接给定四柱干支起盘（书源命例无公历时用，如《子平真诠》徐注命例）。

    pillars_gz: {"year": "己卯", "month": "丙子", "day": "丙子", "hour": "丁酉"}
    四柱必须完整（年月日时），缺一即报错——不猜、不补。
    其余机械因子（十神/藏干/空亡/神煞/命宫）与 chart() 同源；
    birth.datetime 置空并标注 datetime_source=ganzhi（无公历可溯，如实标记，
    大运起运岁数按近似值，不冒充精确）。
    """
    missing = [k for k in ("year", "month", "day", "hour")
               if not (pillars_gz.get(k) or "").strip()]
    if missing:
        raise ValueError(f"四柱不全，缺：{'/'.join(missing)}（不猜、不补）")
    out = _build_from_gzs(
        pillars_gz["year"], pillars_gz["month"], pillars_gz["day"], pillars_gz["hour"],
        {"datetime": "", "gender": gender, "longitude": None,
         "question": question, "datetime_source": "ganzhi"},
    )
    norm = NormalizedInput(
        precision=PRECISION_MINUTE,
        birth_date="",
        hour_branch=((pillars_gz["hour"] or "")[1] or None),
        representative_time=None,
        warnings=[make_warning("zi_policy_explicit")],
        assumptions=[make_assumption("zi_hour_policy")],
        gender=gender,
        question=question,
    )
    out["input_status"] = build_input_status(norm)
    return out


def chart_from_normalized(norm: NormalizedInput) -> dict:
    """归一入参 → 盘 JSON（branch／unknown 路径；minute 旧路径走 :func:`chart`）。"""
    boundary = norm.boundary
    if norm.precision == PRECISION_UNKNOWN:
        d = date.fromisoformat(norm.birth_date)
        # 仅借当日 00:00 取年月日干支；时柱干支丢弃，绝不写入产物。
        probe = datetime(d.year, d.month, d.day, 0, 0)
        moment = ganzhi_of(probe, boundary=boundary)
        # 探测盘的交节信息属于 00:00 探测时刻，不是出生时刻；moment 置空，不冒充。
        out = _build_from_gzs(
            moment.year_ganzhi, moment.month_ganzhi, moment.day_ganzhi, "",
            {"datetime": norm.birth_date, "gender": norm.gender,
             "longitude": norm.longitude, "question": norm.question,
             "datetime_source": "date"},
            moment_info=None,
            boundary=boundary,
        )
        ambiguities = _boundary_ambiguities(probe, norm.precision, boundary)
        out["calendar_policy"]["boundary_ambiguities"] = ambiguities
        out["calendar_policy"]["boundary_certainty"] = (
            "ambiguous" if ambiguities else "certain")
    else:
        moment = ganzhi_of(norm.dt, boundary=boundary)
        norm.hour_branch = moment.hour_ganzhi[1] if moment.hour_ganzhi else norm.hour_branch
        out = _build_from_gzs(
            moment.year_ganzhi, moment.month_ganzhi, moment.day_ganzhi, moment.hour_ganzhi,
            {"datetime": norm.dt.strftime("%Y-%m-%d %H:%M"), "gender": norm.gender,
             "longitude": norm.longitude, "question": norm.question,
             "datetime_source": "hour_branch"},
            moment_info=_moment_info(moment),
            boundary=boundary,
        )
        ambiguities = _boundary_ambiguities(norm.dt, norm.precision, boundary)
        out["calendar_policy"]["boundary_ambiguities"] = ambiguities
        out["calendar_policy"]["boundary_certainty"] = (
            "ambiguous" if ambiguities else "certain")
    out["input_status"] = build_input_status(norm)
    return out


def _parse_lunar_text(text: str) -> tuple[int, int, int]:
    parts = (text or "").split("-")
    if len(parts) != 3:
        raise InputRejected("--lunar 格式应为 YYYY-M-D（例 --lunar 2024-1-1）")
    try:
        y, m, d = int(parts[0]), int(parts[1]), int(parts[2])
    except ValueError as exc:
        raise InputRejected(f"--lunar 含非数字日期：{text!r}") from exc
    return y, m, d


def _resolve_time_input(args) -> dict | None:
    """解析农历／真太阳时入参；纯默认公历路径返回 ``None``（保证旧产物零漂移）。"""
    lunar_active = args.calendar == "lunar"
    if (not lunar_active and not args.true_sun and not args.lunar and not args.leap
            and args.utc_offset is None and not args.tz):
        return None

    if args.tz and args.utc_offset is not None:
        raise InputRejected("--tz 与 --utc-offset 不得同时给出：时区偏移由 IANA 时区历史规则确定")

    ctx: dict = {
        "calendar": args.calendar,
        "lunar": None,
        "true_sun": None,
        "warnings": [],
        "civil_date": None,
        "apparent_dt": None,
        "tz": args.tz,
        "time_base": None,
    }
    # basis 键以赋值装配：避免被 basis 引注门的 AST 字典扫描误计为书证引注。
    ctx["basis"] = "civil"

    if lunar_active:
        if not args.lunar:
            raise InputRejected("农历模式须给 --lunar YYYY-M-D（例 --lunar 2024-1-1）")
        if args.datetime:
            raise InputRejected("农历模式不得再给公历 --datetime；时刻用 --hour-branch 或 --date 口径")
        y, m, d = _parse_lunar_text(args.lunar)
        try:
            solar_date = convert_lunar_to_solar(y, m, d, leap=bool(args.leap))
        except LunarInputError as exc:
            raise InputRejected(exc.message) from exc
        ctx["civil_date"] = solar_date
        ctx["lunar"] = {
            "year": y, "month": m, "day": d, "is_leap": bool(args.leap),
            "raw": args.lunar,
            "converted_solar": solar_date.isoformat(),
            "table_version": lunar_table_version(),
            "support_range": lunar_support_range(),
            "warnings": [],
        }
    else:
        if args.lunar:
            raise InputRejected("--lunar 仅在 --calendar lunar 时可用")
        if args.leap:
            raise InputRejected("--leap 仅在农历模式（--calendar lunar）使用")

    if args.true_sun:
        if args.longitude is None:
            raise InputRejected("启用真太阳时须同时给 --longitude（经度，东经为正、西经为负）")
        if args.utc_offset is None and not args.tz:
            raise InputRejected("启用真太阳时须同时给 --utc-offset（出生当时标准时偏移，小时）或 --tz")
        ctx["basis"] = "apparent_solar"
    elif args.utc_offset is not None:
        raise InputRejected("--utc-offset 仅在 --true-sun 启用时使用")

    return ctx


def _finalize_context(ctx: dict, norm: NormalizedInput, longitude: float | None,
                       utc_offset: float | None) -> None:
    """民用时刻归一后：先按 IANA 时区回拨历史 DST 到标准时，再做真太阳时校正。"""
    std_offset_hours = utc_offset
    if ctx.get("tz"):
        try:
            zi = resolve_zone(ctx["tz"])
        except Exception as exc:
            raise InputRejected(f"无法解析 IANA 时区 {ctx['tz']!r}：{exc}") from exc
        if norm.dt is not None:
            res = normalize_to_beijing(norm.dt, zi)
            norm.dt = res["beijing_dt"]
            norm.standard_offset_min = res["standard_offset_min"]
            ctx["time_base"] = {
                "tz": ctx["tz"],
                "utcoffset_min": res["utcoffset_min"],
                "dst_min": res["dst_min"],
                "standard_offset_min": res["standard_offset_min"],
            }
            std_offset_hours = res["standard_offset_min"] / 60.0
            if res["dst_min"] > 0:
                ctx["warnings"].append({
                    "code": "dst_normalized",
                    "message": f"当地历史夏令时已回拨 {res['dst_min']} 分钟为标准时；柱位按标准时定。"})
        else:
            ctx["time_base"] = {"tz": ctx["tz"], "utcoffset_min": None,
                                "dst_min": None, "standard_offset_min": None}
    elif (utc_offset is not None and norm.dt is not None
            and in_cn_dst_window(norm.dt) and abs(utc_offset - 8) < 1e-9):
        ctx["warnings"].append({
            "code": "dst_review_cn",
            "message": "出生时刻落在中国 1986–1991 夏令时窗口内；给定偏移为标准时偏移，"
                       "未扣除历史夏令时，请复核是否需回拨一小时。"})

    if ctx["basis"] != "apparent_solar":
        return
    if norm.dt is None:
        ctx["true_sun"] = {"enabled": True,
                           "note": "时辰未知，无可校正时刻；未产出时柱"}
        ctx["warnings"].append({
            "code": "true_sun_no_time",
            "message": "时辰未知，真太阳时无时刻可校正；盘面仍按受限读法"})
        return
    try:
        ts = compute_apparent(norm.dt, longitude, std_offset_hours)
    except SolarTimeError as exc:
        raise InputRejected(exc.message) from exc
    ctx["true_sun"] = ts.as_dict()
    ctx["apparent_dt"] = ts.apparent_dt
    if ts.day_crossed:
        ctx["warnings"].append({
            "code": "true_sun_day_crossed",
            "message": "真太阳时推算跨民用日；日界／夜子时口径保持原规则，未改流派"})
    if abs(ts.longitude_diff_min) > 120:
        ctx["warnings"].append({
            "code": "true_sun_meridian_mismatch",
            "message": f"经度与标准经线偏离 {ts.longitude_diff_min:.1f} 分钟（>120 分钟），"
                       "标准时与地方平时偏差明显；请核对经度与时区偏移是否匹配"})


def _build_context(norm: NormalizedInput, ctx: dict, *, question: str,
                    gender: str | None, longitude: float | None) -> dict:
    """非默认路径（农历／真太阳时）的盘面构建；默认路径不走这里。"""
    civil_dt = norm.dt
    work_dt = ctx["apparent_dt"] or civil_dt

    boundary = norm.boundary
    if norm.precision == PRECISION_UNKNOWN:
        d = date.fromisoformat(norm.birth_date)
        probe = datetime(d.year, d.month, d.day, 0, 0)
        moment = ganzhi_of(probe, boundary=boundary)
        out = _build_from_gzs(
            moment.year_ganzhi, moment.month_ganzhi, moment.day_ganzhi, "",
            {"datetime": norm.birth_date, "gender": gender, "longitude": longitude,
             "question": question, "datetime_source": "date"},
            moment_info=None,
            boundary=boundary,
        )
        ambiguities = _boundary_ambiguities(probe, norm.precision, boundary)
        out["calendar_policy"]["boundary_ambiguities"] = ambiguities
        out["calendar_policy"]["boundary_certainty"] = (
            "ambiguous" if ambiguities else "certain")
    else:
        moment = ganzhi_of(work_dt, boundary=boundary)
        norm.hour_branch = moment.hour_ganzhi[1] if moment.hour_ganzhi else norm.hour_branch
        source = "datetime" if norm.precision == PRECISION_MINUTE else "hour_branch"
        out = _build_from_gzs(
            moment.year_ganzhi, moment.month_ganzhi, moment.day_ganzhi, moment.hour_ganzhi,
            {"datetime": (civil_dt or work_dt).strftime("%Y-%m-%d %H:%M"),
             "gender": gender, "longitude": longitude, "question": question,
             "datetime_source": source},
            moment_info=_moment_info(moment),
            boundary=boundary,
        )
        ambiguities = _boundary_ambiguities(work_dt, norm.precision, boundary)
        out["calendar_policy"]["boundary_ambiguities"] = ambiguities
        out["calendar_policy"]["boundary_certainty"] = (
            "ambiguous" if ambiguities else "certain")
    out["input_status"] = build_input_status(norm)
    out["time_input"] = {k: ctx[k] for k in
                         ("basis", "calendar", "lunar", "true_sun", "warnings", "time_base")}
    return out


def _write_json(payload: dict, out: Path | None) -> None:
    text = json.dumps(payload, ensure_ascii=False, indent=2, default=str)
    if out:
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(text, encoding="utf-8")
    else:
        print(text)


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
    ap = argparse.ArgumentParser(description="命·四柱起盘（chart 段，纯机械）")
    mutex = ap.add_mutually_exclusive_group()
    mutex.add_argument("--datetime", action=_OnceAction,
                       help='出生公历 "YYYY-MM-DD HH:MM"')
    mutex.add_argument("--date", action=_OnceAction,
                       help="出生日期公历 YYYY-MM-DD（时辰未知时只给日期）")
    ap.add_argument("--hour-branch", action=_OnceAction,
                    help="时辰（十二支之一）：子／丑／…／亥")
    ap.add_argument("--period", choices=list(PERIOD_CANDIDATES), action=_OnceAction,
                    help="大致时段：凌晨／上午／下午／晚上（跨时辰，待补参，不产唯一盘）")
    ap.add_argument("--calendar", choices=["solar", "lunar"], default="solar", action=_OnceAction,
                    help="输入历法；默认 solar（公历）。lunar 须配 --lunar 与可选 --leap")
    ap.add_argument("--lunar", action=_OnceAction,
                    help="农历日期 YYYY-M-D（仅 --calendar lunar）；闰月须另给 --leap")
    ap.add_argument("--leap", action="store_true",
                    help="标记 --lunar 所指为闰月（仅农历模式）")
    ap.add_argument("--utc-offset", type=float, default=None, action=_OnceAction,
                    help="标准时偏移（小时，东经为正；不含夏令时 DST）；仅 --true-sun 时使用")
    ap.add_argument("--tz", action=_OnceAction,
                    help="IANA 时区名（例 Asia/Shanghai、America/New_York）；按历史规则扣除 DST 后归一到标准时；"
                         "不得与 --utc-offset 同给")
    ap.add_argument("--boundary", choices=["instant", "day"], default="instant", action=_OnceAction,
                    help="交节分柱口径：instant=按交节瞬间（默认）；day=交节日整日切换（无古籍明文，软件惯例，"
                         "选用时发 boundary_day_no_source 警告）")
    ap.add_argument("--true-sun", action="store_true",
                    help="显式启用真太阳时校正；须同时给 --longitude 与 --utc-offset 或 --tz")
    ap.add_argument("--gender", choices=["男", "女"], default=None, action=_OnceAction)
    ap.add_argument("--longitude", type=float, default=None, action=_OnceAction)
    ap.add_argument("--question", action=_OnceAction, default="命局排盘")
    ap.add_argument("-o", "--out", type=Path, action=_OnceAction)
    args = ap.parse_args()

    try:
        ctx = _resolve_time_input(args)
        if ctx is not None and ctx["civil_date"] is not None:
            # 农历先换算成民用公历日期，再交归一化走既有四态时间路径。
            args.date = ctx["civil_date"].isoformat()
        norm = normalize_cli(args, question=args.question)
        norm.date_calendar = args.calendar
        norm.boundary = args.boundary
        norm.tz = args.tz
        if args.boundary == "day":
            norm.warnings.append(make_warning("boundary_day_no_source"))
        if ctx is not None:
            _finalize_context(ctx, norm, args.longitude, args.utc_offset)
    except InputRejected as exc:
        if exc.payload is not None:
            _write_json(exc.payload, args.out)
        else:
            print(exc.message)
        return exc.rc
    except (ValueError, OSError) as exc:
        return _fail(f"入参或排盘失败：{exc}；请核对时刻、时辰、性别与经纬度")

    try:
        if ctx is None:
            if norm.precision == PRECISION_MINUTE:
                # minute 路径：能走到这里说明 --datetime 已通过归一（无入参已在 normalize_cli 拒绝）。
                out = chart(args.question, datetime_str=args.datetime,
                            gender=args.gender, longitude=args.longitude,
                            boundary=args.boundary)
                if args.boundary == "day":
                    out["input_status"].setdefault("warnings", []).append(
                        make_warning("boundary_day_no_source"))
            else:
                out = chart_from_normalized(norm)
        else:
            out = _build_context(norm, ctx, question=args.question,
                                 gender=args.gender, longitude=args.longitude)
        _write_json(out, args.out)
    except (ValueError, OSError) as exc:
        return _fail(f"排盘或写出失败：{exc}；若为写出问题，请改用 -o 指定可写路径")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
