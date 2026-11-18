# -*- coding: utf-8 -*-
"""《三命通会》喜忌清单 × 引擎十格成败判据**整表对照**（八字科；608 批立）。

**背景**：607 批核了通会「论正官／论偏官」两格的喜忌清单，发现引擎的 `cheng`／`ji`
逐条落在书清单内，但**正官格上书「喜 食神」与引擎「忌 食伤」相交**——书把食神／伤官
分两神、引擎合成一个「食伤」。本批把同一套解析器**扩到通会给出清单的全部七格**，
做成整表。

**通会给出喜忌清单的格（现场扫出，共 7 个）**

    · 正官：喜忌在《三命通会》源L1600–1601（对应引擎「正官格」）
    · 偏官：喜忌在《三命通会》源L1656–1657（对应引擎「偏官格」）
    · 正财：喜忌在《三命通会》源L1683–1684（对应引擎「正财格」）
    · 印绶：喜忌在《三命通会》源L1718–1719（对应引擎「正印格」）
    · 杂气：喜忌在《三命通会》源L1734（引擎不建该格）
    · 伤官：喜忌在《三命通会》源L1742–1743（对应引擎「伤官格」）
    · 食神：喜忌在《三命通会》源L1744（对应引擎「食神格」）

**608 批的整表结论（本文件守的就是这个状态）**

    可对照的 6 格（杂气书有清单但引擎不建格）：
      引擎 `cheng` 十神落在书**喜**清单 —— 5/6
      引擎 `ji`   十神落在书**忌**清单 —— 2/6
      引擎 `cheng` 与书**忌**（含条件从句）相交（方向相反的证据）—— 1 格
      引擎 `jiu`（救应）在书喜∪忌里有对应 —— 5/6（通会**没有救应栏**）

对应文档：`bazi/references/bazi_tonghui_gebiao.md`；两格细账见
`bazi/references/bazi_tonghui_guanhua.md`（607 批）。零行为变更：本批**只读底本与引擎表**。
"""
from __future__ import annotations

import json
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

SM = BAZI / "data" / "sources" / "sanming_tonghui_dz.dz.txt"

WORD2ENGINE = {
    "印绶": "印", "正印": "印", "偏印": "印",
    "食神": "食伤", "伤官": "食伤", "食制": "食伤",
    "正官": "官杀", "偏官": "官杀", "七煞": "官杀", "合煞": "官杀",
    "财星": "财", "正财": "财", "偏财": "财", "财": "财",
    "比肩": "比劫", "劫财": "比劫",
}
# 条件从句：喜侧词（以X为引）与忌侧词（逢X防Y ⇒ Y 为忌）
COND_TO_XI = {
    "以食为引": ["食伤"], "以官为引": ["官杀"], "宜行财乡": ["财"],
    "七煞逢印看煞": ["官杀", "印"],
}
COND_TO_JI = {
    "逢官防财": ["财"], "逄财防官": ["官杀"], "逢食防财": ["财"],
}
COND = tuple(COND_TO_XI) + tuple(COND_TO_JI) + ("煞防印及刃", "以财为引逢官防财",
                                                 "伤尽", "空絶冲合")

# 通会格 → (喜行, 忌行, 引擎对应格)
GE = {'正官': (1600, 1601, '正官格'), '偏官': (1656, 1657, '偏官格'), '正财': (1683, 1684, '正财格'), '印绶': (1718, 1719, '正印格'), '杂气': (1734, 1734, None), '伤官': (1742, 1743, '伤官格'), '食神': (1744, 1744, '食神格')}

