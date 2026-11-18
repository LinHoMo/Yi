# -*- coding: utf-8 -*-
"""干支位次（紧贴／间隔／远隔）与冲合刑害取舍 —— 引擎零位次维度登记
   ＋ 595 批「半合须含中神」得底本明文补证（八字科，596 批立）。

`bazi_factors.combinations.pillar_relations` 对四柱做两两穷举：

    for i, a in enumerate(PILLAR_ORDER):
        for b in PILLAR_ORDER[i + 1:]:
            ...
            if sa and sb and stems_wuhe(sa, sb):   → 天干合
            kind = 六合 / 六冲 / 六害              → 地支关系

——**没有任何位置概念**。年干与时干隔两柱，和年干与月干紧贴，出的是同一个标签，只有
`positions` 不同。而《千里命稿》把「紧贴／间隔／远隔」当**裁定条件**用：隔位不合、间隔不冲、
不紧贴不作冲论、相害间隔不以害论，并给了冲合刑害的五级力量偏序。

**① 595 批补证（本批的意外收获，按「宁缺勿造」补回）**
《千里命稿》源L2465 逐对点名了「有旺支的 8 对」与「无旺支的 4 对」：
    「若亥卯、卯未、已酉、酉丑、寅午、午戌、申子、子辰，虽只两支相合，因有旺支，其力非轻，
      仅稍逊三支全合而已。若亥未、已丑、寅戌、申辰、亦两支相合，因无旺支，其力最弱，
      几无合意也。」
这 8 对正是 595 批由 `SAN_HE_GROUPS` 派生的「含中神 8 对」，4 对正是「生墓 4 对」；
「几无合意」正是引擎的「不判半合」。595 当时写的是「底本没有一句『半合须含中神』这样的话
——本批不假造这条明文」；现在明文找到了，本批把它补回：**595 的结论由归纳性支持升级为
逐对明文点名，且底本与引擎逐对相等。**（该节把三合叫「局合」、把半合叫「两支相合」。）

**② 位次枚举（结构层）**
C(4,2)=6 对柱位，按相隔柱数分三档：紧贴 3 对（年月·月日·日时）／隔一柱 2 对（年日·月时）／
隔二柱 1 对（年时）。`congrge.py` 的 `_ADJ` 恰等于紧贴三对，但它是 `_from_judge` 的**局部
变量**，只服务「紧贴之冲拔根」一处（源L1848 一系）；`combinations.py` 里零命中。

**③ 零位次维度（本批否定结论）**
同一组干支轮换柱位，`pillar_relations` 输出的标签**类型集合完全不变**。八个书例实测，
引擎对底本判「不能冲／不作冲论／远隔而不冲」的六冲**照样判冲**，对「间隔不合」的天干合
**照样判合**，对「六冲大于六合故作冲论」的**三条并列齐出**——6/6 未采纳底本的位次裁定。

这**不是引擎判错**，是层次不同：引擎给的是**关系候选集**（「这两支在六冲表里」），
底本给的是**位次裁定后的定案**（「隔了辰，不能冲」）。但引擎缺位次维度，下游拿不到裁定
所需的全部信息——`congrge.py` 自己就在用 `_ADJ` 临时补这一维，属同仓两套口径。

**边界**：只核结构与位次，不判吉凶（CONTRACT §五-bis）；**不补实现、不改判据**——补位次
过滤会改读数并漂 golden，且源L2497「本身力量…既占优势，则作合而不作冲」需要力度模型，
超出结构层。main() 式。
"""
from __future__ import annotations

import itertools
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

from yishu_core import symbols as S  # noqa: E402
from bazi_factors.combinations import pillar_relations  # noqa: E402

QL = BAZI / "data" / "sources" / "qianli_minggao_dz.dz.txt"
COMB = BAZI / "scripts" / "bazi_factors" / "combinations.py"
CONG = BAZI / "scripts" / "bazi_factors" / "congrge.py"
SCRIPTS = BAZI / "scripts"
CORE = BAZI / "core"

BR = "子丑寅卯辰巳午未申酉戌亥"
ELEMS4 = ("水", "木", "火", "金")

