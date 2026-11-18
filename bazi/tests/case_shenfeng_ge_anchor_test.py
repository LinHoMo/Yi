# -*- utf-8 -*-
"""神峰通考「格名行＋命例行」锚：2 例三点一致（第六百六十五批）。

这本书的 wikitext **没有任何标题结构**（`^=` 行数＝0），所以不能像 663 那样按章节区间判。它的结构是
「格名独立成行 → 『楠曰：格名者…』疏解 → 命例行（四柱 ＋ 空格 ＋ 命例注）→ 断语」的线性排法，因此判据改为：

  1. **格名行**：`location` 的格名在书里**独立成行**（该行 strip 后恰等于格名），且往下 5 行内出现
     「楠曰：<格名>」的疏解开头（证明这个格名是真标题，不是正文里顺口提到的）；
  2. **命例四柱行**：案例四柱（去空格连写）在书里某一行逐字出现，且**该行同时含 `location` 括注**
     （命例注，如「临川会元山御史贵命」）——四柱与命例注同源，防止张冠李戴；
  3. **引文**：`source_quote` **全文**逐字出现在某一行（不是只看前缀）。

负例自证（--selftest，只改内存）：① `BY001` 括注换成另一命例的注 → 命例行不含括注；② `BY002` 年柱
辛亥→乙亥 → 四柱串在书里不存在；③ `BY001` 引文首字 癸→壬 → 引文不可查。
"""
from __future__ import annotations

import copy
import json
import re
import sys
from pathlib import Path

if sys.stdout.encoding and sys.stdout.encoding.lower() not in ("utf-8", "utf8"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

DISC = Path(__file__).resolve().parents[1]
WI = DISC / "data" / "sources" / "shen-feng-tong-kao.wikitext.txt"
CASES = DISC / "data" / "cases"

BOOK = "神峰通考"
LOC = re.compile(r"人命见验说类·(.+?)（(.+)）")
DROP = set("""'{}|[]*_　 ・，。、；：！？「」『』（）()《》—…．\n\r\t""")
PILLAR_KEYS = ("year", "month", "day", "hour")


def _norm(s: str) -> str:
    return "".join(ch for ch in s if ch not in DROP)


def _load():
    lines = WI.read_text(encoding="utf-8", errors="replace").splitlines()
    cases = []
    for p in sorted(CASES.glob("*.json")):
        obj = json.loads(p.read_text(encoding="utf-8"))
        items = obj if isinstance(obj, list) else (obj.get("cases") or [])
        for c in items:
            if not (isinstance(c, dict) and c.get("id")):
                continue
            if str(c.get("book") or "") != BOOK:
                continue
            loc = str(c.get("location") or "").strip()
            m = LOC.fullmatch(loc)
            if not m:
                continue
            cases.append({"id": c["id"], "ge": m.group(1), "note": m.group(2),
                          "quote": str(c.get("source_quote") or ""),
                          "pillars": c.get("pillars") or {}, "file": p.name})
    return lines, cases


def check(lines, cases) -> tuple[list[str], dict]:
    fails = []
    info = {"total": len(cases), "headings": sum(1 for l in lines if re.match(r"^=+", l.strip()))}
    for c in cases:
        # 1 格名行
        ge_rows = [i + 1 for i, l in enumerate(lines) if l.strip() == c["ge"]]
        if not ge_rows:
            fails.append(f"{c['id']}：格名「{c['ge']}」在书里没有独立成行")
            continue
        ge_ln = ge_rows[0]
        win = [l.strip() for l in lines[ge_ln: ge_ln + 6]]
        if not any(l.startswith("楠曰") and c["ge"] in l for l in win):
            fails.append(f"{c['id']}：格名行之后 5 行内没有「楠曰：{c['ge']}」的疏解开头")
            continue
        # 2 命例四柱行
        pl = c["pillars"]
        if not all(pl.get(k) for k in PILLAR_KEYS):
            fails.append(f"{c['id']}：四柱不全，命例行无从核")
            continue
        tight = "".join(pl[k] for k in PILLAR_KEYS)
        same = [i + 1 for i, l in enumerate(lines) if tight in _norm(l)]
        if not same:
            fails.append(f"{c['id']}：四柱「{' '.join(pl[k] for k in PILLAR_KEYS)}」在书里找不到")
            continue
        if not any(c["note"] in lines[ln - 1] for ln in same):
            fails.append(f"{c['id']}：四柱所在行不含命例注「{c['note']}」（四柱与命例注不同源）")
            continue
        # 3 引文全文
        q = _norm(c["quote"])
        if not q:
            fails.append(f"{c['id']}：无 source_quote")
            continue
        if not any(q in _norm(l) for l in lines):
            fails.append(f"{c['id']}：引文全文在书里查不到（不是只看前缀）")
    return fails, info


def selftest(lines, cases) -> int:
    fails, info = check(lines, cases)
    if fails:
        print("✗ 正例未过，先修在盘数据")
        for f in fails:
            print("  ", f)
        return 1

    def mut(cid, **kw):
        cs = copy.deepcopy(cases)
        for c in cs:
            if c["id"] == cid:
                c.update(kw)
                return cs
        raise KeyError(cid)

    f1, _ = check(lines, mut("BY001", note="临川陆江副使命化火畏水"))
    ok1 = any("不同源" in x for x in f1)
    p2 = dict(next(c for c in cases if c["id"] == "BY002")["pillars"])
    p2["year"] = "乙亥"
    f2, _ = check(lines, mut("BY002", pillars=p2))
    ok2 = any("找不到" in x for x in f2)
    f3, _ = check(lines, mut("BY001", quote="壬水生酉" + next(c for c in cases if c["id"] == "BY001")["quote"][5:]))
    ok3 = any("引文全文" in x for x in f3)
    print(f"  负例①（BY001 括注换成他例注）判红={bool(f1)}，点名不同源={ok1}")
    print(f"  负例②（BY002 年柱 辛亥→乙亥）判红={bool(f2)}，点名四柱不存在={ok2}")
    print(f"  负例③（BY001 引文首字 癸→壬）判红={bool(f3)}，点名引文不可查={ok3}")
    ok = ok1 and ok2 and ok3
    print(f"[selftest] {'√ 三个负例都判红：' if ok else '× 负例自证未过：'}"
          f"{info['total']} 例／本书标题行 {info['headings']}")
    return 0 if ok else 1


def main() -> int:
    lines, cases = _load()
    if "--selftest" in sys.argv:
        return selftest(lines, cases)
    fails, info = check(lines, cases)
    for f in fails:
        print("×", f)
    if fails:
        return 1
    print(f"√ 神峰「格名行＋命例行」锚：{info['total']} 例三点全过（独立格名行＋楠曰疏解、"
          f"四柱与命例注同行、引文全文逐字）；本书 wikitext 标题行 {info['headings']} 个——"
          f"无章节结构是事实，故按线性排法取锚，不假装有章")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
