# -*- coding: utf-8 -*-
"""救应层的条件项与可达性普查：三种手段只做了一种，七格救应恒不可达（八字科；615 批立）。

**三层里最后一块**

614 查成层（源L136：十二处附加条件，引擎只查「透没透」），609／611／613 查忌层（源L140）。
610 已核过「哪些格 ⊆ 源L146 的救法」，但只对了**格与救法的对应**，没问两件更硬的事：

  ① **书给了三种救应手段，引擎只做了一种**。源L146 里救应有三条路——
     · 透神：官逢伤而**透印以解之**、财逢劫而**透食以化之**、印逢财而**劫财以解之**…
     · 合去：杂煞而**合煞以清之**、逢煞而食神制煞而**存财而合煞**、**合财而存印**
     · 会合解冲：**刑冲而会合以解之**
     引擎的 `jiu` 值全是十神类名（＝只认「透神」），另有三处写死的「合」特判
     （财格 `he_sha`／印格 `he_cai`／建禄 `he_shang`）；**「会合解冲」整条路在 `congrge.py` 里 0 命中**。

  ② **通用救应路径对七格恒不可达**。判定是 cheng-first：成条件一命中就 return。
     而 `jiu` 项几乎都被 `cheng` 覆盖 ⇒ 救应神一透，先走的永远是「成格」：
     正官格（jiu 印 ⊆ cheng 财印）、偏官格（食伤印 ⊆ 食伤印）、食神格（财 ⊆ 财）、
     伤官格（印 ⊆ 财印）、财格两格（食伤正官 ⊆ 食伤正官）、建禄格（财食伤 ⊆ 官杀财食伤）
     ——**七格**。真能走到 `jiu_cheng` 那一行的只有印格两格（比劫不在 cheng）与月刃格（印不在 cheng）。
     财格两格与建禄格靠**写死的特判**拿到救应，不靠 `jiu` 表。

  ③ 走到的那一处，仍然只看「救应神在不在」——不看救得住不住。
     实证盘 丙子／甲午／丙寅／己丑（丙日·午月＝月刃，透己食伤、甲印，无比劫以外的杂神）
     → 引擎「**救应成格**」，basis「忌神透:食伤；救应透:印」。
     而书这一条的前提是「阳刃**用官煞**带伤食，而重印以护之」——此盘无官煞，
     源L140 另有「阳刃无官煞，刃格败也」 ⇒ 书判**败**。救应成立的条件（前提格、护得住）
     在引擎里没有位置。

**781 批已解路径死结**：判定改为「忌神透且救应透 → 先判救应成格」，
不再让裸十神成条件抢先命中；书明言的两条特判（煞刃破格、伤官带煞透印成格）
与 770 批伤官比劫合煞仍先判。规则表的 `jiu ⊆ cheng` 重叠仍在（表未动），
但通用救应路径已从三格扩到九格；伤官格是书明言成格的例外。

**仍未做**：三种手段里只做透神＋三处写死的合特判，**会合解冲仍 0 路径**；
救应成立的条件（前提格、护得住）仍无位置——那是 613／614 的条件项缺口，
留给 BC003/BC004 的 schema。781 批只解「路径可达」，不改条件判据。

对应文档：`bazi/references/bazi_jiu_condition_source.md`（615 批立，781 批补解结节）。
零行为变更仅指 615 批；781 批为有意行为变更（39 例 成格→救应成格，评分二分类不变）。
"""
from __future__ import annotations

import inspect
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

ZP = BAZI / "data" / "sources" / "ziping_zhenquan_pingzhu_dz.dz.txt"
L_JIU = 146
L_BAI = 140

# 源L146 十格救法（逐字短语 → 格）
JIU_CLAUSES = {
    "官逢伤而透印以解之": "正官格",
    "杂煞而合煞以清之": "正官格",
    "刑冲而会合以解之": "正官格",
    "财逢劫而透食以化之": "正财格",
    "印逢财而劫财以解之": "正印格",
    "食逢枭而就煞以成格": "食神格",
    "煞逢食制，印来护煞": "偏官格",
    "阳刃用官煞带伤食，而重印以护之": "月刃格",
    "建禄月劫用官，遇伤而伤被合": "建禄格",
}

# 三种救应手段（按关键词机械归类；引擎只做第一种）
MEANS = {
    "透神（透某神以解/制/护）": ("透印以解之", "透食以化之", "劫财以解之", "重印以护之",
                            "印来护煞", "就煞以成格", "以制之"),
    "合去（合煞/合财/合伤）": ("合煞以清之", "合煞", "合财而存印", "伤被合", "煞被合"),
    "会合解冲": ("会合以解之",),
}

