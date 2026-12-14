# -*- utf-8 -*-
"""主题索引完整性门：references 每份文档恰好在 `liuyao_doc_index.md` 里出现一次。

为什么需要它（2026-12-14 实测）：六爻 24 份 references 里，README 只列 15 份、
SKILL 只列 16 份，**6 份两边都没登记**——写了等于没写，任何人翻索引都找不到。
八字侧 670 批已建同型门，六爻侧此前没跟上。

判据（全部结构性，不做文本相似度）：
  1. 索引里每个被反引号包住的件名主干，必须在盘（`liuyao/references/<件名>.md`）；
  2. 在盘每一份 `.md`，必须在索引里出现且**恰好一次**（漏登记、重复登记都判红）；
  3. 每簇声明的「权威」必须是本簇成员；
  4. 每簇声明的「从属 N 份」必须等于本簇成员数减一。

负例自证：`--selftest` 用内存副本，分别制造「漏一件」「多一件幽灵」「权威不在簇内」
「从属数改错」，四例都必须判红。
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

import pytest

if sys.stdout.encoding and sys.stdout.encoding.lower() not in ("utf-8", "utf8"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

DISC = Path(__file__).resolve().parents[1]
REF = DISC / "references"
INDEX = REF / "liuyao_doc_index.md"
INDEX_STEM = "liuyao_doc_index"

TOKEN = re.compile(r"`([A-Za-z0-9_]+)`")
SUB = re.compile(r"从属\s*(\d+)\s*份")


def parse_index(text: str) -> list[dict]:
    blocks: list[dict] = []
    cur: dict | None = None
    for line in text.split("\n"):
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


def check(index_text: str, on_disk: set[str]) -> list[str]:
    bad: list[str] = []
    blocks = parse_index(index_text)
    if not blocks:
        return ["索引里没有解析出任何簇（判据是结构，0 簇即红）"]
    seen: dict[str, int] = {}
    for b in blocks:
        if not b["auth"]:
            bad.append(f"簇「{b['title']}」没有权威件声明")
        if not b["members"]:
            bad.append(f"簇「{b['title']}」没有成员行")
        if b["sub"] is None:
            bad.append(f"簇「{b['title']}」没有「从属 N 份」")
        elif b["members"] and b["sub"] != len(b["members"]) - 1:
            bad.append(f"簇「{b['title']}」从属数写 {b['sub']}，"
                       f"实为 {len(b['members']) - 1}")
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


def selftest(index_text: str, on_disk: set[str]) -> int:
    base = check(index_text, on_disk)
    if base:
        print("✗ 正例未过，先补索引")
        for b in base:
            print("  ", b)
        return 1
    blocks = parse_index(index_text)
    fails: list[str] = []

    # 负例①：删掉某簇的最后一个成员（漏登记）
    victim_block = max(blocks, key=lambda b: len(b["members"]))
    victim = victim_block["members"][-1]
    lines = index_text.split("\n")
    mem_line = next(l for l in lines
                    if l.strip().startswith("`") and f"`{victim}`" in l
                    and l.count("`") > 2)
    stripped = index_text.replace(mem_line, mem_line.replace(f"`{victim}`，", "")
                                  .replace(f"，`{victim}`", ""))
    f1 = check(stripped, on_disk)
    ok1 = any("漏登记" in x for x in f1)

    # 负例②：塞幽灵件
    ghost = index_text.replace(f"`{victim}`", f"`{victim}`，`__no_such__doc`", 1)
    f2 = check(ghost, on_disk)
    ok2 = any("幽灵件" in x for x in f2)

    # 负例③：权威不在簇内
    other = next(m for b in blocks for m in b["members"] if m != victim_block["auth"])
    f3 = check(index_text.replace(f"`{victim_block['auth']}`　｜",
                                  f"`{other}`　｜", 1), on_disk)
    ok3 = any("不在本簇成员里" in x for x in f3)

    # 负例④：从属数改错
    f4 = check(index_text.replace(f"从属 {victim_block['sub']} 份",
                                  f"从属 {victim_block['sub'] + 1} 份", 1), on_disk)
    ok4 = any("从属数写" in x for x in f4)

    for label, ok, detail in (("①漏登记", ok1, f1), ("②幽灵件", ok2, f2),
                              ("③权威不在簇内", ok3, f3), ("④从属数改错", ok4, f4)):
        print(f"  负例{label} 判红={bool(detail)}")
        if not ok:
            fails.append(f"负例{label} 未判红：{detail}")
    if fails:
        print("× selftest 失败：")
        for f in fails:
            print(f"  - {f}")
        return 1
    print(f"[selftest] √ 四个负例自证成立：{len(blocks)} 簇、"
          f"{len(on_disk)} 份文档各有归属")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="六爻 references 主题索引完整性门")
    ap.add_argument("--selftest", action="store_true", help="内存负例自证")
    args = ap.parse_args()

    if not INDEX.is_file():
        print(f"× 缺索引文件：{INDEX}")
        return 1
    index_text = INDEX.read_text(encoding="utf-8")
    on_disk = {p.stem for p in REF.glob("*.md")} - {INDEX_STEM}
    if not on_disk:
        print("× references 下 0 份 .md——0 结果 ≠ 通过")
        return 1

    if args.selftest:
        return selftest(index_text, on_disk)

    bad = check(index_text, on_disk)
    if bad:
        print(f"× 主题索引 {len(bad)} 项失败：")
        for b in bad:
            print(f"  - {b}")
        return 1
    blocks = parse_index(index_text)
    print(f"√ 主题索引：{len(blocks)} 簇、{len(on_disk)} 份文档各有归属，"
          f"权威件都在本簇，从属数与成员数逐簇相符")
    return 0


# ---------------------------------------------------------------- pytest 原生入口
# 为什么不只留 main()：`bazi/tests/bridge_inventory_test.py` 判据 2 要求每份 tests/*.py
# 要么登记进 bridge、要么是原生 pytest。本文件进 bridge 会拖慢 CI（要起子进程），
# 故提供原生 `def test_`，让 pytest 直接收集——同时保留 main() 供人手工跑与 --selftest。

def _load() -> tuple[str, set[str]]:
    index_text = INDEX.read_text(encoding="utf-8")
    on_disk = {p.stem for p in REF.glob("*.md")} - {INDEX_STEM}
    return index_text, on_disk


def test_index_is_complete():
    index_text, on_disk = _load()
    assert on_disk, "references 下 0 份 .md——0 结果 ≠ 通过"
    assert check(index_text, on_disk) == []


def test_selftest_negative_cases():
    index_text, on_disk = _load()
    assert selftest(index_text, on_disk) == 0


if __name__ == "__main__":
    raise SystemExit(main())
