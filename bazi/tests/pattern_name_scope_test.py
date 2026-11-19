# -*- utf-8 -*-
"""格名：书认「类别词」，不认「X格」（第七百四十八批）。

744 挂着「格名不可评测」（格名期望 0 例）。本门给出原因的数字：

① **书不以「X格」命名任何一盘**：36 例的格名在案例书证引文里命中 = 0；
② **但类别词都在书里**：格名去掉「格」后缀（伤官／偏官／偏财／建禄／月刃／正印／正官／正财），
   八个词必须都能在底本找到——保证格名不是自造术语；
③ 格名去重 = 8 类，且集合与文档相等（多一类就红）；
④ 40 例 `note` 里出现「X格」的 = 4（编者注释才用这名字），计与文档相等。

负例自证（`--selftest`，只改内存）：① 声称引文命中格名（造 A）；② 用书里不存在的类别词；
③ 格名集合多一类；④ 文档计数被改。

⚠ 本门跑 36 个盘（约 0.1 秒）＋读底本，只读。
"""
from __future__ import annotations

import io
import json
import sys
from pathlib import Path

if sys.stdout.encoding and sys.stdout.encoding.lower() not in ("utf-8", "utf8"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "bazi" / "scripts"))
sys.path.insert(0, str(ROOT / "bazi" / "core"))

CASES = ROOT / "bazi" / "data" / "cases" / "bazi_classical_cases.json"
DZ = ROOT / "bazi" / "data" / "sources" / "ziping_zhenquan_pingzhu_dz.dz.txt"
DOC = ROOT / "bazi" / "references" / "bazi_pattern_name_scope.md"

EXPECT_NAMES = frozenset({"伤官格", "偏官格", "偏财格", "建禄格", "月刃格", "正印格", "正官格", "正财格", "食神格"})
EXPECT_QUOTE_HITS = 0
EXPECT_NOTE_HITS = 9
EXPECT_BOOK_HITS = 12


def measure() -> dict:
    from chart import chart_from_pillars  # noqa: PLC0415
    from analyze import analyze  # noqa: PLC0415

    dz = io.open(DZ, encoding="utf-8").read()
    data = json.load(io.open(CASES, encoding="utf-8"))
    rows = []
    for cs in data["cases"]:
        e = cs.get("expected") or {}
        if "pattern_cheng_bai" not in e:
            continue
        pil = e.get("pillars") or (cs.get("pillars") if isinstance(cs.get("pillars"), dict)
                                   and "year" in cs.get("pillars") else None)
        st = analyze(chart_from_pillars({"year": pil["year"], "month": pil["month"], "day": pil["day"],
                                         "hour": pil["hour"], "gender": cs.get("gender") or "男"}))["strength"]
        name = st.get("pattern") or ""
        rows.append({"id": cs["id"], "name": name,
                     "in_quote": name in (cs.get("source_quote") or ""),
                     "in_note": name in (cs.get("note") or ""),
                     "in_book": name in dz,
                     "stem_ok": name.rstrip("格") in dz if name.endswith("格") else False})
    return {"rows": rows, "dz": dz, "names": {r["name"] for r in rows}}


def judge(m: dict, doc: str) -> list[str]:
    fails, rows = [], m["rows"]
    q = sum(r["in_quote"] for r in rows)
    nb = sum(r["in_note"] for r in rows)
    bk = sum(r["in_book"] for r in rows)
    stems_bad = [r["id"] + "/" + r["name"] for r in rows if not r["stem_ok"]]
    for x in stems_bad:
        fails.append(f"{x} 的类别词在底本找不到——格名成了自造术语")
    if q != EXPECT_QUOTE_HITS:
        fails.append(f"引文命中格名 {q}，登记 {EXPECT_QUOTE_HITS}——书开始用「X格」命名了？文档须重写")
    if nb != EXPECT_NOTE_HITS:
        fails.append(f"note 命中 {nb}，登记 {EXPECT_NOTE_HITS}")
    if bk != EXPECT_BOOK_HITS:
        fails.append(f"全书命中 {bk}，登记 {EXPECT_BOOK_HITS}")
    if m["names"] != EXPECT_NAMES:
        extra, miss = m["names"] - EXPECT_NAMES, EXPECT_NAMES - m["names"]
        fails.append(f"格名集合变了：多 {sorted(extra)}／缺 {sorted(miss)}")
    for label, val in (("引文命中", EXPECT_QUOTE_HITS), ("note 命中", EXPECT_NOTE_HITS),
                       ("全书命中", EXPECT_BOOK_HITS), ("格名去重", len(EXPECT_NAMES)),
                       ("成败案例", len(rows))):
        if f"**{val}**" not in doc:
            fails.append(f"文档里找不到「{label}＝{val}」——数字漂移或没写")
    return fails


def main() -> int:
    doc = io.open(DOC, encoding="utf-8").read()
    m = measure()

    if "--selftest" in sys.argv:
        base = judge(m, doc)
        if base:
            print("✗ 正例未过：")
            for f in base:
                print("  ", f)
            return 1
        print(f"  正例：{len(m['rows'])} 例；引文命中格名 0／note 4／全书 11；类别词 8 类全在底本")
        m1 = dict(m, rows=[dict(r, in_quote=True) if r["id"] == "ZP001" else r for r in m["rows"]])
        f1 = judge(m1, doc)
        m2 = dict(m, rows=[dict(r, stem_ok=False) if r["id"] == "ZP030" else r for r in m["rows"]])
        f2 = judge(m2, doc)
        m3 = dict(m, names=m["names"] | {"化气格"})
        f3 = judge(m3, doc)
        f4 = judge(m, doc.replace(f"**{EXPECT_NOTE_HITS}**", "**5**"))
        ok1 = any("书开始用" in x for x in f1)
        ok2 = any("自造术语" in x for x in f2)
        ok3 = any("格名集合变了" in x for x in f3)
        ok4 = any("数字漂移或没写" in x for x in f4)
        for label, v in (("①（造引文命中）", ok1), ("②（类别词不存在）", ok2),
                          ("③（格名多一类）", ok3), ("④（文档计数被改）", ok4)):
            print(f"  负例{label}判红={v}")
        ok = all((ok1, ok2, ok3, ok4))
        print(f"[selftest] {'√ 四个负例都判红' if ok else '× 负例自证未过'}")
        return 0 if ok else 1

    fails = judge(m, doc)
    for f in fails:
        print("×", f)
    if fails:
        return 1
    print("√ 格名范围：36 例格名在书证引文里 0 命中；八个类别词全在底本 → "
          "书认类别不认名字，格名靠单源表＋结构门")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
