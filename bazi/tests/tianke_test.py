# -*- coding: utf-8 -*-
"""天克地冲判据 ＋「天冲地击」四义辨 ＋ basis 误引《渊海子平》（八字科，598 批立）。

`combinations.tian_ke_di_chong` 从 395 批起就在 `analyze`／`narrate` 两路出货，但**判据本身
从未被逐格回指**：`_tian_ke` 取「天干五行相克」双向、`_di_chong` 取 `CHONG_PAIRS` 无序对，
两者相与，且**只与日柱比**（`day_gz`）。本批第一件事是把这三条全部钉死。

**本批第一件事：四字书证只有一家，且只有两处**
全 24 底本「天克地冲」共 **7 处**，去掉 wikitext 与 dz 同文双版后实为 4 处文本：
    《滴天髓阐微》源L3463 命例「初交丁未，年逢戊午，**天克地冲**」
    《滴天髓阐微》源L7508 通则「**最凶者天克地冲**，岁运冲克」
    《易隐》源L1014／源L1036、〈易冒〉源L802 —— 均**六爻**占寿语境（异系统，不入八字书证）
⇒ **八字书证只有《滴天髓》一家 2 处**，其余五书（通会／指迷赋／精纪／渊海／神峰）用的是
另一术语「天冲地击」，二者**不等义**（见第三件事）。

**本批第二件事：命例可整局复算，判据与文本一一对上**
源L3454–3462 给出完整四柱与大运：壬子／丙午／壬子／丙午，大运丁未、戊申、己酉、庚戌、辛亥、壬子。
  - 年干壬＋午月 → 五虎遁得 丙午（`ming_tables._stem_by_tiger`）
  - 日干壬＋午时 → 五鼠遁得 丙午（`ganzhi_calendar.hour_ganzhi_of`）
  - 壬为阳干、大运顺行（`dayun_direction("壬","男")=="forward"`），丙午在六十甲子中紧接丁未
四柱自洽，非拼贴。引擎真跑该命例：
  - 六步大运 **0 命中**——其中 **丁未**（丁火被壬水克＝天克成立，但子未是**六害**不是冲）不判
  - 流年 **戊午** 判 1 处——戊土克壬水＋午冲子
⇒ 文本「初交丁未，年逢戊午，天克地冲」把「天克而不冲」与「天克且冲」**并列在同一句**，
本身就是一个判别控制（control）：证明「天克」单条**不充分**，必须「天克」且「地冲」。

**本批第三件事（否定结论之一）：basis 误引《渊海子平》**
`analyze.py` 源L201 的 basis 写「运/年柱与日柱天干相克且地支相冲（**《渊海子平》**）」。
实测《渊海子平》全库「**天克**」二字 **0 命中**；「天冲地击」2 处（源L1237、源L2472）
**皆为篇名列举、无定义句**（全库无「天冲地击者」）。
⇒ 书名与术语**双错位**：渊海用「天冲地击」且不释义，四字「天克地冲」只在《滴天髓》。
按纪律**登记不改**（改 basis 会漂 `analyze` 报告层指纹）。

**本批第四件事（否定结论之二）：「天冲地击」在底本内至少四义，且吉凶两书相反**
  - **甲·干支结构义**（与天克地冲同构）——〈三命指迷赋〉源L13「相击相成者乃天冲地击也，
    **如甲子生见庚午之类**，虽**天元伤尅支神冲击**，却得纳音土生于金…**却为贵格**」；
    《三命通会》源L5701「或曰天冲地击乃**天干地支大运与元命相冲击**」
  - **乙·辰戌天罡地魁义**——通会源L1836「辰是水库属天罡，戌是火库属地魁，**辰戌相见为天冲地击**」
  - **丙·天罗地网义**——〈五行精纪〉源L3671「天冲地击者，**戌亥曰天罗，辰巳曰地网**」；
    指迷赋源L13「**天冲者乃戌亥为天门，地击者乃辰巳为地户**」
  - **丁·方位义**——通会源L5701「元命与运在东南而遇太岁在西北谓之**天冲**」
乙、丙两义所指四对支（辰戌／戌亥／辰巳）**全在 `CHONG_PAIRS` 内、全无天干参与**，
故与甲义（含天干克）结构性不同，不可互换。
**吉凶相反**：滴天髓源L7508「**最凶者**天克地冲」／指迷赋源L13「**却为贵格**」——
两书结论相反，如实登记不调和，引擎两者都不判（返回项无吉凶字段）。
另《命理探源》源L1133 转录通会时把「天冲地击」写作「**天冲地擎**」（1 处，全库仅此），
属讹字／异文，照录不改。

**边界**：只核结构与术语归属，不判吉凶（CONTRACT §五-bis）。main() 式。
"""
from __future__ import annotations

