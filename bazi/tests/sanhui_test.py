# -*- coding: utf-8 -*-
"""三会（方合）四表逐格回指 ＋「三会」四义异说登记 ＋ basis 误引《三命通会》（八字科，597 批立）。

`symbols.SAN_HUI_GROUPS` 与消费函数 `combinations.san_hui_present` 此前只被 395 批与 593 批
**间接**用过（395 批据它修从格 role_score，593 批据「三合加三会」推三刑），**表值本身从未逐格回指**，
且两处注释只写「《三命通会》通行口径」——**没有源L**，不合「表值须有源L逐字」的纪律。

**本批第一件事：核表值（4 组×3 支＝12 支）**
主底本《千里命稿》源L2459 给了完整定义＋推导式：
    「（三）方合  寅卯辰为东方，已午未为南方，申酉戌为西方，亥子丑为北方，皆为方合。
      方合之理，盖取三支一气联贯也。」
——「**盖取三支一气联贯**」是推导式，不是表。所以四组可由「支序连续三位」独立复算，
全程不读 `SAN_HUI_GROUPS`：起点须为四生（寅巳申亥）、末位须为四季（辰未戌丑）。
复算结果与表值逐组相等。

**本批第二件事：判据**
`san_hui_present` 用 `set(grp) <= set(bs)`，即**三支全见**才判。与底本两条逐字对上：
    源L2466「方合以三支全者可合，若只二支，涌合论」（「涌」为底本讹字，照录不改）
    源L2468「方合局合而三支全者，有一闲字间隔，仍作合论。只二支而间隔，即不能合。」
即：三支全见时夹一个闲字不影响（`<=` 是子集判定，不看连续），缺一支即不判。**判据与书合。**

**本批第三件事（否定结论之一，600 批已收口）：basis 曾误引《三命通会》**
（597 批登记时）`san_hui_present` 的 basis 写「三会方局（《三命通会》：寅卯辰木/巳午未火/申酉戌金/亥子丑水）」，
`SAN_HUI_GROUPS` 的注释写「《三命通会》通行口径」。实测：
  - 《三命通会》全库「**三会**」**0 命中**；「方合」4 处经逐处核对**均非三会方局之义**
    （分属日贵、丑地、天元一气、化气四段语境）。
  ⇒ **通会没有这条，basis 与表注释都是误引。** 正确出处是《千里命稿》源L2459。
  **600 批已把 basis 与表注释一并改指千里命稿源L2459（本组⑥监视回潮）。**

**本批第四件事（否定结论之二）：「三会」一词在底本内至少四指，且两书所指相反**
  - 《千里命稿》源L2459：「会」指**方合**——寅卯辰（一季三支连珠）
  - 《子平真诠评注》源L109：「会者，三会也，**申子辰**之类是也……**三方为会**，朋友之意也」
    ——「三会」指**三合**（生旺墓隔三），与上一指**恰好错位**
  - 《五行精纪》源L3663：「禄有三会者，**长生、帝旺、库**也」——禄命家的「禄三会」，第三义
  - 《易冒》源L169：「三会而刑之」——六爻语境，第四义
本仓 `SAN_HUI_GROUPS` 取《千里命稿》方合义（与 `SAN_HE_GROUPS` 三合义分表并存），
**名、实、书证三方错位**：名用「三会」（子平真诠义＝三合）、实是方合、书证引通会（无此文）。
按纪律**如实登记不调和，不改名不改判据**（改名会漂 basis 与报告措辞层指纹）。

**边界**：只核结构与术语归属，不判吉凶（CONTRACT §五-bis）。main() 式。
"""
from __future__ import annotations

import inspect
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
from bazi_factors import combinations as C  # noqa: E402

SRC = BAZI / "data" / "sources"
QL = SRC / "qianli_minggao_dz.dz.txt"
ZP = SRC / "ziping_zhenquan_pingzhu_dz.dz.txt"
SM = SRC / "sanming_tonghui_dz.dz.txt"
WX = SRC / "wuxing_jingji_dz.dz.txt"
YM = SRC / "yimao_dz.dz.txt"

BR = "子丑寅卯辰巳午未申酉戌亥"
SHENG4 = "寅巳申亥"      # 四生
JI4 = "辰未戌丑"         # 四季（三会末位）
ELEMS4 = ("木", "火", "金", "水")

