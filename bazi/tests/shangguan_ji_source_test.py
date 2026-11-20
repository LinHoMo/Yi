# -*- coding: utf-8 -*-
"""伤官格败因三分句逐条回指 ＋ 条件位 schema ＋ 「非金水」首条激活（八字科；613 立／782 改）。

**782 批的状态**

613 批立此文件时，伤官格 `ji`＝官杀且**无条件**，金水伤官见官与非金水同判破格。
782 批（BC003/004 条件位 schema）做了两件事：

    ① 新增 `bazi_factors/pattern_conditions.py`：把 614 的 12 处成条件（BC004）
       与 613 的「非金水」（BC003）逐条登记为条件记录，按七族谓词分类；
       除「非金水」外全部 `status="registered"`（求值 None，不改变判据）。
    ② 只激活 `BC003.SG.JI.GUANSHA.NOT_JIN_SHUI`：伤官格见官杀时，若日主五行与
       月支五行**同属金水**，官杀不算忌神（书「伤官非金水而见官」的反面）。
       金水盘由破格改判成格，basis 写「条件豁免:官杀」；非金水盘仍破格。

**仍未做**（本文件继续守）：第②③条「生财而带煞」「佩印而伤轻身旺」没有对应谓词，
仍是 `registered`；`cheng-first` 下财／印一透即出成格，两条败因走不到。
`SHANGGUAN_CHENG_WITH_GUANSHA = True` 仍是死常量，零消费。

对应文档：`bazi/references/bazi_shangguan_ji_source.md`（613 立、782 补）、
`bazi/references/bazi_cheng_condition_source.md`（614 立、782 补 schema）。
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
from bazi_factors import pattern_conditions as PC  # noqa: E402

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
SG_CHENG = "伤官佩印而伤官旺，印有根"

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
          "或佩印而伤轻身旺」）；条件位 schema 13 条（BC004 12 条 registered＋BC003「非金水」1 条 active）；"
          "金水伤官见官判成格且 basis 写条件豁免，非金水仍破格；"
          "「生财带煞／佩印伤轻」两条无谓词仍不可达；死常量 SHANGGUAN_CHENG_WITH_GUANSHA 零消费")


def _report(errs: list[str]) -> int:
    if errs:
        print("× 伤官格败因／条件位核对未过：")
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


# ============================================================ ② 条件位 schema
def check_condition_schema(errs: list[str]) -> None:
    # 本门只守 782 立起的 BC003/BC004 子集；783 新增的 BC001/BC002 记录
    # 由 yangren_ji_source_test.py 与 sha_ren_test.py 各自钉住，不混算总数。
    records = [r for r in PC.CONDITIONS
               if str(r.get("id", "")).startswith(("BC003.", "BC004."))]
    if len(records) != 13:
        errs.append(f"BC003/BC004 条件记录 {len(records)} 条——782 登记为 13 条（BC004 12＋BC003 1）")
    active = [r for r in records if r.get("status") == "active"]
    if len(active) != 1:
        errs.append(f"active 条件 {len(active)} 条——782 只激活「非金水」一条")
    elif active[0].get("id") != "BC003.SG.JI.GUANSHA.NOT_JIN_SHUI":
        errs.append(f"active 条件 id＝{active[0].get('id')!r}，不是「非金水」")
    registered = [r for r in records if r.get("status") == "registered"]
    if len(registered) != 12:
        errs.append(f"registered 条件 {len(registered)} 条——BC004 的 12 处应全部只登记")
    for kind in PC.KINDS:
        if not any(r["kind"] == kind for r in records):
            errs.append(f"谓词族「{kind}」没有任何登记项——七族分类表断了")
    # 书证逐字：每条 quote 必须能在对应源行找到
    for r in records:
        src = r["source"]
        if "源L136" in src:
            line = line_at(ZP, L_CHENG)
        elif "源L140" in src:
            line = line_at(ZP, L_PEI)
        else:
            errs.append(f"条件 {r['id']} 的 source 不在 136/140 两张表内：{src!r}")
            continue
        if r["quote"] not in line:
            errs.append(f"条件 {r['id']} 的引文「{r['quote']}」不在 {src} —— 条件登记与底本不符")
    # 规则表本身仍是三键裸十神：schema 是并列表，不是往三键里塞条件
    rule = CM.PATTERN_CB_RULES.get("伤官格") or {}
    if set(rule) != {"cheng", "ji", "jiu"}:
        errs.append(f"伤官格规则表的键＝{sorted(rule)}——三键裸十神的结构被改了")
    if set(rule.get("ji") or ()) != {"官杀"}:
        errs.append(f"伤官格 ji＝{sorted(rule.get('ji') or ())}，与 613 登记不符")


# ============================================================ ③ 非金水条件生效
def check_condition_blind(errs: list[str]) -> None:
    c_jin = _concl(P_JIN)
    c_fei = _concl(P_FEI)
    if c_jin.get("pattern") != "伤官格" or c_fei.get("pattern") != "伤官格":
        errs.append(f"两盘定格＝{c_jin.get('pattern')!r}／{c_fei.get('pattern')!r}，不都是伤官格")
    if _roles(P_JIN) != {"官杀", "食伤"}:
        errs.append(f"金水盘透干角色＝{sorted(_roles(P_JIN))}——须只有官杀（食伤来自月令本气）")
    if _roles(P_FEI) != {"官杀"}:
        errs.append(f"非金水盘透干角色＝{sorted(_roles(P_FEI))}——须只有官杀")
    if c_jin.get("pattern_cheng_bai") != "成格":
        errs.append("金水伤官见官未判成格——「非金水」条件未生效，782 的激活状态须重核")
    if c_fei.get("pattern_cheng_bai") != "破格":
        errs.append("非金水伤官见官未判破格——书判败、引擎也判败，这条对照断了")
    basis_jin = str(c_jin.get("pattern_cheng_bai_basis") or "")
    if "条件豁免:官杀" not in basis_jin:
        errs.append("金水盘 basis 未写「条件豁免:官杀」——豁免路径不可见")
    if "忌神透:官杀" in basis_jin:
        errs.append("金水盘 basis 仍写「忌神透:官杀」——条件豁免与忌神标签自相矛盾")
    if "忌神透:官杀" not in str(c_fei.get("pattern_cheng_bai_basis") or ""):
        errs.append("非金水盘 basis 未写「忌神透:官杀」——破格理由定位须重核")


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


# ============================================================ ⑥ 第②③条仍无谓词
def check_unreachable_clauses(errs: list[str]) -> None:
    c = _concl(P_CAI_SHA)
    if c.get("pattern") != "伤官格":
        errs.append(f"生财带煞盘定格＝{c.get('pattern')!r}，不是伤官格")
    if _roles(P_CAI_SHA) != {"财", "官杀"}:
        errs.append(f"生财带煞盘角色＝{sorted(_roles(P_CAI_SHA))}——须只有财＋官杀")
    if c.get("pattern_cheng_bai") != "成格":
        errs.append("生财带煞盘不再判成格——书判败（生财而带煞），此对照应保持"
                    "；若引擎已能判败，**请同步改写 613／782 的登记**")
    if "成条件透:财" not in str(c.get("pattern_cheng_bai_basis") or ""):
        errs.append("生财带煞盘的 basis 里没有「成条件透:财」——cheng-first 的机制断了")

    cy = _concl(P_YIN)
    if cy.get("pattern") != "伤官格":
        errs.append(f"佩印盘定格＝{cy.get('pattern')!r}，不是伤官格")
    if "印" not in _roles(P_YIN) or {"财", "官杀"} & _roles(P_YIN):
        errs.append(f"佩印盘角色＝{sorted(_roles(P_YIN))}——须有印、无财、无官杀")
    if cy.get("pattern_cheng_bai") != "成格":
        errs.append("佩印盘不再判成格——书判败（佩印而伤轻身旺）须能被表达；"
                    "若已实现，**请同步改写 613／782 的登记**")
    # 伤官格两条成条件记录仍是 registered，求值必须 None
    for r in PC.records_for("伤官格", "cheng"):
        if r["status"] != "registered":
            errs.append(f"伤官格成条件 {r['id']} 状态＝{r['status']!r}——782 只激活忌层一条")
        if PC.evaluate(r, {})["ok"] is not None:
            errs.append(f"{r['id']} 求值不是 None——registered 条件被静默当成通过/不通过")


# ============================================================ ⑦ 案例覆盖
def check_case_coverage(errs: list[str]) -> None:
    """对齐分两集不评 pattern；本科以 pattern 作 expected 的只有 regression 那几例。"""
    from chart import chart

    cls = json.loads((BAZI / "data" / "cases" / "bazi_classical_cases.json")
                     .read_text(encoding="utf-8"))
    with_pat = [c.get("id") for c in (cls.get("cases") or [])
                if "pattern" in (c.get("expected") or {})]
    if with_pat:
        errs.append(f"对齐分案例开始评 pattern（{with_pat[:3]}…）——「读数不动属预期」的结论须改写")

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
            errs.append(f"用例 {c.get('id')} 是金水伤官——782 激活条件会动这笔读数，"
                        "「读数不动属预期」的结论须改写")
        roles = {CM._role(g["god"]) for g in CM._god_detail(ch)}
        if "官杀" not in roles:
            errs.append(f"用例 {c.get('id')} 透干无官杀——它不是「见官」的案例，对照意义须重核")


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

    # ② 把 active 条件改成排除「水木」⇒ 金水盘不再豁免，③ 必须红
    e = []
    saved_rec = PC.CONDITIONS
    try:
        recs = [dict(r) for r in saved_rec]
        recs[12]["value"] = ("水", "木")
        PC.CONDITIONS = tuple(recs)
        check_condition_blind(e)
    finally:
        PC.CONDITIONS = saved_rec
    if not e:
        errs.append("变异②未被识别：把条件值改成水木后金水盘仍判成格")

    # ③ 撤掉 active ⇒ 金水盘回破格
    e = []
    try:
        recs = [dict(r) for r in saved_rec]
        recs[12]["status"] = "registered"
        PC.CONDITIONS = tuple(recs)
        check_condition_blind(e)
    finally:
        PC.CONDITIONS = saved_rec
    if not e:
        errs.append("变异③未被识别：撤销 active 后金水盘仍判成格")

    # ④ 给 ji 塞一个财
    e = []
    saved_rule = dict(CM.PATTERN_CB_RULES)
    try:
        CM.PATTERN_CB_RULES["伤官格"] = {"cheng": ("财", "印"),
                                         "ji": ("官杀", "财"), "jiu": ("印",)}
        check_condition_schema(e)
    finally:
        CM.PATTERN_CB_RULES.clear()
        CM.PATTERN_CB_RULES.update(saved_rule)
    if not e:
        errs.append("变异④未被识别：给伤官格 ji 塞「财」仍判通过")

    # ⑤ 抽掉第三条败因
    e = []
    try:
        bad = list(saved)
        bad[L_PEI - 1] = bad[L_PEI - 1].replace("或佩印而伤轻身旺", "")
        _LINES[str(ZP)] = bad
        check_fault_clauses(e)
    finally:
        _LINES[str(ZP)] = saved
    if not e:
        errs.append("变异⑤未被识别：抽掉「佩印而伤轻身旺」仍判通过")


def main() -> int:
    errs: list[str] = []
    checks = (
        ("① 三条败因逐字", check_fault_clauses),
        ("② 条件位 schema", check_condition_schema),
        ("③ 非金水条件生效", check_condition_blind),
        ("④ 书内互证", check_cross_evidence),
        ("⑤ 死常量零消费", check_dead_const),
        ("⑥ 第②③条仍无谓词", check_unreachable_clauses),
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
    sys.exit(main())
