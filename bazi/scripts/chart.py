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
from datetime import date, datetime, timedelta, timezone, tzinfo
from pathlib import Path

CORE = Path(__file__).resolve().parents[1] / "core"
for _p in (str(CORE), str(Path(__file__).resolve().parent)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from yishu_core.ganzhi_calendar import (  # noqa: E402
    EARTHLY_BRANCHES,
    TWELVE_JIE,
    ganzhi_of,
    hour_branch_index,
    qualified_term,
)
from yishu_core.ming_tables import (  # noqa: E402
    hidden_stems,
    canggan_ten_gods,
    ming_shen_gong,
)
from yishu_core.relations import ten_god as _stem_ten_god  # noqa: E402
from _bazi_cli import _OnceAction, _fail  # noqa: E402
from yishu_core.runtime import force_utf8_stdio  # noqa: E402
from yishu_core.solar_terms import table_check_instant  # noqa: E402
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
    civil_branch_windows,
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
    OFFSET_RANGE,
    SolarTimeError,
    compute_apparent,
)
from time_tz import (  # noqa: E402
    BEIJING_STD_OFFSET,
    in_cn_dst_window,
    resolve_wall_pair,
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
                     window: str, reason: str, boundary: str) -> dict:
    # day 按交节日零点换柱，仍保留真实交节瞬间供起运复核。
    cutoff = instant if boundary == "instant" else datetime.combine(instant.date(), datetime.min.time())
    before = ganzhi_of(cutoff - timedelta(seconds=1), boundary=boundary)
    after = ganzhi_of(cutoff, boundary=boundary)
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


def _in_window(precision: str, dt: datetime, instant: datetime, *,
               approximate: bool = False) -> tuple[bool, str]:
    """四态不确定窗口判定；返回 (是否歧义, 窗口标签)。"""
    if precision == PRECISION_MINUTE:
        if approximate:
            return abs(dt - instant) <= timedelta(minutes=15), "±15min"
        return abs(dt - instant) <= timedelta(minutes=1), "±1min"
    if precision == PRECISION_BRANCH:
        # 代表时刻已是中点。沿用内核半开时辰，子时取同日 00 点段与 23 点段。
        same_branch = hour_branch_index(dt.hour, dt.minute) == hour_branch_index(instant.hour, instant.minute)
        return dt.date() == instant.date() and same_branch, "branch_2h"
    if precision == PRECISION_UNKNOWN:
        return instant.date() == dt.date(), "date"
    return False, "none"


