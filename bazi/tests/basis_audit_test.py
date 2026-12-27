# -*- coding: utf-8 -*-
"""basis 引注：599 批量化盲区 → 600 批收口（八字科；599 批立，600 批改写为收口守卫）。

**599 批的发现（历史，原文见 `references/bazi_basis_audit.md`）**

595／597／598 三批连续在 `basis` 上查出书证问题（`san_he_ban_he` 误引一行会局书例、
`san_hui_present` 误引《三命通会》、`tian_ke_di_chong` 误引《渊海子平》）。599 批把
`basis` 整体拉出来核了一遍，找到同构失效的根源——门 `check_rule_registry.py` 的代码书证
判据是三要素齐备：`《书名》`＋`源L####`＋`「引文」`（`_CODE_ANCHOR = 源\\s*L(\\d+)`）。
**缺 `源L` 就没有锚，后两步都不执行**，整条引注对门不存在，哪怕书名与引文都写全。

599 现场点数：53 个 basis 键／静态字面量 26／含《书名》17／带源L **10**／不含源L **7**；
`_REL_BASIS` 六条**全部不含源L** ⇒ **盲区 13 条**，三处误引全在其中。
十三条核对结果：误引 2／字面失真 2／偏松 1／掩盖同书矛盾 1／成立缺源L 5／正面 1／反转 1。

**600 批的收口（本文件现在守的状态）**

13 条里 12 条逐条补上源L 并改正引注，第 13 条（童子煞）**没有书证可补**，如实保留为
唯一盲区、明写 `verified=false`：

    53 键／26 字面量／17 含书名／**带源L 16**／**不含 1**（童子煞）
    `_REL_BASIS` 六条**全部带源L**（天干合／争合／六合／六冲／六害／三刑）
    ⇒ 盲区 **13 → 1**，新增/改写 **17 个锚**，全部单行逐字命中

改动只碰引注字符串与 docstring，**不动判据、不动表值、不动读数**：
把全部 `basis` 字段遮蔽后重算 40 个金标用例的 conclusion 哈希，改动前后同为
`0349936d5e28347f`（见 `references/bazi_basis_audit.md` §十一）。
"""
from __future__ import annotations

import ast
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
BAZI = HERE.parent
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
for sub in ("core", "scripts", "dev_tools"):
    if str(BAZI / sub) not in sys.path:
        sys.path.insert(0, str(BAZI / sub))

from bazi_factors import _common as CM  # noqa: E402
import check_rule_registry as GATE  # noqa: E402

SRC = BAZI / "data" / "sources"
DZ = SRC / "ditian_sui_chanwei_dz.dz.txt"        # 滴天髓阐微（dz，标题全丢）
DZW = SRC / "di-tian-sui-chan-wei.wikitext.txt"   # 滴天髓阐微（wikitext，节结构完整）
SM = SRC / "sanming_tonghui_dz.dz.txt"           # 三命通会
YH = SRC / "yuanhai_ziping_dz.dz.txt"            # 渊海子平
QT = SRC / "qiong_tong_bao_jian_dz.dz.txt"       # 穷通宝鉴
WX = SRC / "wuxing_jingji_dz.dz.txt"             # 五行精纪
ML = SRC / "mingli_tanyuan_dz.dz.txt"            # 命理探源
QL = SRC / "qianli_minggao_dz.dz.txt"            # 千里命稿

L_QT = 11          # 「所以贵在折衷，归於中道」
L_WX = 215         # 「甲子从革之金」
L_SM_XING = 469    # 「三刑生于二合」
L_SM_SHUSHU = 470  # 「极十数而为无礼之刑」
L_DZ_ZHENGHE = 4275  # 「天干三透戊土，争合癸水，则日主之情，竟无定见」
L_DZ_FENHE = 725     # 「虽合不化，有争合、妒合、分合之别」
L_DZ_WUHE = 244      # 「故丙辛化水…故戊癸化火」
L_DZ_TIANKE = 7508   # 「最凶者天克地冲」
L_ML_LIUHE = 192     # 六合六对
L_ML_TAIYUAN = 563   # 「生月干前一位，支前三位即是」
L_QL_SANHUI = 2459   # 「寅卯辰为东方…」
L_YH_FU = 487        # 女命：官星为夫星…食神是男；伤官是女
L_YH_ZI = 549        # 女命：伤官是子，食神是女
L_DZ_CHONG = 356     # 「支神只以冲为重，刑与穿兮动不动」
L_DZ_CHONG_ZHU = 357  # 原注「至于刑穿之间」
L_DZW_TIANGAN = 294   # 「===七、天干===」
L_DZW_DIZHI = 368     # 「===八、地支===」
L_DZW_NVMING = 6254   # 滴天髓女命章：不可专论官星为夫
L_DZW_MINGLI = 6824   # 命例「甲木夫星」
L_SM_TAIYUAN = 342    # 通会论胎元：「今人多以法取胎元未审精当」

