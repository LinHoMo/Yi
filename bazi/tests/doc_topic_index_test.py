# -*- utf-8 -*-
"""主题索引完整性门：references 每份文档恰好在 `bazi_doc_index.md` 里出现一次。

判据（全部结构性，不做文本相似度）：
  1. 索引里每个被反引号包住的件名主干，必须在盘（`bazi/references/<件名>.md`）；
  2. 在盘每一份 `.md`，必须在索引里出现且**恰好一次**（漏登记、重复登记都判红）；
  3. 每簇声明的「权威」必须是本簇成员；
  4. 每簇声明的「从属 N 份」必须等于本簇成员数减一（数字自己会漂，所以机械核对）。

负例自证：`--selftest` 用临时副本，分别制造「漏一件」「多一件幽灵」「权威不在簇内」
「从属数改错」，四例都必须判红。
"""
from __future__ import annotations

import argparse
import re
import shutil
import sys
import tempfile
from pathlib import Path

if sys.stdout.encoding and sys.stdout.encoding.lower() not in ("utf-8", "utf8"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parents[2]
REF = ROOT / "bazi" / "references"
INDEX = REF / "bazi_doc_index.md"

TOKEN = re.compile(r"`([A-Za-z0-9_]+)`")
SUB = re.compile(r"从属\s*(\d+)\s*份")


def parse_index(text: str) -> list[dict]:
    blocks: list[dict] = []
    lines = text.split("\n")
    cur: dict | None = None
    for line in lines:
        s = line.strip()
        if s.startswith("## "):
            cur = {"title": s[3:].strip(), "auth": None, "members": [], "sub": None}
            blocks.append(cur)
            continue
        if cur is None:
            continue
        if "**权威**" in s:
            m = TOKEN.search(s)
            cur["auth"] = m.group(1) if m else None
            sm = SUB.search(s)
            cur["sub"] = int(sm.group(1)) if sm else None
            continue
        if cur["auth"] and not cur["members"] and "`" in s:
            cur["members"] = TOKEN.findall(s)
    return blocks


def check(index_path: Path, ref_dir: Path) -> list[str]:
    bad: list[str] = []
    if not index_path.exists():
        return [f"缺索引文件 {index_path}"]
    text = index_path.read_text(encoding="utf-8")
    blocks = parse_index(text)
    if not blocks:
        return ["索引里没有解析出任何簇（判据是结构，0 簇即红）"]

    # 索引自身也在 references 里，按件名排除（同死链门排除自身）
    EXEMPT = {"bazi_doc_index"}
    on_disk = {p.stem for p in ref_dir.glob("*.md")} - EXEMPT
    seen: dict[str, int] = {}
    for b in blocks:
        if not b["auth"]:
            bad.append(f"簇「{b['title']}」没有权威件声明")
        if not b["members"]:
            bad.append(f"簇「{b['title']}」没有成员行")
        if b["sub"] is None:
            bad.append(f"簇「{b['title']}」没有「从属 N 份」")
        elif b["members"] and b["sub"] != len(b["members"]) - 1:
            bad.append(
                f"簇「{b['title']}」从属数写 {b['sub']}，实为 {len(b['members']) - 1}"
            )
        if b["auth"] and b["members"] and b["auth"] not in b["members"]:
            bad.append(f"簇「{b['title']}」权威 {b['auth']} 不在本簇成员里")
        for m in b["members"]:
            seen[m] = seen.get(m, 0) + 1

    for m, n in seen.items():
        if n > 1:
            bad.append(f"重复登记 {m}（出现 {n} 次）")
        if m not in on_disk:
            bad.append(f"幽灵件 {m}：references 下没有这份")
    for m in sorted(on_disk - set(seen)):
        bad.append(f"漏登记 {m}：在盘却不在索引")
    return bad


def selftest() -> int:
    tmp = Path(tempfile.mkdtemp(prefix="__no_such__topic_"))
    try:
        ref = tmp / "references"
        ref.mkdir()
        for p in REF.glob("*.md"):
            shutil.copy2(p, ref / p.name)
        idx = ref / "bazi_doc_index.md"
        base = idx.read_text(encoding="utf-8")
        blocks = parse_index(base)
        assert blocks, "解析失败"
        b0 = blocks[0]
        anchor = b0["members"][0]
        results = []

        def run(name: str, text: str) -> None:
            idx.write_text(text, encoding="utf-8")
            red = bool(check(idx, ref))
            results.append((name, red))
            print(f"  负例（{name}）判红={red}")

        run("漏一件", base.replace(f"`{anchor}`，", "", 1))
        run("幽灵件", base.replace(f"`{anchor}`", f"`{anchor}`，`__no_such__ghost`", 1))
        # 权威换成另一个簇的成员（必不在本簇，故必红）
        other = next(x for b in blocks[1:] for x in b["members"] if x not in b0["members"])
        run("权威不在簇内", base.replace(f"**权威**：`{b0['auth']}`", f"**权威**：`{other}`", 1))
        run("从属数改错",
            base.replace(f"从属 {b0['sub']} 份", f"从属 {b0['sub'] + 1} 份", 1))
        ok = all(r for _, r in results)
        print("[selftest] " + ("√ 四个负例都判红" if ok else "× 有负例没判红"))
        return 0 if ok else 1
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def main() -> int:
    ap = argparse.ArgumentParser(description="references 主题索引完整性门")
    ap.add_argument("--selftest", action="store_true")
    args = ap.parse_args()
    if args.selftest:
        return selftest()

    bad = check(INDEX, REF)
    if bad:
        print("× 主题索引不完整：")
        for b in bad[:12]:
            print("   ", b)
        print(f"[FAIL] {len(bad)} 项")
        return 1
    blocks = parse_index(INDEX.read_text(encoding="utf-8"))
    total = sum(len(b["members"]) for b in blocks)
    print(f"√ 主题索引：{len(blocks)} 簇、{total} 份文档各有归属，权威件都在本簇，从属数与成员数逐簇相符")
    return 0


if __name__ == "__main__":
    sys.exit(main())