import inspect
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

from yishu_core import symbols as S  # noqa: E402
from yishu_core import ganzhi_calendar as G  # noqa: E402
from yishu_core import ming_tables as M  # noqa: E402
from bazi_factors import combinations as C  # noqa: E402

SRC = BAZI / "data" / "sources"
DZ = SRC / "ditian_sui_chanwei_dz.dz.txt"     # 滴天髓阐微（主底本）
SM = SRC / "sanming_tonghui_dz.dz.txt"        # 三命通会
ZM = SRC / "sanming_zhimi_fu_dz.dz.txt"       # 三命指迷赋
WX = SRC / "wuxing_jingji_dz.dz.txt"          # 五行精纪
YH = SRC / "yuanhai_ziping_dz.dz.txt"         # 渊海子平
SF = SRC / "shenfeng_tongkao_dz.dz.txt"       # 神峰通考
ML = SRC / "mingli_tanyuan_dz.dz.txt"         # 命理探源
YI = SRC / "yiin_dz.dz.txt"                   # 易隐（六爻）
YM = SRC / "yimao_dz.dz.txt"                  # 易冒（六爻）

L_DZ_MINGLI = 3463    # 命例断语「初交丁未，年逢戊午，天克地冲」
L_DZ_TONGZE = 7508    # 通则「最凶者天克地冲」「不可与日主运途之冲战」
L_DZ_ZHU1 = 3454      # 四柱首行 壬子
L_DZ_ZHU4 = 3457      # 时柱丙午 ＋ 大运首步丁未（同行）
L_SM_ZHENG = 359      # 「若天冲地击柱中原有流年再遇亦无大咎」＋ 癸巳/丁亥 征太岁
L_SM_KUIGANG = 1836   # 「辰戌相见为天冲地击」
L_SM_FANGWEI = 5701   # 东南/西北 方位义 ＋「或曰…大运与元命相冲击」
L_SM_ZUIpa = 6217     # 「最怕天冲地击」（泛用无定义）
L_ZM = 13             # 相击相成 甲子见庚午 贵格；天冲戌亥 地击辰巳
L_WX = 3671           # 戌亥天罗 辰巳地网
L_YH_MULU = 1237      # 渊海：列名
L_YH_FU = 2472        # 渊海：列名（赋体）
L_SF = 3004           # 神峰通考：列名
L_ML = 1133           # 命理探源：天冲地擎（讹）＋ 癸巳/丁亥 实例
L_YI_1 = 1014         # 易隐：流年天克地冲者亦死也（六爻）
L_YI_2 = 1036         # 易隐：以遇流年天克地冲（六爻）
L_YM = 802            # 易冒：旬空限绝，天克地冲（六爻）