# 规则表层面 jiu ⊆ cheng 的七格（表未动；781 批以「忌神透先判救应」解路径死结）
TABLE_OVERLAP = ("正官格", "偏官格", "食神格", "伤官格", "正财格", "偏财格", "建禄格")
# 靠写死特判拿到救应的三处（不进 jiu 表的通用路径）
SPECIAL_CASES = ("cai_jiu_sha", "cai_jiu_shi_hua", "yin_jiu_he_cai", "jianlu_jiu_he_shang")
# 781 批后通用救应路径实际可达的九格（模拟判定；财格两格走特判但仍是救应档）
DIRECT_REACHABLE = ("正官格", "偏官格", "食神格", "正财格", "偏财格",
                    "建禄格", "正印格", "偏印格", "月刃格")
# 书明言成格的例外：伤官带煞透印，特判先判，不属通用救应
SPECIAL_CHENG = ("伤官格",)

# 模拟判定用的十神代表（role 由 CM._role 映射）
ROLE_GOD = {
    "官杀": "正官", "印": "正印", "食伤": "食神",
    "财": "正财", "比劫": "劫财",
}
# 每格构造「忌神透 + 救应透」的最小角色组合；避开会抢先返回的合/煞特判
RESCUE_PROBE = {
    "正官格": ("食伤", "印"),
    "偏官格": ("财", "印"),
    "食神格": ("印", "财"),
    "伤官格": ("官杀", "印"),
    "正财格": ("比劫", "食伤"),
    "偏财格": ("比劫", "食伤"),
    "建禄格": ("印", "财"),
    "正印格": ("财", "比劫"),
    "偏印格": ("财", "比劫"),
    "月刃格": ("食伤", "印"),
}

# 实证盘：丙子／甲午／丙寅／己丑（丙日·午月＝月刃；透己食伤＝忌、甲印＝救；无官杀无财）
P_REN = {"year": "丙子", "month": "甲午", "day": "丙寅", "hour": "己丑"}

OK_MSG = ("√ 救应层普查：源L146 三种救应手段（透神／合去／会合解冲）引擎只做透神＋三处写死特判，"
          "会合解冲在 congrge.py 0 命中；781 批解 `jiu ⊆ cheng` 路径死结——忌神透且救应透先判"
          "「救应成格」，通用路径从三格扩到九格，伤官格因书明言「带煞透印成格」保留例外；"
          "走到了仍只看「救应神在不在」——月刃真从实证盘判救应成格；783 只对正格月刃"
          "「无官煞（含藏干）」判败，真从／从强盘跳过")


def _line(n: int) -> str:
    return _read_lines()[n - 1]


_SRC = BAZI / "data" / "sources" / "ziping_zhenquan_pingzhu_dz.dz.txt"
_MOD = BAZI / "scripts" / "bazi_factors" / "congrge.py"
_CACHE: dict[str, str] = {}


def _read_text(path: Path) -> str:
    """带内存覆盖的读取——变异自证只改内存，绝不落盘（底本与源码一个字都不碰）。"""
    key = str(path)
    if key in _CACHE:
        return _CACHE[key]
    txt = path.read_text(encoding="utf-8")
    _CACHE[key] = txt
    return txt


def _read_lines() -> list[str]:
    return _read_text(_SRC).splitlines()


def _report(errs: list[str]) -> int:
    if errs:
        print("× 救应层核对未过：")
        for e in errs:
            print("   -", e)
        return 1
    print(OK_MSG)
    return 0


# ============================================================ ① 源L146 三类手段逐字
def check_l146(errs: list[str]) -> None:
    line = _line(L_JIU)
    for frag in JIU_CLAUSES:
        if frag not in line:
            errs.append(f"源L{L_JIU} 未见救法「{frag}」——十格救法清单须重核")
    if "是谓之救应也" not in line:
        errs.append(f"源L{L_JIU} 没有收句「是谓之救应也」——取行有误")
    for means, kws in MEANS.items():
        if not any(k in line for k in kws):
            errs.append(f"源L{L_JIU} 里没找到「{means}」的关键词——三手段分类须重核")