# —— 通则在底本的行号（命中即用；漂移先红）——
L_WANG = 2465        # 局合旺支：8 对有旺支 / 4 对无旺支
L_LIUHE_JIN = 2467   # 六合以紧贴则合，间隔一位或二位即不能合
L_HAI_JIAN = 2489    # 两支相害，地位间隔，不以害论
L_BING_JIN = 2492    # 紧贴者为有力
L_ORDER = 2493       # 方合>局合>六冲>六合>刑害
L_JUHE_A = 2494      # 旺支逢冲：紧贴→冲，间隔→局合
L_JUHE_B = 2495      # 非旺支逢冲，虽紧贴亦不以冲论
L_BENSHEN = 2497     # 本身力量可翻转排序

LINE_OK = {
    L_WANG: "因有旺支，其力非轻",
    L_LIUHE_JIN: "六合以紧贴则合，间隔一位或二位，即不能合",
    L_HAI_JIAN: "两支相害，地位间隔，不以害论",
    L_BING_JIN: "刑冲合害并见，以紧贴者为有力",
    L_ORDER: "六冲之力，大于六合",
    L_JUHE_A: "旺支逢冲而紧贴，以冲论",
    L_JUHE_B: "非旺支逢冲，虽紧贴，亦不以冲论",
    L_BENSHEN: "既占优势，则作合而不作冲矣",
}

# —— 八个书例：(命局行, 批注行, 四柱, 底本裁定的关键字, 底本否定的标签类型, 引擎现值) ——
# negated=None 表示底本没有否定任何一类标签（引擎与底本不冲突）。
CASES = [
    (2504, 2505, ("庚申", "乙酉", "乙卯", "丁丑"), "酉丑隔位而不合", None,
     [("天干合", "年月"), ("天干合", "年日"), ("六冲", "月日"), ("天干争合", "年日月")]),
    (2506, 2507, ("庚午", "乙酉", "庚辰", "己卯"), "卯酉间辰，故不能冲", "六冲",
     [("天干合", "年月"), ("天干合", "月日"), ("六合", "月日"), ("六冲", "月时"),
      ("六害", "日时"), ("天干争合", "月年日")]),
    (2512, 2513, ("庚午", "壬午", "甲申", "甲子"), "庚甲间隔，以生论", None,
     [("六冲", "年时"), ("六冲", "月时"), ("三刑", "")]),
    (2517, 2518, ("乙未", "庚辰", "甲寅", "乙丑"), "丑未远隔而不冲", "六冲",
     [("天干合", "年月"), ("六冲", "年时"), ("天干合", "月时"), ("天干争合", "月年时")]),
    (2519, 2520, ("乙亥", "己卯", "辛未", "丁酉"), "不紧贴，不作冲论", "六冲",
     [("六冲", "月时")]),
    (2523, 2524, ("甲子", "丁丑", "壬午", "甲辰"), "子午间隔，作合不作冲", "六冲",
     [("六合", "年月"), ("六冲", "年日"), ("天干合", "月日"), ("六害", "月日")]),
    (2527, 2528, ("丙辰", "丙申", "壬子", "辛丑"), "丙辛间隔不合", "天干合",
     [("天干合", "年时"), ("天干合", "月时"), ("六合", "日时"), ("天干争合", "时年月")]),
    (2529, 2530, ("丙子", "辛丑", "乙未", "壬午"), "六冲之力，大于六合故作丑未冲论", "六合",
     [("天干合", "年月"), ("六合", "年月"), ("六害", "年日"), ("六冲", "年时"),
      ("六冲", "月日"), ("六害", "月时"), ("六合", "日时")]),
]

# 五级力量偏序（源L2493）：方合 > 局合 > 六冲 > 六合 > 刑害
ORDER_CHAIN = ["方合", "局合", "六冲", "六合", "刑害"]
ORDER_RE = re.compile(r"([方局六刑][合冲害])之力[，。]?大于([方局六刑][合冲害])")

