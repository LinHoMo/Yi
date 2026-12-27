# -*- coding: utf-8 -*-
"""交付路径不许把「算崩」伪装成「没有」（fail-loud 回归）。

背景（全局审计批次）：`bazi/scripts/chart.py` 曾用 `except Exception: shensha = []`
与 `except Exception: ming_shen = {}` 吞掉神煞／命身宫的任何异常；
`bazi_factors/dayun.py` 曾用 `except Exception: years_decimal = 3.0` 把求交节失败
伪装成与「缺出生时刻」相同的占位起运岁，并照常输出 8 步大运。
三者都违反 AGENTS.md §一.1「脚本失败不得手动替代」，已改为向上抛。

本测试用注入异常证明失败会显形（负例自证）：若有人把兜底加回来，
`pytest.raises` 会因函数正常返回而判红。

原生 pytest 风格（无 main()）；不进 bridge_test.py 注册表。
"""
from __future__ import annotations

import sys
from datetime import datetime, timedelta
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
BAZI = HERE.parent
# pyproject 的 pythonpath 把 liuyao 同名目录排在前面；本测试只测八字，
# 显式前置 bazi 路径并清掉可能已缓存的同名顶层模块，避免串科（同 input_contract_test）。
for _p in (str(BAZI / "scripts"), str(BAZI / "core")):
    while _p in sys.path:
        sys.path.remove(_p)
sys.path[:0] = [str(BAZI / "core"), str(BAZI / "scripts")]
for _m in ("chart", "analyze", "input_normalize", "yishu_core"):
    sys.modules.pop(_m, None)
for _sub in list(sys.modules):
    if _sub.startswith("yishu_core."):
        sys.modules.pop(_sub, None)

import chart as chart_mod  # noqa: E402
from chart import chart  # noqa: E402
from bazi_factors import dayun as dayun_mod  # noqa: E402


def _sample_chart() -> dict:
    return chart("命局排盘", datetime_str="1990-06-15 10:00", gender="男")


def _boom(*_args, **_kwargs):
    raise RuntimeError("注入：机械计算失败")


def test_shensha_failure_propagates(monkeypatch):
    """神煞计算失败必须抛出，不得回落空表。"""
    monkeypatch.setattr(chart_mod, "shensha_of_chart", _boom)
    with pytest.raises(RuntimeError, match="注入"):
        _sample_chart()


def test_ming_shen_failure_propagates(monkeypatch):
    """命身宫计算失败必须抛出，不得回落空块。"""
    monkeypatch.setattr(chart_mod, "ming_shen_gong", _boom)
    with pytest.raises(RuntimeError, match="注入"):
        _sample_chart()


def test_dayun_forward_jie_failure_propagates(monkeypatch):
    """顺行大运求交节失败必须抛出，不得回落占位起运岁 3.0。"""
    monkeypatch.setattr(dayun_mod, "next_jie_after", _boom)
    with pytest.raises(RuntimeError, match="注入"):
        dayun_mod.dayun_table(_sample_chart())


def test_missing_jie_instant_cannot_be_treated_as_missing_birth(monkeypatch):
    monkeypatch.setattr(dayun_mod, "next_jie_after", lambda _: {"precision": "table"})
    with pytest.raises(ValueError, match="交节时刻"):
        dayun_mod.dayun_table(_sample_chart())


@pytest.mark.parametrize("gender,anchor,sign", [
    ("男", "next_jie_after", 1), ("女", "prev_jie_before", -1),
])
@pytest.mark.parametrize("hours,first,months,days", [
    (72, "1991-06-15 10:00", 0, 0),    # 三日为一岁
    (74, "1991-06-25 10:00", 0, 10),   # 多一时，乃零一旬
    (126, "1992-03-15 10:00", 9, 0),   # 五日三时，实历二十有一月
])
def test_first_start_and_decades(monkeypatch, gender, anchor, sign, hours, first, months, days):
    """定义与算例来自《命理探原》L315、L317。交节从前取，交运仍往后推。"""
    def term(dt):
        return {"instant": dt + timedelta(hours=sign * hours), "precision": "table"}

    monkeypatch.setattr(dayun_mod, anchor, term)
    c = chart("交运", datetime_str="1990-06-15 10:00", gender=gender)
    rows = dayun_mod.dayun_table(c)
    start = datetime.fromisoformat(first)
    assert len(rows) == 8
    for i, row in enumerate(rows):
        assert datetime.fromisoformat(row["start_datetime"]) == start.replace(year=start.year + 10 * i)
        assert (row["start_age_months"], row["start_age_days"]) == (months, days)


def test_dayun_start_clamps_only_the_target_month(monkeypatch):
    monkeypatch.setattr(dayun_mod, "next_jie_after", lambda t: {"instant": t + timedelta(hours=6)})
    c = chart("交运", datetime_str="2000-01-31 09:00", gender="女")
    dates = [row["start_datetime"] for row in dayun_mod.dayun_table(c)]
    assert dates[:3] == ["2000-02-29 09:00", "2010-02-28 09:00", "2020-02-29 09:00"]


def test_dayun_backward_jie_failure_propagates(monkeypatch):
    """逆行大运同口径（另一条分支也要被守住）：阳年女命为逆行。"""
    from bazi_factors._common import dayun_direction
    c = chart("命局排盘", datetime_str="1990-06-15 10:00", gender="女")
    year_stem = c["pillars"]["year"]["stem"]
    assert dayun_direction(year_stem, "女") == "backward", "样本须落在逆行分支"
    monkeypatch.setattr(dayun_mod, "prev_jie_before", _boom)
    with pytest.raises(RuntimeError, match="注入"):
        dayun_mod.dayun_table(c)


def test_normal_path_still_produces_readings():
    """正例：无注入时神煞非空、大运 8 步且给交运时刻。"""
    c = _sample_chart()
    assert isinstance(c["shensha"], list) and c["shensha"]
    assert c["ming_shen_gong"].get("ming_gong")
    rows = dayun_mod.dayun_table(c)
    assert len(rows) == 8
    assert rows[0]["start_datetime"]
    assert rows[0]["start_age_years_decimal"] != 3.0


def test_missing_birth_time_has_no_fictitious_start_age():
    """缺出生时刻仅列干支顺序，岁数和日期均无从确定。"""
    from input_normalize import NormalizedInput, PRECISION_UNKNOWN
    c = chart_mod.chart_from_normalized(NormalizedInput(
        precision=PRECISION_UNKNOWN, birth_date="1990-05-20", gender="男"))
    rows = dayun_mod.dayun_table(c)
    assert rows and rows[0]["start_datetime"] is None
    assert rows[0]["approximate"] is True
    assert len(rows) == 8
    for row in rows:
        assert row["ganzhi"]
        assert all(row[k] is None for k in ("start_age", "end_age", "start_age_years_decimal",
                                            "start_age_months", "start_age_days", "start_datetime"))
