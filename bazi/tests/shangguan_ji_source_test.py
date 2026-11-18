# -*- coding: utf-8 -*-
"""伤官格败因三分句逐条回指 ＋ 「非金水」条件被抹平 ＋ 死常量零消费（八字科；613 批立）。

**承接 609／611 批**

609 批把伤官格 `ji`＝官杀 记为「颗粒度偏宽」（书作「见官」，引擎写「官杀」）。
611 批把 604 批挂的那句《渊海子平》诗诀**归位**：该键零消费、那句属 `ji` 层的分五行细则。
两批都还差一步：源L140 伤官格那一条**不是一句话，是三条败因**，而且第一条自带条件
（「非金水」）。本批把这三条逐条落到底本，并实证「条件」在引擎判定树里根本没有位置。

**613 批的四个结论（本文件守的就是这个状态）**

    ① 源L140 伤官分句＝三条败因：
         伤官非金水而见官 ／ 或生财而带煞 ／ 或佩印而伤轻身旺  → 伤官格败也
       第①条自带条件「非金水」；第②③条是**组合型/状态型**条件，不是单神。
    ② 引擎只有一个 `ji`＝（官杀），**无条件**：规则表每个格只有 cheng／ji／jiu 三个键，
       没有地方写条件项。⇒ 同一标签下，书的两种判法（金水不忌／非金水忌）引擎只给一种。
       实证：金水伤官见官（庚日·子月，透丁丙）→ 破格，而书与诗诀都说「金水伤官要见官」；
       非金水伤官见官（丙日·丑月，透壬癸）→ 破格，书也判败。**引擎对了一半，靠的是无条件。**
    ③ 第②③条在引擎里**不可达**：财／印都是 `cheng`，`judge_pattern_cheng_bai` 成条件优先，
       财或印一透就出「成格」，忌神判定那一支根本不执行 ⇒
         「生财而带煞」被拆成「财＝成」＋「煞＝忌」，煞的败因永远走不到；
         「佩印而伤轻身旺」只剩「印＝成」，「伤轻身旺」无任何维度。
    ④ `SHANGGUAN_CHENG_WITH_GUANSHA = True` 是**死常量**：全树只此一处定义、无人读取。
       名字说「伤官格以官杀为成」，代码里没有任何一支按它行事——正是「配置装作行为」那一类。

**为什么不本批修**：改它要动判定树（加条件维度＝新判据），且 tune／holdout 对齐分已
100.0 饱和；两集里以伤官格为 expected 的案例只有 1 例（乙日巳月，木火伤官见辛），
落在「非金水」一侧 ⇒ 补「非金水」条件**不会**动现有读数（属预期，不是修对了的证据）。
登记待裁，本批只实证并写成反向断言（修好即红）。

对应文档：`bazi/references/bazi_shangguan_ji_source.md`（613 批）、
`bazi/references/bazi_pattern_ji_layer.md` §四①／§十、`bazi/references/bazi_pattern_jiu_layer.md` §四③。
零行为变更：本批只读底本、规则表与案例盘，不改任何数据、判据、表值与读数。
"""
from __future__ import annotations

import json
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

L_PEI = 140            # 何谓败？（伤官格一条＝三条败因）
L_PEI_GUAN = 144       # 成中之败：伤官见官，为格之忌…
L_YH_SHIJUE = 179      # 《诗诀》五句（渊海侧）
L_SM_SHANGGUAN = 1744  # 通会伤官正文＋同诀
L_CHENG = 136          # 何谓成？伤官格成条件（佩印须伤官旺、印有根）

SG_FAULT = "伤官非金水而见官，或生财而带煞，或佩印而伤轻身旺，伤官格败也"
SG_FAULT3 = ("伤官非金水而见官", "或生财而带煞", "或佩印而伤轻身旺")
SG_CHENG = "伤官生财，或伤官佩印而伤官旺，印有根"

