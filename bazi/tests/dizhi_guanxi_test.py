# -*- coding: utf-8 -*-
"""地支关系四族（六合·三合·六冲·六害）派生复算 ＋ 破族无书证登记（八字科，594 批立）。

`symbols.HE_PAIRS` / `SAN_HE_GROUPS` / `CHONG_PAIRS` / `HARM_PAIRS` 四张表，此前只在
579 批按「表值对表值」核过一部分（三合 4/4），**从未按底本给的推导式复算**，也从未
把四族放进同一张派生网里对账；`BREAK_PAIRS`（六破）更是自建表以来**没人查过它有没有书**。

**底本一：《命理探原》**（源L190–L210 是连续一节，四族依次排开，每族都给了推导式）
  - 源L192 六合：「子与丑合，属土。寅与亥合，属木。卯与戌合，属火。辰与酉合属金。
    巳与申合，属水。午与未合，午太阳，未太阴也。」——**六对＋五组化气**（午未无化气）
  - 源L196 三合：「申子辰合水局，亥卯未合木局，寅午戌合火局，巳酉丑合金局。」
    源L198《考原》给推导式：「三合者，取生、旺、墓三者以合局也。水生于申，旺于子，
    墓于辰…」——所以三合不是背表，是「长生＋帝旺＋墓」三点取齐
  - 源L202 六冲六对；源L204「地支取七位为冲…子至午七数」——冲＝支序隔六位
  - 源L208 六害六对；源L210《考原》「六害者，不合也…子与丑合，而未冲之，故子与未害」
    ——害＝**我合之支被冲**。该行遍举十一支作例，**独缺「辰」**（底本省略，非引擎缺口）

**底本二：《三命通会》**源L459–L465《论六害》，同一现象的**反序**说法：
「子生人畏午冲，而未却去合午」——害＝**冲我之支被他人合**。
两条复合次序（冲∘合 vs 合∘冲）在六合／六冲两张表上恰好同解，测试把它当定理验证，
十二支逐支比对，不同解即判红（那才是要登记的异说）。

**破族（`BREAK_PAIRS`）本批给出的是否定结论**，不硬造书证：
  ① 底本库内「六破」二字 **0 命中**；
  ② 引擎 12 个有向对里，只有「卯→午」一对有实质明文（且出于「破出财官」的另一套
     取财法，《三命通会》源L6153「酉破卯，卯破午，财官双美…然所以相破者，以其相尅也
     必四正相破」；「午破卯」两处是「午破卯刑之」的合读，不算独立书证），
     其余五组（子酉·巳申·寅亥·辰丑·未戌）逐串 **0 命中**；
  ③ 通会明言「必四正相破」（四正＝子午卯酉），而引擎含四组**非四正**对（寅亥·巳申·
     辰丑·未戌）——两套「破」不是一回事，登记不调和，**不改内核**；
  ④ `BREAK_PAIRS` 在 `core/`＋`scripts/` 内**零消费**（本测试机械断言，防它被偷偷接进判据）。

**边界**：只报结构不判吉凶（CONTRACT §五-bis）。main() 式。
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

from yishu_core import relations as R  # noqa: E402
from yishu_core import symbols as S  # noqa: E402

ML = BAZI / "data" / "sources" / "mingli_tanyuan_dz.dz.txt"
SM = BAZI / "data" / "sources" / "sanming_tonghui_dz.dz.txt"
SRC_DIR = BAZI / "data" / "sources"
BR = "子丑寅卯辰巳午未申酉戌亥"
B = "[" + BR + "]"

# 行号（命中即用；漂移先红，不允许"大概对"）
L_HE, L_SANHE, L_KAOYUAN_HE = 192, 196, 198
L_CHONG, L_QIBU, L_HAI_TABLE, L_HAI_KAOYUAN = 202, 204, 208, 210
L_SM_HAI_TITLE, L_SM_HAI_OPEN, L_SM_HAI_DERIVE = 459, 460, 465
L_SM_PO_YUANLI, L_SM_PO_SIZHENG = 1796, 6153

HE_ANON = re.compile("(" + B + r")与(" + B + r")合")                       # 六对（含午未）
HE_CLAUSE = re.compile("(" + B + r")与(" + B + r")合，?属([木火土金水])")     # 带化气者（五条）
SANHE_CLAUSE = re.compile(r"([申亥寅巳])([子卯午酉])([辰未戌丑])合([木火金水])局")
CHONG_CLAUSE = re.compile("(" + B + r")(" + B + r")相冲")
HAI_CLAUSE = re.compile("(" + B + r")(" + B + r")相害")
# 《考原》式：X与Y合，而Z冲之，故X[与]W害
HAI_KY = re.compile("(" + B + r")与(" + B + r")合，而(" + B + r")冲之，故(" + B + r")(?:与)?(" + B + r")害")
# 通会式：X[生人]畏Y冲，而Z[却去]合Y
HAI_SM = re.compile("(" + B + r")生?人?畏(" + B + r")冲[，]?而(" + B + r")(?:却去)?合")

LINE_OK = {
    L_HE: "子与丑合，属土",
    L_SANHE: "申子辰合水局",
    L_KAOYUAN_HE: "三合者，取生、旺、墓三者以合局也",
    L_CHONG: "子午相冲",
    L_QIBU: "地支取七位为冲",
    L_HAI_TABLE: "子未相害",
    L_HAI_KAOYUAN: "六害者，不合也",
}
SM_LINE_OK = {
    L_SM_HAI_TITLE: "论六害",
    L_SM_HAI_OPEN: "因六合而生六害",
    L_SM_HAI_DERIVE: "未却去合午",
    L_SM_PO_YUANLI: "卯破午",
    L_SM_PO_SIZHENG: "必四正相破",
}

OK_MSG = ("√ 地支关系四族派生复算：六合 6 对＋化气 5 组（午未无化气，判 1/2/2 结构）逐格对上"
          "《命理探原》源L192；三合 4 局由源L198「生旺墓」经十二长生表独立复算，与 "
          "`SAN_HE_GROUPS` 逐局相等且土不立局；六冲 6 对＝源L204「七位为冲」即支序+6；"
          "六害 6 对两条复合（冲∘合＝源L210／合∘冲＝《三命通会》源L465）十二支逐支同解，"
          "且命中底本十一例（书遍举十二支而独缺辰）；破族给出否定结论——底本库「六破」0 命中、"
          "12 有向对仅「卯→午」有实质明文（属「破出财官」另一系统；通会明言「必四正相破」"
          "而引擎含 4 组非四正对），`BREAK_PAIRS` 在 core/scripts 内零消费，登记不调和、不改内核；"
          "`pillar_relations` 只出 合/冲/害，破不入标签；4 类敏感性自证均判红（只报结构不判吉凶）")


def pair_of(a: str, b: str) -> tuple[str, str]:
    """把无序对按支序归一，便于集合比较（六合/六冲/六害在底层都无序）。"""
    return (a, b) if BR.index(a) < BR.index(b) else (b, a)


def mate(table, b: str) -> str | None:
    for a, c in table:
        if a == b:
            return c
        if c == b:
            return a
    return None


def _report(errs: list[str]) -> int:
    if errs:
        for e in errs:
            print("× " + e)
        print(f"dizhi_guanxi_test: {len(errs)} 项不合")
        return 1
    print(OK_MSG)
    return 0


def main() -> int:
    errs: list[str] = []

    ml = ML.read_text(encoding="utf-8", errors="replace").splitlines()
    sm = SM.read_text(encoding="utf-8", errors="replace").splitlines()
    for n, frag in LINE_OK.items():
        if frag not in ml[n - 1]:
            errs.append(f"《命理探原》源L{n} 不是预期行（缺「{frag}」）——先排除行号漂移")
    for n, frag in SM_LINE_OK.items():
        if frag not in sm[n - 1]:
            errs.append(f"《三命通会》源L{n} 不是预期行（缺「{frag}」）——先排除行号漂移")
    if errs:
        return _report(errs)

    # ── ① 六合六对 ↔ HE_PAIRS；化气五组（源L192） ─────────────────────────
    he_text = ml[L_HE - 1]
    he_book = HE_ANON.findall(he_text)
    hua = {(a, b): e for a, b, e in HE_CLAUSE.findall(he_text)}
    if len(he_book) != 6:
        errs.append(f"源L192 只解析出 {len(he_book)} 对六合（应 6 对）：{he_book}")
    if len(hua) != 5:
        errs.append(f"源L192 带化气的应恰 5 条（午未无化气），实得 {len(hua)}：{sorted(hua)}")
    eng_he = sorted(pair_of(a, b) for a, b in S.HE_PAIRS)
    if sorted(pair_of(a, b) for a, b in he_book) != eng_he:
        errs.append(f"六合表与底本不符：引擎 {eng_he} / 底本 {sorted(pair_of(a,b) for a,b in he_book)}")
    if len(set(hua.values())) != 5:
        errs.append(f"源L192 化气应恰好五种（土木火金水），实得 {sorted(set(hua.values()))}")
    if ("午", "未") in hua:
        errs.append("午未竟被派了化气——底本只作「午太阳，未太阴」，无五行")
    # 化气**不是**「取某一方支五行」的简写：1 组同前者、2 组同后者、2 组皆非
    same_a = same_b = neither = 0
    for (a, b), e in hua.items():
        ea, eb = S.BRANCH_ELEMENTS[a], S.BRANCH_ELEMENTS[b]
        if e == ea:
            same_a += 1
        elif e == eb:
            same_b += 1
        else:
            neither += 1
    if (same_a, same_b, neither) != (1, 2, 2):
        errs.append(f"六合化气结构判别变了：同前者 {same_a}／同后者 {same_b}／皆非 {neither}"
                    "（应为 1/2/2；若改成「取某一方支五行」即变）")
    # 引擎**无**支六合化气表：wuhe_hua_element 只认天干
    if R.wuhe_hua_element("子", "丑") is not None or R.wuhe_hua_element("寅", "亥") is not None:
        errs.append("wuhe_hua_element 竟对地支六合返回了化气——引擎多了未登记的表")

    # ── ② 三合四局：源L196 表值 ＋ 源L198「生旺墓」派生独立复算 ──────────────
    sanhe_book = {e: (a, b, c) for a, b, c, e in SANHE_CLAUSE.findall(ml[L_SANHE - 1])}
    if len(sanhe_book) != 4:
        errs.append(f"源L196 只解析出 {len(sanhe_book)} 局（应 4 局）：{sanhe_book}")
    for e, trio in sanhe_book.items():
        if set(trio) != set(S.SAN_HE_GROUPS.get(e, ())):
            errs.append(f"三合「{e}局」不符：底本 {trio} / 引擎 {S.SAN_HE_GROUPS.get(e)}")
    derived: dict[str, tuple[str, ...]] = {}
    for e in ("水", "木", "火", "金"):
        g = S.TWELVE_GROWTH[e]
        pts = [next((b for b, st in g.items() if st == s), "") for s in ("长生", "帝旺", "墓")]
        derived[e] = tuple(sorted(pts))
        if derived[e] != tuple(sorted(sanhe_book.get(e, ()))):
            errs.append(f"三合「{e}局」与「生旺墓」派生不符：派生 {derived[e]} / 底本 {sanhe_book.get(e)}")
    if set(derived) != set(S.SAN_HE_GROUPS):
        errs.append(f"三合局集合不符：派生 {sorted(derived)} / 引擎 {sorted(S.SAN_HE_GROUPS)}")
    # 土不立局：十二长生里土从火（火土同宫），硬给土立局会与火局同点 → 故只有四局
    tu = [next((b for b, st in S.TWELVE_GROWTH["土"].items() if st == s), "")
          for s in ("长生", "帝旺", "墓")]
    if tuple(sorted(tu)) != derived["火"]:
        errs.append(f"土的三合派生不再落在火局上（{tu}）——「土不立局」的前提变了")
    if "土" in S.SAN_HE_GROUPS:
        errs.append("引擎三合表出现了「土」局——底本只有四局，土寄四库")

    # ── ③ 六冲六对：源L202 表值 ＋ 源L204「七位为冲」派生（支序+6） ─────────
    chong_book = CHONG_CLAUSE.findall(ml[L_CHONG - 1])
    if len(chong_book) != 6:
        errs.append(f"源L202 只解析出 {len(chong_book)} 对六冲（应 6 对）：{chong_book}")
    if sorted(pair_of(a, b) for a, b in chong_book) != sorted(pair_of(a, b) for a, b in S.CHONG_PAIRS):
        errs.append("六冲表与底本不符")
    for b in BR:
        want = BR[(BR.index(b) + 6) % 12]
        got = mate(S.CHONG_PAIRS, b)
        if got != want:
            errs.append(f"六冲「七位为冲」派生不符：{b} 应冲 {want}，引擎作 {got}")

    # ── ④ 六害六对：源L208 表值 ＋ 两条复合派生（冲∘合 / 合∘冲） ─────────────
    hai_book = HAI_CLAUSE.findall(ml[L_HAI_TABLE - 1])
    if len(hai_book) != 6:
        errs.append(f"源L208 只解析出 {len(hai_book)} 对六害（应 6 对）：{hai_book}")
    eng_hai = sorted({pair_of(a, b) for a, b in S.HARM_PAIRS})
    if len(eng_hai) != 6:
        errs.append(f"引擎 HARM_PAIRS 去向后应 6 对，实得 {len(eng_hai)}：{eng_hai}")
    if sorted(pair_of(a, b) for a, b in hai_book) != eng_hai:
        errs.append(f"六害表与底本不符：引擎 {eng_hai} / 底本 {sorted(pair_of(a,b) for a,b in hai_book)}")
    # 命理探原式：害(X) = 冲(合(X))；通会式：害(X) = 合(冲(X))
    path_ky: dict[str, str | None] = {}
    path_sm: dict[str, str | None] = {}
    for b in BR:
        h = mate(S.HE_PAIRS, b)
        path_ky[b] = mate(S.CHONG_PAIRS, h) if h else None
        c = mate(S.CHONG_PAIRS, b)
        path_sm[b] = mate(S.HE_PAIRS, c) if c else None
    if any(v is None for v in list(path_ky.values()) + list(path_sm.values())):
        errs.append("六害复合派生出现 None——六合或六冲表有支缺配（表已残）")
        return _report(errs)
    for b in BR:
        if path_ky[b] != path_sm[b]:
            errs.append(f"两种复合次序不同解：{b} 冲∘合＝{path_ky[b]}，合∘冲＝{path_sm[b]}"
                        "（若真不同，须按底本登记异说）")
        if pair_of(b, path_ky[b]) not in eng_hai:
            errs.append(f"复合派生出的害对 {b}—{path_ky[b]} 不在引擎 HARM_PAIRS 内")
    # 底本十一例逐例落账（书遍举十二支而独缺辰）
    ky_examples = HAI_KY.findall(ml[L_HAI_KAOYUAN - 1])
    if len(ky_examples) != 11:
        errs.append(f"源L210 应解析出 11 例（书独缺辰），实得 {len(ky_examples)}：{ky_examples}")
    seen = {e[0] for e in ky_examples}
    if seen != set(BR) - {"辰"}:
        errs.append(f"源L210 十一例的主语集合变了：{sorted(seen)}")
    for x, y, z, x2, w in ky_examples:
        # 书在「卯与戌合…故辰与卯害」「巳与申合…故巳与寅害」处换了主语：害本对称，
        # 故只校验**无序对**，不苛求主语连续（苛求会把底本判成错）
        if {x2, w} != {x, path_ky.get(x)}:
            errs.append(f"源L210「{x}与{y}合，{z}冲之，故{x2}与{w}害」所结害对与派生不符"
                        f"（派生 {x}→{path_ky.get(x)}）")
        if y != mate(S.HE_PAIRS, x):
            errs.append(f"源L210 例中 {x} 所合之支书作 {y}，引擎作 {mate(S.HE_PAIRS, x)}")
        if z != mate(S.CHONG_PAIRS, y):
            errs.append(f"源L210 例中冲 {y} 之支书作 {z}，引擎作 {mate(S.CHONG_PAIRS, y)}")
    # 通会式六例（反序说法；该行 OCR 以「戍」代「戌」）
    sm_examples = HAI_SM.findall(sm[L_SM_HAI_DERIVE - 1].replace("戍", "戌"))
    if len(sm_examples) != 6:
        errs.append(f"《三命通会》源L465 应解析出 6 例，实得 {len(sm_examples)}：{sm_examples}")
    for x, c, h in sm_examples:
        if mate(S.CHONG_PAIRS, x) != c:
            errs.append(f"通会例「{x}畏{c}冲」与引擎六冲不符")
        if mate(S.HE_PAIRS, c) != h:
            errs.append(f"通会例「{h}合{c}」与引擎六合不符")
        if pair_of(x, h) not in eng_hai:
            errs.append(f"通会例结出的害对 {x}—{h} 不在引擎 HARM_PAIRS 内")

    # ── ⑤ 破族：BREAK_PAIRS 无书证、零消费（否定结论，不硬造） ───────────────
    texts = {p.name: p.read_text(encoding="utf-8", errors="replace")
             for p in sorted(SRC_DIR.glob("*.dz.txt"))}
    if sum(t.count("六破") for t in texts.values()) != 0:
        errs.append("底本库竟出现「六破」二字——本批「无书证」的结论需重审")
    hit_pairs = {(a, b): sum(t.count(a + "破" + b) for t in texts.values())
                 for a, b in S.BREAK_PAIRS}
    attested = {k for k, v in hit_pairs.items() if v}
    if attested != {("卯", "午"), ("午", "卯")}:
        errs.append(f"破族明文命中变了：{sorted(attested)}"
                    "（原判：仅「卯破午」有实质，「午破卯」两处系「午破卯刑之」合读）")
    if hit_pairs.get(("卯", "午"), 0) < 10:
        errs.append(f"「卯破午」命中骤降为 {hit_pairs.get(('卯', '午'))}——底本或检索口径变了")
    zero_pairs = [k for k, v in hit_pairs.items() if not v]
    if len(zero_pairs) != 10:
        errs.append(f"0 命中的破对应为 10 个（五组），实得 {len(zero_pairs)}")
    # 通会的「破」是另一套：必四正相破（四正＝子午卯酉）
    sizheng = {"子", "午", "卯", "酉"}
    non_sizheng = [p for p in {pair_of(a, b) for a, b in S.BREAK_PAIRS} if not set(p) <= sizheng]
    if len(non_sizheng) != 4:
        errs.append(f"引擎破表中非四正对应为 4 组（寅亥·巳申·辰丑·未戌），实得 {non_sizheng}")
    # 零消费：core/ 与 scripts/ 内除定义处外不得引用 BREAK_PAIRS
    defs = 0
    for base in (BAZI / "core", BAZI / "scripts"):
        for p in base.rglob("*.py"):
            n = p.read_text(encoding="utf-8", errors="replace").count("BREAK_PAIRS")
            if not n:
                continue
            if p.name == "symbols.py":
                defs += n
                continue
            errs.append(f"BREAK_PAIRS 被生产代码引用了：{p.relative_to(BAZI)}（{n} 处）"
                        "——无书证的表不得进判据，先补书或先删表")
    if defs < 1:
        errs.append("symbols.py 里找不到 BREAK_PAIRS 定义——本节的零消费断言失效")

    # ── ⑥ 同一对可同时多关系（书未言互斥，引擎也不互斥） ─────────────────────
    xing_pairs: set[tuple[str, str]] = set()
    for grp in S.THREE_PUNISHMENTS.values():
        for item in grp:
            if isinstance(item, tuple) and len(item) == 2:
                xing_pairs.add(pair_of(*item))

    def kinds(a: str, b: str) -> set[str]:
        p = pair_of(a, b)
        out = set()
        if p in {pair_of(x, y) for x, y in S.HE_PAIRS}:
            out.add("合")
        if p in {pair_of(x, y) for x, y in S.CHONG_PAIRS}:
            out.add("冲")
        if p in {pair_of(x, y) for x, y in S.HARM_PAIRS}:
            out.add("害")
        if (a, b) in S.BREAK_PAIRS or (b, a) in S.BREAK_PAIRS:
            out.add("破")
        if p in xing_pairs:
            out.add("刑")
        return out

    if kinds("寅", "亥") != {"合", "破"}:
        errs.append(f"寅亥应同时是合与破，实得 {sorted(kinds('寅', '亥'))}")
    if kinds("巳", "申") != {"合", "破", "刑"}:
        errs.append(f"巳申应同时是合·破·刑，实得 {sorted(kinds('巳', '申'))}")
    if kinds("卯", "午") != {"破"}:
        errs.append(f"卯午应只是破，实得 {sorted(kinds('卯', '午'))}")

    # ── ⑦ 落盘行为：pillar_relations 只出 合/冲/害，破不入标签 ────────────────
    if str(BAZI / "scripts") not in sys.path:
        sys.path.insert(0, str(BAZI / "scripts"))
    from bazi_factors.combinations import pillar_relations  # noqa: E402

    def rel_chart(branches: list[str]) -> list[dict]:
        names = ("year", "month", "day", "hour")
        stems = ("甲", "丙", "戊", "庚")
        return pillar_relations({"pillars": {n: {"stem": s, "branch": b}
                                            for n, s, b in zip(names, stems, branches)}})

    rel = rel_chart(["子", "丑", "午", "未"])
    got = {(frozenset(r["branches"]), r["type"]) for r in rel if "branches" in r}
    want = {(frozenset(("子", "丑")), "六合"), (frozenset(("子", "午")), "六冲"),
            (frozenset(("子", "未")), "六害"), (frozenset(("丑", "午")), "六害"),
            (frozenset(("丑", "未")), "六冲"), (frozenset(("午", "未")), "六合")}
    if got != want:
        errs.append(f"pillar_relations 子丑午未六对关系不符：{sorted(got)}")
    rel2 = rel_chart(["子", "寅", "辰", "酉"])
    for r in rel2:
        if frozenset(r.get("branches") or ()) == frozenset(("子", "酉")):
            errs.append("pillar_relations 为「子酉」出了标签——破族竟已接进判据")
    if any(r["type"] not in ("六合", "六冲", "六害", "天干合") for r in rel2):
        errs.append(f"pillar_relations 出现未登记的关系类型：{[r['type'] for r in rel2]}")
    for r in rel + rel2:
        if any(w in r["text"] for w in ("凶", "吉", "灾", "祸")):
            errs.append(f"关系标签带了吉凶字眼：{r['text']}")

    # ── ⑧ 敏感性自证：常见错法必须与底本不符 ─────────────────────────────────
    #    a. 六冲按 +7 位推（把「七位」当偏移七）
    if all(BR[(BR.index(b) + 7) % 12] == mate(S.CHONG_PAIRS, b) for b in BR):
        errs.append("敏感性失效：+7 位竟也满足六冲——偏移量未被校验")
    #    b. 六害两环都不可省：单用六合、单用六冲都推不出六害
    if sorted({pair_of(a, b) for a, b in S.HE_PAIRS}) == eng_hai:
        errs.append("敏感性失效：六害竟等于六合——六冲那一环未被校验")
    if sorted({pair_of(a, b) for a, b in S.CHONG_PAIRS}) == eng_hai:
        errs.append("敏感性失效：六害竟等于六冲——六合那一环未被校验")
    #    c. 三合只取长生＋帝旺（漏墓）
    for e in ("水", "木", "火", "金"):
        g = S.TWELVE_GROWTH[e]
        two = {next(b for b, st in g.items() if st == "长生"),
               next(b for b, st in g.items() if st == "帝旺")}
        if two == set(S.SAN_HE_GROUPS[e]):
            errs.append(f"敏感性失效：{e}局只取生旺两点就得三支——墓位未被校验")
    #    d. 六合化气若写成「取某一方支五行」，必与底本五组冲突
    if all(e in (S.BRANCH_ELEMENTS[a], S.BRANCH_ELEMENTS[b]) for (a, b), e in hua.items()):
        errs.append("敏感性失效：六合化气竟全部等于某一方支五行——结构判别无牙")

    return _report(errs)


if __name__ == "__main__":
    raise SystemExit(main())
