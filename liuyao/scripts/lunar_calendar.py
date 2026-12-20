# -*- coding: utf-8 -*-
"""农历（阴阳合历）→ 民用公历日期转换（纯离线、纯机械，不联网、不心算）。

数据与编码
----------
年表内嵌于 ``data/lunar/lunar_table.json``：每月位长（1=30 天大月／0=29 天小月）、
闰月位、闰月日数、各年春节所在公历月日。表来源与许可证见同目录 ``ATTRIBUTION.md``
与 ``LICENSE-cnlunar-MIT``。本模块只做表驱动的累加换算，不包含任何象数/吉凶判断。

支持范围：农历 1901-01-01 … 2099-12-31（以年表实际在册年份为准）。超出范围一律
:class:`LunarInputError`（``LUNAR_OUT_OF_RANGE``），不猜测、不外延。

错误码（chart 段一律 rc=2，不落盘）：

- ``LUNAR_MALFORMED``      月/日越出 1..12 / 1..30 的格式层范围；
- ``LUNAR_OUT_OF_RANGE``   年份不在在册范围；
- ``LUNAR_DAY_INVALID``   该日在当月不存在（日 > 当月长度，或遍历不到目标月）；
- ``LUNAR_NOT_A_LEAP``    ``--leap`` 标在一个非闰月上；
- ``LUNAR_AMBIGUOUS``     该年该月有闰月，用户未给闰月标志（歧义，拒绝而非猜）。
"""
from __future__ import annotations

import json
from datetime import date, timedelta
from pathlib import Path

_TABLE_PATH = Path(__file__).resolve().parent.parent / "data" / "lunar" / "lunar_table.json"


class LunarInputError(ValueError):
    """农历输入不可用；``code`` 供上层点名与机读回执。"""

    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code
        self.message = message


def _load_table() -> dict:
    return json.loads(_TABLE_PATH.read_text(encoding="utf-8"))


_TABLE = _load_table()
START_YEAR: int = int(_TABLE["start_year"])
END_YEAR: int = int(_TABLE["end_year"])
_BITS = _TABLE["bits"]
_LEAP_MONTH_BIT = int(_BITS["leap_month"])
_LEAP_DAY_BIT = int(_BITS["leap_day"])


def support_range() -> str:
    return f"农历 {START_YEAR}-01-01 … {END_YEAR}-12-31"


def table_version() -> str:
    return str(_TABLE.get("table_version", "lunar-table-unknown"))


def _year_record(year: int) -> tuple[int, int]:
    idx = year - START_YEAR
    if not (0 <= idx < len(_TABLE["month_data"])):
        raise LunarInputError(
            "LUNAR_OUT_OF_RANGE",
            f"农历 {year} 年不在支持范围（{support_range()}）；请改用公历输入",
        )
    return int(_TABLE["month_data"][idx], 16), int(_TABLE["new_year_list"][idx], 16)


def leap_month_of(year: int) -> int:
    """该年闰月序（1..12）；无闰月返回 0。"""
    data, _ = _year_record(year)
    return (data >> _LEAP_MONTH_BIT) & 0xF


def _month_days(data: int, month: int, leap: bool) -> int:
    if leap:
        return 30 if (data >> _LEAP_DAY_BIT) & 0x1 else 29
    return 30 if (data >> (month - 1)) & 0x1 else 29


def _ordered_months(year: int, leap_month: int) -> list[tuple[int, bool]]:
    """历月顺序：正常月 1..12；闰月紧接其所闰之正常月之后。"""
    order: list[tuple[int, bool]] = []
    for nm in range(1, 13):
        order.append((nm, False))
        if nm == leap_month:
            order.append((nm, True))
    return order


def convert_lunar_to_solar(year: int, month: int, day: int, leap: bool = False,
                           *, allow_plain_in_leap_month: bool = False) -> date:
    """农历日期 → 民用公历日期（纯日期；时刻由上层另行装配）。

    仅做历法换算，不校验时辰/性别；非法输入抛 :class:`LunarInputError`。
    传统节日固定取平月（如五月初五）；``allow_plain_in_leap_month=True`` 仅供这类
    已知取平月的调用方使用，避免把闰月歧义误套到节日上。
    """
    if not (1 <= month <= 12):
        raise LunarInputError("LUNAR_MALFORMED", f"农历月份应在 1..12，收到 {month}")
    if not (1 <= day <= 30):
        raise LunarInputError("LUNAR_MALFORMED", f"农历日应在 1..30，收到 {day}")

    data, new_year_code = _year_record(year)
    leap_month = leap_month_of(year)

    if leap and leap_month != month:
        raise LunarInputError(
            "LUNAR_NOT_A_LEAP",
            f"农历 {year} 年的闰月是闰{month_cn(leap_month)}，不是闰{month_cn(month)}；"
            "请核对闰月标志",
        )
    if (not leap) and leap_month == month and not allow_plain_in_leap_month:
        raise LunarInputError(
            "LUNAR_AMBIGUOUS",
            f"农历 {year} 年闰{month_cn(month)}：平月与闰月同名，必须用 --leap 明示闰月；"
            "若指平月，请改用转换后的公历日期输入",
        )

    ny_month = (new_year_code >> 5) & 0x3
    ny_day = new_year_code & 0x1F
    new_year = date(year, ny_month, ny_day)

    accumulated = 0
    for nm, is_leap in _ordered_months(year, leap_month):
        days = _month_days(data, nm, is_leap)
        if (nm, is_leap) == (month, leap):
            if day > days:
                raise LunarInputError(
                    "LUNAR_DAY_INVALID",
                    f"农历 {year}-{month}-{day}{'（闰）' if leap else ''} 不存在："
                    f"该月仅 {days} 天",
                )
            return new_year + timedelta(days=accumulated + day - 1)
        accumulated += days

    raise LunarInputError("LUNAR_DAY_INVALID", f"农历 {year}-{month}-{month} 月份遍历不到目标月")


def month_cn(month: int) -> str:
    names = ("正", "二", "三", "四", "五", "六", "七", "八", "九", "十", "冬", "腊")
    return names[month - 1] if 1 <= month <= 12 else str(month)
