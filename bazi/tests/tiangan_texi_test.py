# -*- coding: utf-8 -*-
"""《滴天髓》天干论：整章只在 narrate 做逐字引文，未进判据层；天干特例（赢甲输乙）无实现（630 批立）。

一、书（《滴天髓阐微》第七「天干」，任注本）
  · 源L242「五阳皆阳丙为最，五阴皆阴癸为至。」
  · 源L245「五阳从气不从势，五阴从势无情义。」
  · 源L248「甲木参天，脱胎要火。春不容金，秋不容土。火炽乘龙，水宕骑虎。地润天和，植立千古。」
  · 源L254「丙火猛烈，欺霜侮雪。能煅庚金，逢辛反怯。土众成慈，水猖显节。」
  · 源L266「庚金带煞，刚健为最。得水而清，得火而锐。土润则生，土干则脆。能赢甲兄，输于乙妹。」
  · 源L269「辛金软弱，温润而清。畏土之叠，乐水之盈。能扶社稷，能救生灵。」
  十干各一首（甲 L248／乙 L251／丙 L254／丁 L257／戊 L260／己 L263／庚 L266／辛 L269／壬 L272／癸 L275），
  每首下带原注与任氏注。

二、这一章里有一批「天干之间的特例」
  · 「能煅庚金，逢辛反怯」：丙克庚是正克，见辛则辛合丙（合而不克）；
  · 「能赢甲兄，输于乙妹」：庚克甲为阳克阳，见乙则乙合庚（合而不克）；
  · 「畏土之叠」／「土众成慈」：同一五行在不同天干上、在不同众寡下的吉忌不同；
  · 「五阳从气不从势，五阴从势无情义」：阴阳干在从格上取向不同。
  这些都不是单纯五行生克能表达的——它们是**天干粒度的特例**。

三、库内现状
  · 数据侧有整章副本：`bazi/data/ditian_sui.json` 的 `day_stem` 恰十干，每干带 `verse`／`notes`／`location`，
    文字为**繁体**（「甲木參天」「乙木雖柔」）——简体检索一律失配。
  · 唯一读取它的脚本是 `scripts/narrate.py`（`_DTS`），只做**逐字引文块**（文案层），
    不进 `analyze`／`chart`／`pattern`（与 `liushen_image`／`nayin_quxiang` 同一口径：仅 narrate 可读）。
  · 判据层**零实现**：`strength`／`congrge`／`dayun` 都不读它；`analyze` 输出没有十干体象类字段。

四、实证：庚日透甲 vs 透乙，引擎读数完全相同
  · 甲子／甲申／庚午／丙子：strength=中和、score −0.55、生扶 2.95、克泄耗 3.5
  · 乙子／甲申／庚午／丙子：strength=中和、score −0.55、生扶 2.95、克泄耗 3.5
  书说「能赢甲兄，输于乙妹」——赢甲与输乙是两种结果，引擎把两者算成一个数。
  （乙庚合若成柱相邻会被识别成「合」，但**合不改变克力权重**，故读数相同。）
本批只登记、不改判据（要落先定「天干粒度特例」的表示法与权重，见 §五）。

对应文档：`bazi/references/bazi_tiangan_texi.md`（630 批）。
"""
from __future__ import annotations

import json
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

DTS_SRC = BAZI / "data" / "sources" / "ditian_sui_chanwei_dz.dz.txt"
DTS_JSON = BAZI / "data" / "ditian_sui.json"
SCRIPTS = BAZI / "scripts"

BOOK = {
    242: "五阳皆阳丙为最，五阴皆阴癸为至",
    245: "五阳从气不从势，五阴从势无情义",
    248: "甲木参天，脱胎要火。春不容金，秋不容土",
    254: "能煅庚金，逢辛反怯",
    266: "能赢甲兄，输于乙妹",
    269: "辛金软弱，温润而清。畏土之叠，乐水之盈",
}

# 同一庚日盘，只改透出的甲／乙
PAIRS = [
    ("甲透", {"year": "甲子", "month": "甲申", "day": "庚午", "hour": "丙子"},
     (2.95, 3.5, -0.55)),
    ("乙透", {"year": "乙子", "month": "甲申", "day": "庚午", "hour": "丙子"},
     (2.95, 3.5, -0.55)),
]

_OK = ("√ 滴天髓天干论核对：书六句逐字在位（含「能煅庚金，逢辛反怯」「能赢甲兄，输于乙妹」两处天干特例）；"
       "`ditian_sui.json` 十干 verse／notes／location 齐全但文字为繁体；唯一读取者是 `narrate.py`（只做逐字引文）；"
       "判据层零实现——庚日透甲与透乙的生扶／克泄耗／score 完全相同")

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
        print("× 滴天髓天干论核对未过：")
        for e in errs:
            print("   -", e)
        return 1
    print(_OK)
    return 0


