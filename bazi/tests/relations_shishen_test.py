# -*- coding: utf-8 -*-
"""十神定义式函数 ten_god 100 格 ↔ 《命理探原》十干生克定名逐格对账（八字科，588 批立）。

587 批补齐了 `shensha.py` 全部公开函数。本批转向 `relations.py` 的**定义式维度**
（EVAL-PLAN §2.1「表驱动、唯一解」）：验证 `ten_god`（日干×他干→十神，10×10＝100 格）
确实按古籍「以日干为我、观其为比/为生/为克、阳见阴为正、阳见阳为偏」的定义组合，
并覆盖十神↔六亲桥与阴阳原语。全部现场读底本逐格对账（零手抄），由根 `bridge_test.py`
隔离子进程运行。

**底本**：《命理探原》L379「凡推十干生克，以日干为我…阳见阴，阴见阳，则为正。阳见阳，
阴见阴，则为偏…与我比者，为比肩、为劫财、为败财。我生者，为伤官、食神。我克者，为正财、
偏财。克我者为正官、偏官。生我者，为正印、偏印。偏官亦曰七煞」，L385-L427 五阳干/五阴干
十神全表（10 行×5 列×2 组＝100 格）。

**异名登记**：底本用「败财」「偏官」，内核用「劫财」「七杀」（L379 同句「为比肩、为劫财、
为败财」「偏官亦曰七煞」已并载二名），属同实异名——测试按 `败财→劫财`、`偏官→七杀` 归一，
**不改内核**；并把「底本确有败财/偏官二名」写成断言，防别名被悄悄抹掉。

**边界**：引擎只出十神标签、不批吉凶；负例自证全在内存，真盘零写入。main() 式。
"""
from __future__ import annotations

import sys
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

HERE = Path(__file__).resolve().parent
BAZI = HERE.parent
if str(BAZI / "core") not in sys.path:
    sys.path.insert(0, str(BAZI / "core"))

from yishu_core import relations as R  # noqa: E402
from yishu_core.symbols import HEAVENLY_STEMS, EARTHLY_BRANCHES  # noqa: E402

SRC = BAZI / "data" / "sources" / "mingli_tanyuan_dz.dz.txt"

# 底本异名 → 内核名（L379 同句并载，属同实异名，不折衷改内核）
_ALIAS = {"败财": "劫财", "偏官": "七杀"}


def parse_shishen_table() -> tuple[dict, set]:
    """现场解析《命理探原》L381-L427 的「五阳干/五阴干」十神表。

    返回 ({(日干, 他干): 十神名}, 底本原名集合)。零手抄：列头与 10 行全部从底本现读。
    """
    lines = SRC.read_text(encoding="utf-8").splitlines()
    out: dict[tuple[str, str], str] = {}
    raw_names: set[str] = set()
    i = 0
    while i < len(lines):
        if lines[i].strip() in ("五阳干", "五阴干"):
            j = i + 1
            while not lines[j].strip():
                j += 1
            cols = lines[j].split()          # 甲 丙 戊 庚 壬 / 乙 丁 己 辛 癸
            j += 1
            rows = 0
            while rows < 10:
                while not lines[j].strip():
                    j += 1
                parts = lines[j].split()      # 比肩 甲 丙 戊 庚 壬
                name, vals = parts[0], parts[1:]
                if len(vals) != len(cols):
                    raise AssertionError(f"十神表行解析异常：{lines[j]!r}")
                raw_names.add(name)
                for col, v in zip(cols, vals):
                    out[(col, v)] = _ALIAS.get(name, name)
                rows += 1
                j += 1
            i = j
        else:
            i += 1
    return out, raw_names