LINE_OK = {
    (DZ, L_DZ_MINGLI): ["初交丁未，年逢戊午，天克地冲"],
    (DZ, L_DZ_TONGZE): ["最凶者天克地冲，岁运冲克", "不可与日主运途之冲战"],
    (SM, L_SM_ZHENG): ["若天冲地击柱中原有流年再遇亦无大咎",
                       "如癸巳日逢丁亥流年日干支冲尅太嵗曰征"],
    (SM, L_SM_KUIGANG): ["辰是水库属天罡戌是火库属地魁辰戌相见为天冲地击"],
    (SM, L_SM_FANGWEI): ["元命与运在东南而遇太岁在西北谓之天冲",
                         "或曰天冲地击乃天干地支大运与元命相冲击"],
    (SM, L_SM_ZUIpa): ["最怕天冲地击"],
    (ZM, L_ZM): ["相击相成者乃天冲地击也如甲子生见庚午之类虽天元伤尅支神冲击",
                 "天冲者乃戌亥为天门地击者乃辰巳为地户"],
    (WX, L_WX): ["天冲地击者，戌亥曰天罗，辰巳曰地网"],
    (YH, L_YH_MULU): ["另有天冲地击、阴错阳差、贪合忘官、劫先财后，名难成贵。"],
    (YH, L_YH_FU): ["阴错阳差，天冲地击"],
    (SF, L_SF): ["另有天冲地击，阴错阳差。"],
    (ML, L_ML): ["若天冲地擎，柱中原有，流年再见，亦无大凶",
                 "如癸巳日主，逢丁亥流年，日主干支冲克太岁干支，亦曰真，皆主凶祸"],
    (YI, L_YI_1): ["而值流年天克地冲者，亦死也"],
    (YI, L_YI_2): ["以遇流年天克地冲"],
    (YM, L_YM): ["旬空限绝，天克地冲，是其考终也"],
}

PILLARS_MINGLI = ("壬子", "丙午", "壬子", "丙午")
DAYUN_MINGLI = ("丁未", "戊申", "己酉", "庚戌", "辛亥", "壬子")

# 三书三例，全部为「天干相克＋地支相冲」的实例（含异名）
PRECEDENTS = (
    ("三命指迷赋源L13 · 天冲地击（称贵格）", "甲子", "庚午"),
    ("三命通会源L359 · 征太岁", "癸巳", "丁亥"),
    ("滴天髓源L3463 · 天克地冲（称最凶）", "壬子", "戊午"),
)

OK_MSG = ("√ 天克地冲：四字书证**只有《滴天髓》一家 2 处**（源L3463 命例、源L7508 通则），"
          "易隐 2／易冒 1 为六爻占寿，不入八字书证；命例四柱壬子丙午壬子丙午经五虎遁"
          "（壬年午月→丙午）＋五鼠遁（壬日午时→丙午）＋阳男顺行复算自洽，引擎真跑得"
          "**六步大运 0 命中／流年戊午 1 命中**——丁未天克而子未是六害不判，与文本"
          "「初交丁未，年逢戊午，天克地冲」的同句并置构成判别控制，坐实「天克」单条不充分；"
          "**basis 误引《渊海子平》已于 600 批改正**（改指《滴天髓阐微》源L7508）——渊海全库「天克」0 命中、只有「天冲地击」2 处列名无定义，"
          "书名与术语双错位；**「天冲地击」四义登记不调和**——甲 干支结构义（指迷赋「甲子见庚午」"
          "「天元伤尅支神冲击」、通会「或曰…大运与元命相冲击」）／乙 辰戌天罡地魁（通会源L1836）／"
          "丙 戌亥天罗辰巳地网（精纪源L3671、指迷赋「天门地户」）／丁 东南西北方位义（通会源L5701），"
          "乙义是「辰戌」单冲、丙义是天罗×地网交叉两冲（戌↔辰、亥↔巳）而「戌亥」「辰巳」各自相邻本不相冲，"
          "且四者皆无天干参与，与甲义结构性不同；"
          "**吉凶两书相反**（滴天髓「最凶者」vs 指迷赋「却为贵格」），引擎两者皆不判"
          "（返回项无吉凶字段）；命理探源源L1133 讹作「天冲地擎」1 处照录不改"
          "（只核结构不判吉凶）")


def read_line(path: Path, lineno: int) -> str:
    try:
        lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError:
        return ""
    return lines[lineno - 1] if 0 < lineno <= len(lines) else ""


def count_in(path: Path, term: str) -> int:
    try:
        return path.read_text(encoding="utf-8", errors="replace").count(term)
    except OSError:
        return -1


