# -*- coding: utf-8 -*-
"""行运「成格变格裁决层」名实不符：自称书第二十六章，实现只覆盖支结构六机制，书明说的「透干」路径无（625 批立）。

一、书（《子平真诠评注》第二十六章「论行运成格变格」）逐字
  · 源L325「命之格局，成于八字，然配之以运，亦有成格变格之要权。其成格变格，较之喜忌祸福尤重。」
  · 源L327「何为成格？本命用神，成而未全，从而就之者是也。如丁生辰月，透壬为官，而运逢申子以会之；
            乙生辰月，或申或子会印成局，而运逢壬癸以透之。如此之类，皆成格也。」
  · 源L329「何为变格？如丁生辰月，透壬为官，而运逢戌，透出辰中伤官；壬生戌月，丁己并透，而支又会寅会午，
            作财旺生官矣，而运逢戊土，透出戌中七煞；壬生亥月，透己为用，作建禄用官矣，而运逢卯未，会亥成本，又化建禄为伤。」
  · 源L331「然亦有逢成格而不喜者，何也？如壬生午月，运透己官，而本命有甲乙之类是也。」
  · 源L333「又有逢变格而不忌者，何也？如丁生辰月，透壬用官，逢戊而命有甲；壬生亥月，透己用官，运逢卯未，而命有庚辛之类是也。」
  · 源L335「成格变格，关系甚大，取运者其细详之。」

二、书给的三条成格路径里，两条是**透干**
  · 成格例一：运逢申子「以会之」——**支**（三合）；
  · 成格例二：运逢壬癸「以透之」——**干**；
  · 变格例一：运逢戌「透出辰中伤官」——**支的藏干透出**；
  · 变格例二：运逢戊土「透出戌中七煞」——**干**；
  · 变格例三：运逢卯未「会亥成木」——**支**（三合）。
  ⇒ 五例里三例走干、两例走支。

三、引擎现状（`dayun.py` `judge_dayun_cheng_bai`，自称「大运成格变格裁决层」）
  · `_CHENG_VERDICT_BY_KIND` 只映射 `yindong_relations` 的六个 kind：
    `bu_san_he_di_san_zhi`／`san_he_ban_he`／`gan_yin_chu_yi_ju` → 成格引动；
    `xing_ru_mu`／`zhi_chong_ming`（＋填实等）→ 变格引动。
  · 六个 kind **全是支结构**（`gan_yin_chu_yi_ju` 只是「运干五行＝本具全局五行」，不是十神）。
  · **运干的十神身份（透官、透煞、透伤、透印）完全不进场** ⇒ 书五例里的三例（透壬癸／透戊／透辰中伤官）无对应路径。
  · 书的两条反向限缩（源L331「成格而不喜」要看「本命有甲乙」、源L333「变格而不忌」要看「命有甲／庚辛」）亦无实现。
  · `守局` 分支文案写「本命格局成败结论维持不变」——但按书，运干透十神本身就是变格的主要路径；
    该层连运干十神都没读，却对这类运步下「维持不变」的判语。
本批只登记、不改判据（改则动 verdict 与读数，且要先定「透干路径怎么落」）。

对应文档：`bazi/references/bazi_xingyun_chengbian.md`（625 批）。
"""
from __future__ import annotations

import json
import re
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
DAYUN = BAZI / "scripts" / "bazi_factors" / "dayun.py"

BOOK = {
    325: "命之格局，成于八字，然配之以运，亦有成格变格之要权。其成格变格，较之喜忌祸福尤重",
    327: "何为成格？本命用神，成而未全，从而就之者是也。如丁生辰月，透壬为官，而运逢申子以会之",
    329: "何为变格？如丁生辰月，透壬为官，而运逢戌，透出辰中伤官",
    331: "然亦有逢成格而不喜者，何也？如壬生午月，运透己官，而本命有甲乙之类是也",
    333: "又有逢变格而不忌者，何也？如丁生辰月，透壬用官，逢戊而命有甲",
    335: "成格变格，关系甚大，取运者其细详之",
}
# 源L327／L329 里走「干」的两句（本批的核心：书有、引擎无）
GAN_PATHS = {
    327: "而运逢壬癸以透之",
    329: "而运逢戊土，透出戌中七煞",
}

_OK = ("√ 行运成格变格核对：书第二十六章六句逐字在位，五例里三例走「透干」；"
       "引擎 `judge_dayun_cheng_bai` 的六个 verdict kind 全是支结构（无任何透干路径），"
       "书的两条反向限缩（成格而不喜／变格而不忌）亦无；「守局」却对连运干十神都没读的运步下「维持不变」判语")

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
        print("× 行运成格变格核对未过：")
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
    for n, frag in GAN_PATHS.items():
        if frag not in _line(ZP, n):
            errs.append(f"源L{n} 的「透干」路径句不见了：{frag[:16]}…")


