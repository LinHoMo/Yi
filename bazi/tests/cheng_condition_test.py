# -*- coding: utf-8 -*-
"""成条件层的「附加条件」普查：源L136 八格成句里带的条件，引擎只认一个「身强弱」（八字科；614 批立／782 补）。

**为什么查这一层**

604／609／613 三批都在**忌**层（源L140）做事：604 核了 15 条引文三态、609 把九格忌神对到败段、
613 发现伤官格那条是三条败因且带「非金水」条件。**成**层（源L136）只在 578 批做过一次
「关键短句逐字 + 规则表结构完整性」的对账，并明确声明「不钉规则表的具体值」——
于是没人问过一句：**书里那些成条件，自己带不带条件？**

本批的回答是：**八格八句几乎没有一句是「只把某个十神透出来就算成」**。

    「官逢财印，**又无刑冲破害**，官格成也」
    「财逢食生而**身强带比**」「财格透印而**位置妥贴，两不相克**」
    「**印轻**逢煞」「**印多**逢财而**财透根轻**」
    「食带煞而**无财**」
    「**身强**七煞逢制」
    「伤官佩印而**伤官旺，印有根**」「伤官旺、**身主弱**而透煞印」「伤官带煞而**无财**」
    「阳刃透官煞而露财印，**不见伤官**」
    「透煞而**遇制伏**」

而 `judge_pattern_cheng_bai` 的成条件判定只有一行：`cheng_hit = [c for c in rule["cheng"] if c in roles]`
——`roles` 是**透干十神的类别集合**。它不看刑冲破害、不看位置、不看根之轻重、
不看「有没有财」、不看「见不见伤官」、不看制伏。**成层唯一的条件量是 `strength`**（且只取「偏弱」一支）。

**本批实证两盘（现场跑，不改数据）**

    ① 正官格·财印双透＋卯酉冲 → 引擎「成格」；书要求「又无刑冲破害」，有冲即不满足
    ② 月刃格·官杀财印伤官齐透 → 引擎「成格」，且 basis 里明写「忌神透:食伤/财」
       ——忌神写着写着，结论仍是成格，因为成条件先判（cheng-first）

**614 为什么不本批修、782 做了什么**

614 时七类条件要落地，得给规则表加「条件项」结构（613 批已登记同一问题），
并要求引擎在判成败时读 `pillar_relations`／藏干根气／位置——都是新增判据；而对齐分已 100.0
饱和、且两集 340 例的 expected **不评 pattern**，读数持平不构成「修对了」的证据（AGENTS §四.7）。
本批只普查、只实证、只写成反向断言（修好即红）。

**782 批（BC003/004 条件位 schema）**：条件另立 `bazi_factors/pattern_conditions.py`，
把上面 12 处成条件全部登记为 `status="registered"`（求值 None，不消费），另加 BC003
「伤官非金水」一条 `active`（只在**忌**层过滤官杀）。783 批再把 BC001 月刃「无官煞」、
BC002 煞刃「印透化煞」两条**败条件**接到 `fail_pattern_records`，总表变为
**17 条＝active 3＋registered 14**。所以本文件的核心断言仍然成立：
- BC004 的 12 处**成条件附加项**仍然全部 registered、一条都没实现；
- 规则表仍是三键裸十神，条件不进三键；
- 有冲仍判成格、月刃齐透仍判成格。
- 783 的两条 active 只允许是「败条件」（`effect=fail_pattern`），不得冒充成条件。

若哪天成层条件被实现，本文件的 ②③④ 必须同批改写，不能只改代码。

对应文档：`bazi/references/bazi_cheng_condition_source.md`（614 立、782 补 schema）。
零行为变更：本批只读底本、规则表与判定函数源码，不改成层任何判据、表值与读数。
"""
from __future__ import annotations

import inspect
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

from bazi_factors import _common as CM  # noqa: E402
from bazi_factors import congrge as CG  # noqa: E402
from bazi_factors import pattern_conditions as PC  # noqa: E402

ZP = BAZI / "data" / "sources" / "ziping_zhenquan_pingzhu_dz.dz.txt"
L_CHENG = 136

# 八格成句（按「；」拆出的 8 个「…格成也」），键＝引擎格名
BOOK_CHENG = {
    "正官格": "如官逢财印，又无刑冲破害，官格成也",
    "正财格": "财生官旺，或财逢食生而身强带比，或财格透印而位置妥贴，两不相克，财格成也",
    "正印格": "印轻逢煞，或官印双全，或身印两旺而用食伤泄气，或印多逢财而财透根轻，印格成也",
    "食神格": "食神生财，或食带煞而无财，弃食就煞而透印，食格成也",
    "偏官格": "身强七煞逢制，煞格成也",
    "伤官格": ("伤官生财，或伤官佩印而伤官旺，印有根，或伤官旺、身主弱而透煞印，"
               "或伤官带煞而无财，伤官格成也"),
    "月刃格": "阳刃透官煞而露财印，不见伤官，阳刃格成也",
    "建禄格": "建禄月劫，透官而逢财印，透财而逢食伤，透煞而遇制伏，建禄月劫之格成也",
}