SHIJUE_HEAD = "火土伤官宜伤尽；金水伤官要见官"
SHIJUE_TAIL = "木火见官官有旺；土金官去返成官；惟有水木伤官格，财官两见始为欢"
SHIJUE_SM_HEAD = "伤官火土宜伤尽金水伤官要见官"

DEAD_CONST = "SHANGGUAN_CHENG_WITH_GUANSHA"

# ---- 实证盘（四柱结构自洽：月干按五虎遁、时干按五鼠遁） ----------------------
# 金水伤官见官：丁酉年·壬子月·庚申日·丙子时 —— 庚日见子（癸）＝伤官，透丁正官、丙七杀
P_JIN = {"year": "丁酉", "month": "壬子", "day": "庚申", "hour": "丙子"}
# 非金水伤官见官：壬申年·癸丑月·丙戌日·癸巳时 —— 丙日见丑（己）＝伤官，透壬癸官杀
P_FEI = {"year": "壬申", "month": "癸丑", "day": "丙戌", "hour": "癸巳"}
# 生财而带煞：己巳年·己巳月·乙丑日·辛巳时 —— 乙日见巳（丙）＝伤官，透己财、辛杀
P_CAI_SHA = {"year": "己巳", "month": "己巳", "day": "乙丑", "hour": "辛巳"}
# 佩印（无财无官杀）：乙丑年·丙戌月·丁亥日·乙巳时 —— 丁日见戌（戊）＝伤官，透乙印
P_YIN = {"year": "乙丑", "month": "丙戌", "day": "丁亥", "hour": "乙巳"}

_LINES: dict[str, list[str]] = {}


def lines_of(path: Path) -> list[str]:
    key = str(path)
    if key not in _LINES:
        _LINES[key] = path.read_text(encoding="utf-8").splitlines()
    return _LINES[key]


def line_at(path: Path, n: int) -> str:
    return lines_of(path)[n - 1]


def _roles(pillars: dict) -> set[str]:
    from chart import chart_from_pillars
    return {CM._role(g["god"]) for g in CM._god_detail(chart_from_pillars(dict(pillars)))}


def _concl(pillars: dict) -> dict:
    from chart import chart_from_pillars
    from analyze import analyze
    return analyze(chart_from_pillars(dict(pillars)))["conclusion"]


OK_MSG = ("√ 伤官格败因三分句逐字在位（源L140「伤官非金水而见官，或生财而带煞，"
          "或佩印而伤轻身旺」）；引擎 ji＝官杀且规则表无条件项位置；金水／非金水两盘同判破格"
          "（书一忌一不忌）⇒「非金水」条件被抹平；生财带煞／佩印伤轻两条在 cheng-first 顺序下不可达；"
          "死常量 SHANGGUAN_CHENG_WITH_GUANSHA 零消费；唯一伤官格案例落在非金水侧（补条件不动读数属预期）")


def _report(errs: list[str]) -> int:
    if errs:
        print("× 伤官格败因／条件口径核对未过：")
        for e in errs:
            print("   -", e)
        return 1
    print(OK_MSG)
    return 0


# ============================================================ ① 三条败因逐字
def check_fault_clauses(errs: list[str]) -> None:
    if SG_FAULT not in line_at(ZP, L_PEI):
        errs.append(f"源L{L_PEI} 未见伤官格败因全句——613 的三分句前提断了")
    clause = [c for c in line_at(ZP, L_PEI).split("；") if "伤官格败也" in c]
    if len(clause) != 1:
        errs.append(f"源L{L_PEI} 拆不出唯一的伤官格分句（实得 {len(clause)}）")
        return
    body = clause[0].strip()
    for frag in SG_FAULT3:
        if frag not in body:
            errs.append(f"伤官分句里缺「{frag}」——三条败因的清单与 613 登记不符")
    if "非金水" not in body:
        errs.append("伤官分句里没有「非金水」——「第①条自带条件」的判断须改写")
    if SG_CHENG not in line_at(ZP, L_CHENG):
        errs.append(f"源L{L_CHENG} 未见「{SG_CHENG}」——成条件也带条件（伤官旺、印有根）的前提断了")


