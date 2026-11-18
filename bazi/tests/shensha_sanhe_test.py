# -*- coding: utf-8 -*-
"""三合局神煞 + 羊刃之冲 ↔ 《命理探原》《三命通会》逐格对账（八字科，582 批立）。

把 580 批做的三合系神煞（咸池/驿马/华盖）再补全——**从三合局取落点的三煞**
（将星/亡神/劫煞）与**羊刃之冲（飞刃）**，与 580 批的华盖（三合墓位）、
581 批的干系神煞（禄神/文昌/羊刃/金舆）共同覆盖内核 `shensha.py` 的起法表：

  · 劫煞 `JIE_SHA`：《命理探原》L831/835「申子辰见巳…亥卯未见申」＋《三命通会》L615「水绝在巳…」
  · 亡神 `WANG_SHEN`：《命理探原》L839/843「申子辰见亥…亥卯未见寅」＋《三命通会》L615「水…以亥为亡神」
  · 将星 `JIANG_XING`：《三命通会》L455「将星者…故以三合中位谓之将星」（= 三合中位，由 `SAN_HE_GROUPS` 派生）
  · 飞刃 `FEI_REN`：《命理探原》L861「羊刃 对宫曰飞刃」（= 羊刃地支六冲，由 `YANG_REN`＋`CHONG_PAIRS` 派生）

**口径**：劫煞/亡神在古籍有「三命通会 L615 用『刼/絶/臨』异体、命理探原用正字」的用字差，
本测试以命理探原（正字、四局逐列）为主底本逐字对账，《三命通会》L615 作归一化后交叉印证
（不改内核）。将星/飞刃是**派生表**（中位/六冲），其取值由已逐格验证的 `SAN_HE_GROUPS`
（579 批 jichu_biaodui_test 三合 4/4）与 `YANG_REN`（581 批阳干 5/5）机械推出，本测试把
「派生关系＋定义锚」钉死；改派生源即判红。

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
from yishu_core import symbols as S  # noqa: E402

SRC = BAZI / "data" / "sources"
TANYUAN = SRC / "mingli_tanyuan_dz.dz.txt"
TONGHUI = SRC / "sanming_tonghui_dz.dz.txt"

# 长生地支 → 三合局五行（申子辰水、亥卯未木、寅午戌火、巳酉丑金）
BRANCH_TO_SANHE = S._BRANCH_TO_SANHE
TRIO = "申寅巳亥"          # 三合局长生位（四局首位）
MID = "子午酉丑卯未辰戌"   # 三合局中位/墓位
END = "辰戌丑未"           # 三合局墓位
SHA = "巳亥寅申"           # 劫煞/亡神落点四支


def corpus() -> dict:
    return {p: p.read_text(encoding="utf-8", errors="replace").splitlines()
            for p in (TANYUAN, TONGHUI)}


def ly(C, p, n) -> str:
    L = C[p]
    return L[n - 1] if n <= len(L) else ""


def parse_sanhe_sha(line: str) -> dict[str, str]:
    """从「申子辰见巳…」式四局句解析（长生支→五行，煞支）。"""
    out: dict[str, str] = {}
    for trio, br in re.findall(rf"([{TRIO}][{MID}][{END}])见([{SHA}])", line):
        el = BRANCH_TO_SANHE.get(trio[0])
        if el:
            out[el] = br
    return out


def check(C, jie=None, wang=None, jiang=None, fei=None) -> list[str]:
    errs: list[str] = []
    jie = jie if jie is not None else K.JIE_SHA
    wang = wang if wang is not None else K.WANG_SHEN
    jiang = jiang if jiang is not None else K.JIANG_XING
    fei = fei if fei is not None else K.FEI_REN

    # ① 劫煞：命理探原 L831 四局逐字 ＋ 三命通会 L615 交叉印证
    if "申子辰见巳" not in ly(C, TANYUAN, 831):
        errs.append("《命理探原》L831 缺「申子辰见巳」起句（书证锚漂移）")
    got_jie = parse_sanhe_sha(ly(C, TANYUAN, 831))
    if set(got_jie) != set(jie) or len(got_jie) != 4:
        errs.append(f"劫煞解析到 {len(got_jie)} 局（应 4 局）：{got_jie}")
    for el, br in got_jie.items():
        if jie.get(el) != br:
            errs.append(f"劫煞 {el}局：书 {br} ≠ 内核 {jie.get(el)}")
    # 三命通会 L615「水绝在巳…」归一化后交叉印证（刼→劫、絶→绝）
    l615 = ly(C, TONGHUI, 615).replace("刼", "劫").replace("絶", "绝").replace("臨", "临")
    if "水绝在巳申子辰以巳为劫煞" not in l615:
        errs.append("《三命通会》L615 劫煞交叉印证失败（水绝在巳…）")

    # ② 亡神：命理探原 L839 四局逐字 ＋ 三命通会 L615 交叉印证
    if "申子辰见亥" not in ly(C, TANYUAN, 839):
        errs.append("《命理探原》L839 缺「申子辰见亥」起句（书证锚漂移）")
    got_wang = parse_sanhe_sha(ly(C, TANYUAN, 839))
    if set(got_wang) != set(wang) or len(got_wang) != 4:
        errs.append(f"亡神解析到 {len(got_wang)} 局（应 4 局）：{got_wang}")
    for el, br in got_wang.items():
        if wang.get(el) != br:
            errs.append(f"亡神 {el}局：书 {br} ≠ 内核 {wang.get(el)}")
    if "水生木申子辰以亥为亡神" not in l615:
        errs.append("《三命通会》L615 亡神交叉印证失败（水生木申子辰以亥为亡神）")

    # ③ 将星：三合中位（三命通会 L455「三合中位谓之将星」），由 SAN_HE_GROUPS 派生
    if "三合中位谓之将星" not in ly(C, TONGHUI, 455):
        errs.append("《三命通会》L455 缺「三合中位谓之将星」定义锚")
    derived_jiang = {el: grp[1] for el, grp in S.SAN_HE_GROUPS.items()}
    if derived_jiang != dict(jiang):
        errs.append(f"将星＝三合中位 派生不符：派生 {derived_jiang} ≠ 内核 {dict(jiang)}")

    # ④ 飞刃：羊刃之冲（命理探原 L861「羊刃 对宫曰飞刃」），由 YANG_REN＋CHONG_PAIRS 派生
    if "对宫曰飞刃" not in ly(C, TANYUAN, 861):
        errs.append("《命理探原》L861 缺「羊刃 对宫曰飞刃」定义锚")
    chong_of = {}
    for a, b in S.CHONG_PAIRS:
        chong_of[a] = b
        chong_of[b] = a
    derived_fei = {g: chong_of[br] for g, br in K.YANG_REN.items()}
    if derived_fei != dict(fei):
        errs.append(f"飞刃＝羊刃六冲 派生不符：派生 {derived_fei} ≠ 内核 {dict(fei)}")
    return errs


def main() -> int:
    C = corpus()
    # 负例自证 1：改劫煞 L831 一句（申子辰见巳→申子辰见午）
    bad1 = {k: list(v) for k, v in C.items()}
    bad1[TANYUAN][831 - 1] = bad1[TANYUAN][831 - 1].replace("申子辰见巳", "申子辰见午", 1)
    e1 = check(bad1)
    # 负例自证 2：改内核 JIE_SHA 一格
    e2 = check(C, jie=dict(K.JIE_SHA, 水="午"))
    # 负例自证 3：改亡神 L839 一句（申子辰见亥→申子辰见子）
    bad3 = {k: list(v) for k, v in C.items()}
    bad3[TANYUAN][839 - 1] = bad3[TANYUAN][839 - 1].replace("申子辰见亥", "申子辰见子", 1)
    e3 = check(bad3)
    # 负例自证 4：改内核 WANG_SHEN 一格
    e4 = check(C, wang=dict(K.WANG_SHEN, 水="子"))
    # 负例自证 5：改内核 JIANG_XING 一格（破坏派生关系）
    e5 = check(C, jiang=dict(K.JIANG_XING, 水="卯"))
    # 负例自证 6：改内核 FEI_REN 一格（破坏派生关系）
    e6 = check(C, fei=dict(K.FEI_REN, 甲="卯"))
    # 负例自证 7：删三命通会 L455 将星定义锚
    bad7 = {k: list(v) for k, v in C.items()}
    bad7[TONGHUI][455 - 1] = bad7[TONGHUI][455 - 1].replace("三合中位谓之将星", "三合中位星", 1)
    e7 = check(bad7)
    # 负例自证 8：删命理探原 L861 飞刃定义锚
    bad8 = {k: list(v) for k, v in C.items()}
    bad8[TANYUAN][861 - 1] = bad8[TANYUAN][861 - 1].replace("对宫曰飞刃", "对宫飞刃", 1)
    e8 = check(bad8)
    if not (e1 and e2 and e3 and e4 and e5 and e6 and e7 and e8):
        print("× 负例自证失效：劫煞/亡神改底本句或内核一格、将星/飞刃破坏派生、删定义锚 竟有未判红者")
        return 1

    errs = check(C)
    if errs:
        for e in errs:
            print("× " + e)
        print(f"shensha_sanhe_test: {len(errs)} 项不合")
        return 1
    print("√ 三合局神煞逐格对账：劫煞 4/4、亡神 4/4、将星 4/4（三合中位派生）、飞刃 4/4"
          "（羊刃六冲派生）；命理探原正字＋三命通会 L615 异体归一交叉印证；将星/飞刃派生关系与定义锚已钉死"
          "（负例自证 8 类均判红；只安星不批吉凶，不改内核）")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