OK_MSG = ("√ 干支位次：595「须含中神」得底本明文补证——源L2465 逐对点名 8 对有旺支"
          "（亥卯·卯未·巳酉·酉丑·寅午·午戌·申子·子辰，「其力非轻」）与 4 对无旺支"
          "（亥未·巳丑·寅戌·申辰，「几无合意」），与本仓派生枚举逐对相等、与引擎判/不判"
          "一一对应；位次枚举 C(4,2)=6 分三档（紧贴 3/隔一 2/隔二 1），`_ADJ` 恰等于紧贴三对"
          "但只在 `congrge.py` 局部；`pillar_relations` 零位次维度——同干支轮换柱位标签类型集合"
          "不变，8 书例中 6 例未采纳底本裁定（不能冲/不作冲论/远隔不冲照样判冲、间隔不合照样判合、"
          "冲合取舍并列齐出）；源L2493 五级偏序方合>局合>六冲>六合>刑害引擎无此序；"
          "登记不改内核（补位次过滤会改读数并漂 golden）（只核结构不判吉凶）")


def read_line(path: Path, lineno: int) -> str:
    try:
        lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError:
        return ""
    return lines[lineno - 1] if 0 < lineno <= len(lines) else ""


def split_gz(gz: str) -> dict:
    return {"stem": gz[0], "branch": gz[1]}


def norm_branch_ocr(s: str) -> str:
    """该节 OCR 用「已」「己」代「巳」（「已酉」=巳酉、「己酉丑」=巳酉丑），支对语境统一归一。"""
    return s.replace("已", "巳").replace("己", "巳")


def norm_ming_ocr(s: str) -> str:
    """四柱八字串的 OCR 归一：奇位（0-based 偶数）为干，「已」→「己」；偶位为支，「已」→「巳」。"""
    out = []
    for i, ch in enumerate(s):
        if ch == "已":
            out.append("己" if i % 2 == 0 else "巳")
        else:
            out.append(ch)
    return "".join(out)


def rel_view(pillars: dict) -> list[tuple[str, str]]:
    return [(r["type"], "".join(r["positions"])) for r in pillar_relations({"pillars": pillars})]


def rel_types(pillars: dict) -> set[str]:
    return {r["type"] for r in pillar_relations({"pillars": pillars})}


def _report(errs: list[str]) -> int:
    if errs:
        print("× 干支位次核验未过：")
        for e in errs:
            print("   -", e)
        return 1
    print(OK_MSG)
    return 0


def check_lines(errs: list[str]) -> None:
    """① 八条通则逐字在场，否则后续断言作废。"""
    for ln, needle in LINE_OK.items():
        line = read_line(QL, ln)
        if not line:
            errs.append(f"千里命稿 源L{ln} 读不到")
            continue
        if needle not in line:
            errs.append(f"千里命稿 源L{ln} 逐字失配，期望含「{needle}」")


def check_595_backfill(errs: list[str]) -> None:
    """② 595 补证：源L2465 逐对点名 8+4，与派生枚举逐对相等，且与引擎判/不判一一对应。"""
    line = read_line(QL, L_WANG)
    if not line:
        errs.append(f"千里命稿 源L{L_WANG} 读不到，595 补证无从核")
        return
    # 底本点名的 8 对（有旺支）与 4 对（无旺支），逐对现场解析。
    # 该行恰有两个「若」：第一个引 8 对清单、第二个引 4 对清单；此前半段是「亥卯未，卯为旺支」
    # 一类局名，若一并解析会把「亥卯未」拆成「亥卯」「卯未」两组假对子。
    norm = norm_branch_ocr(line)
    segs = norm.split("若")
    if len(segs) < 3:
        errs.append(f"源L{L_WANG} 未按两个「若」分出两段清单")
        return
    seg8 = segs[1].split("虽只两支相合")[0]
    seg4 = segs[2]
    pairs8 = [tuple(m) for m in re.findall(r"([%s])([%s])" % (BR, BR), seg8) if m[0] != m[1]]
    pairs4 = [tuple(m) for m in re.findall(r"([%s])([%s])" % (BR, BR), seg4) if m[0] != m[1]]
    if len(pairs8) != 8:
        errs.append(f"源L{L_WANG} 有旺支对解析得 {len(pairs8)} 对（应 8）：{pairs8}")
    if len(pairs4) != 4:
        errs.append(f"源L{L_WANG} 无旺支对解析得 {len(pairs4)} 对（应 4）：{pairs4}")
    # 派生：由 SAN_HE_GROUPS 独立算含中神 8 对／生墓 4 对
    def wang_of(e: str) -> str:
        for b, st in (S.TWELVE_GROWTH.get(e) or {}).items():
            if st == "帝旺":
                return b
        return ""

    with_w, without = set(), set()
    for e in ELEMS4:
        trio = S.SAN_HE_GROUPS.get(e) or []
        if len(trio) != 3:
            continue
        w = wang_of(e)
        for a, b in itertools.combinations(trio, 2):
            (with_w if w in (a, b) else without).add(frozenset((a, b)))
    got8, got4 = {frozenset(p) for p in pairs8}, {frozenset(p) for p in pairs4}
    if got8 != with_w:
        errs.append(f"源L{L_WANG} 的 8 对与派生「含中神 8 对」不等："
                    f"底本独有 {sorted(map(sorted, got8 - with_w))}／派生独有 {sorted(map(sorted, with_w - got8))}")
    if got4 != without:
        errs.append(f"源L{L_WANG} 的 4 对与派生「生墓 4 对」不等："
                    f"底本独有 {sorted(map(sorted, got4 - without))}／派生独有 {sorted(map(sorted, without - got4))}")
    # 引擎判/不判与底本「有/无旺支」一一对应：喂 yindong_relations
    from bazi_factors import dayun as DY

    def banhe(host: str, guest: str) -> bool:
        pillars = {k: {"stem": "", "branch": ""} for k in ("year", "month", "day", "hour")}
        pillars["year"] = {"stem": "", "branch": host}
        ctx = DY._yindong_ctx({"pillars": pillars})
        return any(r["kind"] == "san_he_ban_he"
                   for r in DY.yindong_relations(ctx, "甲" + guest, "大运"))

    for p in pairs8:
        a, b = p
        if not (banhe(a, b) and banhe(b, a)):
            errs.append(f"源L{L_WANG} 有旺支对 {a}{b} 引擎未判半合——「其力非轻」落空")
    for p in pairs4:
        a, b = p
        if banhe(a, b) or banhe(b, a):
            errs.append(f"源L{L_WANG} 无旺支对 {a}{b} 引擎竟判半合——「几无合意」落空")


