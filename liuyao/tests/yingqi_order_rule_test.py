# -*- coding: utf-8 -*-
"""动态应期重排（R1–R5）的常驻回归齿。

对应 `scripts/timing.py::_dynamic_yingqi_order` 的五条结构／题类门控规则：
  R1 用神发动临日辰；R2 疾病独发官鬼；R3 近病次日出空；
  R4 全卦安静旺用被合；R5 行人静用失气。
每条都断言「开档改首位、关档回旧序」，并给一条准入门负例。

只用合成爻行直呼 `_rank_candidates`，不读案例库、不依赖评分集。
"""
from __future__ import annotations

import sys
from pathlib import Path

_SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
if str(_SCRIPTS) not in sys.path:
    sys.path.insert(0, str(_SCRIPTS))

import timing  # noqa: E402

_SWITCHES = ("YI_YINGQI_DYN", "YI_DYN_LINRI", "YI_DYN_DUFA",
             "YI_DYN_CHUXUN", "YI_DYN_JINGHE", "YI_DYN_XINGREN")


def _yao(pos, br, six, moving=False, chg="", world=False, resp=False):
    return {"position": pos, "earthly_branch": br, "six_relation": six,
            "is_moving": moving, "changed_earthly_branch": chg,
            "is_world": world, "is_response": resp}


def _r(lines, empty=None, day="癸丑"):
    return {"original_hexagram": {"yao_lines": lines},
            "empty_branches": empty or [],
            "divination_time": {"day_stem_branch": day}}


def _s2(cls, use, pos, cat="官鬼"):
    return {"question_class": cls,
            "selected_use_god": {"earthly_branch": use, "position": pos},
            "has_use_god_in_hexagram": True,
            "use_god_category": cat}


def _rank(lines, ug, uel, strength, is_empty, day_ganzhi, day_branch, month_branch,
          cls, pos, cat="官鬼", empty=None, is_month_break=False):
    rk = timing._rank_candidates(
        _r(lines, empty, day_ganzhi), ug, uel, strength, is_empty,
        is_month_break, day_branch, month_branch, _s2(cls, ug, pos, cat), "应速")
    return [t for t, _ in rk]


def _clear_switches(monkeypatch):
    for name in _SWITCHES:
        monkeypatch.delenv(name, raising=False)


# ── R1：用神发动、支临日辰 → 发动值日提首 ──────────────────────────
_R1_LINES = [_yao(1, "午", "官鬼", moving=True, chg="未", world=True)]


def test_r1_moving_use_god_on_day_branch_first(monkeypatch):
    _clear_switches(monkeypatch)
    on = _rank(_R1_LINES, "午", "火", "极旺", False, "戊午", "午", "未", "其他", 1)
    assert on[0] == "午日"
    monkeypatch.setenv("YI_DYN_LINRI", "0")
    off = _rank(_R1_LINES, "午", "火", "极旺", False, "戊午", "午", "未", "其他", 1)
    assert off[0] != "午日"
    assert set(on) == set(off)


# ── R2：疾病类、独发官鬼（非用神）→ 独发官鬼值日提首 ────────────────
_R2_LINES = [_yao(2, "寅", "官鬼", moving=True, chg="丑"),
             _yao(5, "酉", "子孙", world=True)]


def test_r2_disease_single_moving_gui_first(monkeypatch):
    _clear_switches(monkeypatch)
    on = _rank(_R2_LINES, "酉", "金", "极弱", False, "庚子", "子", "寅",
               "疾病·近病", 5, "子孙")
    assert on[0] == "寅日"
    monkeypatch.setenv("YI_DYN_DUFA", "0")
    off = _rank(_R2_LINES, "酉", "金", "极弱", False, "庚子", "子", "寅",
                "疾病·近病", 5, "子孙")
    assert off[0] != "寅日"
    assert set(on) == set(off)


def test_r2_non_disease_gate(monkeypatch):
    _clear_switches(monkeypatch)
    out = _rank(_R2_LINES, "酉", "金", "极弱", False, "庚子", "子", "寅",
                "求财", 5, "子孙")
    assert out[0] != "寅日"
    assert "寅日" in out


