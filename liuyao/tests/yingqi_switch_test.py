# -*- coding: utf-8 -*-
"""应期开关的常驻回归齿（657 批）
================================
647／648 批给应期加了「用神旬空→出空后同五行生旺之支」与「休囚档五行旺支整组」，
652 批加了「太旺者逢墓逢冲」。这三处都只靠开关 `YI_YONGSHEN_WANGRI` / `YI_TAIWANG_MU`
控制，此前**没有任何测试守着**——改坏了不会有任何红。

本测试只做「开关行为可分辨」一件事：同一夹具在同一进程里逐态重跑，
开档时有该支、关档时无该支。不判分数、不判古籍口径（那些走 evaluate / regression_test）。

Usage:
    py -3.12 tests/yingqi_switch_test.py
"""

import importlib
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

CASE = "BQS004"          # 占子病：用神子孙亥水旬空、书断「果至丙子日」
SWITCH = "YI_YONGSHEN_WANGRI"
EXPECT_TOKEN = "子日"


def _yingqi_branches(switch_off: bool) -> list:
    """在「开档/关档」两态各跑一次同一夹具。"""
    if switch_off:
        os.environ[SWITCH] = "0"
    else:
        os.environ.pop(SWITCH, None)
    import eval.case_runner as cr
    importlib.reload(cr)
    case = next(x for x in cr.load_cases() if x["id"] == CASE)
    return cr.run_case(case)["yingqi_branches"]


def main() -> int:
    passed = 0
    total = 0

    total += 1
    on = _yingqi_branches(switch_off=False)
    if EXPECT_TOKEN in on:
        passed += 1
        print(f"[ok] 开档：{CASE} 应期含 {EXPECT_TOKEN}（用神旬空→出空后生旺之日）")
    else:
        print(f"[FAIL] 开档：{CASE} 应期缺 {EXPECT_TOKEN}，实得 {on}")

    total += 1
    off = _yingqi_branches(switch_off=True)
    if EXPECT_TOKEN not in off:
        passed += 1
        print(f"[ok] 关档：{CASE} 应期不含 {EXPECT_TOKEN}（规则确由该开关控制）")
    else:
        print(f"[FAIL] 关档：{CASE} 应期仍含 {EXPECT_TOKEN}，开关未生效或另有同源规则，实得 {off}")

    os.environ.pop(SWITCH, None)
    importlib.reload(sys.modules["eval.case_runner"])

    print()
    print(f"Passed: {passed}/{total}")
    return 0 if passed == total else 1


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8") if hasattr(sys.stdout, "reconfigure") else None
    raise SystemExit(main())
