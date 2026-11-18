# -*- coding: utf-8 -*-
"""驿马／咸池／华盖：三张表与书四组全同，但 code 零引注、且取柱口径与书「以日主为主」不同（624 批立）。

一、书三处起例，逐字（均在《命理探源》同一章，各引一部书）
  · 驿马：源L765「《渊海子平》云：申子辰马在寅，寅午戌马在申，巳酉丑马在亥，亥卯未马在巳。」
  · 咸池：源L855「《三命通会》云寅午戌见卯，巳酉丑见午，申子辰见酉，亥卯未见子。」
  · 华盖：源L751「《渊海子平》云：寅午戌见戌，巳酉丑见丑，申子辰见辰，亥卯未见未。」
  另：《三命通会》源L519「火局在申水局在寅金局在亥木局在己」同起例，并自加一句限缩
      「不必执寅午戌申申子辰寅然后为马」。

二、引擎现状
  · `YI_MA`＝水寅／火申／金亥／木巳；`TAO_HUA`＝水酉／火卯／金午／木子；`HUA_GAI`＝水辰／火戌／金丑／木未
    —— 与书四组**全同**（12/12 格）。
  · 但三表在 `shensha.bazi.py` 里**零引注**（上方只有「三合局神煞：驿马、桃花（咸池）、华盖。以年支或日支所在三合局取」），
    `rule_registry.json` 的 `ming.shensha.source.quote` 也不含「马／桃花／华盖」。
  · **取柱口径**：书三处都写「以日主为主」（源L765「以日主为主，如申子辰日，见寅即是」；源L751 同句法），
    引擎 `shensha_at_branches` 却对**日支与年支各起一次**——年支与日支不同局时，同一神煞会出**两组候选**。
本批只登记、不改表、不改取柱（改则动 shensha 读数与 5 例对齐）。

对应文档：`bazi/references/bazi_sanhe_shensha_source.md`（624 批）。
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
BAZI = HERE.parent
if hasattr(sys, "stdout") and hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
for _p in (str(BAZI / "scripts"), str(BAZI / "core")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

TY = BAZI / "data" / "sources" / "mingli_tanyuan_dz.dz.txt"
TH = BAZI / "data" / "sources" / "sanming_tonghui_dz.dz.txt"
SHENSHA = BAZI.parent / "kernel" / "yishu_core" / "variants" / "shensha.bazi.py"
REGISTRY = BAZI / "data" / "rules" / "rule_registry.json"

BOOK = {
    (TY, 765): "申子辰马在寅，寅午戌马在申，巳酉丑马在亥，亥卯未马在巳",
    (TY, 855): "寅午戌见卯，巳酉丑见午，申子辰见酉，亥卯未见子",
    (TY, 751): "寅午戌见戌，巳酉丑见丑，申子辰见辰，亥卯未见未",
}
LIMIT = {(TH, 519): "不必执寅午戌申申子辰寅然后为马"}
DAY_MAIN = {(TY, 767): "以日主为主"}

# 书四组（以三合局首支命名：水＝申子辰、火＝寅午戌、金＝巳酉丑、木＝亥卯未）
BOOK_YI_MA = {"水": "寅", "火": "申", "金": "亥", "木": "巳"}
BOOK_TAO_HUA = {"水": "酉", "火": "卯", "金": "午", "木": "子"}
BOOK_HUA_GAI = {"水": "辰", "火": "戌", "金": "丑", "木": "未"}

_OK = ("√ 驿马／咸池／华盖核对：书三处起例（《命理探源》源L765 引《渊海子平》驿马／源L855 引《三命通会》咸池／"
       "源L751 引《渊海子平》华盖）与引擎三表 12/12 格全同；但三表 code 零引注，"
       "且书「以日主为主」而引擎对年支、日支各起一次（不同局即出两组）")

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
        print("× 驿马／咸池／华盖核对未过：")
        for e in errs:
            print("   -", e)
        return 1
    print(_OK)
    return 0


# ============================================================ ① 书证
def check_book(errs: list[str]) -> None:
    for (path, n), frag in BOOK.items():
        if frag not in _line(path, n):
            errs.append(f"{path.name} 源L{n} 未见起例逐字：{frag[:20]}…")
    if LIMIT[(TH, 519)] not in _line(TH, 519):
        errs.append("《三命通会》源L519 的限缩句不见了")
    if DAY_MAIN[(TY, 767)] not in _line(TY, 767):
        errs.append("《命理探源》源L765「以日主为主」不见了——取柱口径的对照锚断了")


# ============================================================ ② 三表 12/12 全同
def check_tables(errs: list[str]) -> None:
    from yishu_core import shensha as SS
    for name, tbl, want in (("YI_MA", dict(SS.YI_MA), BOOK_YI_MA),
                            ("TAO_HUA", dict(SS.TAO_HUA), BOOK_TAO_HUA),
                            ("HUA_GAI", dict(SS.HUA_GAI), BOOK_HUA_GAI)):
        if tbl != want:
            diff = {k: (tbl.get(k), want.get(k)) for k in set(tbl) | set(want) if tbl.get(k) != want.get(k)}
            errs.append(f"{name} 与书四组不符：{diff}")


# ============================================================ ③ 零引注 + registry
def check_registry(errs: list[str]) -> None:
    src = _text(SHENSHA)
    at = src.find("YI_MA = {")
    if at < 0:
        errs.append("源码里找不到 YI_MA 表")
        return
    head = "\n".join(src[:at].splitlines()[-3:])
    if "源L" in head or "《" in head:
        errs.append("YI_MA 上方已出现引注/书名——「三表零引注」的登记须重核")
    d = json.loads(_text(REGISTRY))
    entry = None
    for item in d.get("rules") or d.get("entries") or []:
        if isinstance(item, dict) and item.get("rule_id") == "ming.shensha":
            entry = item
    if entry is None:
        errs.append("rule_registry.json 里找不到 ming.shensha 条目")
        return
    quote = str((entry.get("source") or {}).get("quote") or "")
    for kw in ("驿马", "桃花", "华盖", "马在寅"):
        if kw in quote:
            errs.append(f"ming.shensha 的 quote 里出现「{kw}」——若三煞已登记，624 须重写")


# ============================================================ ④ 取柱口径：年支与日支各起一次
def check_usage(errs: list[str]) -> None:
    from yishu_core import shensha as SS
    # 日支子（水局→驿马寅）、年支午（火局→驿马申）
    got = SS.shensha_at_branches("甲", "子", year_stem="甲", year_branch="午")
    yi_ma = [x["target_branches"] for x in got if x["name"] == "驿马"]
    if len(yi_ma) != 2:
        errs.append(f"年支与日支不同局时驿马应出两组（源L765 只取日主一组），实得 {yi_ma}")
    if ["寅"] not in yi_ma or ["申"] not in yi_ma:
        errs.append(f"两组驿马取值不合书：{yi_ma}")
    src = _text(SHENSHA)
    if "year_branch" not in src:
        errs.append("源码里已无 year_branch——取柱口径的登记须重核")


# ============================================================ ⑤ 变异自证
def check_mutations(errs: list[str]) -> None:
    # ① 书句被改
    e: list[str] = []
    saved = _text(TY)
    try:
        _CACHE[str(TY)] = saved.replace("申子辰马在寅", "申子辰马在卯", 1)
        check_book(e)
    finally:
        _CACHE[str(TY)] = saved
    if not e:
        errs.append("变异①未被识别：改掉驿马起例仍判通过")

    # ② 表被改一格（只改内存）
    e = []
    from yishu_core import shensha as SS
    saved_tbl = dict(SS.YI_MA)
    try:
        SS.YI_MA = dict(saved_tbl)
        SS.YI_MA["水"] = "卯"
        check_tables(e)
    finally:
        SS.YI_MA = saved_tbl
    if not e:
        errs.append("变异②未被识别：把水局驿马改成卯仍判「12/12 全同」")

    # ③ 往 registry 的 quote 里塞「驿马」
    e = []
    saved_reg = _text(REGISTRY)
    try:
        _CACHE[str(REGISTRY)] = saved_reg.replace('"quote": "甲戊庚牛羊', '"quote": "驿马：申子辰马在寅｜甲戊庚牛羊', 1)
        check_registry(e)
    finally:
        _CACHE[str(REGISTRY)] = saved_reg
    if not e:
        errs.append("变异③未被识别：往 registry 的 quote 里塞驿马仍判通过")


def main() -> int:
    errs: list[str] = []
    for fn in (check_book, check_tables, check_registry, check_usage, check_mutations):
        fn(errs)
    return _report(errs)


if __name__ == "__main__":
    raise SystemExit(main())