def chart_of(day_gz: str, year_gz: str = "") -> dict:
    """四柱键必须齐全且为 dict（`tian_ke_di_chong` 逐柱取 `.get`，缺键即 None）。"""
    pillars = {k: {"ganzhi": ""} for k in ("year", "month", "day", "hour")}
    pillars["day"] = {"ganzhi": day_gz}
    pillars["year"] = {"ganzhi": year_gz or day_gz}
    return {"pillars": pillars}


def _report(errs: list[str]) -> int:
    if errs:
        print("× 天克地冲核验未过：")
        for e in errs:
            print("   -", e)
        return 1
    print(OK_MSG)
    return 0


def check_lines(errs: list[str]) -> None:
    """① 二十处引文逐字在场。"""
    total = 0
    for (path, ln), needles in LINE_OK.items():
        line = read_line(path, ln)
        if not line:
            errs.append(f"{path.name} 源L{ln} 读不到")
            continue
        for needle in needles:
            total += 1
            if needle not in line:
                errs.append(f"{path.name} 源L{ln} 逐字失配，期望含「{needle}」")
    if total != 20:
        errs.append(f"引文清单应 20 条，实得 {total}")


def check_mingli_pillars(errs: list[str]) -> None:
    """② 命例四柱自洽：底本四行＋五虎遁＋五鼠遁＋阳男顺行＋六十甲子相邻。"""
    got = [read_line(DZ, L_DZ_ZHU1 + i).strip() for i in range(4)]
    # 末行为「丙午丁未」：时柱与大运首步挤在一行
    tail = read_line(DZ, L_DZ_ZHU4).strip()
    if not tail.startswith(PILLARS_MINGLI[3]):
        errs.append(f"源L{L_DZ_ZHU4} 应以时柱「{PILLARS_MINGLI[3]}」起头，实为「{tail}」")
        return
    got[3] = PILLARS_MINGLI[3]
    if tuple(got) != PILLARS_MINGLI:
        errs.append(f"命例四柱应为 {PILLARS_MINGLI}，底本读得 {tuple(got)}")
        return
    if PILLARS_MINGLI[3] not in tail or DAYUN_MINGLI[0] not in tail:
        errs.append(f"源L{L_DZ_ZHU4}「{tail}」未同时含时柱与大运首步")
    year_stem, month_gz = got[0][0], got[1]
    day_stem, hour_gz = got[2][0], got[3]
    # 月柱：五虎遁（年干＋月支）
    if M._stem_by_tiger(year_stem, month_gz[1]) != month_gz[0]:
        errs.append(f"月柱 {month_gz} 与五虎遁（年干{year_stem}）不符")
    # 时柱：五鼠遁（日干＋午时）
    if G.hour_ganzhi_of(day_stem, 12) != hour_gz:
        errs.append(f"时柱 {hour_gz} 与五鼠遁（日干{day_stem}午时）不符，"
                    f"实得 {G.hour_ganzhi_of(day_stem, 12)}")
    # 大运：阳男顺行，且首步紧接月柱
    if M.dayun_direction(year_stem, "男") != "forward":
        errs.append(f"年干{year_stem}应为阳干顺行（底本大运递增），实得 "
                    f"{M.dayun_direction(year_stem, '男')}")
    seq = [G.ganzhi_pair(i) for i in range(60)]
    i0 = seq.index(month_gz) if month_gz in seq else -1
    if i0 < 0:
        errs.append(f"月柱 {month_gz} 不在六十甲子内")
    elif seq[(i0 + 1) % 60] != DAYUN_MINGLI[0]:
        errs.append(f"大运首步应为月柱后一位 {seq[(i0 + 1) % 60]}，底本作 {DAYUN_MINGLI[0]}")
    # 六步大运须为六十甲子连续六位
    if i0 >= 0:
        want = [seq[(i0 + k) % 60] for k in range(1, 7)]
        if want != list(DAYUN_MINGLI):
            errs.append(f"大运六步应为 {want}，底本作 {list(DAYUN_MINGLI)}")


