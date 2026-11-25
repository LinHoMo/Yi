# -*- coding: utf-8 -*-
"""IANA 时区与历史 DST 归一（六爻自持实现；不跨科读 bazi 数据）。

口径（与八字双轴一致，本模块只做时间换算，不产柱位）：
- ``--tz <IANA>``：本地民用钟面 → zoneinfo 求 utcoffset/dst → 先回拨为当地**标准时**
  （剔除历史夏令时），再拆双轴：
  · ``utc_instant`` 物理瞬间（naive UTC），instant 轴真源；
  · ``local_standard`` 出生地标准时（民用钟面 − DST，naive），local 轴；
  · ``beijing_wall`` 同一物理瞬间折北京标准时墙钟（naive），供年／月柱与交节瞬间
    比较（节气表恒为北京 naive）。
- ``--utc-offset`` 语义明确为**标准时偏移（分钟，东经为正，不含 DST）**；固定偏移，
  无夏令时回拨。
- 离线：随包 pure-python ``tzdata`` 解在 ``data/runtime_tz/``（Apache-2.0；IANA 时区库
  属 public domain，见 ATTRIBUTION）；本模块把该目录挂上 sys.path，不依赖系统 tzdata。
"""
from __future__ import annotations

import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

_DATA = Path(__file__).resolve().parent.parent / "data"
_TZDATA_PARENT = _DATA / "runtime_tz"

BEIJING_STD_OFFSET = timezone(timedelta(hours=8))
BEIJING_OFFSET_MIN = 480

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
    """按 IANA 名取 ZoneInfo；查不到抛 ZoneInfoNotFoundError（调用方转 rc=2）。"""
    _ensure_tzdata_on_path()
    from zoneinfo import ZoneInfo

    return ZoneInfo(name)


def resolve_wall_pair(dt: datetime, zi) -> dict:
    """本地民用钟面 → 双轴时间戳（口径与八字同一份定义）。

    日柱／时柱只允许取 ``local_standard``；年柱／月柱／交节判定只允许取 instant 轴。
    """
    aware = dt.replace(tzinfo=zi)
    utc_off = aware.utcoffset() or timedelta(0)
    dst = aware.dst() or timedelta(0)
    std_off = utc_off - dst
    dst_minutes_back = int(round(dst.total_seconds() / 60.0))
    local_standard = (aware - dst).replace(tzinfo=None)
    utc_instant = aware.astimezone(timezone.utc).replace(tzinfo=None)
    beijing_wall = (utc_instant + BEIJING_STD_OFFSET.utcoffset(None)).replace(tzinfo=None)
    return {
        "utc_instant": utc_instant,
        "local_standard": local_standard,
        "beijing_wall": beijing_wall,
        "utcoffset_min": int(round(utc_off.total_seconds() / 60.0)),
        "dst_min": dst_minutes_back,
        "standard_offset_min": int(round(std_off.total_seconds() / 60.0)),
        "dst_minutes_back": dst_minutes_back,
    }


def resolve_offset_pair(dt: datetime, offset_min: int) -> dict:
    """固定标准时偏移（分钟，东经为正；不含 DST）→ 双轴时间戳。

    本地钟面即标准时（``local_standard == dt``）；物理瞬间 = 钟面 − 标准偏移。
    """
    off = timedelta(minutes=offset_min)
    utc_instant = (dt - off).replace(tzinfo=None)
    beijing_wall = (utc_instant + BEIJING_STD_OFFSET.utcoffset(None)).replace(tzinfo=None)
    return {
        "utc_instant": utc_instant,
        "local_standard": dt.replace(tzinfo=None),
        "beijing_wall": beijing_wall,
        "utcoffset_min": int(offset_min),
        "dst_min": 0,
        "standard_offset_min": int(offset_min),
        "dst_minutes_back": 0,
    }
