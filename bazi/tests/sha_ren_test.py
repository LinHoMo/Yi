# -*- coding: utf-8 -*-
"""煞刃格写死特判：书说「印护」与「逢食败」，引擎写死「印＝破格」（八字科；618 批立）。

**这一批查的是 615 批点名的那三处写死特判里最硬的一处**

`congrge.py` 里的三处特判（财格 `he_sha`、印格 `he_cai`、建禄 `he_shang`）都有书句对应，
但还有一处更早、更硬的：

    if pattern == "偏官格" and _has_yang_ren(chart_json) and "印" in roles:
        return 破格   # basis:「煞刃格需要七煞抑刃，则偏印为破格」

它排在**成条件判定之前**，一命中就直接破格，连「成条件透了什么」都不看。

**书里能读到的三处，方向都不是这样**

    《子平真诠评注》源L146「阳刃用官煞带伤食，而重印以护之」      → 印 = 护（救应）
    《子平真诠评注》源L564「阳刃用之，则赖以制刃，不怕伤身，故反喜财印，忌制伏也」 → 印 = 喜
    《子平真诠评注》源L187「煞刃逢食，格之败也」                  → 煞刃的败因是「食」，不是「印」

⇒ 书对「煞刃 + 印」的明文是**喜／护**；「煞刃 + 食」才是败（且可合官留煞转成）。
引擎把败因从「食」换成了「印」，且不给救应留路——**方向相反**，不是缺条件。

**那这条判据的书证在哪？**

唯一支持案例是 ZP031（丙子／戊戌／壬子／庚子），`note` 写着「2026-09-30u 煞刃格规则落地后回归入库」。
它的 `source_quote` 是 70 字（「…月令七煞，地支阳刃，煞刃格成也。是干透庚，偏印化煞…则偏印为破格…」），
**在底本里归一化后不是连续子串**——与底本最长连续重合仅 **6 字**；该例在
`data/rules/case_quote_exempt.json` 的 12 条豁免里（理由：dz 本未含该夹注段或为跨段摘录，全库 0 连续命中）。
豁免是**已披露**的（门 [41] 逐条报数），不是隐藏：本批不指控，只把三件事连起来——
**判据方向与本书明文相反 ＋ 支持它的唯一案例引文回指不到底本 ＋ 那个盘在书里根本没被这样论过。**

**本批不修**：改特判＝改判据（ZP031 会从破格翻成成格，holdout 读数动），属口径变更，
须先定「印化煞 vs 印护」的分界（书给的是「带伤食才用印护」这一条），且 613／614／615／616／617
五批登记的条件项／手段／定格缺口一并牵动。本批只登记、只实证、只写成反向断言（修好即红）。

对应文档：`bazi/references/bazi_sha_ren_source.md`（618 批）。
零行为变更：只读底本、源码、案例与豁免册，不改任何数据、判据、表值与读数。
"""
from __future__ import annotations

import json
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

ZP = BAZI / "data" / "sources" / "ziping_zhenquan_pingzhu_dz.dz.txt"
CLASSIC = BAZI / "data" / "cases" / "bazi_classical_cases.json"
EXEMPT = BAZI / "data" / "rules" / "case_quote_exempt.json"

# 三处书证（行号 → 必含短语）
BOOK = {
    146: ("阳刃用官煞带伤食，而重印以护之",),
    564: ("赖以制刃，不怕伤身，故反喜财印，忌制伏也",),
    187: ("煞刃逢食，格之败也",),
}

# 实证盘：壬子／戊申／甲子／丁卯（壬日·申月＝偏官格，子＝阳刃在支，透庚? 无；透壬印、戊财、丁伤官）
P_DAI = {"year": "壬子", "month": "戊申", "day": "甲子", "hour": "丁卯"}
# 对照盘：同结构但无伤食（无「带伤食」情形）
P_YIN = {"year": "壬子", "month": "戊申", "day": "丙寅", "hour": "己丑"}

ZP031 = "ZP031"
ZP031_PILLARS = {"year": "丙子", "month": "戊戌", "day": "壬子", "hour": "庚子"}