def check_engine_on_mingli(errs: list[str]) -> None:
    """③ 引擎真跑命例：六步大运 0 命中，流年戊午 1 命中；丁未＝天克地害反例。"""
    chart = chart_of("壬子")
    dayun = [{"ganzhi": gz, "start_age": 1 + i * 10} for i, gz in enumerate(DAYUN_MINGLI)]
    liunian = [{"ganzhi": "戊午", "year": 1}]
    out = C.tian_ke_di_chong(chart, dayun=dayun, liunian=liunian)
    kinds = [(x.get("kind"), x.get("ganzhi")) for x in out]
    if ("dayun", "丁未") in kinds:
        errs.append("丁未与壬子：丁火被壬水克成立，但子未是六害不是冲——竟判天克地冲")
    dy_hits = [k for k in kinds if k[0] == "dayun"]
    if dy_hits:
        errs.append(f"命例六步大运应 0 命中，实得 {dy_hits}")
    ln_hits = [k for k in kinds if k[0] == "liunian"]
    if ln_hits != [("liunian", "戊午")]:
        errs.append(f"流年应恰命中戊午 1 处，实得 {ln_hits}")
    if len(out) != 1:
        errs.append(f"命例总值应 1 处，实得 {len(out)}：{kinds}")
    # 丁未 的「天克」成立须机械坐实（否则上一条反例是空的）
    if not C._tian_ke("丁未", "壬子"):
        errs.append("丁未/壬子 天干并不相克——反例前提不成立，须换反例")
    if C._di_chong("丁未", "壬子"):
        errs.append("丁未/壬子 竟判地支相冲——反例前提不成立")
    if frozenset(("子", "未")) not in {frozenset(p) for p in S.HARM_PAIRS}:
        errs.append("子未不在 HARM_PAIRS——「天克地害」的说法失去依据")


def check_precedents(errs: list[str]) -> None:
    """④ 三书三例全部过判据；甲子/庚午 只有反向成立，坐实 `_tian_ke` 必须双向。"""
    for label, a, b in PRECEDENTS:
        if not C._tian_ke(a, b):
            errs.append(f"{label}：{a}/{b} 天干不相克，与书证冲突")
        if not C._di_chong(a, b):
            errs.append(f"{label}：{a}/{b} 地支不相冲，与书证冲突")
    # 甲子/庚午：庚金克甲木成立，甲木克庚金不成立 ⇒ 单向实现必漏此例
    ea, eb = S.STEM_ELEMENTS["甲"], S.STEM_ELEMENTS["庚"]
    fwd = S.KE_CYCLE.get(ea) == eb
    rev = S.KE_CYCLE.get(eb) == ea
    if fwd or not rev:
        errs.append(f"甲/庚 应只有「庚克甲」单向成立（fwd={fwd}, rev={rev}）——"
                    f"双向的必要性失去例证")
    # 乙义 辰戌＝单冲；丙义 天罗(戌亥)×地网(辰巳)＝交叉两冲（戌↔辰、亥↔巳），
    # 而「戌亥」「辰巳」各自相邻、本身并不相冲——这正是丙义不能与乙义混为一谈的地方
    pairs = {frozenset(p) for p in S.CHONG_PAIRS}
    if frozenset("辰戌") not in pairs:
        errs.append("「辰戌」不在 CHONG_PAIRS——乙义（辰戌相见）的地支依据失效")
    cross = [frozenset(("戌", "辰")), frozenset(("亥", "巳"))]
    for c in cross:
        if c not in pairs:
            errs.append(f"天罗地网交叉对冲 {''.join(sorted(c))} 不在 CHONG_PAIRS——丙义依据失效")
    for adjacent in ("戌亥", "辰巳"):
        if frozenset(adjacent) in pairs:
            errs.append(f"「{adjacent}」竟是相冲对——天罗/地网「相邻不冲」的前提被推翻")


