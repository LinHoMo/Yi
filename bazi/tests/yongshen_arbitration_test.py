# -*- coding: utf-8 -*-
"""调候与分析层喜忌对照，真从儿单列取法，佐神两分支对称参比（621 立，780、870 更新）。

同一份 `conclusion` 里有三套「用神」口径：

| 口径 | 字段 | 书里的位置 |
|---|---|---|
| 格局（月令） | `pattern`／`pattern_cheng_bai`／`ji` 表 | 《子平真诠评注》源L121「八字用神，**专求月令**…」、源L347「八字用神**专凭月令**…月令，本也；外格，末也」 |
| 扶抑 | `useful_gods`／`taboo_gods` | 非「用神」，是取运辅助（620 批：骨架句有据、限缩未实现） |
| 调候 | `tiaohou`（主神／佐神） | 《穷通宝鉴》源L11「所以贵在**折衷**，归於中道」（只给折衷，不给排序） |

621 批登记的缺陷：仲裁字段名叫 `tiaohou_pattern_conflict`（「调候与格局」），实参只有
`useful_gods`／`taboo_gods`（扶抑），格局层自己的 `ji` 表（如建禄格 `ji=("印",)`）从不进场；
且佐神只在「主神一致」分支参比，主神落忌类时不参比。

**780 批（BC006）改判：走「改名实」，不升三方。**

- 函数／标签／字段一律改称「扶抑」：`resolve_tiaohou_vs_fuyi`、`tiaohou_fuyi_conflict`、
  `fuyi_perspective`、`scope="tiaohou_vs_fuyi"`；旧函数名仅留 import 别名。
- 佐神在「主神落忌」分支同步参比：佐神在喜 →「主神分歧·佐神一致」，在忌 →
  「主神与佐神皆分歧」，未匹配 →「主神分歧·佐神未匹配」。
- 格局 `ji` 仍不进本层。格局与扶抑的直接冲突（建禄忌印／扶抑喜印）**不在本层裁决**，
  作为已知边界登记；若要升三方须另批、另定排序。

实证盘 壬午／戊寅／甲申／庚午（建禄格、偏弱 −2.3）：

| 层 | 对「印」的说法 |
|---|---|
| 格局（`ji=("印",)`） | basis 写「**忌神透:印**」 |
| 扶抑（偏弱） | `useful_gods` 写「**喜 印**」 |
| 调候（主丙／佐癸） | 佐神癸＝**印** |
| 仲裁层 | 主神丙（食伤）落扶抑忌、佐神癸（印）落扶抑喜 →「**主神分歧·佐神一致**」 |

对应文档：`bazi/references/bazi_yongshen_arbitration.md`（621 立，780 增补）。
本批改文案与字段名，不改分数；金标须同批 capture。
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
P_CHILD = {"year": "己巳", "month": "己巳", "day": "乙酉", "hour": "丙戌"}

_OK = ("√ 用神三套口径核对：书源L121「八字用神，专求月令」与源L347「月令，本也；外格，末也」逐字在位；"
       "调候分别对照扶抑、从儿喜忌，兼容字段一致，格局 ji 仍不进场；"
       "佐神在「主神一致」与「主神落忌」两分支对称参比；实证盘的「印」在格局是忌、扶抑是喜、调候是佐神，"
       "仲裁标「主神分歧·佐神一致」")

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


# ============================================================ ② 仲裁层的实参是扶抑，且名实已改
def check_params(errs: list[str]) -> None:
    src = _text(ARB)
    if "useful_gods" not in src or "taboo_gods" not in src:
        errs.append("仲裁层没读 useful_gods／taboo_gods——登记的前提断了")
    for kw in ("PATTERN_CB_RULES", "pattern_cheng_bai", '"ji"'):
        if kw in src:
            errs.append(f"仲裁层里出现「{kw}」——若格局层已进场，780 的「只比扶抑」口径须重核")
    if "def resolve_tiaohou_vs_fuyi(" not in src:
        errs.append("仲裁函数未改名为 resolve_tiaohou_vs_fuyi——780 的改名实没落")
    if 'scope": "tiaohou_vs_fuyi"' not in src:
        errs.append("结果里没有 scope=tiaohou_vs_fuyi——名实仍不清")
    if "fuyi_perspective" not in src or "pattern_perspective" in src:
        errs.append("结果字段仍是 pattern_perspective／缺 fuyi_perspective——改名实未完成")
    if 'method = "从儿" if follows_child else "扶抑"' not in src or 'f"{method}口径：' not in src:
        errs.append("取用口径未按真从儿与扶抑分派，须核对显示名称")
    # 真源与产物必须同源（改真源才会同步，手改产物会被 [35] 判红）
    if _text(ARB_SRC) != src:
        errs.append("产物 core 与 kernel 真源不一致——请先跑 sync_kernel，再复算本批")


# ============================================================ ③ 佐神在两分支对称参比
def check_assist(errs: list[str]) -> None:
    src = _text(ARB)
    # 「主神一致」分支：必须检查佐神是否落在喜类
    ok_at = src.find("if main_role in useful_set:")
    neg_at = src.find("if main_role in taboo_set:", ok_at)
    if ok_at < 0 or neg_at < 0:
        errs.append("找不到主神一致／主神落忌两分支——登记前提断了")
        return
    if "assist_role" not in src[ok_at:neg_at]:
        errs.append("「主神一致」分支里的佐神检查不见了——对称参比前提断了")
    # 「主神落忌」分支：780 后必须检查佐神，并给出三种标签
    end = src.find("\n    return {", neg_at)
    seg = src[neg_at:end if end > 0 else neg_at + 800]
    if "assist_role" not in seg:
        errs.append("「主神落忌」分支里没有佐神参比——780 的对称补丁没落")
    for label in ("主神与佐神皆分歧", "主神分歧·佐神一致", "主神分歧·佐神未匹配"):
        if label not in seg:
            errs.append(f"「主神落忌」分支缺标签「{label}」——佐神三分支没写全")


# ============================================================ ④ 实证：同一「印」三说法
def check_probe(errs: list[str]) -> None:
    from chart import chart_from_pillars
    from analyze import analyze
    from bazi_factors import _common as CM

    result = analyze(chart_from_pillars(dict(P_CONFLICT)))
    s = result["strength"]
    concl = result["conclusion"]
    if s.get("pattern") != "建禄格":
        errs.append(f"实证盘定格＝{s.get('pattern')}（登记建禄格）")
    if "印" not in CM.PATTERN_CB_RULES["建禄格"]["ji"]:
        errs.append("建禄格 ji 里没有「印」——「格局忌印」的前提断了")
    if "印" not in (s.get("useful_gods") or []):
        errs.append("实证盘扶抑喜里没有「印」——「扶抑喜印」的前提断了")
    if "忌神透:印" not in str(s.get("pattern_cheng_bai_basis") or ""):
        errs.append("实证盘 basis 里没有「忌神透:印」——同盘相反的两读数定位断了")
    tpc = concl.get("tiaohou_fuyi_conflict") or {}
    if not tpc.get("conflict"):
        errs.append("实证盘不再登记仲裁分歧")
    if tpc.get("scope") != "tiaohou_vs_fuyi":
        errs.append(f"实证盘仲裁 scope＝{tpc.get('scope')!r}，不是 tiaohou_vs_fuyi")
    if tpc.get("label") != "主神分歧·佐神一致":
        errs.append(f"实证盘标签＝{tpc.get('label')!r}，应为「主神分歧·佐神一致」")
    if "佐神" not in str(tpc.get("tiaohou_perspective") or ""):
        errs.append("tiaohou_perspective 里没有佐神——调候佐神的前提断了")
    if not str(tpc.get("fuyi_perspective") or "").startswith("扶抑口径："):
        errs.append("建禄盘取用说明须标明扶抑口径")
    # 分歧分支的 detail 必须二次提到佐神（描述串一次＋参比一次），且写明「佐神一致」
    if str(tpc.get("detail") or "").count("佐神") < 2 or "佐神一致" not in str(tpc.get("detail") or ""):
        errs.append("分歧分支的 detail 未记录佐神参比——780 的对称补丁没落")
    if "pattern_perspective" in tpc:
        errs.append("旧字段 pattern_perspective 仍在——780 改名实未清干净")

    child = analyze(chart_from_pillars(dict(P_CHILD)))
    comparison = child["conclusion"].get("tiaohou_fuyi_conflict") or {}
    if (child["strength"].get("from_type"), child["strength"].get("from_kind")) != ("真从", "从儿"):
        errs.append("从儿盘不再满足真从儿前提")
    if comparison.get("scope") != "tiaohou_vs_fuyi" or not comparison.get("conflict"):
        errs.append("从儿盘须沿用原 scope 并登记分歧")
    if not (comparison.get("fuyi_perspective") or "").startswith("从儿口径："):
        errs.append("从儿盘取用说明须标明从儿口径")
    if comparison.get("label") != "调候与从儿分歧" or "从儿喜用食伤、财" not in comparison.get("detail", ""):
        errs.append("从儿盘的标签与详情须说明调候和从儿喜用的分歧")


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

    # ④ 把三分支标签全部压回一个「分歧」（应被 check_assist 抓到）
    e = []
    saved_arb2 = _text(ARB)
    try:
        _CACHE[str(ARB)] = (saved_arb2.replace("主神与佐神皆分歧", "分歧")
                            .replace("主神分歧·佐神一致", "分歧")
                            .replace("主神分歧·佐神未匹配", "分歧"))
        check_assist(e)
    finally:
        _CACHE[str(ARB)] = saved_arb2
    if not e:
        errs.append("变异④未被识别：佐神三分支标签被压回一个仍判通过")

    # 同步变异真源与副本，排除仅被同源比对拦截的情况。
    for old, new in (('"从儿" if follows_child else "扶抑"', '"扶抑"'), ('{method}口径：', '扶抑口径：')):
        e = []
        try:
            _CACHE[str(ARB_SRC)] = _CACHE[str(ARB)] = saved_arb.replace(old, new)
            check_params(e)
        finally:
            _CACHE[str(ARB_SRC)] = _CACHE[str(ARB)] = saved_arb
        if not any("未按真从儿与扶抑分派" in msg for msg in e):
            errs.append(f"变异未被识别：{old} 固定为扶抑仍判通过")


def main() -> int:
    errs: list[str] = []
    for fn in (check_book, check_params, check_assist, check_probe, check_mutations):
        fn(errs)
    return _report(errs)


if __name__ == "__main__":
    raise SystemExit(main())