# ── R3：近病、用神旬空、出旬恰为次日且非用神本支 → 出旬日提首 ─────────
_R3_LINES = [_yao(3, "卯", "妻财", world=True),
             _yao(4, "亥", "子孙", moving=True, chg="申")]


def test_r3_near_illness_next_day_chuxun_first(monkeypatch):
    _clear_switches(monkeypatch)
    on = _rank(_R3_LINES, "卯", "木", "中和", True, "癸丑", "丑", "午",
               "疾病·近病", 3, "妻财", empty=["寅", "卯"])
    assert on[0] == "寅日"
    monkeypatch.setenv("YI_DYN_CHUXUN", "0")
    off = _rank(_R3_LINES, "卯", "木", "中和", True, "癸丑", "丑", "午",
                "疾病·近病", 3, "妻财", empty=["寅", "卯"])
    assert off[0] != "寅日"
    assert set(on) == set(off)


def test_r3_question_class_gate(monkeypatch):
    _clear_switches(monkeypatch)
    out = _rank(_R3_LINES, "卯", "木", "中和", True, "癸丑", "丑", "午",
                "求财", 3, "妻财", empty=["寅", "卯"])
    assert out[0] != "寅日"


# ── R4：全卦安静、用神旺相被合、不空、不临月建 → 冲用神日提首 ────────
_R4_LINES = [_yao(4, "酉", "兄弟", world=True), _yao(3, "辰", "官鬼")]


def test_r4_static_strong_bound_promotes_chong(monkeypatch):
    _clear_switches(monkeypatch)
    on = _rank(_R4_LINES, "酉", "金", "旺", False, "甲辰", "辰", "辰", "其他", 4, "兄弟")
    assert on[0] == "卯日"
    monkeypatch.setenv("YI_DYN_JINGHE", "0")
    off = _rank(_R4_LINES, "酉", "金", "旺", False, "甲辰", "辰", "辰", "其他", 4, "兄弟")
    assert off[0] != "卯日"
    assert set(on) == set(off)


def test_r4_moving_hexagram_gate(monkeypatch):
    _clear_switches(monkeypatch)
    lines = [_yao(4, "酉", "兄弟", world=True),
             _yao(3, "辰", "官鬼", moving=True, chg="丑")]
    out = _rank(lines, "酉", "金", "旺", False, "甲辰", "辰", "辰", "其他", 4, "兄弟")
    assert out[0] != "卯日"


def test_r4_month_branch_gate(monkeypatch):
    _clear_switches(monkeypatch)
    out = _rank(_R4_LINES, "酉", "金", "旺", False, "甲辰", "辰", "酉", "其他", 4, "兄弟")
    assert out[0] != "卯日"


# ── R5：行人归期、用神静而上卦失气 → 冲用神日提首 ──────────────────
_R5_LINES = [_yao(4, "酉", "兄弟", world=True), _yao(3, "辰", "官鬼")]


def test_r5_xingren_static_weak_promotes_chong(monkeypatch):
    _clear_switches(monkeypatch)
    on = _rank(_R5_LINES, "酉", "金", "弱", False, "甲辰", "辰", "午", "行人", 4, "兄弟")
    assert on[0] == "卯日"
    monkeypatch.setenv("YI_DYN_XINGREN", "0")
    off = _rank(_R5_LINES, "酉", "金", "弱", False, "甲辰", "辰", "午", "行人", 4, "兄弟")
    assert off[0] != "卯日"
    assert set(on) == set(off)


def test_r5_question_class_gate(monkeypatch):
    _clear_switches(monkeypatch)
    out = _rank(_R5_LINES, "酉", "金", "弱", False, "甲辰", "辰", "午", "求财", 4, "兄弟")
    assert out[0] != "卯日"


# ── 总闸：关档完整回到旧阶序（含 587 批静旺逢值优先恢复）────────────
def test_master_switch_restores_old_order(monkeypatch):
    _clear_switches(monkeypatch)
    monkeypatch.setenv("YI_YINGQI_DYN", "0")
    r1 = _rank(_R1_LINES, "午", "火", "极旺", False, "戊午", "午", "未", "其他", 1)
    assert r1[0] != "午日"
    r4 = _rank(_R4_LINES, "酉", "金", "旺", False, "甲辰", "辰", "辰", "其他", 4, "兄弟")
    assert r4[0] == "酉日"