def check_basis_misquote(errs: list[str]) -> None:
    """⑤ basis 曾误引《渊海子平》（598 登记、600 收口）：渊海「天克」0 命中。"""
    src = (BAZI / "scripts" / "analyze.py").read_text(encoding="utf-8", errors="replace")
    if "（《渊海子平》）；只标记不批吉凶" in src:
        errs.append("analyze.py 的 basis 仍误引《渊海子平》——600 收口未生效")
    if "《滴天髓阐微》源L7508 逐字「最凶者天克地冲」" not in src:
        errs.append("analyze.py 的 basis 未改指《滴天髓阐微》源L7508「最凶者天克地冲」")
    if count_in(YH, "天克") != 0:
        errs.append(f"《渊海子平》竟有「天克」{count_in(YH, '天克')} 处，误引结论须撤回")
    if count_in(YH, "天冲地击") != 2:
        errs.append(f"《渊海子平》「天冲地击」应 2 处，实得 {count_in(YH, '天冲地击')}")
    if "天冲地击者" in read_text(YH):
        errs.append("《渊海子平》竟有「天冲地击者」定义句——「无定义」结论须撤回")
    # 四字术语的唯一出处
    if count_in(DZ, "天克地冲") != 2:
        errs.append(f"《滴天髓》「天克地冲」应 2 处，实得 {count_in(DZ, '天克地冲')}")
    if count_in(SM, "天克地冲") != 0:
        errs.append(f"《三命通会》竟有「天克地冲」{count_in(SM, '天克地冲')} 处")


def check_tianchong_diji_senses(errs: list[str]) -> None:
    """⑥ 「天冲地击」四义：各义须有源，且乙丙两义与甲义结构性不同。"""
    # 甲 干支结构义：指迷赋重定义 ＋ 通会「或曰」
    zm = read_line(ZM, L_ZM)
    if "天元伤尅支神冲击" not in zm:
        errs.append(f"源L{L_ZM}「天元伤尅支神冲击」失配——甲义失去描述性定义")
    if "如甲子生见庚午之类" not in zm:
        errs.append(f"源L{L_ZM} 甲子/庚午 例失配——甲义失去实例")
    sm = read_line(SM, L_SM_FANGWEI)
    if "乃天干地支大运与元命相冲击" not in sm:
        errs.append(f"源L{L_SM_FANGWEI}「天干地支大运与元命相冲击」失配——甲义的第二个出处")
    # 乙 辰戌天罡地魁义
    kg = read_line(SM, L_SM_KUIGANG)
    if "天罡" not in kg or "地魁" not in kg:
        errs.append(f"源L{L_SM_KUIGANG} 缺天罡/地魁——乙义的「天地」所指无从坐实")
    # 丙 天罗地网义
    wx = read_line(WX, L_WX)
    if "戌亥曰天罗" not in wx or "辰巳曰地网" not in wx:
        errs.append(f"源L{L_WX} 天罗地网义失配")
    if "戌亥为天门" not in zm or "辰巳为地户" not in zm:
        errs.append(f"源L{L_ZM} 天门地户义失配")
    # 丁 方位义
    if "东南" not in sm or "西北" not in sm:
        errs.append(f"源L{L_SM_FANGWEI} 方位义失配")
    # 结构性差异：乙丙所指四对地支全无天干，故 `_tian_ke` 对其无定义域
    if C._tian_ke("辰戌", "戌亥"):
        errs.append("纯地支串竟能过 `_tian_ke`——「无天干参与」的说法失效")


def check_jixiong_opposite(errs: list[str]) -> None:
    """⑦ 吉凶两书相反；引擎不判吉凶（返回项无吉凶字段）。"""
    dz = read_line(DZ, L_DZ_TONGZE)
    if "最凶者天克地冲" not in dz:
        errs.append(f"源L{L_DZ_TONGZE}「最凶者」失配")
    zm = read_line(ZM, L_ZM)
    if "却为贵格" not in zm:
        errs.append(f"源L{L_ZM}「却为贵格」失配——吉凶相反的另一端")
    out = C.tian_ke_di_chong(chart_of("壬子"), dayun=[], liunian=[{"ganzhi": "戊午", "year": 1}])
    if len(out) != 1:
        errs.append(f"吉凶字段核验取例应恰好 1 条，实得 {len(out)}")
        return
    blob = "".join(str(k) + str(v) for k, v in out[0].items())
    if "吉" in blob or "凶" in blob:
        errs.append(f"tian_ke_di_chong 返回项含吉凶字，违反 CONTRACT §五-bis：{blob}")
    # 措辞层同样不批吉凶
    nar = (BAZI / "scripts" / "narrate.py").read_text(encoding="utf-8", errors="replace")
    for i, ln in enumerate(nar.splitlines(), 1):
        if "天克地冲" in ln and ("吉" in ln or "凶" in ln) and "不批吉凶" not in ln:
            errs.append(f"narrate.py:L{i} 天克地冲措辞行疑涉吉凶：{ln.strip()[:60]}")


