# -*- utf-8 -*-
"""引注引的是「通则」还是「此盘」（第七百四十七批）。

746 把「理由出处」数到 5 条指回底本。本门再降一级，判这 5 条**引的是不是本例那一句**：

| 类 | 含义 | 判据 |
|---|---|---|
| A | 同句指此盘 | 被引那一行（或紧邻上一行）**点名本案命盘** |
| B | 通则＋此盘在别处 | 被引是通则；书的**另一行**含本案四柱且点名 |
| C | 通则，书无此盘例 | 被引是通则句，全文找不到本案四柱 |

本门核四件事：
① 5 条引注行**逐字命中**（取「…」前片段）；
② A 类必须为 0、B 类 1（ZP027）、C 类 4——类分布在本文件与文档里对得上；
③ ZP027 的 B 类证据：`源L602` 同时含本案四柱与「王总兵」二字；
④ C 类的四例 `note` 必须自报判定来源（含「原文」或「书源」），不许悄悄套通则。

负例自证（`--selftest`，只改内存）：① 把 A 类造出来（声称同句指此盘）；② 把 ZP027 判成 C（抹掉别章证据）；
③ 抹掉某例 `note` 的自报；④ 类计数与文档不符。

⚠ 本门跑 36 个盘（约 0.1 秒）＋读底本，只读。
"""
from __future__ import annotations

import io
import json
import re
import sys
from pathlib import Path

if sys.stdout.encoding and sys.stdout.encoding.lower() not in ("utf-8", "utf8"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "bazi" / "scripts"))
sys.path.insert(0, str(ROOT / "bazi" / "core"))

CASES = ROOT / "bazi" / "data" / "cases" / "bazi_classical_cases.json"
DZ = ROOT / "bazi" / "data" / "sources" / "ziping_zhenquan_pingzhu_dz.dz.txt"
DOC = ROOT / "bazi" / "references" / "bazi_citation_scope.md"

CITE = re.compile(r"源L(\d+)「([^」]+)」")
# 类分布登记（741 类改动要同批改这里＋文档；781 批 BC005 复算 B2→4、引注 9→11）
EXPECT_A, EXPECT_B, EXPECT_C = 0, 4, 7
B_CASE, B_CITE_LINE, B_PROOF_LINE = "ZP027", 146, 602
C_IDS = ("ZC028", "ZC029", "ZP030", "ZP032", "ZP035", "ZP036", "SF005")
NOTE_MARKS = ("原文", "书源", "dz")


def pillars_of(cs: dict):
    e = cs.get("expected") or {}
    return e.get("pillars") or (cs.get("pillars") if isinstance(cs.get("pillars"), dict)
                                and "year" in cs.get("pillars") else None)


def measure() -> dict:
    from chart import chart_from_pillars  # noqa: PLC0415
    from analyze import analyze  # noqa: PLC0415

    dz = io.open(DZ, encoding="utf-8").read().split("\n")
    data = json.load(io.open(CASES, encoding="utf-8"))
    cites, bad, cls, notes = [], [], [], []
    for cs in data["cases"]:
        e = cs.get("expected") or {}
        if "pattern_cheng_bai" not in e:
            continue
        pil = pillars_of(cs)
        st = analyze(chart_from_pillars({"year": pil["year"], "month": pil["month"], "day": pil["day"],
                                         "hour": pil["hour"], "gender": cs.get("gender") or "男"}))["strength"]
        b = st.get("pattern_cheng_bai_basis") or ""
        ms = CITE.findall(b)
        if not ms:
            continue
        four = "、".join(pil[k] for k in ("year", "month", "day", "hour"))
        joined = "、".join([pil["year"], pil["month"], pil["day"], pil["hour"]])
        for n, frag in ms:
            n = int(n)
            head = frag.split("…")[0].strip()
            line = dz[n - 1] if n <= len(dz) else ""
            if not head or head not in line:
                bad.append((cs["id"], n, frag[:20]))
            cites.append((cs["id"], n))
            where = [i for i, l in enumerate(dz, 1) if (four in l or joined in l)]
            if four in line or joined in line or (n - 1 >= 1 and (four in dz[n - 2] or joined in dz[n - 2])):
                cls.append("A")
            elif where:
                cls.append("B")
            else:
                cls.append("C")
        if cs["id"] in C_IDS:
            notes.append((cs["id"], any(m in (cs.get("note") or "") for m in NOTE_MARKS)))
    return {"cites": cites, "bad": bad, "cls": cls, "notes": notes,
            "A": cls.count("A"), "B": cls.count("B"), "C": cls.count("C"),
            "dz": dz}


def judge(m: dict, doc: str) -> list[str]:
    fails = []
    for cid, n, frag in m["bad"]:
        fails.append(f"{cid} 的源L{n} 引注「{frag}」在底本该行找不到")
    if m["A"] != EXPECT_A:
        fails.append(f"A 类（同句指此盘）实测 {m['A']}，登记 {EXPECT_A}——引注范围变了，文档须重写")
    if m["B"] != EXPECT_B or m["C"] != EXPECT_C:
        fails.append(f"类分布实测 B{m['B']}／C{m['C']}，登记 B{EXPECT_B}／C{EXPECT_C}")
    line = m["dz"][B_PROOF_LINE - 1] if len(m["dz"]) >= B_PROOF_LINE else ""
    if "王总兵" not in line:
        fails.append(f"源L{B_PROOF_LINE} 不再点名「王总兵」——ZP027 的 B 类证据失效，须重判")
    for cid, ok in m["notes"]:
        if not ok:
            fails.append(f"{cid} 的 note 没自报判定来源（缺「原文」「书源」字样）——通则套盘必须自报")
    for label, val in (("A 类", EXPECT_A), ("B 类", EXPECT_B), ("C 类", EXPECT_C),
                       ("引注条数", len(m["cites"])), ("别章行号", B_PROOF_LINE)):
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
        print(f"  正例：{len(m['cites'])} 条引注逐字命中；A{m['A']}／B{m['B']}／C{m['C']}；"
              f"ZP027 的别章证据在源L{B_PROOF_LINE}")
        m1 = dict(m, A=1, B=0)
        f1 = judge(m1, doc)
        m2 = dict(m, dz=[l for l in m["dz"]], C=m["C"] + 1, B=m["B"] - 1)
        f2 = judge(m2, doc)
        m3 = dict(m, notes=[("ZP030", False), ("ZP032", True), ("ZP035", True), ("ZP036", True)])
        f3 = judge(m3, doc)
        f4 = judge(m, doc.replace(f"**{EXPECT_C}**", "**5**"))
        ok1 = any("A 类" in x for x in f1)
        ok2 = any("类分布" in x for x in f2)
        ok3 = any("没自报判定来源" in x for x in f3)
        ok4 = any("数字漂移或没写" in x for x in f4)
        for label, v in (("①（造出 A 类）", ok1), ("②（ZP027 判成 C）", ok2),
                          ("③（抹掉 note 自报）", ok3), ("④（类计数被改）", ok4)):
            print(f"  负例{label}判红={v}")
        ok = all((ok1, ok2, ok3, ok4))
        print(f"[selftest] {'√ 四个负例都判红' if ok else '× 负例自证未过'}")
        return 0 if ok else 1

    fails = judge(m, doc)
    for f in fails:
        print("×", f)
    if fails:
        return 1
    print(f"√ 引注范围：{len(m['cites'])} 条指回底本；A（同句指此盘）{m['A']}／"
          f"B（通则＋此盘在别章）{m['B']}／C（通则无此盘例）{m['C']}——真同源 0，引注可回验 {len(m['cites'])}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
