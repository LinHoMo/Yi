# -*- coding: utf-8 -*-
"""应期开关的常驻回归齿（657／660 批）
=====================================
应期层三处新增都只靠开关控制，此前没有任何测试守着——改坏了不会有任何红。
本测试只做「开关行为可分辨」一件事：同一夹具在同一进程里逐态重跑。
不判分数、不判古籍口径（那些走 evaluate / regression_test）。

三类断言：
  · contain —— 开关只管该支在不在池里。
  · already_first —— 近病基础填实已居首，优先开关不应改变任何位次。
  · first —— 另以冲空先列的手动静卦核对提首，不能新增候选或打乱其他位次。

Usage:
    py -3.12 tests/yingqi_switch_test.py
"""

import importlib
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

# (夹具, 开关, 该支, 断言类型, 说明)
FIXTURES = [
    ("BQS004", "YI_YONGSHEN_WANGRI", "子日", "contain", "用神旬空→出空后生旺之日"),
    ("BZ0472", "YI_GONGMING_CHANGSHENG", "寅日", "contain", "官遇长生（火长生在寅）"),
    ("YLB002", "YI_JINBING_EMPTY", "亥日", "already_first", "近病基础填实已居首"),
    ("手动静卦", "YI_JINBING_EMPTY", "子日", "first", "近病值空支从第二位提首"),
]


def _run(case_id: str, switch: str, switch_off: bool) -> list:
    """在「开档/关档」两态各跑一次同一夹具，返回日级应期列表。"""
    if switch_off:
        os.environ[switch] = "0"
    else:
        os.environ.pop(switch, None)
    import eval.case_runner as cr
    importlib.reload(cr)
    if case_id == "手动静卦":
        from analyze import analyze
        from chart import chart
        fixed = chart("manual", "占近病", yao="7,7,7,8,7,7", datetime_str="2026-12-10 15:00")
        return analyze(fixed)["thinking_chain"]["step5_synthesis"]["timing"]["key_branches"]
    case = next(x for x in cr.load_cases() if x["id"] == case_id)
    return cr.run_case(case)["yingqi_branches"]


def main() -> int:
    passed = 0
    total = 0
    for case_id, switch, token, kind, note in FIXTURES:
        on = _run(case_id, switch, switch_off=False)
        off = _run(case_id, switch, switch_off=True)

        total += 1
        hit_on = (token in on) if kind == "contain" else (bool(on) and on[0] == token)
        if hit_on:
            passed += 1
            print(f"[ok] 开档：{case_id} {token} {'在应期池' if kind == 'contain' else '居第 1 位'}（{note}）")
        else:
            print(f"[FAIL] 开档：{case_id} {token} 未{'入池' if kind == 'contain' else '居首位'}，实得 {on}")

        total += 1
        if kind == "contain":
            ok_off = token not in off
            detail = f"不含 {token}"
        elif kind == "already_first":
            ok_off = bool(off) and off[0] == token and off == on
            detail = f"基础填实已使 {token} 居首，顺序不变"
        else:
            ok_off = len(off) >= 2 and off[1] == token != off[0] and on == [token, off[0], *off[2:]]
            detail = f"{token} 位于第 2 位，仅提首时移至第 1 位"
        if ok_off:
            passed += 1
            print(f"[ok] 关档：{case_id} {detail}（{switch}）")
        else:
            print(f"[FAIL] 关档：{case_id} 应为{detail}，实得 {off}，开档 {on}")
        os.environ.pop(switch, None)

    importlib.reload(sys.modules["eval.case_runner"])
    print()
    print(f"Passed: {passed}/{total}")
    return 0 if passed == total else 1


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8") if hasattr(sys.stdout, "reconfigure") else None
    raise SystemExit(main())