_OK = ("√ 煞刃特判核对：书三处明文（源L146 印护／源L564 反喜财印／源L187 煞刃逢食而败）与引擎写死的"
       "「偏官＋刃＋印 ⇒ 破格」方向相反；实证盘（壬子／戊申／甲子／丁卯，带伤食）判破格而书说重印以护之；"
       "唯一支持案例 ZP031 在豁免册在册、引文与底本最长连续重合仅 6 字")

_CACHE: dict[str, str] = {}


def _text(path: Path) -> str:
    key = str(path)
    if key not in _CACHE:
        _CACHE[key] = path.read_text(encoding="utf-8")
    return _CACHE[key]


def _line(n: int) -> str:
    return _text(ZP).splitlines()[n - 1]


def _norm(s: str) -> str:
    return re.sub(r"[\s\W_]+", "", s)


def _report(errs: list[str]) -> int:
    if errs:
        print("× 煞刃特判核对未过：")
        for e in errs:
            print("   -", e)
        return 1
    print(_OK)
    return 0


# ============================================================ ① 三处书证逐字
def check_book(errs: list[str]) -> None:
    for n, frags in BOOK.items():
        line = _line(n)
        for frag in frags:
            if frag not in line:
                errs.append(f"源L{n} 未见「{frag}」——方向对照的书证锚须重核")
    # 书侧反证：这些行里没有「印＝破」的说法
    for n in BOOK:
        if "偏印为破格" in _line(n):
            errs.append(f"源L{n} 出现「偏印为破格」——若书确有此说，本批「方向相反」须撤销")


# ============================================================ ② 特判源码与位置
def check_code(errs: list[str]) -> None:
    src = _text(BAZI / "scripts" / "bazi_factors" / "congrge.py")
    at = src.find('pattern == "偏官格" and _has_yang_ren(chart_json) and "印" in roles')
    if at < 0:
        errs.append("煞刃特判（偏官格＋阳刃＋印 ⇒ 破格）不见了——若已按书改，**请同步改写 618 登记**")
    judge = src.find('if cheng_hit:\n        return _cb("成格"')
    if at >= 0 and judge >= 0 and at > judge:
        errs.append("煞刃特判排到了成条件判定之后——「一命中就破格、不看成条件」的前提断了")
    # 败因里没有「食」：书说煞刃逢食而败，引擎的败因是印（只看特判那一行）
    seg = src[at:src.find("\n", at)] if at >= 0 else ""
    for word in ("食伤", "食神", "伤官"):
        if word in seg:
            errs.append(f"特判条件里出现「{word}」——若已按书改成「逢食」，登记须重核")


# ============================================================ ③ 实证：带伤食仍破格
def check_probe(errs: list[str]) -> None:
    from chart import chart_from_pillars
    from analyze import analyze
    c = chart_from_pillars(dict(P_DAI))
    roles = {CM._role(g["god"]) for g in CM._god_detail(c)}
    if "食伤" not in roles or "印" not in roles:
        errs.append(f"实证盘角色＝{sorted(roles)}——须同时有食伤与印（书的「带伤食…重印」情形）")
    concl = analyze(c)["conclusion"]
    if concl.get("pattern") != "偏官格":
        errs.append(f"实证盘定格＝{concl.get('pattern')!r}，不是偏官格")
    if concl.get("pattern_cheng_bai") != "破格":
        errs.append("实证盘不再判破格——若已按书改判救应，「方向相反」的登记须撤销")
    basis = str(concl.get("pattern_cheng_bai_basis") or "")
    if "偏印为破格" not in basis and "偏印" not in basis:
        errs.append("实证盘 basis 里没有「偏印…破格」——判词定位断了")


# ============================================================ ④ 唯一支持案例的引文不可回指
def check_case(errs: list[str]) -> None:
    cases = json.loads(_text(CLASSIC))["cases"]
    row = [c for c in cases if c.get("id") == ZP031]
    if not row:
        errs.append(f"{ZP031} 不在案例库里——本批的支撑案例须重核")
        return
    case = row[0]
    if (case.get("expected") or {}).get("pattern_cheng_bai") != "破格":
        errs.append(f"{ZP031} 的 expected 不再是破格——案例侧须重核")
    exempt = json.loads(_text(EXEMPT))
    if ZP031 not in (exempt.get("ids") or []):
        errs.append(f"{ZP031} 不在豁免册 ids 里——「引文不可回指」须按门 [41] 口径重核")
    quote = _norm(case.get("source_quote") or "")
    text = _norm(_text(ZP))
    if quote in text:
        errs.append(f"{ZP031} 引文已能在底本连续命中——豁免过期，须回接（本批登记须改写）")
    best = 0
    for i in range(len(quote)):
        lo = 1
        while i + lo <= len(quote) and quote[i:i + lo] in text:
            lo += 1
        best = max(best, lo - 1)
    if best > 6:
        errs.append(f"{ZP031} 引文与底本最长连续重合＝{best} 字（登记 6 字）——须复算")


