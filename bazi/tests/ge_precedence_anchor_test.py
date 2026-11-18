# -*- utf-8 -*-
"""格之先后与兼格的引文锚：书说的每句都要能在底本那一行逐字找到（第七百四十三批）。

743 批把两条挂了 100 多批的「待裁」改判成「书已说清」：

- **甲**（会支与透干同时发生谁先）：源L221「一透则一用，兼透则兼用，透而又会，则透与会并用」——
  书要**并用**，不排序；
- **乙**（正格与兼格是否合并格名）：源L157「格成正财，正官乃其兼格也」——**正格一名、兼格一名，分列**。

改判的依据是引文，所以引文必须**机器可回验**：本门拿 `QUOTES` 逐条去底本对应行做子串比对，
并核对文档（`bazi/references/bazi_ge_precedence.md`）确实写了这些引文、且两句裁定都在。

判据：
① 每条引文是其登记行的**逐字子串**（错一个字就红——这就是"逐字照录"的机器侧）；
② 文档里引文原样出现（文档不许转述后再挂引号）；
③ 文档必须同时含「并用」裁定与「分列不合并」裁定（改判的两条结论不许悄悄丢掉）。

负例自证（`--selftest`，只改内存）：① 引文改一个字；② 引文挂错行；③ 文档删掉「并用」结论；
④ 文档把引文换成转述（引号还在但字变了）。
"""
from __future__ import annotations

import io
import sys
from pathlib import Path

if sys.stdout.encoding and sys.stdout.encoding.lower() not in ("utf-8", "utf8"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "bazi" / "data" / "sources" / "ziping_zhenquan_pingzhu_dz.dz.txt"
DOC = ROOT / "bazi" / "references" / "bazi_ge_precedence.md"

# (源L 行号, 逐字引文)——顺序即文档里出现的顺序
QUOTES: tuple[tuple[int, str], ...] = (
    (221, "一透则一用，兼透则兼用，透而又会，则透与会并用。"),
    (154, "藏甲透丙，会午会戌，则寅午戌三合，伤化为财"),
    (154, "盖寅午戌三合变化在前，不作伤官见官论也。"),
    (134, "必看四柱有无财官煞食透干会支，另取用神"),
    (157, "格成正财，正官乃其兼格也"),
    (157, "乙生申月，透壬化印，而又透戊，则财能生官，印逢财而退位"),
)

# 两条裁定各自的关键词（文档必须都有）
VERDICTS = {
    "甲·并用": ("透与会并用", "不排序"),
    "乙·分列": ("正格一名", "兼格一名", "不合并"),
}


def judge(quotes, lines: list[str], doc: str, verdicts) -> list[str]:
    fails = []
    for n, q in quotes:
        if not (1 <= n <= len(lines)):
            fails.append(f"源L{n} 越界（底本只有 {len(lines)} 行）")
        elif q not in lines[n - 1]:
            fails.append(f"源L{n} 找不到逐字引文「{q[:12]}…」——引文与底本不符（改一个字都算）")
        if q not in doc:
            fails.append(f"文档里没有逐字引文「{q[:12]}…」——不许转述后再挂引号")
    for label, words in verdicts.items():
        missing = [w for w in words if w not in doc]
        if missing:
            fails.append(f"裁定「{label}」在文档里缺关键词：{missing}——改判结论不许悄悄丢")
    return fails


def main() -> int:
    lines = io.open(SRC, encoding="utf-8").read().split("\n")
    doc = io.open(DOC, encoding="utf-8").read()
    quotes = list(QUOTES)

    if "--selftest" in sys.argv:
        base = judge(quotes, lines, doc, VERDICTS)
        if base:
            print("✗ 正例未过：")
            for f in base:
                print("  ", f)
            return 1
        print(f"  正例：{len(quotes)} 条引文逐字命中底本、原样在文档里；两条裁定关键词齐全")
        bad = [(quotes[0][0], quotes[0][1].replace("并", "併", 1))] + quotes[1:]
        f1 = judge(bad, lines, doc, VERDICTS)
        moved = [(quotes[0][0] + 1, quotes[0][1])] + quotes[1:]
        f2 = judge(moved, lines + [""] if False else lines, doc, VERDICTS)
        shrink = "## 三、" + doc.split("## 三、", 1)[-1] if "## 三、" in doc else doc
        f3 = judge(quotes, lines, shrink, VERDICTS)
        reword = [(n, q) for n, q in quotes[1:]] + [(quotes[0][0], "透与会并用，不排序")]
        f4 = judge(reword, lines, doc.replace(quotes[0][1], "透与会并用，不排序"), VERDICTS)
        ok1 = any("引文与底本不符" in x for x in f1)
        ok2 = any("找不到逐字引文" in x for x in f2)
        ok3 = any("缺关键词" in x for x in f3)
        ok4 = any("引文与底本不符" in x for x in f4)
        for label, v in (("①（改一个字）", ok1), ("②（挂错行）", ok2),
                          ("③（删掉裁定）", ok3), ("④（转述挂引号）", ok4)):
            print(f"  负例{label}判红={v}")
        ok = all((ok1, ok2, ok3, ok4))
        print(f"[selftest] {'√ 四个负例都判红' if ok else '× 负例自证未过'}")
        return 0 if ok else 1

    fails = judge(quotes, lines, doc, VERDICTS)
    for f in fails:
        print("×", f)
    if fails:
        return 1
    print(f"√ 格之先后：{len(quotes)} 条引文逐字命中底本（源L221／154／134／157），"
          f"文档原样引用；两条裁定（并用／分列不合并）俱全")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
