# -*- coding: utf-8 -*-
"""「论用神格局高低」四档梯度：书给了完整评级，引擎只有日主单标量＋成败二元（628 批立）。

一、书（《子平真诠评注》第十二章「论用神格局高低」，源L169–L181）
  · 源L169「八字既有用神，必有格局，有格局必有高低，财官印食煞伤劫刃，何格无贵？何格无贱？
            由极贵而至极贱，万有不齐，其变千状，岂可言传？然其理之大纲，亦在有情无情、有力无力之间而已。」
  · 源L173「身强煞露而食神又旺，如乙生酉月，辛金透，丁火刚，秋木盛，三者皆备，极等之贵，以其有力也。
            官强财透，身逢禄刃，如丙生子月，癸水透，庚金露，而坐寅午，三者皆均，遂成大贵，亦以其有力也。」
  · 源L175「又有有情而兼有力，有力而兼有情者…是皆格之最高者也」
  · 源L177「是有力而非力之全，格之高而次者也」
  · 源L179「以其无力也。是皆格之低而无用者也」
  · 源L181「或一字而有千钧之力，或半字而败全局之美」

二、书给的四档
  1. 格之最高：有情兼有力（源L175）；
  2. 格之高而次：有情而非情之至／有力而非力之全（源L177）；
  3. 中：单一维度的情或力（由 L175／L177 的相对关系推出，书未单列档名）；
  4. 格之低而无用：无情或无力（源L179）。

三、引擎现状（`bazi/scripts/bazi_factors/strength.py::strength_and_pattern`）
  · 只有**日主一方**的净力标量：`strength` ∈ {偏旺, 偏弱, 中和} ＋ `strength_score`。
  · 没有「用神自身有力／无力」、没有「制用神之神有力／无力」、没有三方联合判据（书说的「三者皆备」「三者皆均」）。
  · `factors` 只记每柱藏干与十神名，**不带任何力度**。
  · 成败仍只有**成／败两档**；`pattern_cheng_bai` 的 `救应成格` 是成子类（BC012 二分类，781 批 BC005
    后该标签在更多格可达）。「极等之贵」与「格之低而无用」仍共用同一条线。
四、实证：书标为「极等之贵」的两例，引擎只报「中和」
  · 辛酉／丁酉／乙卯／己卯（乙生酉月，辛透、丁刚、秋木盛）：中和、score −1.2。
  · 癸亥／戊子／丙寅／庚午（丙生子月，癸透、庚露、坐寅午）：中和、score −0.45。
  「中和」在这里说的是**日主之力居中**，不是书上说的「三方皆备、格之最高」。
本批只登记、不改判据（落四档的前提是先把「有力的机械定义」定下来）。

对应文档：`bazi/references/bazi_geju_gaodi.md`（628 批）。
"""
from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
BAZI = HERE.parent
if hasattr(sys, "stdout") and hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
for _p in (str(BAZI / "scripts"), str(BAZI / "core")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

ZP = BAZI / "data" / "sources" / "ziping_zhenquan_pingzhu_dz.dz.txt"
STRENGTH = BAZI / "scripts" / "bazi_factors" / "strength.py"

BOOK = {
    169: "然其理之大纲，亦在有情无情、有力无力之间而已",
    173: "三者皆备，极等之贵，以其有力也",
    175: "又有有情而兼有力，有力而兼有情者",
    177: "是有力而非力之全，格之高而次者也",
    179: "以其无力也。是皆格之低而无用者也",
    181: "或一字而有千钧之力，或半字而败全局之美",
}

CASES = [
    ("乙生酉月辛透丁刚（书：三者皆备，极等之贵）",
     {"year": "辛酉", "month": "丁酉", "day": "乙卯", "hour": "己卯"}, "中和"),
    ("丙生子月癸透庚露坐寅午（书：三者皆均，遂成大贵）",
     {"year": "癸亥", "month": "戊子", "day": "丙寅", "hour": "庚午"}, "中和"),
]

_OK = ("√ 格局高低核对：书六句逐字在位（「有情无情、有力无力」总纲／「三者皆备，极等之贵」／"
       "「格之最高」「格之高而次」「格之低而无用」三档名）；引擎只有日主一方净力标量"
       "（偏旺/偏弱/中和 ＋ score），`factors` 不带力度，无三方联合判据；"
       "书标「极等之贵」的两例引擎均报「中和」")

_CACHE: dict[str, str] = {}


def _text(path: Path) -> str:
    k = str(path)
    if k not in _CACHE:
        _CACHE[k] = path.read_text(encoding="utf-8")
    return _CACHE[k]


def _line(path: Path, n: int) -> str:
    return _text(path).splitlines()[n - 1]


def _report(errs: list[str]) -> int:
    if errs:
        print("× 格局高低核对未过：")
        for e in errs:
            print("   -", e)
        return 1
    print(_OK)
    return 0


# ============================================================ ① 书证
def check_book(errs: list[str]) -> None:
    for n, frag in BOOK.items():
        if frag not in _line(ZP, n):
            errs.append(f"源L{n} 未见逐字：{frag[:20]}…")


# ============================================================ ② 引擎：无三方力度、无高低档
def check_engine(errs: list[str]) -> None:
    import bazi_factors.strength as S
    from chart import chart_from_pillars
    chart = chart_from_pillars({"year": "辛酉", "month": "丁酉", "day": "乙卯", "hour": "己卯"})
    st = S.strength_and_pattern(chart) or {}
    if st.get("strength") not in ("偏旺", "偏弱", "中和"):
        errs.append(f"strength 取值 {st.get('strength')!r} 越出三档——口径已变，本批引用须重核")
    for k in st:
        if k.endswith("_li") or k.endswith("_force") or "有力" in str(k) or "力度" in str(k):
            errs.append(f"strength 块出现力度分项 `{k}`——三方力度似已落地，须重核")
    src = _text(STRENGTH)
    if "def god_force" in src or "god_force" in src:
        errs.append("strength.py 出现逐神力度函数 `god_force`——本批「无三方力度」结论须重核")
    for kw in ("极等", "格之最高", "格之高而次", "格之低而无用"):
        if kw in src:
            errs.append(f"strength.py 出现「{kw}」——高低档似已落地，须重核")
    # factors 只记名不带力：每柱键集合须恰为 {hidden_stems, ten_gods, stem_ten_god}
    from chart import chart_from_pillars as cfp
    from analyze import analyze as an
    r = an(cfp({"year": "辛酉", "month": "丁酉", "day": "乙卯", "hour": "己卯"}))
    for pk, pv in (r.get("factors") or {}).items():
        if set(pv) != {"hidden_stems", "ten_gods", "stem_ten_god"}:
            errs.append(f"factors[{pk}] 的键集合变了：{sorted(pv)}——factors 已带力度，须重核")


# ============================================================ ③ 实证
def check_case(errs: list[str]) -> None:
    from chart import chart_from_pillars
    from analyze import analyze
    for name, ps, want in CASES:
        st = analyze(chart_from_pillars(dict(ps))).get("strength") or {}
        got = st.get("strength")
        if got != want:
            errs.append(f"{name}：strength={got}，与登记的 {want} 不同——实证锚变了")
        if st.get("pattern_cheng_bai") not in ("成格", "破格", "救应成格"):
            errs.append(f"{name}：pattern_cheng_bai={st.get('pattern_cheng_bai')!r} 越出成/败两档"
                        f"（救应成格是成子类，781 批 BC005 后可出现）")


# ============================================================ ④ 变异自证
def check_mutations(errs: list[str]) -> None:
    e: list[str] = []
    saved = _text(ZP)
    try:
        _CACHE[str(ZP)] = saved.replace("三者皆备，极等之贵", "三者皆备，极等之富", 1)
        check_book(e)
    finally:
        _CACHE[str(ZP)] = saved
    if not e:
        errs.append("变异①未被识别：改书句仍判通过")

    e = []
    saved_src = _text(STRENGTH)
    try:
        _CACHE[str(STRENGTH)] = saved_src + '\n_GEDI = "格之最高"\n'
        check_engine(e)
    finally:
        _CACHE[str(STRENGTH)] = saved_src
    if not e:
        errs.append("变异②未被识别：源码塞入高低档名仍判通过")

    e = []
    import bazi_factors.strength as S
    orig = S.strength_and_pattern
    try:
        def patched(chart_json):
            out = dict(orig(chart_json))
            out["ushen_force"] = 1.0
            return out

        S.strength_and_pattern = patched
        check_engine(e)
    finally:
        S.strength_and_pattern = orig
    if not e:
        errs.append("变异③未被识别：给 strength 块加 `ushen_force` 仍判通过")


def main() -> int:
    errs: list[str] = []
    for fn in (check_book, check_engine, check_case, check_mutations):
        fn(errs)
    return _report(errs)


if __name__ == "__main__":
    raise SystemExit(main())