# ============================================================ ① 书证
def check_book(errs: list[str]) -> None:
    for n, frag in BOOK.items():
        if frag not in _line(DTS_SRC, n):
            errs.append(f"源L{n} 未见逐字：{frag[:20]}…")


# ============================================================ ② 数据副本与读取面
def check_data(errs: list[str]) -> None:
    d = json.loads(_text(DTS_JSON))
    ds = d.get("day_stem") or {}
    if set(ds) != set("甲乙丙丁戊己庚辛壬癸"):
        errs.append(f"day_stem 十干不齐：{sorted(ds)}")
    for stem, rec in ds.items():
        for k in ("verse", "notes", "location"):
            if not rec.get(k):
                errs.append(f"day_stem[{stem}] 缺 `{k}`")
    # 数据是繁体：简体检索必须失配（这正是「按简体去锚」会永远命不中的地方）
    if "甲木參天" not in "".join(ds["甲"].get("verse") or []):
        errs.append("day_stem[甲].verse 不再是「甲木參天…」（若已转简体，须重核本批的检索口径断言）")
    if "甲木参天" in "".join(ds["甲"].get("verse") or []):
        errs.append("day_stem[甲].verse 出现简体「甲木参天」——数据口径已变")


def check_reader(errs: list[str]) -> None:
    readers = []
    for dirpath, _, files in os.walk(SCRIPTS):
        for f in files:
            if not f.endswith(".py"):
                continue
            s = _text(Path(dirpath) / f)
            if "ditian_sui.json" in s:
                readers.append((Path(dirpath) / f).relative_to(BAZI).as_posix())
    if readers != ["scripts/narrate.py"]:
        errs.append(f"读 ditian_sui.json 的脚本变为 {readers}（本批登记只有 scripts/narrate.py）——须重核")
    # 判据层不读它
    for mod in ("bazi_factors/strength.py", "bazi_factors/congrge.py", "bazi_factors/dayun.py"):
        if "ditian_sui" in _text(BAZI / "scripts" / mod):
            errs.append(f"{mod} 开始读 ditian_sui.json——判据层零实现的前提已变")


# ============================================================ ③ 实证：赢甲输乙无差别
def check_case(errs: list[str]) -> None:
    from chart import chart_from_pillars
    from analyze import analyze
    for name, ps, want in PAIRS:
        st = analyze(chart_from_pillars(dict(ps))).get("strength") or {}
        got = (st.get("sheng_fu"), st.get("ke_xie_hao"), st.get("strength_score"))
        if got != want:
            errs.append(f"{name}：生扶/克泄耗/score={got}，与登记的 {want} 不同——实证锚变了")
    # 两盘必须相同（书说赢甲输乙两种结果，引擎给一个数）
    st_a = analyze(chart_from_pillars(dict(PAIRS[0][1]))).get("strength") or {}
    st_b = analyze(chart_from_pillars(dict(PAIRS[1][1]))).get("strength") or {}
    if (st_a.get("ke_xie_hao"), st_a.get("strength_score")) != (st_b.get("ke_xie_hao"), st_b.get("strength_score")):
        errs.append("庚日透甲与透乙的读数不再相同——「赢甲输乙」似已落地，须重核")
    for k in st_a:
        if "trait" in str(k) or "体象" in str(k):
            errs.append(f"strength 出现十干体象判据 `{k}`——判据层零实现的前提已变")


# ============================================================ ④ 变异自证
def check_mutations(errs: list[str]) -> None:
    e: list[str] = []
    saved = _text(DTS_SRC)
    try:
        _CACHE[str(DTS_SRC)] = saved.replace("能赢甲兄，输于乙妹", "能赢甲兄，胜于乙妹", 1)
        check_book(e)
    finally:
        _CACHE[str(DTS_SRC)] = saved
    if not e:
        errs.append("变异①未被识别：改书句仍判通过")

    e = []
    probe = BAZI / "scripts" / "bazi_factors" / "_probe630.py"
    try:
        probe.write_text('"""读 ditian_sui.json 的探针"""\nP = "ditian_sui.json"\n', encoding="utf-8")
        check_reader(e)
    finally:
        if probe.exists():
            probe.unlink()
    if not e:
        errs.append("变异②未被识别：scripts 里多出第二处读取仍判「只有 narrate」")

    e = []
    saved_json = _text(DTS_JSON)
    try:
        d = json.loads(saved_json)
        d["day_stem"]["甲"]["verse"] = ["甲木参天，脱胎要火。"]
        _CACHE[str(DTS_JSON)] = json.dumps(d, ensure_ascii=False, indent=2)
        check_data(e)
    finally:
        _CACHE[str(DTS_JSON)] = saved_json
    if not e:
        errs.append("变异③未被识别：数据副本改成简体仍判通过")


def main() -> int:
    errs: list[str] = []
    for fn in (check_book, check_data, check_reader, check_case, check_mutations):
        fn(errs)
    return _report(errs)


if __name__ == "__main__":
    raise SystemExit(main())
