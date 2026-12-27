# -*- coding: utf-8 -*-
"""阅读定界器（R2 批）：把古籍底本按卷/章切块，生成稳定锚点。

用法：
    python library/reading/prepare.py <底本.txt> --book-id B001 --out <输出目录>
    python library/reading/prepare.py --selftest   # G/H/I 模式标题判据内存负例自证

产出：
    manifest.json   — 书级清单（book_id/source_sha256/chapters 枚举）
    parents.jsonl   — 逐段锚点行（anchor/line/text/chapter_id）

锚点格式：Bxxx#Jxx-Cxx-Pxxxx（书#卷-章-段），与 FunnelRead Sxxx#Cxxx-Pxxxx 同构。
切块规则：正文按多套带体裁锚的章标题切块（章第X、…论/传/问答第X、辟…之谬、
总断…直解、问答附占验、第X问等）；若正文区完全没有这些既有形态标题，回退到
「中文序号＋顿号」小节标题（NUM_SECTION_RE，排除句读以防正文序号句误切）。
「卷之X」只更新卷号、不单独成章；TOC 区（正文前的目录）不切块。
2026-12-27（第八百六十五批）加 I 模式《》章标题：锚为整行以《》圈起来的
章名（可带全角空格，可选紧随的短说明尾巴，如《论五行生剋制化》各有所喜所害例）；
排除《诗诀》★…、《甲》★…这类「短标题＋★＋正文」的歌诀行，避免正文误切。
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

# 章/卷边界正则（正文中的标题行）
# 标题模式（可多套并存——不同书体例不同，2026-12-14 加第二本后扩面）：
#   A. 「八卦章第一」「月将章第十六」        —— 《增删卜易》体例
#   B. 「用神分类定例第一」「世应论用神第二」  —— 《卜筮正宗》十八论体例
#   C. 「卷之一」「增删卜易卷之一」           —— 卷标记（A 书用；B 书无卷标）
# 通用原则：**书名不得写进正则**。判据只认「标题形态」，不认具体是哪本书。
#
# **标题可与正文同行**（2026-12-14 加第二本时实测）：《卜筮正宗》有
# `世应论用神第二 凡卦中世应二爻，世为自己…` 这种「标题 + 空格 + 正文」的行。
# 旧写法要求整行就是标题（`\s*$`），这类行全被当正文 → 12 章里最后一张吞掉 2456 段。
# 现在允许多一个可选的「空格 + 正文尾巴」，标题后的正文仍进 parents（不丢字）。
# 放宽要**有锚**：曾试过 `^\S{2,16}第X$` 这种裸放宽，实测《增删卜易》命中 249 条
# （TOC 里每行一条，全被当章标题）——0 区分度。所以每个模式都必须带体裁后缀。
_CN = "[一二三四五六七八九十百又]+"
CHAPTER_RES = (
    # A：章第X（《增删卜易》体例），可带同行正文尾巴
    re.compile(rf"^(\S{{1,30}}章第{_CN}章?)(?:[ \u3000]+(.+))?$"),
    # B：《卜筮正宗》十八论体例——论名以这些体裁词收尾再接序号：
    #    定例／论／传／评论／正传／问答（「用神问答第三」此前漏在集合外）
    re.compile(rf"^(\S{{2,14}}(?:定例|论|传|正传|问答)第[一二三四五六七八九十]+)"
               r"(?:[ \u3000]+(.+))?$"),
    # C：「世应论用神第二」——体裁词在**中间**、后面还有宾语再接序号。
    #    锚是「论 + 1–6 字宾语 + 第X」，仍算有体裁锚（不是裸 `第X`）。
    re.compile(rf"^(\S{{2,10}}论\S{{1,6}}第[一二三四五六七八九十]+)"
               r"(?:[ \u3000]+(.+))?$"),
    # D：《卜筮正宗》正文主体——「辟/辨 + 书名或星名 + 之谬」的驳误节，
    #    以及「黄金策总断千金赋直解」这类体裁词收尾的专论节。
    #    锚是「辟/辨…之谬」「…直解/总断」，都是强体裁形态（不是裸短行）。
    re.compile(r"^([辟辨]\S{2,20}之谬)(?:[ \u3000]+(.+))?$"),
    re.compile(r"^(\S{2,20}总断\S{0,10}直解)(?:[ \u3000]+(.+))?$"),
    # E：《卜筮正宗》末部——「十八问答附占验」（数字＋问答体）与「何知章」
    #    （歌诀章）。锚是「问答附占验」体裁词与「何知章」。
    re.compile(r"^(\S{1,8}问答附占验)(?:[ \u3000]+(.+))?$"),
    re.compile(r"^(何知章)(?:[ \u3000]+(.+))?$"),
    # F：问答体小节「第一问：…」（带同行问句尾巴）。锚是「第X问＋冒号」，
    #    散文里不会出现这个形态。
    re.compile(rf"^(第{_CN}问[:：])(?:[ \u3000\t]+(.+))?$"),
)
# G（2026-12-26 第四本《卜筮全书》）：「一、纳甲法：」「二十、蚕桑章：二首」这类
# **序号＋顿号**的小节标题。仅当正文区**完全没有** A–F 形态的章标题时启用（fallback），
# 已有章结构的书不受影响——这样既补上 0 章底本的切块面，又不冒裸「第X」那种
# 零区分度的风险（序号用中文数字＋顿号，标题后可选冒号说明，如「三首」）。
# 标题与冒号后说明均排除句读标点：实测《卜筮全书》正文有「一、动爻可以生克动爻；」
# 「一、二、三世在内卦，故曰非遥；」这类**带序号的正文句**，若允许标点会被误切为章。
NUM_SECTION_RE = re.compile(
    rf"^([一二三四五六七八九十百]{{1,4}}、[^\s:：，。；;！？（）()]{{1,12}})"
    rf"(?:[:：][^\s:：，。；;！？（）()]{{0,10}})?$"
)
# H（2026-12-27 第六本《文王金钱课》）：卦名＋四字吉凶象的课辞条目
#   例「乾为天（困龙得水）」「天山 遁 （浓云蔽日）」。四字限制把「混天甲子（地支从下往上装）」
#   这类前编说明排除；只在正文区既无 A–F 章标题、也无 G 序号小节时启用。
HEXAGRAM_RE = re.compile(r"^([\u4e00-\u9fff\s]{2,8}（[\u4e00-\u9fff]{4}）)$")
# I（2026-12-27 第八百六十五批《渊海子平》）：章名整体以《》圈起、可带全角空格，
# 允许标题后紧随一个 ≤12 字的短说明（不含★）。《诗诀》★…／《甲》★…这类「短标题＋
# ★＋正文」的歌诀行必须排除——★ 是书内诗诀正文标记，不是标题尾巴。
BOOK_TITLE_RE = re.compile(r"^(《[一-鿿\s]{2,30}》)((?:(?!★).){0,12})$")
VOLUME_RE = re.compile(r"^(?:[^\s]{1,8})?卷之([一二三四五六七八九十]+)\s*$")
# 类目行（《卜筮正宗》黄金策直解内部的分类小节）：2–5 字、无标点、独立成行。
# 「天时／年时／身命／婚姻／产育／病症／求财／家宅…」共 40+ 个。判据：
#   ① 长度 2–5 字；② 不含任何标点；③ 是纯汉字（防表格碎行、数字、英文混入）。
# 误报防线：只统计「同书已出现 ≥ 6 个同类行」时才启用——单一候选行可能只是
# 段首短句，成批出现才是类目形态。
CAT_HEAD_RE = re.compile(r"^[\u4e00-\u9fff]{2,5}$")
_CAT_MIN_HITS = 6
CN_NUM = {"一": 1, "二": 2, "三": 3, "四": 4, "五": 5, "六": 6, "七": 7,
          "八": 8, "九": 9, "十": 10, "百": 100}


def _match_chapter(s: str) -> tuple[str, str, int] | None:
    """返回 (章标题, 同行正文尾巴或空串, 模式序号)，否则 None。多套模式按序试。"""
    for rx_i, rx in enumerate(CHAPTER_RES):
        m = rx.match(s)
        if m:
            tail = (m.group(2) or "").strip()
            return m.group(1), tail, rx_i
    return None


def _match_numbered_section(s: str) -> tuple[str, str, int] | None:
    """G 模式：序号＋顿号的小节标题。尾巴（冒号后如「三首」）不作为正文。"""
    m = NUM_SECTION_RE.match(s)
    if m:
        return m.group(1), "", len(CHAPTER_RES)
    return None


def _match_hexagram_heading(s: str) -> tuple[str, str, int] | None:
    """H 模式：卦名＋四字吉凶象（如「乾为天（困龙得水）」）。"""
    m = HEXAGRAM_RE.match(s)
    if m:
        return m.group(1), "", len(CHAPTER_RES) + 1
    return None


def _match_bracketed_heading(s: str) -> tuple[str, str, int] | None:
    """I 模式：《》章标题，可选紧随 ≤12 字且不含★的短说明；正文歌诀行不收。"""
    m = BOOK_TITLE_RE.match(s)
    if not m:
        return None
    title = re.sub(r"[\s\u3000]+", "", m.group(1))[1:-1]
    tail = re.sub(r"[\s\u3000]+", "", m.group(2))
    return (title + tail) if tail else title, "", len(CHAPTER_RES) + 2


def cn2int(s: str) -> int:
    """简单中文数字转换（够用到 130）。"""
    if not s:
        return 0
    total, cur = 0, 0
    for ch in s:
        if ch in CN_NUM:
            v = CN_NUM[ch]
            if v >= 10:
                total += (cur or 1) * v
                cur = 0
            else:
                cur = v
        elif ch == "又":
            continue  # 「第又二十六」= 26 的异写
    return total + cur


def _section_fallback(lines: list[str]) -> tuple[dict[int, tuple[str, str]], list[str]]:
    """仅用于常规切分失效的底本，标题须能在原行定位。无标题时保留全文供核对。"""
    body = {i: s.strip() for i, s in enumerate(lines) if s.strip()}
    notes: list[str] = []
    numbered = {i: m for i, s in body.items()
                if (m := re.match(r"^([1-9]\d{0,2})[、．](.+)$", s))}
    numbers = [int(m[1]) for m in numbered.values()]
    if len(numbers) >= 3 and numbers == sorted(set(numbers)) and numbers[0] == 1:
        if numbers[-1] != len(numbers):
            notes.append("条目编号有缺口，需核对缺文或合并情况")
        # 序号后紧跟正文且无分隔时，保留整段，不能猜测标题长度。
        return {i: (body[i], "") if re.fullmatch(r"[一-鿿]{2,12}", m[2])
                else (body[i][:m.start(2)], m[2]) for i, m in numbered.items()}, notes

    volumes = {i: s for i, s in body.items()
               if re.fullmatch(r"[㐀-鿿]{1,12}[卷巻]第?[首上中下一二三四五六七八九十]{1,3}", s)}
    numbered_essays = {i: s for i, s in body.items()
                       if re.fullmatch(rf"[一-鿿]{{1,8}}篇{_CN}", s)}
    if len(numbered_essays) >= 3:
        volumes.update(numbered_essays)
        volumes = dict(sorted(volumes.items()))
    if not volumes:
        volumes = {i: s for i, s in body.items()
                   if re.fullmatch(r"卷[一二三四五六七八九十]{1,3}\s+[一-鿿-]{1,20}", s)}
    essays = {i: s for i, s in body.items()
              if re.fullmatch(r"[一-鿿]{2,8}(?:篇|问答|序)", s) and not s.endswith("程序")}
    if len(volumes) >= 3 or len(essays) >= 6:
        headings = volumes if len(volumes) >= 3 else essays
        # 目录和正文均有同一串标题。只跳过重复出现前的密集目录区。
        seen: set[str] = set()
        start = min(headings)
        for i, title in headings.items():
            if title in seen:
                if len(seen) >= 3 and i - start <= 10 * len(seen):
                    start = i
                break
            seen.add(title)
        result = {}
        previous = None
        for i, title in headings.items():
            if i < start:
                continue
            # 卷末重题不另起一卷。
            label = re.split(r"[卷巻]", title)[-1] if headings is volumes else title
            if label == previous:
                continue
            result[i] = (title, "")
            previous = label
        if len(result) >= 2:
            if len(set(result.values())) != len(result):
                notes.append("多处标题重复，须核对是否重复转录或多版本合订")
            ordinals = [cn2int(m[1]) for title, _ in result.values()
                        if (m := re.search(rf"[卷巻]第?({_CN})(?:\s|$)", title))]
            if ordinals and ordinals != list(range(1, len(ordinals) + 1)):
                notes.append("卷号不连续，须核对缺卷或漏标")
            return result, notes

    parts = {i: (s[:2], s[2:].strip()) for i, s in body.items()
             if re.fullmatch(r"[上中下]篇(?:\s+.+)?", s)}
    if len(parts) >= 2:
        return parts, notes
    topics = {i: (s, "") for i, s in body.items()
              if re.fullmatch(r"[论論][一-鿿]{1,10}|[一-鿿]{2,12}(?:总论|格|类|说|篇)", s)}
    if len(topics) >= 4:
        # 分季论干的独立标题可带冒号。总论和具体取用分章，避免跨季错引。
        for i, title in body.items():
            if re.fullmatch(r"三[春夏秋冬][甲乙丙丁戊己庚辛壬癸][木火土金水][：:]?"
                            r"|(?:正二|十一二|十一|十二|[正二三四五六七八九十])月(?:[甲乙丙丁戊己庚辛壬癸][木火土金水])?[：:]", title):
                topics[i] = (title, "")
        return dict(sorted(topics.items())), notes
    # 四库本短篇，题名在四库标识的下一行，可能带署名。
    titles = {i: (s, "") for i, s in body.items()
              if i and lines[i - 1].strip() in {"钦定四库全书", "欽定四庫全書"}
              and re.fullmatch(r"[一-鿿]{2,12}(?:赋|经|卷[上中下])(?:\s+[一-鿿\s]+)?", s)}
    if titles:
        notes.append("短篇或合订底本，须核实起止和各篇归属")
        return titles, notes
    return {}, notes


def _segment(lines: list[str], book_id: str, fallback=None):

    # 找正文起点：跳过 TOC。
    #
    # 旧写法把书名写死（`^增删卜易卷之`）——加第二本书（《卜筮正宗》）时直接失效，
    # 这是「流水线只对一本书有效」的证据。改为**结构驱动**，不认书名：
    #   1. 先找「带书名前缀的卷标记」（形态 `X卷之N`，X 非空且短）：TOC 里通常是
    #      裸「卷之X」，正文首卷才带书名——这条能跳过 TOC；
    #   2. 没有卷标记的书（如《卜筮正宗》）：取「正文区第一个标题」的位置。
    #      正文区判据＝该行**之前已出现足够多的正文行**（TOC 是密集短行，
    #      正文标题前面一定已有大段散文）。
    body_start = 0
    for i, line in enumerate(lines):
        s = line.strip()
        m = VOLUME_RE.match(s)
        if m and re.match(r"^[^\s]{1,8}卷之", s):
            body_start = i
            break
    if not body_start:
        # 无卷标记：找「前面已积累 >= 30 行非空正文」的第一个标题行。
        # **TOC 行不计入 prose**：TOC 是密集短标题行，若每行都算正文，30 行的门槛
        # 在 TOC 内部就攒满了（2026-12-14 实测 B002 从 L34 的 TOC 辟辨行就开始切，
        # 36 章里有 7 章是 TOC 幻影）。判据：短行（≤14 字）且成片（与前一个非空行
        # 距离 ≤ 3 行）视为 TOC 连续区，不计 prose。
        last_nonempty = -10
        prose = 0
        for i, line in enumerate(lines):
            s = line.strip()
            if not s:
                continue
            in_toc_band = (len(s) <= 14 and i - last_nonempty <= 3)
            if _match_chapter(s) and prose >= 30:
                body_start = i
                break
            if not in_toc_band:
                prose += 1
            last_nonempty = i
    if not body_start:
        # 最后回落：第 100 行之后的第一个标题
        for i, line in enumerate(lines):
            if _match_chapter(line.strip()) and i > 100:
                body_start = i
                break

    # G 模式（序号＋顿号小节）只在**正文区完全没有 A–F 形态章标题**时启用。
    # 已有章结构的书（B001–B003）保持原判据，不因新增模式而重切。
    body_has_chapter = any(_match_chapter(line.strip()) for line in lines[body_start:])
    num_mode = not body_has_chapter
    heading_mode = "A-F"
    if num_mode:
        has_num = any(_match_numbered_section(line.strip()) for line in lines[body_start:])
        has_hex = any(_match_hexagram_heading(line.strip()) for line in lines[body_start:])
        has_bracket = any(_match_bracketed_heading(line.strip()) for line in lines[body_start:])
        heading_mode = ("G" if has_num else
                        "H" if has_hex else
                        "I" if has_bracket else "G")

    def match_title(s: str) -> tuple[str, str, int] | None:
        if heading_mode == "A-F":
            return _match_chapter(s)
        if heading_mode == "G":
            return _match_numbered_section(s)
        if heading_mode == "H":
            return _match_hexagram_heading(s)
        return _match_bracketed_heading(s)

    if body_start == 0:
        # 既无卷标也无 A–F 章结构时，正文起点按模式取：
        #   H（卦名＋四字象）：第一个 H 标题（《文王金钱课》前编不入章）；
        #   G（序号小节）：跳过目录区——第一个「下一非空行是长散文」的 G 标题。
        # 《滴天髓阐微》正文前有 62 行「一、天道…二、地道…」目录，旧回退会把
        # 它们全切成 0 段空章；用「下一行是长散文」判据取到真正的 L69 起始。
        if heading_mode == "H":
            for i, line in enumerate(lines):
                if match_title(line.strip()):
                    body_start = i
                    break
        elif heading_mode == "I":
            for i, line in enumerate(lines):
                if match_title(line.strip()):
                    body_start = i
                    break
        else:
            for i, line in enumerate(lines):
                if not match_title(line.strip()):
                    continue
                nxt = ""
                for j in range(i + 1, min(i + 4, len(lines))):
                    if lines[j].strip():
                        nxt = lines[j].strip()
                        break
                if nxt and len(nxt) > 14 and not match_title(nxt):
                    body_start = i
                    break
            if body_start == 0:
                for i, line in enumerate(lines):
                    if match_title(line.strip()):
                        body_start = i
                        break

    if fallback:
        body_start = min(fallback)

    # 类目行检测**必须在 body_start 确定之后**：候选行只在正文区里数。
    # 2026-12-14 实测：B001 的 TOC 区（L4-112）有 10 个短行连续（序言＋卷标＋
    # 章名形态），若全局统计会把 TOC 当类目区，正文里 22 个卦名/神煞孤行
    # （坎为水／太乙贵人／戌土一）被误切成章（129→151 章）。

    # 类目行检测（D 书两级结构的中层）：「纯汉字 2–5 字独立行」在**短间距内成批**
    # 出现才算类目形态——B002 黄金策直解的 42 个类目在 ~1100 行里平均间隔 26 行；
    # 而 B001 的「坎为水」（卦名）「太乙贵人」（神煞名）「戌土一」（表格行）虽
    # 在表格区连续，但**与真章标题（章第X）混在同一链里**——类目区不会夹章标题。
    # 判据：链（间隔 ≤ 40 行）内 ≥ _CAT_MIN_HITS 个候选，且链内**不含任何**
    # 更强形态的章标题（章第X／论…第X）——夹了就说明这是普通正文区不是类目区。
    cat_candidates = [i for i, line in enumerate(lines)
                      if i >= body_start and CAT_HEAD_RE.match(line.strip())]
    cat_mode = False
    if len(cat_candidates) >= _CAT_MIN_HITS:
        chain = 1
        peak = 1
        # 链内平均间隔（真类目下有歌诀正文，间隔大；表格行连续贴着，间隔小）
        gaps: list[int] = []
        for k in range(1, len(cat_candidates)):
            gap = cat_candidates[k] - cat_candidates[k - 1]
            if gap <= 40:
                chain += 1
                gaps.append(gap)
            else:
                chain = 1
                gaps = []
            # 链里夹了强形态章标题 → 不是类目区（B001 表格区 + 真章混链，2026-12-14 实测）
            if _match_chapter(lines[cat_candidates[k]].strip()):
                chain = 1
                gaps = []
            peak = max(peak, chain)
        # 两条判据同时满足才启用：
        #   ① 峰值链长 ≥ MIN（末候选若是强形态标题会把链 reset 成 1，须用峰值——
        #      B002 的「何知章」曾把 31 长的真链抹成 1）；
        #   ② 峰值链的**平均间隔 ≥ 12 行**——真类目下有歌诀正文（B002 平均 22–26 行），
        #      表格行连续贴着（B001「戌土一／申金一」平均 6 行、神煞名平均 3 行）。
        #      这条是 B001/B002 的本质区分，2026-12-14 实测两书各 10 链全部判对。
        if peak >= _CAT_MIN_HITS and gaps and sum(gaps) / len(gaps) >= 12:
            cat_mode = True

    chapters: list[dict] = []
    parents: list[dict] = []
    cur_cat = ""
    cur_vol = 0
    cur_chap = 0
    cur_chapter_id = ""
    cur_title = ""
    chap_start = 0
    para_idx = 0

    def flush_chapter(end_line: int):
        nonlocal cur_chapter_id, cur_title, chap_start, para_idx
        if cur_chapter_id:
            chapters.append({
                "chapter_id": cur_chapter_id,
                "title": cur_title,
                "volume": cur_vol,
                "start_line": chap_start + 1,  # 1-based
                "end_line": end_line,
                "paragraph_count": para_idx,
            })

    for i in range(body_start, len(lines)):
        line = lines[i].strip()
        if not line:
            continue
        vm = VOLUME_RE.match(line)
        chap = match_title(line)
        # TOC 双栏行：一条行里排两个标题（制表符/多空格分隔）。真节标题独占一行。
        # 判据：行内含「空白 + 之谬/直解」的二段形态（即分隔符后又出现一次标题尾）。
        if chap and re.search(r"[ \t\u3000]{2,}\S+[之谬]$", line):
            chap = None
        # D 模式「后随散文」验证：真节标题后面是长散文行；TOC 里的辟辨行后面
        # 还是辟辨行（成片短行）。下一非空行 ≤14 字 → 疑似仍在 TOC 连续区。
        # （2026-12-14 实测：B002 TOC L34-41 的辟辨行成片，真节 L1099 起每条
        # 后面跟长散文。）
        # 「后随散文」验证**只用于 D 模式**（索引 3＝辟辨…之谬、4＝总断…直解）：
        # 这类标题形态短、通用性强，TOC 里也成片出现，必须靠「下一行是不是散文」
        # 区分。A（章第X）／B/C（论…第X）形态独特且带序号，TOC 与正文都可能合法
        # 相邻（如 B001 书末连续短章），做此检查会误杀真章（2026-12-14 实测
        # B001 掉回 127 章：天时章第三十五下一行是书名引文「增删《黄金策 》」）。
        # 2026-12-27 审计修正：后随散文验证适用于 D/E/F（索引 3–7；B002 的
        # 「第九问：」「十八问答附占验」TOC 幻影靠它过滤），但**不适用于 G**
        # （序号＋顿号小节，索引 8）——G 的下一行常是「1、父母：」「（一）」这类
        # 短行，若误用本过滤会丢掉 16 个真小节标题（B004 86 章→102 章）；H 卦象条目
        # （索引 9）的下一行是六亲表/爻支，同属短行，也不套本过滤。
        if chap and 3 <= chap[2] < len(CHAPTER_RES):
            nxt = ""
            for j in range(i + 1, min(i + 4, len(lines))):
                if lines[j].strip():
                    nxt = lines[j].strip()
                    break
            if nxt and (len(nxt) <= 14 or _match_chapter(nxt)):
                chap = None
        is_cat = (cat_mode and CAT_HEAD_RE.match(line)
                  and cur_chapter_id and i > body_start)
        if fallback:
            vm = is_cat = None
            chap = (*fallback[i], -1) if i in fallback else None
        if vm:
            flush_chapter(i)
            cur_vol = cn2int(vm.group(1))
            cur_chap = 0
            cur_chapter_id = ""
            para_idx = 0
            continue
        if chap:
            chap_title, tail, _pidx = chap
            flush_chapter(i)
            cur_chap += 1
            cur_title = chap_title
            cur_chapter_id = f"J{cur_vol:02d}-C{cur_chap:03d}"
            chap_start = i
            para_idx = 0
            if not tail:
                continue
            # 标题与正文同行：尾巴仍作为本章第 1 段进 parents，不丢字。
            # （《卜筮正宗》`世应论用神第二 凡卦中世应二爻…` 就是这种行。）
            line = tail
        if is_cat:
            # 类目行（天时／身命／婚姻…）：在「黄金策直解」这类大章内部升格为
            # **切章标记**。类目才是读者实际检索的层级——42 个类目切开后，末章
            # 1280 段（39%）的巨章变成 40+ 个可逐章处置的真实小节。章 id 仍用
            # `Jxx-Cxxx` 连续编号；类目行本身不进 parents（导航行非内容）。
            flush_chapter(i)
            cur_chap += 1
            cur_title = line
            cur_chapter_id = f"J{cur_vol:02d}-C{cur_chap:03d}"
            chap_start = i
            cur_cat = line
            # 2026-12-27 修：类目行开新章时漏清段号，导致 paragraph_count 逐章累加
            # （《断易天机》旧读数末章「吞 1383/1383 段」即此假象，实际末章仅 4 段）。
            para_idx = 0
            continue
        # 正文段落
        if cur_chapter_id:
            para_idx += 1
            anchor = f"{book_id}#{cur_chapter_id}-P{para_idx:04d}"
            parents.append({
                "anchor": anchor,
                "line": i + 1,  # 1-based
                "chapter_id": cur_chapter_id,
                "text": line,
            })

    flush_chapter(len(lines))
    return body_start, chapters, parents


def prepare(src: Path, book_id: str, out_dir: Path) -> dict:
    """切块并写 manifest + parents.jsonl；返回 manifest dict。"""
    raw = src.read_bytes()
    sha = hashlib.sha256(raw).hexdigest()
    lines = raw.decode("utf-8").splitlines()
    body_start, chapters, parents = _segment(lines, book_id)
    notes: list[str] = []
    biggest = max((c["paragraph_count"] for c in chapters), default=0)
    if 2 * biggest >= len(parents):
        fallback, notes = _section_fallback(lines)
        if fallback:
            body_start, chapters, parents = _segment(lines, book_id, fallback)

    # 结构置信度：切章是否可信，必须自报，不能让下游以为「切出来了就是对的」。
    # 2026-12-14 加第二本书时实测：《卜筮正宗》正文主体是按「占某事」短标题＋
    # 表格＋案例混排，没有统一的章标题形态，切出的最后一章会吞掉 2456 段。
    # 任一章均可吞掉大部正文，不能只看末章。
    body_paras = len(parents)
    largest = max(chapters, key=lambda c: c["paragraph_count"], default=None)
    size = largest["paragraph_count"] if largest else 0
    share = size / body_paras if body_paras else 0.0
    confidence = "low" if notes else "high"
    if not body_paras:
        confidence = "low"
        notes.append("未识别出可定位的正文，请核对底本标题和章节")
    elif share >= 0.5:
        confidence = "low"
        notes.append(
            f"{largest['chapter_id']}「{largest['title']}」占 {size}/{body_paras} 段"
            f"（{share:.0%}）——该底本可能有未识别的节标题形态，"
            f"或正文主体本就不是章结构；逐章处置前须人工核对该书体例")
    elif share >= 0.3 and not notes:
        confidence = "medium"
        notes.append(f"{largest['chapter_id']} 占 {share:.0%} 段，建议抽检该章切分是否合理")

    manifest = {
        "schema": "yi-reading-manifest/1",
        "book_id": book_id,
        "source_file": src.name,
        "source_sha256": sha,
        "source_bytes": len(raw),
        "total_lines": len(lines),
        "body_start_line": body_start + 1,
        "chapter_count": len(chapters),
        "paragraph_count": len(parents),
        "structure_confidence": confidence,
        "structure_notes": notes,
        "chapters": chapters,
    }

    out_dir.mkdir(parents=True, exist_ok=True)
    parents_bytes = "".join(
        json.dumps(p, ensure_ascii=False) + "\n" for p in parents
    ).encode("utf-8")
    # 父段文件的可复算摘要进入清单；清单侧车避开自引用。
    # 校验器必须同时核对两者，不能只信清单里的计数。
    manifest["parents_sha256"] = hashlib.sha256(parents_bytes).hexdigest()
    manifest_bytes = (json.dumps(manifest, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
    (out_dir / "parents.jsonl").write_bytes(parents_bytes)
    (out_dir / "manifest.json").write_bytes(manifest_bytes)
    manifest_sha = hashlib.sha256(manifest_bytes).hexdigest()
    (out_dir / "manifest.sha256").write_text(manifest_sha + "\n", encoding="utf-8")
    manifest["_manifest_sha256"] = manifest_sha
    return manifest


def main() -> int:
    ap = argparse.ArgumentParser(description="阅读定界器：底本→锚点切块")
    ap.add_argument("source", nargs="?", help="底本 .txt 路径")
    ap.add_argument("--book-id", help="书 id（如 B001）")
    ap.add_argument("--out", help="输出目录")
    ap.add_argument("--selftest", action="store_true", help="G/H/I 模式内存负例自证（不写盘）")
    args = ap.parse_args()
    if args.selftest:
        return selftest()
    if not args.source or not args.book_id or not args.out:
        ap.error("source、--book-id、--out 必填（或使用 --selftest）")
    src = Path(args.source)
    if not src.is_file():
        print(f"× 底本不存在：{src}")
        return 2
    m = prepare(src, args.book_id, Path(args.out))
    print(f"√ 定界完成：{m['chapter_count']} 章 / {m['paragraph_count']} 段"
          f"（正文起 L{m['body_start_line']}，sha256 {m['source_sha256'][:16]}…）")
    conf = m.get("structure_confidence", "high")
    if conf != "high":
        mark = "×" if conf == "low" else "!"
        print(f"{mark} 结构置信度：{conf}")
        for note in m.get("structure_notes") or []:
            print(f"  {note}")
    return 0


def selftest() -> int:
    """G/H/I 模式标题判据的内存负例：标题收、正文序号句／歌诀行不收。"""
    cases = [
        ("墓绝章第十八章", True, _match_chapter),
        ("墓绝章第十八章再论", False, _match_chapter),
        ("一、纳甲法：", True, _match_numbered_section),
        ("二十八、神杀断例", True, _match_numbered_section),
        ("一、无鬼无气", True, _match_numbered_section),
        ("四、移徒章：三首：", False, _match_numbered_section),      # 双冒号注文：当前不认
        ("一、动爻可以生克动爻；", False, _match_numbered_section),  # 正文序号句不得误切为章
        ("一、二、三世在内卦，故曰非遥；", False, _match_numbered_section),
        ("1、父母：", False, _match_numbered_section),
        ("乾为天（困龙得水）", True, _match_hexagram_heading),
        ("天山 遁 （浓云蔽日）", True, _match_hexagram_heading),
        ("混天甲子 （地支从下往上装）", False, _match_hexagram_heading),
        ("《论　天　干　地　支　暗　藏　总　诀》", True, _match_bracketed_heading),
        ("《论　五　行　生　剋　制　化》各有所喜所害例", True, _match_bracketed_heading),
        ("《干　支　体　象》天　干", True, _match_bracketed_heading),
        ("《诗诀》★伤官伤尽最为奇", False, _match_bracketed_heading),
        ("《甲》★甲木天干作首排", False, _match_bracketed_heading),
        ("《甲》", False, _match_bracketed_heading),
    ]
    bad = []
    for line, want, matcher in cases:
        got = matcher(line) is not None
        if got != want:
            bad.append((line, want, got))
    for line, want, got in bad:
        print(f"  × {line!r}：期望 {want}，实得 {got}")
    if bad:
        print(f"[prepare selftest] {len(bad)} 项不符")
        return 1
    print(f"[prepare selftest] √ {len(cases)} 条标题判据符合（标题收、正文序号句不收；不写盘）")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