# ============================================================ ② 引擎只做透神，会合解冲零路径
def check_engine_means(errs: list[str]) -> None:
    src = inspect.getsource(CG.judge_pattern_cheng_bai)
    full = _read_text(_MOD)
    if "会合" in full:
        errs.append("congrge.py 出现「会合」——引擎已做会合解冲，615 登记须撤销")
    for item in CM.PATTERN_CB_RULES["正官格"]["jiu"]:
        if item not in ("财", "印", "食伤", "官杀", "比劫", "正官", "七杀", "食神", "伤官",
                        "比肩", "劫财"):
            errs.append(f"jiu 出现非十神项 {item!r}——「只认透神」的前提断了")
    for key in SPECIAL_CASES:
        if f'_CB["{key}"]' not in full:
            errs.append(f"写死的救应特判 {key} 不见了——三处特判的登记须重核")
    if "pillar_relations" in src:
        errs.append("判定函数读了 pillar_relations——「解得住不住」若已被判定，登记须撤销")
    # 781 批：路径顺序——忌+救先判，裸成条件后判（读模块文本，便于变异自证）
    mod = _read_text(_MOD)
    i_pre = mod.find("if ji_hit and jiu_hit:")
    i_cheng = mod.find('if cheng_hit:\n        return _cb("成格", _CB["cheng_structure"])')
    if i_pre < 0:
        errs.append("判定函数里没有「忌神透且救应透」的预判支——781 批解结被回退")
    elif i_cheng >= 0 and i_pre > i_cheng:
        errs.append("救应预判支在成格 return 之后——路径死结复发")


# ============================================================ ③ 七格不可达 / 三格可达
def _rescue_label(pattern: str, roles: tuple[str, str]) -> str:
    """用 mock 十神盘调真实判定函数，返回 pattern_cheng_bai 标签。"""
    gods = [{"god": ROLE_GOD[r], "stem": "甲"} for r in roles]
    saved_gd = CG._god_detail
    saved_yr = CG._has_yang_ren
    try:
        CG._god_detail = lambda chart_json: gods  # noqa: ARG005
        CG._has_yang_ren = lambda chart_json: False  # noqa: ARG005
        res = CG.judge_pattern_cheng_bai(
            pattern, {"pillars": {"day": {"stem": "甲"}}}, strength="")
    finally:
        CG._god_detail = saved_gd
        CG._has_yang_ren = saved_yr
    return str(res.get("pattern_cheng_bai") or "")


def check_reachability(errs: list[str]) -> None:
    overlap = []
    for name, rule in CM.PATTERN_CB_RULES.items():
        if set(rule["jiu"]) <= set(rule["cheng"]):
            overlap.append(name)
    if sorted(overlap) != sorted(TABLE_OVERLAP):
        errs.append(f"jiu ⊆ cheng 的表层重叠＝{sorted(overlap)}，登记的是 {sorted(TABLE_OVERLAP)}")
    reachable = []
    for name in DIRECT_REACHABLE:
        if name not in RESCUE_PROBE:
            errs.append(f"{name} 缺模拟组合——781 登记须补齐")
            continue
        label = _rescue_label(name, RESCUE_PROBE[name])
        if label == "救应成格":
            reachable.append(name)
    if sorted(reachable) != sorted(DIRECT_REACHABLE):
        errs.append(f"通用救应实际可达＝{sorted(reachable)}，登记的是 {sorted(DIRECT_REACHABLE)}")
    for name in SPECIAL_CHENG:
        if name not in RESCUE_PROBE:
            errs.append(f"{name} 缺模拟组合——书明言成格例外须钉住")
            continue
        label = _rescue_label(name, RESCUE_PROBE[name])
        if label != "成格":
            errs.append(f"{name} 的「带煞透印成格」例外不再成立——实际判 {label!r}，615／781 登记须重核")