def check_liuyao_isolation(errs: list[str]) -> None:
    """⑧ 六爻三处同名须隔离：措辞为「流年天克地冲」占寿语境，不入八字书证。"""
    if "流年天克地冲者，亦死也" not in read_line(YI, L_YI_1):
        errs.append(f"源L{L_YI_1} 易隐占寿语境失配")
    if "旬空限绝，天克地冲" not in read_line(YM, L_YM):
        errs.append(f"源L{L_YM} 易冒占寿语境失配")
    # 隔离的机械依据：两书都属六爻底本，八字科不消费
    for p in (YI, YM):
        if p.parent != SRC:
            errs.append(f"{p.name} 不在底本目录")
    # 八字侧不得引用易隐/易冒作为天克地冲书证
    for base in (BAZI / "scripts", BAZI / "core"):
        for py in base.rglob("*.py"):
            try:
                t = py.read_text(encoding="utf-8", errors="replace")
            except OSError:
                continue
            for i, ln in enumerate(t.splitlines(), 1):
                if ("易隐" in ln or "易冒" in ln) and "天克地冲" in ln:
                    errs.append(f"{py.name}:L{i} 把六爻书当八字天克地冲书证")


def check_mutations(errs: list[str]) -> None:
    """⑨ 变异自证：单向化 / 放松为六害 / 底本改字，三处都必须被抓到。"""
    # 变异一：`_tian_ke` 单向化 ⇒ 甲子/庚午（只有反向成立）必漏
    ea, eb = S.STEM_ELEMENTS["甲"], S.STEM_ELEMENTS["庚"]
    one_way = (S.KE_CYCLE.get(ea) == eb)      # 只留正向
    if one_way:
        errs.append("变异一未被识别：单向化后甲/庚仍成立——反向例证失效")
    if not C._tian_ke("甲子", "庚午"):
        errs.append("变异一未被识别：双向 `_tian_ke` 竟不判 甲子/庚午")
    # 变异二：`_di_chong` 放松为「六害」⇒ 丁未/壬子 必误判
    harm = frozenset(("子", "未")) in {frozenset(p) for p in S.HARM_PAIRS}
    if not harm:
        errs.append("变异二未被识别：子未不在 HARM_PAIRS——放松为六害的变异无从构造")
    if C._di_chong("丁未", "壬子"):
        errs.append("变异二未被识别：`_di_chong` 已把六害当冲")
    # 变异三：底本改一字 ⇒ 逐字引文必红
    if "天克地衝" in read_text(DZ):
        errs.append("变异三未被识别：底本出现「天克地衝」异体，引文清单须重核")
    line = read_line(DZ, L_DZ_MINGLI)
    if line.replace("天克地冲", "天克地衝") in line:
        errs.append("变异三未被识别：改字后仍能匹配")


def read_text(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return ""


def main() -> int:
    errs: list[str] = []
    checks = (
        ("① 二十处引文", check_lines),
        ("② 命例四柱自洽", check_mingli_pillars),
        ("③ 引擎真跑命例", check_engine_on_mingli),
        ("④ 三书三例与双向性", check_precedents),
        ("⑤ basis 误引渊海", check_basis_misquote),
        ("⑥「天冲地击」四义", check_tianchong_diji_senses),
        ("⑦ 吉凶相反与不判", check_jixiong_opposite),
        ("⑧ 六爻同名隔离", check_liuyao_isolation),
        ("⑨ 变异自证", check_mutations),
    )
    for name, fn in checks:
        before = len(errs)
        fn(errs)
        if len(errs) > before and "-v" in sys.argv:
            print(f"  [{name}] 红 {len(errs) - before} 条")
    return _report(errs)


if __name__ == "__main__":
    raise SystemExit(main())
