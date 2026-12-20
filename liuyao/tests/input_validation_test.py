# -*- coding: utf-8 -*-
"""入参值域校验回归测试（2026-11-24 技术修复 P4／P6）。

- P4：`build_hexagram_result` 拒绝非 6 爻、0／负／非整数／域外爻值（6/7/8/9 之外）；
- P6：数字起卦拒绝 0／负／非整数（引擎函数与 chart CLI 入口两层）。
合法路径行为不变，断言一条合法盘面可正常构建。
"""
from __future__ import annotations

import sys
from pathlib import Path

_DISC = Path(__file__).resolve().parents[1]
_SCRIPTS = _DISC / "scripts"
if str(_SCRIPTS) not in sys.path:
    sys.path.insert(0, str(_SCRIPTS))

from engine_chart import build_hexagram_result, number_based_hexagram  # noqa: E402
from chart import chart  # noqa: E402

VALID_YAO = [7, 8, 9, 7, 6, 8]


def test_build_accepts_valid_yao() -> None:
    result = build_hexagram_result(VALID_YAO, "校验", "manual", 1990, 5, 20, 10)
    assert result["original_hexagram"] is not None


def test_build_rejects_bad_yao_values() -> None:
    bad_cases = [
        [7, 8, 9, 7, 6],          # 5 爻
        [7, 8, 9, 7, 6, 8, 7],    # 7 爻
        [0, 8, 9, 7, 6, 8],       # 0
        [-1, 8, 9, 7, 6, 8],      # 负
        [5, 8, 9, 7, 6, 8],       # 域外
        [10, 8, 9, 7, 6, 8],      # 域外
        ["7", 8, 9, 7, 6, 8],     # 非整数
        [True, 8, 9, 7, 6, 8],    # bool 伪装
    ]
    for case in bad_cases:
        try:
            build_hexagram_result(case, "校验", "manual", 1990, 5, 20, 10)
        except ValueError:
            continue
        raise AssertionError(f"未拒绝非法爻值：{case}")


def test_number_hexagram_rejects_zero_negative() -> None:
    bad_cases = [(0, 5, 7), (5, 0, 7), (5, 7, 0), (-1, 5, 7), (5, -2, 7)]
    for case in bad_cases:
        try:
            number_based_hexagram(*case)
        except ValueError:
            continue
        raise AssertionError(f"未拒绝非正数字：{case}")


def test_number_hexagram_accepts_positive() -> None:
    yao = number_based_hexagram(3, 5, 7)
    assert len(yao) == 6
    assert all(v in (6, 7, 8, 9) for v in yao)


def test_chart_number_entry_rejects_zero_negative() -> None:
    for nums in ("0,5,7", "5,0,7", "5,7,0", "-1,5,7"):
        try:
            chart("number", "校验", numbers=nums)
        except ValueError:
            continue
        raise AssertionError(f"chart 入口未拒绝数字 {nums}")
    result = chart("number", "校验", numbers="3,5,7")
    assert result["original_hexagram"] is not None


def test_only_matching_mode_accepts_manual_numbers_and_seed():
    for mode, params in [
        ("coin", {"numbers": "1,2,3"}), ("manual", {"seed": 0, "yao": "7,8,9,7,6,8"}),
        ("number", {"numbers": "1,2,3", "seed": 1}), ("number", {"numbers": "1,,2,3"}),
        ("manual", {"yao": "7,8,9,,7,6,8"}),
    ]:
        try:
            chart(mode, "校验", **params)
        except ValueError:
            continue
        raise AssertionError((mode, params))


def _run_all() -> int:
    names = [n for n in dir(sys.modules[__name__]) if n.startswith("test_")]
    passed, fails = 0, []
    for n in names:
        try:
            globals()[n]()
            passed += 1
        except Exception as exc:  # noqa: BLE001
            fails.append(f"{n}: {exc}")
    if fails:
        print(f"× Passed: {passed}/{len(names)}")
        for f in fails:
            print("  " + f)
        return 1
    print(f"  √ Passed: {passed}/{len(names)}")
    return 0


if __name__ == "__main__":
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:  # noqa: BLE001
        pass
    raise SystemExit(_run_all())
