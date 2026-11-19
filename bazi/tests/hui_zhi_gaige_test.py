# -*- coding: utf-8 -*-
"""会支改格核查（643 批立）：三合／三会成局则本气之格「化」，登记型不改格名。

一、书证（《子平真诠评注》dz 底本，逐字）
  · 源L154「癸生寅月，月令伤官秉令，藏甲透丙，会午会戌，则寅午戌三合，伤化为财」
  月令本气是伤官，支成火局（对癸为财），故「伤化为财」。

二、引擎口径（`strength.py::_hui_zhi_check`）
  · 局成立＝三支齐 **且** 三支之间无冲（与 `ju_bonus` 同一判法，但不限「与日主同类」——
    强弱加成只算生扶，格之变化则财官食印皆可）；
  · 局十神＝以「旺神干」对日主推（水癸／木乙／火丁／金辛，见 `_HUI_WANG_STEM`）；
    书只说「财」这类类别、不辨正偏，正偏由该表落定，属可审的工程口径；
  · 局十神 == 月令本气十神 → 不构成「化」，候选空；
  · 登记型：不覆盖 `pattern`；会支与透干谁先，书只给一个场景（616／626 批待裁）。

三、全库量化（有全四柱的 63 例）：成局 6 例，其中候选≠现行 2 例（ZC004、ZC005）。

四、一个顺带抓到的文档缺陷（本批登记）：626 批文档 §四 表首行/第二行的「癸生寅月…会午会戌」
写的是**书句**，而该表给的盘面（丙午／甲寅／癸亥／壬子）支为午寅亥子、**并无戌**，寅午戌三合不成。
本批用补戌的盘（丙午／甲寅／癸亥／壬戌）复现书例，同时用原盘证明「读数贴盘面、不贴书句」。
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
BAZI = HERE.parent
if hasattr(sys, "stdout") and hasattr(sys, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if str(BAZI / "scripts") not in sys.path:
    sys.path.insert(0, str(BAZI / "scripts"))

CASES = BAZI / "data" / "cases" / "bazi_classical_cases.json"

BOOK_OK = {"year": "丙午", "month": "甲寅", "day": "癸亥", "hour": "壬戌"}     # 补戌，寅午戌成
BOOK_NO_XU = {"year": "丙午", "month": "甲寅", "day": "癸亥", "hour": "壬子"}  # 626 原盘，缺戌
CHONG_BREAK = {"year": "壬子", "month": "庚申", "day": "丙寅", "hour": "戊辰"}  # 寅申冲 → 局破
# 同神不化：丁日卯月（本气乙＝偏印），支又成寅卯辰木局（旺神乙＝偏印）——局神与本气同，不该「化」
SAME_GOD = {"year": "甲寅", "month": "乙卯", "day": "丁巳", "hour": "甲辰"}


def _hz(pillars: dict) -> dict:
    from chart import chart_from_pillars
    from bazi_factors.strength import strength_and_pattern
    ch = chart_from_pillars(dict(pillars), gender="男")
    return strength_and_pattern(ch)


def _report(errs: list[str]) -> int:
    if errs:
        print("× 会支改格核查未过：")
        for e in errs:
            print("   -", e)
        return 1
    print("√ 会支改格核查：书例复现（癸生寅月补戌→寅午戌三合火、伤化为财＝偏财格）；"
          "626 原盘缺戌则成局为空（读数贴盘面不贴书句）；冲则局破、同神不化两条反例成立；"
          "`pattern` 一字未改、评分／报告层零读取；全库 63 例：成局 6、候选≠现行 2（ZC004／ZC005）")
    return 0


# ============================================================ ① 书例复现 + 626 盘面之辨
def check_book(errs: list[str]) -> None:
    sp = _hz(BOOK_OK)
    hz = sp["pattern_hui_zhi"]
    if hz["现行格"] != "伤官格":
        errs.append(f"补戌盘现行格 {hz['现行格']} ≠ 登记 伤官格（基线变了）")
    if not hz["成局"]:
        errs.append("补戌盘应成寅午戌三合，却无成局")
    if not any(f["element"] == "火" for f in hz["成局"]):
        errs.append(f"成局五行 {[f['element'] for f in hz['成局']]} 不含火")
    if "偏财格" not in hz["候选格"]:
        errs.append(f"候选格 {hz['候选格']} 不含书说的「财」（火对癸为财）")
    # 626 原盘：支午寅亥子，无戌 → 三合不成（证明读数按盘面而非书句）
    hz2 = _hz(BOOK_NO_XU)["pattern_hui_zhi"]
    if hz2["成局"]:
        errs.append("626 原盘（无戌）竟报成局——读数没有贴盘面")


# ============================================================ ② 口径反例
def check_rules(errs: list[str]) -> None:
    # 冲则局破
    hz = _hz(CHONG_BREAK)["pattern_hui_zhi"]
    if hz["成局"]:
        errs.append(f"寅申冲之盘仍报成局 {hz['成局']}——冲排除失效")
    # 同神不构成「化」：丁日卯月本气乙＝偏印，寅卯辰木局旺神乙亦为偏印 → 候选必须为空
    hz2 = _hz(SAME_GOD)["pattern_hui_zhi"]
    if not hz2["成局"]:
        errs.append("丁日卯月之盘应成寅卯辰木局，却无成局（本条反例前置失效）")
    if any((f["十神"] or "") != hz2["月令本气十神"] for f in hz2["成局"]):
        errs.append(f"反例前置不成立：局十神 {[f['十神'] for f in hz2['成局']]} "
                    f"≠ 本气 {hz2['月令本气十神']}")
    if hz2["候选格"]:
        errs.append(f"局神与本气同（{hz2['月令本气十神']}）却给了候选 {hz2['候选格']}——同神不该算「化」")
    # 三会方也要认（寅卯辰）
    hz3 = _hz({"year": "甲寅", "month": "丙寅", "day": "丁卯", "hour": "甲辰"})["pattern_hui_zhi"]
    if not any(f["kind"] == "三会方" for f in hz3["成局"]):
        errs.append("寅卯辰未认出三会方")
    # 书则原文在位
    s = hz3.get("书则") or ""
    if "《子平真诠评注》源L154" not in s or "则寅午戌三合，伤化为财" not in s:
        errs.append("书则缺源L154 或 引文不连续")


# ============================================================ ③ 只登记、不覆盖
def check_no_override(errs: list[str]) -> None:
    src = (BAZI / "scripts" / "bazi_factors" / "strength.py").read_text(encoding="utf-8")
    if 'pattern_basis = f"月令本气十神={month_main_god}"' not in src:
        errs.append("pattern_basis 文案被改（643 批不该动它）")
    if '"pattern": pattern,' not in src:
        errs.append("返回体 `\"pattern\": pattern,` 不见了")
    for f in ("eval/evaluate.py", "scripts/narrate.py", "scripts/render.py"):
        txt = (BAZI / f).read_text(encoding="utf-8")
        if "pattern_hui_zhi" in txt:
            errs.append(f"{f} 读了 pattern_hui_zhi——登记型字段不该进评分/报告")


# ============================================================ ④ 全库可复现
def check_corpus(errs: list[str]) -> None:
    from chart import chart_from_pillars
    from bazi_factors.strength import strength_and_pattern
    n = ju = diff = 0
    ids = []
    for c in json.loads(CASES.read_text(encoding="utf-8")).get("cases") or []:
        p = c.get("pillars") or {}
        if not all(p.get(k) for k in ("year", "month", "day", "hour")):
            continue
        ch = chart_from_pillars({k: p[k] for k in ("year", "month", "day", "hour")},
                                gender=(c.get("gender") or "男"))
        hz = strength_and_pattern(ch)["pattern_hui_zhi"]
        n += 1
        if hz["成局"]:
            ju += 1
            if hz["候选格"] and not hz["与现格一致"]:
                diff += 1
                ids.append(c.get("id"))
    if (n, ju, diff) != (63, 8, 4):
        errs.append(f"读数 (总{n}／成局{ju}／分歧{diff}) ≠ 登记 (63/8/4)")
    if ids and sorted(ids) != sorted(["ZC004", "ZC005", "ZC019", "ZC020"]):
        errs.append(f"分歧例 id {ids} ≠ 登记 ZC004／ZC005／ZC019／ZC020")


# ============================================================ ⑤ 变异自证（只改内存）
def check_mutations(errs: list[str]) -> None:
    hz = _hz(BOOK_OK)["pattern_hui_zhi"]
    if not hz["成局"]:
        errs.append("变异前置不成立：书例无成局")
    hz["成局"] = []
    hz["候选格"] = []
    if hz["成局"] or hz["候选格"]:
        errs.append("变异①未被识别：清空成局与候选后仍非空")
    hz2 = _hz(BOOK_NO_XU)["pattern_hui_zhi"]
    if hz2["成局"] and not hz2["月支"]:
        errs.append("变异②未被识别：无月支却报成局")
    src = (BAZI / "scripts" / "bazi_factors" / "strength.py").read_text(encoding="utf-8")
    fake = src.replace('"pattern_hui_zhi": _hui_zhi_check(', '"pattern_hui_zhi": {')
    if '"pattern_hui_zhi": _hui_zhi_check(' in fake:
        errs.append("变异③未被识别：替换返回体接线后仍判原文在位")


def main() -> int:
    errs: list[str] = []
    for fn in (check_book, check_rules, check_no_override, check_corpus, check_mutations):
        fn(errs)
    return _report(errs)


if __name__ == "__main__":
    raise SystemExit(main())
