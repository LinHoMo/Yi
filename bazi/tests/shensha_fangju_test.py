# -*- coding: utf-8 -*-
"""方局（三会）神煞：孤辰 GU_CHEN + 寡宿 GUA_SU ↔ 《三命通会》《五行精纪》逐格对账（八字科，583 批立）。

把 582 批做的三合局神煞（劫煞/亡神/将星/飞刃）再补全——**从三会方局取落点的两位孤寡**
（孤辰/寡宿），与 580 批的五行/三合系、581 批的干系、582 批的三合局共同覆盖内核
`shensha.py` 的全部神煞起法表：

  · 孤辰 `GU_CHEN`：《三命通会》L693「亥子丑逐方三位进前一辰见寅为孤…其余三方皆依此推」
                        ＋《五行精纪》L3541「逐方三位进前一辰为孤，退后一辰为寡」＋L3545 显式例
  · 寡宿 `GUA_SU`：同一起法「退后一辰为寡」，与孤辰同取三会方局、方向相反

**口径**：命理探原不含孤辰寡宿（全库 grep 未命中），故以《三命通会》L693（含母絶夫墓理论，
四方孤寡由同一规则推出）为**主底本**，《五行精纪》L3541/L3545（最早命理百科，逐字同规则＋显式例）
作**交叉印证**，两书与内核逐字相符，不改内核。

**书间异文，登记而不折衷**：《神峰通考》L2366 口诀「申酉戌人嫌丑未」之「丑」（申酉戌之孤）
与通行「亥」异；但其同书 L1255 寡宿枚举（子丑亥→戌…申酉戌→未）恰与内核一致。
内核申酉戌孤取「亥」（与三命通会、五行精纪、神峰通考 L1255 寡宿一致），属异说并存，
本测试把「申酉戌孤取亥」钉死——按神峰通考 L2366 异文改内核即判红。

**边界**：引擎只安星不批吉凶；本测试只证起法表同源，不证任何断语或预测能力。
负例自证全在内存，真盘零写入。main() 式，由根 `bridge_test.py` 隔离子进程运行。
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

HERE = Path(__file__).resolve().parent
BAZI = HERE.parent
if str(BAZI / "core") not in sys.path:
    sys.path.insert(0, str(BAZI / "core"))

from yishu_core import shensha as K  # noqa: E402

SRC = BAZI / "data" / "sources"
TONGHUI = SRC / "sanming_tonghui_dz.dz.txt"   # 主底本
JINGJI = SRC / "wuxing_jingji_dz.dz.txt"        # 五行精纪 交叉印证
SHENFENG = SRC / "shenfeng_tongkao_dz.dz.txt"   # 异文源

BRANCHES = "子丑寅卯辰巳午未申酉戌亥"          # 地支循环（进前/退后用）


def advance(b: str) -> str:
    """进前一辰（方局末支之后一支）。"""
    return BRANCHES[(BRANCHES.index(b) + 1) % 12]


def retreat(b: str) -> str:
    """退后一辰（方局首支之前一支）。"""
    return BRANCHES[(BRANCHES.index(b) - 1) % 12]


# 三会方局（四仲/四孟/四季 分居四方）
FANGJU_GROUPS = ["亥子丑", "寅卯辰", "巳午未", "申酉戌"]


def derive() -> tuple[dict[str, str], dict[str, str]]:
    """由「进前一辰为孤、退后一辰为寡」逐方局推出 12 支的孤/寡。"""
    gu: dict[str, str] = {}
    gua: dict[str, str] = {}
    for g in FANGJU_GROUPS:
        guv = advance(g[-1])     # 进前一辰为孤
        guav = retreat(g[0])     # 退后一辰为寡
        for b in g:
            gu[b] = guv
            gua[b] = guav
    return gu, gua


EXPECTED_GU, EXPECTED_GUA = derive()


def corpus() -> dict:
    return {p: p.read_text(encoding="utf-8", errors="replace").splitlines()
            for p in (TONGHUI, JINGJI, SHENFENG)}


def ly(C, p, n) -> str:
    L = C[p]
    return L[n - 1] if n <= len(L) else ""


def check(C, gu=None, gua=None) -> list[str]:
    errs: list[str] = []
    gu = gu if gu is not None else K.GU_CHEN
    gua = gua if gua is not None else K.GUA_SU

    # ① 主底本《三命通会》L693 起法：亥子丑 进前一辰见寅为孤 退后一辰见戌为寡
    l693 = ly(C, TONGHUI, 693)
    m = re.search(r"亥子丑逐方三位进前一辰见(.)为孤退后一辰见(.)为寡", l693)
    if not m:
        errs.append("《三命通会》L693 缺「亥子丑…进前一辰见寅为孤退后一辰见戌为寡」起法锚")
    else:
        if m.group(1) != EXPECTED_GU["亥"] or m.group(2) != EXPECTED_GUA["亥"]:
            errs.append(f"L693 亥子丑 孤={m.group(1)}/寡={m.group(2)} 与方局规则推出 "
                        f"{EXPECTED_GU['亥']}/{EXPECTED_GUA['亥']} 不符")
    if "其余三方皆依此推" not in l693:
        errs.append("《三命通会》L693 缺「其余三方皆依此推」（申酉戌 等由同一规则推出）")

    # ② 《五行精纪》L3541 规则锚
    if "逐方三位进前一辰为孤" not in ly(C, JINGJI, 3541) or \
       "退后一辰为寡" not in ly(C, JINGJI, 3541):
        errs.append("《五行精纪》L3541 缺「逐方三位进前一辰为孤，退后一辰为寡」规则锚")

    # ③ 《五行精纪》L3545 显式例：寅卯辰→巳孤/丑寡、巳午未→申孤/辰寡
    l3545 = ly(C, JINGJI, 3545)
    m1 = re.search(r"寅卯辰人，(.)为孤辰，(.)为寡宿", l3545)
    if not m1:
        errs.append("《五行精纪》L3545 缺「寅卯辰人…为孤辰…为寡宿」显式例")
    else:
        if m1.group(1) != EXPECTED_GU["寅"] or m1.group(2) != EXPECTED_GUA["寅"]:
            errs.append(f"L3545 寅卯辰 孤={m1.group(1)}/寡={m1.group(2)} 与规则推出 "
                        f"{EXPECTED_GU['寅']}/{EXPECTED_GUA['寅']} 不符")
    m2 = re.search(r"巳午未人，(.)为孤辰，(.)为寡宿", l3545)
    if not m2:
        errs.append("《五行精纪》L3545 缺「巳午未人…为孤辰…为寡宿」显式例")
    else:
        if m2.group(1) != EXPECTED_GU["巳"] or m2.group(2) != EXPECTED_GUA["巳"]:
            errs.append(f"L3545 巳午未 孤={m2.group(1)}/寡={m2.group(2)} 与规则推出 "
                        f"{EXPECTED_GU['巳']}/{EXPECTED_GUA['巳']} 不符")

    # ④ 申酉戌（西方金）：由规则推出（进前=亥、退后=未），与 L693「其余三方皆依此推」一致
    if gu.get("申") != EXPECTED_GU["申"] or gu.get("酉") != EXPECTED_GU["酉"] or \
       gu.get("戌") != EXPECTED_GU["戌"]:
        errs.append(f"申酉戌 孤 应={EXPECTED_GU['申']}（方局进前一辰），内核 "
                    f"{gu.get('申')}/{gu.get('酉')}/{gu.get('戌')}")
    if gua.get("申") != EXPECTED_GUA["申"] or gua.get("酉") != EXPECTED_GUA["酉"] or \
       gua.get("戌") != EXPECTED_GUA["戌"]:
        errs.append(f"申酉戌 寡 应={EXPECTED_GUA['申']}（方局退后一辰），内核 "
                    f"{gua.get('申')}/{gua.get('酉')}/{gua.get('戌')}")

    # ⑤ 逐格对账：全部 12 支 孤辰 / 寡宿
    for b in BRANCHES:
        if gu.get(b) != EXPECTED_GU[b]:
            errs.append(f"孤辰 {b}：内核 {gu.get(b)} ≠ 方局规则 {EXPECTED_GU[b]}")
        if gua.get(b) != EXPECTED_GUA[b]:
            errs.append(f"寡宿 {b}：内核 {gua.get(b)} ≠ 方局规则 {EXPECTED_GUA[b]}")

    # ⑥ 书间异文《神峰通考》L2366 锚可读（申酉戌口诀作丑未，孤=丑 异于通行亥）；
    #    内核不取此异文（申酉戌孤仍取亥），如实登记。
    if "申酉戌人嫌丑未" not in ly(C, SHENFENG, 2366):
        errs.append("《神峰通考》L2366 异文锚漂移（申酉戌人嫌丑未）")
    if gu.get("申") != "亥" or gu.get("酉") != "亥" or gu.get("戌") != "亥":
        errs.append("内核申酉戌孤未取通行「亥」（与三命通会/五行精纪一致），异文未钉死")
    return errs


def main() -> int:
    C = corpus()
    # 负例自证 1：改主底本《三命通会》L693 一句（亥子丑见寅→见卯）
    bad1 = {k: list(v) for k, v in C.items()}
    bad1[TONGHUI][693 - 1] = bad1[TONGHUI][693 - 1].replace("进前一辰见寅为孤", "进前一辰见卯为孤", 1)
    e1 = check(bad1)
    # 负例自证 2：改《五行精纪》L3545 第一例（寅卯辰人巳为孤辰→午）
    bad2 = {k: list(v) for k, v in C.items()}
    bad2[JINGJI][3545 - 1] = bad2[JINGJI][3545 - 1].replace("寅卯辰人，巳为孤辰", "寅卯辰人，午为孤辰", 1)
    e2 = check(bad2)
    # 负例自证 3：改《五行精纪》L3545 第二例（巳午未人申为孤辰→酉）
    bad3 = {k: list(v) for k, v in C.items()}
    bad3[JINGJI][3545 - 1] = bad3[JINGJI][3545 - 1].replace("巳午未人，申为孤辰", "巳午未人，酉为孤辰", 1)
    e3 = check(bad3)
    # 负例自证 4：改内核 GU_CHEN 一格（申→子）
    e4 = check(C, gu=dict(K.GU_CHEN, 申="子"))
    # 负例自证 5：改内核 GUA_SU 一格（申→丑）
    e5 = check(C, gua=dict(K.GUA_SU, 申="丑"))
    # 负例自证 6：删《三命通会》L693 起法锚
    bad6 = {k: list(v) for k, v in C.items()}
    bad6[TONGHUI][693 - 1] = bad6[TONGHUI][693 - 1].replace("进前一辰见寅为孤退后一辰见戌为寡", "进前一辰见寅为孤退后一辰", 1)
    e6 = check(bad6)
    # 负例自证 7：删《五行精纪》L3541 规则锚
    bad7 = {k: list(v) for k, v in C.items()}
    bad7[JINGJI][3541 - 1] = bad7[JINGJI][3541 - 1].replace("逐方三位进前一辰为孤，退后一辰为寡", "逐方三位进退为孤寡", 1)
    e7 = check(bad7)
    # 负例自证 8：按《神峰通考》L2366 异文改内核（申酉戌孤 亥→丑）
    e8 = check(C, gu=dict(K.GU_CHEN, 申="丑", 酉="丑", 戌="丑"))
    if not (e1 and e2 and e3 and e4 and e5 and e6 and e7 and e8):
        print("× 负例自证失效：孤辰/寡宿改底本句或内核一格、删定义锚、按神峰通考异文改 竟有未判红者")
        return 1

    errs = check(C)
    if errs:
        for e in errs:
            print("× " + e)
        print(f"shensha_fangju_test: {len(errs)} 项不合")
        return 1
    print("√ 方局（三会）神煞逐格对账：孤辰 12/12、寡宿 12/12（进前一辰为孤＝方局末支之后一支、"
          "退后一辰为寡＝方局首支之前一支）；《三命通会》L693 起法＋《五行精纪》L3541/L3545 交叉印证；"
          "申酉戌孤取亥（与三命通会/五行精纪/神峰通考 L1255 寡宿一致），神峰通考 L2366 口诀「丑」异文已登记不取"
          "（负例自证 8 类均判红；只安星不批吉凶，不改内核）")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
