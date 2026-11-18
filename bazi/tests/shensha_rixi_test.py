# -*- coding: utf-8 -*-
"""日系神煞：红艳 HONG_YAN + 阴差阳错 YIN_CHA_YANG_CUO ↔ 《神峰通考》《三命通会》逐格对账（八字科，584 批立）。

把 583 批做的方局神煞（孤辰/寡宿）再补全——**以日为主取落点的两位日系神煞**（红艳/阴差阳错），
与 580-583 批共同覆盖内核 `shensha.py` 的全部神煞起法表：

  · 红艳 `HONG_YAN`：日干取，《神峰通考》L1291 口诀「甲乙午…戊己怕辰壬怕子…」10 干全列
  · 阴差阳错 `YIN_CHA_YANG_CUO`：日柱 12 组，《三命通会》L730「丙子丁丑…壬戌癸亥十二日」

**口径**：红艳在《三命通会》L733 作「戊子己辰…壬巳」（戊→子、壬→巳），与内核（戊→辰、壬→子，即《神峰通考》
L1291「戊己怕辰壬怕子」）异；本测试以《神峰通考》L1291（10 干与内核逐字全同）为**主底本**逐字对账，
《三命通会》L733 作**书间异文**登记（不改内核）。阴差阳错《三命通会》L730 十二日与内核逐字一致。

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
SHENFENG = SRC / "shenfeng_tongkao_dz.dz.txt"   # 主底本（红艳）
TONGHUI = SRC / "sanming_tonghui_dz.dz.txt"      # 阴差阳错 + 红艳异文

# 口诀以生肖代支：鸡=酉（其余日干映射均用正字地支，无歧义）
SHEN = {"鸡": "酉"}


def corpus() -> dict:
    return {p: p.read_text(encoding="utf-8", errors="replace").splitlines()
            for p in (SHENFENG, TONGHUI)}


def ly(C, p, n) -> str:
    L = C[p]
    return L[n - 1] if n <= len(L) else ""


def parse_hongyan(line: str) -> dict[str, str]:
    """从《神峰通考》L1291 口诀解析 10 干→支（甲乙午申庚见戌 中「申」为压缩冗余，忽略）。"""
    p: dict[str, str] = {}
    if "甲乙午" in line:
        p["甲"] = "午"
        p["乙"] = "午"
    if re.search(r"丙逢寅", line):
        p["丙"] = "寅"
    m = re.search(r"辛见(.)", line)
    if m:
        p["辛"] = SHEN.get(m.group(1), m.group(1))
    if re.search(r"癸临申", line):
        p["癸"] = "申"
    if re.search(r"丁见未", line):
        p["丁"] = "未"
    if re.search(r"庚见戌", line):
        p["庚"] = "戌"
    if re.search(r"戊己怕辰", line):
        p["戊"] = "辰"
        p["己"] = "辰"
    if re.search(r"壬怕子", line):
        p["壬"] = "子"
    return p


def parse_yincha(line: str) -> set[str]:
    """从《三命通会》L730 解析 12 日柱（2 字干支组合）。"""
    return set(re.findall(r"[甲乙丙丁戊己庚辛壬癸][子丑寅卯辰巳午未申酉戌亥]", line))


def check(C, hongyan=None, yincha=None) -> list[str]:
    errs: list[str] = []
    hongyan = hongyan if hongyan is not None else K.HONG_YAN
    yincha = yincha if yincha is not None else K.YIN_CHA_YANG_CUO

    # ① 红艳：主底本《神峰通考》L1291 口诀，10 干逐字
    l1291 = ly(C, SHENFENG, 1291)
    if "红艳杀" not in l1291:
        errs.append("《神峰通考》L1291 缺「红艳杀」起法锚")
    got = parse_hongyan(l1291)
    if len(got) != 10:
        errs.append(f"红艳解析到 {len(got)} 干（应 10 干）：{got}")
    for g, br in got.items():
        if hongyan.get(g) != br:
            errs.append(f"红艳 {g}干：书 {br} ≠ 内核 {hongyan.get(g)}")
    # 关键锚点必须可读
    for anchor in ("甲乙午", "戊己怕辰", "壬怕子"):
        if anchor not in l1291:
            errs.append(f"《神峰通考》L1291 缺红艳锚点「{anchor}」")

    # ② 红艳书间异文《三命通会》L733：戊→子、壬→巳，与内核（戊→辰、壬→子）异
    l733 = ly(C, TONGHUI, 733)
    if "红艶煞" not in l733:
        errs.append("《三命通会》L733 缺「红艶煞」异文锚")
    # 内核取神峰通考口径（戊→辰、壬→子），不取三命通会 L733 的戊子/壬巳
    if hongyan.get("戊") != "辰" or hongyan.get("壬") != "子":
        errs.append(f"内核红艳戊/壬应取神峰通考口径（辰/子），现 {hongyan.get('戊')}/{hongyan.get('壬')}")

    # ③ 阴差阳错：主底本《三命通会》L730 十二日
    l730 = ly(C, TONGHUI, 730)
    if "阴阳差错煞" not in l730:
        errs.append("《三命通会》L730 缺「阴阳差错煞」起法锚")
    got_yc = parse_yincha(l730)
    if got_yc != yincha:
        errs.append(f"阴差阳错：书 {sorted(got_yc)} 与内核 {sorted(yincha)} 不符")
    if len(got_yc) != 12:
        errs.append(f"阴差阳错解析到 {len(got_yc)} 日（应 12 日）")
    return errs


def main() -> int:
    C = corpus()
    # 负例自证 1：改《神峰通考》L1291 一句（丙逢寅→丙逢卯）
    bad1 = {k: list(v) for k, v in C.items()}
    bad1[SHENFENG][1291 - 1] = bad1[SHENFENG][1291 - 1].replace("六丙逢寅", "六丙逢卯", 1)
    e1 = check(bad1)
    # 负例自证 2：改《三命通会》L730 十二日（丙子→甲子）
    bad2 = {k: list(v) for k, v in C.items()}
    bad2[TONGHUI][730 - 1] = bad2[TONGHUI][730 - 1].replace("丙子丁丑", "甲子丁丑", 1)
    e2 = check(bad2)
    # 负例自证 3：改内核 HONG_YAN 戊→子（按三命通会 L733 异文）
    e3 = check(C, hongyan=dict(K.HONG_YAN, 戊="子"))
    # 负例自证 4：删内核 YIN_CHA_YANG_CUO 一格（去 丙子）
    e4 = check(C, yincha=K.YIN_CHA_YANG_CUO - {"丙子"})
    # 负例自证 5：删《神峰通考》L1291 红艳锚
    bad5 = {k: list(v) for k, v in C.items()}
    bad5[SHENFENG][1291 - 1] = bad5[SHENFENG][1291 - 1].replace("红艳杀", "红艳煞", 1)
    e5 = check(bad5)
    # 负例自证 6：删《三命通会》L730 阴差阳错锚
    bad6 = {k: list(v) for k, v in C.items()}
    bad6[TONGHUI][730 - 1] = bad6[TONGHUI][730 - 1].replace("阴阳差错煞", "阴阳差錯煞", 1)
    e6 = check(bad6)
    # 负例自证 7：按三命通会 L733 异文改内核 HONG_YAN 壬→巳
    e7 = check(C, hongyan=dict(K.HONG_YAN, 壬="巳"))
    # 负例自证 8：改内核 HONG_YAN 甲→未
    e8 = check(C, hongyan=dict(K.HONG_YAN, 甲="未"))
    if not (e1 and e2 and e3 and e4 and e5 and e6 and e7 and e8):
        print("× 负例自证失效：红艳/阴差阳错改底本句或内核一格、删定义锚、按三命通会 L733 异文改 竟有未判红者")
        return 1

    errs = check(C)
    if errs:
        for e in errs:
            print("× " + e)
        print(f"shensha_rixi_test: {len(errs)} 项不合")
        return 1
    print("√ 日系神煞逐格对账：红艳 10/10 干（《神峰通考》L1291 口诀，戊/壬取辰/子口径）、"
          "阴差阳错 12/12 日（《三命通会》L730 十二日）；红艳书间异文《三命通会》L733「戊子…壬巳」"
          "（戊→子、壬→巳）已登记不取，内核从神峰通考口径（负例自证 8 类均判红；只安星不批吉凶，不改内核）")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
