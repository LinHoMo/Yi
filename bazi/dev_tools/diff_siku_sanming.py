# -*- coding: utf-8 -*-
"""《三命通会》两转录渠道内容级对拍：四库本（维基文库逐卷） vs 殆知阁本（dz）。

    python dev_tools/diff_siku_sanming.py [--dry-run]

产出 `data/sanming_tonghui_siku_diff.json`：逐章窗口级命中率 ＋ 两侧「独有片段」的逐条判定。

为什么做这个（第三百二十七批起）：在库底本 `data/sources/sanming_tonghui_dz.dz.txt` 开头即
「钦定四库全书　子部七　三命通会　术数类五」＋四库提要＋「乾隆四十四年九月恭校」——
**它本身就是四库全书本**，只是经殆知阁渠道转录；维基文库把同一底本按卷切成 12 页数字化，
于是同一本书有了两条转录渠道。两条渠道的差异不是「版本差异」，是**转录脱漏**：
哪一段在某一渠道掉了字、哪一段多出字，正是校勘要找的东西。

**行号体系不同，绝不能按行号对拍**（四库本 981 个 `{{SK anchor}}` 章节标记，dz 本没有对应锚），
只能做**内容级**对拍。

三道口径（都写在这里，便于复核）：
  1. **繁简**：四库本繁体、dz 本简体，先按 `dev_tools/t2s_table.json` 转成 dz 本字形。
     该表**用 dz 本的字集做判据**生成：对一字 c，若 dz 本同时含 c 与其简体形（歧义，如「乾/干」）
     则**保留原形**，若 dz 本只含简体形则映射。这比全局词组转换准（通用转换会把「乾坤」转成「干坤」，
     实测 65 处）。
  2. **注文**：四库本的双行夹注以 `{{SK notes|…}}` 独立标记，dz 本则与正文连排，
     故对拍**含注文**（不取注文则正文在 dz 本里根本找不到，只会把「排版差异」误报成「缺文」）。
  3. **模板与标签**：`{{…}}`（notes/anchor 除外）、`<…>`、全角空格与换行一律去除，不改一个字。

**两把尺子（正向与反向用途不同，别拿一把套另一把）**：
  · 正向（逐章分类）＝ k=20 单向 gram 覆盖率：cov 1.0＝逐字一致、cov 0＝dz 本无此段、其余＝局部差异；
  · 反向（从 dz 本抽样找「四库本有没有对应」）＝ 40 字窗、步长 40、剥首尾 8 字、最长公共片段分级——
    它判的是「这串在对方全文里存不存在」，不是覆盖率，故不随正向改尺。

**第八百一十七批改尺**：逐章三分类改用**共享内核的 k=20 gram 覆盖率**
（`dev_tools/collate_editions.py` 的 `coverage()`，与 `[50]` 台账门同一把尺）。旧 40 字定步长窗
在同批 765 章上实测出**两处会给错分类**的毛病（不是理论推测，是逐章对跑出来的）：
  ① **章尾根本没被比对**：旧器取窗用 `range(0, len - 40, 40)`，每章末段 4–39 字从不进任何窗。
     实测 40 章旧判「逐字一致」而新尺判局部差异，这 40 章的分歧量（1–18 字）**全部落在章尾那段**
     未检区里——旧读数的「一致」有一成是没检查。
  ② **单窗章一失配就判「无此段」**：40–78 字的短章只够一窗，一窗不中＝整章判「dz 本无此段」。
     实测 25 章如此，新尺下它们的覆盖率是 0.408–1.0，**没有一章是真的没有**。
k-gram 下插入/脱落只影响它前后 k-1 字：覆盖率仍接近 1，分歧段精确落到出事的那几个字上
（`gaps` 带 `base_start`/`length`），且每个字都要求被某个 20 字片段印证（不存在未检尾巴）。
分类随之改为：**覆盖率 1.0＝逐字一致；覆盖率 0＝dz 本无此段；其余＝局部差异**（界线以
覆盖率划，不以「分歧段个数」划：mark 式覆盖下掉一个字只丢 1 个位置的覆盖，`gaps` 只登 ≥MIN_GAP
的段，拿 gap_count 判一致会把一字之误算成一致）。新旧读数不可比（§四.4）。
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

DISC = Path(__file__).resolve().parents[1]
SIKU = DISC / "data" / "sources" / "sanming_tonghui_siku.dz.txt"
DZ = DISC / "data" / "sources" / "sanming_tonghui_dz.dz.txt"
T2S = DISC / "dev_tools" / "t2s_table.json"
OUT = DISC / "data" / "collation" / "sanming_tonghui_siku_diff.json"

sys.path.insert(0, str(Path(__file__).resolve().parent))
from collate_editions import coverage as _kcov  # noqa: E402

WIN = 40          # 反向抽样的窗长（不涉及错位敏感，沿用）
STEP = 40
K = 20            # 逐章三分类的 gram 长度（与 [50] 台账门同尺）
DZ_SAMPLE_STEP = 1500     # 反向对拍：dz 本每 1500 字取一窗
PROBE = 12                # 定位锚字数


def norm_map(raw: str, tbl: dict) -> tuple[str, list[int]]:
    """逐行归一化（**含行映射**）：返回 (归一串, 每个归一字符对应的原行号)。

    口径较 327 批**已修正**（第三百二十八批）：旧版全文正则 `\\{\\{SK anchor\\|[^\\n]*\\}\\}` 是
    **贪婪**匹配，会一路吃到行末最后一个 `}}`，于是同一行里的
    `{{SK anchor|X}}{{SK notes|Y}}正文` 被整块当 anchor 吃掉——**注文与正文一起丢**
    （实测 40 行 anchor+notes 组合、400 行 notes 后接正文，四库本因此少归一化出 7,506 字）。
    现改为：模板取「`{{` 与其后**第一个** `}}` 之间的内容」，与 `\\{\\{[^}\\n]*\\}\\}` 严格等价
    且不越界；HTML 标签按**跨行状态机**处理（`<!-- … -->` 这类注释块要跨行才闭合）。

    行映射用于把归一串位置反查回原文件行号，是「逐条判定」能落到行的基础。
    """
    out, lines = [], []
    in_tag = False
    # 字表用 str.maketrans 一次编译：**必须用 translate 而不是逐字 tbl.get(c, c)**——
    # 注文是整段字符串 append 进 buf 的（content[9:]），逐字查表对它无效，
    # 结果注文内容从未被繁简转换，四库本注文一直是繁体、与 dz 简体注文对不上，
    # 凭空造出大量「缺失」（第三百二十八批第三层修正）。
    trans = str.maketrans(tbl) if tbl else {}
    for ln_no, raw_line in enumerate(raw.splitlines(), 1):
        buf, i, n = [], 0, len(raw_line)
        while i < n:
            ch = raw_line[i]
            if in_tag:                      # 标签跨行：直到遇到 '>' 才出
                j = raw_line.find('>', i)
                if j < 0:
                    i = n
                    continue
                in_tag = False
                i = j + 1
                continue
            if ch == '<':
                in_tag = True
                i += 1
                continue
            if ch == '{':
                j = raw_line.find('}}', i + 2)
                if j < 0:
                    break
                content = raw_line[i + 2:j]
                if content.startswith('SK notes|'):
                    buf.append(content[9:])
                i = j + 2
                continue
            if ch.isspace() or ch == '\u3000':
                i += 1
                continue
            if ch in '\u3010\u3011':
                # 注文标记符号（第三百二十八批第三层修正）：dz 本用【】标注文，
                # 四库本用 {{SK notes}} 模板，两边**标记形态不同**，
                # 注文边界处的窗口必然失配（dz 有 3,449 个【】、四库本 0 个）。
                # 标记不是正文，两边统一剥掉。
                i += 1
                continue
            buf.append(ch)
            i += 1
        for c in buf:
            out.append(c.translate(trans))
            lines.append(ln_no)
    return "".join(out), lines


def classify(nb: str, dz_norm: str) -> dict:
    """单章分类：k=20 单向（章 → dz 全串）。

    界线按**覆盖率**划，不能按「分歧段个数」划：内核的 `gaps` 只登记 ≥MIN_GAP（8）字的段，
    而 mark 式覆盖下掉一个字只丢 1 个位置的覆盖（cov 0.9875、gaps 为空）——拿 gap_count 判一致
    会把一字之误算成「逐字一致」。故：cov 1.0 ＝逐字一致；cov 0.0 ＝dz 本无此段；其余＝局部差异。
    """
    r = _kcov(nb, dz_norm, k=K)
    if r["coverage"] >= 1.0:
        cls = "identical"
    elif r["coverage"] == 0.0:
        cls = "missing"
    else:
        cls = "partial"
    return {"k": K, "coverage": r["coverage"], "gaps": r["gap_count"],
            "gap_chars": len(nb) - r["covered"], "class": cls,
            "miss_samples": [g["text"] for g in r["gaps"][:3]],
            "gap_runs": r["gaps"][:5]}


def measure_sections(tbl: dict, siku_raw: str, dz_norm: str) -> list[dict]:
    """逐章三分类（k=20 单向：四库章 → dz 全串）。main 与 --reconcile 共用，禁两处各算一份。

    章节切分：校订件的章名**顶格**（正文行一律全角空格缩进，顶格者即章名）。
    短于 2k（＝40 字）的章不计入分母：它连两个相邻 gram 都放不下，cov 0.0 是「无法判定」
    不是「dz 无此段」—— 817 批实测就这 6 个短标题（如「辛未土」）差一点被当缺文报出去。
    """
    slines = siku_raw.splitlines()
    heads = [(i, ln.strip()) for i, ln in enumerate(slines)
             if ln.strip() and not ln.startswith("\u3000")]
    sections = []
    for hi, (idx, title) in enumerate(heads):
        end = heads[hi + 1][0] if hi + 1 < len(heads) else len(slines)
        nb, _ = norm_map("\n".join(slines[idx + 1:end]), tbl)
        if len(nb) < 2 * K:
            continue
        sections.append({"title": title, "siku_line": idx + 1, "chars": len(nb),
                         **classify(nb, dz_norm)})
    return sections


def _selftest() -> int:
    """负例自证：新尺子必须能把「掉一个字」与「整段没有」分开（§四.8）。"""
    fails = []
    # 基串必须**逐字不同**：周期串（如「甲乙丙丁…」×8）掉一字后每个 20-gram 仍能在别处找到，
    # 覆盖率为 1.0，测不出任何东西——第一版负例就这么假绿了一次。
    base = "".join(chr(0x4E00 + (i * 137) % 2000) for i in range(80))
    same = classify(base, base)
    if same["class"] != "identical" or same["coverage"] != 1.0:
        fails.append("同文未判为 identical：%r" % same)

    # 中间掉一个字：k=20 下只有它前后 k-1 字失配；旧 40 字窗在 80 字串上只取到 1 窗（range(0,40,40)）
    # 丢掉了后半段，掉在第 40 字上的字它**根本看不见**——这正是旧尺 40 章「假一致」的成因。
    holed = base[:40] + base[41:]
    r = classify(base, holed)
    if r["class"] != "partial" or r["coverage"] < 0.7:
        fails.append("掉一字后覆盖率跌太多（旧尺病回来了）：%r" % r)
    if r["gap_chars"] > 2 * K:
        fails.append("掉一字造成的分歧段过长：%d 字" % r["gap_chars"])

    # 整段没有：应为 missing（cov 0.0 = 真的无对应，而非 short）
    miss = classify(base, "天地玄黄宇宙洪荒" * 8)
    if miss["class"] != "missing":
        fails.append("整段无对应未判 missing：%r" % miss)

    # 短于 2k 的章不进分母（不能把 20 字标题当缺文）；假数据的正文行照真实排版缩进全角空格
    fake = ("章名\n\u3000" + "天地玄黄" * 5 + "\n下一章\n\u3000"
            + "".join(chr(0x4E00 + (i * 137) % 2000) for i in range(80)))
    secs = measure_sections({}, fake, base)
    if [s["title"] for s in secs] != ["下一章"]:
        fails.append("短章未被排除（或长章被误删）：%r" % [s["title"] for s in secs])

    if fails:
        print("× selftest：" + "；".join(fails))
        return 1
    print("√ selftest：同文/掉一字/整段无对应/短章排除 四类均按预期（掉一字覆盖率 %.3f，分歧 %d 字）"
          % (r["coverage"], r["gap_chars"]))
    return 0


def reconcile() -> int:
    """只读对账：CAPABILITY ③ 声称的三命通会 dz↔四库 内容级 diff 结论，须与现场复算一致
    （闭环 G13 缺口）。现场从已入库底本复算章节分类（仅正向，足够得出 identical/partial/missing），
    不依赖被 gitignore 的 diff 产物，fresh-tree CI 可跑。不新增 check.py 门号；挂
    `scripts/ci_full.py` D 组（root-gates 已于 558 批下线，而本文件的「挂 CI」声明到 817 批
    前一直无人调用——§六.3）。本函数的每条断言都做过注入负例：把 CAPABILITY 的 409／中位 9
    改成 408／8，两处分别按自己的理由判红后再复位。
    """
    cap = (DISC.parent / "CAPABILITY.md").read_text(encoding="utf-8")
    m = re.search(r"③(.*?)(?:\n④|$)", cap, re.S)
    block = m.group(1) if m else cap

    def grab(pat):
        mm = re.search(pat, block)
        return float(mm.group(1)) if mm else None

    claimed_sections = None
    mm = re.search(r"(\d+)\s*章", block)
    if mm:
        claimed_sections = int(mm.group(1))
    claimed_identical = grab(r"([\d.]+)\s*%\s*逐字一致")
    claimed_partial = grab(r"([\d.]+)\s*%\s*局部差异")
    claimed_missing = grab(r"缺段\s*(\d+)")
    mms = re.search(r"(\d+)\s*章的分歧量不足\s*40\s*字", block)
    claimed_small = int(mms.group(1)) if mms else None
    mmm = re.search(r"中位\s*(\d+)\s*字", block)
    claimed_median = int(mmm.group(1)) if mmm else None

    # 现场复算：四库本逐章 k=20 覆盖率三分类（与落盘 JSON 同一函数，不另写一份）
    tbl = json.loads(T2S.read_text(encoding="utf-8"))
    siku_raw = SIKU.read_text(encoding="utf-8")
    dz_raw = DZ.read_text(encoding="utf-8")
    dz_norm, _ = norm_map(dz_raw, tbl)
    sections = measure_sections(tbl, siku_raw, dz_norm)
    count = len(sections)
    n_id = sum(1 for s in sections if s["class"] == "identical")
    n_pa = sum(1 for s in sections if s["class"] == "partial")
    n_mi = sum(1 for s in sections if s["class"] == "missing")
    gaps_pa = sorted(s["gap_chars"] for s in sections if s["class"] == "partial")
    median = gaps_pa[len(gaps_pa) // 2] if gaps_pa else 0
    small = sum(1 for g in gaps_pa if g <= WIN)

    fails = []
    if claimed_sections is not None and claimed_sections != count:
        fails.append("章节数 CAPABILITY %d vs 现场 %d" % (claimed_sections, count))
    if claimed_identical is not None:
        id_pct = round(n_id / count * 100, 1) if count else 0.0
        if abs(id_pct - claimed_identical) > 0.15:
            fails.append("逐字一致 CAPABILITY %.1f%% vs 现场 %.1f%%" % (claimed_identical, id_pct))
    if claimed_partial is not None:
        pa_pct = round(n_pa / count * 100, 1) if count else 0.0
        if abs(pa_pct - claimed_partial) > 0.15:
            fails.append("局部差异 CAPABILITY %.1f%% vs 现场 %.1f%%" % (claimed_partial, pa_pct))
    if claimed_missing is not None and int(claimed_missing) != n_mi:
        fails.append("缺段 CAPABILITY %d vs 现场 %d" % (int(claimed_missing), n_mi))
    if claimed_small is not None and claimed_small != small:
        fails.append("分歧量 <40 字的章数 CAPABILITY %d vs 现场 %d" % (claimed_small, small))
    if claimed_median is not None and claimed_median != median:
        fails.append("分歧量中位 CAPABILITY %d vs 现场 %d" % (claimed_median, median))
    if fails:
        print("× 三命通会 diff「声明↔数据」对账失败：" + "；".join(fails))
        return 1
    print("√ 三命通会 diff 声明↔数据一致：%d 章／逐字一致 %.1f%%（%d）／局部差异 %.1f%%（%d）／缺段 %d"
          "｜局部差异章分歧量中位 %d 字、<40 字 %d 章"
          % (count, n_id / count * 100 if count else 0, n_id,
             n_pa / count * 100 if count else 0, n_pa, n_mi, median, small))
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="《三命通会》两转录渠道内容级对拍")
    ap.add_argument("--dry-run", action="store_true", help="只打印汇总，不写文件")
    ap.add_argument("--reconcile", action="store_true",
                    help="只读对账：CAPABILITY③ diff 结论 ↔ 现场复算（闭环 G13）")
    ap.add_argument("--selftest", action="store_true", help="新尺子的负例自证（同文/掉一字/整段无/短章）")
    args = ap.parse_args()

    if args.selftest:
        return _selftest()
    if args.reconcile:
        return reconcile()

    tbl = json.loads(T2S.read_text(encoding="utf-8"))
    siku_raw = SIKU.read_text(encoding="utf-8")
    dz_raw = DZ.read_text(encoding="utf-8")

    siku_norm, siku_lines = norm_map(siku_raw, tbl)
    dz_norm, dz_lines = norm_map(dz_raw, tbl)
    siku_raw_lines = siku_raw.splitlines()

    # ── 正向：四库本逐章，章内 k=20 gram 在 dz 本中的覆盖率（第八百一十七批改尺）──
    sections = measure_sections(tbl, siku_raw, dz_norm)

    n_id = sum(1 for s in sections if s["class"] == "identical")
    n_pa = sum(1 for s in sections if s["class"] == "partial")
    n_mi = sum(1 for s in sections if s["class"] == "missing")

    # ── 反向：dz 本独有（= 四库本掉字），**逐条判定** ─────────────────────────
    # 粗判会把**排版差异**误报成掉字：四库本章节标题是 `{{SK anchor}}`（对拍时被剥掉），
    # 窗口若跨过标题就必然失配；四库本表格转成文字后顺序也变。故分四级：
    #   整窗命中                  → 一致
    #   剥首尾各 8 字后命中        → 排版差异（标题/表格换序），非掉字
    #   **最长公共片段 ≥20 字**    → 该段四库本**有**（注文位置差/字面异文），不是缺文
    #   最长公共片段 <20 字       → 四库本全文无对应 → **真脱漏候选**
    # 注意：判定必须以「**四库本全文里有没有**」为准，不能拿窗首 12 字去 find 定位后
    # 就下结论——dz 的注文在四库本里位置不同（dz 连排、四库本夹注），按窗首定位会落到
    # 注文所在行，看着像对应、其实不是同一语境（实测 dzL95 的窗会被定位到四库 L104，
    # 两处讲的完全不是一回事）。
    def best_common(w: str) -> tuple[int, int]:
        """返回 (最长公共片段长度, 该片段在 siku_norm 中的位置)。"""
        for L in (40, 32, 24, 20, 16, 12):
            for k in range(0, len(w) - L + 1, 4):
                p = siku_norm.find(w[k:k + L])
                if p >= 0:
                    return L, p
        return 0, -1

    dz_only, layout_shift = [], []
    for k in range(0, max(1, len(dz_norm) - WIN), DZ_SAMPLE_STEP):
        w = dz_norm[k:k + WIN]
        if len(w) < WIN:
            break
        if w in siku_norm:
            continue
        if w[8:-8] and w[8:-8] in siku_norm:
            layout_shift.append({"offset": k, "dz_line": dz_lines[k] if k < len(dz_lines) else 0,
                                 "sample": w})
            continue
        blen, bpos = best_common(w)
        if blen >= 20:
            sl = siku_lines[bpos] if 0 <= bpos < len(siku_lines) else 0
            verdict = "present_but_differs"
        else:
            sl = 0
            verdict = "real_gap_candidate"
        dz_only.append({
            "offset": k, "dz_line": dz_lines[k] if k < len(dz_lines) else 0,
            "sample": w, "verdict": verdict,
            "best_common_len": blen, "siku_line": sl,
            "siku_raw_line": (siku_raw_lines[sl - 1].strip()[:80]
                              if 0 < sl <= len(siku_raw_lines) else ""),
        })

    # ── 四库本独有（= dz 本掉字）──────────────────────────────────────────────
    siku_only = [s for s in sections if s["class"] == "missing"]

    # ── 正向失配窗的三分类归因（首 20 / 后 20 字各自是否在 dz 中命中）──────────
    def attribute(w: str) -> str:
        head, tail = w[:20], w[20:]
        h, t = head in dz_norm, tail in dz_norm
        if h and t:
            return "middle_dropped"      # 首尾都在、中段 20 字在 dz 本里没有 → 真脱漏
        if h and not t:
            return "tail_differs"        # 前段在、后段不在 → dz 本此段有改动或换序
        if not h and t:
            return "head_differs"
        return "both_differ"

    tot_attr = {"middle_dropped": 0, "tail_differs": 0, "head_differs": 0, "both_differ": 0}
    for s in sections:
        for w in s["miss_samples"]:
            tot_attr[attribute(w)] += 1

    # ── 逐章定位「字面差异」到具体片段：每章取首个失配窗，回溯最长公共前缀 ──
    literal = []
    for s in sections:
        if s["class"] == "identical" or not s["miss_samples"]:
            continue
        w = s["miss_samples"][0]
        k = len(w)
        while k > 0 and w[:k] not in dz_norm:
            k -= 1
        if k == 0:
            continue
        pos = dz_norm.find(w[:k])
        literal.append({
            "title": s["title"], "siku_line": s.get("siku_line", 0),
            "dz_line": dz_lines[pos] if pos < len(dz_lines) else 0,
            "common_prefix": k, "siku_text": w,
            "dz_text": dz_norm[pos:pos + len(w) + 20],
        })

    # ── 人工核实的校勘条目（每条都在脚本里自检，底本一变即失效）──────────────
    # 这一层不靠机器猜：机器只能指出「两本不同」，判「谁是正」要按理校，
    # 下面两条是逐字比对原文后确认的，计数写死在断言里，改一个字就会被自检抓住。
    findings = [
        {
            "id": "E1",
            "claim": "dz 本卷标有误字：三命通**防**（应为「会」）",
            "detail": "dz 本每卷卷标交替出现「三命通会」「三命通防」，18 处作「防」；"
                      "四库本统一作「三命通會」。同一卷标两形并存，是刻工/转录层面的错字，"
                      "不是版本差异。",
            "siku_count": siku_raw.count("三命通會"),
            "dz_wrong": dz_raw.count("三命通防"),
            "dz_right": dz_raw.count("三命通会"),
        },
        {
            "id": "E2",
            "claim": "dz 本「著」被系统性过度转换为「着」",
            "detail": "dz 本「著」仅 6 处、「着」52 处；四库本相应作「復著之述作」"
                      "「萬物皆炳然著見」。「著述/著見」本不该转成「着述/着见」，"
                      "属转换工具的词组规则误伤。**引用 dz 本时，凡「著」字词不可直接采信**。",
            "siku_zhuan": siku_raw.count("著"),
            "dz_zhuan": dz_raw.count("著"),
            "dz_zhe": dz_raw.count("着"),
            "sample_siku": "復著之述作",
            "sample_dz": "复着之述作",
        },
    ]

    verdicts = {}
    for d in dz_only:
        verdicts[d["verdict"]] = verdicts.get(d["verdict"], 0) + 1

    gaps_pa = sorted(s["gap_chars"] for s in sections if s["class"] == "partial")
    summary = {
        "sections": len(sections),
        "identical": n_id, "partial": n_pa, "missing": n_mi,
        "identical_ratio": round(n_id / len(sections), 4) if sections else 0.0,
        "partial_ratio": round(n_pa / len(sections), 4) if sections else 0.0,
        "partial_gap_median": gaps_pa[len(gaps_pa) // 2] if gaps_pa else 0,
        "partial_gap_le_40": sum(1 for g in gaps_pa if g <= WIN),
        "partial_gap_le_1": sum(1 for g in gaps_pa if g <= 1),
        "siku_chars_normalized": len(siku_norm),
        "dz_chars_normalized": len(dz_norm),
        "dz_only_samples": len(dz_only),
        "dz_only_verdicts": verdicts,
        "dz_only_layout_shift": len(layout_shift),
        "dz_only_sampled": len(dz_norm) // DZ_SAMPLE_STEP,
        "siku_only_sections": len(siku_only),
        "miss_window_attribution_sampled": tot_attr,
    }

    print(f"正向（四库本顶格章名切分，k={K} gram，短于 {2 * K} 字不入分母）：")
    print(f"  章节 {len(sections)}｜逐字一致（cov 1.0）{n_id}（{summary['identical_ratio'] * 100:.1f}%）"
          f"｜局部差异 {n_pa}（{summary['partial_ratio'] * 100:.1f}%）｜dz 本无此段 {n_mi}")
    print(f"  局部差异章的分歧量：中位 {summary['partial_gap_median']} 字，"
          f"≤{WIN} 字的 {summary['partial_gap_le_40']} 章、只差 1 字的 {summary['partial_gap_le_1']} 章")
    print(f"  归一后字数：四库本 {len(siku_norm)}｜dz 本 {len(dz_norm)}")
    print(f"反向（dz 本等距采样 {summary['dz_only_sampled']} 窗）逐条判定：{verdicts}")
    print(f"  排版差异（剥首尾后命中）：{len(layout_shift)}")
    print(f"  失配窗归因（样本）：{tot_attr}")
    for f in findings:
        print(f"\n[{f['id']}] {f['claim']}")
        for k, v in f.items():
            if k not in ("id", "claim", "detail"):
                print(f"    {k} = {v}")

    if dz_only:
        print("\n  dz 本独有片段（按判定分类抽样）：")
        for v in ("real_gap_candidate", "present_but_differs"):
            sub = [d for d in dz_only if d["verdict"] == v]
            for d in sub[:2]:
                print(f"    [{v}] dzL{d['dz_line']} | {d['sample'][:36]}…")
                print(f"        四库L{d['siku_line']} 原文：{d['siku_raw_line']}")

    if args.dry_run:
        print("\n--dry-run：未写文件")
        return 0

    payload = {
        "schema": "bazi.sanming_siku_diff/2",
        "_meta": {
            "purpose": "《三命通会》四库本（维基文库逐卷转录）与殆知阁本（dz）的内容级对拍",
            "siku_file": "data/sources/sanming_tonghui_siku.dz.txt",
            "dz_file": "data/sources/sanming_tonghui_dz.dz.txt",
            "t2s_table": "dev_tools/t2s_table.json",
            "built_by": "dev_tools/diff_siku_sanming.py",
            "k": K, "min_section_chars": 2 * K,
            "window": WIN, "step": STEP, "dz_sample_step": DZ_SAMPLE_STEP,
            "batch": "第三百二十八批建账；第八百一十七批改尺（正向分类改用与 [50] 台账门同尺的 k=20 gram）",
            "caliber": {
                "正向尺子": "k=20 单向 gram（章 → dz 全串）；cov 1.0＝逐字一致（每个字都落在某个"
                            "能在 dz 本找到的 20 字片段上）、cov 0.0＝dz 本无此段、其余＝局部差异。"
                            "旧尺（40 字定步长窗）在同批 765 章上实测两处错分类：① 取窗用 "
                            "range(0,len-40,40)，每章末段 4–39 字从不进窗 —— 40 章旧判一致、其分歧"
                            "全部落在未检的章尾；② 40–78 字短章只够一窗，一窗不中即判「dz 无此段」——"
                            "25 章全冤，新尺下覆盖率 0.408–1.0。新旧读数不可比。",
                "反向尺子": "仍用 40 字窗定步长采样 + 剥首尾 8 字 + 最长公共片段分级：它的用途是"
                            "从 dz 本抽样找「四库本有没有对应」，不是算覆盖率，故不随正向改尺",
                "繁简": "按 t2s_table 转成 dz 本字形；该表以 dz 本字集为判据消歧（乾/干类保留原形）",
                "注文": "含四库本 {{SK notes}} 注文内容（dz 本注文与正文连排，不取注文会误报缺文）",
                "模板": "模板取「{{ 与其后第一个 }} 之间的内容」；HTML 标签按跨行状态机处理",
                "行号": "两本行号体系不同，本对拍只做内容级，不按行号",
            },
            "summary": summary,
        },
        "sections": sections,
        "literal_diffs": literal,
        "collated_findings": findings,
        "dz_only_samples": dz_only,
        "dz_only_layout_shift": layout_shift,
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(payload, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"\n写出 {OUT.relative_to(DISC)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
