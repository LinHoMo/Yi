# -*- coding: utf-8 -*-
"""阅读定界器（R2 批）：把古籍底本按卷/章切块，生成稳定锚点。

用法：
    python library/reading/prepare.py <底本.txt> --book-id B001 --out <输出目录>

产出：
    manifest.json   — 书级清单（book_id/source_sha256/chapters 枚举）
    parents.jsonl   — 逐段锚点行（anchor/line/text/chapter_id）

锚点格式：Bxxx#Jxx-Cxx-Pxxxx（书#卷-章-段），与 FunnelRead Sxxx#Cxxx-Pxxxx 同构。
切块规则：正文中匹配「章第[中文数字]」或「卷之[中文数字]」的行为章/卷边界；
TOC 区（正文前的目录）不切块，只登记为 frontmatter。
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
    re.compile(rf"^(\S{{1,30}}章第{_CN})(?:[ \u3000]+(.+))?$"),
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


def prepare(src: Path, book_id: str, out_dir: Path) -> dict:
    """切块并写 manifest + parents.jsonl；返回 manifest dict。"""
    raw = src.read_bytes()
    sha = hashlib.sha256(raw).hexdigest()
    text = raw.decode("utf-8")
    lines = text.splitlines()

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
        chap = _match_chapter(line)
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
        if chap and chap[2] >= 3:
            nxt = ""
            for j in range(i + 1, min(i + 4, len(lines))):
                if lines[j].strip():
                    nxt = lines[j].strip()
                    break
            if nxt and (len(nxt) <= 14 or _match_chapter(nxt)):
                chap = None
        is_cat = (cat_mode and CAT_HEAD_RE.match(line)
                  and cur_chapter_id and i > body_start)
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

    # 结构置信度：切章是否可信，必须自报，不能让下游以为「切出来了就是对的」。
    # 2026-12-14 加第二本书时实测：《卜筮正宗》正文主体是按「占某事」短标题＋
    # 表格＋案例混排，没有统一的章标题形态，切出的最后一章会吞掉 2456 段。
    # 判据纯结构：① 章数是否非零；② 是否「末章吞掉过半正文」（典型的切分失败）。
    body_paras = len(parents)
    last_take = chapters[-1]["paragraph_count"] if chapters else 0
    share = (last_take / body_paras) if body_paras else 0.0
    confidence = "high"
    notes: list[str] = []
    if not chapters:
        confidence = "low"
        notes.append("未识别出任何章标题：该底本标题形态可能不在已知模式内")
    elif body_paras and share >= 0.5:
        confidence = "low"
        notes.append(
            f"末章「{chapters[-1]['title']}」吞掉 {last_take}/{body_paras} 段"
            f"（{share:.0%}）——该底本可能有未识别的节标题形态，"
            f"或正文主体本就不是章结构；逐章处置前须人工核对该书体例")
    elif body_paras and share >= 0.3:
        confidence = "medium"
        notes.append(f"末章占 {share:.0%} 段，建议抽检该章切分是否合理")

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
    manifest_bytes = (json.dumps(manifest, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
    (out_dir / "manifest.json").write_bytes(manifest_bytes)
    # 侧车 sha：供 verify.py 对账 source_manifest_sha256（避免 manifest 自引用）
    manifest_sha = hashlib.sha256(manifest_bytes).hexdigest()
    (out_dir / "manifest.sha256").write_text(manifest_sha + "\n", encoding="utf-8")
    with (out_dir / "parents.jsonl").open("w", encoding="utf-8") as f:
        for p in parents:
            f.write(json.dumps(p, ensure_ascii=False) + "\n")
    manifest["_manifest_sha256"] = manifest_sha
    return manifest


def main() -> int:
    ap = argparse.ArgumentParser(description="阅读定界器：底本→锚点切块")
    ap.add_argument("source", help="底本 .txt 路径")
    ap.add_argument("--book-id", required=True, help="书 id（如 B001）")
    ap.add_argument("--out", required=True, help="输出目录")
    args = ap.parse_args()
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


if __name__ == "__main__":
    raise SystemExit(main())