# ============================================================ ② 条件在规则表里没有位置
def check_rule_has_no_condition(errs: list[str]) -> None:
    rule = CM.PATTERN_CB_RULES.get("伤官格") or {}
    if set(rule) != {"cheng", "ji", "jiu"}:
        errs.append(f"伤官格规则表的键＝{sorted(rule)}——若长出条件键，条件缺失的登记须改写")
    if set(rule.get("ji") or ()) != {"官杀"}:
        errs.append(f"伤官格 ji＝{sorted(rule.get('ji') or ())}，与 613 登记的「一律官杀」不符")
    # 每条值都是裸十神**类**名：出现「金水」「非金水」这类条件词就说明判据变了
    gods = {"官杀", "食伤", "财", "印", "比劫", "正官", "偏官", "七杀",
            "正印", "偏印", "食神", "伤官", "正财", "偏财", "比肩", "劫财"}
    for key in ("cheng", "ji", "jiu"):
        for item in rule.get(key) or ():
            if item not in gods:
                errs.append(f"伤官格 {key} 出现非十神项 {item!r}——规则表被塞了条件项")
    # 十格全表同一形态：没有哪一格能写条件
    for name, r in CM.PATTERN_CB_RULES.items():
        if set(r) != {"cheng", "ji", "jiu"}:
            errs.append(f"{name} 规则表的键＝{sorted(r)}——全表「无条件项」的前提断了")


# ============================================================ ③ 金水／非金水同判（条件盲）
def check_condition_blind(errs: list[str]) -> None:
    c_jin = _concl(P_JIN)
    c_fei = _concl(P_FEI)
    if c_jin.get("pattern") != "伤官格" or c_fei.get("pattern") != "伤官格":
        errs.append(f"两盘定格＝{c_jin.get('pattern')!r}／{c_fei.get('pattern')!r}，不都是伤官格")
    if _roles(P_JIN) != {"官杀", "食伤"}:
        errs.append(f"金水盘透干角色＝{sorted(_roles(P_JIN))}——须只有官杀（食伤来自月令本气）")
    if _roles(P_FEI) != {"官杀"}:
        errs.append(f"非金水盘透干角色＝{sorted(_roles(P_FEI))}——须只有官杀")
    if c_jin.get("pattern_cheng_bai") != "破格":
        errs.append("金水伤官见官不再判破格——若已按「非金水」分条件，**请同步改写 613 的登记**")
    if c_fei.get("pattern_cheng_bai") != "破格":
        errs.append("非金水伤官见官不再判破格——书判败、引擎也判败，这条对照断了")
    # 两盘书判相反、引擎同判 ⇒ 条件被抹平（不是两盘各对一半就算对）
    if c_jin.get("pattern_cheng_bai") == c_fei.get("pattern_cheng_bai"):
        pass  # 预期：同判（缺口成立）
    else:
        errs.append("两盘判法不同——说明引擎已经分了金水，613 的缺口结论须重核")
    if "忌神透:官杀" not in str(c_jin.get("pattern_cheng_bai_basis") or ""):
        errs.append("金水盘的 basis 里没有「忌神透:官杀」——破格理由定位须重核")


# ============================================================ ④ 书内互证（不是两说）
def check_cross_evidence(errs: list[str]) -> None:
    if SHIJUE_HEAD not in line_at(YH, L_YH_SHIJUE):
        errs.append(f"源L{L_YH_SHIJUE} 未见「{SHIJUE_HEAD}」——诗诀侧互证断了")
    if SHIJUE_TAIL not in line_at(YH, L_YH_SHIJUE):
        errs.append(f"源L{L_YH_SHIJUE} 未见诗诀后三句——五句结构登记须重核")
    if SHIJUE_SM_HEAD not in line_at(SM, L_SM_SHANGGUAN):
        errs.append(f"源L{L_SM_SHANGGUAN} 未见同诀（通会侧，无标点、字序与渊海一致）")
    if "伤官见官，为格之忌" not in line_at(ZP, L_PEI_GUAN):
        errs.append(f"源L{L_PEI_GUAN} 未见「伤官见官，为格之忌」——成中之败的旁证断了")


