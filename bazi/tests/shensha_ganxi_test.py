# -*- coding: utf-8 -*-
"""干系神煞四表 ↔ 《命理探原》《三命通会》逐格对账（八字科，581 批立）。

把 `rule_registry.json#ming.shensha` 的逐格回验再往下补一层——**干系神煞**
（以日干取、与五行/三合无关的四种起法），与 580 批做的五行/三合系
（天乙/咸池/驿马/华盖）互补：

  · 《命理探原》L811 十日禄位表 → `LU_SHEN` 10 干
  · 《命理探原》L743 文昌古歌 ＋ L747 食神临官推导 → `WEN_CHANG` 10 干
  · 《命理探原》L863 引《渊海子平》阳干羊刃 ＋ 《三命通会》L869 否定阴干禄前一位
    → `YANG_REN`（阳干帝旺；阴干不取＝宁缺勿造，异说见下）
  · 《命理探原》L781 金舆古歌 ＋ L785 禄前二辰推导 → `JIN_YU` 10 干

**书间异说，登记而不折衷（羊刃阴干）**：羊刃阴干在古籍有三派——
  ① 禄前一位（渊海子平 L863：乙辰／丁己未／辛戌／癸丑）；
  ② 阴干亦取帝旺、与阳干同逻辑（千里命稿 L1325：乙寅／丁己巳／辛申／癸亥）；
  ③ 不取（三命通会 L869 斥「禄前一位」为「不足为训」）。
内核 `YANG_REN` 仅取阳干帝旺（甲卯／丙戊午／庚酉／壬子），阴干不取——
与三书**阳干完全一致**、与三命通会「阴干不足为训」立场相容，属异说并存。
本测试把「阳干值＋阴干不取＋三命通会 L869 否定锚」钉死；改派即判红。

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
TANYUAN = SRC / "mingli_tanyuan_dz.dz.txt"
TONGHUI = SRC / "sanming_tonghui_dz.dz.txt"

GAN = "甲乙丙丁戊己庚辛壬癸"
# 古歌里的生肖/代号 → 地支（逐字对照书证，零手抄）
ZODIAC = {"牛": "丑", "羊": "未", "鼠": "子", "猴": "申", "猪": "亥",
          "鸡": "酉", "兔": "卯", "蛇": "巳", "虎": "寅", "马": "午",
          "龙": "辰", "犬": "戌", "中": "申",  # 「中宫」谐「申」
          "巳": "巳", "午": "午"}  # 文昌古歌里的真实地支代号（恒等）


def corpus() -> dict:
    return {p: p.read_text(encoding="utf-8", errors="replace").splitlines()
            for p in (TANYUAN, TONGHUI)}


def ly(C, p, n) -> str:
    L = C[p]
    return L[n - 1] if n <= len(L) else ""


def check(C, lu=None, wc=None, yr=None, jy=None) -> list[str]:
    errs: list[str] = []
    lu = lu if lu is not None else K.LU_SHEN
    wc = wc if wc is not None else K.WEN_CHANG
    yr = yr if yr is not None else K.YANG_REN
    jy = jy if jy is not None else K.JIN_YU

    # ① 禄神：十日禄位表（L811）逐干解析（底本「丙戊/丁己」双干并写，须 zip）
    lu_line = ly(C, TANYUAN, 811)
    if "甲禄在寅" not in lu_line:
        errs.append("《命理探原》L811 缺「甲禄在寅」起句（书证锚漂移）")
    got_lu: dict[str, str] = {}
    for gans, br in re.findall(rf"([{GAN}]{{1,2}})禄在([子丑寅卯辰巳午未申酉戌亥])", lu_line):
        for g in gans:
            got_lu[g] = br
    if set(got_lu) != set(GAN) or len(got_lu) != 10:
        errs.append(f"禄神解析到 {len(got_lu)} 干（应 10 干）：{sorted(got_lu)}")
    for g in GAN:
        if lu.get(g) != got_lu.get(g):
            errs.append(f"禄神 {g}：书 {got_lu.get(g)} ≠ 内核 {lu.get(g)}")

    # ② 文昌：古歌（L743）＋推导（L747）；先清掉「逢/人见」再 zip
    wc_song = ly(C, TANYUAN, 743)
    if "甲乙巳午报君知" not in wc_song:
        errs.append("《命理探原》L743 文昌古歌起句被改")
    wc_clean = wc_song.replace("逢", "").replace("人见", "")
    got_wc: dict[str, str] = {}
    for gans, code in re.findall(rf"([{GAN}]{{1,2}})([巳午中鸡猪鼠虎兔]+)", wc_clean):
        codes = [ZODIAC[c] for c in code]
        for i, g in enumerate(gans):
            got_wc[g] = codes[i] if i < len(codes) else codes[-1]
    if "食神之临官长生之所" not in ly(C, TANYUAN, 747):
        errs.append("《命理探原》L747 缺文昌推导（食神临官长生）锚")
    if set(got_wc) != set(GAN) or len(got_wc) != 10:
        errs.append(f"文昌解析到 {len(got_wc)} 干（应 10 干）：{sorted(got_wc)}")
    for g in GAN:
        if wc.get(g) != got_wc.get(g):
            errs.append(f"文昌 {g}：书 {got_wc.get(g)} ≠ 内核 {wc.get(g)}")

    # ③ 羊刃：阳干（L863 引渊海子平）＋阴干不取立场（L869 命理探原引三命通会按语）
    yr_line = ly(C, TANYUAN, 863)
    if "甲日羊刃在卯" not in yr_line:
        errs.append("《命理探原》L863 缺「甲日羊刃在卯」起句（书证锚漂移）")
    # 只取阳干（甲丙戊庚壬）的落点，与内核 YANG_REN 比对（底本「丙戊/丁己」双干并写）
    yang = "甲丙戊庚壬"
    got_yr: dict[str, str] = {}
    for gans, br in re.findall(rf"([{GAN}]{{1,2}})日?羊刃在([子丑寅卯辰巳午未申酉戌亥])", yr_line):
        for g in gans:
            if g in yang:
                got_yr[g] = br
    if set(got_yr) != set(yang) or len(got_yr) != 5:
        errs.append(f"羊刃阳干解析到 {len(got_yr)} 干（应 5 阳干）：{sorted(got_yr)}")
    for g in yang:
        if yr.get(g) != got_yr.get(g):
            errs.append(f"羊刃阳干 {g}：书 {got_yr.get(g)} ≠ 内核 {yr.get(g)}")
    # 内核必须只取阳干（阴干不取＝宁缺勿造）
    if set(yr) != set(yang):
        errs.append(f"内核 YANG_REN 含阴干（应仅 5 阳干）：{sorted(yr)}")
    # 命理探原 L869（引三命通会/按语）否定阴干「禄前一位」的锚不得消失（异说不变量）
    if "不足为训" not in ly(C, TANYUAN, 869):
        errs.append("《命理探原》L869 缺「不足为训」锚（羊刃异说不变量破损）")

    # ④ 金舆：古歌（L781）＋禄前二辰推导（L785）；双干并写须 zip，
    #    先剥离「歌/旁/逢/此是…禄神方」等衬字，只留干与生肖代号
    jy_song = ly(C, TANYUAN, 781)
    if "甲龙乙蛇丙戊羊" not in jy_song:
        errs.append("《命理探原》L781 金舆古歌起句被改")
    jy_clean = re.sub(rf"[^{GAN}龙蛇羊猴犬猪牛虎]", "", jy_song)
    got_jy: dict[str, str] = {}
    for gans, code in re.findall(rf"([{GAN}]{{1,2}})([龙蛇羊猴犬猪牛虎])", jy_clean):
        for g in gans:
            got_jy[g] = ZODIAC[code]
    if "金舆常居禄前二辰" not in ly(C, TANYUAN, 785):
        errs.append("《命理探原》L785 缺金舆推导（禄前二辰）锚")
    if set(got_jy) != set(GAN) or len(got_jy) != 10:
        errs.append(f"金舆解析到 {len(got_jy)} 干（应 10 干）：{sorted(got_jy)}")
    for g in GAN:
        if jy.get(g) != got_jy.get(g):
            errs.append(f"金舆 {g}：书 {got_jy.get(g)} ≠ 内核 {jy.get(g)}")
    return errs


def main() -> int:
    C = corpus()
    # 负例自证 1：改禄神 L811 一句（甲禄在寅→甲禄在卯）
    bad1 = {k: list(v) for k, v in C.items()}
    bad1[TANYUAN][811 - 1] = bad1[TANYUAN][811 - 1].replace("甲禄在寅", "甲禄在卯", 1)
    e1 = check(bad1)
    # 负例自证 2：改内核 LU_SHEN 一格（甲→卯）
    bad_lu = dict(K.LU_SHEN, 甲="卯")
    e2 = check(C, lu=bad_lu)
    # 负例自证 3：改文昌古歌代号（甲巳→甲午）
    bad3 = {k: list(v) for k, v in C.items()}
    bad3[TANYUAN][743 - 1] = bad3[TANYUAN][743 - 1].replace("甲乙巳午", "甲乙午午", 1)
    e3 = check(bad3)
    # 负例自证 4：给内核羊刃加阴干乙→寅（违反「阴干不取」＋三命通会立场）
    bad_yr = dict(K.YANG_REN, 乙="寅")
    e4 = check(C, yr=bad_yr)
    # 负例自证 5：删《命理探原》L869 「不足为训」锚（羊刃阴干异说不变量）
    bad5 = {k: list(v) for k, v in C.items()}
    bad5[TANYUAN][869 - 1] = bad5[TANYUAN][869 - 1].replace("不足为训", "足为训", 1)
    e5 = check(bad5)
    if not (e1 and e2 and e3 and e4 and e5):
        print("× 负例自证失效：改禄神句／改内核／改文昌古歌／加阴干羊刃／删异说锚 竟有未判红者")
        return 1

    errs = check(C)
    if errs:
        for e in errs:
            print("× " + e)
        print(f"shensha_ganxi_test: {len(errs)} 项不合")
        return 1
    print("√ 干系神煞逐格对账：禄神 10/10 干、文昌 10/10 干、羊刃阳干 5/5（阴干不取）、"
          "金舆 10/10 干；羊刃阴干书间三派（禄前一位／帝旺／不取）已登记、内核取阳干＋阴干不取"
          "（负例自证 5 类均判红；只安星不批吉凶，不改内核）")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