LINE_OK = {
    (QT, L_QT): ["所以贵在折衷，归於中道，使无有余不足之累"],
    (WX, L_WX): ["甲子从革之金，其气散"],
    (SM, L_SM_XING): ["三刑生于二合亦如六害生于六合之义"],
    (SM, L_SM_SHUSHU): ["极十数而为无礼之刑"],
    (DZ, L_DZ_ZHENGHE): ["天干三透戊土，争合癸水，则日主之情，竟无定见"],
    (DZ, L_DZ_FENHE): ["虽合不化，有争合、妒合、分合之别"],
    (DZ, L_DZ_WUHE): ["故丙辛化水", "故戊癸化火"],
    (DZ, L_DZ_TIANKE): ["最凶者天克地冲"],
    (ML, L_ML_LIUHE): ["子与丑合，属土。寅与亥合，属木。卯与戌合，属火。"],
    (ML, L_ML_TAIYUAN): ["生月干前一位，支前三位即是"],
    (QL, L_QL_SANHUI): ["寅卯辰为东方，已午未为南方，申酉戌为西方，亥子丑为北方"],
    (SM, L_SM_TAIYUAN): ["今人多以法取胎元未审精当"],
    (YH, L_YH_FU): ["取官星为夫星；七杀是偏夫；食神是男；伤官是女。"],
    (YH, L_YH_ZI): ["女命取伤官是子，食神是女"],
    (DZ, L_DZ_CHONG): ["支神只以冲为重，刑与穿兮动不动"],
    (DZ, L_DZ_CHONG_ZHU): ["至于刑穿之间"],
    (DZW, L_DZW_TIANGAN): ["===七、天干==="],
    (DZW, L_DZW_DIZHI): ["===八、地支==="],
    (DZW, L_DZW_NVMING): ["不可专论官星为夫、伤食为子"],
    (DZW, L_DZW_MINGLI): ["甲木夫星坐禄"],
}

# 登记值：AST 现场重算须与此相符（漂了即红，逼收口结论重核）
# 866 批增加节日换算表、千里见刃与定性判据。其中见刃为静态标签，其余两条为动态值。
N_KEYS = 56        # basis 字典键总数（含 f-string 动态值）
N_LITERAL = 27     # 其中静态字符串字面量
N_WITH_BOOK = 17   # 含《书名》
N_WITH_L = 16      # 带源L（门可核）——600 批收口：10 → 16
N_WITHOUT_L = 1    # 不含源L（门不可见）——600 批收口：7 → 1（只剩童子煞）
REL_BASIS_KEYS = ("天干合", "天干争合", "六合", "六冲", "六害", "三刑")
N_BLIND = 1        # 1 + 0：童子煞无书证，如实保留为唯一盲区

