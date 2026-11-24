# -*- coding: utf-8 -*-
"""IANA 时区与历史 DST 归一（时间边界正确性批 · 规格 §D）。

口径：
- ``--tz <IANA>``：本地民用钟面 → 经 zoneinfo 求 utcoffset/dst → **先回拨为当地标准时**
  （剔除历史夏令时），再换算到北京标准时进入干支；输出 ``time_base`` 记录
  tz／utcoffset_min／dst_min／standard_offset_min。
- 夏令时生效时发 ``dst_normalized`` 警告（已回拨 N 分钟）；柱位按标准时定。
- ``--utc-offset`` 语义明确为**标准时偏移（不含 DST）**；中国 1986-05-04 …
  1991-09-15 夏令时窗口内仍给偏移 8 时只发 ``dst_review_cn`` 警告，不改柱。
- 真太阳时标准经线按**标准时偏移**×15°，不得用夏令时偏移（规格 §D）。

离线：随包 pure-python ``tzdata`` 解在 ``data/runtime_tz/``（Apache-2.0；IANA 时区库
属 public domain，见 ATTRIBUTION）；本模块把该目录挂上 sys.path，不依赖系统 tzdata。
"""
from __future__ import annotations

import sys
import warnings as _py_warnings
from datetime import datetime, timedelta, timezone
from pathlib import Path

_DATA = Path(__file__).resolve().parent.parent / "data"
_TZDATA_PARENT = _DATA / "runtime_tz"

#: 中国 1986–1991 夏令时总窗口（六个年度区间的并集外包络；规格 §D：只警告不改柱）。
CN_DST_WINDOW_START = datetime(1986, 5, 4)
CN_DST_WINDOW_END = datetime(1991, 9, 15, 23, 59)
BEIJING_STD_OFFSET = timezone(timedelta(hours=8))

_TZDATA_ON_PATH = False


def _ensure_tzdata_on_path() -> None:
    global _TZDATA_ON_PATH
    if _TZDATA_ON_PATH:
        return
    parent = str(_TZDATA_PARENT)
    if parent not in sys.path:
        sys.path.insert(0, parent)
    _TZDATA_ON_PATH = True


def resolve_zone(name: str):
    """按 IANA 名取 ZoneInfo；查不到抛 ZoneInfoNotFoundError（调用方 rc=2）。"""
    _ensure_tzdata_on_path()
    from zoneinfo import ZoneInfo

    return ZoneInfo(name)


def normalize_to_beijing(dt: datetime, zi) -> dict:
    """本地民用 naive 时刻 → 北京标准时 naive + 时区/DST 口径记录。

    返回 ``{beijing_dt, utcoffset_min, dst_min, standard_offset_min, dst_minutes_back}``。
    """
    aware = dt.replace(tzinfo=zi)
    utc_off = aware.utcoffset() or timedelta(0)
    dst = aware.dst() or timedelta(0)
    std_off = utc_off - dst
    dst_minutes_back = int(round(dst.total_seconds() / 60.0))
    # 民用标准本地时间 = 民用钟面 − 夏令时增量；再换算到北京标准时。
    standard_local = aware - dst
    beijing = standard_local + (BEIJING_STD_OFFSET.utcoffset(None) - std_off)
    return {
        "beijing_dt": beijing.replace(tzinfo=None),
        "utcoffset_min": int(round(utc_off.total_seconds() / 60.0)),
        "dst_min": dst_minutes_back,
        "standard_offset_min": int(round(std_off.total_seconds() / 60.0)),
        "dst_minutes_back": dst_minutes_back,
    }


def in_cn_dst_window(dt: datetime) -> bool:
    """是否落在中国 1986–1991 夏令时外包络窗口内（仅用于复核警告，不翻柱）。"""
    return CN_DST_WINDOW_START <= dt.replace(tzinfo=None) <= CN_DST_WINDOW_END
