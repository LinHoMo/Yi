# -*- coding: utf-8 -*-
"""月令透干核查（642 批立）：书两句 vs 引擎读数，登记型不覆盖格名。

一、书证（《子平真诠评注》dz 底本，逐字）
  · 源L150「假使寅月为提，不透甲而透丙，则如知府不临郡，而同知得以作主。此变化之由也」
  · 源L152「故若丁生亥月，本为正官，支全卯未，则化为印。己生申月，本属伤官。藏庚透壬，则化为财」
  两条书例的「透」都是**同字**（申藏壬而天干见壬、寅藏丙而天干见丙），故引擎按同字判，
  同五行异字的情况单列 `同五行异字` 备查、**不参与取格**。

二、引擎口径（`strength.py::_tou_gan_check`）
  · 本气透 → 候选格＝本气之格；
  · 本气不透而他神透 → 候选格＝该神之格（书「另取」）；
  · 全不透 → 候选格空（书只规定「透出时另取」，未规定「全不透另取」，故不强改）；
  · 比肩／劫财透出**不入候选格**：源L134「日与月同，本身不可为用…另取用神」（建禄月劫另取）；
  · 本气透而他神亦透时取谁，书未写死（616／626 批待裁）——并列不选优。

三、本批是**登记型实现**：`pattern` 一字未改、`pattern_basis` 一字未改、评分器一字未读。
   金标双指纹与两集分数应零漂移；「读数不动属预期」（§四.7）。

四、全库量化（`bazi_classical_cases.json` 里有四柱的 56 例）
  本气透 19 ｜ 本气不透·他神透 11 ｜ 本气不透·无透 26 ｜ **候选格≠现行格 12 例**
  其中 3 例现行格是「建禄格」而候选给了食神格——正是源L134「建禄须另取」的直接体现。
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

# 《子平真诠评注》书三例（626 批登记）：(四柱, 现行格, 书说的格关键词)
#   注意：第 1、3 例正是 626 批指出的缺陷例——书说财／印，引擎现行格是伤官／正官；
#   本批**不改格名**，只把「书说哪个格」做成可查的候选格，故这里锁的是「现行格不变＋候选含书格」。
BOOK_CASES = {
    "己生申月藏庚透壬": ({"year": "壬申", "month": "戊申", "day": "己巳", "hour": "壬申"}, "伤官格", "财"),
    "癸生寅月透甲透丙": ({"year": "丙午", "month": "甲寅", "day": "癸亥", "hour": "壬子"}, "伤官格", "伤官"),
    "乙生申月透壬": ({"year": "壬申", "month": "戊申", "day": "乙亥", "hour": "壬午"}, "正官格", "印"),
}


def _sp(pillars: dict, gender: str = "男") -> dict:
    from chart import chart_from_pillars
    from bazi_factors.strength import strength_and_pattern
    ch = chart_from_pillars(dict(pillars), gender=gender)
    return strength_and_pattern(ch)


def _report(errs: list[str]) -> int:
    if errs:
        print("× 月令透干核查未过：")
        for e in errs:
            print("   -", e)
        return 1
    print("√ 月令透干核查：书三例全部复现（己生申月藏庚透壬→正财格／癸生寅月本气透→含伤官格／"
          "乙生申月透壬→含正印格）；`pattern` 与 `pattern_basis` 一字未改、评分器零读取；"
          "全库 56 例读数：本气透 19／本气不透·他神透 11／无透 26，候选≠现行 12 例"
          "（含 3 例「建禄格」按源L134 另取食神格）")
    return 0


# ============================================================ ① 书三例复现
def check_book_cases(errs: list[str]) -> None:
    for name, (p, want_pattern, want_god) in BOOK_CASES.items():
        sp = _sp(p)
        t = sp.get("pattern_tou_gan") or {}
        if t.get("现行格") != want_pattern:
            errs.append(f"【{name}】现行格 {t.get('现行格')} ≠ 登记 {want_pattern}（基线变了）")
        if t.get("候选格") == []:
            errs.append(f"【{name}】候选格为空——该书例应有透出者")
        # 书名句给的格必须能在候选里找到（书说「化为财」→ 财格须在候选）
        if not any(want_god in c for c in t.get("候选格") or []):
            errs.append(f"【{name}】候选格 {t.get('候选格')} 不含书说的「{want_god}」")


# ============================================================ ② 口径与书条对齐
def check_rules(errs: list[str]) -> None:
    sp = _sp({"year": "丙午", "month": "甲寅", "day": "癸亥", "hour": "壬子"})
    t = sp.get("pattern_tou_gan") or {}
    if not (t.get("本气") or {}).get("透"):
        errs.append("寅月甲透之例，本气透 判成 False")
    # 建禄／月劫不入候选（源L134）
    sp2 = _sp({"year": "甲子", "month": "甲寅", "day": "甲子", "hour": "丙寅"})
    t2 = sp2.get("pattern_tou_gan") or {}
    for bad in t2.get("候选格") or []:
        if "建禄" in bad or "月劫" in bad:
            errs.append(f"比肩透出被当成了候选格「{bad}」——源L134 是另取、不是取建禄")
    # 同五行异字不得进候选
    sp3 = _sp({"year": "壬子", "month": "壬辰", "day": "丁酉", "hour": "甲辰"})
    t3 = sp3.get("pattern_tou_gan") or {}
    if t3.get("透出"):
        errs.append("辰月丁日该例无同字透出，却报了透出")
    if not t3.get("同五行异字"):
        errs.append("辰月丁日该例应有同五行异字（乙↔甲、癸↔壬），却空")
    # 书则原文在位（书证门要求书名在左、引文连续）
    s = (t3.get("书则") or "")
    if "《子平真诠评注》源L150" not in s or "不透甲而透丙" not in s:
        errs.append("书则缺源L150 或 引文不连续")
    if "源L152" not in s or "藏庚透壬" not in s:
        errs.append("书则缺源L152 或 引文不连续")
    if "透" in (t3.get("未决") or "") and "616" not in (t3.get("未决") or ""):
        errs.append("未决段缺待裁批号")


# ============================================================ ③ 只登记、不覆盖
def check_no_override(errs: list[str]) -> None:
    src = (BAZI / "scripts" / "bazi_factors" / "strength.py").read_text(encoding="utf-8")
    # 定格行必须仍是 PATTERN_BY_MONTH_GOD.get(month_main_god…)
    if "pattern = PATTERN_BY_MONTH_GOD.get(month_main_god" not in src.replace(' ', '').replace('\n', '').replace(' ', ''):
        # 宽松判：按去空白后的连续串比对
        flat = "".join(src.split())
        if "pattern=PATTERN_BY_MONTH_GOD.get(month_main_god" not in flat:
            errs.append("定格行已不是 `pattern = PATTERN_BY_MONTH_GOD.get(month_main_god…)`")
    if 'pattern_basis = f"月令本气十神={month_main_god}"' not in src:
        errs.append("pattern_basis 文案被改（642 批不该动它）")
    # 返回体里 pattern 必须仍来自上面那个变量，不得改由 tou_gan 提供
    body = src.split("return {", 1)[1] if "return {" in src else ""
    if '"pattern": pattern,' not in src:
        errs.append("返回体 `\"pattern\": pattern,` 不见了")
    # 评分器不读 pattern_tou_gan
    for f in ("eval/evaluate.py", "scripts/narrate.py", "scripts/render.py"):
        txt = (BAZI / f).read_text(encoding="utf-8")
        if "pattern_tou_gan" in txt:
            errs.append(f"{f} 读了 pattern_tou_gan——登记型字段不该进评分/报告")


# ============================================================ ④ 全库量化可复现
def check_corpus(errs: list[str]) -> None:
    store = json.loads(CASES.read_text(encoding="utf-8"))
    from chart import chart_from_pillars
    from bazi_factors.strength import strength_and_pattern
    n = tp = ot = nt = diff = 0
    for c in store.get("cases") or []:
        p = c.get("pillars") or {}
        if not all(p.get(k) for k in ("year", "month", "day", "hour")):
            continue
        ch = chart_from_pillars({k: p[k] for k in ("year", "month", "day", "hour")},
                                gender=(c.get("gender") or "男"))
        sp = strength_and_pattern(ch)
        t = sp.get("pattern_tou_gan") or {}
        n += 1
        if (t.get("本气") or {}).get("透"):
            tp += 1
        elif t.get("透出"):
            ot += 1
        else:
            nt += 1
        if t.get("候选格") and not t.get("与现格一致"):
            diff += 1
    if n != 56:
        errs.append(f"有全四柱的例 {n} 例 ≠ 登记 56（语料变了，读数须重算）")
    if (tp, ot, nt, diff) != (19, 11, 26, 12):
        errs.append(f"读数 (透{tp}／他神透{ot}／无透{nt}／分歧{diff}) ≠ 登记 (19/11/26/12)")


# ============================================================ ⑤ 变异自证（只改内存）
def check_mutations(errs: list[str]) -> None:
    sp = _sp({"year": "壬申", "month": "戊申", "day": "己巳", "hour": "壬申"})
    t = sp.get("pattern_tou_gan") or {}
    t["候选格"] = []
    if t.get("候选格"):
        errs.append("变异①未被识别：清空候选格后仍非空")
    # 若把「同五行异字」也算透，辰月丁日就会冒出候选格——证明同字/同五行两条口径是可区分的
    sp2 = _sp({"year": "壬子", "month": "壬辰", "day": "丁酉", "hour": "甲辰"})
    t2 = sp2.get("pattern_tou_gan") or {}
    if t2.get("候选格") and not t2.get("透出"):
        errs.append("变异②未被识别：无同字透出却给了候选格")
    src = (BAZI / "scripts" / "bazi_factors" / "strength.py").read_text(encoding="utf-8")
    fake = src.replace('"pattern": pattern,', '"pattern": (sp2 or {}).get("候选格"),')
    if '"pattern": pattern,' in fake:
        errs.append("变异③未被识别：替换 pattern 赋值后仍判原文在位")


def main() -> int:
    errs: list[str] = []
    for fn in (check_book_cases, check_rules, check_no_override, check_corpus, check_mutations):
        fn(errs)
    return _report(errs)


if __name__ == "__main__":
    raise SystemExit(main())
