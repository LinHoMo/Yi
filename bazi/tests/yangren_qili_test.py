# -*- coding: utf-8 -*-
"""羊刃／飞刃：书六处同句「禄前一位，惟五阳有之」，引擎五格机械相符；阴干一说未登记（623 批立）。

一、书证（四处同句，逐字）
  · 《子平真诠评注》源L564「阳刃者，劫我正财之神，乃正财之七煞也。禄前一位，惟五阳有之，故为阳刃。」
  · 《渊海子平》源L403「夫阳刃者，号天上之凶星，作人间之恶杀，以禄前一位是也；如甲禄在寅，卯为阳刃。」
  · 《三命通会》源L1768「即禄前一位…惟甲丙戊庚壬五阳干有刃乙丁己辛癸五阴干无刃故曰阳刃」
  · 《神峰通考》源L540「在地为阳刃杀，禄前一位是也。」
二、异说（两说并存，引擎取其一、未登记）
  · 《命理探源》源L863 引《渊海子平》「甲日羊刃在卯，乙日羊刃在辰，丙戊日羊刃在午，丁己日在未，庚日羊刃在酉，辛日羊刃在戌，壬日羊刃在子，癸日羊刃在丑。」
    ——阴干也有刃，且落点＝「禄前一位」对阴干照推（乙禄卯→辰、丁己禄午→未、辛禄酉→戌、癸禄子→丑）。
  · 同书源L869 又斥另一说：「《乾元秘旨》泥于禄前一位为刃之说…误以乙刃在寅，丁己刃在巳，辛刃在申，癸刃在亥，不足为训也。」
三、引擎现状
  · `YANG_REN`＝甲卯／丙午／戊午／庚酉／壬子（五阳，与「禄前一位」5/5 机械相符；阴干 0 入库）；
  · `FEI_REN`＝羊刃之冲（甲酉／丙子／戊子／庚卯／壬午），同书源L863 首句「羊刃 对宫曰飞刃，又曰唐符」；
  · 但两张表在 `kernel/yishu_core/variants/shensha.bazi.py` 里**零引注**（只写「阴干刃说法不一，此处不取」，
    没说「不一」的两说各是什么、依据哪一句）；`rule_registry.json` 的 `ming.shensha.source.quote` 也不含「刃」字。
本批**只登记、不改表**（改则动 shensha 维度读数与 5 例对齐，且要先定阴干刃取哪一派）。

对应文档：`bazi/references/bazi_yangren_source.md`（623 批）。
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

SRC = BAZI / "data" / "sources"
ZP = SRC / "ziping_zhenquan_pingzhu_dz.dz.txt"
YH = SRC / "yuanhai_ziping_dz.dz.txt"
TH = SRC / "sanming_tonghui_dz.dz.txt"
TY = SRC / "mingli_tanyuan_dz.dz.txt"
SF = SRC / "shenfeng_tongkao_dz.dz.txt"
SHENSHA = BAZI.parent / "kernel" / "yishu_core" / "variants" / "shensha.bazi.py"
REGISTRY = BAZI / "data" / "rules" / "rule_registry.json"

BOOK = {
    (ZP, 564): "禄前一位，惟五阳有之，故为阳刃",
    (YH, 403): "以禄前一位是也；如甲禄在寅，卯为阳刃",
    (TH, 1768): "惟甲丙戊庚壬五阳干有刃乙丁己辛癸五阴干无刃故曰阳刃",
    (SF, 540): "在地为阳刃杀，禄前一位是也",
}
# 异说两处
YI_SHANG = {
    (TY, 863): "甲日羊刃在卯，乙日羊刃在辰，丙戊日羊刃在午，丁己日在未，庚日羊刃在酉，辛日羊刃在戌，壬日羊刃在子，癸日羊刃在丑",
    (TY, 869): "误以乙刃在寅，丁己刃在巳，辛刃在申，癸刃在亥，不足为训也",
}
FEI_REN_SRC = {861: "对宫曰飞刃"}

YANG_REN_ENGINE = {"甲": "卯", "丙": "午", "戊": "午", "庚": "酉", "壬": "子"}
# 《命理探源》源L863 那套（阴干亦有刃）
TANYUAN_YIN = {"乙": "辰", "丁": "未", "己": "未", "辛": "戌", "癸": "丑"}

_OK = ("√ 羊刃／飞刃起例核对：书四处逐字「禄前一位，惟五阳有之」（《子平真诠评注》源L564／"
       "《渊海子平》源L403／《三命通会》源L1768／《神峰通考》源L540），引擎 YANG_REN 五格与「禄前一位」"
       "5/5 机械相符、阴干 0 入库；飞刃＝羊刃之冲 5/5；但两表 code 零引注、阴干一说（《命理探源》源L863）未登记")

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
        print("× 羊刃／飞刃起例核对未过：")
        for e in errs:
            print("   -", e)
        return 1
    print(_OK)
    return 0


# ============================================================ ① 书证
def check_book(errs: list[str]) -> None:
    for (path, n), frag in BOOK.items():
        if frag not in _line(path, n):
            errs.append(f"{path.name} 源L{n} 未见羊刃起例逐字：{frag[:18]}…")
    for (path, n), frag in YI_SHANG.items():
        if frag not in _line(path, n):
            errs.append(f"{path.name} 源L{n} 未见异说逐字：{frag[:18]}…")
    if FEI_REN_SRC[861] not in _line(TY, 861):
        errs.append("《命理探源》源L863 未见「对宫曰飞刃」——飞刃的书证锚断了")


# ============================================================ ② 引擎表与「禄前一位」机械关系
def check_mechanism(errs: list[str]) -> None:
    from yishu_core import shensha as SS
    tbl = dict(SS.YANG_REN)
    if tbl != YANG_REN_ENGINE:
        errs.append(f"引擎 YANG_REN 已变：{tbl}——本批的「五阳＝禄前一位」结论须重核")
    # 禄前一位：禄支在十二支环上的下一支；只对阳干
    order = "子丑寅卯辰巳午未申酉戌亥"
    yang = "甲丙戊庚壬"
    bad = []
    for g in yang:
        lu = SS.LU_SHEN[g]
        want = order[(order.index(lu) + 1) % 12]
        if YANG_REN_ENGINE.get(g) != want:
            bad.append(f"{g}:禄{lu}→应{want}实{YANG_REN_ENGINE.get(g)}")
    if bad:
        errs.append("五阳干与「禄前一位」不符：" + "、".join(bad))
    # 阴干 0 入库（书「五阴无刃」）
    if set(YANG_REN_ENGINE) - set(yang):
        errs.append("YANG_REN 出现非阳干：" + str(set(YANG_REN_ENGINE) - set(yang)))
    yin = set("乙丁己辛癸")
    if yin & set(tbl):
        errs.append("YANG_REN 出现阴干格：" + str(yin & set(tbl)))
    # 飞刃 = 羊刃之冲
    forbid = list(SS.FEI_REN)
    if set(forbid) - set(yang):
        errs.append("FEI_REN 出现非阳干：" + str(set(forbid) - set(yang)))
    chong = {"子": "午", "午": "子", "卯": "酉", "酉": "卯", "寅": "申", "申": "寅",
             "巳": "亥", "亥": "巳", "辰": "戌", "戌": "辰", "丑": "未", "未": "丑"}
    for g, r in tbl.items():
        if SS.FEI_REN.get(g) != chong[r]:
            errs.append(f"飞刃不是羊刃之冲：{g} 刃{r} 飞刃{SS.FEI_REN.get(g)}")


# ============================================================ ③ 零引注 + 异说未登记
def check_registry(errs: list[str]) -> None:
    src = _text(SHENSHA)
    for name in ("YANG_REN = {", "FEI_REN = {"):
        at = src.find(name)
        if at < 0:
            errs.append(f"源码里找不到 {name.strip()}")
            continue
        head = "\n".join(src[:at].splitlines()[-3:])
        if "源L" in head or "《" in head:
            errs.append(f"{name.strip()} 上方已出现引注/书名——「零引注」的登记须重核")
    d = json.loads(_text(REGISTRY))
    entry = None
    for item in d.get("rules") or d.get("entries") or []:
        if isinstance(item, dict) and item.get("rule_id") == "ming.shensha":
            entry = item
    if entry is None:
        errs.append("rule_registry.json 里找不到 ming.shensha 条目")
        return
    quote = str((entry.get("source") or {}).get("quote") or "")
    if "刃" in quote:
        errs.append("ming.shensha 的 quote 里出现「刃」——若羊刃已登记，623 须重写")
    # 阴干一说（源L863）未落地：其五个阴干与引擎表无交集
    if TANYUAN_YIN and (set(TANYUAN_YIN) & set(YANG_REN_ENGINE)):
        errs.append("源L863 的阴干刃已与引擎表相交——「阴干 0 入库」须重核")


# ============================================================ ④ 变异自证
def check_mutations(errs: list[str]) -> None:
    # ① 书句被改
    e: list[str] = []
    saved = _text(YH)
    try:
        _CACHE[str(YH)] = saved.replace("以禄前一位是也", "以禄后一位是也")
        check_book(e)
    finally:
        _CACHE[str(YH)] = saved
    if not e:
        errs.append("变异①未被识别：改掉《渊海子平》羊刃句仍判通过")

    # ② 引擎表被改一格（甲卯→寅，只改内存）
    e = []
    from yishu_core import shensha as SS
    saved_tbl = dict(SS.YANG_REN)
    try:
        SS.YANG_REN = dict(saved_tbl)
        SS.YANG_REN["甲"] = "寅"
        check_mechanism(e)
    finally:
        SS.YANG_REN = saved_tbl
    if not e:
        errs.append("变异②未被识别：把甲刃改成寅（禄位本身）仍判「禄前一位」")

    # ③ 阴干刃混入引擎表（只改内存）
    e = []
    try:
        SS.YANG_REN = dict(saved_tbl)
        SS.YANG_REN["乙"] = "辰"
        check_mechanism(e)
    finally:
        SS.YANG_REN = saved_tbl
    if not e:
        errs.append("变异③未被识别：把源L863 的乙刃辰混进引擎表仍判通过")


def main() -> int:
    errs: list[str] = []
    for fn in (check_book, check_mechanism, check_registry, check_mutations):
        fn(errs)
    return _report(errs)


if __name__ == "__main__":
    raise SystemExit(main())
