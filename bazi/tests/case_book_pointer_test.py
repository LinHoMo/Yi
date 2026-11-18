# -*- coding: utf-8 -*-
"""658 批：案例的 `book` 字段与指针所指底本必须同源（元数据不完整或错标都判红）。

背景：657 批发现 225 例缺 `book`，其中 41 例**有底本指针**（CE/HU 19 例、千里命稿 22 例）——
指针已经把书写明白了，字段却空着。本批给这 41 例补上 `book`（值取 `data/sources/*.provenance.json`
的 `title`，并归一为 `check_case_quotes.py` 的**登记键**简体写法），并把「`book` ↔ 指针 ↔ 底本」三者同源写成断言。

判据（三步）：
  ① 凡 `location` 里带 `<底本>.dz.txt` 的案例，必须写 `book`；
  ② `book` 所指的底本集合里必须包含该指针文件名（繁简归一后比对，避免「闡／阐」这种字形差制造假红）；
  ③ 反向：把 CE001 的 `book` 改成另一本书，判据必须判红。
"""
import glob
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SQLROOT = ROOT
BZ = ROOT / "bazi"
SRC = BZ / "data" / "sources"
CASES = BZ / "data" / "cases"

if hasattr(sys, "stdout") and hasattr(sys, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

PTR = re.compile(r"([A-Za-z0-9_\-]+)\.dz\.txt")
WANT_POINTERED = 57          # 658 时点：带底本名指针的案例
WANT_WITHBOOK = 57           # 补完后，这 57 例必须全部写 book

# 繁 → 简：只收文件名/书名里实际出现的字形差
FOLD = str.maketrans({"闡": "阐", "淵": "渊", "錄": "录", "傳": "传"})


def fold(s: str) -> str:
    return str(s or "").strip("《》 ").translate(FOLD)


def book_files() -> dict[str, set[str]]:
    """书名（与 provenance title 同名，繁简归一）→ 该书的全部底本文件名。

    同一本书常有 dz 与 wikitext 两份 provenance，故按 title 聚合。
    """
    out: dict[str, set[str]] = {}
    for p in glob.glob(str(SRC / "*.provenance.json")):
        meta = json.loads(Path(p).read_text(encoding="utf-8"))
        t = fold(meta.get("title"))
        sf = meta.get("source_file") or ""
        if not t or not sf:
            continue
        out.setdefault(t, set()).add(Path(sf).name)
        # provenance 同目录下的 dz 也算该书底本（dz 常与 wikitext 成对登记）
        stem = Path(p).name.replace(".provenance.json", "")
        if (SRC / f"{stem}.dz.txt").is_file():
            out[t].add(f"{stem}.dz.txt")
    return out


def load_pointered() -> list[dict]:
    rows = []
    for f in sorted(glob.glob(str(CASES / "*.json"))):
        raw = json.loads(Path(f).read_text(encoding="utf-8"))
        bd = raw.get("book") if isinstance(raw, dict) else ""
        for c in (raw.get("cases") if isinstance(raw, dict) else raw) or []:
            if not isinstance(c, dict):
                continue
            m = PTR.search(c.get("location") or "")
            if not m:
                continue
            rows.append({"file": Path(f).name, "id": c.get("id"), "ptr": m.group(0),
                         "book": (c.get("book") or bd or "").strip("《》 ")})
    return rows


def main() -> int:
    errs = []
    files_of = book_files()
    if not files_of:
        print("× 底本登记为空——先确认 provenance 路径")
        return 1
    rows = load_pointered()
    if len(rows) != WANT_POINTERED:
        errs.append(f"带底本指针的案例数 {len(rows)} ≠ {WANT_POINTERED}")

    with_book = [r for r in rows if r["book"]]
    if len(with_book) != WANT_WITHBOOK:
        errs.append(f"带指针且写 book 的案例数 {len(with_book)} ≠ {WANT_WITHBOOK}（尚有 {len(rows) - len(with_book)} 例空着）")

    bad = []
    for r in rows:
        if not r["book"]:
            bad.append((r["id"], r["ptr"], "book 为空"))
            continue
        kb = fold(r["book"])
        allowed = files_of.get(kb)
        if allowed is None:
            bad.append((r["id"], r["ptr"], f"book「{r['book']}」未在任何 provenance 的 title 里登记"))
        elif r["ptr"] not in allowed:
            bad.append((r["id"], r["ptr"], f"book「{r['book']}」的底本集合不含该指针 {sorted(allowed)}"))
    if bad:
        errs.append(f"book 与指针不同源：{len(bad)} 例 {bad[:5]}")

    # 反向：把 CE001 的 book 换成本书之外的《子平真诠评注》，必须判红
    probe = next(r for r in rows if r["id"] == "CE001")
    wrong = "子平真诠评注"
    kb = fold(wrong)
    still_ok = files_of.get(kb) is not None and probe["ptr"] in files_of[kb]
    if still_ok:
        errs.append(f"变异不成立：CE001 的 book 改成「{wrong}」后仍被判同源")

    if errs:
        print("× 案例 book 与指针同源：")
        for e in errs:
            print(f"   - {e}")
        return 1

    print(f"√ 案例 book 与指针同源：{len(rows)} 例带底本指针的案例全部写了 book，"
          f"且 book 所指底本集合包含该指针文件（繁简归一后比对）；改错书即判红")
    return 0


if __name__ == "__main__":
    sys.exit(main())
