# -*- coding: utf-8 -*-
"""月刃格忌神出处收口 ＋ 缺失型败条件缺口实证 ＋ 伤官格引注层位更正（八字科；611 批立）。

**承接 609／610 批**

609 批把引擎十格的 `ji` 逐条对到《子平真诠评注》源L140「何谓败？」——
**九格 ⊆ 该格败因，只有月刃格对不上**：书说刃格败于「阳刃无官煞」，
引擎却另列「忌 食伤、财」，L140 该分句里没有这两神。当时**不臆断**，登记为待查。

610 批把这一条称作「唯一硬欠账」，并把伤官格的引注问题称作「第三本不相干的话、
报告里给读者看的那句书证」。前半句对（引句确实撑不住「救应＝印」），
**后半句两处不实**：① 该键 `shang_jin_shui_yao_jian_guan` 在 `scripts/` **零消费**
（604 批已登记零消费），不进任何报告正文；② 那句并非「不相干」——它讲的是
「金水伤官要见官」，**落在 `ji` 层**（伤官见官的例外），610 把它当救应证据读是**层位误置**。

**611 批的两个结论（本文件守的就是这个状态）**

    ① 月刃格那两神**有出处**，但在**同一部书的另一章**——《子平真诠评注·论阳刃》：
         财   ：源L574「更若阳刃用财，格所不喜」
         食伤 ：源L564「故反喜财印，忌制伏也」＋ 源L576「但不喜伤食合官耳」
       且两神在书里都是**条件性**忌，不是常忌：
         源L570「官煞制刃带伤食而贵者」（可带伤食，靠印护或裁损）
         源L578「伤食亦不为忌」（煞太重时）
       ⇒ 出处债收口；「引擎把条件性忌抹成常忌」属**口径登记**，本批不改判据。
    ② 源L140「阳刃无官煞，刃格败也」是**缺失型败条件**（败在「没有」，不是「犯了」），
       而引擎判定树只认「忌神透」（存在型）——无官杀且无忌神时走到 `cheng_wu_ji` 判「成格」，
       与书**相反**。本批**只实证、不改**：改它会动读数，而 tune／holdout 对齐分已
       100.0 饱和（无可映案例），须另立批并先补覆盖。

对应文档：`bazi/references/bazi_yangren_ji_source.md`（611 批）、
`bazi/references/bazi_pattern_ji_layer.md` §四②／§十、`bazi/references/bazi_pattern_jiu_layer.md` §四③。
零行为变更：本批只读底本与引擎表，不改任何数据、判据、表值与读数。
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
ZP = SRC / "ziping_zhenquan_pingzhu_dz.dz.txt"     # 《子平真诠评注》dz
YH = SRC / "yuanhai_ziping_dz.dz.txt"             # 《渊海子平》dz
SM = SRC / "sanming_tonghui_dz.dz.txt"            # 《三命通会》dz
SCRIPTS = BAZI / "scripts"

L_PEI = 140        # 何谓败？（609 批：九格 ⊆、月刃格不在本段）
L_YANGREN = 564    # 论阳刃章：刃宜伏制…故反喜财印，忌制伏也
L_YR_SHISHANG = 570  # 官煞制刃带伤食而贵者（食伤可用，条件是印护／裁损）
L_YR_CAI = 574     # 更若阳刃用财，格所不喜
L_YR_HEGUAN = 576  # 但不喜伤食合官耳
L_YR_BUJI = 578    # 伤食亦不为忌
L_YH_SHIJUE = 179  # 《诗诀》火土伤官宜伤尽…（五句）
L_SM_SHANGGUAN = 1744  # 通会伤官正文：伤官用印宜去财用财宜去印 ＋ 同诀

# 论阳刃章逐字（章内两处「忌」的来源）
YR_QUOTES = (
    (L_YANGREN, "刃宜伏制，官煞皆宜，财印相随，尤为贵显"),
    (L_YANGREN, "故反喜财印，忌制伏也"),
    (L_YR_CAI, "更若阳刃用财，格所不喜"),
    (L_YR_HEGUAN, "但不喜伤食合官耳"),
)
# 条件性的反证（书另说「可带」「不为忌」）
YR_CONDITIONAL = (
    (L_YR_SHISHANG, "官煞制刃带伤食而贵者"),
    (L_YR_BUJI, "伤食亦不为忌"),
)
PEI_YANGREN = "阳刃无官煞，刃格败也"

# 《渊海子平》诗诀五句（同一首诀在通会 1744 也有，异文两处）
SHIJUE_YH = ("火土伤官宜伤尽；金水伤官要见官；木火见官官有旺；"
             "土金官去返成官；惟有水木伤官格，财官两见始为欢")
SHIJUE_SM = ("伤官火土宜伤尽金水伤官要见官木火见官官要旺土金官去反成官"
             "惟有水木伤官格财官两见始为欢")
SHIJUE_HEAD = "火土伤官宜伤尽；金水伤官要见官"   # verdicts.json 值内只取前两句
SM_JIU_QUOTE = "伤官用印宜去财用财宜去印"

# 月刃格实证盘：丙日午月（午＝丙之帝旺），透干只 比劫／印，无官杀、无食伤、无财
PROBE = {"year": "丙午", "month": "甲午", "day": "丙寅", "hour": "甲午"}

_LINES: dict[str, list[str]] = {}


def lines_of(path: Path) -> list[str]:
    key = str(path)
    if key not in _LINES:
        _LINES[key] = path.read_text(encoding="utf-8").splitlines()
    return _LINES[key]


def line_at(path: Path, n: int) -> str:
    return lines_of(path)[n - 1]


OK_MSG = ("√ 月刃格忌神出处收口：论阳刃章四句逐字在位（财＝L574「格所不喜」、"
          "食伤＝L564「忌制伏」／L576「不喜伤食合官」），两句条件性反证（L570／L578）在场；"
          "源L140 刃格分句仍无这两神；缺失型败条件缺口已实证（无官杀 → 引擎「成格」vs 书「败」）；"
          "779 后其实证盘同判真从·从旺、用神按顺其势给印／比劫（旧「用神列官杀」断言撤销）；"
          "伤官格引注归位——该键零消费、诗诀五句两书同现、属 ji 层分五行细则而非救应证据")


def _report(errs: list[str]) -> int:
    if errs:
        print("× 月刃格忌神出处／引注层位核对未过：")
        for e in errs:
            print("   -", e)
        return 1
    print(OK_MSG)
    return 0


# ============================================================ ① 论阳刃章逐字
def check_yangren_quotes(errs: list[str]) -> None:
    for n, q in YR_QUOTES:
        if q not in line_at(ZP, n):
            errs.append(f"源L{n} 未见「{q}」——论阳刃章的出处断了")
    for n, q in YR_CONDITIONAL:
        if q not in line_at(ZP, n):
            errs.append(f"源L{n} 未见「{q}」——「两神是条件性忌」的前提断了")
    if "阳刃者，劫我正财之神" not in line_at(ZP, L_YANGREN):
        errs.append(f"源L{L_YANGREN} 不是论阳刃章首段——行号漂移或底本被换")


# ============================================================ ② 引擎 ji 与出处同源
def check_ji_matches_source(errs: list[str]) -> None:
    ji = set((CM.PATTERN_CB_RULES.get("月刃格") or {}).get("ji") or ())
    if ji != {"食伤", "财"}:
        errs.append(f"月刃格引擎 ji＝{sorted(ji)}，与 611 批登记（食伤、财）不符——登记须重核")
    # 财 与 食伤 各有出处；若把其中一神删掉，另一神的出处断言就成了空转
    if "财" not in ji:
        errs.append("月刃格 ji 里没有「财」——源L574「格所不喜」的对应项没了")
    if "食伤" not in ji:
        errs.append("月刃格 ji 里没有「食伤」——源L564／L576 的对应项没了")
    # 609 批的原始断言仍成立：这两神**不在**源L140 的刃格分句里
    pei = [c for c in line_at(ZP, L_PEI).split("；") if "刃格败也" in c]
    if len(pei) != 1:
        errs.append(f"源L{L_PEI} 拆不出唯一的刃格分句（实得 {len(pei)}）")
    elif pei[0].strip() != PEI_YANGREN and PEI_YANGREN not in pei[0]:
        errs.append(f"源L{L_PEI} 刃格分句不再是「{PEI_YANGREN}」")
    for word in ("食伤", "财"):
        if word in (pei[0] if pei else ""):
            errs.append(f"源L{L_PEI} 刃格分句里出现了「{word}」——611 的「出处不在本段」判断须改写")


# ============================================================ ③ 条件被抹平（登记不改）
def check_conditional_gap(errs: list[str]) -> None:
    for n, q in YR_CONDITIONAL:
        if q not in line_at(ZP, n):
            errs.append(f"源L{n}「{q}」不在——条件性的证据断了")
    # 书：财「格所不喜」但有转法（源L574 同句下半）；引擎：财一律列忌
    if "然财根深而用伤食，以转刃生财" not in line_at(ZP, L_YR_CAI):
        errs.append(f"源L{L_YR_CAI} 缺「然财根深而用伤食，以转刃生财」——财的例外半句不在")
    rule = CM.PATTERN_CB_RULES.get("月刃格") or {}
    if not set(rule.get("ji") or ()):
        errs.append("月刃格 ji 为空——「引擎写成常忌」的前提没了")
    # 引擎判定树里确实没有「条件项」字段（食伤／财不带任何限定）
    for god in rule.get("ji") or ():
        if not isinstance(god, str):
            errs.append(f"月刃格 ji 出现非字符串项 {god!r}——判据结构变了，登记须重核")


# ============================================================ ④ 缺失型败条件缺口实证
def check_absence_gap(errs: list[str]) -> None:
    """源L140「阳刃无官煞，刃格败也」是缺失型败条件；引擎只认「忌神透」（存在型）。"""
    from chart import chart_from_pillars
    from analyze import analyze

    out = analyze(chart_from_pillars(dict(PROBE)))
    concl = out["conclusion"]
    st = out["strength"]
    if concl.get("pattern") != "月刃格":
        errs.append(f"实证盘定格＝{concl.get('pattern')!r}，不是月刃格——实证前提断了")
    roles = {CM._role(g["god"]) for g in CM._god_detail(chart_from_pillars(dict(PROBE)))}
    hits = {r for r in roles if r in ("官杀", "食伤", "财")}
    if hits:
        errs.append(f"实证盘透干里出现了 {sorted(hits)}——选盘不满足「无官杀、无食伤、无财」")
    if concl.get("pattern_cheng_bai") != "成格":
        errs.append("缺口已被补上（引擎不再判成格）——**请同步改写 611 的登记与本断言**")
    # 缺口成立时，报告里给的字样必须是「忌神未犯，格成」那条概述改写
    if "忌神未犯，格成" not in str(concl.get("pattern_cheng_bai_basis") or ""):
        errs.append("成格不是走 `cheng_wu_ji` 分支——缺口定位须重核")
    # 779 批（BC007）后，该盘同时被判「真从·从旺」，用神按「顺其势」给印／比劫；
    # 620 批登记的「用神仍列官杀」层间冲突已解，旧断言撤销。BC001 余留的是缺失型败条件。
    if not (st.get("from_type") == "真从" and st.get("from_kind") == "从旺"):
        errs.append("实证盘的从格层不再是「真从·从旺」——779 后的用神对齐前提断了")
    if st.get("useful_gods") != ["印", "比劫"]:
        errs.append(f"实证盘用神＝{st.get('useful_gods')}，未按从旺「顺其势」给印／比劫")


# ============================================================ ⑤ 伤官格引注层位
def check_shangguan_layer(errs: list[str]) -> None:
    # a) 零消费：scripts/ 全树不出现该键
    hits: list[str] = []
    for py in SCRIPTS.rglob("*.py"):
        if "shang_jin_shui_yao_jian_guan" in py.read_text(encoding="utf-8"):
            hits.append(str(py.relative_to(BAZI)))
    if hits:
        errs.append(f"该键已被消费（{hits}）——610 的「报告里给读者看」与 611 的「零消费」都须重核")
    # b) 值仍是诗诀前两句、且不含「印」
    v = str((CM._MING_VERDICTS.get("格局成败引文") or {}).get("shang_jin_shui_yao_jian_guan") or "")
    if "渊海子平" not in v or SHIJUE_HEAD not in v:
        errs.append(f"引注值不再是《渊海子平》诗诀前两句 → {v[:40]}")
    if "印" in v:
        errs.append("引注值里出现「印」——「引句撑不住救应＝印」的登记须改写")
    # c) 诗诀是五句，值内只取前两句（后三句不在值里）
    for tail in ("木火见官官有旺", "土金官去返成官", "财官两见始为欢"):
        if tail in v:
            errs.append(f"引注值含诗诀第三句以后的内容（{tail}）——只取前两句的登记须重核")
    # d) 五句在渊海与通会各现一次（异文两处照录）
    if SHIJUE_YH not in line_at(YH, L_YH_SHIJUE):
        errs.append(f"源L{L_YH_SHIJUE} 不是诗诀五句原文（渊海侧）")
    if SHIJUE_SM not in line_at(SM, L_SM_SHANGGUAN):
        errs.append(f"源L{L_SM_SHANGGUAN} 未见同诀（通会侧）")
    # e) 救应＝印 的真书证在通会，且目前**不进** verdicts.json（只在测试常量里）
    if SM_JIU_QUOTE not in line_at(SM, L_SM_SHANGGUAN):
        errs.append(f"源L{L_SM_SHANGGUAN} 未见「{SM_JIU_QUOTE}」——救应＝印 的书证断了")
    # f) 判据仍是「官杀」一律忌，而诗诀分五行给官（金水见官、木火官旺）⇒ 口径差属实
    ji = set((CM.PATTERN_CB_RULES.get("伤官格") or {}).get("ji") or ())
    if ji != {"官杀"}:
        errs.append(f"伤官格 ji＝{sorted(ji)}，与 611 登记的「一律官杀」不符")
    if "金水伤官要见官" not in SHIJUE_YH:
        errs.append("诗诀里没有「金水伤官要见官」——分五行细则的前提断了")


# ============================================================ ⑥ 变异自证
def check_mutations(errs: list[str]) -> None:
    e: list[str] = []
    saved = lines_of(ZP)
    try:
        bad = list(saved)
        bad[L_YR_CAI - 1] = bad[L_YR_CAI - 1].replace("格所不喜", "格所甚喜")
        _LINES[str(ZP)] = bad
        check_yangren_quotes(e)
    finally:
        _LINES[str(ZP)] = saved
    if not e:
        errs.append("变异①未被识别：改底本「格所不喜」仍判通过")

    e = []
    saved_rule = dict(CM.PATTERN_CB_RULES)
    try:
        CM.PATTERN_CB_RULES["月刃格"] = {"cheng": ("官杀",), "ji": ("财",), "jiu": ("印",)}
        check_ji_matches_source(e)
    finally:
        CM.PATTERN_CB_RULES.clear()
        CM.PATTERN_CB_RULES.update(saved_rule)
    if not e:
        errs.append("变异②未被识别：抽掉月刃格忌里的「食伤」仍判通过")

    e = []
    saved_probe = dict(PROBE)
    try:
        # 时柱改 壬午（壬＝七杀透）⇒ 成条件满足，缺口不再成立
        PROBE["hour"] = "壬午"
        check_absence_gap(e)
    finally:
        PROBE.clear()
        PROBE.update(saved_probe)
    if not e:
        errs.append("变异③未被识别：给实证盘补上官杀仍报「缺口存在」")

    e = []
    saved_v = dict(CM._MING_VERDICTS["格局成败引文"])
    try:
        CM._MING_VERDICTS["格局成败引文"]["shang_jin_shui_yao_jian_guan"] = (
            "《三命通会》源L1744「伤官用印宜去财用财宜去财」")
        check_shangguan_layer(e)
    finally:
        CM._MING_VERDICTS["格局成败引文"].clear()
        CM._MING_VERDICTS["格局成败引文"].update(saved_v)
    if not e:
        errs.append("变异④未被识别：把引注改成通会句仍判通过")


def main() -> int:
    errs: list[str] = []
    checks = (
        ("① 论阳刃章逐字", check_yangren_quotes),
        ("② 引擎 ji 与出处同源", check_ji_matches_source),
        ("③ 条件被抹平", check_conditional_gap),
        ("④ 缺失型败条件缺口", check_absence_gap),
        ("⑤ 伤官格引注层位", check_shangguan_layer),
        ("⑥ 变异自证", check_mutations),
    )
    for name, fn in checks:
        before = len(errs)
        fn(errs)
        if len(errs) > before and "-v" in sys.argv:
            print(f"  [{name}] 红 {len(errs) - before} 条")
    return _report(errs)


if __name__ == "__main__":
    raise SystemExit(main())
