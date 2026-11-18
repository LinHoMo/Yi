# -*- coding: utf-8 -*-
"""定格只读月令本气：书三条变化路径（透干／会支／兼格）零实现（626 批立）。

一、书（《子平真诠评注》，论用神·用神变化·论杂气三章）
  · 源L134「然亦有月令无用神者，将若之何？如木生寅卯，日与月同，本身不可为用，必看四柱有无财官煞食透干会支，另取用神；然终以月令为主，然后寻用」
       ——建禄月劫不是「定格即止」，要「透干会支」另取用神。
  · 源L150「用神既主月令矣，然月令所藏不一，而用神遂有变化。如十二支中，除子午卯酉外，余皆有藏…
            假使寅月为提，不透甲而透丙，则如知府不临郡，而同知得以作主」——本气不透、他神透，用神随之改。
  · 源L152「故若丁生亥月，本为正官，支全卯未，则化为印。己生申月，本属伤官。藏庚透壬，则化为财。」
  · 源L154「变之而善…如辛生寅月，逢丙而化财为官；壬生戌月逢辛而化煞为印…癸生寅月，月令伤官秉令，
            藏甲透丙，会午会戌，则寅午戌三合，伤化为财；加以丙火透出，完全作为财论」
  · 源L157「又有变之而不失本格者。如辛生寅月，透丙化官，而又透甲，格成正财，正官乃其兼格也」
  · 源L219「四墓者，杂气也…透干会取其清者用之，杂而不杂也」——杂气取用靠「透干会取清」。

二、书的三条路径
  ① 透干改格：本气不透而他藏透（源L150／L152／L154）——「藏庚透壬则化为财」。
  ② 会支改格：支成三合局而化（源L152「支全卯未，则化为印」／源L154「会午会戌…伤化为财」）。
  ③ 兼格：两神并透、本格之外另记一格（源L157「格成正财，正官乃其兼格也」）。
  另加 建禄月劫「透干会支另取用神」（源L134）、杂气「透干会取清」（源L219）。

三、引擎现状（`bazi/scripts/bazi_factors/strength.py`）
  · 定格一行：`pattern = PATTERN_BY_MONTH_GOD.get(month_main_god, "")`
    —— `month_main_god` 是**月支本气藏干的十神**，11 项固定映射（正官→正官格 … 比肩→建禄格 劫财→月刃格）。
  · `pattern_basis` 只写「月令本气十神=…」。
  · **透干不读**：四柱天干里透出什么十神，对格名零影响。
  · **会支不读**：支成三合局不参与定格（三合只进强弱权重的 `ju_bonus`）。
  · **兼格**：626 批时输出里没有任何「兼格」字段；642–644 批把三条路径依次做成**登记型读数**
    （`strength.pattern_tou_gan`／`pattern_hui_zhi`／`pattern_jian_ge`），格名仍不合并——
    故本测试第 ② 组改为「兼格只许出现在登记型子字段、定格行仍由本气定」。
四、实证（书三例，盘按书意构造）
  · 己生申月、藏庚透壬 → 书「本属伤官，藏庚透壬，则化为财」；引擎仍「伤官格」。
  · 癸生寅月、藏甲透丙、会午会戌 → 书「伤化为财」；引擎仍「伤官格」。
  · 乙生申月、透壬 → 书「透壬化印」；引擎仍「正官格」（申本气庚为正官）。
本批只登记、不改判据（改则动全部盘面的格名与 61／279 例读数，且须先裁「708 三条路径先做哪条」）。

对应文档：`bazi/references/bazi_dingge_bianhua.md`（626 批）。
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
    134: "必看四柱有无财官煞食透干会支，另取用神",
    150: "假使寅月为提，不透甲而透丙，则如知府不临郡，而同知得以作主",
    152: "己生申月，本属伤官。藏庚透壬，则化为财",
    154: "癸生寅月，月令伤官秉令，藏甲透丙，会午会戌，则寅午戌三合，伤化为财",
    157: "格成正财，正官乃其兼格也",
    219: "透干会取其清者用之，杂而不杂也",
}

# 书三例 → 引擎实测格名（书意见三、四节）
CASES = [
    ("己生申月藏庚透壬，书化为财", {"year": "壬申", "month": "戊申", "day": "己巳", "hour": "壬申"}, "伤官格"),
    ("癸生寅月藏甲透丙会午戌，书伤化为财", {"year": "丙午", "month": "甲寅", "day": "癸亥", "hour": "壬子"}, "伤官格"),
    ("乙生申月透壬，书化印", {"year": "壬申", "month": "戊申", "day": "乙亥", "hour": "壬午"}, "正官格"),
]

_OK = ("√ 定格变化核对：书六句逐字在位（透干改格／会支改格／兼格／建禄透干会支另取／杂气透干会取清）；"
       "引擎定格只读 `PATTERN_BY_MONTH_GOD[月支本气十神]` 一处，透干与会支对格名零影响；"
       "兼格自 644 批起只作 `strength.pattern_jian_ge` 子字段（格名不合并）；"
       "书三例（己申透壬／癸寅透丙会午戌／乙申透壬）引擎仍按本气出格")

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
        print("× 定格变化核对未过：")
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


# ============================================================ ② 引擎：定格只读本气
def check_engine(errs: list[str]) -> None:
    from bazi_factors._common import PATTERN_BY_MONTH_GOD as P
    expect = {"正官": "正官格", "偏官": "偏官格", "七杀": "偏官格", "正印": "正印格",
              "偏印": "偏印格", "食神": "食神格", "伤官": "伤官格", "正财": "正财格",
              "偏财": "偏财格", "比肩": "建禄格", "劫财": "月刃格"}
    if set(P) != set(expect) or any(P[k] != v for k, v in expect.items()):
        errs.append("PATTERN_BY_MONTH_GOD 映射被改（11 项／取值须与本批读数一致）")
    src = _text(STRENGTH)
    if 'pattern = PATTERN_BY_MONTH_GOD.get(month_main_god' not in src:
        errs.append("定格那一行不再只读月令本气十神——本批结论须重核")
    if '月令本气十神=' not in src:
        errs.append("pattern_basis 不再写「月令本气十神=」——本批引用须重核")
    # 兼格：644 批已落地为「登记型读数」`strength.pattern_jian_ge`，
    #   故本组断言改为**只许出现在该子字段的产出处**，`pattern` 仍不得合并成「正格+兼格」
    jian_places = src.count("兼格")
    if jian_places == 0:
        errs.append("strength.py 已无「兼格」——644 批的登记型实现在位否，须重核")
    if '"pattern_jian_ge"' not in src:
        errs.append("缺 `pattern_jian_ge` 子字段——兼格是登记型，须挂在 strength 里")
    if 'pattern = PATTERN_BY_MONTH_GOD.get(month_main_god' not in src:
        errs.append("定格行被兼格逻辑接管——正格仍必须由月令本气定")
    # 无「透干改格」判据：定格段内不出现「透」
    seg = src[src.find("pattern = PATTERN_BY_MONTH_GOD"):src.find("from_kind, from_type")]
    if "透" in seg:
        errs.append("定格段出现「透」——透干改格似已实现，须重核")


# ============================================================ ③ 实证三例
def check_case(errs: list[str]) -> None:
    from chart import chart_from_pillars
    from analyze import analyze
    for name, ps, want in CASES:
        r = analyze(chart_from_pillars(dict(ps)))
        got = (r.get("conclusion") or {}).get("pattern")
        if got != want:
            errs.append(f"{name}：格名为 {got}，与登记的 {want} 不同——实证锚变了")
        for k in (r.get("conclusion") or {}):
            if "兼格" in k:
                errs.append(f"{name}：输出出现「{k}」——兼格已落地，须重核")


# ============================================================ ④ 变异自证
def check_mutations(errs: list[str]) -> None:
    e: list[str] = []
    saved = _text(ZP)
    try:
        _CACHE[str(ZP)] = saved.replace("藏庚透壬，则化为财", "藏庚透壬，则化为食", 1)
        check_book(e)
    finally:
        _CACHE[str(ZP)] = saved
    if not e:
        errs.append("变异①未被识别：改书句仍判通过")

    e = []
    from bazi_factors import _common as C
    saved_map = dict(C.PATTERN_BY_MONTH_GOD)
    try:
        C.PATTERN_BY_MONTH_GOD = dict(saved_map)
        C.PATTERN_BY_MONTH_GOD["伤官化财"] = "财格（化）"
        check_engine(e)
    finally:
        C.PATTERN_BY_MONTH_GOD = saved_map
    if not e:
        errs.append("变异②未被识别：往映射加「透干化格」项仍判通过")

    e = []
    saved_src = _text(STRENGTH)
    # 644 批把「兼格」改成登记型读数后，本组变异跟着换靶：**摘掉 `pattern_jian_ge` 接线**
    # 必须判红（原「塞『兼格』二字」的靶已失效——现在源码里本来就该有这两个字）
    try:
        _CACHE[str(STRENGTH)] = "\n".join(l for l in saved_src.splitlines()
                                          if '"pattern_jian_ge"' not in l)
        check_engine(e)
    finally:
        _CACHE[str(STRENGTH)] = saved_src
    if not e:
        errs.append("变异③未被识别：摘掉 `pattern_jian_ge` 接线后仍判通过")


def main() -> int:
    errs: list[str] = []
    for fn in (check_book, check_engine, check_case, check_mutations):
        fn(errs)
    return _report(errs)


if __name__ == "__main__":
    raise SystemExit(main())
