# -*- coding: utf-8 -*-
"""用神三套口径：仲裁层叫「调候 vs 格局」，实参却只有扶抑；佐神在分歧分支不参比（621 批立）。

同一份 `conclusion` 里有三套「用神」口径：

| 口径 | 字段 | 书里的位置 |
|---|---|---|
| 格局（月令） | `pattern`／`pattern_cheng_bai`／`ji` 表 | 《子平真诠评注》源L121「八字用神，**专求月令**…」、源L347「八字用神**专凭月令**…月令，本也；外格，末也」 |
| 扶抑 | `useful_gods`／`taboo_gods` | 非「用神」，是取运辅助（620 批：骨架句有据、限缩未实现） |
| 调候 | `tiaohou`（主神／佐神） | 《穷通宝鉴》源L11「所以贵在**折衷**，归於中道」（只给折衷，不给排序） |

只有一处仲裁：`tiaohou_pattern_conflict`。而它的实参是——

```python
useful = strength_result.get("useful_gods")      # 扶抑喜
taboo  = strength_result.get("taboo_gods")       # 扶抑忌
pattern_desc = f"格局={pattern}，强弱={strength}，扶抑喜用=…，忌=…"
```

⇒ **名字叫「调候与格局」，实际比的是「调候 vs 扶抑」**：格局层自己的 `ji` 表（如建禄格 `ji=("印",)`）
根本没进场。于是同一个「印」在同一份输出里有三种说法，仲裁只登记了其中一路。

实证盘 壬午／戊寅／甲申／庚午（建禄格、偏弱 −2.3）：

| 层 | 对「印」的说法 |
|---|---|
| 格局（`ji=("印",)`） | basis 写「**忌神透:印**」 |
| 扶抑（偏弱） | `useful_gods` 写「**喜 印**」 |
| 调候（主丙／佐癸） | 佐神癸＝**印** |
| 仲裁层 | 只说「调候主神丙（食伤）落在格局扶抑忌类…」——**佐神癸（印）一个字没提** |

而佐神只在「主神一致」分支里被检查（源码 `if assist_stem and assist_role and assist_role not in useful_set`），
**主神落忌类时佐神完全不参比** ⇒ 上面那条「格局忌印／扶抑喜印」的反向冲突留在了暗处。

本批**不改**：改仲裁层＝改判据与 detail 文案（`verdicts` 会变，读数不可比），且要先裁
「三套口径的先后」（书只给「专求月令」＋「贵在折衷」，未给排序）。本批只登记、只实证。

对应文档：`bazi/references/bazi_yongshen_arbitration.md`（621 批）。
零行为变更：只读底本、真源源码与实跑读数。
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

ZP = BAZI / "data" / "sources" / "ziping_zhenquan_pingzhu_dz.dz.txt"
QT = BAZI / "data" / "sources" / "qiong_tong_bao_jian_dz.dz.txt"
ARB = BAZI / "core" / "yishu_core" / "conflict_resolution.py"       # 产物
ARB_SRC = BAZI.parent / "kernel" / "yishu_core" / "common" / "conflict_resolution.py"  # 真源

BOOK = {
    (ZP, 121): ("八字用神，专求月令", "财官印食，此用神之善而顺用之者也"),
    (ZP, 347): ("八字用神专凭月令，月无用神，徐寻格局", "月令，本也；外格，末也"),
    (QT, 11): ("所以贵在折衷，归於中道",),
}

P_CONFLICT = {"year": "壬午", "month": "戊寅", "day": "甲申", "hour": "庚午"}

_OK = ("√ 用神三套口径核对：书源L121「八字用神，专求月令」与源L347「月令，本也；外格，末也」逐字在位；"
       "仲裁层名叫「调候与格局」却只读扶抑喜忌（格局 ji 表未进场）；佐神只在「主神一致」分支参比；"
       "实证盘 壬午／戊寅／甲申／庚午 的「印」在格局是忌、在扶抑是喜、在调候是佐神，仲裁只登记了主神那一路")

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
        print("× 用神口径核对未过：")
        for e in errs:
            print("   -", e)
        return 1
    print(_OK)
    return 0


# ============================================================ ① 三处书证逐字
def check_book(errs: list[str]) -> None:
    for (path, n), frags in BOOK.items():
        line = _line(path, n)
        for frag in frags:
            if frag not in line:
                errs.append(f"{path.name} 源L{n} 未见「{frag}」——书证锚须重核")


# ============================================================ ② 仲裁层的实参是扶抑，不是格局
def check_params(errs: list[str]) -> None:
    src = _text(ARB)
    if "useful_gods" not in src or "taboo_gods" not in src:
        errs.append("仲裁层没读 useful_gods／taboo_gods——登记的前提断了")
    for kw in ("PATTERN_CB_RULES", "pattern_cheng_bai", '"ji"'):
        if kw in src:
            errs.append(f"仲裁层里出现「{kw}」——若格局层已进场，621 登记须撤销")
    if "扶抑喜用=" not in src:
        errs.append("pattern_desc 文案里没有「扶抑喜用=」——「名为格局实比扶抑」的定位断了")
    # 真源与产物必须同源（改真源才会同步，手改产物会被 [35] 判红）
    if _text(ARB_SRC) != src:
        errs.append("产物 core 与 kernel 真源不一致——请先跑 sync_kernel，再复算本批")


# ============================================================ ③ 佐神在分歧分支不参比
def check_assist(errs: list[str]) -> None:
    src = _text(ARB)
    # 「主神落忌类」分支：从 `if main_role in taboo:` 到 return
    at = src.find("if main_role in taboo:")
    if at < 0:
        errs.append("找不到「主神落忌类」分支——登记前提断了")
        return
    end = src.find("\n    return {", at)
    seg = src[at:end if end > 0 else at + 400]
    if "assist" in seg:
        errs.append("「主神落忌类」分支里出现 assist——若佐神已参比，621 登记须撤销")
    # 「主神一致」分支里必须有佐神检查（对照用）
    ok_at = src.find("if main_role in useful_set:")
    ok_end = src.find("if main_role in taboo:", ok_at)
    if ok_at < 0 or ok_end < 0 or "assist_role" not in src[ok_at:ok_end]:
        errs.append("「主神一致」分支里的佐神检查不见了——两分支的对照前提断了")


# ============================================================ ④ 实证：同一「印」三说法
def check_probe(errs: list[str]) -> None:
    from chart import chart_from_pillars
    from analyze import analyze
    from bazi_factors import _common as CM

    s = analyze(chart_from_pillars(dict(P_CONFLICT)))["strength"]
    concl = analyze(chart_from_pillars(dict(P_CONFLICT)))["conclusion"]
    if s.get("pattern") != "建禄格":
        errs.append(f"实证盘定格＝{s.get('pattern')}（登记建禄格）")
    if "印" not in CM.PATTERN_CB_RULES["建禄格"]["ji"]:
        errs.append("建禄格 ji 里没有「印」——「格局忌印」的前提断了")
    if "印" not in (s.get("useful_gods") or []):
        errs.append("实证盘扶抑喜里没有「印」——「扶抑喜印」的前提断了")
    if "忌神透:印" not in str(s.get("pattern_cheng_bai_basis") or ""):
        errs.append("实证盘 basis 里没有「忌神透:印」——同盘相反的两读数定位断了")
    tpc = concl.get("tiaohou_pattern_conflict") or {}
    if not tpc.get("conflict"):
        errs.append("实证盘不再登记仲裁分歧")
    if "佐神" not in str(tpc.get("tiaohou_perspective") or ""):
        errs.append("tiaohou_perspective 里没有佐神——调候佐神的前提断了")
    # 分歧分支的 detail 里佐神只能出现在描述串里一次（tiaohou_desc），不能有二次比对
    if str(tpc.get("detail") or "").count("佐神") > 1:
        errs.append("分歧分支的 detail 里二次提到佐神——若佐神已参比，621 登记须撤销")


# ============================================================ ⑤ 变异自证
def check_mutations(errs: list[str]) -> None:
    # ① 书句被改（只改内存）
    e: list[str] = []
    saved = _text(ZP)
    try:
        _CACHE[str(ZP)] = saved.replace("八字用神，专求月令", "八字用神，专求扶抑", 1)
        check_book(e)
    finally:
        _CACHE[str(ZP)] = saved
    if not e:
        errs.append("变异①未被识别：把「专求月令」改成「专求扶抑」仍判通过")

    # ② 仲裁层偷偷读格局表（只改内存）
    e = []
    saved_arb = _text(ARB)
    try:
        _CACHE[str(ARB)] = saved_arb + "\n# PATTERN_CB_RULES 探针\n"
        check_params(e)
    finally:
        _CACHE[str(ARB)] = saved_arb
    if not e:
        errs.append("变异②未被识别：仲裁层里塞入 PATTERN_CB_RULES 仍判通过")

    # ③ 实证盘换成非建禄盘（应脱离前提）
    e = []
    saved_p = dict(P_CONFLICT)
    try:
        P_CONFLICT["month"] = "戊辰"
        check_probe(e)
    finally:
        P_CONFLICT.clear()
        P_CONFLICT.update(saved_p)
    if not e:
        errs.append("变异③未被识别：把实证盘月支换成辰（偏财格）仍判「建禄忌印」")


def main() -> int:
    errs: list[str] = []
    for fn in (check_book, check_params, check_assist, check_probe, check_mutations):
        fn(errs)
    return _report(errs)


if __name__ == "__main__":
    raise SystemExit(main())
