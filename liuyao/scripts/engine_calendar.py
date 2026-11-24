# -*- coding: utf-8 -*-
"""六爻干支历装排（节气边界口径，时间边界正确性批）。

年柱／月柱默认按**交节瞬间**（``boundary="instant"``）判定：年柱边界＝立春交节瞬间，
月柱边界＝十二月「节」交节瞬间；占卦时刻的 hour/minute 真实参与判定，不再用当日
12:00 正午作代理。``boundary="day"``（交节日整日切换）**无古籍明文**，属排盘软件
惯例，须由调用方显式选用并挂 ``boundary_day_no_source`` 告警（见 ``references/api_spec.md``）。

日辰按 JDN 取模、夜子（23:00 后）属当日；旬空随日柱；六神随日干；时柱五鼠遁随
hour——粒度与依据见 ``liuyao/SKILL.md`` 与 ``references/api_spec.md``（底本未立
子初／子正条文，此为现状如实登记，不是立法依据）。

本模块只做机械排盘；象数解读归 LLM（AGENTS.md §一.1）。
"""
from __future__ import annotations

import os
import sys
from datetime import datetime, timedelta
from pathlib import Path

from kernel_path import kernel_dir

for _p in (str(Path(__file__).resolve().parent), str(kernel_dir(__file__))):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from yishu_core.ganzhi_calendar import (  # noqa: E402
    TWELVE_JIE,
    ganzhi_of,
    qualified_term,
)

SOLAR_TERMS_JIE = {name for name, _, _ in TWELVE_JIE}

_BOUNDARIES = {"instant", "day"}
_DEFAULT_BOUNDARY = "instant"

# 输入精度态（规格 §C 四态在六爻侧的对应）：
#   minute  精确到分钟（CLI --datetime 带 HH:MM）
#   branch  仅知时辰（--hour／--hour-branch；分钟未知）
#   date    仅知日期（案例无时辰，锚点按正午合成；book 不载时刻）
#   unknown 完全未知（与 date 同窗口：当日全天）
_CERTAINTIES = {"minute", "branch", "date", "unknown"}


def _env_boundary() -> str:
    raw = os.environ.get("YI_GANZHI_BOUNDARY", "").strip().lower()
    return raw if raw in _BOUNDARIES else _DEFAULT_BOUNDARY


def _resolve_boundary(boundary: str | None) -> str:
    bd = (boundary or _env_boundary()).strip().lower()
    if bd not in _BOUNDARIES:
        raise ValueError(f"boundary 须为 instant／day，实得 {boundary!r}")
    return bd


def _resolve_certainty(certainty: str | None) -> str:
    ct = (certainty or "minute").strip().lower()
    if ct not in _CERTAINTIES:
        raise ValueError(f"certainty 须为 minute／branch／date／unknown，实得 {certainty!r}")
    return "date" if ct == "unknown" else ct


def resolve_moment(year: int, month: int, day: int, hour: int = 12,
                   minute: int = 0, boundary: str | None = None):
    """真实时刻（hour/minute）参与年／月柱判定，返回内核 ``GanzhiMoment``。

    不再用当日 12:00 正午代理：instant 口径下交节瞬间前后各一分钟即分属两年／月。
    """
    bd = _resolve_boundary(boundary)
    dt = datetime(year, month, day, hour or 0, minute or 0)
    return ganzhi_of(dt, boundary=bd)


def get_year_stem_branch(year, month=0, day=0, hour=12, minute=0, boundary=None):
    """年柱干支（立春交节瞬间分年；instant 为默认口径）。"""
    return resolve_moment(year, month, day, hour, minute, boundary).year_ganzhi


def get_month_stem_branch(year, month, day, hour=12, minute=0, boundary=None):
    """月柱干支（十二月「节」交节瞬间分月；instant 为默认口径）。"""
    return resolve_moment(year, month, day, hour, minute, boundary).month_ganzhi


def get_day_stem_branch(year, month, day, hour=12, minute=0, boundary=None):
    """日柱干支：JDN 取模、夜子属当日（与节气边界口径无关）。"""
    return resolve_moment(year, month, day, hour, minute, boundary).day_ganzhi


def get_hour_stem_branch(day_stem, hour, minute=0):
    """时柱干支：五鼠遁，随日干与时辰。"""
    from yishu_core.ganzhi_calendar import hour_ganzhi_of

    return hour_ganzhi_of(day_stem, hour, minute)


