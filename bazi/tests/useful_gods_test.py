# -*- coding: utf-8 -*-
"""扶抑用神表：三档固定组 ＋ 从格层已判「真从·从旺」却给出反向喜忌（620 批立）。

`strength.py` 的 `useful_gods` / `taboo_gods` 完全由**强弱档**驱动，三档三组写死：

    偏旺 → 喜 [官杀, 食伤, 财]　忌 [印, 比劫]
    偏弱 → 喜 [印, 比劫]　　　　忌 [官杀, 食伤, 财]
    中和 → 喜 [印, 财, 官杀]　　忌 [比劫]

basis 自述「身旺喜克泄耗…——扶抑用神**通行口径**」，扶抑面**零「源L」**（`strength.py` 的引注只在四个登记型核查的文案里）。

书侧四处，方向与结构都不是这样：

| 出处 | 原文要点 | 与引擎的关系 |
|---|---|---|
| 《滴天髓阐微》源L1615 | 「旺则宜泄宜伤，衰则喜帮喜助，子平之理也。**然旺中有衰者存，不可损也；衰右有旺者存，不可益也**」 | 骨架有据，但**紧接的两条限缩 0 实现** |
| 《滴天髓阐微》源L1158 | 任氏曰「**庸俗只知旺用泄伤，衰用帮助，以致吉凶颠倒，宜忌淆乱也**」 | 书**指名否定**「只按旺衰取泄伤/帮助」 |
| 《滴天髓阐微》源L1454 | 「旺则宜抑，衰则宜扶，**印旺泄官宜财星，印衰逢财宜比劫**，此不易之法」 | 书给的是**条件配对**，不是固定三组 |
| 《滴天髓阐微》源L157 | 命例「满局金水，**反取金水**…此所谓『昆仑之水，**可顺而不可逆**也』」 | 旺极取同气（顺其势），与「旺→喜克泄耗」相反 |

**最硬的是层间冲突**：从格层已经把盘判成「真从·从旺」（`from_type="真从"`、`from_kind="从旺"`），
用它的是同一个 `strength` 字典，用神层却照「身旺」给出**官杀/食伤/财为喜、印/比劫为忌**——
恰好是从旺格**最忌**的一组。两套读数在同一份输出里互相打脸。

    壬子／癸亥／壬子／庚子：偏旺 4.7、真从·从旺 ⇒ 喜 [官杀,食伤,财]、忌 [印,比劫]
    壬申／壬子／壬子／庚子：偏旺 5.95、真从·从旺 ⇒ 同上

本批**不改**：改它会动「喜用」字段与所有下游叙述文字（读数不可比），且要先定
① 从格优先还是扶抑优先（书 L157/L1158 支持「顺其势」）；
② 中和档是否该存在（书只有「旺中有衰／衰中有旺」，说的是「不可损／不可益」，不是取一边）。
本批只登记、只实证、只写反向断言。

对应文档：`bazi/references/bazi_useful_gods_source.md`（620 批）。
零行为变更：只读底本、源码与实跑读数，不改表、不改判据、不改任何输出。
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

P_CONG1 = {"year": "壬子", "month": "癸亥", "day": "壬子", "hour": "庚子"}
P_CONG2 = {"year": "壬申", "month": "壬子", "day": "壬子", "hour": "庚子"}

_OK = ("√ 扶抑用神表核对：书源L1615 正句有据、但紧接的两条限缩（旺中有衰者不可损／衰右有旺者不可益）"
       "与源L1158 任氏「庸俗只知旺用泄伤」的否定皆 0 实现；表是三档固定组、`strength.py` 的扶抑／打分面零「源L」（书证只在登记型核查文案里）；"
       "从格层已判「真从·从旺」的盘仍被给出官杀/食伤/财为喜、印/比劫为忌（从旺格最忌的一组）")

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
    # 742 批：范围收窄到**扶抑用神与打分面**——登记型核查（642/643/644/649）的书证文案不算。
    # 旧判据是 `re.search(r"源L\d", src)` 全文扫，642 批一加书证即误报；见 references/bazi_strength_citation_audit.md。
    for n, snippet in _marks_outside_checks(src, "源L"):
        errs.append(f"strength.py:{n} 出现「源L」而不在登记型核查里——零书证口径变了，须重核本批结论：{snippet}")
    # 书的四条限缩在源码里应当 0 命中（若实现了，本批必须撤销）
    for kw in ("旺中有衰", "衰右有旺", "旺之极", "衰之极", "不可损", "不可益"):
        if kw in src:
            errs.append(f"源码出现「{kw}」——书的限缩已实现，620 登记须撤销")


# ============================================================ ③ 层间冲突（从格 vs 扶抑）
def check_conflict(errs: list[str]) -> None:
    for name, p in (("cong1", P_CONG1), ("cong2", P_CONG2)):
        s = _strength(p)
        if not (s.get("from_type") == "真从" and s.get("from_kind") == "从旺"):
            errs.append(f"{name} 的从格判定不再是「真从·从旺」（实为 {s.get('from_type')}/{s.get('from_kind')}）"
                        f"——冲突前提断了")
        if s.get("useful_gods") != WANG["useful"] or s.get("taboo_gods") != WANG["taboo"]:
            errs.append(f"{name} 的喜忌不再是「身旺固定组」——若已按从格改正，620 登记须撤销")
        # 从旺格与这组喜忌方向相反：喜里含克泄耗、忌里含同气
        for g in ("官杀", "食伤", "财"):
            if g not in s.get("useful_gods", []):
                errs.append(f"{name} 喜里没有「{g}」——「从旺却喜克泄耗」的对照缺一条")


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
        errs.append("变异③未被识别：把从旺盘换成非从盘仍判「层间冲突成立」")


def main() -> int:
    errs: list[str] = []
    for fn in (check_book, check_table, check_conflict, check_zhonghe, check_mutations):
        fn(errs)
    return _report(errs)


if __name__ == "__main__":
    raise SystemExit(main())