# 冻版整表（现场重算后逐格比对）
TABLE = {'正官': {'行': [1600, 1601], '书喜': ['身旺', '印绶', '食神', '以财为引'], '书忌': ['身弱', '偏官', '伤官', '刑冲泄气', '贪合', '入墓'], '书喜_引擎词': ['印', '财', '食伤'], '书忌_引擎词': ['官杀', '财', '食伤'], '引擎格': '正官格', 'cheng': ['财', '印'], 'ji': ['食伤'], 'jiu': ['印'], 'cheng_在书喜': True, 'ji_在书忌': True, '喜忌交集': ['食伤'], 'cheng_逆书': [], 'ji_不在书忌': []}, '偏官': {'行': [1656, 1657], '书喜': ['身旺', '印绶', '合煞', '食制羊刃', '比肩', '\uee9c'], '书忌': ['身弱', '财星', '正官', '刑冲'], '书喜_引擎词': ['印', '官杀', '比劫', '食伤'], '书忌_引擎词': ['官杀', '财'], '引擎格': '偏官格', 'cheng': ['食伤', '印'], 'ji': ['财'], 'jiu': ['食伤', '印'], 'cheng_在书喜': True, 'ji_在书忌': True, '喜忌交集': [], 'cheng_逆书': [], 'ji_不在书忌': []}, '正财': {'行': [1683, 1684], '书喜': ['身旺', '印绶', '食神'], '书忌': ['身弱', '比肩', '羊刃'], '书喜_引擎词': ['印', '食伤'], '书忌_引擎词': ['官杀', '比劫'], '引擎格': '正财格', 'cheng': ['食伤', '正官'], 'ji': ['七杀', '比劫'], 'jiu': ['食伤', '正官'], 'cheng_在书喜': False, 'ji_在书忌': False, '喜忌交集': [], 'cheng_逆书': ['正官'], 'ji_不在书忌': ['七杀']}, '印绶': {'行': [1718, 1719], '书喜': ['食神', '天月徳'], '书忌': ['刑冲', '伤官', '死墓辰戌印怕木', '丑未印不怕木'], '书喜_引擎词': ['印', '官杀', '食伤'], '书忌_引擎词': ['食伤'], '引擎格': '正印格', 'cheng': ['官杀'], 'ji': ['财'], 'jiu': ['比劫'], 'cheng_在书喜': True, 'ji_在书忌': False, '喜忌交集': [], 'cheng_逆书': [], 'ji_不在书忌': ['财']}, '杂气': {'行': [1734, 1734], '书喜': ['身旺', '刑冲', '身旺', '刑冲'], '书忌': ['压伏', '压伏'], '书喜_引擎词': [], '书忌_引擎词': []}, '伤官': {'行': [1742, 1743], '书喜': ['身旺', '财星', '印绶'], '书忌': ['身弱', '无财', '刑冲', '入墓'], '书喜_引擎词': ['印', '财'], '书忌_引擎词': ['财'], '引擎格': '伤官格', 'cheng': ['财', '印'], 'ji': ['官杀'], 'jiu': ['印'], 'cheng_在书喜': True, 'ji_在书忌': False, '喜忌交集': [], 'cheng_逆书': [], 'ji_不在书忌': ['官杀']}, '食神': {'行': [1744, 1744], '书喜': ['身旺', '身旺'], '书忌': ['身弱', '比肩', '身弱', '比肩'], '书喜_引擎词': ['财'], '书忌_引擎词': ['比劫', '财'], '引擎格': '食神格', 'cheng': ['财'], 'ji': ['印'], 'jiu': ['财'], 'cheng_在书喜': True, 'ji_在书忌': False, '喜忌交集': [], 'cheng_逆书': [], 'ji_不在书忌': ['印']}}

TALLY = {"cheng_在书喜": 5, "ji_在书忌": 2,
         "cheng_逆书": 1, "jiu_有对应": 5,
         "可对照格": 6, "有清单格": 7}

_LINES: list[str] | None = None


def sm_lines() -> list[str]:
    global _LINES
    if _LINES is None:
        _LINES = SM.read_text(encoding="utf-8").splitlines()
    return _LINES