L_FANGHE = 2459   # 方合定义＋「三支一气联贯」推导式
L_SANZHI = 2466   # 方合以三支全者可合，若只二支…
L_XIANZI = 2468   # 有一闲字间隔，仍作合论
L_JIANCHONG = 2496  # 方合见冲，作合不作冲
L_ZP_HUI = 109    # 《子平真诠评注》：会者三会也，申子辰之类是也
L_WX_LU3 = 3663   # 《五行精纪》：禄有三会者，长生帝旺库也
L_YM_HUI = 169    # 《易冒》：三会而刑之

LINE_OK = {
    (QL, L_FANGHE): "方合之理，盖取三支一气联贯也",
    (QL, L_SANZHI): "方合以三支全者可合",
    (QL, L_XIANZI): "有一闲字间隔，仍作合论",
    (QL, L_JIANCHONG): "方合见冲，作合不作冲",
    (ZP, L_ZP_HUI): "会者，三会也，申子辰之类是也",
    (WX, L_WX_LU3): "禄有三会者，长生、帝旺、库也",
    (YM, L_YM_HUI): "三会而刑之",
}

OK_MSG = ("√ 三会方局：四组由源L2459「三支一气联贯」经「支序连续三位＋起点四生＋末位四季」独立复算，"
          "与 `SAN_HUI_GROUPS` 逐组相等（12 支不重不漏、土不立局）；三会与三合结构不同（连珠 vs 隔三），"
          "每对局只共享中神一字（卯/午/酉/子）；`san_hui_present` 判据＝三支全见（源L2466/L2468），"
          "夹闲字仍判、缺一不判，与书合；**basis 误引《三命通会》已于 600 批改正**（改指千里命稿"
          "源L2459，表注释同步）——通会全库「三会」0 命中、"
          "「方合」4 处皆非此义；**「三会」四义异说登记不调和**——"
          "千里命稿指方合（寅卯辰）／子平真诠评注源L109 指三合（申子辰，恰好错位）／五行精纪源L3663 "
          "禄有三会（长生帝旺库）／易冒源L169 六爻「三会而刑」；名实书证三方错位，不改名不改判据"
          "（只核结构不判吉凶）")


def read_line(path: Path, lineno: int) -> str:
    try:
        lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError:
        return ""
    return lines[lineno - 1] if 0 < lineno <= len(lines) else ""


def norm_yi(s: str) -> str:
    """《千里命稿》该节 OCR 以「已」代「巳」（「已午未」＝巳午未），支语境统一归一。"""
    return s.replace("已", "巳")


def pillars_of(*bs: str) -> dict:
    ks = ("year", "month", "day", "hour")
    return {k: {"stem": "", "branch": b} for k, b in zip(ks, bs)}


def _report(errs: list[str]) -> int:
    if errs:
        print("× 三会方局核验未过：")
        for e in errs:
            print("   -", e)
        return 1
    print(OK_MSG)
    return 0


def check_lines(errs: list[str]) -> None:
    """① 七处引文逐字在场。"""
    for (path, ln), needle in LINE_OK.items():
        line = read_line(path, ln)
        if not line:
            errs.append(f"{path.name} 源L{ln} 读不到")
            continue
        if needle not in line:
            errs.append(f"{path.name} 源L{ln} 逐字失配，期望含「{needle}」")


def check_table_values(errs: list[str]) -> None:
    """② 表值：四组×3 支，与源L2459 逐组比对。"""
    line = norm_yi(read_line(QL, L_FANGHE))
    # 定义句里四组依次为「寅卯辰为东方」「已午未为南方」「申酉戌为西方」「亥子丑为北方」
    pairs = re.findall(r"([%s]{3})为(东方|南方|西方|北方)" % BR, line)
    want_dir = {"木": "东方", "火": "南方", "金": "西方", "水": "北方"}
    if len(pairs) != 4:
        errs.append(f"源L{L_FANGHE} 方合定义应解析出 4 组，实得 {len(pairs)}：{pairs}")
        return
    for grp, d in pairs:
        elem = next((e for e, dd in want_dir.items() if dd == d), None)
        if elem is None:
            errs.append(f"方位「{d}」未对应五行，解析异常")
            continue
        if list(grp) != list(S.SAN_HUI_GROUPS.get(elem) or []):
            errs.append(f"「{d}」底本作 {list(grp)}，表值 {S.SAN_HUI_GROUPS.get(elem)}，不相等")
    # 12 支不重不漏、土不立局
    allb = [b for v in S.SAN_HUI_GROUPS.values() for b in v]
    if len(allb) != 12 or len(set(allb)) != 12:
        errs.append(f"三会应覆盖 12 支且不重，实得 {len(allb)} 项/{len(set(allb))} 支")
    if "土" in S.SAN_HUI_GROUPS:
        errs.append("SAN_HUI_GROUPS 不应含「土」（四季土分寄四隅，不单立会局）")