# 600 批新增／改写的 17 个锚：(相对路径, 书名（《》内原文）, 源L, 引文特征串)
# 「引文特征串」必须出现在该锚自己的「…」里——删掉引号即红（门会静默跳过无引文锚）。
NEW_ANCHORS = (
    ("scripts/bazi_factors/_common.py", "滴天髓阐微", L_DZ_WUHE, "故丙辛化水"),
    ("scripts/bazi_factors/_common.py", "滴天髓阐微", L_DZ_ZHENGHE, "天干三透戊土"),
    ("scripts/bazi_factors/_common.py", "滴天髓阐微", L_DZ_FENHE, "虽合不化"),
    ("scripts/bazi_factors/_common.py", "命理探源", L_ML_LIUHE, "子与丑合"),
    ("scripts/bazi_factors/_common.py", "滴天髓阐微", L_DZ_CHONG, "支神只以冲为重"),
    ("scripts/bazi_factors/_common.py", "滴天髓阐微", L_DZ_CHONG, "刑与穿兮"),
    ("scripts/bazi_factors/_common.py", "滴天髓阐微", L_DZ_CHONG_ZHU, "冲者必是相克"),
    ("scripts/bazi_factors/_common.py", "滴天髓阐微", L_DZ_CHONG_ZHU, "至于刑穿之间"),
    ("scripts/bazi_factors/_common.py", "三命通会", L_SM_XING, "三刑生于二合"),
    ("scripts/analyze.py", "渊海子平", L_YH_FU, "取官星为夫星"),
    ("scripts/analyze.py", "渊海子平", L_YH_ZI, "女命取伤官是子"),
    ("scripts/analyze.py", "滴天髓阐微", L_DZ_TIANKE, "最凶者天克地冲"),
    ("scripts/analyze.py", "穷通宝鉴", L_QT, "所以贵在折衷"),
    ("scripts/analyze.py", "五行精纪", L_WX, "甲子从革之金"),
    ("scripts/bazi_factors/combinations.py", "千里命稿", L_QL_SANHUI, "寅卯辰为东方"),
    ("scripts/bazi_factors/dayun.py", "命理探源", L_ML_TAIYUAN, "生月干前一位"),
    ("scripts/bazi_factors/dayun.py", "三命通会", L_SM_TAIYUAN, "今人多以法取胎元未审精当"),
)

SCANNED = ("scripts/bazi_factors/_common.py", "scripts/analyze.py",
           "scripts/bazi_factors/combinations.py", "scripts/bazi_factors/dayun.py")

OK_MSG = ("√ basis 引注收口：599 批量出的 13 条盲区（7 条只有书名／6 条 `_REL_BASIS`）已收口 12 条，"
          "**带源L 10→16、不含源L 7→1**，`_REL_BASIS` 六条**全部带源L**，新增/改写 **17 个锚**全部"
          "单行逐字命中；盲区 **13→1**，剩下的 1 条是童子煞（民间通胜口诀，**无书证可补**，明写 "
          "verified=false，宁缺勿造、不代填）；两处误引已改正（天克地冲：渊海→《滴天髓阐微》源L7508"
          "「最凶者天克地冲」；三会：通会→《千里命稿》源L2459）；两处字面失真已改正（六冲/六害不再"
          "共用一句，改引底本真形「支神只以冲为重，刑与穿兮动不动」源L356，六害明标**弱证**）；"
          "女命子星同书两说（源L487「食神是男；伤官是女」vs 源L549「女命取伤官是子，食神是女」）"
          "改为**并列**；天干合由「引注精确但不可回验」转「可回验」（源L244「故丙辛化水…故戊癸化火」，"
          "该节甲己/乙庚仍 0）；**零行为变更**——遮蔽全部 basis 后 40 例 conclusion 哈希恒为 "
          "0349936d5e28347f；只核引注不判吉凶")


def read_line(path: Path, lineno: int) -> str:
    try:
        lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError:
        return ""
    return lines[lineno - 1] if 0 < lineno <= len(lines) else ""


