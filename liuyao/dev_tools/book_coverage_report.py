# -*- coding: utf-8 -*-
"""六爻古籍「被引覆盖」只读报表（577 批）。

回答一个此前只能靠手抄台账的问题：**每部在库古籍，被仓库里的书证引到过哪些行、
覆盖了全书多少**。口径刻意保守，只统计带书名的 `源L<n>` 与同行承接（同一行/相邻行
先出现《书名》后出现的裸 `源L<n>`），不做任何语义推断。

- 底本清单来自 `data/sources/*.provenance.json`（题名 + 非空行数）；
- 同名双底本（wikitext / dz）合并计一行，`_dz` 优先（与 check_source_readings 同规则）;
- 引文扫描全仓文本（*.py/*.md/*.json），跳过 `data/sources/`（避免底本自引）；
- 覆盖率为「被引不同行 / 全书非空行」，只作**审计线索**，不是质量分，更不是预测率。

    python dev_tools/book_coverage_report.py
    python dev_tools/book_coverage_report.py --json data/cache/source_coverage.json
    python dev_tools/book_coverage_report.py --selftest
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

HERE = Path(__file__).resolve().parent
DISC = HERE.parent
SOURCES = DISC / "data" / "sources"

# 《书名》源L123 / 源L123-125 / 源L123/125
_BOOK_RE = re.compile(r"《([^》]{1,24})》")
_REF_RE = re.compile(r"源\s*L\s*(\d+(?:\s*[-–—/、]\s*\d+)*)")
_ALIAS = {"增删卜易": "增刪卜易", "黄金策": "黃金策"}
# 两份早期 provenance 未写 title，且与 dz 底本文件名不同（huangjince 无下划线），
# 按已知题名回退；这是**登记表**，不是猜测：题名见 source_ledger.md 的书目行。
_STEM_TITLE = {"huangjin_ce": "黃金策", "zengshan_buyi": "增刪卜易"}


def _title(meta: dict, stem: str, fallback: str = "") -> str:
    title = (meta.get("title") or "").strip() or fallback or _STEM_TITLE.get(stem, "")
    if not title:
        title = stem.replace("_dz", "")
    return _ALIAS.get(title, title)


def load_corpora() -> dict[str, dict]:
    out: dict[str, dict] = {}
    metas = []
    # 先收同组（同名双底本）里第一个非空 title，供缺 title 的早期 provenance 回退
    group_title: dict[str, str] = {}
    for p in sorted(SOURCES.glob("*.provenance.json")):
        meta = json.loads(p.read_text(encoding="utf-8"))
        stem = p.name.replace(".provenance.json", "")
        base = stem.replace("_dz", "")
        if (meta.get("title") or "").strip():
            group_title.setdefault(base, _title(meta, stem))
        metas.append((p, meta, stem, base))
    for p, meta, stem, base in metas:
        title = _title(meta, stem, group_title.get(base, ""))
        path = DISC / (meta.get("source_file") or f"data/sources/{stem}.txt")
        item = {
            "title": title,
            "path": path,
            "lines": (meta.get("stats") or {}).get("lines") or 0,
            "bytes": path.stat().st_size if path.exists() else 0,
            "prefer": 1 if stem.endswith("_dz") else 0,
            "stem": stem,
        }
        cur = out.get(title)
        if cur is None or item["prefer"] > cur["prefer"]:
            out[title] = item
    return out


def _expand(spec: str) -> list[int]:
    nums: list[int] = [
        int(part.strip()) for part in re.split(r"[-–—/、]", spec) if part.strip().isdigit()
    ]
    # 区间写法 L3200-3205：首末都在时补全（上限 30 行，防止异常文本撑爆）
    if nums and any(ch in spec for ch in "-–—"):
        lo, hi = min(nums), max(nums)
        if 0 < hi - lo <= 30:
            nums = list(range(lo, hi + 1))
    return nums


def scan_citations(text: str, titles: set[str]) -> dict[str, set[int]]:
    """按行扫描：书名建立上下文，裸 `源L` 承接最近一本书（跨行保留）。

    一行里出现**未登记**书名时，该行的裸引一律不归属——否则会把别书的行号
    记到上一本书头上，覆盖率就被虚高。
    """
    hits: dict[str, set[int]] = {t: set() for t in titles}
    current = ""
    for line in text.splitlines():
        books = [_ALIAS.get(m.group(1), m.group(1)) for m in _BOOK_RE.finditer(line)]
        known = [t for t in books if t in titles]
        if books:
            say_nothing = not known
            if known:
                current = known[-1]
        else:
            say_nothing = False
        if say_nothing:
            continue
        for m in _REF_RE.finditer(line):
            if current:
                hits[current].update(_expand(m.group(1)))
    return hits


def collect(titles: set[str], corpora: dict[str, dict]) -> dict[str, dict]:
    hits = {t: set() for t in titles}
    files = 0
    for p in DISC.rglob("*"):
        if not p.is_file() or p.suffix.lower() not in (".py", ".md", ".json"):
            continue
        rel = p.relative_to(DISC).as_posix()
        if rel.startswith("data/sources/") or rel.startswith("data/cache/"):
            continue
        try:
            text = p.read_text(encoding="utf-8", errors="replace")
        except Exception:
            continue
        files += 1
        got = scan_citations(text, titles)
        for t, s in got.items():
            hits[t] |= s

    # 结构化锚点：案例 JSON 的 provenance.source_file + line 字段（案例不写 `源L` 字样）
    file_to_title = {c["path"].name: t for t, c in corpora.items()}
    for p in sorted((DISC / "data" / "cases").glob("*.json")):
        try:
            doc = json.loads(p.read_text(encoding="utf-8"))
        except Exception:
            continue
        cases = doc.get("cases") if isinstance(doc, dict) else doc
        if not isinstance(cases, list):
            continue
        for c in cases:
            if not isinstance(c, dict):
                continue
            prov = c.get("provenance") or {}
            src = prov.get("source_file") or c.get("source_file") or ""
            title = file_to_title.get(Path(src).name)
            if not title:
                continue
            for key in ("line_no", "line", "table_line", "day_line", "source_line"):
                v = prov.get(key, c.get(key))
                if isinstance(v, int) and v > 0:
                    hits[title].add(v)
    return {"hits": hits, "scanned_files": files}


def report(corpora: dict[str, dict], data: dict) -> str:
    rows = []
    for title in sorted(corpora):
        c = corpora[title]
        got = len(data["hits"][title])
        lines = c["lines"] or 0
        pct = (got / lines * 100) if lines else 0.0
        rows.append((title, c["path"].name, c["bytes"], lines, got, pct))
    head = ("| 书 | 底本 | 字节 | 非空行 | 被引不同行 | 覆盖率 |\n"
            "|---|---|---|---|---|---|")
    body = "\n".join(
        f"| 《{t}》 | `{f}` | {b:,} | {n:,} | {g:,} | {p:.1f}% |"
        for t, f, b, n, g, p in rows
    )
    total_hit = sum(g for *_, g, _ in rows)
    return (f"{head}\n{body}\n\n"
            f"合计：{len(rows)} 部（同名双底本合并）｜扫描文件 {data['scanned_files']} 份｜"
            f"去重后共引到 {total_hit:,} 行。\n"
            "口径：只统计带书名的 `源L<n>` 与同行承接；覆盖率为审计线索，不是质量分。")


def main() -> int:
    ap = argparse.ArgumentParser(description="六爻古籍被引覆盖只读报表")
    ap.add_argument("--json", type=Path, help="把明细写到指定路径（建议 data/cache/ 下）")
    ap.add_argument("--selftest", action="store_true", help="用内存样本验扫描口径（含负例）")
    args = ap.parse_args()

    if args.selftest:
        titles = {"甲书", "乙书"}
        sample = "《甲书》源L10「a」、源L12「b」\n《乙书》源L7-9「c」\n源L20「d」\n"
        got = scan_citations(sample, titles)
        assert got["甲书"] == {10, 12}, got["甲书"]
        assert got["乙书"] == {7, 8, 9, 20}, got["乙书"]
        # 负例：另一本书名不得吞掉本行；未登记书名也不得建键
        got2 = scan_citations("《丙书》源L99", titles)
        assert got2 == {"甲书": set(), "乙书": set()}, got2
        print("selftest 通过：同行承接/区间展开/未登记书名不计数")
        return 0

    corpora = load_corpora()
    data = collect(set(corpora), corpora)
    print(report(corpora, data))
    if args.json:
        payload = {
            "corpora": {
                t: {"path": c["path"].as_posix(), "lines": c["lines"], "bytes": c["bytes"]}
                for t, c in corpora.items()
            },
            "cited_lines": {t: sorted(s) for t, s in data["hits"].items()},
            "scanned_files": data["scanned_files"],
        }
        args.json.parent.mkdir(parents=True, exist_ok=True)
        args.json.write_text(json.dumps(payload, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        print(f"明细 → {args.json}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