# 附加条件清单：(条件短语, 类型, 出现于哪几格)
CONDITIONS = (
    ("又无刑冲破害", "刑冲破害", ("正官格",)),
    ("身强带比", "身强弱＋搭配", ("正财格",)),
    ("位置妥贴，两不相克", "位置", ("正财格",)),
    ("印轻", "根气轻重", ("正印格",)),
    ("印多逢财而财透根轻", "根气轻重", ("正印格",)),
    ("食带煞而无财", "有无（无财）", ("食神格",)),
    ("身强七煞逢制", "身强弱＋制伏", ("偏官格",)),
    ("伤官佩印而伤官旺，印有根", "根气轻重", ("伤官格",)),
    ("伤官旺、身主弱而透煞印", "身强弱＋搭配", ("伤官格",)),
    ("伤官带煞而无财", "有无（无财）", ("伤官格",)),
    ("露财印，不见伤官", "有无（不见）", ("月刃格",)),
    ("透煞而遇制伏", "制伏", ("建禄格",)),
)

# 引擎侧可用的条件量（判定函数里出现即算「有」）
ENGINE_LEVERS = ("strength",)

# 实证盘（月干按五虎遁、时干按五鼠遁，四柱自洽）
# ① 正官格：己卯年·癸酉月·甲申日·癸酉时 —— 甲日见酉（辛）＝正官，透己财、癸印，年支卯与酉冲
P_GUAN = {"year": "己卯", "month": "癸酉", "day": "甲申", "hour": "癸酉"}
# ② 月刃格：庚子年·壬午月·丙寅日·己丑时 —— 丙日见午（帝旺）＝月刃，透壬官杀、庚财、己伤官
P_REN = {"year": "庚子", "month": "壬午", "day": "丙寅", "hour": "己丑"}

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


OK_MSG = ("√ 成条件层普查：源L136 八格成句逐字在位，12 处附加条件分 6 类（刑冲破害／身强弱／根气轻重／"
          "位置／有无／制伏）；BC004 的 12 条成条件仍全部 registered，总表 17 条＝active 3＋registered 14；"
          "783 新增的 BC001／BC002 是「败条件」而非「成条件附加项」，由 fail_pattern_records 独立消费；"
          "两盘真跑取证——财印双透＋卯酉冲仍判成格（书要求无刑冲破害）、"
          "月刃齐透且 basis 写明「忌神透:食伤/财」仍判成格（书要求不见伤官）")


def _report(errs: list[str]) -> int:
    if errs:
        print("× 成条件层附加条件核对未过：")
        for e in errs:
            print("   -", e)
        return 1
    print(OK_MSG)
    return 0


# ============================================================ ① 八句逐字 + 12 条件在场
def check_cheng_clauses(errs: list[str]) -> None:
    line = line_at(ZP, L_CHENG)
    for name, quote in BOOK_CHENG.items():
        if quote not in line:
            errs.append(f"源L{L_CHENG} 未见「{name}」的成句——八格成句清单与 614 登记不符")
    for frag, kind, owners in CONDITIONS:
        if frag not in line:
            errs.append(f"源L{L_CHENG} 未见条件「{frag}」（{kind}）——条件清单须重核")
    for owner in owners:
        pass  # 条件出现位置由上一行整体核，不重复断言
    # 反面：书里若真有一句是「只透十神即成」，本批「几乎没有一句无条件」要改写
    if "又无刑冲破害" not in line or "不见伤官" not in line:
        errs.append("源L136 的两处「有无」条件缺席——「带条件」的判断崩塌")


