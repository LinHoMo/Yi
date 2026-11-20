# -*- coding: utf-8 -*-
"""月刃格忌神出处收口 ＋ 缺失型败条件（783 已接）＋ 伤官格引注层位（611 批立）。

**承接 609／610／611 批**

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
    ② 源L140「阳刃无官煞，刃格败也」是**缺失型败条件**（败在「没有」，不是「犯了」）。
       611 批只实证、不改；**783 批已接**：`BC001.YR.CHENG.GUANSHA_REQUIRED` 为
       `active`，判官在「正格月刃」上求值（官杀连藏干一起看）；真从／从强盘跳过，
       因为从格不按正格成败论（779 已把 ZC006／ZC007／QL004 判真从）。
       正格实证盘 丙午／甲午／丙寅／庚寅：783 前「救应成格」，783 后「破格」；
       真从盘 丙午／甲午／丙寅／甲午 仍「成格」（本条不适用）。
       两条条件性忌（食伤、财）只登记 `registered`：书里的「煞轻重」「合官」「财根深」
       尚无谓词族可算，未实现不得静默当通过。

对应文档：`bazi/references/bazi_yangren_ji_source.md`（611 批立／783 改）、
`bazi/references/bazi_pattern_ji_layer.md` §四②／§十、`bazi/references/bazi_pattern_jiu_layer.md` §四③。
783 行为变更：正格月刃无官杀（含藏干）→破格；真从／从强盘跳过。359 例标签 0 翻转、
金标双指纹未漂移（三例无官杀者皆真从，读数不动属预期）。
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
from bazi_factors import pattern_conditions as PC  # noqa: E402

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
# 正格月刃、无官杀（透＋藏都无）：丙日午月，时透庚（偏财），甲印在月；非从格
ZHENG_PROBE = {"year": "丙午", "month": "甲午", "day": "丙寅", "hour": "庚寅"}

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
          "源L140 刃格分句仍无这两神；缺失型败条件 783 已接（正格无官煞含藏干→破格，"
          "真从／从强跳过；正格实证盘 庚寅时破格、真从盘仍成格）；两条条件性忌只登记未消费；"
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


# ============================================================ ③ 条件被抹平（783 登记未消费）
def check_conditional_gap(errs: list[str]) -> None:
    for n, q in YR_CONDITIONAL:
        if q not in line_at(ZP, n):
            errs.append(f"源L{n}「{q}」不在——条件性的证据断了")
    # 书：财「格所不喜」但有转法（源L574 同句下半）；引擎：财仍列忌，条件只登记
    if "然财根深而用伤食，以转刃生财" not in line_at(ZP, L_YR_CAI):
        errs.append(f"源L{L_YR_CAI} 缺「然财根深而用伤食，以转刃生财」——财的例外半句不在")
    rule = CM.PATTERN_CB_RULES.get("月刃格") or {}
    if set(rule.get("ji") or ()) != {"食伤", "财"}:
        errs.append("月刃格 ji 已变——「引擎仍列常忌」的前提没了")
    for item in ("食伤", "财"):
        recs = PC.records_for("月刃格", "ji", item)
        if not recs:
            errs.append(f"月刃格 ji「{item}」没有条件记录——783 的登记断了")
        if any(r.get("status") == "active" for r in recs):
            errs.append(f"月刃格 ji「{item}」已有 active 条件——未实现前不得消费")
        if not any("源L" in str(r.get("source") or "") for r in recs):
            errs.append(f"月刃格 ji「{item}」的条件记录缺源L——书证未入册")


# ============================================================ ④ 缺失型败条件（783 已接）
def check_absence_gap(errs: list[str]) -> None:
    """源L140「阳刃无官煞，刃格败也」：正格月刃→破格；真从跳过。"""
    from chart import chart_from_pillars
    from analyze import analyze

    # 4.1 真从盘：不按正格论败，仍成格（779 从旺用神前提同时守住）
    out = analyze(chart_from_pillars(dict(PROBE)))
    concl = out["conclusion"]
    st = out["strength"]
    if concl.get("pattern") != "月刃格":
        errs.append(f"真从实证盘定格＝{concl.get('pattern')!r}，不是月刃格——前提断了")
    if not (st.get("from_type") == "真从" and st.get("from_kind") == "从旺"):
        errs.append("真从实证盘的从格层不再是「真从·从旺」——779 的用神对齐前提断了")
    if concl.get("pattern_cheng_bai") != "成格":
        errs.append("真从盘被判破格——783 的「真从跳过缺失败」失效")
    if "忌神未犯，格成" not in str(concl.get("pattern_cheng_bai_basis") or ""):
        errs.append("真从盘成格不是走 `cheng_wu_ji` 分支——豁免路径须重核")

    # 4.2 正格盘：无官杀（透＋藏）⇒ 破格，basis 指回源L140
    out2 = analyze(chart_from_pillars(dict(ZHENG_PROBE)))
    c2 = out2["conclusion"]
    s2 = out2["strength"]
    roles = {CM._role(g["god"]) for g in CM._god_detail(chart_from_pillars(dict(ZHENG_PROBE)))}
    if c2.get("pattern") != "月刃格":
        errs.append(f"正格实证盘定格＝{c2.get('pattern')!r}，不是月刃格——实证前提断了")
    if s2.get("from_type") in ("真从", "假从"):
        errs.append(f"正格实证盘从格层＝{s2.get('from_type')!r}——应取非从盘")
    if "官杀" in roles:
        errs.append("正格实证盘透干有官杀——选盘不满足「无官杀透干」")
    if c2.get("pattern_cheng_bai") != "破格":
        errs.append("正格无官杀月刃未判破格——783 的缺失型败条件未接上")
    basis = str(c2.get("pattern_cheng_bai_basis") or "")
    if PEI_YANGREN not in basis:
        errs.append("破格 basis 未逐字引「阳刃无官煞，刃格败也」——书证未落到报告")
    if "败条件:" not in basis:
        errs.append("破格 basis 没写「败条件:」——判官未走条件表")

    # 4.3 藏干也算官杀：SF005 透干无官杀、丑藏辛（七杀），不得被判缺失型败
    sf = analyze(chart_from_pillars({"year": "甲午", "month": "丙寅",
                                     "day": "乙丑", "hour": "癸未"}))
    if sf["conclusion"].get("pattern") != "月刃格":
        errs.append("SF005 不再是月刃格——藏干官杀的实证前提断了")
    if sf["conclusion"].get("pattern_cheng_bai") != "救应成格":
        errs.append(f"SF005 判 {sf['conclusion'].get('pattern_cheng_bai')!r}——"
                    "丑藏辛（七杀）未计入官杀，缺失型条件误触发")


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
    saved_probe = dict(ZHENG_PROBE)
    try:
        # 时柱改 壬午（壬＝七杀透）⇒ 缺失型败条件不再成立
        ZHENG_PROBE["hour"] = "壬午"
        check_absence_gap(e)
    finally:
        ZHENG_PROBE.clear()
        ZHENG_PROBE.update(saved_probe)
    if not e:
        errs.append("变异③未被识别：给正格实证盘补上官杀仍报「缺失即败」")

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
        ("③ 条件性忌只登记", check_conditional_gap),
        ("④ 缺失型败条件（783 已接）", check_absence_gap),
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
