# -*- coding: utf-8 -*-
"""用神「纯／杂」与「有情／无情」、相神三层判据：书上四章，引擎零字段（627 批立）。

一、书（《子平真诠评注》论用神纯杂·论用神有情无情·论相神紧要·论杂气）
  · 源L161「用神既有变化，则变化之中，遂分纯、杂。纯者吉，杂者凶。」
  · 源L163「何谓纯？互用而两相得者是也。如辛生寅月，甲丙并透，财与官相生，两相得也。」
  · 源L165「何谓杂？互用而两不相谋者是也。如壬生未月，乙己并透，官与伤相克，两不相谋也。
            甲生辰月，戊壬并透，印与财相克，亦两不相谋也。」
  · 源L169「然其理之大纲，亦在有情无情、有力无力之间而已。」
  · 源L171「故甲透酉官，透丁合壬，是谓合伤存官，遂成贵格，以其有情也。」
  · 源L209「月令既得用神，则别位亦必有相，若君之有相，辅者是也。」
  · 源L215「相神无破，贵格已成；相神相伤，立败其格。」
  · 源L221「一透则一用，兼透则兼用，透而又会，则透与会并用。其合而有情者吉，其合而无情者则不吉。」
  · 源L223「何谓有情？顺而相成者是也。」
  · 源L225「何谓无情？逆而相背者是也。」

二、书的分层
  ① 纯／杂：两神「互用」时相得（相生、或相克而得其当）为纯，两不相谋为杂（源L161–L165）。
  ② 有情／无情：看透干与会支「合」的方向，顺而相成为有情、逆而相背为无情（源L223／L225）；
     且书再分两档「有情而卒成无情」「无情而终有情」（源L227／L229）。
  ③ 相神：月令用神之外的「辅者」，一说「相神无破，贵格已成；相神相伤，立败其格」（源L209／L215）。
  书上把「格局高低」的大纲直接落在这三对上（源L169），不是一条成/败二分。

三、引擎现状
  · `analyze` 的全部输出键（top-level 32 个＋conclusion 26 个）里，**没有**纯、杂、有情、无情、相神任何一项。
  · `bazi/scripts/**/*.py` 全目录内「纯杂」「有情」「无情」「相神」四词**零命中**。
  · 格局成败只有一个二元读数：`pattern_cheng_bai` ∈ {成格, 破格}（`congrge.py` 的 `_cb(...)` 只有这两个取值）。
  ⇒ 书用三对判据描述「格局高低」，引擎压成一条成/败。

四、实证
  · 壬生未月、乙己并透（书 L165 的「杂」例）：引擎「正官格」＋二元成败，无「杂」读数。
  · 甲生辰月、戊壬并透（书 L165 第二例）：引擎「偏财格」＋二元成败，无「杂」读数。
本批只登记、不改判据（纯杂/有情是无量化的定性判据，书上只给例不给权重；落成标签需先裁口径）。

对应文档：`bazi/references/bazi_chunza_youqing.md`（627 批）。
"""
from __future__ import annotations

import os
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
SCRIPTS = BAZI / "scripts"

BOOK = {
    161: "用神既有变化，则变化之中，遂分纯、杂。纯者吉，杂者凶",
    163: "何谓纯？互用而两相得者是也。如辛生寅月，甲丙并透，财与官相生，两相得也",
    165: "何谓杂？互用而两不相谋者是也。如壬生未月，乙己并透，官与伤相克，两不相谋也",
    169: "然其理之大纲，亦在有情无情、有力无力之间而已",
    171: "是谓合伤存官，遂成贵格，以其有情也",
    209: "月令既得用神，则别位亦必有相，若君之有相，辅者是也",
    215: "相神无破，贵格已成；相神相伤，立败其格",
    221: "一透则一用，兼透则兼用，透而又会，则透与会并用。其合而有情者吉，其合而无情者则不吉",
    223: "何谓有情？顺而相成者是也",
    225: "何谓无情？逆而相背者是也",
}

KEYWORDS = ("纯杂", "有情", "无情", "相神")

CASES = [
    ("壬生未月乙己并透（书的「杂」例）", {"year": "己未", "month": "乙未", "day": "壬午", "hour": "己酉"}, "正官格"),
    ("甲生辰月戊壬并透（书的「杂」例二）", {"year": "壬申", "month": "戊辰", "day": "甲午", "hour": "戊辰"}, "偏财格"),
]

