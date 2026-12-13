# -*- coding: utf-8 -*-
"""六爻时区双轴与夏令时歧义回归（入库版；此前只有 scratch 探针）。

覆盖：
- `--tz` 双轴：instant 轴（物理瞬间折北京墙钟）与 local 轴（当地标准时，扣 DST）；
- 历史夏令时回拨发 `dst_normalized`，并由 analyze 提升到顶层 warnings；
- 钟面落在 DST 切换处（重复／不存在）发 `dst_wall_ambiguous` 并给两候选；
- `--tz` 与 `--utc-offset` 互斥；未知时区名拒绝；固定偏移路径不回拨 DST；
- 无时区入参时保持旧单轴口径（`assumed_asia_shanghai`），不产 dst_fold。

原生 pytest 风格（无 main()）；不进 bridge_test.py 注册表。
"""
from __future__ import annotations

import sys
from datetime import datetime
from pathlib import Path

import pytest

_DISC = Path(__file__).resolve().parents[1]
for _p in (_DISC / "scripts", _DISC / "core"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from chart import chart  # noqa: E402
from analyze import analyze  # noqa: E402
from time_tz import resolve_wall_pair, resolve_zone, wall_fold_state  # noqa: E402

NY = "America/New_York"
YAO = "7,8,9,7,6,8"


def _chart(dt_str: str, **kw) -> dict:
    return chart("manual", "问一件具体的事", yao=YAO, datetime_str=dt_str, **kw)


def _dt(doc: dict) -> dict:
    return doc.get("divination_time") or {}


def _codes(doc: dict) -> list[str]:
    return [w["code"] for w in doc.get("warnings") or []]


def test_default_path_keeps_legacy_basis():
    doc = _chart("2023-06-15 10:00")
    meta = _dt(doc)
    assert meta.get("time_basis") == "assumed_asia_shanghai"
    assert "dst_fold" not in (meta.get("time_base") or {})
    assert "dst_wall_ambiguous" not in _codes(analyze(doc))


def test_tz_dual_axis_recorded():
    doc = _chart("2023-06-15 10:00", tz=NY)
    base = _dt(doc)["time_base"]
    assert base["tz"] == NY
    assert base["standard_offset_min"] == -300      # 纽约标准时 UTC-5
    assert base["dst_min"] == 60                    # 六月夏令时生效
    assert base["local_standard_datetime"] == "2023-06-15 09:00"
    assert base["instant_utc"] == "2023-06-15 14:00:00"


def test_dst_normalized_promoted_to_top_warnings():
    doc = _chart("2023-06-15 10:00", tz=NY)
    assert "dst_normalized" in (_dt(doc).get("notice") or [])
    assert "dst_normalized" in _codes(analyze(doc))


def test_repeated_hour_warns_with_candidates():
    doc = _chart("2023-11-05 01:30", tz=NY)
    meta = _dt(doc)
    assert "dst_wall_ambiguous" in (meta.get("notice") or [])
    fold = meta["time_base"]["dst_fold"]
    assert fold["kind"] == "repeated" and len(fold["candidates"]) == 2
    assert "dst_wall_ambiguous" in _codes(analyze(doc))


def test_nonexistent_hour_warns():
    doc = _chart("2023-03-12 02:30", tz=NY)
    meta = _dt(doc)
    assert meta["time_base"]["dst_fold"]["kind"] == "nonexistent"
    assert "dst_wall_ambiguous" in _codes(analyze(doc))


def test_fixed_offset_has_no_dst_fold():
    doc = _chart("2023-11-05 01:30", utc_offset_min=-300)
    meta = _dt(doc)
    assert meta["time_basis"] == "local_standard_offset"
    assert meta["time_base"]["dst_min"] == 0
    assert "dst_fold" not in meta["time_base"]


def test_tz_and_offset_mutually_exclusive():
    with pytest.raises(ValueError, match="不得同时给出"):
        _chart("2023-06-15 10:00", tz=NY, utc_offset_min=-300)


def test_unknown_zone_rejected():
    with pytest.raises(ValueError, match="未知 IANA 时区名"):
        _chart("2023-06-15 10:00", tz="Mars/Olympus")


def test_fold_state_helper_directly():
    zi = resolve_zone(NY)
    assert wall_fold_state(datetime(2023, 11, 5, 1, 30), zi)["kind"] == "repeated"
    assert wall_fold_state(datetime(2023, 3, 12, 2, 30), zi)["kind"] == "nonexistent"
    assert wall_fold_state(datetime(2023, 6, 15, 10, 0), zi) is None
    assert resolve_wall_pair(datetime(2023, 6, 15, 10, 0), zi)["fold_state"] is None