def check_span_enumeration(errs: list[str]) -> None:
    """③ 位次枚举：C(4,2)=6 分三档 3/2/1，且 _ADJ 恰等于紧贴三对。"""
    order = ["year", "month", "day", "hour"]
    pairs = list(itertools.combinations(order, 2))
    if len(pairs) != 6:
        errs.append(f"四柱两两组合应 6 对，实得 {len(pairs)}")
    buckets: dict[int, list[tuple[str, str]]] = {}
    for a, b in pairs:
        gap = abs(order.index(a) - order.index(b)) - 1
        buckets.setdefault(gap, []).append((a, b))
    want = {0: 3, 1: 2, 2: 1}
    for gap, n in want.items():
        if len(buckets.get(gap, [])) != n:
            errs.append(f"相隔 {gap} 柱的柱对应为 {n} 对，实得 {buckets.get(gap, [])}")
    if set(buckets) != {0, 1, 2}:
        errs.append(f"柱位相隔档位应恰为 0/1/2，实得 {sorted(buckets)}")
    # congrge.py 的 _ADJ 必须恰等于「相隔 0 柱」三对
    adj_src = (CONG.read_text(encoding="utf-8", errors="replace")
               if CONG.exists() else "")
    m = re.search(r"^\s*_ADJ\s*=\s*(.+)$", adj_src, re.M)
    if not m:
        errs.append("congrge.py 未找到 _ADJ 定义")
    else:
        adj_pairs = set(re.findall(r'\("(\w+)",\s*"(\w+)"\)', m.group(1)))
        if adj_pairs != {tuple(p) for p in buckets[0]}:
            errs.append(f"_ADJ={sorted(adj_pairs)} 与「紧贴三对」{buckets[0]} 不等")
    # _ADJ 是局部变量（4 空格缩进），不是模块级
    for line in adj_src.splitlines():
        if line.startswith("_ADJ"):
            errs.append("_ADJ 竟为模块级定义——与「仅 _from_judge 局部使用」的登记不符")
    # 全仓 _ADJ 只出现在 congrge.py
    hits = []
    for base in (SCRIPTS, CORE):
        for p in base.rglob("*.py"):
            try:
                t = p.read_text(encoding="utf-8", errors="replace")
            except OSError:
                continue
            if "_ADJ" in t:
                hits.append(p.name)
    if set(hits) != {"congrge.py"}:
        errs.append(f"_ADJ 应只出现在 congrge.py，实得 {sorted(set(hits))}")


