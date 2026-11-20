# -*- coding: utf-8 -*-
"""扶抑用神表：三档固定组 ＋ 从旺／从强用神对齐（620 批立，779 批改判）。

`strength.py` 的 `useful_gods` / `taboo_gods` 默认由**强弱档**驱动，三档三组写死：

    偏旺 → 喜 [官杀, 食伤, 财]　忌 [印, 比劫]
    偏弱 → 喜 [印, 比劫]　　　　忌 [官杀, 食伤, 财]
    中和 → 喜 [印, 财, 官杀]　　忌 [比劫]

书侧四处，方向与结构都不是这样：

| 出处 | 原文要点 | 与引擎的关系 |
|---|---|---|
| 《滴天髓阐微》源L1615 | 「旺则宜泄宜伤，衰则喜帮喜助，子平之理也。**然旺中有衰者存，不可损也；衰右有旺者存，不可益也**」 | 骨架有据，但**紧接的两条限缩 0 实现** |
| 《滴天髓阐微》源L1158 | 任氏曰「**庸俗只知旺用泄伤，衰用帮助，以致吉凶颠倒，宜忌淆乱也**」 | 书**指名否定**「只按旺衰取泄伤/帮助」 |
| 《滴天髓阐微》源L1454 | 「旺则宜抑，衰则宜扶，**印旺泄官宜财星，印衰逢财宜比劫**，此不易之法」 | 书给的是**条件配对**，不是固定三组 |
| 《滴天髓阐微》源L157 | 命例「满局金水，**反取金水**…此所谓『昆仑之水，**可顺而不可逆**也』」 | 旺极取同气（顺其势），与「旺→喜克泄耗」相反 |

**620 批登记的层间冲突**：从格层判「真从·从旺」而用神层照「身旺」给出
官杀/食伤/财为喜、印/比劫为忌，恰是从旺格最忌的一组：

    壬子／癸亥／壬子／庚子：偏旺 4.7、真从·从旺 ⇒ 旧喜 [官杀,食伤,财]、忌 [印,比劫]
    壬申／壬子／壬子／庚子：偏旺 5.95、真从·从旺 ⇒ 同上

**779 批（BC007）改判**：`from_type="真从"` 且 `from_kind` 为「从旺／从强」时，
用神改按「顺其势」——喜 [印, 比劫]，忌 [官杀, 食伤, 财]；basis 改书证文案。
专旺五格（曲直／炎上／稼穑／从革／润下）不在本批扩张，仍走扶抑档。

本门现断言：① 四处书证在位；② 三档固定表与「扶抑用神通行口径」仍在；
③ 从旺／从强两盘喜忌与 basis 已对齐（回到旧组即红）；④ 中和档与书无对应；
⑤ 变异自证五类。

对应文档：`bazi/references/bazi_useful_gods_source.md`（620 立，779 增补）。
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

DTS = BAZI / "data" / "sources" / "ditian_sui_chanwei_dz.dz.txt"
STRENGTH = BAZI / "scripts" / "bazi_factors" / "strength.py"

BOOK = {
    1615: ("旺则宜泄宜伤，衰则喜帮喜助，子平之理也", "然旺中有衰者存，不可损也", "衰右有旺者存，不可益也"),
    1158: ("庸俗只知旺用泄伤，衰用帮助，以致吉凶颠倒，宜忌淆乱也",),
    1454: ("印旺泄官宜财星，印衰逢财宜比劫",),
    157: ("满局金水，反取金水", "可顺而不可逆也"),
}

WANG = {"useful": ["官杀", "食伤", "财"], "taboo": ["印", "比劫"]}
RUO = {"useful": ["印", "比劫"], "taboo": ["官杀", "食伤", "财"]}
ZHONG = {"useful": ["印", "财", "官杀"], "taboo": ["比劫"]}
CONG = {"useful": ["印", "比劫"], "taboo": ["官杀", "食伤", "财"]}

P_CONG1 = {"year": "壬子", "month": "癸亥", "day": "壬子", "hour": "庚子"}
P_CONG2 = {"year": "壬申", "month": "壬子", "day": "壬子", "hour": "庚子"}

_OK = ("√ 扶抑用神表核对：三档固定组仍在、`strength.py` 扶抑／打分面零「源L」；"
       "从格层判「真从·从旺」的盘已按「顺其势」给出喜 [印,比劫]、忌 [官杀,食伤,财]（779 批）；"
       "专旺五格仍走扶抑档，未在本批扩张")

_CACHE: dict[str, str] = {}


def _text(path: Path) -> str:
    k = str(path)
    if k not in _CACHE:
        _CACHE[k] = path.read_text(encoding="utf-8")
    return _CACHE[k]


def _line(n: int) -> str:
    return _text(DTS).splitlines()[n - 1]


def _marks_outside_checks(src: str, mark: str) -> list[tuple[int, str]]:
    """742 批：位置判据——`mark` 只许落在登记型核查（`*_check` 函数体）或带「核查／登记型」的行尾注释里。"""
    out = []
    inside = False
    for n, line in enumerate(src.split("\n"), 1):
        if line.startswith("def "):
            inside = line[4:].split("(")[0].endswith("_check")
        h = line.find("#")
        in_comment = h >= 0 and ("核查" in line[h:] or "登记型" in line[h:])
        for pos in [i for i in range(len(line)) if line.startswith(mark, i)]:
            if not (inside or (in_comment and pos > h)):
                out.append((n, line.strip()))
                break
    return out


def _strength(p: dict) -> dict:
    from chart import chart_from_pillars
    from analyze import analyze
    return analyze(chart_from_pillars(dict(p)))["strength"]


def _report(errs: list[str]) -> int:
    if errs:
        print("× 扶抑用神表核对未过：")
        for e in errs:
            print("   -", e)
        return 1
    print(_OK)
    return 0


# ============================================================ ① 四处书证逐字
def check_book(errs: list[str]) -> None:
    for n, frags in BOOK.items():
        line = _line(n)
        for frag in frags:
            if frag not in line:
                errs.append(f"源L{n} 未见「{frag}」——书证锚须重核")


# ============================================================ ② 三档固定表与零书证
def _branch(src: str, label: str) -> str:
    """取某个强弱档的分支块（到下一个 `elif`/`else` 之前）。"""
    at = src.find(f'if strength == "{label}"')
    if at < 0:
        at = src.find(f'elif strength == "{label}"')
    if at < 0:
        return ""
    end = len(src)
    for mark in ('elif strength ==', "else:"):
        k = src.find(mark, at)
        if 0 <= k < end:
            end = k
    return src[at:end]


def check_table(errs: list[str]) -> None:
    src = _text(STRENGTH)
    for label, group in (("偏旺", WANG), ("偏弱", RUO)):
        blk = _branch(src, label)
        if not blk:
            errs.append(f"源码里找不到「{label}」分支——三档结构已改，620 登记须重核")
            continue
        for key, val in group.items():
            want = key + " = [" + ", ".join(f'"{v}"' for v in val) + "]"
            if want not in blk:
                errs.append(f"{label} 分支里找不到 {key}={val}——表结构已改")
    blk = _branch(src, "中和")
    if not blk:
        # 中和是 else 分支，没有 label
        at = src.find("else:", src.find('if strength == "偏旺"'))
        blk = src[at:at + 200] if at >= 0 else ""
    for key, val in ZHONG.items():
        want = key + " = [" + ", ".join(f'"{v}"' for v in val) + "]"
        if want not in blk:
            errs.append(f"中和分支里找不到 {key}={val}——表结构已改")
    if "扶抑用神通行口径" not in src:
        errs.append("basis 文案「扶抑用神通行口径」不在——自我标注为零书证的前提断了")
    if "从旺／从强格顺其势" not in src:
        errs.append("从旺／从强 basis 不在——779 批的顺其势口径断了")
    if 'from_kind in ("从旺", "从强")' not in src:
        errs.append("从旺／从强覆盖条件不在——779 批的适用范围断了")
    # 742 批：范围收窄到**扶抑用神与打分面**——登记型核查（642/643/644/649）的书证文案不算。
    # 旧判据是 `re.search(r"源L\d", src)` 全文扫，642 批一加书证即误报；见 references/bazi_strength_citation_audit.md。
    for n, snippet in _marks_outside_checks(src, "源L"):
        errs.append(f"strength.py:{n} 出现「源L」而不在登记型核查里——零书证口径变了，须重核本批结论：{snippet}")
    # 书的四条限缩在源码里应当 0 命中（若实现了，本批必须撤销）
    for kw in ("旺中有衰", "衰右有旺", "旺之极", "衰之极", "不可损", "不可益"):
        if kw in src:
            errs.append(f"源码出现「{kw}」——书的限缩已实现，620 登记须撤销")


# ============================================================ ③ 层间已对齐（从格 vs 扶抑）
def check_conflict(errs: list[str]) -> None:
    for name, p in (("cong1", P_CONG1), ("cong2", P_CONG2)):
        s = _strength(p)
        if not (s.get("from_type") == "真从" and s.get("from_kind") == "从旺"):
            errs.append(f"{name} 的从格判定不再是「真从·从旺」（实为 {s.get('from_type')}/{s.get('from_kind')}）"
                        f"——对齐前提断了")
        if s.get("useful_gods") != CONG["useful"] or s.get("taboo_gods") != CONG["taboo"]:
            errs.append(f"{name} 的喜忌未按「顺其势」：喜 {s.get('useful_gods')}／忌 {s.get('taboo_gods')}"
                        f"（应喜 {CONG['useful']}、忌 {CONG['taboo']}）——从旺用神又被打回旧组")
        if "顺其势" not in (s.get("useful_basis") or ""):
            errs.append(f"{name} 的 useful_basis 未标「顺其势」：{s.get('useful_basis')}")
        # 对照：喜里不得再出现克泄耗、忌里不得再出现同气
        for g in ("官杀", "食伤", "财"):
            if g in s.get("useful_gods", []):
                errs.append(f"{name} 喜里仍有克泄耗「{g}」——BC007 未真的对齐")
        for g in ("印", "比劫"):
            if g in s.get("taboo_gods", []):
                errs.append(f"{name} 忌里仍有同气「{g}」——BC007 未真的对齐")


# ============================================================ ④ 实证：中和档与书无对应
def check_zhonghe(errs: list[str]) -> None:
    src = _text(STRENGTH)
    if '"中和"' not in src:
        errs.append("源码里找不到中和档——三档结构已改")
    if "中和取五行流通" not in src:
        errs.append("中和档 basis 文案不在——「书无中和档」的对照须重核")
    line = _line(1615)
    if "中和" in line:
        errs.append("源L1615 出现「中和」——「书无中和档」的断言须撤销")


# ============================================================ ⑤ 变异自证
def check_mutations(errs: list[str]) -> None:
    global _strength
    # ① 书句被改（只改内存）
    e: list[str] = []
    saved = _text(DTS)
    try:
        _CACHE[str(DTS)] = saved.replace("然旺中有衰者存，不可损也", "旺则当损，不必存疑", 1)
        check_book(e)
    finally:
        _CACHE[str(DTS)] = saved
    if not e:
        errs.append("变异①未被识别：把「旺中有衰者存，不可损也」改掉仍判通过")

    # ② 固定组被改（只改内存）
    e = []
    saved_src = _text(STRENGTH)
    try:
        _CACHE[str(STRENGTH)] = saved_src.replace(
            'useful = ["官杀", "食伤", "财"]', 'useful = ["官杀", "食伤"]', 1)
        check_table(e)
    finally:
        _CACHE[str(STRENGTH)] = saved_src
    if not e:
        errs.append("变异②未被识别：把身旺组删掉一项仍判通过")

    # ③ 从格盘换成普通偏旺盘（应脱离「真从·从旺」前提）
    e = []
    saved_p = dict(P_CONG1)
    try:
        P_CONG1["hour"] = "丙午"
        check_conflict(e)
    finally:
        P_CONG1.clear()
        P_CONG1.update(saved_p)
    if not e:
        errs.append("变异③未被识别：把从旺盘换成非从盘仍判对齐成立")

    # ④ 把对齐后的喜忌打回旧「身旺固定组」（只改内存，模拟回归）
    e = []
    saved_fn = _strength
    good = _strength(P_CONG1)

    def _wrong(_p):
        out = dict(good)
        out.update(WANG)
        out["useful_basis"] = "身旺喜克泄耗（官杀/食伤/财），身弱喜生扶（印/比劫）——扶抑用神通行口径"
        return out

    try:
        _strength = _wrong
        check_conflict(e)
    finally:
        _strength = saved_fn
    if not e:
        errs.append("变异④未被识别：从旺喜忌退回旧组仍判通过")


def main() -> int:
    errs: list[str] = []
    for fn in (check_book, check_table, check_conflict, check_zhonghe, check_mutations):
        fn(errs)
    return _report(errs)


if __name__ == "__main__":
    raise SystemExit(main())
