# -*- coding: utf-8 -*-
"""参考文档纳甲地支表 ↔ 内核真源对账回归测试（2026-11-24 技术修复 P1）。

`references/najia_rules.md` 五张地支表由 `dev_tools/sync_najia_reference.py` 从内核
`NAJIA_BRANCHES` 生成；本测试把文档表回读，逐格与内核比对，防止文档手抄漂移回潮。
书源对账（全书 L480-483、正宗 L229-237）由同步器 `--check` 完成，本测试只守文档↔内核。
"""
from __future__ import annotations

import sys
from pathlib import Path

_DISC = Path(__file__).resolve().parents[1]
_SCRIPTS = _DISC / "scripts"
_DEVTOOLS = _DISC / "dev_tools"
for _p in (_SCRIPTS, _DEVTOOLS):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from kernel_path import ensure_kernel_on_path  # noqa: E402

ensure_kernel_on_path(__file__)
from yishu_core.symbols import NAJIA_BRANCHES  # noqa: E402
import sync_najia_reference as sync  # noqa: E402


def test_reference_tables_match_kernel() -> None:
    """文档五张表逐格等于内核 NAJIA_BRANCHES（inner/outer 均自下而上）。"""
    current = sync.current_blocks()
    expected = sync.expected_blocks()
    drift = [k for k, table in expected.items() if current[k] != table]
    assert not drift, f"参考文档纳甲表与内核漂移：{', '.join(drift)}"


def test_kernel_branch_order_sanity() -> None:
    """八经卦内外卦各三支齐全且不重复（自下而上）。"""
    for trigram, parts in NAJIA_BRANCHES.items():
        for which in ("inner", "outer"):
            assert len(parts[which]) == 3, f"{trigram}.{which} 非三支"
            assert len(set(parts[which])) == 3, f"{trigram}.{which} 地支重复"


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
