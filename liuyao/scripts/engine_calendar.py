# -*- coding: utf-8 -*-
"""六爻引擎历法：干支历推算（年/月/日/时干支）与时辰、子时换算。聚合入口见 engine.py。

口径边界（SKILL.md「时间输入口径」）：六爻只按公历时刻起卦，**不做真太阳时校正、
不做农历换算**；旧版本文件的 `apply_true_solar_time` 弱实现（标准经线写死 120°、
`int()` 截断、跨日只模 1440 不翻日辰、无入参校验）已随 2026-11-24 技术修复删除，
真太阳时是八字排四柱专用能力，两科零耦合。
"""

import os as _ks_os, sys as _ks_sys   # 内核定位规则只在 kernel_path.py 一份实现

_ks_d = _ks_os.path.dirname(_ks_os.path.abspath(__file__))

if _ks_d not in _ks_sys.path:
    _ks_sys.path.insert(0, _ks_d)

from kernel_path import ensure_kernel_on_path as _ensure_kernel, kernel_dir

_ensure_kernel(__file__)

import os
import sys
from datetime import datetime, timedelta


def _load_ganzhi_kernel():
    """定位并导入历法内核。找不到时明确报错，绝不退回近似算法。"""
    try:
        from yishu_core import ganzhi_calendar as _gc  # 已安装为包
        return _gc
    except ImportError:
        pass
    core_dir = kernel_dir(__file__)
    if not (core_dir / "yishu_core").is_dir():
        raise RuntimeError(f"缺少历法内核目录：{core_dir / 'yishu_core'}")
    if str(core_dir) not in sys.path:
        sys.path.insert(0, str(core_dir))
    from yishu_core import ganzhi_calendar as _gc
    return _gc


_GANZHI = _load_ganzhi_kernel()


GANZHI_BOUNDARY = os.environ.get("YI_GANZHI_BOUNDARY", "day")


def _noon(year, month, day):
    return datetime(year, month, day, 12, 0)


def get_year_stem_branch(year, month=0, day=0):
    """年干支。以立春为年界：未过立春仍作前一年。"""
    if month > 0 and day > 0:
        dt = _noon(year, month, day)
    else:
        dt = _noon(year, 6, 15)  # 未给月日 → 取年中，必在立春之后
    return _GANZHI.ganzhi_of(dt, boundary=GANZHI_BOUNDARY).year_ganzhi


def get_month_stem_branch(year, month, day):
    """月干支。以十二节定月支，五虎遁定月干。"""
    return _GANZHI.ganzhi_of(_noon(year, month, day), boundary=GANZHI_BOUNDARY).month_ganzhi


def get_day_stem_branch(year, month, day):
    """日干支。由儒略日数直接取模，不查表、无累积误差。"""
    return _GANZHI.day_ganzhi_of(year, month, day)


def get_hour_stem_branch(day_stem, hour):
    """时干支。五鼠遁，日干 + 时辰地支。"""
    return _GANZHI.hour_ganzhi_of(day_stem, hour)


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
    early/late 旗标全部静默失效（23:30 起卦三种口径输出完全一致）。
    现参数真实生效：late 采"23 点换日"一派。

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
        # 23:00 换日派：夜子时已入翌日之日辰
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