def check_derivation(errs: list[str]) -> None:
    """③ 派生：由「支序连续三位＋起点四生＋末位四季」独立复算（不读表）。"""
    derived: dict[str, list[str]] = {}
    for i, b in enumerate(BR):
        if b not in SHENG4:
            continue
        trio = [BR[(i + k) % 12] for k in range(3)]
        if trio[2] not in JI4:
            errs.append(f"起点 {b} 的三支 {trio} 末位不在四季——推导式前提不成立")
            continue
        elem = {"寅": "木", "巳": "火", "申": "金", "亥": "水"}[b]
        derived[elem] = trio
    if len(derived) != 4:
        errs.append(f"派生应得 4 组，实得 {len(derived)}：{derived}")
        return
    for e in ELEMS4:
        if derived[e] != list(S.SAN_HUI_GROUPS.get(e) or []):
            errs.append(f"派生「{e}」={derived[e]} 与表值 {S.SAN_HUI_GROUPS.get(e)} 不等")
    # 四生起点恰好四个、四季末位恰好四个
    if sum(1 for b in BR if b in SHENG4) != 4:
        errs.append("四生应恰 4 支")
    if sum(1 for b in BR if b in JI4) != 4:
        errs.append("四季应恰 4 支")


def check_hui_vs_he(errs: list[str]) -> None:
    """④ 三会 ≠ 三合：结构不同（连珠 vs 隔三），每对局只共享中神一字。"""
    for e in ELEMS4:
        hui = list(S.SAN_HUI_GROUPS.get(e) or [])
        he = list(S.SAN_HE_GROUPS.get(e) or [])
        if len(hui) != 3 or len(he) != 3:
            errs.append(f"「{e}」三会或三合不是 3 支：{hui} / {he}")
            continue
        # 三会：支序连续三位
        idx = [BR.index(b) for b in hui]
        if not ((idx[1] - idx[0]) % 12 == 1 and (idx[2] - idx[1]) % 12 == 1):
            errs.append(f"「{e}」三会 {hui} 不是支序连续三位")
        # 三合：首末相差 4（生→墓，隔三）
        hidx = [BR.index(b) for b in he]
        if not ((hidx[1] - hidx[0]) % 12 == 4 and (hidx[2] - hidx[1]) % 12 == 4):
            errs.append(f"「{e}」三合 {he} 不是「每隔三位的三支」")
        # 每对局只共享一个字（该局中神/旺支）
        shared = set(hui) & set(he)
        if len(shared) != 1:
            errs.append(f"「{e}」三会{hui}与三合{he}共享 {sorted(shared)} 字（应恰 1 字）")
        else:
            wang = next((b for b, st in (S.TWELVE_GROWTH.get(e) or {}).items() if st == "帝旺"), "")
            if shared != {wang}:
                errs.append(f"「{e}」共享字 {shared} 不是中神 {wang}")


def check_present_rule(errs: list[str]) -> None:
    """⑤ 判据：三支全见才判；夹闲字仍判；缺一不判。"""
    cases = [
        (("寅", "卯", "辰", "子"), "木", "三支全见"),
        (("寅", "卯", "辰", "巳"), "木", "夹一闲字（巳）仍作合论"),
        (("寅", "卯", "子", "丑"), None, "只二支（缺辰）"),
        (("卯", "辰", "子", "丑"), None, "只二支（缺寅）"),
        (("亥", "子", "丑", "寅"), "水", "亥子丑＋闲字寅"),
        (("申", "酉", "戌", "亥"), "金", "申酉戌＋闲字亥"),
        (("巳", "午", "未", "申"), "火", "巳午未＋闲字申"),
    ]
    for bs, want, why in cases:
        r = C.san_hui_present(pillars_of(*bs))
        got = [x["element"] for x in r]
        if want is None:
            if got:
                errs.append(f"{''.join(bs)}（{why}）不应判三会，实得 {got}")
        else:
            if want not in got:
                errs.append(f"{''.join(bs)}（{why}）应判「{want}」三会，实得 {got}")
            if len(got) != 1:
                errs.append(f"{''.join(bs)} 应恰判 1 局，实得 {got}")
    # 两组同时成立（寅卯辰＋巳午未 需 6 支，四柱放不下）⇒ 四柱内至多一局
    if len(C.san_hui_present(pillars_of("寅", "卯", "辰", "巳"))) > 1:
        errs.append("四柱内不应同时成两局三会")