# ============================================================ ④ 实证：走到了，也没看条件
def check_probe(errs: list[str]) -> None:
    from chart import chart_from_pillars
    from analyze import analyze
    c = chart_from_pillars(dict(P_REN))
    roles = {CM._role(g["god"]) for g in CM._god_detail(c)}
    if roles != {"印", "比劫", "食伤"}:
        errs.append(f"实证盘透干角色＝{sorted(roles)}——须只有印、比劫、食伤")
    concl = analyze(c)["conclusion"]
    if concl.get("pattern") != "月刃格":
        errs.append(f"实证盘定格＝{concl.get('pattern')!r}，不是月刃格")
    if concl.get("pattern_cheng_bai") != "救应成格":
        errs.append("真从实证盘不再判救应成格——783 的「真从跳过缺失型败」被破坏")
    basis = str(concl.get("pattern_cheng_bai_basis") or "")
    for part in ("忌神透:食伤", "救应透:印"):
        if part not in basis:
            errs.append(f"实证盘 basis 里没有「{part}」——救应路径的取证前提断了")
    # 书侧反证：救法要求「用官煞」；源L140 另有「阳刃无官煞，刃格败也」。
    # 本盘年支子藏癸（正官），按 783 的含藏干口径并非「无官煞」，故仍判救应成格；
    # 真正的正格无官煞反例由 yangren_ji_source_test.py 的 庚寅时盘钉住。
    if "阳刃用官煞带伤食，而重印以护之" not in _line(L_JIU):
        errs.append("源L146 的阳刃救法短语不见了")
    if "阳刃无官煞" not in _line(L_BAI):
        errs.append(f"源L{L_BAI} 未见「阳刃无官煞」——书判败的依据须重核")


# ============================================================ ⑤ 案例覆盖
def check_coverage(errs: list[str]) -> None:
    import json
    cls = json.loads((BAZI / "data" / "cases" / "bazi_classical_cases.json")
                     .read_text(encoding="utf-8"))
    with_pat = [c.get("id") for c in (cls.get("cases") or [])
                if "pattern" in (c.get("expected") or {})]
    if with_pat:
        errs.append(f"对齐分开始评 pattern（{with_pat[:3]}…）——「读数不动属预期」须改写")


# ============================================================ ⑥ 变异自证
def check_mutations(errs: list[str]) -> None:
    # ① 源L146 抽掉「刑冲而会合以解之」（只改内存副本）
    e: list[str] = []
    saved_src = _read_text(_SRC)
    try:
        _CACHE[str(_SRC)] = saved_src.replace("刑冲而会合以解之；", "", 1)
        check_l146(e)
    finally:
        _CACHE[str(_SRC)] = saved_src
    if not e:
        errs.append("变异①未被识别：抽掉「刑冲而会合以解之」仍判通过")

    # ② 把正官格的救应集清空 ⇒ 模拟判定不再有救应
    e = []
    saved_rule = dict(CM.PATTERN_CB_RULES)
    try:
        CM.PATTERN_CB_RULES["正官格"] = {"cheng": ("财", "印"), "ji": ("食伤",), "jiu": ()}
        check_reachability(e)
    finally:
        CM.PATTERN_CB_RULES.clear()
        CM.PATTERN_CB_RULES.update(saved_rule)
    if not e:
        errs.append("变异②未被识别：清空正官格救应集仍判可达")

    # ③ 实证盘换成非帝旺月（辰月）⇒ 不再是月刃格
    e = []
    saved_probe = dict(P_REN)
    try:
        P_REN["month"] = "庚辰"
        check_probe(e)
    finally:
        P_REN.clear()
        P_REN.update(saved_probe)
    if not e:
        errs.append("变异③未被识别：把实证盘月柱改成庚辰仍判月刃格救应成格")

    # ④ 假装引擎已做会合解冲（只改源码的内存副本，绝不落盘）
    e = []
    saved_mod = _read_text(_MOD)
    try:
        _CACHE[str(_MOD)] = saved_mod + "\n# 会合以解之\n"
        check_engine_means(e)
    finally:
        _CACHE[str(_MOD)] = saved_mod
    if not e:
        errs.append("变异④未被识别：源码里出现「会合」仍判通过")

    # ⑤ 把「忌+救」预判支关掉（只改源码的内存副本）⇒ 顺序检查须判红
    e = []
    saved_mod = _read_text(_MOD)
    try:
        _CACHE[str(_MOD)] = saved_mod.replace("if ji_hit and jiu_hit:", "if False:", 1)
        check_engine_means(e)
    finally:
        _CACHE[str(_MOD)] = saved_mod
    if not e:
        errs.append("变异⑤未被识别：关掉救应预判支仍判通过")


def main() -> int:
    errs: list[str] = []
    for name, fn in (("① 源L146 三手段", check_l146),
                     ("② 引擎只做透神", check_engine_means),
                     ("③ 七格不可达", check_reachability),
                     ("④ 实证盘", check_probe),
                     ("⑤ 案例覆盖", check_coverage),
                     ("⑥ 变异自证", check_mutations)):
        before = len(errs)
        fn(errs)
        if len(errs) > before and "-v" in sys.argv:
            print(f"  [{name}] 红 {len(errs) - before} 条")
    return _report(errs)


if __name__ == "__main__":
    raise SystemExit(main())