# ============================================================ ② 引擎只有 roles ＋ strength
def check_engine_levers(errs: list[str]) -> None:
    src = inspect.getsource(CG.judge_pattern_cheng_bai)
    if "roles" not in src:
        errs.append("判定函数里没有 roles —— 成条件判定的机制改了，登记须重核")
    for word in ("pillar_relations", "chong", "xing", "hai", "刑冲", "位置", "根轻", "不见"):
        if word in src:
            errs.append(f"判定函数里出现「{word}」——引擎已能读条件项，614 登记须撤销")
    if src.count("strength") < 1:
        errs.append("判定函数里没有 strength ——「唯一成条件量」的登记须重核")
    # 782：条件位只挂在忌层；成层 12 条必须全部 registered、求值 None
    if "filter_ji_hit" not in src:
        errs.append("判定函数里没有 filter_ji_hit —— 782 的忌层条件位没有接线，登记须重核")
    if "fail_pattern_records" not in src:
        errs.append("判定函数里没有 fail_pattern_records —— 783 的败条件没有接线")
    # 782/783 的总表口径：17 条＝active 3＋registered 14；文档与数据不得分家
    if len(PC.CONDITIONS) != 17:
        errs.append(f"条件总表 {len(PC.CONDITIONS)} 条——782/783 登记为 17 条")
    active = [r for r in PC.CONDITIONS if r.get("status") == "active"]
    if len(active) != 3:
        errs.append(f"active 条件 {len(active)} 条——783 后应为 3 条（BC003＋BC001＋BC002）")
    cheng_recs = [r for r in PC.CONDITIONS
                  if r["layer"] == "cheng" and str(r.get("id", "")).startswith("BC004.")]
    if len(cheng_recs) != 12:
        errs.append(f"BC004 成层条件记录 {len(cheng_recs)} 条——614 登记为 12 处")
    for r in cheng_recs:
        if r["status"] != "registered":
            errs.append(f"BC004 成条件 {r['id']} 状态＝{r['status']!r}——782 不该实现成层条件")
        if PC.evaluate(r, {})["ok"] is not None:
            errs.append(f"BC004 成条件 {r['id']} 求值不是 None——registered 被静默当成通过/不通过")
    # 783：成层的 active 记录只能是「败条件」，不得冒充成条件附加项
    for r in PC.CONDITIONS:
        if r["layer"] == "cheng" and r["status"] == "active":
            if r.get("effect") != "fail_pattern":
                errs.append(f"成层 active 条件 {r['id']} 未声明 fail_pattern——会污染成条件")
            if not str(r.get("id", "")).startswith(("BC001.", "BC002.")):
                errs.append(f"成层 active 条件 {r['id']} 不在 783 登记范围——须同批改写")
    # roles 的来源是透干十神类别：任何藏干/支位/关系都不参与
    src_god = inspect.getsource(CM._god_detail)
    for word in ("canggan", "hidden", "branch", "relations"):
        if word in src_god:
            errs.append(f"_god_detail 读了「{word}」——「只看透干」的前提断了")


# ============================================================ ③ 实证①：有冲仍判成格
def check_chong_probe(errs: list[str]) -> None:
    c = _concl(P_GUAN)
    if c.get("pattern") != "正官格":
        errs.append(f"实证①定格＝{c.get('pattern')!r}，不是正官格")
    if _roles(P_GUAN) != {"财", "印"}:
        errs.append(f"实证①透干角色＝{sorted(_roles(P_GUAN))}——须只有财、印")
    if c.get("pattern_cheng_bai") != "成格":
        errs.append("实证①不再判成格——若引擎已读刑冲破害，**请同步改写 614 的登记**")
    if "成条件透:财/印" not in str(c.get("pattern_cheng_bai_basis") or ""):
        errs.append("实证① basis 里没有「成条件透:财/印」——成格理由定位须重核")
    # 冲确实存在：卯酉在支上，且引擎的关系层认得这笔冲（否则「书要求无冲」的对照无意义）
    from chart import chart_from_pillars
    from analyze import analyze
    rels = analyze(chart_from_pillars(dict(P_GUAN))).get("pillar_relations") or []
    kinds = {str(r.get("type") or "") for r in rels if isinstance(r, dict)}
    if "六冲" not in kinds:
        errs.append("实证①的关系层里没有六冲——「有冲但判成格」的对照不成立（选盘须换）")
    if "三刑" not in kinds:
        errs.append("实证①的关系层里没有三刑（酉酉自刑）——「刑冲并见」的对照弱了，须重核选盘")


# ============================================================ ④ 实证②：忌神写着仍是成格
def check_ren_probe(errs: list[str]) -> None:
    c = _concl(P_REN)
    if c.get("pattern") != "月刃格":
        errs.append(f"实证②定格＝{c.get('pattern')!r}，不是月刃格")
    if _roles(P_REN) != {"官杀", "财", "食伤"}:
        errs.append(f"实证②透干角色＝{sorted(_roles(P_REN))}——须是官杀＋财＋食伤")
    if c.get("pattern_cheng_bai") != "成格":
        errs.append("实证②不再判成格——若引擎已读「不见伤官」，**请同步改写 614 的登记**")
    basis = str(c.get("pattern_cheng_bai_basis") or "")
    if "忌神透:食伤/财" not in basis:
        errs.append("实证② basis 里没有「忌神透:食伤/财」——「自相矛盾」的取证前提断了")
    if "成条件透:官杀" not in basis:
        errs.append("实证② basis 里没有「成条件透:官杀」——成条件先判的机制断了")