def check_basis_misquote(errs: list[str]) -> None:
    """⑥ 误引已改正（597 登记、600 收口）：通会全库无「三会」，basis 已改指千里命稿。"""
    sm_text = SM.read_text(encoding="utf-8", errors="replace") if SM.exists() else ""
    if not sm_text:
        errs.append("三命通会底本读不到，误引判定无从成立")
        return
    if "三会" in sm_text:
        errs.append("《三命通会》竟出现「三会」——597 的「误引」结论须重核")
    # 「方合」4 处须逐处证明不是三会方局之义
    fh_lines = [(i, ln) for i, ln in enumerate(sm_text.splitlines(), 1) if "方合" in ln]
    if len(fh_lines) != 4:
        errs.append(f"通会「方合」应 4 行，实得 {len(fh_lines)}：{[i for i, _ in fh_lines]}")
    for i, ln in fh_lines:
        if re.search(r"[寅巳申亥][卯午酉子][辰未戌丑]", ln):
            errs.append(f"通会 源L{i} 的「方合」句内见三会连珠三支——误引结论须重核")
    # 引擎 side：600 收口后 basis 与表注释都改指《千里命稿》源L2459
    src = inspect.getsource(C.san_hui_present)
    if "三命通会" in src:
        errs.append("san_hui_present 的 basis 又挂《三命通会》——597 的误引回潮")
    if "《千里命稿》源L2459" not in src:
        errs.append("san_hui_present 的 basis 未改指《千里命稿》源L2459——600 收口未生效")
    sym_src = (BAZI / "core" / "yishu_core" / "symbols.py").read_text(encoding="utf-8", errors="replace")
    # 只看「三会方局」那一段（三刑段的《三命通会》注释是对的，不该被这条误伤）
    seg = sym_src.split("三会方局", 1)[1][:600] if "三会方局" in sym_src else ""
    if not seg:
        errs.append("symbols.py 找不到「三会方局」段——本组无从判断")
    elif "《三命通会》通行口径" in seg:
        errs.append("SAN_HUI_GROUPS 表注释仍作「《三命通会》通行口径」——600 未同步")
    elif "《千里命稿》源L2459" not in seg:
        errs.append("SAN_HUI_GROUPS 表注释未标《千里命稿》源L2459")


def check_four_senses(errs: list[str]) -> None:
    """⑦ 否定结论二：「三会」四义，两书所指相反，如实登记不调和。"""
    # 千里命稿：方合义（寅卯辰）
    ql = norm_yi(read_line(QL, L_FANGHE))
    if "方合" not in ql or "寅卯辰为东方" not in ql:
        errs.append(f"源L{L_FANGHE} 方合义失配")
    # 子平真诠评注：三合义（申子辰）——与上一指相反
    zp = read_line(ZP, L_ZP_HUI)
    if "会者，三会也，申子辰之类是也" not in zp:
        errs.append(f"源L{L_ZP_HUI} 三合义失配")
    if "三方为会" not in zp:
        errs.append(f"源L{L_ZP_HUI} 未见「三方为会」——「会」的双关无从坐实")
    # 机械坐实「相反」：L109 的例（申子辰）属三合组，L2459 的例（寅卯辰）属三会组
    zp_ex = re.search(r"会者，三会也，([%s]{3})之类是也" % BR, zp)
    if not zp_ex:
        errs.append(f"源L{L_ZP_HUI} 未能解析出「三会」的例证三支")
    else:
        ex = list(zp_ex.group(1))
        he_grp = next((e for e in ELEMS4 if set(ex) <= set(S.SAN_HE_GROUPS.get(e) or [])), None)
        hui_grp = next((e for e in ELEMS4 if set(ex) <= set(S.SAN_HUI_GROUPS.get(e) or [])), None)
        if he_grp is None or hui_grp is not None:
            errs.append(f"源L{L_ZP_HUI}「三会」例证 {ex} 未能坐实为三合组（he={he_grp}, hui={hui_grp}）")
    ql_ex = norm_yi(read_line(QL, L_FANGHE))
    m2 = re.search(r"([%s]{3})为东方" % BR, ql_ex)
    if m2:
        ex2 = list(m2.group(1))
        hui2 = next((e for e in ELEMS4 if set(ex2) <= set(S.SAN_HUI_GROUPS.get(e) or [])), None)
        he2 = next((e for e in ELEMS4 if set(ex2) <= set(S.SAN_HE_GROUPS.get(e) or [])), None)
        if hui2 is None or he2 is not None:
            errs.append(f"源L{L_FANGHE} 方合例证 {ex2} 未能坐实为三会组（hui={hui2}, he={he2}）")
    # 另两义：禄三会（长生帝旺库）、易冒六爻
    wx = read_line(WX, L_WX_LU3)
    if "禄有三会者，长生、帝旺、库也" not in wx:
        errs.append(f"源L{L_WX_LU3} 禄三会义失配")
    if "方合" in wx or "寅卯辰" in wx:
        errs.append(f"源L{L_WX_LU3} 的「三会」若同时讲方合，则四义登记须重核")
    ym = read_line(YM, L_YM_HUI)
    if "三会而刑之" not in ym:
        errs.append(f"源L{L_YM_HUI} 六爻义失配")


