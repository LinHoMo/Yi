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
)
VOLUME_RE = re.compile(r"^(?:[^\s]{1,8})?卷之([一二三四五六七八九十]+)\s*$")
CN_NUM = {"一": 1, "二": 2, "三": 3, "四": 4, "五": 5, "六": 6, "七": 7,
          "八": 8, "九": 9, "十": 10, "百": 100}


def _match_chapter(s: str) -> tuple[str, str] | None:
    """返回 (章标题, 同行正文尾巴或空串)，否则 None。多套模式按序试。"""
    for rx in CHAPTER_RES:
        m = rx.match(s)
        if m:
            tail = (m.group(2) or "").strip()
            return m.group(1), tail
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
        # 无卷标记：找「前面已积累 >= 30 行非空正文」的第一个标题行
        prose = 0
        for i, line in enumerate(lines):
            s = line.strip()
            if not s:
                continue
            if _match_chapter(s) and prose >= 30:
                body_start = i
                break
            prose += 1
    if not body_start:
        # 最后回落：第 100 行之后的第一个标题
        for i, line in enumerate(lines):
            if _match_chapter(line.strip()) and i > 100:
                body_start = i
                break

    chapters: list[dict] = []
    parents: list[dict] = []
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
        if vm:
            flush_chapter(i)
            cur_vol = cn2int(vm.group(1))
            cur_chap = 0
            cur_chapter_id = ""
            para_idx = 0
            continue
        if chap:
            chap_title, tail = chap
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
