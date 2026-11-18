# -*- coding: utf-8 -*-
"""文昌贵人：库内三套互相冲突的起例，引擎取其一、且 code 里零引注（622 批立）。

神煞出处登记在 `data/rules/rule_registry.json` 的 `ming.shensha`（自称「唯一权威登记」），
但**它的 `source.quote` 只有天乙贵人一句**（「甲戊庚牛羊…此是贵人强」）；
`kernel/yishu_core/variants/shensha.bazi.py` 的 `WEN_CHANG`（文昌贵人）表**没有任何引注**。

而库内对文昌有三套说法，互相冲突：

| 源 | 起例 |
|---|---|
| 《命理探源》源L743（引《紫薇斗数》） | 「甲乙巳午报君知，丙戊中宫丁己鸡，庚猪辛鼠壬逢虎，癸人见兔入云梯」 |
| 《三命通会》源L584 | 「有文昌贵甲人蛇口乙猪头丙狗丁龙戊向猴己午庚寅辛未贵六壬卯位癸逢牛」 |
| 《阴阳》表行源L359 | 「文昌 巳子申卯申卯亥午寅酉」（另一套，与本批两说皆不同） |

引擎 `WEN_CHANG`（甲巳／乙午／丙申／丁酉／戊申／己酉／庚亥／辛子／壬寅／癸卯）：
与《命理探源》**8 项可核全同**（甲乙丁己庚辛壬癸），丙戊「中宫」二字不落地支、不可机械核；
与《三命通会》**只有甲、戊两项相同**（其余 8 项全不同）。

本批**不改**：改表会动 shensha 维度与 5 例对齐读数；且要先定「一煞多源时以谁为准」的口径
（天乙贵人当年就是靠「从多数」定的：乙己 vs 乙庚）。本批只登记、只实证。

对应文档：`bazi/references/bazi_wenchang_source.md`（622 批）。
零行为变更：只读底本、源码与 registry。
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
BAZI = HERE.parent
if hasattr(sys, "stdout") and hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
for _p in (str(BAZI / "scripts"), str(BAZI / "core")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

TANYUAN = BAZI / "data" / "sources" / "mingli_tanyuan_dz.dz.txt"
TONGHUI = BAZI / "data" / "sources" / "sanming_tonghui_dz.dz.txt"
YINYANG = BAZI / "data" / "sources" / "yiin_dz.dz.txt"   # 表格式第三套（源L359）
SHENSHA = BAZI.parent / "kernel" / "yishu_core" / "variants" / "shensha.bazi.py"
REGISTRY = BAZI / "data" / "rules" / "rule_registry.json"

BOOK = {
    (TANYUAN, 743): "甲乙巳午报君知，丙戊中宫丁己鸡，庚猪辛鼠壬逢虎，癸人见兔入云梯",
    (TONGHUI, 584): "有文昌贵甲人蛇口乙猪头丙狗丁龙戊向猴己午庚寅辛未贵六壬卯位癸逢牛",
}

# 引擎表（WEN_CHANG）
ENGINE = {
    "甲": "巳", "乙": "午", "丙": "申", "丁": "酉", "戊": "申",
    "己": "酉", "庚": "亥", "辛": "子", "壬": "寅", "癸": "卯",
}
# 《三命通会》源L584 那套（蛇口=巳、猪头=亥、狗=戌、龙=辰、猴=申、牛=丑）
TONGHUI_SET = {
    "甲": "巳", "乙": "亥", "丙": "戌", "丁": "辰", "戊": "申",
    "己": "午", "庚": "寅", "辛": "未", "壬": "卯", "癸": "丑",
}
# 《命理探源》口诀里可机械落位的八项（丙戊作「中宫」，不落地支）
TANYUAN_SET = {
    "甲": "巳", "乙": "午", "丁": "酉", "己": "酉",
    "庚": "亥", "辛": "子", "壬": "寅", "癸": "卯",
}

_OK = ("√ 文昌贵人起例核对：库内三套说法并存（《命理探源》源L743 引《紫薇斗数》口诀／"
       "《三命通会》源L584 口诀／《阴阳》表行），引擎 WEN_CHANG 与《命理探源》8 项可核全同、"
       "与《三命通会》仅 2 项相同；而 registry 的 source.quote 只有天乙一句，文昌表 code 零引注")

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
        print("× 文昌起例核对未过：")
        for e in errs:
            print("   -", e)
        return 1
    print(_OK)
    return 0


# ============================================================ ① 两源逐字
def check_book(errs: list[str]) -> None:
    for (path, n), frag in BOOK.items():
        if frag not in _line(path, n):
            errs.append(f"{path.name} 源L{n} 未见文昌口诀逐字：{frag[:20]}…")
    # 第三套（表行）只登记「存在」，不机械映射
    if "文昌" not in _text(YINYANG):
        errs.append("第三套起例（表行）不见了——「库内三套说法」的登记须重核")


# ============================================================ ② 引擎表与两源的距离
def check_distance(errs: list[str]) -> None:
    from yishu_core import shensha as SS
    tbl = dict(SS.WEN_CHANG)
    if tbl != ENGINE:
        errs.append(f"引擎 WEN_CHANG 已变：{tbl}——本批的「取《命理探源》那套」结论须重核")
    # 与《三命通会》逐项比
    same = [k for k in ENGINE if ENGINE[k] == TONGHUI_SET[k]]
    if len(same) != 2:
        errs.append(f"与《三命通会》同项数＝{len(same)}（登记 2：甲、戊）——手工核对锚变了")
    # 与《命理探源》八项比
    diff = [k for k, v in TANYUAN_SET.items() if ENGINE.get(k) != v]
    if diff:
        errs.append(f"与《命理探源》在 {diff} 上不一致（登记 8/8 全同）")


# ============================================================ ③ 零引注：registry 只登记天乙
def check_registry(errs: list[str]) -> None:
    d = json.loads(_text(REGISTRY))
    entry = None
    for item in d.get("rules") or d.get("entries") or []:
        if isinstance(item, dict) and item.get("rule_id") == "ming.shensha":
            entry = item
    if entry is None:
        errs.append("rule_registry.json 里找不到 ming.shensha 条目")
        return
    quote = str((entry.get("source") or {}).get("quote") or "")
    if "甲戊庚牛羊" not in quote:
        errs.append("ming.shensha 的 source.quote 不再是天乙贵人句——「只登记天乙」的前提断了")
    if "文昌" in quote:
        errs.append("source.quote 里出现「文昌」——若文昌已登记，622 须撤销")
    # 源码：WEN_CHANG 附近无引注
    src = _text(SHENSHA)
    at = src.find("WEN_CHANG = {")
    if at < 0:
        errs.append("源码里找不到 WEN_CHANG 表")
        return
    head = "\n".join(src[:at].splitlines()[-3:])
    if "源L" in head or "《" in head:
        errs.append("WEN_CHANG 表上方已出现引注/书名——「code 零引注」的登记须重核")


# ============================================================ ④ 变异自证
def check_mutations(errs: list[str]) -> None:
    # ① 书句被改（只改内存）
    e: list[str] = []
    saved = _text(TANYUAN)
    try:
        _CACHE[str(TANYUAN)] = saved.replace(
            "甲乙巳午报君知，丙戊中宫丁己鸡", "甲乙巳午报君知，丙戊中宫丁己鸡（改）", 1)
        check_book(e)
    finally:
        _CACHE[str(TANYUAN)] = saved
    if not e:
        errs.append("变异①未被识别：改掉《命理探源》文昌口诀仍判通过")

    # ② 引擎表被改成《三命通会》那套（只改内存）
    e = []
    from yishu_core import shensha as SS
    saved_tbl = dict(SS.WEN_CHANG)
    try:
        SS.WEN_CHANG = dict(TONGHUI_SET)
        check_distance(e)
    finally:
        SS.WEN_CHANG = saved_tbl
    if not e:
        errs.append("变异②未被识别：把引擎表换成《三命通会》那套仍判「距离＝2」")

    # ③ registry 里塞进文昌（只改内存）
    e = []
    saved_reg = _text(REGISTRY)
    try:
        _CACHE[str(REGISTRY)] = saved_reg.replace(
            '"quote": "甲戊庚牛羊', '"quote": "文昌：甲戊庚牛羊', 1)
        check_registry(e)
        check_book(e)
    finally:
        _CACHE[str(REGISTRY)] = saved_reg
    if not e:
        errs.append("变异③未被识别：往 registry 的 quote 里塞进文昌仍判通过")


def main() -> int:
    errs: list[str] = []
    for fn in (check_book, check_distance, check_registry, check_mutations):
        fn(errs)
    return _report(errs)


if __name__ == "__main__":
    raise SystemExit(main())