# ============================================================ ⑤ 死常量
def check_dead_const(errs: list[str]) -> None:
    hits: list[str] = []
    for py in SCRIPTS.rglob("*.py"):
        if DEAD_CONST in py.read_text(encoding="utf-8"):
            hits.append(str(py.relative_to(BAZI)))
    if hits != ["scripts\\bazi_factors\\_common.py"] and hits != ["scripts/bazi_factors/_common.py"]:
        errs.append(f"「{DEAD_CONST}」的出现处＝{hits}——若真被读取，死常量的登记须撤销")
    if DEAD_CONST not in (SCRIPTS / "bazi_factors" / "_common.py").read_text(encoding="utf-8"):
        errs.append(f"「{DEAD_CONST}」已不在 _common.py——613 的登记须重核")


# ============================================================ ⑥ 第②③条不可达
def check_unreachable_clauses(errs: list[str]) -> None:
    c = _concl(P_CAI_SHA)
    if c.get("pattern") != "伤官格":
        errs.append(f"生财带煞盘定格＝{c.get('pattern')!r}，不是伤官格")
    if _roles(P_CAI_SHA) != {"财", "官杀"}:
        errs.append(f"生财带煞盘角色＝{sorted(_roles(P_CAI_SHA))}——须只有财＋官杀")
    if c.get("pattern_cheng_bai") != "成格":
        errs.append("生财带煞盘不再判成格——书判败（生财而带煞），此对照应保持"
                    "；若引擎已能判败，**请同步改写 613 的登记**")
    if "成条件透:财" not in str(c.get("pattern_cheng_bai_basis") or ""):
        errs.append("生财带煞盘的 basis 里没有「成条件透:财」——cheng-first 的机制断了")

    cy = _concl(P_YIN)
    if cy.get("pattern") != "伤官格":
        errs.append(f"佩印盘定格＝{cy.get('pattern')!r}，不是伤官格")
    if "印" not in _roles(P_YIN) or {"财", "官杀"} & _roles(P_YIN):
        errs.append(f"佩印盘角色＝{sorted(_roles(P_YIN))}——须有印、无财、无官杀")
    if cy.get("pattern_cheng_bai") != "成格":
        errs.append("佩印盘不再判成格——书判败（佩印而伤轻身旺）须能被表达；"
                    "若已实现，**请同步改写 613 的登记**")
    if "伤轻" in (SCRIPTS / "bazi_factors" / "congrge.py").read_text(encoding="utf-8"):
        errs.append("congrge.py 里出现了「伤轻」——若真加了该维度，613 的登记须改写")


# ============================================================ ⑦ 案例覆盖
def check_case_coverage(errs: list[str]) -> None:
    """对齐分两集不评 pattern；本科以 pattern 作 expected 的只有 regression 那几例。"""
    from chart import chart

    # a) 对齐分 340 例的 expected 里没有 pattern 维度 ⇒ 改判据不动对齐分（属预期）
    cls = json.loads((BAZI / "data" / "cases" / "bazi_classical_cases.json")
                     .read_text(encoding="utf-8"))
    with_pat = [c.get("id") for c in (cls.get("cases") or [])
                if "pattern" in (c.get("expected") or {})]
    if with_pat:
        errs.append(f"对齐分案例开始评 pattern（{with_pat[:3]}…）——「读数不动属预期」的结论须改写")

    # b) regression 里以伤官格为 expected 的用例：613 登记为 1 例，且落在「非金水」一侧
    reg = json.loads((BAZI / "data" / "cases" / "bazi_cases.json")
                     .read_text(encoding="utf-8")).get("regression") or []
    sg = [c for c in reg if ((c.get("expect") or {}).get("pattern") == "伤官格")]
    if len(sg) != 1:
        errs.append(f"regression 里 expect.pattern＝伤官格的用例 {len(sg)} 条——613 的「1 例」登记须重核")
    for c in sg:
        ch = chart(datetime_str=c.get("datetime") or "", gender=c.get("gender") or "男")
        day = ch["pillars"]["day"]["stem"]
        mb = ch["pillars"]["month"]["branch"]
        if day in "庚辛" and mb in "亥子":
            errs.append(f"用例 {c.get('id')} 是金水伤官——补「非金水」条件会动这笔读数，"
                        "613「读数不动属预期」的结论须改写")
        roles = {CM._role(g["god"]) for g in CM._god_detail(ch)}
        if "官杀" not in roles:
            errs.append(f"用例 {c.get('id')} 透干无官杀——它不是「见官」的案例，对照意义須重核")