def check_zero_span_sensitivity(errs: list[str]) -> None:
    """④ 零位次敏感性：同一组干支轮换柱位，标签类型集合不变。"""
    # 核心对：甲己（天干五合）+ 子丑（六合）
    filler1, filler2 = "丙寅", "戊辰"
    layouts = [
        ("紧贴(年月)", ("甲子", "己丑", filler1, filler2)),
        ("隔一(年日)", ("甲子", filler1, "己丑", filler2)),
        ("隔二(年时)", ("甲子", filler1, filler2, "己丑")),
    ]
    types = []
    for name, gz in layouts:
        p = {k: split_gz(g) for k, g in zip(("year", "month", "day", "hour"), gz)}
        t = rel_types(p)
        types.append(t)
        if t != {"天干合", "六合"}:
            errs.append(f"{name} 甲己+子丑 应得{{天干合,六合}}，实得{t}")
    if len({frozenset(t) for t in types}) != 1:
        errs.append(f"甲己+子丑 在三档位次下的标签类型不一致：{types}")
    # 核心对：甲庚？无天干冲表；改用子午（六冲）
    layouts2 = [
        ("紧贴(年月)", ("甲子", "庚午", filler1, filler2)),
        ("隔一(年日)", ("甲子", filler1, "庚午", filler2)),
        ("隔二(年时)", ("甲子", filler1, filler2, "庚午")),
    ]
    types2 = []
    for name, gz in layouts2:
        p = {k: split_gz(g) for k, g in zip(("year", "month", "day", "hour"), gz)}
        t = rel_types(p)
        types2.append(t)
        if "六冲" not in t:
            errs.append(f"{name} 子午应判六冲，实得{t}")
    if len({frozenset(t) for t in types2}) != 1:
        errs.append(f"子午 在三档位次下的标签类型不一致：{types2}——引擎似乎有位次概念，须重核")


def check_book_cases(errs: list[str]) -> None:
    """⑤ 八个书例：底本关键字在场 + 引擎现值锁定 + 6/6 未采纳位次裁定。"""
    diverged = 0
    for ming_ln, note_ln, gz, key, negated, expect in CASES:
        ming = read_line(QL, ming_ln)
        note = read_line(QL, note_ln)
        if not ming or not note:
            errs.append(f"源L{ming_ln}/{note_ln} 读不到")
            continue
        joined = "".join(gz)
        if not norm_ming_ocr(re.sub(r"\s+", "", ming)).startswith(joined):
            errs.append(f"源L{ming_ln} 命局失配，期望以 {joined} 起头"
                        f"（实得 {norm_ming_ocr(re.sub(r'\\s+', '', ming))[:8]}）")
        if key not in note:
            errs.append(f"源L{note_ln} 未见裁定关键字「{key}」")
        p = {k: split_gz(g) for k, g in zip(("year", "month", "day", "hour"), gz)}
        got = rel_view(p)
        if got != expect:
            errs.append(f"源L{ming_ln} {joined} 引擎输出已变：期望 {expect}，实得 {got}"
                        f"（若为有意改动，须同步本表与文档登记）")
        if negated:
            kinds = {t for t, _ in got}
            if negated in kinds:
                diverged += 1
    if diverged != 6:
        errs.append(f"「引擎未采纳底本位次裁定」的书例应恰为 6，实得 {diverged}")


def check_no_span_in_engine(errs: list[str]) -> None:
    """⑥ 源码机械扫：combinations.py 零位次词，congrge.py 有位次但只在局部。"""
    if not COMB.exists():
        errs.append("combinations.py 不存在")
        return
    src = COMB.read_text(encoding="utf-8", errors="replace")
    for token in ("_ADJ", "紧贴", "间隔", "远隔", "相邻", "ADJACENT", "span"):
        if token in src:
            errs.append(f"combinations.py 出现位次词「{token}」——"
                        f"「引擎零位次维度」的结论须重核（若已补实现，本批登记应作废）")
    cong = CONG.read_text(encoding="utf-8", errors="replace") if CONG.exists() else ""
    if "紧贴" not in cong:
        errs.append("congrge.py 未见「紧贴」——同仓另一套口径的登记落空")
    # 位次判定只在 _tightly_clashed 一处引用
    if cong.count("_ADJ") != 2:
        errs.append(f"congrge.py 的 _ADJ 引用应恰 2 处（定义＋遍历），实得 {cong.count('_ADJ')}")


