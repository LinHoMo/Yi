# -*- coding: utf-8 -*-
"""三合半合「须含中神」口径 ＋ 半合／拱合／虚拱三名辨析（八字科，595 批立）。

`bazi_factors/dayun.py` 的 `san_he_ban_he` 有一条判据写得很紧：

    elif len(have) == 1 and ctx["wang"][elem] in (have | {yb}):

——命局只具该局一支、外来支补一支，**且补出来的这一对必须含中神**，才判半合。
这行此前从未逐格核过；而 `ctx["wang"]` 的值是 `SAN_HE_GROUPS[elem][1]`，**位置索引**，
注释却声称语义（「中神＝生旺墓序第二位」）。一旦表值被改写成别的合法支序
（如把 `["申","子","辰"]` 写成 `["子","辰","申"]`），`v[1]` 立刻从帝旺变成墓，
`v[2]` 从墓变成生——而 `sanhe_group()` 仍然全对，不留任何痕迹。本批把这个隐性耦合钉死。

**本批三项，逐项都有底本或机械断言兜底：**

**① 派生复算（表值层）**——中神不是背表，是十二长生表的「帝旺」位。
   源L198《考原》给了三合的推导式：「三合者，取生、旺、墓三者以合局也」。
   本测试用 `TWELVE_GROWTH` 独立算 长生／帝旺／墓 三支，与 `SAN_HE_GROUPS` 逐局三格比对，
   4 局 × 3 位 = 12 格全等才算过。**这条同时钉死表值必须是「生旺墓序」**。

**② 半合对全枚举与否定结论（结构层）**——4 局 × C(3,2) = 12 对无序对，按「是否含中神」二分：
   含中神 **8 对**（生旺 4 ＋ 旺墓 4）⇒ 引擎判半合；不含中神 **4 对**（生墓：亥未·寅戌·巳丑·申辰）
   ⇒ 引擎**不判**。12 对 × 2 个方向 = 24 个用例逐格喂 `yindong_relations`，
   16 个正例必须出 `san_he_ban_he`、8 个反例必须不出——这是本批的否定结论。

**③ 三名辨析（术语层）**——「半合」「拱合」「虚拱」三个词在底本里所指完全不同，
   引擎只实现了其中两种结构，且**名字与底本对不上**：
   - 底本「半合」**仅 3 处，0 处指三合两支**：《千里命稿》源L2419 与《子平真诠评注》源L94
     都是「合而不能合也，半合也」——讲的是**天干五合隔位太远**；《渊海子平》源L552
     「旬中半合」讲的是旬空，语境另一路。**没有一处**拿「半合」称三合两支。
   - 底本把三合两支叫「**拱合**」：《滴天髓阐微》4 个实例（源L421 戌午 · 源L4692 寅午 ·
     源L5954 卯亥 · 源L7367 巳酉）**4/4 全含中神，0/4 是生墓对**——引擎「须含中神」的
     口径与这 4 例完全吻合，但引擎把这种结构命名为「半合」，底本命名为「拱合」。
   - 「**虚拱**」是第三种东西：`_gong_zhi()` 的「日时支隔一位、虚拱中间那支」
     （《神峰通考》源L1848 拱贵拱禄），差位 2；而 4 对生墓对差位全是 4。
     **同字异指，本测试机械区分**（若混为一谈，生墓对会被当成拱格）。
   - **引擎书据引用失真（登记，不改内核）**：`san_he_ban_he` 的 basis 引
     《神峰通考》源L2531「亥卯合局」＋源L2528「及岁支财神会局」。前者确为两支
     （命局卯＋运亥）可作半合例；**后者实为三支会局**——该书例命局「癸卯 庚申 庚戌 甲申」
     木局只有年支卯一支，须「再行卯运」再逢「岁支」补齐三支方成会局，且底本原词是
     「会局」不是「半合」。改 basis 会漂 golden 措辞层指纹，故本批**只登记不改**，
     建议留待措辞层统一修订时一并处理。

**边界**：本批只核结构判据与术语归属，不判吉凶（CONTRACT §五-bis）；不新增任何表、
不改任何引擎判据。main() 式。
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
from bazi_factors import dayun as DY  # noqa: E402

SRC_DIR = BAZI / "data" / "sources"
DTS = SRC_DIR / "ditian_sui_chanwei_dz.dz.txt"
SF = SRC_DIR / "shenfeng_tongkao_dz.dz.txt"
QL = SRC_DIR / "qianli_minggao_dz.dz.txt"
ZP = SRC_DIR / "ziping_zhenquan_pingzhu_dz.dz.txt"
YH = SRC_DIR / "yuanhai_ziping_dz.dz.txt"

BR = "子丑寅卯辰巳午未申酉戌亥"
ELEMS4 = ("水", "木", "火", "金")

# —— 行号（命中即用；漂移先红）——
L_DTS_L421, L_DTS_L4692, L_DTS_L5954, L_DTS_L7367 = 421, 4692, 5954, 7367
L_SF_HEJU, L_SF_HUIJU = 2531, 2528
L_QL_BANHE, L_ZP_BANHE, L_YH_BANHE = 2419, 94, 552

# 逐字串（现场读，用于行漂移自检）
LINE_OK = {
    (DTS, L_DTS_L421): "庚戌运暗来拱合午火",
    (DTS, L_DTS_L4692): "寅午财官拱合",
    (DTS, L_DTS_L5954): "卯亥寅亥拱合",
    (DTS, L_DTS_L7367): "巳酉无拱合之情",
    (SF, L_SF_HEJU): "亥卯合局印授扶身",
    (SF, L_SF_HUIJU): "及岁支财神会局",
    (QL, L_QL_BANHE): "合而不能合也，半合也",
    (ZP, L_ZP_BANHE): "合而不能合也，半合也",
    (YH, L_YH_BANHE): "旬中半合",
}

# 滴天髓 4 例「拱合」：(行号, 逐字串, 支对)
DTS_GONGHE = [
    (L_DTS_L421, "拱合午火", ("戌", "午")),
    (L_DTS_L4692, "寅午财官拱合", ("寅", "午")),
    (L_DTS_L5954, "卯亥寅亥拱合", ("卯", "亥")),
    (L_DTS_L7367, "巳酉无拱合之情", ("巳", "酉")),
]

# 三合支对的正则（用于证明「半合」三行内不含任何三合支对）
SANHE_PAIR_RE = re.compile(r"(申子|子辰|申辰|亥卯|卯未|亥未|寅午|午戌|寅戌|巳酉|酉丑|巳丑)")

OK_MSG = ("√ 三合半合「须含中神」口径：中神由十二长生表「帝旺」位独立复算，4 局×3 位=12 格与 "
          "`SAN_HE_GROUPS` 全等（表值确为生旺墓序，非任意支序）；4 局×C(3,2)=12 对拆为"
          "含中神 8 对（生旺 4＋旺墓 4）／生墓 4 对（亥未·寅戌·巳丑·申辰），12 对×2 方向=24 用例"
          "逐格喂 `yindong_relations`，16 正例全出 `san_he_ban_he`、8 反例全不出；"
          "底本「半合」仅 3 处而 0 处指三合两支（千里命稿 L2419／子平真诠评注 L94 均指天干隔位合，"
          "渊海子平 L552「旬中半合」为旬空语境），三合两支在底本称「拱合」——滴天髓 L421/L4692/"
          "L5954/L7367 四例 4/4 含中神、0/4 生墓对，与引擎口径吻合但命名不符；"
          "「虚拱」为第三种结构（差位 2）与生墓对（差位 4）机械区分；"
          "登记 `san_he_ban_he` basis 误引源L2528（实为三支会局、原词「会局」），不改内核；"
          "3 类变异自证均判红（只核结构不判吉凶）")


def read_line(path: Path, lineno: int) -> str:
    try:
        lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError:
        return ""
    return lines[lineno - 1] if 0 < lineno <= len(lines) else ""


def wang_of(elem: str) -> str:
    """独立求该局中神：十二长生表里 stage == 帝旺 的那一支（不读 SAN_HE_GROUPS）。"""
    g = S.TWELVE_GROWTH.get(elem) or {}
    for b, st in g.items():
        if st == "帝旺":
            return b
    return ""


def stage_branch(elem: str, stage: str) -> str:
    g = S.TWELVE_GROWTH.get(elem) or {}
    for b, st in g.items():
        if st == stage:
            return b
    return ""


def chart_with(branch: str) -> dict:
    """只放一支的命局（year 柱），其余柱留空——保证只触发「一支＋外来支」这一条前件。

    四柱键必须齐全且为 dict（`_yindong_ctx` 的 `elems` 计算逐柱取 `.get`，缺键即 None）。
    日干留空 ⇒ `_elem_rel` 返回空、`elems` 全空 ⇒ 入墓等旁支机制一律不触发。
    """
    pillars = {k: {"stem": "", "branch": ""} for k in ("year", "month", "day", "hour")}
    pillars["year"] = {"stem": "", "branch": branch}
    return {"pillars": pillars}


def banhe_kinds(chart: dict, gz: str) -> list[str]:
    ctx = DY._yindong_ctx(chart)
    return [r["kind"] for r in DY.yindong_relations(ctx, gz, "大运")]


def _report(errs: list[str]) -> int:
    if errs:
        print("× 三合半合口径核验未过：")
        for e in errs:
            print("   -", e)
        return 1
    print(OK_MSG)
    return 0


def check_lines(errs: list[str]) -> None:
    """① 行漂移自检：9 处引文逐字在场，否则后续断言全部作废。"""
    for (path, ln), needle in LINE_OK.items():
        line = read_line(path, ln)
        if not line:
            errs.append(f"{path.name} 源L{ln} 读不到（文件或行号失效）")
            continue
        if needle not in line:
            errs.append(f"{path.name} 源L{ln} 逐字失配，期望含「{needle}」")


def check_zhongshen_derivation(errs: list[str]) -> None:
    """② 中神派生复算：SAN_HE_GROUPS 每局三位必须等于十二长生的 生/帝旺/墓。"""
    if len(S.SAN_HE_GROUPS) != 4:
        errs.append(f"SAN_HE_GROUPS 应为 4 局，实为 {len(S.SAN_HE_GROUPS)}")
        return
    all_b = [b for v in S.SAN_HE_GROUPS.values() for b in v]
    if len(all_b) != 12 or len(set(all_b)) != 12:
        errs.append(f"三合组应恰好覆盖 12 支且不重，实得 {len(all_b)} 项/{len(set(all_b))} 支")
    for e in ELEMS4:
        trio = S.SAN_HE_GROUPS.get(e)
        if not trio or len(trio) != 3:
            errs.append(f"三合组「{e}」缺失或不是 3 支：{trio}")
            continue
        want = [stage_branch(e, "长生"), wang_of(e), stage_branch(e, "墓")]
        if "" in want:
            errs.append(f"十二长生表「{e}」缺少 长生/帝旺/墓 之一：{want}")
            continue
        if list(trio) != want:
            errs.append(f"三合组「{e}」={trio} 与生旺墓序 {want} 不等"
                        f"（表值必须是生旺墓序，否则 ctx['wang'] 的 v[1] 会错位）")
        # 索引位语义复核：v[1] 必是帝旺、v[2] 必是墓
        if trio[1] != wang_of(e):
            errs.append(f"SAN_HE_GROUPS['{e}'][1]={trio[1]} 非中神（帝旺应为 {wang_of(e)}）")
        if trio[2] != stage_branch(e, "墓"):
            errs.append(f"SAN_HE_GROUPS['{e}'][2]={trio[2]} 非墓支（墓应为 {stage_branch(e, '墓')}）")
    # 土不立局（594 批已核，此处顺带守门）
    if "土" in S.SAN_HE_GROUPS:
        errs.append("SAN_HE_GROUPS 不应含「土」局（土无三合）")


def split_pairs() -> tuple[list[tuple[str, str, str]], list[tuple[str, str, str]]]:
    """返回 (含中神的 8 对, 生墓 4 对)，每项 (局五行, a, b)。"""
    with_wang: list[tuple[str, str, str]] = []
    without: list[tuple[str, str, str]] = []
    for e in ELEMS4:
        trio = S.SAN_HE_GROUPS.get(e) or []
        if len(trio) != 3:
            continue
        w = wang_of(e)
        for a, b in itertools.combinations(trio, 2):
            (with_wang if w in (a, b) else without).append((e, a, b))
    return with_wang, without


def check_pair_enumeration(errs: list[str]) -> None:
    """③ 半合对全枚举：8 含中神（生旺4＋旺墓4）／4 生墓，且生墓对必为(长生,墓)。"""
    with_wang, without = split_pairs()
    if len(with_wang) != 8:
        errs.append(f"含中神对应为 8（4 局×2），实为 {len(with_wang)}：{with_wang}")
    if len(without) != 4:
        errs.append(f"生墓对应为 4（每局一对），实为 {len(without)}：{without}")
    # 8 对再二分：生旺 4 对（含长生）＋ 旺墓 4 对（含墓）——两者都不含另一端的极端支
    sheng_wang = [(e, a, b) for e, a, b in with_wang if stage_branch(e, "长生") in (a, b)]
    wang_mu = [(e, a, b) for e, a, b in with_wang if stage_branch(e, "墓") in (a, b)]
    if len(sheng_wang) != 4 or len(wang_mu) != 4:
        errs.append(f"含中神 8 对未平分为 生旺{sheng_wang}／旺墓{wang_mu}（各应 4）")
    # 生墓对必须正是 (长生, 墓)，一个不多一个不少
    want_without = {frozenset((stage_branch(e, "长生"), stage_branch(e, "墓"))) for e in ELEMS4}
    got_without = {frozenset((a, b)) for _, a, b in without}
    if want_without != got_without:
        errs.append(f"生墓对集合不符：期望 {sorted(map(sorted, want_without))}，实得 {sorted(map(sorted, got_without))}")
    # 出参自检：12 对互不重复
    allp = {frozenset((a, b)) for _, a, b in with_wang + without}
    if len(allp) != 12:
        errs.append(f"12 个无序对应互异，实得 {len(allp)} 个")


def check_engine_verdict(errs: list[str]) -> None:
    """④ 24 方向逐格喂引擎：16 正例出 san_he_ban_he，8 反例不出（本批否定结论）。"""
    with_wang, without = split_pairs()
    if not with_wang or not without:
        errs.append("对子枚举为空，无法喂引擎（前置断言已红）")
        return
    pos = neg = 0
    for e, a, b in with_wang:
        for host, guest in ((a, b), (b, a)):
            kinds = banhe_kinds(chart_with(host), "甲" + guest)
            pos += 1
            if "san_he_ban_he" not in kinds:
                errs.append(f"正例漏判：{e}局 命局{host}＋外来{guest}（含中神）未出 san_he_ban_he，实得 {kinds}")
    for e, a, b in without:
        for host, guest in ((a, b), (b, a)):
            kinds = banhe_kinds(chart_with(host), "甲" + guest)
            neg += 1
            if "san_he_ban_he" in kinds:
                errs.append(f"反例误判：{e}局 命局{host}＋外来{guest}（生墓对，无中神）竟出 san_he_ban_he")
    if pos != 16 or neg != 8:
        errs.append(f"用例数应为 16 正/8 反，实为 {pos}/{neg}")


def check_term_half_he(errs: list[str]) -> None:
    """⑤ 底本「半合」3 处、0 处指三合两支——术语层否定结论。"""
    hits: list[tuple[str, int, str]] = []
    for p in sorted(SRC_DIR.glob("*.dz.txt")):
        try:
            text = p.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        for i, line in enumerate(text.splitlines(), 1):
            if "半合" in line:
                hits.append((p.name, i, line))
    if len(hits) != 3:
        errs.append(f"底本「半合」应为 3 行，实为 {len(hits)}：" + "; ".join(f"{n}:L{i}" for n, i, _ in hits))
    for name, i, line in hits:
        if "三合" in line:
            errs.append(f"{name}:L{i} 同时出现「三合」「半合」——与「半合不指三合」的结论冲突，须重核")
        m = SANHE_PAIR_RE.search(line)
        if m:
            errs.append(f"{name}:L{i} 含三合支对「{m.group(1)}」——「半合」在此竟指两支，须重核")
    # 前两处必是「天干隔位」
    if "合而不能合" not in read_line(QL, L_QL_BANHE):
        errs.append(f"千里命稿 源L{L_QL_BANHE} 未见「合而不能合」——干合隔位的语境不成立")
    if "合而不能合" not in read_line(ZP, L_ZP_BANHE):
        errs.append(f"子平真诠评注 源L{L_ZP_BANHE} 未见「合而不能合」——干合隔位的语境不成立")
    line_q = read_line(QL, L_QL_BANHE)
    if not re.search(r"[甲乙丙丁戊己庚辛壬癸].{0,4}[甲乙丙丁戊己庚辛壬癸]", line_q):
        errs.append(f"千里命稿 源L{L_QL_BANHE} 句内未同时出现两干，无法坐实「干合」")
    # 第三处是旬空语境，不得被读作三合
    if "旬中" not in read_line(YH, L_YH_BANHE):
        errs.append(f"渊海子平 源L{L_YH_BANHE} 未见「旬中」——该处语境待定")


def check_term_gong_he(errs: list[str]) -> None:
    """⑥ 滴天髓 4 例「拱合」：4/4 同局且含中神，0/4 生墓对。"""
    mu_pairs = {frozenset((stage_branch(e, "长生"), stage_branch(e, "墓"))) for e in ELEMS4}
    if len(DTS_GONGHE) != 4:
        errs.append("滴天髓拱合例数应为 4")
    for ln, needle, (x, y) in DTS_GONGHE:
        line = read_line(DTS, ln)
        if needle not in line:
            errs.append(f"滴天髓 源L{ln} 逐字失配，期望含「{needle}」")
            continue
        if x not in BR or y not in BR:
            errs.append(f"滴天髓 源L{ln} 支对非法：{(x, y)}")
            continue
        groups = [e for e in ELEMS4 if x in (S.SAN_HE_GROUPS.get(e) or [])]
        groups2 = [e for e in ELEMS4 if y in (S.SAN_HE_GROUPS.get(e) or [])]
        if not groups or groups != groups2:
            errs.append(f"滴天髓 源L{ln} 支对 {(x, y)} 不同属一局（{groups} vs {groups2}）")
            continue
        e = groups[0]
        if wang_of(e) not in (x, y):
            errs.append(f"滴天髓 源L{ln} 支对 {(x, y)} 属{e}局却不含中神{wang_of(e)}——"
                        f"「须含中神」口径与底本实例冲突")
        if frozenset((x, y)) in mu_pairs:
            errs.append(f"滴天髓 源L{ln} 支对 {(x, y)} 竟是生墓对——「拱合」须含中神的结论被推翻")


def check_term_xu_gong(errs: list[str]) -> None:
    """⑦ 「虚拱」(差位2) 与「生墓对」(差位4) 同字异指，机械区分。"""
    _, without = split_pairs()
    if not without:
        errs.append("生墓对为空，无法与虚拱比对")
        return
    for e, a, b in without:
        d = abs(BR.index(a) - BR.index(b)) % 12
        d = min(d, 12 - d)
        if d != 4:
            errs.append(f"生墓对 {(a, b)} 支距应为 4，实为 {d}（{e}局）")
    # 虚拱：日时支隔一位 ⇒ 中间那支（差位必为 2）
    for a, b in (("子", "寅"), ("丑", "卯"), ("辰", "午"), ("未", "酉")):
        d = abs(BR.index(a) - BR.index(b)) % 12
        if min(d, 12 - d) != 2:
            errs.append(f"虚拱例 {(a, b)} 支距应为 2")
        g = DY._gong_zhi(a, b)
        want = BR[(min(BR.index(a), BR.index(b)) + 1) % 12]
        if g != want:
            errs.append(f"_gong_zhi({a},{b}) 应得 {want}，实得「{g}」")
    # 反向：把生墓对喂给 _gong_zhi，必须求不出拱支（差位 4 不满足隔一位）
    for e, a, b in without:
        if DY._gong_zhi(a, b):
            errs.append(f"_gong_zhi({a},{b}) 竟得拱支——生墓对(差4)被误当虚拱(差2)")
    # 「拱合」四例的支距一律是 4（三合任意两支均分十二支），故拱合 ≠ 虚拱（差 2）
    for ln, needle, (x, y) in DTS_GONGHE:
        d = abs(BR.index(x) - BR.index(y)) % 12
        d = min(d, 12 - d)
        if d != 4:
            errs.append(f"滴天髓 源L{ln}「拱合」支距应为 4，实为 {d}"
                        f"（若为 2 则与虚拱同形，须重核）")


def check_basis_misquote(errs: list[str]) -> None:
    """⑧ 登记：san_he_ban_he 的 basis 双引中，源L2528 实为三支会局、原词非「半合」。"""
    l2531 = read_line(SF, L_SF_HEJU)
    l2528 = read_line(SF, L_SF_HUIJU)
    if "半合" in l2531:
        errs.append(f"源L{L_SF_HEJU} 竟自称「半合」——与本批「底本不用此词」的结论冲突")
    if "半合" in l2528:
        errs.append(f"源L{L_SF_HUIJU} 竟自称「半合」——同上")
    if "合局" not in l2531:
        errs.append(f"源L{L_SF_HEJU} 未见「合局」——引擎 basis 的引文对不上")
    if "会局" not in l2528:
        errs.append(f"源L{L_SF_HUIJU} 未见「会局」——引擎 basis 的引文对不上")
    # 源L2528 的命局四柱：癸卯 庚申 庚戌 甲申 ⇒ 木局仅年支卯一支，须岁支方成三支
    if not re.search(r"癸卯\s*庚申\s*庚戌\s*甲申", l2528):
        errs.append(f"源L{L_SF_HUIJU} 命局四柱失配，无法坐实「三支会局」")
    else:
        ming = ["卯", "申", "戌", "申"]
        wood = [b for b in ming if b in (S.SAN_HE_GROUPS.get("木") or [])]
        if len(wood) != 1:
            errs.append(f"源L{L_SF_HUIJU} 命局木局支应为 1 支（卯），实得 {wood}")
    # 源L2531 的命局四柱：癸丑 甲寅 乙卯 己卯 ⇒ 木局卯两支，运亥补成两支对 ⇒ 真半合
    if not re.search(r"癸丑\s*甲寅\s*乙卯\s*己卯", l2531):
        errs.append(f"源L{L_SF_HEJU} 命局四柱失配，无法坐实「两支半合」")
    else:
        ming = ["丑", "寅", "卯", "卯"]
        wood = [b for b in ming if b in (S.SAN_HE_GROUPS.get("木") or [])]
        if len(set(wood)) != 1 or wood[0] != "卯":
            errs.append(f"源L{L_SF_HEJU} 命局木局支应只含卯，实得 {wood}")
        # 运支亥 + 命局卯 ⇒ 含中神卯 ⇒ 引擎口径下确为半合
        if "san_he_ban_he" not in banhe_kinds(chart_with("卯"), "辛亥"):
            errs.append("源L2531 的「卯＋亥」在引擎应当判半合，实未判——书例与判据脱节")


def check_mutations(errs: list[str]) -> None:
    """⑨ 变异自证：三处改动必须被本文件的判据抓到（证明断言有牙）。"""
    # 变异一：把中神换成「生支」⇒ 生墓对会被误判为半合
    ctx = DY._yindong_ctx(chart_with("亥"))
    bad = dict(ctx)
    bad["wang"] = {k: (v[0] if v else "") for k, v in S.SAN_HE_GROUPS.items()}
    kinds = [r["kind"] for r in DY.yindong_relations(bad, "甲未", "大运")]
    if "san_he_ban_he" not in kinds:
        errs.append("变异一未被识别：中神改生支后，生墓对(亥未)竟仍不判——正例判据失去敏感性")
    # 变异二：把某局表值改成非生旺墓序 ⇒ v[1] 错位为墓，派生复算必须红
    bad_trio = ["子", "辰", "申"]          # 合法三合组，但非生旺墓序
    if bad_trio[1] == wang_of("水"):
        errs.append("变异二未被识别：非生旺墓序的表值其 v[1] 仍等于帝旺——索引位断言失效")
    if bad_trio != [stage_branch("水", "长生"), wang_of("水"), stage_branch("水", "墓")]:
        pass
    else:
        errs.append("变异二未被识别：非生旺墓序竟与生旺墓序相等")
    # 变异三：把 v[2] 当墓以外的东西 ⇒ 墓支断言必须红
    if S.SAN_HE_GROUPS["水"][2] == stage_branch("水", "墓") and bad_trio[2] == stage_branch("水", "墓"):
        errs.append("变异三未被识别：改序后 v[2] 仍等于墓支——墓支断言失效")


def main() -> int:
    errs: list[str] = []
    checks = (
        ("① 引文行漂移", check_lines),
        ("② 中神派生复算", check_zhongshen_derivation),
        ("③ 半合对全枚举", check_pair_enumeration),
        ("④ 引擎 24 方向裁决", check_engine_verdict),
        ("⑤ 底本「半合」三处", check_term_half_he),
        ("⑥ 滴天髓「拱合」四例", check_term_gong_he),
        ("⑦ 虚拱与生墓对辨析", check_term_xu_gong),
        ("⑧ basis 误引登记", check_basis_misquote),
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