def blocks(a: int, b: int) -> list[str]:
    out = []
    for n in (a, b):
        for m in re.finditer(r"[【\[]([^】\]]+)[】\]]", sm_lines()[n - 1]):
            out.append(m.group(1))
    if not out:
        txt = sm_lines()[a - 1] + sm_lines()[b - 1]
        m = re.search(r"[【\[]([^】\]]+)[】\]]", txt)
        if m:
            out.append(m.group(1))
    return out


def _split(text: str) -> list[str]:
    return [x for x in re.split(r"[　\s\n]+", text.strip()) if x]


def items(a: int, b: int) -> tuple[list[str], list[str]]:
    xi, ji = [], []
    for blk in blocks(a, b):
        if "喜" in blk and "忌" not in blk:
            xi += _split(blk.replace("喜", "", 1))
        elif "忌" in blk and "喜" not in blk:
            ji += _split(blk.split("忌", 1)[-1])
        elif "忌" in blk:
            parts = blk.split("忌")
            xi += _split(parts[0].replace("喜", "", 1))
            ji += _split(parts[1])

    def strip(items_):
        out = []
        for x in items_:
            for c in COND:
                x = x.replace(c, "")
            x = x.strip()
            if x:
                out.append(x)
        return out
    return strip(xi), strip(ji)


def clause_words(items_: list[str]) -> tuple[list[str], list[str]]:
    xi, ji = [], []
    for x in items_:
        for c, ws in COND_TO_XI.items():
            if c in x:
                xi += ws
        for c, ws in COND_TO_JI.items():
            if c in x:
                ji += ws
    return sorted(set(xi)), sorted(set(ji))


def to_engine(words: list[str]) -> list[str]:
    out = []
    for w in words:
        for k, v in WORD2ENGINE.items():
            if k in w and v not in out:
                out.append(v)
    return sorted(out)


def compute() -> dict:
    out = {}
    for name, (a, b, ge) in GE.items():
        xi_w, ji_w = items(a, b)
        raw = []
        for blk in blocks(a, b):
            if "喜" in blk:
                raw += _split(blk.replace("喜", "", 1))
            if "忌" in blk:
                raw += _split(blk.split("忌", 1)[-1])
        cxi, cji = clause_words(raw)
        row = {"行": [a, b], "书喜": xi_w, "书忌": ji_w,
               "书喜_引擎词": sorted(set(to_engine(xi_w)) | set(cxi)),
               "书忌_引擎词": sorted(set(to_engine(ji_w)) | set(cji))}
        if ge:
            rule = CM.PATTERN_CB_RULES.get(ge) or {}
            row["引擎格"] = ge
            row["cheng"] = list(rule.get("cheng") or ())
            row["ji"] = list(rule.get("ji") or ())
            row["jiu"] = list(rule.get("jiu") or ())
            row["cheng_在书喜"] = all(k in row["书喜_引擎词"] for k in row["cheng"])
            row["ji_在书忌"] = all(k in row["书忌_引擎词"] for k in row["ji"])
            row["喜忌交集"] = sorted(set(row["书喜_引擎词"]) & set(row["ji"]))
            row["cheng_逆书"] = sorted(k for k in row["cheng"] if k not in row["书喜_引擎词"])
            row["ji_不在书忌"] = sorted(k for k in row["ji"] if k not in row["书忌_引擎词"])
        out[name] = row
    return out


def _report(errs: list[str]) -> int:
    if errs:
        print("× 通会喜忌整表对照未过：")
        for e in errs:
            print("   -", e)
        return 1
    print("√ 通会喜忌整表：7 个有清单的格逐格相符；可对照 6 格——"
          "cheng 落在书喜 5、ji 落在书忌 2、"
          "cheng 与书忌相交 1 格、jiu 有对应 5")
    return 0