# ============================================================ ⑤ 规则表结构（无条件项位置）
def check_rule_shape(errs: list[str]) -> None:
    for name, r in CM.PATTERN_CB_RULES.items():
        if set(r) != {"cheng", "ji", "jiu"}:
            errs.append(f"{name} 规则表键＝{sorted(r)}——若长出条件键，614 的普查须改写")
    # 成条件永远是裸十神类名：书里 12 处条件没有任何一处能落在表里
    for name, r in CM.PATTERN_CB_RULES.items():
        for item in r.get("cheng") or ():
            if not re.fullmatch(r"[财印食伤官杀比劫正偏七伤食财名]{1,3}", str(item)):
                errs.append(f"{name} cheng 出现非十神项 {item!r}")


# ============================================================ ⑥ 案例覆盖
def check_case_coverage(errs: list[str]) -> None:
    import json
    cls = json.loads((BAZI / "data" / "cases" / "bazi_classical_cases.json")
                     .read_text(encoding="utf-8"))
    with_pat = [c.get("id") for c in (cls.get("cases") or [])
                if "pattern" in (c.get("expected") or {})]
    if with_pat:
        errs.append(f"对齐分开始评 pattern（{with_pat[:3]}…）——「读数不动属预期」须改写")


# ============================================================ ⑦ 变异自证
def check_mutations(errs: list[str]) -> None:
    # ① 底本：抽掉「又无刑冲破害」
    e: list[str] = []
    saved = lines_of(ZP)
    try:
        bad = list(saved)
        bad[L_CHENG - 1] = bad[L_CHENG - 1].replace("又无刑冲破害", "")
        _LINES[str(ZP)] = bad
        check_cheng_clauses(e)
    finally:
        _LINES[str(ZP)] = saved
    if not e:
        errs.append("变异①未被识别：抽掉「又无刑冲破害」仍判通过")

    # ② 给正官格补一个能读条件的维度（改动只走内存）
    e = []
    saved_attr = CG.judge_pattern_cheng_bai
    try:
        def fake(pattern, chart_json, tentative_from=False, strength=""):
            return {"pattern_cheng_bai": "成格", "basis": "pillar_relations 已读"}
        CG.judge_pattern_cheng_bai = fake
        check_engine_levers(e)
    finally:
        CG.judge_pattern_cheng_bai = saved_attr
    if not e:
        errs.append("变异②未被识别：判定函数能读 pillar_relations 仍判通过")

    # ③ 实证①补一个不冲的支（亥）⇒ 若断言真盯「有冲但成格」，选盘前提就塌
    e = []
    saved_probe = dict(P_GUAN)
    try:
        P_GUAN["year"] = "己亥"
        check_chong_probe(e)
    finally:
        P_GUAN.clear()
        P_GUAN.update(saved_probe)
    if not e:
        errs.append("变异③未被识别：把年支改成亥（无冲）仍报「有冲但判成格」")

    # ④ 规则表：给 cheng 塞一个条件词
    e = []
    saved_rule = dict(CM.PATTERN_CB_RULES)
    try:
        CM.PATTERN_CB_RULES["正官格"] = {"cheng": ("财", "印", "无刑冲"),
                                         "ji": ("食伤",), "jiu": ("印",)}
        check_rule_shape(e)
    finally:
        CM.PATTERN_CB_RULES.clear()
        CM.PATTERN_CB_RULES.update(saved_rule)
    if not e:
        errs.append("变异④未被识别：给 cheng 塞「无刑冲」仍判通过")


def main() -> int:
    errs: list[str] = []
    checks = (
        ("① 八句逐字与条件清单", check_cheng_clauses),
        ("② 成层仍只有 roles＋strength", check_engine_levers),
        ("③ 实证①有冲仍成格", check_chong_probe),
        ("④ 实证②忌神写着仍成格", check_ren_probe),
        ("⑤ 规则表无条件项位置", check_rule_shape),
        ("⑥ 案例覆盖", check_case_coverage),
        ("⑦ 变异自证", check_mutations),
    )
    for name, fn in checks:
        before = len(errs)
        fn(errs)
        if len(errs) > before and "-v" in sys.argv:
            print(f"  [{name}] 红 {len(errs) - before} 条")
    return _report(errs)


if __name__ == "__main__":
    raise SystemExit(main())