def check_order_chain(errs: list[str]) -> None:
    """⑦ 五级力量偏序：源L2493 四条边成链，引擎无此序。"""
    line = read_line(QL, L_ORDER)
    if not line:
        errs.append(f"源L{L_ORDER} 读不到")
        return
    edges = ORDER_RE.findall(line)
    if len(edges) != 4:
        errs.append(f"源L{L_ORDER} 应解析出 4 条「X之力大于Y」，实得 {len(edges)}：{edges}")
        return
    # 四条边必须首尾相接成一条链
    nxt = {}
    for a, b in edges:
        if a in nxt:
            errs.append(f"偏序有分叉：{a} 同时大于 {nxt[a]} 与 {b}")
        nxt[a] = b
    chain, cur = [], ORDER_CHAIN[0]
    while cur in nxt:
        chain.append(cur)
        cur = nxt[cur]
    chain.append(cur)
    if chain != ORDER_CHAIN:
        errs.append(f"偏序链断：解析得 {chain}，期望 {ORDER_CHAIN}")
    # 引擎侧：没有任何模块实现这条权重序
    hits = []
    for base in (SCRIPTS, CORE):
        for p in base.rglob("*.py"):
            try:
                t = p.read_text(encoding="utf-8", errors="replace")
            except OSError:
                continue
            if "刑害" in t and ("大于" in t or "权重" in t):
                hits.append(p.name)
    if hits:
        errs.append(f"疑有模块实现了冲合刑害权重序：{sorted(set(hits))}——须重核本批结论")


def check_mutations(errs: list[str]) -> None:
    """⑧ 变异自证：位次过滤若真接了，书例输出会变——证明断言锁定的是「现状」而非空壳。"""
    # 模拟「间隔即不判」的位次过滤（底本源L2467 的口径），看它会不会改变书例输出
    order = ["year", "month", "day", "hour"]

    def filtered(pillars: dict) -> list[tuple[str, str]]:
        out = []
        for r in pillar_relations({"pillars": pillars}):
            pos = r.get("positions") or []
            if len(pos) == 2:
                idx = [["年", "月", "日", "时"].index(x) for x in pos]
                if abs(idx[0] - idx[1]) - 1 > 0:      # 非紧贴 ⇒ 按底本不应成立
                    continue
            out.append((r["type"], "".join(pos)))
        return out

    ming_ln, note_ln, gz, key, negated, expect = CASES[1]   # 源L2506「卯酉间辰，故不能冲」
    p = {k: split_gz(g) for k, g in zip(order, gz)}
    before, after = rel_view(p), filtered(p)
    if before == after:
        errs.append("变异未被识别：接上位次过滤后书例输出竟不变——位次维度对读数是空的"
                    "（本批「缺这一维」的结论须重核）")
    if any(t == "六冲" for t, _ in after):
        errs.append(f"变异未被识别：过滤后仍留六冲：{after}")
    # 反向：紧贴的六冲不该被过滤掉
    p2 = {k: split_gz(g) for k, g in zip(order, ("甲子", "庚午", "丙寅", "戊辰"))}
    if not any(t == "六冲" for t, _ in filtered(p2)):
        errs.append("变异过头：紧贴(年月)的子午六冲被误滤——位次档位判定有误")


def main() -> int:
    errs: list[str] = []
    checks = (
        ("① 八条通则引文", check_lines),
        ("② 595 补证（源L2465）", check_595_backfill),
        ("③ 位次枚举与 _ADJ", check_span_enumeration),
        ("④ 零位次敏感性", check_zero_span_sensitivity),
        ("⑤ 八个书例", check_book_cases),
        ("⑥ 引擎零位次扫描", check_no_span_in_engine),
        ("⑦ 五级偏序", check_order_chain),
        ("⑧ 变异自证", check_mutations),
    )
    for name, fn in checks:
        before = len(errs)
        fn(errs)
        if len(errs) > before and "-v" in sys.argv:
            print(f"  [{name}] 红 {len(errs) - before} 条")
    return _report(errs)


if __name__ == "__main__":
    raise SystemExit(main())
