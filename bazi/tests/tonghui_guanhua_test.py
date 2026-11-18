# -*- coding: utf-8 -*-
"""《三命通会·论正官／论偏官》喜忌清单 × 引擎正官格／偏官格判据逐条对照（八字科；607 批立）。

**为什么查这一块**

引擎的格局成败救应表 `PATTERN_CB_RULES` 有十格，前两格是**正官格**与**偏官格**；
它们只存三组十神：`cheng`（成条件）／`ji`（忌神）／`jiu`（救应）。这三组十神是从哪儿来的？
604 批核《子平真诠评注》的三态时，只核到「子平书有这三条」，**没有核过另一部同源的书**——
《三命通会》每格开篇都有一份**喜忌清单**（喜什么、忌什么），而引擎的判据恰好落在
正官／偏官这两格上。本批把那两份清单逐字读出来，做**机械对照**。

**607 批的实测结论（本文件守的就是这个状态）**

    ① 引擎的 cheng／ji 十神，映射后**逐条落在**书的喜／忌清单里（两格皆成立）
    ② 但**正官格里出现交集**：书「喜 食神」而书「忌 伤官」——**书把两神分开，
       引擎的「食伤」把两神合并**，于是引擎把书所喜的食神也当成了忌（偏官格无此交集）
    ③ 书的判据还有**引擎完全没有的两个维度**：**行运层**（行印乡／背禄／逐马／
       煞来混官／官星入墓）与**条件项**（官多不贵「止许一位多则不宜」／刑冲／贪合／入墓）；
       引擎的表只有 cheng/ji/jiu 三组十神，既无运也无条件
    ④ 偏官格书里另有一条**同神反吉忌**的规则：「煞防印及刃」——印在偏官既为喜（印绶）
       又须防（防印及刃），引擎只取「喜 印」的一半

对应文档：`bazi/references/bazi_tonghui_guanhua.md`；引擎侧结构见
`bazi/references/bazi_chengbai_jiuying.md`（604 批）。
零行为变更：本批**只读底本与引擎表**，不改任何数据、判据与读数。
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
BAZI = HERE.parent
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
for sub in ("core", "scripts"):
    if str(BAZI / sub) not in sys.path:
        sys.path.insert(0, str(BAZI / sub))

from bazi_factors import _common as CM  # noqa: E402

SRC = BAZI / "data" / "sources"
SM = SRC / "sanming_tonghui_dz.dz.txt"        # 《三命通会》dz

L_ZG_XI = 1600   # 论正官【喜…】
L_ZG_JI = 1601   # 【忌…】
L_PG_XI = 1656   # 论偏官【喜…】
L_PG_JI = 1657   # 【以食为引忌…】
L_PG_ZHENG = 1660  # 偏官正文：「有制谓之偏官无制谓之七煞」
L_ZG_ZHENG = 1603  # 正官正文：「止许一位多则不宜」

# 书里的十神词 → 引擎的十神词
WORD2ENGINE = {
    "印绶": "印", "正印": "印", "偏印": "印",
    "食神": "食伤", "伤官": "食伤", "食制": "食伤",
    "正官": "官杀", "偏官": "官杀", "七煞": "官杀",
    "财星": "财", "正财": "财", "偏财": "财", "财": "财",
    "比肩": "比劫", "劫财": "比劫",
    "合煞": "官杀", "煞防": "官杀",
}
BRACKET = re.compile(r"[【\[]([^】\]]+)[】\]]")

_LINES: list[str] | None = None


def sm_lines() -> list[str]:
    global _LINES
    if _LINES is None:
        _LINES = SM.read_text(encoding="utf-8").splitlines()
    return _LINES


def line_at(n: int) -> str:
    ls = sm_lines()
    return ls[n - 1] if 0 < n <= len(ls) else ""


def bracket_block(a: int, b: int) -> str:
    """通会的喜忌块**跨两行**：【开在上一行、】收在下一行（如 L1600【…L1601…】）。"""
    txt = line_at(a) + line_at(b)
    m = re.search(r"[【\[]([^】\]]+)[】\]]", txt)
    return m.group(1) if m else ""


# 清单里的**条件从句**（不是喜项本身）：「逢官防财」＝遇官则防财；「煞防印及刃」＝须防印与刃
COND_CLAUSE = ("逢官防财", "煞防印及刃", "以财为引逢官防财")


def all_blocks(a: int, b: int) -> list[str]:
    """取这两行里的【…】块。正官的两个格形状不同：

    正官：L1600 开【、L1601 收】⇒ **跨行一个块**（喜与忌同块，用「忌」字分界）
    偏官：L1656 自带【喜…】、L1657 另起【以食为引忌…】⇒ **两个块**（喜块、忌块各一）
    """
    blocks: list[str] = []
    for n in (a, b):
        for m in re.finditer(r"[【\[]([^】\]]+)[】\]]", line_at(n)):
            blocks.append(m.group(1))
    if not blocks:
        txt = line_at(a) + line_at(b)
        m = re.search(r"[【\[]([^】\]]+)[】\]]", txt)
        if m:
            blocks.append(m.group(1))
    return blocks


def xi_ji_items(a: int, b: int) -> tuple[list[str], list[str]]:
    """把喜忌块切成（喜清单, 忌清单）——「忌」字是分界。"""
    blocks = all_blocks(a, b)
    xi: list[str] = []
    ji: list[str] = []
    for blk in blocks:
        if "喜" in blk and "忌" not in blk:
            xi += _split_items(blk.replace("喜", "", 1))
        elif "忌" in blk and "喜" not in blk:
            ji += _split_items(blk.split("忌", 1)[1])
        else:   # 跨行同块：按「忌」分界
            parts = blk.split("忌")
            xi += _split_items(parts[0].replace("喜", "", 1))
            ji += _split_items(parts[1])
    # 去掉条件从句（它们不是喜项本身）；从句剥掉后剩下的仍算一项
    def _strip(items: list[str]) -> list[str]:
        out = []
        for x in items:
            for c in COND_CLAUSE:
                x = x.replace(c, "")
            x = x.strip()
            if x:
                out.append(x)
        return out
    return _strip(xi), _strip(ji)


def _split_items(text: str) -> list[str]:
    return [x for x in re.split(r"[　\s\n]+", text.strip()) if x]


def to_engine(words: list[str]) -> set[str]:
    """书里的清单词 → 引擎十神词（只取能对上的十神；身旺/刑冲等非十神词不入）。"""
    out = set()
    for w in words:
        for k, v in WORD2ENGINE.items():
            if k in w:
                out.add(v)
    return out


OK_MSG = ("√ 通会正官／偏官对照：喜忌清单逐字回验；引擎 cheng／ji 映射后逐条落在书清单内；"
          "正官格「书喜 食神 vs 引擎忌 食伤」的交集已钉；引擎无运层与条件项已登记")


def _report(errs: list[str]) -> int:
    if errs:
        print("× 通会正官／偏官对照未过：")
        for e in errs:
            print("   -", e)
        return 1
    print(OK_MSG)
    return 0


# ============================================================ ① 清单与正文逐字
def check_quotes(errs: list[str]) -> None:
    probes = (
        (L_ZG_XI, "论正官【喜身旺　印绶　食神　以财为引逢官防财"),
        (L_ZG_JI, "忌身弱　偏官　伤官　刑冲泄气　贪合　入墓"),
        (L_PG_XI, "论偏官【喜身旺　印绶　合煞　食制羊刃　比肩"),
        (L_PG_JI, "以食为引忌身弱　财星　正官　刑冲"),
    )
    for ln, q in probes:
        if q not in line_at(ln):
            errs.append(f"源L{ln} 未见「{q[:20]}」——清单写法变了？")
    for (a, b) in ((L_ZG_XI, L_ZG_JI), (L_PG_XI, L_PG_JI)):
        blk = bracket_block(a, b)
        if not blk:
            errs.append(f"源L{a}–{b} 的【…】块没解析出来")
    if "有制谓之偏官无制谓之七煞" not in line_at(L_PG_ZHENG):
        errs.append(f"源L{L_PG_ZHENG} 未见「有制谓之偏官无制谓之七煞」")
    if "止许一位多则不宜" not in line_at(L_ZG_ZHENG):
        errs.append(f"源L{L_ZG_ZHENG} 未见「止许一位多则不宜」（官多不贵那条）")


# ============================================================ ② 引擎判据落在书清单内
def check_mapping(errs: list[str]) -> None:
    pairs = (("正官格", L_ZG_XI, L_ZG_JI), ("偏官格", L_PG_XI, L_PG_JI))
    for ge, l_xi, l_ji in pairs:
        rule = CM.PATTERN_CB_RULES.get(ge)
        if not rule:
            errs.append(f"引擎无「{ge}」判据")
            continue
        xi_words, ji_words = xi_ji_items(l_xi, l_ji)
        xi = to_engine(xi_words)
        ji = to_engine(ji_words)
        for key in rule["cheng"]:
            if key not in xi:
                errs.append(f"{ge} 的成条件「{key}」不在书 L{l_xi} 的喜清单里（{sorted(xi)}）")
        for key in rule["ji"]:
            if key not in ji:
                errs.append(f"{ge} 的忌条件「{key}」不在书 L{l_ji} 的忌清单里（{sorted(ji)}）")


# ============================================================ ③ 书喜 ∩ 引擎忌（正官格）
def check_conflict(errs: list[str]) -> None:
    """正官格：书「喜 食神」而引擎把「食伤」列为忌——交集非空，是「书分开、引擎合并」的证据。"""
    xi_words, ji_words = xi_ji_items(L_ZG_XI, L_ZG_JI)
    xi = to_engine(xi_words)
    ji = to_engine(ji_words)
    rule = CM.PATTERN_CB_RULES.get("正官格") or {}
    engine_ji = set(rule.get("ji") or ())
    overlap = xi & engine_ji
    if overlap != {"食伤"}:
        errs.append(f"正官格 书喜∩引擎忌 应恰为 {{'食伤'}}，实得 {sorted(overlap)}")
    if "食神" not in xi_words:
        errs.append("书 L1600 的喜清单里没有「食神」——交集结论的前提变了")
    if "伤官" not in ji_words:
        errs.append("书 L1601 的忌清单里没有「伤官」——交集结论的前提变了")


# ============================================================ ④ 引擎无运层与条件项
def check_no_yun_layer(errs: list[str]) -> None:
    """引擎的表只有 cheng/ji/jiu 三组十神：没有运、没有「官多/刑冲/贪合/入墓」这类条件。"""
    for ge in ("正官格", "偏官格"):
        rule = CM.PATTERN_CB_RULES.get(ge) or {}
        extra = set(rule) - {"cheng", "ji", "jiu"}
        if extra:
            errs.append(f"{ge} 出现了新维度 {sorted(extra)}——本批的「无运层/无条件项」登记须更新")
    # 关键词只扫**格局成败所在模块**（全仓有「入墓」等长生用语，与本条无关）
    blob = (BAZI / "scripts" / "bazi_factors" / "congrge.py").read_text(
        encoding="utf-8", errors="replace")
    for w in ("贪合", "入墓", "背禄", "逐马"):
        if w in blob:
            errs.append(f"引擎里出现了「{w}」——若已实现通会那层的条件，须同步更新登记")


# ============================================================ ⑤ 变异自证
def check_mutations(errs: list[str]) -> None:
    e: list[str] = []
    saved = dict(CM.PATTERN_CB_RULES)
    try:
        CM.PATTERN_CB_RULES["正官格"] = {"cheng": ("财", "印"), "ji": ("比劫",), "jiu": ("印",)}
        check_mapping(e)
        if not e:
            errs.append("变异①未被识别：忌条件换了仍判通过")
    finally:
        CM.PATTERN_CB_RULES.clear()
        CM.PATTERN_CB_RULES.update(saved)
    e = []
    saved2 = dict(CM.PATTERN_CB_RULES)
    try:
        CM.PATTERN_CB_RULES["偏官格"] = {"cheng": ("食伤", "印"), "ji": ("财",),
                                         "jiu": ("食伤", "印"), "yun": ("印乡",)}
        check_no_yun_layer(e)
        if not e:
            errs.append("变异②未被识别：给判据表加了运层仍判通过")
    finally:
        CM.PATTERN_CB_RULES.clear()
        CM.PATTERN_CB_RULES.update(saved2)
    e = []   # 把正官格的忌改成「官杀」⇒ 书喜∩引擎忌 不再是 {'食伤'} → 必须报红
    saved3 = dict(CM.PATTERN_CB_RULES)
    try:
        CM.PATTERN_CB_RULES["正官格"] = {"cheng": ("财", "印"), "ji": ("官杀",),
                                          "jiu": ("印",)}
        check_conflict(e)
    finally:
        CM.PATTERN_CB_RULES.clear()
        CM.PATTERN_CB_RULES.update(saved3)
    if not e:
        errs.append("变异③未被识别：交集结论的判定失效")


def main() -> int:
    errs: list[str] = []
    checks = (
        ("① 清单与正文逐字", check_quotes),
        ("② 引擎判据落在书清单内", check_mapping),
        ("③ 书喜∩引擎忌", check_conflict),
        ("④ 无运层与条件项", check_no_yun_layer),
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