def _boundary_ambiguities(dt: datetime | None, precision: str, boundary: str, *,
                          civil_dt: datetime | None = None, tz: str | tzinfo | None = None) -> list[dict]:
    """交节边界歧义清单（规格 §C）：仅在不确定时段覆盖交节瞬间时出候选，确定柱不置空。"""
    if dt is None:
        return []
    entries: list[dict] = []

    # 时辰、日期是用户给出的民用钟面区间。将交节瞬间折回当地比较，避免丢掉
    # 半小时时区的分钟、夏令时变化或跨日的子时。分钟输入直接比较物理瞬间。
    zone = tz if precision != PRECISION_MINUTE else None
    if isinstance(zone, str):
        zone = resolve_zone(zone)
    clock = civil_dt if zone and civil_dt is not None else dt
    # 起运的严格前节、后节都会跳过同刻。直接核对当年十二节，立春同时影响年月。
    for name, _, _ in TWELVE_JIE:
        term = qualified_term(dt.year, name)
        instant = term["instant"]
        approximate = term["precision"] == "approx_meeus"
        probes = [instant]
        if approximate and precision != PRECISION_MINUTE:
            margin = timedelta(minutes=15)
            probes.extend((instant - margin, instant + margin))
        elif term["in_table"] and boundary == "instant" and precision in (PRECISION_BRANCH, PRECISION_UNKNOWN):
            # 表内秒差可能跨时辰或当地午夜。主源优先，校核源只补候选，不移动换柱点。
            check_at = table_check_instant(dt.year, name)
            if check_at is not None and check_at != instant:
                probes.append(check_at)
        for source_time in probes:
            probe = source_time
            if zone:
                probe = probe.replace(tzinfo=BEIJING_STD_OFFSET).astimezone(zone).replace(tzinfo=None)
            hit, window = _in_window(precision, clock, probe, approximate=approximate)
            if hit:
                break
        else:
            continue
        check_only = not approximate and source_time != instant
        if check_only:
            interval = "时辰" if precision == PRECISION_BRANCH else "日期"
            note = f"交节主源与校核源跨越当地{interval}边界，仅校核源时刻落入所给{interval}，"
        if name == "立春":
            reason = ("表外年份交节时刻为 Meeus 回退近似（±15 分钟），年柱归属不确定。"
                      if approximate else "出生时刻与立春交节瞬间落在同一不确定窗口内，年柱归属存在两候选。")
            if check_only:
                reason = note + "年柱归属存在两候选。"
            entries.append(_ambiguity_entry(
                "year", name, instant, term["precision"], window, reason, boundary))
        reason = ("表外年份交节时刻为 Meeus 回退近似（±15 分钟），月柱归属不确定。"
                  if approximate else "出生时刻与该节交节瞬间落在同一不确定窗口内，月柱归属存在两候选。")
        if check_only:
            reason = note + "月柱归属存在两候选。"
        entries.append(_ambiguity_entry(
            "month", name, instant, term["precision"], window, reason, boundary))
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

    # 神煞／命身宫异常不再吞成空值：旧写法 `except Exception: []/{} 把任何计算失败
    # 变成「没有神煞」，读者分不清「无」与「算崩」（AGENTS.md §一.1：失败不得手动替代）。
    # 现在一律向上抛，由 CLI 报错退出；真无神煞时 shensha_of_chart 本来就返回空表。
    all_branches = [pillars[k]["branch"] for k in pillar_names if pillars[k]["branch"]]
    shensha = shensha_of_chart(
        day_stem,
        year_stem=pillars["year"]["stem"] or "",
        year_branch=pillars["year"]["branch"] or "",
        day_branch=pillars["day"]["branch"] or "",
        all_branches=all_branches,
    )

    ming_shen = {}
    if hour_gz:
        ming_shen = ming_shen_gong(
            pillars["year"]["stem"] or "",
            pillars["month"]["branch"] or "",
            pillars["hour"]["branch"] or "",
        )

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
    大运仅列顺逆和干支，交运日期与岁数留空）。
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
        "instant_dt": None,
        "local_dt": None,
    }
    # basis 键以赋值装配：避免被 basis 引注门的 AST 字典扫描误计为书证引注。
    ctx["basis"] = "civil"

    if lunar_active:
        if not args.lunar:
            raise InputRejected("农历模式须给 --lunar YYYY-M-D（例 --lunar 2024-1-1）")
        if args.datetime is not None or args.date is not None:
            raise InputRejected("农历 --lunar 与公历 --date、--datetime 只能选一项，时辰可用 --hour-branch")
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


