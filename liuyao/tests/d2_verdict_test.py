# -*- coding: utf-8 -*-
"""D2 五例 verdict 常驻测试（917 审计器的负例自证）

背景：770 批登记「ZDP003/005/016/023/025 有书证、expected.verdict 未填」，
917 批复算发现五例早已在盘并进评分，文档却仍写「待授权」。为防这类
「已消解仍挂待办」再次静默，本测试把 D2 的 5/5 钉死。

同时做一次内存负例：抽掉 ZDP003 的 expected.verdict，`d2_ok` 必须从 5 掉到 4，
证明这不是空跑绿灯。

    python tests/d2_verdict_test.py
"""
from __future__ import annotations

import copy
import os
import sys

_HERE = os.path.dirname(os.path.abspath(__file__))
_DISC = os.path.dirname(_HERE)
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, os.path.join(_DISC, "dev_tools"))
sys.path.insert(0, os.path.join(_DISC, "eval"))
sys.path.insert(0, os.path.join(_DISC, "scripts"))
sys.path.insert(0, os.path.join(_DISC, "core"))

import audit_readout_alignment as A  # noqa: E402
import case_runner  # noqa: E402


def _rep():
    cases = case_runner.load_cases()
    ids = case_runner.load_ids("all")
    return cases, ids, A.audit(cases, ids)


def test_d2_five_verdicts():
    cases, ids, rep = _rep()
    assert rep["d2_ok"] == 5, rep
    for d in rep["d2"]:
        assert d["in_scored"], d
        assert d["expected_verdict"] in ("吉", "凶"), d
        assert d["verdict_quote"], d


def test_d2_negative_drop():
    cases, ids, _ = _rep()
    broken = copy.deepcopy(cases)
    for c in broken:
        if c.get("id") == "ZDP003":
            (c.get("expected") or {}).pop("verdict", None)
            break
    rep_bad = A.audit(broken, ids)
    assert rep_bad["d2_ok"] == 4, rep_bad


def main() -> int:
    test_d2_five_verdicts()
    test_d2_negative_drop()
    print("√ D2 五例：expected.verdict 5/5、书证 5/5、全部进评分；抽掉 1 例即 4/5")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
