# -*- coding: utf-8 -*-
"""二十四节气精确时刻表接入（时间边界正确性批）。

单一真源数据在 ``kernel/data/solar_terms/solar_terms_table.json``（1900–2100，
北京时间 naive 整秒），由 ``kernel/sync_solar_terms.py`` 逐字节分发到两科
``data/solar_terms/``；本模块只做查表与口径标注，不复制时刻表字面量。

口径（规格 §A）：

- ``table``：命中表内条目，时刻以主源 sxtwl 整秒为准；
- ``approx_meeus``：表外年份（<1900 或 >2100）回退内核 Meeus 低阶截断式，
  精度上界 ±15 分钟，调用方必须把它当作不确定时刻（规格 §C 的 approx 歧义窗口）。

本模块不做干支归属；年柱/月柱边界由 ``ganzhi_calendar`` 消费本模块返回的
交节瞬间。表外回退不允许用旧表时刻或线性外推兜底。
"""
from __future__ import annotations

import json
from datetime import datetime, timedelta
from functools import lru_cache
from pathlib import Path

#: 表外回退的精度上界（分钟），与 Meeus 截断式误差量级一致（规格 §A/§C）。
APPROX_MAX_DELTA_MIN = 15

_TABLE_NAME = "solar_terms_table.json"

#: 年内节气时序（索引即 index），与表内 term_order 一致；仅表不可用时兜底。
_FALLBACK_ORDER = [
    "小寒", "大寒", "立春", "雨水", "惊蛰", "春分", "清明", "谷雨",
    "立夏", "小满", "芒种", "夏至", "小暑", "大暑", "立秋", "处暑",
    "白露", "秋分", "寒露", "霜降", "立冬", "小雪", "大雪", "冬至",
]


def _candidate_table_paths() -> list[Path]:
    """按运行位置候选表路径：core 产物副本 → 仓库 kernel 真源。"""
    here = Path(__file__).resolve()
    paths: list[Path] = []
    # 产物形态：<科>/core/yishu_core/solar_terms.py → <科>/data/solar_terms/
    for parent in here.parents:
        candidate = parent / "data" / "solar_terms" / _TABLE_NAME
        if candidate not in paths:
            paths.append(candidate)
    # 仓库开发形态：向上找 kernel/data/solar_terms/
    for parent in here.parents:
        candidate = parent / "kernel" / "data" / "solar_terms" / _TABLE_NAME
        if candidate not in paths:
            paths.append(candidate)
    return paths


@lru_cache(maxsize=1)
def _load_table() -> dict:
    for path in _candidate_table_paths():
        if path.is_file():
            return json.loads(path.read_text(encoding="utf-8"))
    # 表缺失不是历法推算失败：调用方按 approx 口径回退，并在产物里标注表不可用。
    return {"terms": {}, "year_start": None, "year_end": None}


def table_range() -> tuple[int | None, int | None]:
    t = _load_table()
    return t.get("year_start"), t.get("year_end")


def _entry(year: int, index: int) -> list | None:
    terms = _load_table().get("terms") or {}
    entries = terms.get(str(year))
    if not entries:
        return None
    for entry in entries:
        if entry and entry[0] == index:
            return entry
    return None


def table_instant(year: int, index: int) -> datetime | None:
    """表内交节瞬间（北京 naive）；表内无条目返回 ``None``，不外推。"""
    entry = _entry(year, index)
    if entry is None:
        return None
    return datetime.strptime(entry[2], "%Y-%m-%dT%H:%M:%S")


def table_check_instant(year: int, name: str) -> datetime | None:
    """从表内 ab_diff_sec（主源减校核源）还原校核时刻，仅供边界复核。"""
    order = term_order()
    entry = _entry(year, order.index(name)) if name in order else None
    if entry is None:
        return None
    return datetime.fromisoformat(entry[2]) - timedelta(seconds=entry[3])


def _meeus_instant(year: int, index: int) -> datetime:
    """表外回退：复用内核 Meeus 截断式（ganzhi_calendar 内同一实现，保留不删）。"""
    from yishu_core.ganzhi_calendar import solar_term_instant as _meeus  # 运行时导入，避免环

    order = term_order()
    name = order[index] if 0 <= index < len(order) else None
    if name is None:
        raise KeyError(f"节气索引越界：{index}")
    return _meeus(year, name)


def term_order() -> list[str]:
    """年内节气时序名（索引即 index）；表不可用时回退内置顺序常量。"""
    t = _load_table()
    order = t.get("term_order")
    if isinstance(order, list) and order:
        return list(order)
    return list(_FALLBACK_ORDER)


def qualified_instant(year: int, index: int) -> dict:
    """交节瞬间 + 精度标注。

    返回 ``{instant, precision, in_table, warning}``：
      - ``precision`` ∈ ``table``／``approx_meeus``；
      - ``warning``：approx 回退时给 ``solar_term_precision_approx``，否则 ``None``。
    """
    inst = table_instant(year, index)
    if inst is not None:
        return {"instant": inst, "precision": "table", "in_table": True, "warning": None}
    meeus = _meeus_instant(year, index)
    return {
        "instant": meeus,
        "precision": "approx_meeus",
        "in_table": False,
        "warning": "solar_term_precision_approx",
    }