def _check_solar_branch(norm, longitude, source_zone, local_zone, representative):
    """真太阳时只在整个输入时辰落到同一天、同一时支时采用代表值。"""
    def key(dt):
        return dt.date(), EARTHLY_BRANCHES[hour_branch_index(dt.hour, dt.minute)]

    choices = {}
    minute = timedelta(minutes=1)
    for wall, end in civil_branch_windows(norm.dt):
        while wall < end:
            # 分钟格的两端都看，避免遗漏均时差造成的非整分换柱。跳时空档
            # 经 UTC 往返排除，回拨重复钟面保留两个物理瞬间。
            for probe in (wall, wall + minute - timedelta.resolution):
                for fold in (0, 1):
                    instant = probe.replace(tzinfo=source_zone, fold=fold).astimezone(timezone.utc)
                    back = instant.astimezone(source_zone)
                    if back.replace(tzinfo=None) != probe or back.fold != fold:
                        continue
                    local = instant.astimezone(local_zone)
                    dst = local.dst() or timedelta(0)
                    standard = local.replace(tzinfo=None) - dst
                    offset = (local.utcoffset() - dst).total_seconds() / 3600
                    apparent = compute_apparent(standard, longitude, offset).apparent_dt
                    choices[key(apparent)] = None
            wall += minute
    if list(choices) == [key(representative)]:
        return
    labels = "、".join(f"{day} {branch}时" for day, branch in choices)
    message = (f"所给时辰校正为真太阳时后涉及{labels}，无法唯一确定日时柱。"
               if labels else "所给时辰在当地钟面不存在。")
    message += "请补充出生地的公历日期、具体时分和时区。"
    status = build_input_status(norm)
    status.update(requires_confirmation=True, representative_time=None,
                  candidates=list(dict.fromkeys(branch for _, branch in choices)))
    status["warnings"] = [w for w in status["warnings"] if w["code"] != "time_approximate"]
    status["warnings"].append(make_warning("time_approximate", message=message, allow_continue=False,
                                           affected_fields=["pillars.day", "pillars.hour"]))
    raise InputRejected(message, payload={
        "discipline": "bazi", "input_status": status,
        "error": {"code": "pending_supplement", "title": "需补充出生时分", "message": message},
    })


