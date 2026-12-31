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

    # 同一解释器切换安装代时，同名时区的 TZif 可能已经更新。
    return ZoneInfo.no_cache(name)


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
        "fold_state": wall_fold_state(dt, zi),
    }


def in_cn_dst_window(dt: datetime) -> bool:
    """是否落在中国 1986–1991 夏令时外包络窗口内（仅用于复核警告，不翻柱）。"""
    return CN_DST_WINDOW_START <= dt.replace(tzinfo=None) <= CN_DST_WINDOW_END


def wall_fold_state(dt: datetime, zi) -> dict | None:
    """本地民用钟面是否落在 DST 切换处（重复时刻／不存在时刻）。

    PEP 495：同一钟面按 fold=0／1 折出的物理瞬间不同，即该钟面有歧义——
    回拨（秋季）时该钟面**出现两次**（repeated），拨快（春季）时该钟面**不存在**
    （nonexistent）。旧实现只 `dt.replace(tzinfo=zi)`（fold 默认 0），把两种情形
    都静默按第一次处理，读者看不到歧义（AGENTS.md §一.3 口径诚实）。

    本函数不改柱：只如实给出两候选与已选口径（fold=0），由调用方登记告警。
    无歧义返回 None（默认路径零漂移）。
    """
    base = dt.replace(tzinfo=None)
    a0 = base.replace(tzinfo=zi, fold=0)
    a1 = base.replace(tzinfo=zi, fold=1)
    u0 = a0.astimezone(timezone.utc)
    u1 = a1.astimezone(timezone.utc)
    if u0 == u1:
        return None
    # 折回本地仍等于原钟面 ⇒ 该钟面真实出现过（重复）；否则是跳变空档（不存在）
    kind = "repeated" if u0.astimezone(zi).replace(tzinfo=None) == base else "nonexistent"
    cands = []
    for aware in (a0, a1):
        off = aware.utcoffset() or timedelta(0)
        dst = aware.dst() or timedelta(0)
        cands.append({
            "utcoffset_min": int(round(off.total_seconds() / 60.0)),
            "dst_min": int(round(dst.total_seconds() / 60.0)),
            "local_standard_datetime": (aware - dst).replace(tzinfo=None).strftime("%Y-%m-%d %H:%M"),
            "instant_utc": aware.astimezone(timezone.utc).replace(tzinfo=None).strftime("%Y-%m-%d %H:%M:%S"),
        })
    return {"kind": kind, "chosen_fold": 0, "candidates": cands}


def resolve_wall_pair(dt: datetime, zi) -> dict:
    """本地民用钟面 → 双轴时间戳（时间轴口径，本批冻结）。

    - ``utc_instant``：物理瞬间（naive UTC），instant 轴真源；
    - ``local_standard``：出生地当地**标准时**（民用钟面 − DST，naive），local 轴；
    - ``beijing_wall``：同一物理瞬间折成北京标准时墙钟（naive），供年／月柱与
      交节瞬间比较（节气表恒为北京 naive）；
    - 偏移：``utcoffset_min``（民用偏移）／``dst_min``（DST 增量分钟）／
      ``standard_offset_min``（标准时偏移分钟）。

    日柱／时柱只允许取 ``local_standard``（或其真太阳时校正值）；年柱／月柱／
    交节判定／大运起运岁只允许取 instant 轴。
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
        "fold_state": wall_fold_state(dt, zi),
    }
