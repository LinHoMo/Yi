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
CHAPTER_RE = re.compile(r"^(.{1,30}章第[一二三四五六七八九十百又]+)\s*$")
VOLUME_RE = re.compile(r"^(?:增删卜易)?卷之([一二三四五六七八九十]+)\s*$")
CN_NUM = {"一": 1, "二": 2, "三": 3, "四": 4, "五": 5, "六": 6, "七": 7,
          "八": 8, "九": 9, "十": 10, "百": 100}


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

    # 找正文起点：跳过 TOC（目录区是密集短标题行）。
    # 策略：找第一个带书名前缀的卷标记（如「增删卜易卷之一」），或第二个卷标记。
    body_start = 0
    vol_hits = []
    for i, line in enumerate(lines):
        s = line.strip()
        if VOLUME_RE.match(s):
            vol_hits.append(i)
        # 带书名前缀的卷标记＝正文起点（TOC 里只有裸「卷之X」）
        if re.match(r"^增删卜易卷之", s):
            body_start = i
            break
    if not body_start and len(vol_hits) >= 2:
        body_start = vol_hits[1]  # 第二个卷标记＝正文
    if not body_start:
        # 回落：第一个正文区章标记（跳过前 100 行 TOC）
        for i, line in enumerate(lines):
            if CHAPTER_RE.match(line.strip()) and i > 100:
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
        cm = CHAPTER_RE.match(line)
        if vm:
            flush_chapter(i)
            cur_vol = cn2int(vm.group(1))
            cur_chap = 0
            cur_chapter_id = ""
            para_idx = 0
            continue
        if cm:
            flush_chapter(i)
            cur_chap += 1
            cur_title = cm.group(1)
            cur_chapter_id = f"J{cur_vol:02d}-C{cur_chap:03d}"
            chap_start = i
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
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