# ── 交节歧义（规格 §C：不确定窗口内含交节瞬间 → 显式标歧义，禁止静默取一边）──

def _in_window(certainty: str, dt: datetime, instant: datetime) -> tuple[bool, str]:
    """交节瞬间是否落在该输入精度的不确定窗口内。返回 (是否命中, 窗口标签)。"""
    if certainty == "minute":
        return abs((dt - instant).total_seconds()) <= 60.0, "minute ±1min"
    if certainty == "branch":
        rep = dt.replace(minute=0, second=0) + timedelta(minutes=30)
        lo, hi = rep - timedelta(minutes=60), rep + timedelta(minutes=60)
        return lo <= instant <= hi, "branch 2h"
    # date／unknown：当日全天
    return instant.date() == dt.date(), "date 当日"


def _reason(certainty: str, kind: str, approx: bool) -> str:
    if approx:
        return ("节气时刻为表外年份 Meeus 截断式近似（±15 分钟），"
                f"{'年柱' if kind == 'year' else '月建'}边界归属按不确定处理。")
    if certainty == "minute":
        return f"占卦时刻距交节瞬间不足 1 分钟，{'年柱' if kind == 'year' else '月建'}归属随精确时刻翻转。"
    if certainty == "branch":
        return (f"占卦时刻仅知时辰，交节瞬间落在该时辰两小时窗内，"
                f"{'年柱' if kind == 'year' else '月建'}归属存在两候选。")
    return (f"占卦时刻仅知日期，交节瞬间落在当日，"
            f"{'年柱' if kind == 'year' else '月建'}归属存在两候选。")


def _candidates(instant: datetime, boundary: str, kind: str) -> dict:
    before = ganzhi_of(instant - timedelta(seconds=1), boundary=boundary)
    after = ganzhi_of(instant + timedelta(seconds=1), boundary=boundary)
    field = "year_ganzhi" if kind == "year" else "month_ganzhi"
    return {"before": {"ganzhi": getattr(before, field)},
            "after": {"ganzhi": getattr(after, field)}}


def _next_jie(dt: datetime) -> tuple[str, datetime, str] | None:
    """dt 之后最近的一个「节」（用于月建下一候选边界；表内时刻优先）。"""
    best: tuple[str, datetime, str] | None = None
    for y in (dt.year, dt.year + 1):
        for name, _, _ in TWELVE_JIE:
            q = qualified_term(y, name)
            inst = q["instant"]
            if inst > dt and (best is None or inst < best[1]):
                best = (name, inst, q["precision"])
    return best


def boundary_ambiguities(dt: datetime, certainty: str | None, boundary: str,
                         moment=None) -> list[dict]:
    """交节瞬间落在不确定窗口内的年／月柱歧义条目。

    每条给出 ``kind``／``fields``／``term``／``instant``／``precision``／``window``／
    ``reason``／``candidates``（before／after 两候选干支）。已确定的柱不置空；本层
    不跑全套候选盘派生（与八字批同口径）。
    """
    bd = _resolve_boundary(boundary)
    ct = _resolve_certainty(certainty)
    if moment is None:
        moment = resolve_moment(dt.year, dt.month, dt.day, dt.hour, dt.minute, bd)
    approx = moment.solar_term_precision == "approx_meeus"
    out: list[dict] = []

    # 年柱边界：本年立春。
    ly = qualified_term(dt.year, "立春")
    hit, win = _in_window(ct, dt, ly["instant"])
    if hit or approx:
        out.append({
            "kind": "year",
            "fields": ["year"],
            "term": "立春",
            "instant": ly["instant"].strftime("%Y-%m-%d %H:%M:%S"),
            "precision": ly["precision"],
            "window": win,
            "reason": _reason(ct, "year", approx),
            "candidates": _candidates(ly["instant"], bd, "year"),
        })

    # 月建边界：当前所据之节（moment.month_of_jie）与下一节。
    # 机械比较一律用内核返回的秒精度 datetime 对象，不回解析展示字符串（字符串可能截断到分钟）。
    prev_name = moment.month_of_jie
    prev_q = qualified_term(dt.year, prev_name)
    prev_inst = getattr(moment, "month_jie_dt", None)
    if prev_inst is None:
        prev_inst = prev_q["instant"]
    hit, win = _in_window(ct, dt, prev_inst)
    if hit or approx:
        out.append({
            "kind": "month",
            "fields": ["month"],
            "term": prev_name,
            "instant": prev_inst.strftime("%Y-%m-%d %H:%M:%S"),
            "precision": prev_q["precision"],
            "window": win,
            "reason": _reason(ct, "month", approx),
            "candidates": _candidates(prev_inst, bd, "month"),
        })
    nxt = _next_jie(dt)
    if nxt:
        next_name, next_inst, next_prec = nxt
        hit, win = _in_window(ct, dt, next_inst)
        if hit or approx:
            out.append({
                "kind": "month",
                "fields": ["month"],
                "term": next_name,
                "instant": next_inst.strftime("%Y-%m-%d %H:%M:%S"),
                "precision": next_prec,
                "window": win,
                "reason": _reason(ct, "month", approx),
                "candidates": _candidates(next_inst, bd, "month"),
            })
    return out


