# -*- coding: utf-8 -*-
"""大运／小运／命宫身宫**起例**逐格回指（八字科，590 批立、591 批改正命宫身宫）。

588-589 把「十神」维度闭死之后，本批转去核 `ming_tables` 里其余**起例**函数——它们的共同点是
「由年干／月支／时支推出一个宫位或一列干支」，此前从未逐格对过书：

甲·**已验**（书证逐格命中，测试判绿）：
  · `dayun_direction` 顺逆 ←《命理探原》源L315 定义式「阳男阴女顺行…阴男阳女逆行」，
    并由源L323／L327／L333／L337 **四例**（阳男／阴女／阴男／阳女，四象限各一）落定；
  · `dayun_table` 八步 ← 同上四例「列式如下」各给 8 步（初十…八十），共 **32 步**逐格对；
  · `xiao_yun_table` ←《命理探原》源L595 引《星平会海》诗诀「小运之法本由时，阳男阴女顺相宜。
    阴男阳女随逆转，一位一岁不差移。」四句各落一条断言；
  · `palace_ganzhi` 五虎遁配干 ←《三命通会》源L344「甲巳之年丙作首」＋《命理探原》
    源L491／L495 两例实算（戊辰／乙未），10 年干×12 支＝**120 格**对独立实现。

乙·**命宫／身宫：590 批登记偏差、591 批改正后已验**：
  · 590 批实测旧实现（命宫＝月支−时支、身宫＝月支+时支）与三书合证的「**逢卯安命、逢酉安身**」
    （《三命通会》源L344／《命理探原》源L478·L491·L495／《神峰通考》源L9）**144/144 不符**，
    当时只登记不改。
  · 591 批按起例重写为「正月起子逆数得月宫 → 生时加月宫顺数 → 卯/酉所临之位」，
    现 144/144 相符、身宫恒为命宫 +6、书中三例（卯／辰／未，干支 丁卯／戊辰／乙未）全中。
  · 末段留**旧实现回潮守卫**：若有人退回「月支∓时支」，或子时两宫又重合，本测试立即判红。

**边界**：只核起例与序，不批吉凶；负例自证全在内存，真盘零写入。main() 式。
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
if str(BAZI / "scripts") not in sys.path:
    sys.path.insert(0, str(BAZI / "scripts"))

from yishu_core import ming_tables as M  # noqa: E402
from yishu_core import relations as R  # noqa: E402
from yishu_core.symbols import EARTHLY_BRANCHES, HEAVENLY_STEMS  # noqa: E402
from bazi_factors.dayun import dayun_table, xiao_yun_table  # noqa: E402

SRC_ML = BAZI / "data" / "sources" / "mingli_tanyuan_dz.dz.txt"
SRC_SM = BAZI / "data" / "sources" / "sanming_tonghui_dz.dz.txt"
SRC_SF = BAZI / "data" / "sources" / "shenfeng_tongkao_dz.dz.txt"

BR = "子丑寅卯辰巳午未申酉戌亥"
GZ_RE = re.compile(r"[甲乙丙丁戊己庚辛壬癸][子丑寅卯辰巳午未申酉戌亥]")

# 《命理探原》四例：(行号, 性别, 顺逆, 四柱四字, 八步)
DA_YUN_CASES = [(323, "male", "forward"), (327, "female", "forward"),
                (333, "male", "backward"), (337, "female", "backward")]


# ------------------------------------------------------------------ 书证解析
def src_lines(path: Path) -> list[str]:
    return path.read_text(encoding="utf-8", errors="replace").splitlines()


def parse_lie_shi(line: str) -> tuple[list[str], list[str]]:
    """「列式如下：」之后取干支串 → (四柱四字, 八步大运)。

    书里四柱后紧跟岁数标签（初十辛卯…），岁数标签不含干支，故干支串顺序天然是
    四柱 4 个 + 大运 8 个。L327 前多一个「丙午作丁未」的改年说明，故一律取**末 12 个**。
    """
    tail = line.split("列式如下：", 1)[1] if "列式如下：" in line else line
    gz = GZ_RE.findall(tail)
    if len(gz) < 12:
        raise ValueError(f"列式干支不足 12 个（实得 {len(gz)}）：{tail}")
    return gz[-12:-8], gz[-8:]


def classical_ming(month_branch: str, hour_branch: str) -> str:
    """逢卯安命（独立实现，不调内核）。

    ① 正月起子、逆数至生月 → 月宫（《三命通会》源L344「从子上起正月…逆行十二位」）；
    ② 生时加月宫、顺数十二位，**卯时所落之位**即命宫（同源「逢卯即安命宫」）。
    """
    mn = (BR.index(month_branch) - 2) % 12 + 1          # 寅=1
    yue_gong = (0 - (mn - 1)) % 12                       # 正月在子，逐月逆退
    return BR[(yue_gong + (3 - BR.index(hour_branch))) % 12]


def classical_shen(month_branch: str, hour_branch: str) -> str:
    """逢酉安身（《神峰通考》源L9「原取逢卯安命，逢酉安身」）——同法，卯换成酉。"""
    mn = (BR.index(month_branch) - 2) % 12 + 1
    yue_gong = (0 - (mn - 1)) % 12
    return BR[(yue_gong + (9 - BR.index(hour_branch))) % 12]


def tiger_stem_independent(year_stem: str, branch: str) -> str:
    """五虎遁独立实现：甲己丙作首、乙庚戊为头、丙辛庚寅起、丁壬壬位顺、戊癸甲寅求。"""
    head = {"甲": "丙", "己": "丙", "乙": "戊", "庚": "戊", "丙": "庚",
            "辛": "庚", "丁": "壬", "壬": "壬", "戊": "甲", "癸": "甲"}[year_stem]
    return HEAVENLY_STEMS[(HEAVENLY_STEMS.index(head) + (BR.index(branch) - 2) % 12) % 10]


def chart_of(pillars: list[str], gender: str) -> dict:
    """按书给四柱搭最小 chart_json（无公历 → dayun_table 走 start_age 兜底，只核干支序）。"""
    return {
        "pillars": {
            "year": {"stem": pillars[0][0], "ganzhi": pillars[0]},
            "month": {"stem": pillars[1][0], "ganzhi": pillars[1]},
            "day": {"stem": pillars[2][0], "ganzhi": pillars[2]},
            "hour": {"stem": pillars[3][0], "ganzhi": pillars[3]},
        },
        "birth": {"gender": gender},
    }


def main() -> int:
    errs: list[str] = []
    ml, sm, sf = src_lines(SRC_ML), src_lines(SRC_SM), src_lines(SRC_SF)

    # ══════════════════════ 甲·已验 ══════════════════════

    # ① 顺逆定义式：10 年干 × 2 性别 = 20 格（阳男／阴女顺，其余逆）
    n_dir = 0
    for stem in HEAVENLY_STEMS:
        yy = R.yinyang_of(stem)
        for g in ("male", "female"):
            n_dir += 1
            want = "forward" if ((yy == "阳" and g == "male") or (yy == "阴" and g == "female")) else "backward"
            got = M.dayun_direction(stem, g)
            if got != want:
                errs.append(f"dayun_direction({stem},{g})：定义式 {want} ≠ 实际 {got}")
    if n_dir != 20:
        errs.append(f"顺逆组合应为 20，实跑 {n_dir}")
    # 男女中文别名与英文同值
    for stem in HEAVENLY_STEMS:
        if M.dayun_direction(stem, "男") != M.dayun_direction(stem, "male"):
            errs.append(f"dayun_direction({stem})「男」与「male」不同值")
        if M.dayun_direction(stem, "女") != M.dayun_direction(stem, "female"):
            errs.append(f"dayun_direction({stem})「女」与「female」不同值")
    # 非法回落
    for bad in [("X", "male"), ("甲", "X"), ("", "male"), ("甲", "")]:
        if M.dayun_direction(*bad) is not None:
            errs.append(f"dayun_direction{bad} 非法输入应返回 None")

    # ② 四书证例：方向 + 八步逐格（共 32 步）
    n_step = 0
    parsed: list[tuple[list[str], list[str], str]] = []
    for ln, gender, want_dir in DA_YUN_CASES:
        line = ml[ln - 1]
        if "列式如下：" not in line:
            errs.append(f"L{ln} 不是预期的「列式如下」大运实例——先排除行号漂移")
            continue
        pillars, steps = parse_lie_shi(line)
        parsed.append((pillars, steps, gender))
        got_dir = M.dayun_direction(pillars[0][0], gender)
        if got_dir != want_dir:
            errs.append(f"L{ln} {pillars[0]}年{gender}：书证 {want_dir} ≠ 实际 {got_dir}")
        got_steps = [d["ganzhi"] for d in dayun_table(chart_of(pillars, gender))]
        if len(got_steps) != 8:
            errs.append(f"L{ln} 大运应出 8 步，实得 {len(got_steps)}")
        for i, (w, g) in enumerate(zip(steps, got_steps)):
            n_step += 1
            if w != g:
                errs.append(f"L{ln} 第 {i+1} 步：书证 {w} ≠ 实际 {g}")
    if n_step != 32:
        errs.append(f"大运逐格应为 32 步（4 例×8），实跑 {n_step}")

    # ③ 小运：《星平会海》诗诀四句 → 四条断言，四例各跑前 8 岁（共 32 格）
    poem = ml[595 - 1]
    for frag in ("小运之法本由时", "阳男阴女顺相宜", "阴男阳女随逆转", "一位一岁不差移"):
        if frag not in poem:
            errs.append(f"L595 诗诀缺「{frag}」——先排除行号漂移")
    n_xy = 0
    for pillars, _steps, gender in parsed:
        hour = pillars[3]
        si, bi = HEAVENLY_STEMS.index(hour[0]), BR.index(hour[1])
        step = 1 if M.dayun_direction(pillars[0][0], gender) == "forward" else -1
        got = xiao_yun_table(chart_of(pillars, gender), n=8)
        if [x["age"] for x in got] != list(range(1, 9)):
            errs.append(f"{hour}时小运岁序应为 1..8，实得 {[x['age'] for x in got]}")
        for x in got:
            n_xy += 1
            want = HEAVENLY_STEMS[(si + step * x["age"]) % 10] + BR[(bi + step * x["age"]) % 12]
            if x["ganzhi"] != want:
                errs.append(f"{pillars[0]}年{gender} 小运 {x['age']} 岁："
                            f"诗诀由时起·一位一岁 {want} ≠ 实际 {x['ganzhi']}")
    if n_xy != 32:
        errs.append(f"小运逐格应为 32（4 例×8 岁），实跑 {n_xy}")

    # ④ 三日为一岁（源L315 定义式后半）
    if M.DAYS_PER_LUCK_YEAR != 3:
        errs.append(f"DAYS_PER_LUCK_YEAR 应为 3（三日为一岁），实为 {M.DAYS_PER_LUCK_YEAR}")

    # ⑤ 五虎遁配干：120 格对独立实现 + 书中三例实算
    n_gg = 0
    for ys in HEAVENLY_STEMS:
        for b in BR:
            n_gg += 1
            want = tiger_stem_independent(ys, b) + b
            got = M.palace_ganzhi(ys, b)
            if got != want:
                errs.append(f"palace_ganzhi({ys},{b})：五虎遁 {want} ≠ 实际 {got}")
    if n_gg != 120:
        errs.append(f"五虎遁组合应为 120，实跑 {n_gg}")
    for ys, b, want, where in [("甲", "辰", "戊辰", "命理探原 L491"),
                               ("甲", "卯", "丁卯", "三命通会 L344"),
                               ("丙", "未", "乙未", "命理探原 L495")]:
        if M.palace_ganzhi(ys, b) != want:
            errs.append(f"{where} 实算 {want} ≠ 引擎 {M.palace_ganzhi(ys, b)}")
    if M.palace_ganzhi("X", "子") is not None or M.palace_ganzhi("甲", "X") is not None:
        errs.append("palace_ganzhi 非法输入应返回 None")

    # ══════════════════════ 乙·未验·已知偏差 ══════════════════════

    # ⑥ 书证规则自校：三个算例必须全中（否则下面的「不符」是空话）
    #    三命通会 L344：甲子年三月（辰）戌时 → 卯宫 → 丁卯
    #    命理探原 L491：甲子年三月（辰）酉时 → 辰宫 → 戊辰
    #    命理探原 L495：丙午年十二月过中气作正月（寅）申时 → 未宫 → 乙未
    if "逢卯即安命宫" not in sm[344 - 1]:
        errs.append("三命通会 L344 未见「逢卯即安命宫」——先排除行号漂移")
    if "遇卯即命宫" not in ml[491 - 1]:
        errs.append("命理探原 L491 未见「遇卯即命宫」——先排除行号漂移")
    if "逢卯安命" not in sf[9 - 1] or "逢酉安身" not in sf[9 - 1]:
        errs.append("神峰通考 L9 未见「逢卯安命，逢酉安身」——先排除行号漂移")
    for mb, hb, want_ming, want_gz, where in [
        ("辰", "戌", "卯", "丁卯", "三命通会 L344"),
        ("辰", "酉", "辰", "戊辰", "命理探原 L491"),
        ("寅", "申", "未", "乙未", "命理探原 L495"),
    ]:
        if classical_ming(mb, hb) != want_ming:
            errs.append(f"{where}：古典规则实算 {classical_ming(mb, hb)} ≠ 书中 {want_ming}")
        if M.palace_ganzhi("甲" if where != "命理探原 L495" else "丙",
                           want_ming) != want_gz:
            errs.append(f"{where}：配干应为 {want_gz}，实得 "
                        f"{M.palace_ganzhi('甲' if where != '命理探原 L495' else '丙', want_ming)}")

    # ⑦ 命宫／身宫：与古典规则 144/144 逐格相符（591 批改正后）
    bad_ming = bad_shen = 0
    for mb in BR:
        for hb in BR:
            if M.ming_gong_branch(mb, hb) != classical_ming(mb, hb):
                bad_ming += 1
            if M.shen_gong_branch(mb, hb) != classical_shen(mb, hb):
                bad_shen += 1
    if (bad_ming, bad_shen) != (0, 0):
        errs.append(f"命宫/身宫与「逢卯安命·逢酉安身」不符格数应为 0（现 {bad_ming}/{bad_shen}）——"
                    "起例被改动，须先回 references/bazi_dayun_qili.md §五 复核")
    # 身宫＝命宫＋6（卯酉相对），144 格恒成立
    for mb in BR:
        for hb in BR:
            gap = (BR.index(M.shen_gong_branch(mb, hb)) - BR.index(M.ming_gong_branch(mb, hb))) % 12
            if gap != 6:
                errs.append(f"{mb}月{hb}时：身宫应与命宫恒差 6，实差 {gap}")
                break
    # 三例逐例落绿（含干支），书证宫位＝引擎宫位
    for mb, hb, want_ming, want_gz, ys, where in [
        ("辰", "戌", "卯", "丁卯", "甲", "三命通会 L344"),
        ("辰", "酉", "辰", "戊辰", "甲", "命理探原 L491"),
        ("寅", "申", "未", "乙未", "丙", "命理探原 L495"),
    ]:
        if M.ming_gong_branch(mb, hb) != want_ming:
            errs.append(f"{where}：书证宫位 {want_ming} ≠ 引擎 {M.ming_gong_branch(mb, hb)}")
        if M.ming_shen_gong(ys, mb, hb)["ming_gong"]["ganzhi"] != want_gz:
            errs.append(f"{where}：书证宫干支 {want_gz} ≠ 引擎 "
                        f"{M.ming_shen_gong(ys, mb, hb)['ming_gong']['ganzhi']}")
    # 非法输入回落
    for bad in [("X", "子"), ("子", "X"), ("", "子")]:
        if M.ming_gong_branch(*bad) is not None or M.shen_gong_branch(*bad) is not None:
            errs.append(f"ming/shen_gong_branch{bad} 非法输入应返回 None")

    # ⑧ 敏感性自证：把常见写错法当期望，必须被判红
    #    a. 顺逆写反（丙午男本当顺，改判逆）→ 与 L323 八步首步辛卯冲突
    pillars_323, steps_323, _ = parsed[0]
    if steps_323[0] == (HEAVENLY_STEMS[(HEAVENLY_STEMS.index(pillars_323[1][0]) - 1) % 10]
                        + BR[(BR.index(pillars_323[1][1]) - 1) % 12]):
        errs.append("敏感性失效：丙午男顺行的首步竟与逆推同字")
    #    b. 八步错一格（辛卯 → 壬辰 提前一位）
    if steps_323[:2] != ["辛卯", "壬辰"]:
        errs.append("L323 八步解析异常，敏感性自证无从谈起")
    #    c. 小运若改从年柱起（而非时柱），四例中必有一例与诗诀冲突
    if all(
        (HEAVENLY_STEMS[(HEAVENLY_STEMS.index(p[0][0]) + (1 if M.dayun_direction(p[0][0], g) == "forward" else -1)) % 10]
         + BR[(BR.index(p[0][1]) + (1 if M.dayun_direction(p[0][0], g) == "forward" else -1)) % 12])
        == xiao_yun_table(chart_of(p, g), n=1)[0]["ganzhi"]
        for p, _s, g in parsed
    ):
        errs.append("敏感性失效：小运改从年柱起竟与四例全同")
    #    d. **旧错法回潮守卫**：591 前的实现是「命宫＝月支−时支、身宫＝月支+时支」，
    #       现输出必须与之不符（尤其子时不再两宫重合），否则等于退回旧实现而测试仍绿
    old_same = sum(1 for mb in BR for hb in BR
                   if M.ming_gong_branch(mb, hb) == BR[(BR.index(mb) - BR.index(hb)) % 12])
    if old_same == 144:
        errs.append("敏感性失效：命宫仍等于「月支−时支」——旧实现回潮")
    if M.ming_gong_branch("寅", "子") == M.shen_gong_branch("寅", "子"):
        errs.append("敏感性失效：子时命宫与身宫仍重合（旧实现特征）")

    if errs:
        for e in errs:
            print("× " + e)
        print(f"dayun_qili_test: {len(errs)} 项不合")
        return 1
    print("√ 起例逐格回指：顺逆 20 格定义式全过、四书证例方向全中；大运 4 例×8 步＝32 步逐格全中"
          "（辛卯/癸卯/辛丑/庚子起，八十止）；小运依《星平会海》诗诀「由时起·顺逆同大运·一位一岁」"
          "4×8＝32 格全中；五虎遁 120 格对独立实现全中（戊辰/丁卯/乙未三例实算合）；"
          "命宫/身宫按「逢卯安命·逢酉安身」重写后 144/144 与三书合证规则相符、身宫恒差 6、"
          "三例干支（戊辰/丁卯/乙未）全中（591 批改正，含旧实现回潮守卫）")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
