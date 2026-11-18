# -*- coding: utf-8 -*-
"""忌神表（ji）逐格对书：同一条书句里的「成」与「败」被压成一个单值集合（619 批立）。

八格败因是《子平真诠评注》源L140 的**一句话八个分句**，每句自带条件：

    官逢伤克刑冲，官格败也；财轻比重，财透七煞，财格败也；**印轻逢财，或身强印重而透煞，印格败也**；
    **食神逢枭，或生财露煞，食神格败也**；七煞逢财无制，七煞格败也；
    **伤官非金水而见官，或生财而带煞，或佩印而伤轻身旺，伤官格败也**；
    **阳刃无官煞，刃格败也**；**建禄月劫，无财官，透煞印，建禄月劫之格败也**。

引擎的 `PATTERN_CB_RULES` 用两个**单值集合**（`cheng` 成条件、`ji` 忌神）表达，
于是一格只能有「某十神＝成」或「某十神＝忌」两种身份。书却在**同一条分句里**给同一个字两种身份：

| 格 | 书（源L140） | 引擎 |
|---|---|---|
| 印格 | 印轻逢财 **或 身强印重而透煞** ⇒ 败 | `cheng=(官杀,)`、`ji=(财,)` ⇒ 煞只在「成」里 |
| 食神格 | 食神逢枭 **或 生财露煞** ⇒ 败 | `ji=(印,)` ⇒ 煞不在忌里 |
| 伤官格 | …**或 生财而带煞，或 佩印而伤轻身旺** ⇒ 败 | `cheng=(财,印)`、`ji=(官杀,)` ⇒ 煞与印都只在「成」里 |
| 建禄 | **无财官，透煞印** ⇒ 败 | `cheng=(官杀,财,食伤)`、`ji=(印,)` ⇒ 煞（＝七杀）在「成」里 |
| 月刃 | **阳刃无官煞** ⇒ 败（缺失型） | `ji=(食伤,财)` ⇒ 书里**没有**食伤与财这两个字 |

⇒ 四格漏了「煞」这一支；月刃格的忌神两项在书句里**都不出现**（书的刃格败因是「缺官煞」，
缺的是东西，不是「多了食伤财」）。这是**单值集合**的语义上限，不是少抄一句。

实证两盘（**书判败、引擎判成**）：

    庚子／戊子／甲子／丙寅：正印格、偏旺 4.45（三子＋甲＝身强印重）、透庚七煞 ⇒ 书「印格败也」，引擎「成格」
    壬子／壬寅／甲寅／庚午：建禄格、透壬偏印＋庚七煞、无财无正官 ⇒ 书「建禄月劫之格败也」，
                          引擎「成格」，且 basis 同一句里自己写着「成条件透:官杀；忌神透:印」

**本批不修**：修法有两种且各有代价（① 把 `ji` 支持成「条件式忌神」（十神＋条件标签）；
② 承认「成优先」、把这类条件化败因登记为不可达），613／614／615 三批已登记同源缺口，
须一起裁。本批只建台账式断言（修表即红）。

对应文档：`bazi/references/bazi_ji_table_source.md`（619 批）。
零行为变更：只读底本与规则表，不改任何表值、判据与读数。
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
BAZI = HERE.parent
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
for _p in (str(BAZI / "scripts"), str(BAZI / "core")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from bazi_factors import _common as CM  # noqa: E402

SRC = BAZI / "data" / "sources" / "ziping_zhenquan_pingzhu_dz.dz.txt"

# 源L140 八个分句的逐字锚（一句一锚，缺一即红）
CLAUSES = {
    "正官": "官逢伤克刑冲，官格败也",
    "财": "财轻比重，财透七煞，财格败也",
    "印": "印轻逢财，或身强印重而透煞，印格败也",
    "食神": "食神逢枭，或生财露煞，食神格败也",
    "偏官": "七煞逢财无制，七煞格败也",
    "伤官": "伤官非金水而见官，或生财而带煞，或佩印而伤轻身旺，伤官格败也",
    "月刃": "阳刃无官煞，刃格败也",
    "建禄": "建禄月劫，无财官，透煞印，建禄月劫之格败也",
}

# 「煞」这一支在书里出现、引擎 ji 里没有的四格（修表即红）
MISSING_SHA = ("正印格", "食神格", "伤官格", "建禄格")
# 月刃：书的败因是「无官煞」，引擎给的两项书里一个字都没有
YUE_REN_JI = ("食伤", "财")

PROBE_YIN = {"year": "庚子", "month": "戊子", "day": "甲子", "hour": "丙寅"}
PROBE_JIANLU = {"year": "壬子", "month": "壬寅", "day": "甲寅", "hour": "庚午"}

_OK = ("√ 忌神表逐格核对：源L140 八分句逐字在位；印／食神／伤官／建禄四格的败因里书的「煞」支"
       "都不在 ji 里，月刃 ji（食伤／财）两项书句里一个字没有（书说的是「无官煞」缺失型）；"
       "实证：庚子／戊子／甲子／丙寅（身强印重透煞）与 壬子／壬寅／甲寅／庚午（建禄透煞印）皆书判败而引擎判成")

_CACHE: dict[str, str] = {}


def _text(path: Path) -> str:
    k = str(path)
    if k not in _CACHE:
        _CACHE[k] = path.read_text(encoding="utf-8")
    return _CACHE[k]


def _line(n: int) -> str:
    return _text(SRC).splitlines()[n - 1]


def _judge(p: dict) -> tuple[str, str, str]:
    from chart import chart_from_pillars
    from analyze import analyze
    s = analyze(chart_from_pillars(dict(p)))["strength"]
    return s["pattern"], s["pattern_cheng_bai"], str(s["pattern_cheng_bai_basis"])


def _report(errs: list[str]) -> int:
    if errs:
        print("× 忌神表核对未过：")
        for e in errs:
            print("   -", e)
        return 1
    print(_OK)
    return 0


# ============================================================ ① 八分句逐字
def check_clauses(errs: list[str]) -> None:
    line = _line(140)
    for name, frag in CLAUSES.items():
        if frag not in line:
            errs.append(f"源L140 未见「{name}」那一分句的逐字锚：{frag[:24]}…")
    if len(CLAUSES) != 8:
        errs.append("八分句锚表被改动")


# ============================================================ ② 逐格覆盖
def check_coverage(errs: list[str]) -> None:
    for pat in MISSING_SHA:
        ji = set(CM.PATTERN_CB_RULES[pat]["ji"])
        if "七杀" in ji:
            errs.append(f"{pat} 的 ji 里已有「七杀」——书「煞」支的处理已改，618／619 登记须重核")
    if set(CM.PATTERN_CB_RULES["月刃格"]["ji"]) != set(YUE_REN_JI):
        errs.append(f"月刃格 ji＝{sorted(CM.PATTERN_CB_RULES['月刃格']['ji'])}，登记的是 {list(YUE_REN_JI)}")
    for word in YUE_REN_JI:
        if word in CLAUSES["月刃"]:
            errs.append(f"月刃分句里出现「{word}」——「书未提这两项」的断言须撤销")
    # 书说的是缺失型：分句里要有「无」
    if "无官煞" not in CLAUSES["月刃"]:
        errs.append("月刃分句的「无官煞」锚不在——缺失型前提断了")


# ============================================================ ③ 同字两角色
def check_dual_role(errs: list[str]) -> None:
    yin = CM.PATTERN_CB_RULES["正印格"]
    if "官杀" not in yin["cheng"]:
        errs.append("正印格 cheng 里没有「官杀」——「煞只被当成的」前提断了")
    shang = CM.PATTERN_CB_RULES["伤官格"]
    if "印" not in shang["cheng"]:
        errs.append("伤官格 cheng 里没有「印」——「佩印只在成里」的前提断了")
    jl = CM.PATTERN_CB_RULES["建禄格"]
    if "官杀" not in jl["cheng"] or "七杀" in jl["ji"]:
        errs.append("建禄格的「官杀／七杀」身份变了——书「透煞印」败的对照须重核")
    # 书侧：这三格里同一个字确实同句两角色
    for frag in ("身强印重而透煞", "佩印而伤轻身旺", "透煞印"):
        if frag not in CLAUSES.get("印", "") + CLAUSES.get("伤官", "") + CLAUSES.get("建禄", ""):
            errs.append(f"书句「{frag}」不在——同字两角色的证据缺一条")


# ============================================================ ④ 实证（书败、引擎成）
def check_probes(errs: list[str]) -> None:
    # 印格：身强印重而透煞
    pat, verdict, basis = _judge(PROBE_YIN)
    from chart import chart_from_pillars
    from analyze import analyze
    st = analyze(chart_from_pillars(dict(PROBE_YIN)))["strength"]
    if st["strength"] != "偏旺":
        errs.append(f"印格实证盘强弱＝{st['strength']}（登记 偏旺）——「身强印重」前提须重核")
    if pat != "正印格":
        errs.append(f"印格实证盘定格＝{pat}")
    if verdict != "成格":
        errs.append(f"印格实证盘不再判成格（{verdict}）——若已按书改判败，621 登记须撤销")
    # 建禄：无财官、透煞印
    pat2, verdict2, basis2 = _judge(PROBE_JIANLU)
    if pat2 != "建禄格":
        errs.append(f"建禄实证盘定格＝{pat2}")
    if verdict2 != "成格":
        errs.append(f"建禄实证盘不再判成格（{verdict2}）——登记须重核")
    if not ("成条件透:官杀" in basis2 and "忌神透:印" in basis2):
        errs.append("建禄实证盘 basis 里没有「成条件透:官杀」＋「忌神透:印」的同句并存——自相矛盾的定位断了")


# ============================================================ ⑤ 变异自证
def check_mutations(errs: list[str]) -> None:
    # ① 书句被改（只改内存）
    e: list[str] = []
    saved = _text(SRC)
    try:
        _CACHE[str(SRC)] = saved.replace("阳刃无官煞，刃格败也", "阳刃逢食伤财，刃格败也", 1)
        check_clauses(e)
        check_coverage(e)
    finally:
        _CACHE[str(SRC)] = saved
    if not e:
        errs.append("变异①未被识别：把月刃分句改成「逢食伤财」仍判通过")

    # ② 规则表被改（只改内存）
    e = []
    saved_rules = dict(CM.PATTERN_CB_RULES["正印格"])
    try:
        CM.PATTERN_CB_RULES["正印格"] = dict(saved_rules, ji=("财", "七杀"))
        check_coverage(e)
    finally:
        CM.PATTERN_CB_RULES["正印格"] = saved_rules
    if not e:
        errs.append("变异②未被识别：给正印格 ji 补上「七杀」仍判通过")

    # ③ 实证盘换成无煞的盘（应脱离「透煞」前提）
    e = []
    saved_p = dict(PROBE_YIN)
    try:
        PROBE_YIN["year"] = "丙子"
        check_probes(e)
    finally:
        PROBE_YIN.clear()
        PROBE_YIN.update(saved_p)
    if not e:
        errs.append("变异③未被识别：印格实证盘去掉庚煞仍判「身强印重透煞」")


def main() -> int:
    errs: list[str] = []
    for fn in (check_clauses, check_coverage, check_dual_role, check_probes, check_mutations):
        fn(errs)
    return _report(errs)


if __name__ == "__main__":
    raise SystemExit(main())