# ============================================================ ② 引擎只覆盖支结构
def check_engine(errs: list[str]) -> None:
    from bazi_factors import dayun as D
    kinds = set(D._CHENG_VERDICT_BY_KIND)
    expect = {"bu_san_he_di_san_zhi", "san_he_ban_he", "gan_yin_chu_yi_ju",
              "xing_ru_mu", "zhi_chong_ming"}
    if not expect <= kinds:
        errs.append(f"verdict 映射缺支结构 kind：{sorted(expect - kinds)}")
    # 任何「透干」类 kind 都不存在（这就是缺陷本体）
    tou = [k for k in kinds if "tou" in k or "透" in str(D._CHENG_VERDICT_BY_KIND[k][1])]
    if tou:
        errs.append(f"映射里出现了「透干」路径 {tou}——若已补，625 须重写")
    # 运干十神：大运表里算了（ten_god 字段），但裁决层不用——verdict 映射与裁决函数里零命中
    src = _text(DAYUN)
    if '"ten_god": main_god' not in src:
        errs.append("大运表已不再记 ten_god——「算了但不用」的对照须重核")
    seg = src[src.find("def judge_dayun_cheng_bai"):]
    if "ten_god" in seg or "main_god" in seg:
        errs.append("裁决层开始读运干十神——本批的「不进场」结论须重核")
    # 反向限缩无实现
    for kw in ("而不喜", "而不忌"):
        if kw in src:
            errs.append(f"dayun.py 出现「{kw}」——书的反向限缩似已落地，须重核")


# ============================================================ ③ 实证：守局覆盖了书里的透干变格路径
def check_case(errs: list[str]) -> None:
    from chart import chart_from_pillars
    from analyze import analyze
    c = chart_from_pillars({"year": "壬子", "month": "壬辰", "day": "丁酉", "hour": "甲辰"})
    c["birth"] = {"gender": "男", "datetime": "2000-04-16 10:00"}
    r = analyze(c)
    verdicts = {v["dayun"]: v["verdict"] for v in (r.get("dayun_cheng_bai") or [])}
    if not verdicts:
        errs.append("实证盘未产出 dayun_cheng_bai（大运层未接线）")
        return
    allowed = {"成格引动", "变格引动", "守局"}
    for gz, vd in verdicts.items():
        for x in vd:
            if x not in allowed:
                errs.append(f"{gz} 出现新 verdict 名 {x}——本批的分类断言须重核")
    # 己亥／庚子两步：运干透十神（己＝食神、庚＝正财），支无引动 ⇒ 引擎判「守局」
    for gz in ("己亥", "庚子"):
        if gz in verdicts and verdicts[gz] != ["守局"]:
            errs.append(f"{gz} 不再是「守局」（现 {verdicts[gz]}）——实证锚变了")
    # 「守局」文案断言：写着「维持不变」
    detail = next((v.get("basis") for v in (r.get("dayun_cheng_bai") or [])
                   if v["verdict"] == ["守局"]), "")
    if "维持不变" not in str(detail):
        errs.append("「守局」文案不再写「维持不变」——本批引用须重核")


# ============================================================ ④ 变异自证
def check_mutations(errs: list[str]) -> None:
    e: list[str] = []
    saved = _text(ZP)
    try:
        _CACHE[str(ZP)] = saved.replace("而运逢壬癸以透之", "而运逢壬癸以会之")
        check_book(e)
    finally:
        _CACHE[str(ZP)] = saved
    if not e:
        errs.append("变异①未被识别：动「透干」路径句仍判通过")

    e = []
    from bazi_factors import dayun as D
    saved_map = dict(D._CHENG_VERDICT_BY_KIND)
    try:
        D._CHENG_VERDICT_BY_KIND = dict(saved_map)
        D._CHENG_VERDICT_BY_KIND["gan_tou_shi_shen"] = ("变格引动", "运干透出十神 ⇒ 变格")
        check_engine(e)
    finally:
        D._CHENG_VERDICT_BY_KIND = saved_map
    if not e:
        errs.append("变异②未被识别：往映射里塞「运干透十神」仍判「无透干路径」")

    e = []
    saved_src = _text(DAYUN)
    try:
        _CACHE[str(DAYUN)] = saved_src + "\n# 逢成格而不喜者\n"
        check_engine(e)
    finally:
        _CACHE[str(DAYUN)] = saved_src
    if not e:
        errs.append("变异③未被识别：源码里出现「而不喜」仍判「无反向限缩」")


def main() -> int:
    errs: list[str] = []
    for fn in (check_book, check_engine, check_case, check_mutations):
        fn(errs)
    return _report(errs)


if __name__ == "__main__":
    raise SystemExit(main())