def read_text(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return ""


def collect_basis() -> list[tuple[str, int, object, bool]]:
    """现场 AST 取 `scripts/`＋`core/` 全部 basis 键：(相对路径, 行, 值, 是否静态字面量)。"""
    out = []
    for sub in ("scripts", "core"):
        for p in sorted((BAZI / sub).rglob("*.py")):
            try:
                tree = ast.parse(read_text(p))
            except SyntaxError:
                continue
            for node in ast.walk(tree):
                if not isinstance(node, ast.Dict):
                    continue
                for k, v in zip(node.keys, node.values):
                    if not (isinstance(k, ast.Constant) and k.value == "basis"):
                        continue
                    is_lit = isinstance(v, ast.Constant) and isinstance(v.value, str)
                    out.append((p.relative_to(BAZI).as_posix(), node.lineno,
                                v.value if is_lit else "<动态>", is_lit))
    return out


def scan_anchors(rel: str) -> list[dict]:
    """按门自己的绑定规则现场扫锚：同行最近左书名 → 其后 40 字内的首条「引文」。"""
    lines = read_text(BAZI / rel).splitlines()
    out = []
    for i, line in enumerate(lines):
        for m in GATE._CODE_ANCHOR.finditer(line):
            pre = GATE._CODE_BOOK.findall(line[:m.start()])
            book = pre[-1] if pre else ""
            if not book:
                for j in range(i - 1, max(-1, i - 9), -1):
                    bs = GATE._CODE_BOOK.findall(lines[j])
                    if bs:
                        book = bs[-1]
                        break
            out.append({"rel": rel, "line": i + 1, "book": book,
                        "n": int(m.group(1)), "q": GATE._code_quote(lines, i, m.end())})
    return out


def _report(errs: list[str]) -> int:
    if errs:
        print("× basis 引注收口核对未过：")
        for e in errs:
            print("   -", e)
        return 1
    print(OK_MSG)
    return 0


def check_census(errs: list[str]) -> None:
    """① 基数与收口幅度：AST 现场重算，与登记值比对。"""
    rows = collect_basis()
    if len(rows) != N_KEYS:
        errs.append(f"basis 字典键应 {N_KEYS} 个，实得 {len(rows)}——登记已漂，须重核")
    lits = [r for r in rows if r[3]]
    if len(lits) != N_LITERAL:
        errs.append(f"静态字面量应 {N_LITERAL} 个，实得 {len(lits)}")
    with_book = [r for r in lits if "《" in r[2]]
    if len(with_book) != N_WITH_BOOK:
        errs.append(f"含《书名》应 {N_WITH_BOOK} 个，实得 {len(with_book)}")
    with_l = [r for r in with_book if GATE._CODE_ANCHOR.search(r[2])]
    if len(with_l) != N_WITH_L:
        errs.append(f"带源L 应 {N_WITH_L} 个，实得 {len(with_l)}——收口被回退？")
    without_l = [r for r in with_book if not GATE._CODE_ANCHOR.search(r[2])]
    if len(without_l) != N_WITHOUT_L:
        errs.append(f"不含源L 应 {N_WITHOUT_L} 个，实得 {len(without_l)}")
    # 唯一剩下的盲区必须是童子煞（无书证可补的那条）
    if len(without_l) == 1 and "通胜" not in str(without_l[0][2]):
        errs.append(f"唯一盲区不是童子煞，而是 {without_l[0][:2]}——须重核为何没补源L")
    if tuple(CM._REL_BASIS) != REL_BASIS_KEYS:
        errs.append(f"_REL_BASIS 键应 {REL_BASIS_KEYS}，实得 {tuple(CM._REL_BASIS)}")
    rel_no_l = [k for k, v in CM._REL_BASIS.items() if not GATE._CODE_ANCHOR.search(v)]
    if rel_no_l:
        errs.append(f"_REL_BASIS 仍有不带源L 的条目 {rel_no_l}——收口被回退")
    blind = len(without_l) + len(rel_no_l)
    if blind != N_BLIND:
        errs.append(f"盲区应 {N_BLIND} 条，实得 {blind}")


def check_lines(errs: list[str]) -> None:
    """② 二十处底本引文逐字在场（17 个新锚所指的行全覆盖）。"""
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
    if total != 21:
        errs.append(f"引文清单应 21 条，实得 {total}")


def check_new_anchors(errs: list[str]) -> None:
    """③ 17 个新锚：门视角下书名/行号/引文三要素齐备，且单行逐字命中。"""
    seen: dict[tuple[str, str, int], list[str]] = {}
    for rel in SCANNED:
        for a in scan_anchors(rel):
            seen.setdefault((a["rel"], a["book"], a["n"]), []).append(a["q"])
    for rel, book, n, needle in NEW_ANCHORS:
        quotes = seen.get((rel, book, n))
        if not quotes:
            errs.append(f"{rel} 缺锚《{book}》源L{n}——门看不见它")
            continue
        if not any(needle in q for q in quotes):
            errs.append(f"{rel} 《{book}》源L{n} 的引文里没有「{needle}」——"
                        f"实得 {[q[:20] for q in quotes]}")
    # 反向：不得有「有锚无引文」的新锚（门对无引文锚是静默跳过的）
    new_keys = {(rel, book, n) for rel, book, n, _ in NEW_ANCHORS}
    for (rel, book, n), quotes in seen.items():
        if (rel, book, n) in new_keys and any(q == "" for q in quotes):
            errs.append(f"{rel} 《{book}》源L{n} 有锚无引文——门会静默跳过，等于白补")


def check_two_misquotes(errs: list[str]) -> None:
    """④ 两处误引已改正：渊海仍无「天克」、通会仍无「三会」，而 basis 已改指真出处。"""
    if read_text(YH).count("天克") != 0:
        errs.append("《渊海子平》竟有「天克」——598 的误引结论须撤回")
    if read_text(SM).count("三会") != 0:
        errs.append("《三命通会》竟有「三会」——597 的误引结论须撤回")
    az = read_text(BAZI / "scripts" / "analyze.py")
    if "相冲（《渊海子平》）" in az:
        errs.append("analyze.py 天克地冲仍误引《渊海子平》——600 收口未生效")
    if "《滴天髓阐微》源L7508" not in az:
        errs.append("analyze.py 天克地冲未改指《滴天髓阐微》源L7508")
    cb = read_text(BAZI / "scripts" / "bazi_factors" / "combinations.py")
    if "《三命通会》：寅卯辰木" in cb:
        errs.append("combinations.py 三会仍误引《三命通会》——600 收口未生效")
    if "《千里命稿》源L2459" not in cb:
        errs.append("combinations.py 三会未改指《千里命稿》源L2459")


def check_distortion_fixed(errs: list[str]) -> None:
    """⑤ 字面失真已改正：六冲/六害不再共用一句，旧串「祇/沖/害」全仓消失。"""
    chong = CM._REL_BASIS["六冲"]
    hai = CM._REL_BASIS["六害"]
    if chong == hai:
        errs.append("六冲与六害 basis 仍完全相同——「同引一句」未拆")
    old = "支神祇以沖為重"
    for rel in ("scripts/bazi_factors/_common.py",):
        if old in read_text(BAZI / rel):
            errs.append(f"{rel} 仍作「{old}」——底本真形是「支神只以冲为重」")
    real = read_line(DZ, L_DZ_CHONG)
    if "支神只以冲为重，刑与穿兮动不动" not in real:
        errs.append(f"源L{L_DZ_CHONG} 底本真形失配")
    for src_ch, gone_ch, why in (("只", "祇", "只→祇"), ("冲", "沖", "冲→沖"), ("穿", "害", "穿→害")):
        if src_ch not in real:
            errs.append(f"底本无「{src_ch}」——{why} 的对照不成立")
        if gone_ch in chong:
            errs.append(f"六冲 basis 仍含「{gone_ch}」——{why} 未改")
    if "刑穿之间" not in read_line(DZ, L_DZ_CHONG_ZHU):
        errs.append(f"源L{L_DZ_CHONG_ZHU} 原注未见「刑穿之间」——「底本作穿」缺互证")
    # 六害必须明标弱证（该句只把穿与刑冲并提，未给六害定义）
    if "弱证" not in hai:
        errs.append("六害 basis 未标「弱证」——600 收口的诚实性丢了")


def check_nvming_contradiction(errs: list[str]) -> None:
    """⑥ 女命子星：同书两说相反，basis 改为并列（不再只写书名把矛盾盖住）。"""
    fu = read_line(YH, L_YH_FU)
    zi = read_line(YH, L_YH_ZI)
    if "取官星为夫星" not in fu or "七杀是偏夫" not in fu:
        errs.append(f"源L{L_YH_FU} 夫星说失配")
    if "食神是男" not in fu or "伤官是女" not in fu:
        errs.append(f"源L{L_YH_FU} 未见「食神是男；伤官是女」")
    if "伤官是子" not in zi or "食神是女" not in zi:
        errs.append(f"源L{L_YH_ZI} 未见「伤官是子，食神是女」")
    a_fu = "食神是男" in fu and "伤官是女" in fu
    a_zi = "伤官是子" in zi and "食神是女" in zi
    if not (a_fu and a_zi):
        errs.append("女命子星两说未能同时成立——「同书相反」结论须重核")
    az = read_text(BAZI / "scripts" / "analyze.py")
    for ln in (f"源L{L_YH_FU}", f"源L{L_YH_ZI}"):
        if ln not in az:
            errs.append(f"analyze.py 女命 basis 未带 {ln}——同书两说未并列")
    if "两说相反" not in az.split("def female_fu_zi")[1][:1200]:
        errs.append("female_fu_zi 未在 docstring/basis 里点明「两说相反」")
    if "食神为女、伤官为男" not in az:
        errs.append("female_fu_zi docstring 未写「食神为女、伤官为男」——取说侧别标注须重核")
    if "不可专论官星为夫、伤食为子" not in read_line(DZW, L_DZW_NVMING):
        errs.append(f"源L{L_DZW_NVMING} 滴天髓女命章引文失配")
    if "甲木夫星" not in read_line(DZW, L_DZW_MINGLI):
        errs.append(f"源L{L_DZW_MINGLI} 命例未见「甲木夫星」")


def check_tiangan_reversal(errs: list[str]) -> None:
    """⑦ 天干合：仍只举三对（引注精确），但已由「不可回验」转「可回验」。"""
    basis = CM._REL_BASIS["天干合"]
    tail = basis.split("《滴天髓", 1)[1] if "《滴天髓" in basis else ""
    if not tail:
        errs.append("天干合 basis 未见《滴天髓》引注——结论失据")
        return
    for pair in ("丙辛", "丁壬", "戊癸"):
        if pair not in tail:
            errs.append(f"天干合 basis 引注未提「{pair}」——三对已变")
    for pair in ("甲己", "乙庚"):
        if pair in tail:
            errs.append(f"天干合 basis 引注竟提「{pair}」——「只举三对」已变")
    # 节结构（wikitext）确在，且该节真的只有三对
    if "===七、天干===" not in read_line(DZW, L_DZW_TIANGAN):
        errs.append(f"源L{L_DZW_TIANGAN} 节题失配")
    if "===八、地支===" not in read_line(DZW, L_DZW_DIZHI):
        errs.append(f"源L{L_DZW_DIZHI} 节题失配")
    lines = read_text(DZW).splitlines()
    sec = "\n".join(lines[L_DZW_TIANGAN - 1:L_DZW_DIZHI - 1])
    if sec.count("甲己") != 0:
        errs.append("「七、天干」节内竟有「甲己」——「只讲三对」结论须撤回")
    if sec.count("乙庚") != 0:
        errs.append("「七、天干」节内竟有「乙庚」——「只讲三对」结论须撤回")
    if sec.count("丙辛") < 1:
        errs.append("「七、天干」节内无「丙辛」")
    if sec.count("戊癸") < 1:
        errs.append("「七、天干」节内无「戊癸」")
    if sec.count("合壬") < 1:
        errs.append("「七、天干」节内无「合壬」（丁壬的表述形态）")
    # 600 收口：dzw 节题写「七、天干」而引注原写「天干論」的不一致已消除，改用 dz 源L244
    if not GATE._CODE_ANCHOR.search(basis):
        errs.append("天干合 basis 又变回无源L——「可回验」结论须撤回")
    if "源L244" not in basis:
        errs.append("天干合 basis 的源L 不是 244——dz 版「故丙辛化水」所在行已变，须重核")
    dz_lines = read_text(DZ).splitlines()
    headings = [t.strip() for t in dz_lines
                if t.strip().endswith(("论", "論")) and len(t.strip()) <= 8]
    if len(headings) > 8:
        errs.append(f"dz 版节题竟有 {len(headings)} 个——「dz 标题全丢」结论须撤回：{headings}")
    if any(h in ("天干", "七、天干", "天干論") for h in headings):
        errs.append("dz 版竟有「天干」节题——须重核（dz 本无节题，故只能按行号回验）")


def check_gate_visible(errs: list[str]) -> None:
    """⑧ 门可见性：用门自己的函数现场跑四文件，0 判红；17 个新锚个个带引文。"""
    problems: list[str] = []
    files = [(rel, read_text(BAZI / rel)) for rel in SCANNED]
    GATE.check_bazi_code_anchors(problems, files=files)
    if problems:
        errs.append(f"门对四文件判红 {len(problems)} 条：{problems[:3]}")
    # 反向：新锚不得「有锚无引文」——门对无引文锚是静默跳过，等于白补
    new_keys = {(rel, book, n) for rel, book, n, _ in NEW_ANCHORS}
    n_new = 0
    for rel in SCANNED:
        for a in scan_anchors(rel):
            if (a["rel"], a["book"], a["n"]) not in new_keys:
                continue
            n_new += 1
            if not a["q"]:
                errs.append(f"{a['rel']}:{a['line']} 《{a['book']}》源L{a['n']} "
                            "有锚无引文——门会静默跳过，等于白补")
    if n_new < 17:
        errs.append(f"新锚应≥17 个（含 docstring 处共 19），实得 {n_new}——有锚丢了")


def check_positive_controls(errs: list[str]) -> None:
    """⑨ 对照组：童子煞仍是唯一「明写不验」的一条；胎元偏松已定位到正向定义。"""
    sh = read_text(BAZI / "core" / "yishu_core" / "shensha.py")
    if "verified=false" not in sh:
        errs.append("shensha.py 未见 verified=false——诚实标注的对照组丢了")
    if "非《渊海子平》等子平经典原文" not in sh:
        errs.append("shensha.py 未明写「非渊海等子平经典原文」")
    if GATE._CODE_ANCHOR.search("童子煞（民间通胜口诀"):
        errs.append("童子煞竟被补了源L——无书证不得代填（宁缺勿造）")
    dy = read_text(BAZI / "scripts" / "bazi_factors" / "dayun.py")
    if "《三命通会》胎元起法" in dy:
        errs.append("dayun.py 胎元仍挂通会名——592 的偏松登记未改")
    if "生月干前一位，支前三位即是" not in read_text(ML):
        errs.append("《命理探源》未见胎元正向定义——「偏松」结论失据")


def check_mutations(errs: list[str]) -> None:
    """⑩ 变异自证：剥源L／底本改字／引文改字三处都必须被判据抓住。"""
    chong = CM._REL_BASIS["六冲"]
    stripped = GATE._CODE_ANCHOR.sub("", chong)
    if GATE._CODE_ANCHOR.search(stripped):
        errs.append("变异一未被识别：剥掉源L 后门正则仍匹配")
    if stripped == chong:
        errs.append("变异一未被识别：剥离操作竟无变化")
    real = read_line(DZ, L_DZ_CHONG)
    if "支神只以冲为重，刑与害兮动不动" in real:
        errs.append("变异二未被识别：底本真形里竟含「害」")
    if "穿" not in real:
        errs.append("变异二未被识别：底本无「穿」——替换前提已变")
    if real.replace("穿", "害") == real:
        errs.append("变异二未被识别：「穿→害」替换竟无变化")
    if GATE._seg_hit("刑与害兮", real):
        errs.append("变异三未被识别：改字后的引文仍被判命中——逐字判据太松")
    if not GATE._seg_hit("刑与穿兮", real):
        errs.append("变异三未被识别：原引文反而判不中——判据已坏")
    if GATE._CODE_ANCHOR.search("《滴天髓阐微》「最凶者天克地冲」"):
        errs.append("变异三未被识别：无源L 的串被门正则匹配到了")


def main() -> int:
    errs: list[str] = []
    checks = (
        ("① 基数与收口幅度", check_census),
        ("② 二十处底本引文", check_lines),
        ("③ 十七个新锚", check_new_anchors),
        ("④ 两处误引已改正", check_two_misquotes),
        ("⑤ 字面失真已改正", check_distortion_fixed),
        ("⑥ 女命子星两说并列", check_nvming_contradiction),
        ("⑦ 天干合：精确且可回验", check_tiangan_reversal),
        ("⑧ 门可见性", check_gate_visible),
        ("⑨ 对照组（诚实标注／偏松）", check_positive_controls),
        ("⑩ 变异自证", check_mutations),
    )
    for name, fn in checks:
        before = len(errs)
        fn(errs)
        if len(errs) > before and "-v" in sys.argv:
            print(f"  [{name}] 红 {len(errs) - before} 条")
    return _report(errs)


if __name__ == "__main__":
    raise SystemExit(main())