# ============================================================ ① 整表逐格比对
def check_table(errs: list[str]) -> None:
    now = compute()
    if set(now) != set(TABLE):
        errs.append(f"格的集合变了：多 {set(now) - set(TABLE)}／少 {set(TABLE) - set(now)}")
    for sec, row in TABLE.items():
        cur = now.get(sec, {})
        for k, v in row.items():
            if cur.get(k) != v:
                errs.append(f"{sec}.{k}：现场 {cur.get(k)!r} ≠ 登记 {v!r}")


# ============================================================ ② 汇总计数
def check_tally(errs: list[str]) -> None:
    now = compute()
    cmp_ = [k for k, v in now.items() if v.get("引擎格")]
    got = {
        "可对照格": len(cmp_),
        "有清单格": len(now),
        "cheng_在书喜": sum(1 for k in cmp_ if now[k]["cheng_在书喜"]),
        "ji_在书忌": sum(1 for k in cmp_ if now[k]["ji_在书忌"]),
        "cheng_逆书": sum(1 for k in cmp_ if now[k]["cheng_逆书"]),
        "jiu_有对应": sum(1 for k in cmp_
                       if set(now[k]["jiu"]) & (set(now[k]["书喜_引擎词"]) |
                                                set(now[k]["书忌_引擎词"]))),
    }
    for k, want in TALLY.items():
        if got.get(k) != want:
            errs.append(f"汇总「{k}」应 {want}，实得 {got.get(k)}")


# ============================================================ ③ 引擎十格与书的对应关系
def check_ge_map(errs: list[str]) -> None:
    """通会没给清单的四格（偏财／偏印／建禄／月刃）与「杂气」这一格，必须如实登记。"""
    no_list = ("偏财格", "偏印格", "建禄格", "月刃格")
    for ge in no_list:
        if ge in CM.PATTERN_CB_RULES:
            continue
        errs.append(f"引擎已无「{ge}」——通会无清单四格的登记须重核")
    if "杂气" in TABLE and TABLE["杂气"].get("引擎格"):
        errs.append("杂气格被登记成可对照——引擎不建该格（见『不适用』节），登记有误")
    if len(CM.PATTERN_CB_RULES) != 10:
        errs.append(f"引擎十格应仍为 10，实为 {len(CM.PATTERN_CB_RULES)}")


# ============================================================ ④ 变异自证
def check_mutations(errs: list[str]) -> None:
    e: list[str] = []
    saved = dict(CM.PATTERN_CB_RULES)
    try:
        CM.PATTERN_CB_RULES["正财格"] = {"cheng": ("食伤", "财"), "ji": ("比劫",),
                                        "jiu": ("食伤", "财")}
        check_table(e)
        if not e:
            errs.append("变异①未被识别：换了正财格的判据仍判通过")
    finally:
        CM.PATTERN_CB_RULES.clear()
        CM.PATTERN_CB_RULES.update(saved)
    e = []   # 换食神格的判据 ⇒ 汇总计数必然变 → 必须报红
    saved2 = dict(CM.PATTERN_CB_RULES)
    try:
        CM.PATTERN_CB_RULES["食神格"] = {"cheng": ("印",), "ji": ("印",),
                                         "jiu": ("财",)}
        check_tally(e)
    finally:
        CM.PATTERN_CB_RULES.clear()
        CM.PATTERN_CB_RULES.update(saved2)
    if not e:
        errs.append("变异②未被识别：汇总计数的判定失效")


def main() -> int:
    errs: list[str] = []
    checks = (
        ("① 整表逐格比对", check_table),
        ("② 汇总计数", check_tally),
        ("③ 引擎十格与书的对应", check_ge_map),
        ("④ 变异自证", check_mutations),
    )
    for name, fn in checks:
        before = len(errs)
        fn(errs)
        if len(errs) > before and "-v" in sys.argv:
            print(f"  [{name}] 红 {len(errs) - before} 条")
    return _report(errs)


if __name__ == "__main__":
    raise SystemExit(main())