# ============================================================ ⑤ 方向对照表（书 vs 引擎）
def check_direction(errs: list[str]) -> None:
    # 书：印 = 喜／护（两处）；败因 = 食（一处）
    if "反喜财印" not in _line(564) or "重印以护之" not in _line(146):
        errs.append("书的「印为喜／护」两处不在——方向对照表缺一条")
    if "煞刃逢食，格之败也" not in _line(187):
        errs.append("书的「煞刃败因是食」不在——方向对照表的反证缺一条")
    # 引擎：偏官格的败因表（ji）里也不是「食伤」而是「财」
    ji = set(CM.PATTERN_CB_RULES["偏官格"]["ji"])
    if ji != {"财"}:
        errs.append(f"偏官格 ji＝{sorted(ji)}，登记的是 {{财}}——书「煞刃逢食而败」的对照须重核")


# ============================================================ ⑥ 变异自证
def check_mutations(errs: list[str]) -> None:
    # ① 书行被改（只改内存）
    e: list[str] = []
    saved = _text(ZP)
    try:
        _CACHE[str(ZP)] = saved.replace("赖以制刃，不怕伤身，故反喜财印，忌制伏也",
                                        "赖以制刃，故忌财印", 1)
        check_book(e)
    finally:
        _CACHE[str(ZP)] = saved
    if not e:
        errs.append("变异①未被识别：把「反喜财印」改成「忌财印」仍判通过")

    # ② 特判被删（只改内存副本）
    e = []
    congrge = _text(BAZI / "scripts" / "bazi_factors" / "congrge.py")
    try:
        _CACHE[str(BAZI / "scripts" / "bazi_factors" / "congrge.py")] = \
            congrge.replace('pattern == "偏官格" and _has_yang_ren(chart_json) and "印" in roles',
                            'pattern == "__probe__"', 1)
        check_code(e)
    finally:
        _CACHE[str(BAZI / "scripts" / "bazi_factors" / "congrge.py")] = congrge
    if not e:
        errs.append("变异②未被识别：删掉煞刃特判仍判通过")

    # ③ 豁免册抽掉 ZP031（只改内存）
    e = []
    saved_ex = _text(EXEMPT)
    try:
        d = json.loads(saved_ex)
        d["ids"] = [i for i in d.get("ids") or [] if i != ZP031]
        _CACHE[str(EXEMPT)] = json.dumps(d, ensure_ascii=False)
        check_case(e)
    finally:
        _CACHE[str(EXEMPT)] = saved_ex
    if not e:
        errs.append("变异③未被识别：豁免册抽掉 ZP031 仍判通过")

    # ④ 实证盘换成无刃的支（去掉阳刃 ⇒ 特判不该触发）
    e = []
    saved_p = dict(P_DAI)
    try:
        P_DAI["hour"] = "丁酉"
        check_probe(e)
    finally:
        P_DAI.clear()
        P_DAI.update(saved_p)
    if not e:
        errs.append("变异④未被识别：把实证盘时支改成酉仍判「带伤食却破格」")


def main() -> int:
    errs: list[str] = []
    for name, fn in (("① 三处书证", check_book),
                     ("② 特判源码", check_code),
                     ("③ 实证盘", check_probe),
                     ("④ 支持案例", check_case),
                     ("⑤ 方向对照", check_direction),
                     ("⑥ 变异自证", check_mutations)):
        before = len(errs)
        fn(errs)
        if len(errs) > before and "-v" in sys.argv:
            print(f"  [{name}] 红 {len(errs) - before} 条")
    return _report(errs)


if __name__ == "__main__":
    raise SystemExit(main())
