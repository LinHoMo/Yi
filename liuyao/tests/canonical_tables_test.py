# -*- coding: utf-8 -*-
"""G2（第八百零二批）：内核基元序位／五行阴阳／纳音锚点回归断言（六爻科）。

与 `bazi/tests/canonical_tables_test.py` 对称：审计变异实验暴露此前没有门盯
天干、地支的**先后顺序**——调换干支次序、挪动五行/阴阳归属，既有测试可能全绿。
本文件只对经 `kernel/` 生成物 `core/yishu_core` 暴露的常量做**只读断言**：

  ① 天干序位固定为 甲乙丙丁戊己庚辛壬癸；
  ② 地支序位固定为 子丑寅卯辰巳午未申酉戌亥；
  ③ 干／支五行归属与阴阳奇偶映射与通行口径一致；
  ④ 六十甲子纳音抽 8 组锚点（含 甲子乙丑海中金），干支双成员同纳音、
     纳音五行归位；
  ⑤ 六十甲子首尾闭合（甲子 … 癸亥，60 组不重不漏）。

**只断言，不改表**：若真源与下列锚点不符，本测试判红；不得反过来改表迁就测试。
原生 pytest 风格（无 main()）；不进 `bridge_test.py`；测试自身不写盘。
"""
from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
LIUYAO = HERE.parent
_CORE = str(LIUYAO / "core")
if _CORE not in sys.path:
    sys.path.insert(0, _CORE)
# 清掉可能已被同进程其他测试绑定的他科/旧内核缓存，保证读的是本科生成物。
for _m in list(sys.modules):
    if _m == "yishu_core" or _m.startswith("yishu_core."):
        sys.modules.pop(_m, None)

from yishu_core import ganzhi_calendar as gc  # noqa: E402
from yishu_core import relations as rl  # noqa: E402
from yishu_core import symbols as sy  # noqa: E402

CANON_STEMS = list("甲乙丙丁戊己庚辛壬癸")
CANON_BRANCHES = list("子丑寅卯辰巳午未申酉戌亥")

CANON_STEM_ELEMENTS = {
    "甲": "木", "乙": "木", "丙": "火", "丁": "火", "戊": "土",
    "己": "土", "庚": "金", "辛": "金", "壬": "水", "癸": "水",
}
CANON_BRANCH_ELEMENTS = {
    "子": "水", "丑": "土", "寅": "木", "卯": "木", "辰": "土", "巳": "火",
    "午": "火", "未": "土", "申": "金", "酉": "金", "戌": "土", "亥": "水",
}

# 序位奇偶：偶数位（0,2,4…）为阳，奇数位为阴。
CANON_STEM_YINYANG = {s: ("阳" if i % 2 == 0 else "阴") for i, s in enumerate(CANON_STEMS)}
CANON_BRANCH_YINYANG = {b: ("阳" if i % 2 == 0 else "阴") for i, b in enumerate(CANON_BRANCHES)}

# 纳音锚点：抽 8 组（首、中、尾散布），(纳音名, 干1, 支1, 干2, 支2, 纳音五行)。
NAYIN_ANCHORS = [
    ("海中金", "甲", "子", "乙", "丑", "金"),
    ("炉中火", "丙", "寅", "丁", "卯", "火"),
    ("大林木", "戊", "辰", "己", "巳", "木"),
    ("路旁土", "庚", "午", "辛", "未", "土"),
    ("剑锋金", "壬", "申", "癸", "酉", "金"),
    ("山头火", "甲", "戌", "乙", "亥", "火"),
    ("涧下水", "丙", "子", "丁", "丑", "水"),
    ("大海水", "壬", "戌", "癸", "亥", "水"),
]


def test_heavenly_stem_order_is_canonical() -> None:
    """天干序位被调换／增删 → 本断言判红。"""
    stems = list(gc.HEAVENLY_STEMS)
    assert stems == CANON_STEMS, f"天干序位与通行口径不符：{stems}"
    assert len(stems) == 10 and len(set(stems)) == 10


def test_earthly_branch_order_is_canonical() -> None:
    """地支序位被调换／增删 → 本断言判红。"""
    branches = list(gc.EARTHLY_BRANCHES)
    assert branches == CANON_BRANCHES, f"地支序位与通行口径不符：{branches}"
    assert len(branches) == 12 and len(set(branches)) == 12


def test_stem_elements_match_canonical() -> None:
    assert sy.STEM_ELEMENTS == CANON_STEM_ELEMENTS, (
        f"天干五行归属不符：{sy.STEM_ELEMENTS}"
    )


def test_branch_elements_match_canonical() -> None:
    assert sy.BRANCH_ELEMENTS == CANON_BRANCH_ELEMENTS, (
        f"地支五行归属不符：{sy.BRANCH_ELEMENTS}"
    )


def test_stem_yinyang_matches_parity() -> None:
    assert rl.STEM_YINYANG == CANON_STEM_YINYANG, (
        f"天干阴阳归属不符：{rl.STEM_YINYANG}"
    )


def test_branch_yinyang_matches_parity() -> None:
    assert rl.BRANCH_YINYANG == CANON_BRANCH_YINYANG, (
        f"地支阴阳归属不符：{rl.BRANCH_YINYANG}"
    )


def test_nayin_anchors_match_canonical() -> None:
    """8 组纳音锚点：双成员同纳音、纳音五行归位、组序在 NAYIN_COUPLETS 内。"""
    couples = {(name, g1, g2) for name, g1, g2, *_ in sy.NAYIN_COUPLETS}
    for name, s1, b1, s2, b2, element in NAYIN_ANCHORS:
        gz1, gz2 = s1 + b1, s2 + b2
        assert sy.NAYIN[gz1] == name, f"{gz1} 纳音应为 {name}，实为 {sy.NAYIN.get(gz1)}"
        assert sy.NAYIN[gz2] == name, f"{gz2} 纳音应为 {name}，实为 {sy.NAYIN.get(gz2)}"
        assert sy.NAYIN_TO_ELEMENT[name] == element, (
            f"纳音 {name} 五行应为 {element}，实为 {sy.NAYIN_TO_ELEMENT.get(name)}"
        )
        assert (name, gz1, gz2) in couples, f"纳音组序缺 {name}（{gz1}/{gz2}）"


def test_sixty_jiazi_cycle_closed_and_unique() -> None:
    """六十甲子首尾闭合、60 组不重不漏（干支序位联动的结构不变量）。"""
    pairs = [gc.ganzhi_pair(i) for i in range(60)]
    assert pairs[0] == "甲子"
    assert pairs[-1] == "癸亥"
    assert len(set(pairs)) == 60