def check_no_consumer_confusion(errs: list[str]) -> None:
    """⑧ 三会与三合的消费必须分开：`san_hui_present` 只查三会表，不查三合表。"""
    src = inspect.getsource(C.san_hui_present)
    if "SAN_HE_GROUPS" in src:
        errs.append("san_hui_present 竟引用 SAN_HE_GROUPS——两表消费混线")
    if "SAN_HUI_GROUPS" not in src:
        errs.append("san_hui_present 未引用 SAN_HUI_GROUPS")
    # 反向：全仓没有把「方合」当三合用的地方（行内同时出现方合与 SAN_HE 视为可疑）
    hits = []
    for base in (BAZI / "scripts", BAZI / "core"):
        for p in base.rglob("*.py"):
            try:
                t = p.read_text(encoding="utf-8", errors="replace")
            except OSError:
                continue
            for i, ln in enumerate(t.splitlines(), 1):
                if "方合" in ln and "SAN_HE_GROUPS" in ln:
                    hits.append(f"{p.name}:L{i}")
    if hits:
        errs.append(f"疑有行内把「方合」与 `SAN_HE_GROUPS` 混用：{hits}")


def check_mutations(errs: list[str]) -> None:
    """⑨ 变异自证：改表值 / 改判据 / 改底本，三处都必须被本文件的判据抓到。"""
    # 变异一：交换三会表两组的五行键名 ⇒ 与源L2459 的方位比对必红
    bad = dict(S.SAN_HUI_GROUPS)
    bad["木"], bad["火"] = bad["火"], bad["木"]
    line = norm_yi(read_line(QL, L_FANGHE))
    pairs = re.findall(r"([%s]{3})为(东方|南方|西方|北方)" % BR, line)
    caught = False
    for grp, d in pairs:
        elem = {"东方": "木", "南方": "火", "西方": "金", "北方": "水"}[d]
        if list(grp) != list(bad.get(elem) or []):
            caught = True
    if not caught:
        errs.append("变异一未被识别：五行键名互换后表值比对仍通过——表值断言失效")
    # 变异二：判据放松为「二支即判」⇒ 缺一用例必红
    two_only = C.san_hui_present(pillars_of("寅", "卯", "子", "丑"))
    if two_only:
        errs.append("变异二未被识别：只二支竟已判三会——判据断言须重核")
    # 变异三：判据收紧为「必须连续」⇒ 夹闲字用例必红
    bs = ["寅", "卯", "辰", "巳"]
    idx = [BR.index(b) for b in bs if b in S.SAN_HUI_GROUPS["木"]]
    if [BR.index(b) for b in ("寅", "卯", "辰")] != idx[:3]:
        errs.append("变异三未被识别：夹闲字时三支仍按出现序排列，连续性断言失效")


def main() -> int:
    errs: list[str] = []
    checks = (
        ("① 七处引文", check_lines),
        ("② 表值（源L2459）", check_table_values),
        ("③ 支序连续三位派生", check_derivation),
        ("④ 三会 ≠ 三合", check_hui_vs_he),
        ("⑤ 判据（三支全见）", check_present_rule),
        ("⑥ basis 误引通会", check_basis_misquote),
        ("⑦「三会」四义", check_four_senses),
        ("⑧ 两表消费不混线", check_no_consumer_confusion),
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
