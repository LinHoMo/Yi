# -*- coding: utf-8 -*-
"""强弱层：八个打分常量、零书证，且其中一个 +2.0 决定档位（八字科；617 批立）。

**为什么查这一层**

614 批把 `strength` 登记成「全书唯一条件量」——成层的十二处条件，引擎只能靠它表达两处。
616 批又发现定格只查本气。那 `strength` 自己是怎么算出来的？答：

    日主得分 = Σ(生扶) − Σ(克泄耗)
    生扶/克泄耗 逐项由**藏干层位权重**给分（本气 1.0／中气 0.5／余气 0.25）
    比劫根气换档（十二长生在 ROOT_HEAVY_STAGES 则 1.0，否则 0.25）
    得令给 ±1.2
    三合局／三会方满三支再加 **+2.0**
    得分 ≥ 1.5 判偏旺、≤ −1.5 判偏弱、其间中和

**这七个数字没有一个是书里的**。书对旺衰是**定性**的三要素（得令、得地、得势，见
`references/bazi_ditian_sui.md` 的读法），且只给一句总纲：

    《滴天髓闡微》源L1614「能知衰旺之真机，其于三命之奥，思过半矣。」

引擎把它做成了**打分**。而打分就意味着：**权重的取值决定档位**。本批的实证就是把这件事摊开——
一个盘在 `JU_BONUS_W = 2.0` 时判「偏旺 2.55」，把这个工程加分归零就变「中和 0.55」，
**档位由一分没有出处的加分决定**。

**口径诚实**：`judge_comparability.md`（569 批）早已登记「引擎强弱与原书强弱**量纲不同**」，
本批不重复发现，而是把它钉成机器断言，并补上「权重敏感性」这条文字登记没有的分辨力。
另外引擎对会局加分自己打了 `provenance: engineering_mapping`——这一点值得记：
**唯一带自标的那一项，恰恰是唯一被承认「不是书里的」那一项**。

对应文档：`bazi/references/bazi_strength_weight.md`（617 批）。
零行为变更：只读常量、源码与现场输出，不改任何数据、判据、表值与读数。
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
from bazi_factors import strength as S  # noqa: E402

DITIAN = BAZI / "data" / "sources" / "ditian_sui_chanwei_dz.dz.txt"
L_ZONG = 1614
COMMON_PY = BAZI / "scripts" / "bazi_factors" / "_common.py"
STRENGTH_PY = BAZI / "scripts" / "bazi_factors" / "strength.py"
COMPARABILITY = BAZI / "references" / "judge_comparability.md"

# 八个（组）常量：名字 → 期望值（逐项断言，改动即红）
WEIGHTS = {
    "LAYER_WEIGHT": {"本气": 1.0, "中气": 0.5, "余气": 0.25},
    "ROOT_HEAVY_W": 1.0,
    "ROOT_LIGHT_W": 0.25,
    "WEAK_THRESHOLD": -1.5,
    "STRONG_THRESHOLD": 1.5,
    "JU_BONUS_W": 2.0,
}
DECREE = (1.2, -1.2)          # 得令加减
FIVE_EXPRESSIONS = (
    "sheng_fu += w",
    "decree = 1.2",
    "ke_xie_hao += 1.2",
    "ju_bonus += JU_BONUS_W",
    "score = round(sheng_fu - ke_xie_hao, 2)",
)

# 实证盘：癸亥／丙辰／甲子／乙丑（甲日·辰月；支上亥子丑三会水 ⇒ 会局加分 +2.0）
P = {"year": "癸亥", "month": "丙辰", "day": "甲子", "hour": "乙丑"}
BASE_SCORE_WITH = 2.55
BASE_SCORE_WITHOUT = 0.55

_OK = ("√ 强弱层盘点：书只有「衰旺之真机」一句总纲，引擎把旺衰做成打分——"
       "藏干层位 1.0/0.5/0.25、根气 1.0/0.25、得令 ±1.2、会局 +2.0、阈值 ±1.5 共六组常量"
       "**全部零书证**（定义行无「源L」无《》，strength.py 打分面（强弱计算段）无「源L」，书证只出现在四个登记型核查的文案里）；"
       "实证：同一盘 JU_BONUS_W=2.0 时偏旺 2.55，归零即中和 0.55——档位由一分没有出处的加分决定；"
       "唯一自标 provenance: engineering_mapping 的正是这项会局加分")

_CACHE: dict[str, str] = {}


def _text(path: Path) -> str:
    key = str(path)
    if key not in _CACHE:
        _CACHE[key] = path.read_text(encoding="utf-8")
    return _CACHE[key]


def _line_of(path: Path, needle: str) -> str:
    for ln in _text(path).splitlines():
        if needle in ln:
            return ln
    return ""


def _src_marks_outside_checks(src: str, mark: str) -> list[tuple[int, str]]:
    """742 批的位置判据：`mark` 只许落在登记型核查（`*_check` 函数体）或带「核查／登记型」的行尾注释里。"""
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


def _report(errs: list[str]) -> int:
    if errs:
        print("× 强弱层盘点未过：")
        for e in errs:
            print("   -", e)
        return 1
    print(_OK)
    return 0


# ============================================================ ① 书只有一句总纲
def check_book(errs: list[str]) -> None:
    line = _text(DITIAN).splitlines()[L_ZONG - 1]
    for frag in ("能知衰旺之真机", "其于三命之奥", "思过半矣"):
        if frag not in line:
            errs.append(f"源L{L_ZONG} 未见「{frag}」——强弱层的书证锚须重核")
    # 书的正文里没有打分：若底本出现这些数字语，说明本批的「零书证」判断崩塌
    for word in ("权重", "打分", "得分"):
        if word in line:
            errs.append(f"源L{L_ZONG} 出现「{word}」——须重判「书只有定性」")


# ============================================================ ② 常量逐项 + 定义行无引注
def check_constants(errs: list[str]) -> None:
    for name, expect in WEIGHTS.items():
        got = getattr(CM, name, None)
        if got != expect:
            errs.append(f"{name}＝{got!r}，登记的是 {expect!r}")
        line = _line_of(COMMON_PY, f"{name} =")
        if not line:
            errs.append(f"_common.py 里找不到「{name} =」的定义行")
        for mark in ("源L", "《", "provenance"):
            if mark in line:
                errs.append(f"{name} 的定义行出现「{mark}」——若已补书证，本批「零书证」须改写")
    # 742 批：范围收窄——「零书证」管的是**强弱打分**这一面，不是 strength.py 全文。
    # 642／643／644／649 批的登记型核查带书证文案（源L150/152/154/157…），出现在它们体内是合法的；
    # 出现在打分代码或裸注释里仍判红（见 references/bazi_strength_citation_audit.md）。
    outside = _src_marks_outside_checks(_text(STRENGTH_PY), "源L")
    for n, snippet in outside:
        errs.append(f"strength.py:{n} 出现「源L」而不在登记型核查里——强弱打分的「零书证」须改写：{snippet}")
    for expr in FIVE_EXPRESSIONS:
        if expr not in _text(STRENGTH_PY):
            errs.append(f"strength.py 里找不到算式「{expr}」——打分链变了，登记须重核")
    if f"decree = {DECREE[0]}" not in _text(STRENGTH_PY):
        errs.append(f"得令加分不是 {DECREE[0]}——登记须重核")


# ============================================================ ③ 引擎自标 engineering_mapping
def check_provenance(errs: list[str]) -> None:
    from chart import chart_from_pillars
    out = S.strength_and_pattern(chart_from_pillars(dict(P)))
    ju = out.get("ju_bonus") or {}
    items = ju.get("items") or []
    if not items:
        errs.append("实证盘没有会局加分项——敏感性实证的前提断了")
    for it in items:
        if it.get("provenance") != "engineering_mapping":
            errs.append(f"会局加分项的 provenance＝{it.get('provenance')!r}，不是 engineering_mapping")
    if ju.get("total") != CM.JU_BONUS_W:
        errs.append(f"会局加分合计＝{ju.get('total')!r}，与 JU_BONUS_W 不一致")


# ============================================================ ④ 权重敏感性：档位由 +2.0 决定
def check_sensitivity(errs: list[str]) -> None:
    from chart import chart_from_pillars
    base = S.strength_and_pattern(chart_from_pillars(dict(P)))
    if base.get("strength") != "偏旺" or base.get("strength_score") != BASE_SCORE_WITH:
        errs.append(f"实证盘默认档＝{base.get('strength')}/{base.get('strength_score')}，"
                    f"登记的是 偏旺/{BASE_SCORE_WITH}")
    saved = S.JU_BONUS_W
    try:
        S.JU_BONUS_W = 0.0
        off = S.strength_and_pattern(chart_from_pillars(dict(P)))
    finally:
        S.JU_BONUS_W = saved
    if off.get("strength") != "中和" or off.get("strength_score") != BASE_SCORE_WITHOUT:
        errs.append(f"关掉会局加分后＝{off.get('strength')}/{off.get('strength_score')}，"
                    f"登记的是 中和/{BASE_SCORE_WITHOUT}")
    delta = round(BASE_SCORE_WITH - BASE_SCORE_WITHOUT, 2)
    if delta != CM.JU_BONUS_W:
        errs.append(f"两档分差＝{delta}，与 JU_BONUS_W＝{CM.JU_BONUS_W} 不符")


# ============================================================ ⑤ 既有登记仍在（量纲不同）
def check_comparability(errs: list[str]) -> None:
    if "量纲不同" not in _text(COMPARABILITY):
        errs.append("judge_comparability.md 里「量纲不同」不见了——569 批的登记须补回")


# ============================================================ ⑥ 变异自证
def check_mutations(errs: list[str]) -> None:
    # ① 常量：改 JU_BONUS_W 的值（只改内存）
    e: list[str] = []
    saved = CM.JU_BONUS_W
    try:
        CM.JU_BONUS_W = 1.5
        check_constants(e)
    finally:
        CM.JU_BONUS_W = saved
    if not e:
        errs.append("变异①未被识别：把 JU_BONUS_W 改成 1.5 仍判通过")

    # ② 常量定义行补一个「源L」假引注（只改内存副本）
    e = []
    saved_c = _text(COMMON_PY)
    try:
        _CACHE[str(COMMON_PY)] = saved_c.replace("LAYER_WEIGHT = {", "LAYER_WEIGHT = {  # 源L999", 1)
        check_constants(e)
    finally:
        _CACHE[str(COMMON_PY)] = saved_c
    if not e:
        errs.append("变异②未被识别：给常量定义行塞「源L999」仍判通过")

    # ③ 会局加分的 provenance 被改成书源
    e = []
    saved_ju = S.JU_BONUS_W
    saved_hui = dict(CM.SAN_HUI_GROUPS)
    try:
        # 把三会表里“水”的组合临时改空 ⇒ items 为空 ⇒ 该项判红
        CM.SAN_HUI_GROUPS.clear()
        check_provenance(e)
    finally:
        CM.SAN_HUI_GROUPS.update(saved_hui)
        S.JU_BONUS_W = saved_ju
    if not e:
        errs.append("变异③未被识别：会局加分项消失仍判通过")

    # ④ 判据文件删掉「量纲不同」
    e = []
    saved_cmp = _text(COMPARABILITY)
    try:
        _CACHE[str(COMPARABILITY)] = saved_cmp.replace("量纲不同", "口径一致")
        check_comparability(e)
    finally:
        _CACHE[str(COMPARABILITY)] = saved_cmp
    if not e:
        errs.append("变异④未被识别：删掉「量纲不同」仍判通过")


def main() -> int:
    errs: list[str] = []
    for name, fn in (("① 书一句总纲", check_book),
                     ("② 常量与定义行", check_constants),
                     ("③ 会局自标", check_provenance),
                     ("④ 权重敏感性", check_sensitivity),
                     ("⑤ 既有登记", check_comparability),
                     ("⑥ 变异自证", check_mutations)):
        before = len(errs)
        fn(errs)
        if len(errs) > before and "-v" in sys.argv:
            print(f"  [{name}] 红 {len(errs) - before} 条")
    return _report(errs)


if __name__ == "__main__":
    raise SystemExit(main())