_OK = ("√ 纯杂·有情·相神核对：书十句逐字在位（「纯者吉，杂者凶」／「有情无情、有力无力」／"
       "「相神无破，贵格已成；相神相伤，立败其格」）；引擎输出 32＋26 个键里无纯杂／有情／无情／相神，"
       "`scripts/**.py` 四词零命中，格局成败只有「成格／破格」二元")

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
        print("× 纯杂·有情·相神核对未过：")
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


# ============================================================ ② 引擎：三层判据零字段
def check_engine(errs: list[str]) -> None:
    from chart import chart_from_pillars
    from analyze import analyze
    r = analyze(chart_from_pillars({"year": "己未", "month": "乙未", "day": "壬午", "hour": "己酉"}))
    keys = set(r.keys()) | set((r.get("conclusion") or {}).keys())
    for kw in KEYWORDS:
        if any(kw in k for k in keys):
            errs.append(f"输出键里出现「{kw}」——三层判据似已落地，须重核")
    # 源码零命中（全目录）
    for dirpath, _, files in os.walk(SCRIPTS):
        for f in files:
            if not f.endswith(".py"):
                continue
            s = _text(Path(dirpath) / f)
            for kw in KEYWORDS:
                if kw in s:
                    errs.append(f"{(Path(dirpath) / f).relative_to(BAZI)} 出现「{kw}」——本批「零命中」结论须重核")
    # 成败取值封闭：只有成格／破格
    cb = _text(BAZI / "scripts" / "bazi_factors" / "congrge.py")
    for v in ("成中有败", "败中有成", "纯", "杂"):
        pass
    if '_cb("成中有败"' in cb or '_cb("败中有成"' in cb:
        errs.append("congrge.py 出现三档以上成败取值——二元口径已变，本批引用须重核")


# ============================================================ ③ 实证
def check_case(errs: list[str]) -> None:
    from chart import chart_from_pillars
    from analyze import analyze
    for name, ps, want_pattern in CASES:
        c = analyze(chart_from_pillars(dict(ps))).get("conclusion") or {}
        got = c.get("pattern")
        cb = c.get("pattern_cheng_bai")
        if got != want_pattern:
            errs.append(f"{name}：格名为 {got}，与登记的 {want_pattern} 不同——实证锚变了")
        if cb not in ("成格", "破格"):
            errs.append(f"{name}：pattern_cheng_bai={cb!r} 不在{{成格,破格}}内——二元口径已变")
        for kw in KEYWORDS:
            if any(kw in str(k) for k in c):
                errs.append(f"{name}：输出含「{kw}」键——须重核")


# ============================================================ ④ 变异自证
def check_mutations(errs: list[str]) -> None:
    e: list[str] = []
    saved = _text(ZP)
    try:
        _CACHE[str(ZP)] = saved.replace("纯者吉，杂者凶", "纯者吉，杂者吉", 1)
        check_book(e)
    finally:
        _CACHE[str(ZP)] = saved
    if not e:
        errs.append("变异①未被识别：改书句仍判通过")

    e = []
    probe = BAZI / "scripts" / "bazi_factors" / "_probe627.py"
    try:
        probe.write_text('"""相神·纯杂探针"""\nV = "纯"\n', encoding="utf-8")
        check_engine(e)
    finally:
        if probe.exists():
            probe.unlink()
    if not e:
        errs.append("变异②未被识别：scripts 目录塞入含「相神／纯」的模块仍判零命中")

    e = []
    saved_cb = _text(BAZI / "scripts" / "bazi_factors" / "congrge.py")
    try:
        _CACHE[str(BAZI / "scripts" / "bazi_factors" / "congrge.py")] = \
            saved_cb.replace('return _cb("成格", _CB["cheng_structure"])',
                             'return _cb("成中有败", _CB["cheng_structure"])', 1)
        check_engine(e)
    finally:
        _CACHE[str(BAZI / "scripts" / "bazi_factors" / "congrge.py")] = saved_cb
    if not e:
        errs.append("变异③未被识别：congrge 出现三档成败取值仍判通过")


def main() -> int:
    errs: list[str] = []
    for fn in (check_book, check_engine, check_case, check_mutations):
        fn(errs)
    return _report(errs)


if __name__ == "__main__":
    raise SystemExit(main())