def main() -> int:
    errs: list[str] = []

    expected, raw_names = parse_shishen_table()

    # ① 表规模与底本原名：100 格；底本确有「败财」「偏官」二名（异名归一的前提）
    if len(expected) != 100:
        errs.append(f"十神表解析应得 100 格，实得 {len(expected)}")
    for must in ("败财", "偏官"):
        if must not in raw_names:
            errs.append(f"底本原名「{must}」未解析到——异名登记失去依据")

    # ② ten_god 100/100：逐格与底本表对账
    for (day, other), want in expected.items():
        got = R.ten_god(day, other)
        if got != want:
            errs.append(f"ten_god({day},{other})：底本 {want} ≠ 内核 {got}")

    # ③ 甲日十格具体书值（spot check，防整表解析同错）
    for other, want in [
        ("甲", "比肩"), ("乙", "劫财"), ("丙", "食神"), ("丁", "伤官"),
        ("戊", "偏财"), ("己", "正财"), ("庚", "七杀"), ("辛", "正官"),
        ("壬", "偏印"), ("癸", "正印"),
    ]:
        got = R.ten_god("甲", other)
        if got != want:
            errs.append(f"甲日见{other}：应 {want}，实际 {got}")

    # ④ 阴阳原语：10 干＋12 支（序位奇偶；十神只消费干，支一并守）
    YANG_STEMS = set("甲丙戊庚壬")
    YIN_STEMS = set("乙丁己辛癸")
    YANG_BRANCHES = set("子寅辰午申戌")
    YIN_BRANCHES = set("丑卯巳未酉亥")
    for s in HEAVENLY_STEMS:
        want = "阳" if s in YANG_STEMS else "阴"
        if R.yinyang_of(s) != want:
            errs.append(f"yinyang_of({s})：应「{want}」，实际 {R.yinyang_of(s)}")
    for b in EARTHLY_BRANCHES:
        want = "阳" if b in YANG_BRANCHES else "阴"
        if R.yinyang_of(b) != want:
            errs.append(f"yinyang_of({b})：应「{want}」，实际 {R.yinyang_of(b)}")
    for a, b, want in [
        ("甲", "丙", True), ("甲", "乙", False),
        ("子", "寅", True), ("子", "丑", False),
        ("甲", "子", True), ("乙", "子", False),
    ]:
        got = R.same_polarity(a, b)
        if got is not want:
            errs.append(f"same_polarity({a},{b})：应 {want}，实际 {got}")
    if R.yinyang_of("X") is not None:
        errs.append("yinyang_of 非法字符应返回 None")
    if R.same_polarity("甲", "X") is not None:
        errs.append("same_polarity 任一非法应返回 None")

    # ⑤ 十神↔六亲桥：10 名→5 类，且五类各回展开两支（往返闭合）
    SHISHEN_LIUQIN = {
        "比肩": "兄弟", "劫财": "兄弟",
        "食神": "子孙", "伤官": "子孙",
        "偏财": "妻财", "正财": "妻财",
        "七杀": "官鬼", "正官": "官鬼",
        "偏印": "父母", "正印": "父母",
    }
    for s, lq in SHISHEN_LIUQIN.items():
        got = R.shishen_to_liuqin(s)
        if got != lq:
            errs.append(f"shishen_to_liuqin({s})：应 {lq}，实际 {got}")
    for lq, pair in {
        "兄弟": ("比肩", "劫财"), "子孙": ("食神", "伤官"),
        "妻财": ("偏财", "正财"), "官鬼": ("七杀", "正官"),
        "父母": ("偏印", "正印"),
    }.items():
        got = R.liuqin_to_shishen(lq)
        if got != pair:
            errs.append(f"liuqin_to_shishen({lq})：应 {pair}，实际 {got}")
    for s in SHISHEN_LIUQIN:
        lq = R.shishen_to_liuqin(s)
        pair = R.liuqin_to_shishen(lq)
        if not pair or s not in pair:
            errs.append(f"十神↔六亲往返不闭合：{s} → {lq} → {pair}")

    # ⑥ 非法输入回落
    if R.ten_god("甲", "子") is not None:
        errs.append("ten_god 以地支为「他干」应返回 None")
    if R.ten_god("X", "甲") is not None:
        errs.append("ten_god 非法日干应返回 None")
    if R.shishen_to_liuqin("未知") is not None:
        errs.append("shishen_to_liuqin 未知十神应返回 None")
    if R.liuqin_to_shishen("未知") is not None:
        errs.append("liuqin_to_shishen 未知六亲应返回 None")

    # ⑦ 敏感性自证：按常见 bug 故意改错期望，必须 ≠ 实际
    #    bug a：忽略阴阳，把「甲见乙」当成比肩（实际应为劫财）
    if R.ten_god("甲", "乙") == "比肩":
        errs.append("敏感性失效：甲见乙竟判比肩（忽略阴阳），测试形同虚设")
    #    bug b：阴阳反用，把「甲见庚」当成正官（实际应为七杀）
    if R.ten_god("甲", "庚") == "正官":
        errs.append("敏感性失效：甲见庚竟判正官（阴阳反用），测试形同虚设")
    #    bug c：表内一格改错（甲见丙 本当食神，改判伤官）
    bug_c = dict(expected)
    bug_c[("甲", "丙")] = "伤官"
    if bug_c[("甲", "丙")] == R.ten_god("甲", "丙"):
        errs.append("敏感性失效：甲见丙改判伤官的假期望竟与实际一致")
    #    bug d：不做异名归一（底本「败财」直接当内核名比）——必须对不上，证别名必要
    if R.ten_god("甲", "乙") == "败财":
        errs.append("敏感性失效：内核竟直接输出底本异名「败财」，异名归一失去意义")

    if errs:
        for e in errs:
            print("× " + e)
        print(f"relations_shishen_test: {len(errs)} 项不合")
        return 1
    print("√ 十神定义式函数逐格对账：ten_god 10×10＝100 格与《命理探原》L385-L427 五阳干/五阴干"
          "全表逐格一致（败财→劫财、偏官→七杀 异名归一，底本原名保留断言）；甲日十格 spot check 全过；"
          "阴阳原语 10 干＋12 支全过；十神↔六亲 10 名→5 类往返闭合；4 类敏感性自证均判红"
          "（只出标签不批吉凶，不改内核、不改读数）")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