# ============================================================ ⑧ 变异自证
def check_mutations(errs: list[str]) -> None:
    # ① 改底本：非金水 → 金水
    e: list[str] = []
    saved = lines_of(ZP)
    try:
        bad = list(saved)
        bad[L_PEI - 1] = bad[L_PEI - 1].replace("伤官非金水而见官", "伤官金水而见官")
        _LINES[str(ZP)] = bad
        check_fault_clauses(e)
    finally:
        _LINES[str(ZP)] = saved
    if not e:
        errs.append("变异①未被识别：把「非金水」改成「金水」仍判通过")

    # ② 给 ji 塞一个财
    e = []
    saved_rule = dict(CM.PATTERN_CB_RULES)
    try:
        CM.PATTERN_CB_RULES["伤官格"] = {"cheng": ("财", "印"),
                                         "ji": ("官杀", "财"), "jiu": ("印",)}
        check_rule_has_no_condition(e)
    finally:
        CM.PATTERN_CB_RULES.clear()
        CM.PATTERN_CB_RULES.update(saved_rule)
    if not e:
        errs.append("变异②未被识别：给伤官格 ji 塞「财」仍判通过")

    # ③ 金水盘补印 ⇒ 若引擎真分了条件，破格会变；此处用于证明 ③ 的断言有牙
    e = []
    saved_probe = dict(P_JIN)
    try:
        P_JIN["hour"] = "戊子"   # 戊＝印透 ⇒ 走 cheng，不再破格
        check_condition_blind(e)
    finally:
        P_JIN.clear()
        P_JIN.update(saved_probe)
    if not e:
        errs.append("变异③未被识别：金水盘补印后仍报「破格」对照成立")

    # ④ 抽掉第三条败因
    e = []
    try:
        bad = list(saved)
        bad[L_PEI - 1] = bad[L_PEI - 1].replace("或佩印而伤轻身旺", "")
        _LINES[str(ZP)] = bad
        check_fault_clauses(e)
    finally:
        _LINES[str(ZP)] = saved
    if not e:
        errs.append("变异④未被识别：抽掉「佩印而伤轻身旺」仍判通过")


def main() -> int:
    errs: list[str] = []
    checks = (
        ("① 三条败因逐字", check_fault_clauses),
        ("② 规则表无条件项位置", check_rule_has_no_condition),
        ("③ 金水／非金水同判", check_condition_blind),
        ("④ 书内互证", check_cross_evidence),
        ("⑤ 死常量零消费", check_dead_const),
        ("⑥ 第②③条不可达", check_unreachable_clauses),
        ("⑦ 案例覆盖", check_case_coverage),
        ("⑧ 变异自证", check_mutations),
    )
    for name, fn in checks:
        before = len(errs)
        fn(errs)
        if len(errs) > before and "-v" in sys.argv:
            print(f"  [{name}] 红 {len(errs) - before} 条")
    return _report(errs)


if __name__ == "__main__":
    raise SystemExit(main())
