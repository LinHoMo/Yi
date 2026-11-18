# -*- coding: utf-8 -*-
"""格局「忌」层回查《子平真诠评注》：引擎十格的忌神逐条对得上源L140「何谓败」（八字科；609 批立）。

**承接 608 批**

608 批把《三命通会》七格的喜忌清单与引擎十格判据做了整表对照，得到一个反直觉的结论：
引擎的**忌神层只有 2/6 落在通会的忌清单里**（正财格的七杀、正印格的财、伤官格的官杀、
食神格的印都不在）。608 批当时只说「这些忌神出自子平书」，**没有核**——本批补上这一步。

**609 批的实测结论（本文件守的就是这个状态）**

    《子平真诠评注》源L140「何谓败？」是一整段**逐格**的败因：
      官逢伤克刑冲／财轻比重，财透七煞／印轻逢财，或身强印重而透煞／食神逢枭，或生财露煞／
      七煞逢财无制／伤官非金水而见官…／阳刃无官煞／建禄月劫，无财官，透煞印
    引擎十格的 `ji` 逐条对照：**9 格 ⊆ 该格的败因十神**（正财／偏财共用财格一条，
    正印／偏印共用印格一条），**月刃格不在本段**——书说刃格败因是「无官煞」，
    引擎却另列「忌 食伤、财」，源L140 该分句里没有这两神
    （611 批已把这笔债收口：两神确在**同一部书的另一章**《论阳刃》——财＝源L574
    「更若阳刃用财，格所不喜」、食伤＝源L564「忌制伏」／源L576「不喜伤食合官」，
    **仍不在源L140**；由 `tests/yangren_ji_source_test.py` 守）
    两处**颗粒度差**（不是错，是粗一档）：食神格书作「**枭**」（偏印）而引擎写「印」；
    伤官格书作「见**官**」而引擎写「官杀」

⇒ 结论：**引擎的忌神口径确证出自《子平真诠评注》源L140**（不是自造），608 批说的
「忌层与通会不合」是因为**两本书的忌本就不一样**，不是引擎错。

对应文档：`bazi/references/bazi_pattern_ji_layer.md`；整表见
`bazi/references/bazi_tonghui_gebiao.md`（608 批）。零行为变更：本批**只读底本与引擎表**。
"""
from __future__ import annotations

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

SRC = BAZI / "data" / "sources"
ZP = SRC / "ziping_zhenquan_pingzhu_dz.dz.txt"   # 《子平真诠评注》dz
L_PEI = 140        # 何谓败？
L_CHENGZHONG = 144  # 成中之败（正官格「伤官见官，为格之忌」在此）

# 引擎格 → (子平源L140 的分句逐字, 该分句给出的忌神十神词)
PEI = {
    "正官格": ("官逢伤克刑冲，官格败也", {"食伤"}),
    "偏官格": ("七煞逢财无制，七煞格败也", {"财"}),
    "正印格": ("印轻逢财，或身强印重而透煞，印格败也", {"财", "官杀"}),
    "偏印格": ("印轻逢财，或身强印重而透煞，印格败也", {"财", "官杀"}),
    "食神格": ("食神逢枭，或生财露煞，食神格败也", {"印", "官杀"}),
    "伤官格": ("伤官非金水而见官，或生财而带煞，或佩印而伤轻身旺，伤官格败也",
               {"官杀", "财", "印"}),
    "正财格": ("财轻比重，财透七煞，财格败也", {"比劫", "七杀"}),
    "偏财格": ("财轻比重，财透七煞，财格败也", {"比劫", "七杀"}),
    "建禄格": ("建禄月劫，无财官，透煞印，建禄月劫之格败也", {"财", "官杀", "印"}),
    "月刃格": ("阳刃无官煞，刃格败也", {"官杀"}),
}
# 不在源L140 本段的一格（引擎多出两神，书里该分句无对应；出处见 611 批·论阳刃章）
NO_MATCH = ("月刃格",)
# 颗粒度差登记：书用词 → 引擎用词
GRANULAR = (("食神格", "枭", "印"), ("伤官格", "官", "官杀"))

_LINES: list[str] | None = None


def zp_lines() -> list[str]:
    global _LINES
    if _LINES is None:
        _LINES = ZP.read_text(encoding="utf-8").splitlines()
    return _LINES


def clauses() -> list[str]:
    """源L140 的逐格分句（按「；」拆）。"""
    return [c for c in zp_lines()[L_PEI - 1].split("；") if c.strip()]


OK_MSG = ("√ 格局忌层：源L140「何谓败」八分句逐字命中；引擎十格 `ji` 九格 ⊆ 该格败因十神、"
          "月刃格不在本段（出处已收口至论阳刃章，611 批）；"
          "食神「枭」vs 印、伤官「官」vs 官杀两处颗粒度差在位")


def _report(errs: list[str]) -> int:
    if errs:
        print("× 格局忌层核对未过：")
        for e in errs:
            print("   -", e)
        return 1
    print(OK_MSG)
    return 0