def handle_zi_hour(hour, minute, year, month, day, zi_hour_type=None):
    """子时（夜子／晨子）判定。

    默认口径（zi_hour_type=None）：日辰以当日历日为准，夜子时不作次日。
      - 夜子时 23:00–23:59 → 日柱用当日
      - 晨子时 00:00–00:59 → 日柱用当日

    流派显式口径（`--zi-hour-type`，须显式指定，不默认生效）：
      - "late"（23:00 换日派）：夜子时 23:00–23:59 → 日柱取**翌日**；
        晨子时 00:00–00:59 仍用当日（该派日子起于昨 23:00，
        今日 00:00–01:00 本就属于今日之日辰，不得再推一天）。
      - "early"（00:00 换日派）：夜子/晨子均用当日——与默认口径日柱相同，
        区别只在记录流派标签；两派的实测分歧点只在 23 点段。

    历史缺陷（2026-09-22 修）：旧实现在 hour == 0 时返回**翌日**日柱，
    等于把 00:00–01:00 起的所有卦的日辰推后一天——任何流派都不持此说。
    历史缺陷（2026-10-09 修）：`--zi-hour-type` 曾在本函数**无对应参数**，
    chart.py 带 kwarg 调用必抛 TypeError 被就地吞掉回退默认口径，
    early/late 旗标全部静默失效。现参数真实生效：late 采"23 点换日"一派。

    Returns:
        dict（含 type/school/shichen/day_* 与说明），非子时返回 None
    """
    base_date = datetime(year, month, day)

    if hour == 23:
        zi_type, label = "night_zi", "夜子时(23:00-00:00)"
    elif hour == 0:
        zi_type, label = "morning_zi", "晨子时(00:00-01:00)"
    else:
        return None

    school = zi_hour_type or "default"
    pillar_date = base_date
    if zi_hour_type == "late" and hour == 23:
        pillar_date = base_date + timedelta(days=1)
        day_note = f"日柱取{pillar_date.strftime('%Y-%m-%d')}（23点换日派）"
    elif zi_hour_type == "early":
        day_note = f"{base_date.strftime('%Y-%m-%d')}日{label.split('(')[0]}，日柱用当日（00点换日派）"
    else:
        day_note = f"{base_date.strftime('%Y-%m-%d')}日子时，日柱用当日"
    if zi_hour_type == "late" and hour == 0:
        day_note = f"{base_date.strftime('%Y-%m-%d')}日子时，日柱用当日（23点换日派：晨子时属当日，不再推一天）"

    return {
        "type": zi_type,
        "school": school,
        "shichen": "子",
        "day_date": pillar_date,
        "day_year": pillar_date.year,
        "day_month": pillar_date.month,
        "day_day": pillar_date.day,
        "description": f"{label}，{day_note}",
    }


def _instant_str(dt: datetime | None, fallback: str) -> str:
    """秒精度展示串；内核原始对象缺失时回退展示串（旧分钟口径）。"""
    if dt is None:
        return fallback
    return dt.strftime("%Y-%m-%d %H:%M:%S")


def moment_info(moment) -> dict:
    """内核交节元数据透传块（精度、近似回退、所据之节；不复制断语）。

    展示时刻取内核秒精度原始对象；机械判断不回解析本块字符串。
    """
    return {
        "month_of_jie": moment.month_of_jie,
        "month_jie_instant": _instant_str(getattr(moment, "month_jie_dt", None),
                                          moment.month_jie_instant),
        "li_chun_instant": _instant_str(getattr(moment, "li_chun_dt", None),
                                        moment.li_chun_instant),
        "day_of_jie": moment.day_of_jie,
        "near_midnight": moment.near_midnight,
        "solar_term_precision": moment.solar_term_precision,
        "solar_term_warning": moment.solar_term_warning,
    }
