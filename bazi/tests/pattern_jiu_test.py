# -*- coding: utf-8 -*-
"""格局「救应」层回查：源L146「何谓救应」＋ 伤官格救应的**跨书互斥**（八字科；610 批立）。

**承接 609 批**

609 批核完「成条件」（604 批）与「忌条件」（609 批）两层，本批补第三层——**救应 `jiu`**。
《子平真诠评注》源L146「何谓救应？」同样是一整段**逐格**的救法，分句与 L140「何谓败」
一一对应：

    如官逢伤而透印以解之…／财逢劫而透食以化之…／印逢财而劫财以解之…／食逢枭而就煞以成格…
    ／煞逢食制，印来护煞…／**伤官生财透煞而煞逢合**／阳刃用官煞带伤食，而重印以护之／
    建禄月劫用官，遇伤而伤被合…

**610 批的实测结论（本文件守的就是这个状态）**

    ① 引擎十格的 `jiu`：**9 格 ⊆** 该格分句给出的救应十神，**只有伤官格不吻合**
    ② 伤官格这一格，两本书**直接相反**：
       《子平真诠评注》源L146「**伤官生财**透煞而煞逢合」⇒ 救＝**财**
       《三命通会》源L1744「伤官用**印**宜去财用财宜去印」⇒ 救＝**印**（用印须去财）
       引擎的 `jiu`＝**印** ⇒ **引擎取了通会那一侧**，而引擎在报告里引的却是《子平真诠·…》
       ⇒ **出处与判据不对应**（本批最硬的一条）
    ③ 建禄格「词面合、语义待辩」：书说「遇伤而**伤被合**」（合住伤官），引擎记的是「透食伤为救」

对应文档：`bazi/references/bazi_pattern_jiu_layer.md`；忌层见
`bazi/references/bazi_pattern_ji_layer.md`（609 批），成层见
`bazi/references/bazi_chengbai_jiuying.md`（604 批）。零行为变更：本批**只读底本与引擎表**。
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
SM = SRC / "sanming_tonghui_dz.dz.txt"           # 《三命通会》dz

L_JIU = 146            # 何谓救应？
L_SM_SHANGGUAN = 1744  # 通会伤官正文（「伤官用印宜去财用财宜去印」）

# 引擎格 → (子平源L146 分句逐字, 该分句给出的救应十神)
JIU = {
    "正官格": ("如官逢伤而透印以解之，杂煞而合煞以清之，刑冲而会合以解之", {"印", "七杀"}),
    "偏官格": ("煞逢食制，印来护煞，而逢财以去印存食", {"七杀", "食伤", "印", "财"}),
    "正印格": ("印逢财而劫财以解之，或合财而存印", {"比劫", "财", "印"}),
    "偏印格": ("印逢财而劫财以解之，或合财而存印", {"比劫", "财", "印"}),
    "食神格": ("食逢枭而就煞以成格，或生财以护食", {"印", "七杀", "财"}),
    "伤官格": ("伤官生财透煞而煞逢合", {"财", "七杀"}),
    "正财格": ("财逢劫而透食以化之，生官以制之，逢煞而食神制煞以生财，或存财而合煞",
               {"比劫", "食伤", "正官", "七杀", "财"}),
    "偏财格": ("财逢劫而透食以化之，生官以制之，逢煞而食神制煞以生财，或存财而合煞",
               {"比劫", "食伤", "正官", "七杀", "财"}),
    "建禄格": ("建禄月劫用官，遇伤而伤被合，用财带煞而煞被合，是谓之救应也",
               {"正官", "七杀", "食伤", "财"}),
    "月刃格": ("阳刃用官煞带伤食，而重印以护之", {"正官", "七杀", "食伤", "印"}),
}
NO_MATCH = ("伤官格",)

# 伤官格：两书互斥的两句
ZP_SHANGGUAN = "伤官生财透煞而煞逢合"
SM_SHANGGUAN = "伤官用印宜去财用财宜去印"

_LINES: dict[str, list[str]] = {}


def lines_of(path: Path) -> list[str]:
    k = str(path)
    if k not in _LINES:
        _LINES[k] = path.read_text(encoding="utf-8").splitlines()
    return _LINES[k]


def jiu_clauses() -> list[str]:
    return [c for c in lines_of(ZP)[L_JIU - 1].split("；") if c.strip()]


OK_MSG = ("√ 格局救应层：源L146「何谓救应」八分句逐字命中；引擎十格 `jiu` 九格 ⊆ 该格救应十神、"
          "伤官格不吻合已登记；伤官格跨书互斥（子平救财 vs 通会救印）与「引擎取通会侧」已钉")


def _report(errs: list[str]) -> int:
    if errs:
        print("× 格局救应层核对未过：")
        for e in errs:
            print("   -", e)
        return 1
    print(OK_MSG)
    return 0


# ============================================================ ① 分句逐字
def check_clauses(errs: list[str]) -> None:
    cl = jiu_clauses()
    if len(cl) != 8:
        errs.append(f"源L{L_JIU} 应拆出 8 个分句，实得 {len(cl)}")
    for ge, (seg, _s) in JIU.items():
        if not any(seg in c for c in cl):
            errs.append(f"{ge}：登记的分句「{seg[:16]}」在源L{L_JIU} 里找不到")


# ============================================================ ② 救应 ⊆ 书的救法
def check_jiu_subset(errs: list[str]) -> None:
    for ge, (seg, book_jiu) in JIU.items():
        rule = CM.PATTERN_CB_RULES.get(ge)
        if not rule:
            errs.append(f"引擎无「{ge}」判据")
            continue
        jiu = set(rule.get("jiu") or ())
        if ge in NO_MATCH:
            if jiu <= book_jiu:
                errs.append(f"{ge}：登记为不吻合，但引擎 jiu {sorted(jiu)} 已 ⊆ 书的 {sorted(book_jiu)}")
            continue
        extra = sorted(jiu - book_jiu)
        if extra:
            errs.append(f"{ge}：引擎救应 {extra} 不在源L{L_JIU} 该格的救法 {sorted(book_jiu)} 里")


# ============================================================ ③ 伤官格跨书互斥
def check_shangguan_conflict(errs: list[str]) -> None:
    """子平救＝财、通会救＝印；引擎取印（＝通会侧），却引的是子平书——出处与判据不对应。"""
    zp_line = lines_of(ZP)[L_JIU - 1]
    sm_line = lines_of(SM)[L_SM_SHANGGUAN - 1]
    if ZP_SHANGGUAN not in zp_line:
        errs.append(f"源L{L_JIU} 未见「{ZP_SHANGGUAN}」——子平侧的救法前提变了")
    if SM_SHANGGUAN not in sm_line:
        errs.append(f"源L{L_SM_SHANGGUAN} 未见「{SM_SHANGGUAN}」——通会侧的救法前提变了")
    jiu = set((CM.PATTERN_CB_RULES.get("伤官格") or {}).get("jiu") or ())
    if "印" not in jiu:
        errs.append("伤官格的引擎救应里没有「印」——与通会侧的前提变了")
    if "财" in jiu:
        errs.append("伤官格的引擎救应里出现了「财」——引擎就与子平侧一致了，登记须改写")


# ============================================================ ④ 引擎引注指向子平书
def check_basis_points_ziping(errs: list[str]) -> None:
    """伤官格的 basis 引的是《渊海子平》源L179 七言诀——**那句只讲「伤尽／见官」，通篇不提救应**，
    而引擎的判据是「救应＝印」。⇒ 引注与判据**不对应**：引句撑不住判据。"""
    cb = CM._MING_VERDICTS["格局成败引文"]
    v = str(cb.get("shang_jin_shui_yao_jian_guan") or "")
    if "渊海子平" not in v:
        errs.append(f"伤官格的 basis 不再指向《渊海子平》→ {v[:40]}")
    if "印" in v:
        errs.append("伤官格的 basis 里出现了「印」——若引句已提印，『引句撑不住判据』的登记须改写")
    if "通会" in v or "子平真诠" in v:
        errs.append("伤官格的 basis 已改引他书——『引注与判据不对应』的登记须重核")


# ============================================================ ⑤ 变异自证
def check_mutations(errs: list[str]) -> None:
    e: list[str] = []
    saved = dict(CM.PATTERN_CB_RULES)
    try:
        CM.PATTERN_CB_RULES["正官格"] = {"cheng": ("财", "印"), "ji": ("食伤",),
                                          "jiu": ("财",)}
        check_jiu_subset(e)
        if not e:
            errs.append("变异①未被识别：正官格救应换了仍判通过")
    finally:
        CM.PATTERN_CB_RULES.clear()
        CM.PATTERN_CB_RULES.update(saved)
    e = []
    saved_lines = lines_of(ZP)
    try:
        bad = list(saved_lines)
        bad[L_JIU - 1] = bad[L_JIU - 1].replace("伤官生财透煞而煞逢合", "伤官生官透煞而煞逢合")
        _LINES[str(ZP)] = bad
        check_clauses(e)
    finally:
        _LINES[str(ZP)] = saved_lines
    if not e:
        errs.append("变异②未被识别：分句解析的判定失效")
    e = []   # 把伤官格的救应改成「财」⇒ 跨书互斥的前提没了 → 必须报红
    saved3 = dict(CM.PATTERN_CB_RULES)
    try:
        CM.PATTERN_CB_RULES["伤官格"] = {"cheng": ("财", "印"), "ji": ("官杀",),
                                         "jiu": ("财",)}
        check_shangguan_conflict(e)
    finally:
        CM.PATTERN_CB_RULES.clear()
        CM.PATTERN_CB_RULES.update(saved3)
    if not e:
        errs.append("变异③未被识别：跨书互斥的判定失效")


def main() -> int:
    errs: list[str] = []
    checks = (
        ("① 分句逐字", check_clauses),
        ("② 救应 ⊆ 书的救法", check_jiu_subset),
        ("③ 伤官格跨书互斥", check_shangguan_conflict),
        ("④ basis 指向子平书", check_basis_points_ziping),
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