# ============================================================ ① 分句逐字
def check_clauses(errs: list[str]) -> None:
    cl = clauses()
    if len(cl) != 8:
        errs.append(f"源L{L_PEI} 应拆出 8 个分句，实得 {len(cl)}")
    for seg in cl:
        if "格败也" not in seg and "之格败也" not in seg:
            errs.append(f"源L{L_PEI} 分句不成「…格败也」形：{seg[:20]}")
    for ge, (seg, _ji) in PEI.items():
        # 首分句带「何谓败？」头、末分句带「。」尾，故按**子串**比对
        if not any(seg in c for c in cl):
            errs.append(f"{ge}：登记的分句「{seg[:16]}」在源L{L_PEI} 里找不到")


# ============================================================ ② 忌神 ⊆ 书的败因
def check_ji_subset(errs: list[str]) -> None:
    for ge, (seg, book_ji) in PEI.items():
        rule = CM.PATTERN_CB_RULES.get(ge)
        if not rule:
            errs.append(f"引擎无「{ge}」判据")
            continue
        ji = set(rule.get("ji") or ())
        if ge in NO_MATCH:
            if ji <= book_ji:
                errs.append(f"{ge}：登记为「不在本段」，但引擎 ji {sorted(ji)} 已 ⊆ 书的 {sorted(book_ji)}")
            continue
        extra = sorted(ji - book_ji)
        if extra:
            errs.append(f"{ge}：引擎忌 {extra} 不在源L{L_PEI} 该格的败因 {sorted(book_ji)} 里")


# ============================================================ ③ 颗粒度差登记
def check_granularity(errs: list[str]) -> None:
    for ge, book_word, engine_word in GRANULAR:
        seg, _ = PEI[ge]
        if book_word not in seg:
            errs.append(f"{ge}：源L{L_PEI} 分句里没有「{book_word}」——颗粒度差登记的前提变了")
        rule = CM.PATTERN_CB_RULES.get(ge) or {}
        if engine_word not in set(rule.get("ji") or ()):
            errs.append(f"{ge}：引擎忌里没有「{engine_word}」——颗粒度差登记的前提变了")


# ============================================================ ④ 正官格的「伤官见官」
def check_zhengguan(errs: list[str]) -> None:
    """正官格的忌，正文另有一句更直白的（成中之败段）。"""
    seg = zp_lines()[L_CHENGZHONG - 1]
    if "伤官见官，为格之忌" not in seg:
        errs.append(f"源L{L_CHENGZHONG} 未见「伤官见官，为格之忌」")
    if "食伤" not in set((CM.PATTERN_CB_RULES.get("正官格") or {}).get("ji") or ()):
        errs.append("正官格的忌里没有「食伤」——与源L144 的登记脱节")


# ============================================================ ⑤ 变异自证
def check_mutations(errs: list[str]) -> None:
    e: list[str] = []
    saved = dict(CM.PATTERN_CB_RULES)
    try:
        CM.PATTERN_CB_RULES["正财格"] = {"cheng": ("食伤", "正官"), "ji": ("官杀",),
                                         "jiu": ("食伤", "正官")}
        check_ji_subset(e)
        if not e:
            errs.append("变异①未被识别：正财格忌换了仍判通过")
    finally:
        CM.PATTERN_CB_RULES.clear()
        CM.PATTERN_CB_RULES.update(saved)
    e = []   # 把源L140 的一处分句改掉 ⇒ 分句解析必须报红
    saved_lines = zp_lines()
    try:
        bad = list(saved_lines)
        bad[L_PEI - 1] = bad[L_PEI - 1].replace("财轻比重，财透七煞", "财轻比重，财透七杀")
        globals()["_LINES"] = bad
        check_clauses(e)
    finally:
        globals()["_LINES"] = saved_lines
    if not e:
        errs.append("变异②未被识别：分句解析的判定失效")
    e = []   # 把食神格的忌里的「印」去掉 ⇒ 颗粒度差登记的前提没了 → 必须报红
    saved3 = dict(CM.PATTERN_CB_RULES)
    try:
        CM.PATTERN_CB_RULES["食神格"] = {"cheng": ("财",), "ji": ("官杀",),
                                         "jiu": ("财",)}
        check_granularity(e)
    finally:
        CM.PATTERN_CB_RULES.clear()
        CM.PATTERN_CB_RULES.update(saved3)
    if not e:
        errs.append("变异③未被识别：颗粒度差登记的判定失效")


def main() -> int:
    errs: list[str] = []
    checks = (
        ("① 分句逐字", check_clauses),
        ("② 忌神 ⊆ 书的败因", check_ji_subset),
        ("③ 颗粒度差登记", check_granularity),
        ("④ 正官格「伤官见官」", check_zhengguan),
        ("⑤ 变异自证", check_mutations),
    )
    for name, fn in checks:
        before = len(errs)
        fn(errs)
        if len(errs) > before and "-v" in sys.argv:
            print(f"  [{name}] 红 {len(errs) - before} 条")
    return _report(errs)


if __name__ == "__main__":
    raise SystemExit(main())
