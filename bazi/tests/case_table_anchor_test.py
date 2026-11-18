# -*- coding: utf-8 -*-
"""655 批：`location` 里的「表 L<n>」也必须落得住——174 例穷通宝鉴命例，此前这类指针一个门都没有。

`表 L337` 这类写法**不带底本文件名**（654 批核的是「底本名 + 源L」那一族 57 例），
它的语义是「《穷通宝鉴》wikitext 里第 n 行的 **wikitable 起点**」（`{| class="wikitable"`）。
语义不是猜的：174 例所指行**全部**是 `{|` 行；且从该表块里都能复原出该例的四柱（干行／支行按时日月年列序拼）。

本测锁四层：
  ① 覆盖：174 例「表 L」全部 book=穷通宝鉴，且底本可经 provenance 映射到在盘 wikitext；
  ② 起点：行号在范围内，且该行是表格起点（不是随便一行）；
  ③ 自洽：表块内存在「干行 + 支行」可按 时/日/月/年 拼出 `expected.pillars`；
  ④ 反向：行号 +1 后必须同时失去「起点」与「可复原」——证明这两条不是恒真。
"""
import glob
import json
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "bazi" / "data" / "sources"
CASES = ROOT / "bazi" / "data" / "cases"

if hasattr(sys, "stdout") and hasattr(sys, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

STEMS = "甲乙丙丁戊己庚辛壬癸"
BRANCH = "子丑寅卯辰巳午未申酉戌亥"
TBL = re.compile(r"表\s*L\s*(\d+)")
WANT_N = 174
WANT_BOOK = "穷通宝鉴"


def book_to_wikitext() -> dict:
    """书名 → wikitext 底本。`source_file` 是**学科根相对**路径；同一书名可能既有 dz 也有 wikitext
    的 provenance，故优先取 `.wikitext.txt`（表格行号只在原始 wikitext 上成立）。"""
    out = {}
    for p in glob.glob(str(SRC / "*.provenance.json")):
        meta = json.loads(Path(p).read_text(encoding="utf-8"))
        sf = meta.get("source_file")
        title = (meta.get("title") or "").strip("《》")
        if not sf or not title:
            continue
        cand = ROOT / "bazi" / sf
        keep = out.get(title)
        if keep is None or (".wikitext" in sf and ".wikitext" not in str(keep)):
            out[title] = cand
    return out


def load_cases() -> list:
    out = []
    for f in sorted(glob.glob(str(CASES / "*.json"))):
        raw = json.loads(Path(f).read_text(encoding="utf-8"))
        items = raw.get("cases") if isinstance(raw, dict) else raw
        for c in items or []:
            if not isinstance(c, dict):
                continue
            m = TBL.search(c.get("location") or "")
            if m:
                out.append({"file": Path(f).name, "id": c.get("id"), "ln": int(m.group(1)),
                            "book": c.get("book") or (raw.get("book") if isinstance(raw, dict) else "") or "",
                            "pillars": ((c.get("expected") or {}).get("pillars")) or {}})
    return out


def block_at(lines, ln):
    i = ln - 1
    if not (0 <= i < len(lines)):
        return None
    j = i
    while j < len(lines) and not lines[j].strip().startswith("|}"):
        j += 1
    return lines[i:j + 1]


def reconstructs(lines, ln, pillars):
    b = block_at(lines, ln)
    if b is None or not b[0].strip().startswith("{|"):
        return False
    w = [x.strip() for x in b]
    stem_lines = [x for x in w if len(x) == 4 and all(ch in STEMS for ch in x)]
    br_lines = [x for x in w if len(x) == 4 and all(ch in BRANCH for ch in x)]
    want = [pillars.get(k) for k in ("hour", "day", "month", "year")]
    if any(v is None for v in want):
        return False
    return any(all(s[k] + br[k] == want[k] for k in range(4)) for s in stem_lines for br in br_lines)


def main() -> int:
    errs = []
    cases = load_cases()
    if len(cases) != WANT_N:
        errs.append(f"「表 L」案例数 {len(cases)} ≠ {WANT_N}")
    books = Counter(c["book"] for c in cases)
    if set(books) != {WANT_BOOK}:
        errs.append(f"书名分布变了：{dict(books)}")

    mapping = book_to_wikitext()
    path = mapping.get(WANT_BOOK)
    if path is None or not path.is_file():
        errs.append(f"book={WANT_BOOK} 的 wikitext 未登记或不在盘：{path}")
        lines = []
    else:
        lines = path.read_text(encoding="utf-8", errors="replace").splitlines()

    if lines:
        not_start, not_recon = [], []
        for c in cases:
            if not (1 <= c["ln"] <= len(lines)) or not lines[c["ln"] - 1].strip().startswith("{|"):
                not_start.append((c["id"], c["ln"]))
            elif not reconstructs(lines, c["ln"], c["pillars"]):
                not_recon.append((c["id"], c["ln"]))
        if not_start:
            errs.append(f"所指行不是表格起点／越界：{len(not_start)} 例 {not_start[:5]}")
        if not_recon:
            errs.append(f"表块内复原不出四柱：{len(not_recon)} 例 {not_recon[:5]}")

        # 变异：拿第一例，行号 +1 必须同时失去起点与可复原
        probe = cases[0]
        moved = probe["ln"] + 1
        still_head = 1 <= moved <= len(lines) and lines[moved - 1].strip().startswith("{|")
        still_ok = reconstructs(lines, moved, probe["pillars"])
        if still_head or still_ok:
            errs.append(f"变异不成立：{probe['id']} 行号 +1 后仍判通过（起点={still_head}／可复原={still_ok}）")

    if errs:
        print("× 案例库表锚：")
        for e in errs:
            print(f"   - {e}")
        return 1

    print(f"√ 案例库表锚：{len(cases)} 例「表 L」全部指向《{WANT_BOOK}》wikitext 的 wikitable 起点，"
          f"且表块内可按时日月年列序复原出该例四柱；行号 +1 即判红（非恒真）")
    return 0


if __name__ == "__main__":
    sys.exit(main())