def _finalize_context(ctx: dict, norm: NormalizedInput, longitude: float | None,
                      utc_offset: float | None) -> None:
    """民用时刻归一后：按 IANA 时区或固定标准偏移拆出双轴时间戳，再做真太阳时校正。

    双轴冻结口径（本批）：
    - instant 轴（UTC 物理瞬间折北京墙钟）：年柱／月柱／交节判定／大运起运岁；
    - local 轴（出生地标准时，扣 DST）：日柱／时柱；真太阳时只在 local 轴上校正。
    ``norm.dt`` 保留用户输入钟面，不折成北京；柱位分流在 ``_build_context``。
    """
    std_offset_hours = utc_offset
    if ctx.get("tz") or utc_offset is not None:
        if utc_offset is not None:
            if not OFFSET_RANGE[0] <= utc_offset <= OFFSET_RANGE[1]:
                raise InputRejected(f"时区偏移 {utc_offset} 越出范围 {OFFSET_RANGE}")
            # 明示标准时不推测夏令时。用同一双轴算法保留物理瞬间与当地钟面。
            zi = timezone(timedelta(hours=utc_offset))
            if norm.dt is not None and in_cn_dst_window(norm.dt) and abs(utc_offset - 8) < 1e-9:
                ctx["warnings"].append({
                    "code": "dst_review_cn",
                    "message": "出生时刻落在中国 1986–1991 夏令时窗口内；给定偏移为标准时偏移，"
                               "未扣除历史夏令时，请复核是否需回拨一小时。"})
        else:
            try:
                zi = resolve_zone(ctx["tz"])
            except Exception as exc:
                raise InputRejected(f"无法解析 IANA 时区 {ctx['tz']!r}：{exc}") from exc
        ctx["civil_zone"] = zi
        if norm.dt is not None:
            if ctx.get("calendar") == "lunar":
                # 农历日按中国民用日（北京日历）解释：rep 时刻先锚为北京民用时刻，
                # 再折物理瞬间与出生地标准时；本地日与中国民用日跨日时在 _build_context
                # 发 lunar_date_base_mismatch。
                bj_zi = resolve_zone("Asia/Shanghai") if ctx.get("tz") else BEIJING_STD_OFFSET
                aware_bj = norm.dt.replace(tzinfo=bj_zi)
                instant_utc = aware_bj.astimezone(timezone.utc).replace(tzinfo=None)
                local_aware = instant_utc.replace(tzinfo=timezone.utc).astimezone(zi)
                dst = local_aware.dst() or timedelta(0)
                local_std = (local_aware - dst).replace(tzinfo=None)
                utc_off = local_aware.utcoffset() or timedelta(0)
                std_off = utc_off - dst
                ctx["instant_dt"] = norm.dt
                ctx["local_dt"] = local_std
                ctx["time_base"] = {
                    "tz": ctx["tz"],
                    "utcoffset_min": int(round(utc_off.total_seconds() / 60.0)),
                    "dst_min": int(round(dst.total_seconds() / 60.0)),
                    "standard_offset_min": int(round(std_off.total_seconds() / 60.0)),
                    "instant_utc": instant_utc.strftime("%Y-%m-%d %H:%M:%S"),
                    "local_standard_datetime": local_std.strftime("%Y-%m-%d %H:%M"),
                    "instant_beijing_datetime": norm.dt.strftime("%Y-%m-%d %H:%M"),
                }
                std_offset_hours = std_off.total_seconds() / 3600.0
                if int(round(dst.total_seconds() / 60.0)) > 0:
                    ctx["warnings"].append({
                        "code": "dst_normalized",
                        "message": f"当地历史夏令时已回拨 {int(round(dst.total_seconds() / 60.0))} 分钟为标准时；柱位按标准时定。"})
            else:
                res = resolve_wall_pair(norm.dt, zi)
                norm.standard_offset_min = res["standard_offset_min"]
                ctx["instant_dt"] = res["beijing_wall"]
                ctx["local_dt"] = res["local_standard"]
                ctx["time_base"] = {
                    "tz": ctx["tz"],
                    "utcoffset_min": res["utcoffset_min"],
                    "dst_min": res["dst_min"],
                    "standard_offset_min": res["standard_offset_min"],
                    "instant_utc": res["utc_instant"].strftime("%Y-%m-%d %H:%M:%S"),
                    "local_standard_datetime": res["local_standard"].strftime("%Y-%m-%d %H:%M"),
                    "instant_beijing_datetime": res["beijing_wall"].strftime("%Y-%m-%d %H:%M"),
                }
                if utc_offset is None:
                    std_offset_hours = res["standard_offset_min"] / 60.0
                if res["dst_min"] > 0:
                    ctx["warnings"].append({
                        "code": "dst_normalized",
                        "message": f"当地历史夏令时已回拨 {res['dst_min']} 分钟为标准时；柱位按标准时定。"})
                fold = res.get("fold_state")
                if fold:
                    # 钟面落在 DST 切换处：重复／不存在。柱位仍按 fold=0（第一次出现），
                    # 但把两候选如实登记，不静默取一边（AGENTS.md §一.3）。
                    ctx["time_base"]["dst_fold"] = fold
                    kind_cn = "重复出现两次" if fold["kind"] == "repeated" else "在当地不存在"
                    ctx["warnings"].append({
                        "code": "dst_wall_ambiguous",
                        "message": f"出生钟面落在夏令时切换处（{kind_cn}）；已按第一次出现取值，"
                                   "time_base.dst_fold 给出两候选，请复核实际时刻。"})
        else:
            fixed = utc_offset * 60 if utc_offset is not None else None
            ctx["time_base"] = {"tz": ctx["tz"], "utcoffset_min": fixed,
                                "dst_min": 0 if fixed is not None else None, "standard_offset_min": fixed,
                                "instant_utc": None, "local_standard_datetime": None,
                                "instant_beijing_datetime": None}

    if ctx["basis"] != "apparent_solar":
        return
    if norm.dt is None:
        ctx["true_sun"] = {"enabled": True,
                           "note": "时辰未知，无可校正时刻；未产出时柱"}
        ctx["warnings"].append({
            "code": "true_sun_no_time",
            "message": "时辰未知，真太阳时无时刻可校正；盘面仍按受限读法"})
        return
    local_for_sun = ctx["local_dt"] or norm.dt
    try:
        ts = compute_apparent(local_for_sun, longitude, std_offset_hours)
        if norm.precision == PRECISION_BRANCH:
            source = bj_zi if ctx["calendar"] == "lunar" else zi
            _check_solar_branch(norm, longitude, source, zi, ts.apparent_dt)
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
    """非默认路径（农历／真太阳时／时区）的盘面构建；默认路径不走这里。

    双轴口径：年／月柱与交节判定取 instant 轴（``instant_dt``，物理瞬间折北京墙钟）；
    日／时柱取 local 轴（``local_dt`` 出生地标准时；真太阳时只校正 local 轴）。
    """
    boundary = norm.boundary
    instant_dt = ctx.get("instant_dt") or norm.dt
    local_dt = ctx.get("local_dt") or norm.dt
    # 公历钟面属于出生地，农历日期和时支按中国民用日登记。
    civil_zone = ctx.get("civil_zone") if ctx["calendar"] == "solar" else None

    if norm.precision == PRECISION_UNKNOWN:
        d = date.fromisoformat(norm.birth_date)
        probe_local = datetime(d.year, d.month, d.day, 0, 0)
        if civil_zone:
            # 仅给日期：本地 00:00 折物理瞬间，再回算北京墙钟供 instant 轴探测。
            instant_probe = resolve_wall_pair(probe_local, civil_zone)["beijing_wall"]
        else:
            instant_probe = probe_local
        mi = ganzhi_of(instant_probe, boundary=boundary)
        ml = ganzhi_of(probe_local, boundary=boundary)
        out = _build_from_gzs(
            mi.year_ganzhi, mi.month_ganzhi, ml.day_ganzhi, "",
            {"datetime": norm.birth_date, "gender": gender, "longitude": longitude,
             "question": question, "datetime_source": "date"},
            moment_info=None,
            boundary=boundary,
        )
        ambiguities = _boundary_ambiguities(instant_probe, norm.precision, boundary,
                                            civil_dt=probe_local, tz=civil_zone)
        out["calendar_policy"]["boundary_ambiguities"] = ambiguities
        out["calendar_policy"]["boundary_certainty"] = (
            "ambiguous" if ambiguities else "certain")
    else:
        mi = ganzhi_of(instant_dt, boundary=boundary)
        local_work = ctx["apparent_dt"] or local_dt
        ml = ganzhi_of(local_work, boundary=boundary)
        norm.hour_branch = ml.hour_ganzhi[1] if ml.hour_ganzhi else norm.hour_branch
        source = "datetime" if norm.precision == PRECISION_MINUTE else "hour_branch"
        echo = norm.dt.strftime("%Y-%m-%d %H:%M") if norm.dt else ""
        if ctx.get("tz"):
            echo = f"{echo} {ctx['tz']}"
        out = _build_from_gzs(
            mi.year_ganzhi, mi.month_ganzhi, ml.day_ganzhi, ml.hour_ganzhi,
            {"datetime": echo, "gender": gender, "longitude": longitude,
             "question": question, "datetime_source": source},
            moment_info=_moment_info(mi),
            boundary=boundary,
        )
        ambiguities = _boundary_ambiguities(instant_dt, norm.precision, boundary, civil_dt=norm.dt,
                                            tz=civil_zone)
        out["calendar_policy"]["boundary_ambiguities"] = ambiguities
        out["calendar_policy"]["boundary_certainty"] = (
            "ambiguous" if ambiguities else "certain")

    # 农历海外归属：农历日按中国民用日（北京日历）解释；出生地本地日与之跨日时显式
    # 警告并同时给出两日，不默默按北京时间套海外本地生日。
    if ctx.get("calendar") == "lunar" and ctx.get("civil_zone"):
        civil = ctx.get("civil_date")
        local_ref = probe_local if norm.precision == PRECISION_UNKNOWN else (
            ctx.get("local_dt") or norm.dt)
        local_d = local_ref.date() if local_ref else None
        if civil is not None and local_d is not None and local_d != civil:
            ctx["lunar"]["birth_local_date"] = local_d.isoformat()
            ctx["warnings"].append({
                "code": "lunar_date_base_mismatch",
                "message": f"农历日按中国民用日解释为 {civil.isoformat()}；出生地本地日为 "
                           f"{local_d.isoformat()}，两地相差 1 日；日／时柱按出生地本地日，"
                           "年／月柱按物理瞬间，请核对出生地与历法口径。"})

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
