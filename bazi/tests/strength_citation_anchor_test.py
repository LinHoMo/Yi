# -*- utf-8 -*-
"""书证文案的行锚：文档说的每一行，必须真的长在那一行（第七百四十二批）。

742 批把「零书证／未做改取」三条门从**全文级**收窄成**位置判据**，收窄的依据是一份
逐行锚定的现场表（`bazi/references/bazi_strength_citation_audit.md` §二）。这份表如果
和 `strength.py` 漂移了（引擎加了行、删了行、把 token 挪出去了），收窄就变成"用一份过期
地图放宽判据"——本门就是那张地图的**钉**：

① 文档里每一个 `| 行号 | token |` 断言，该行必须仍含该 token；
② 文档登记的 token 总数必须与源码实测相等（多了＝地图漏标，少了＝地图多标）；
③ 源码里每一个 token 出现，必须落在四个登记型核查函数体内，或落在带「核查／登记型」的行尾注释里
   （与三条门同一条判据，避免地图与判据各说各话）；
④ `pattern` 的赋值必须早于四个核查调用点（登记型不改定格的**结构**证据）。

负例自证（`--selftest`，只改内存）：① 把文档某条行号挪一位；② 往源码某行塞一个裸 token；
③ 把 `pattern` 那行移到核查调用之后；④ 文档声称一个源码里没有的行。
"""
from __future__ import annotations

import io
import re
import sys
from pathlib import Path

if sys.stdout.encoding and sys.stdout.encoding.lower() not in ("utf-8", "utf8"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "bazi" / "scripts" / "bazi_factors" / "strength.py"
DOC = ROOT / "bazi" / "references" / "bazi_strength_citation_audit.md"

TOKENS = ("透干", "会支", "会局", "司令", "兼格", "源L")
# 文档 §二 里允许的两种行形态：「| 行号, 行号 | token | …」与「| 行号, 行号, 行号 | token | …」
ROW = re.compile(r"^\|\s*([0-9][0-9, ]*?)\s*\|\s*((?:(?:透干|会支|会局|司令|兼格|源L)[、]?)+)\s*\|", re.M)


def read_lines(p: Path) -> list[str]:
    return io.open(p, encoding="utf-8").read().split("\n")


def doc_claims(text: str) -> list[tuple[int, str]]:
    out: list[tuple[int, str]] = []
    for group, toks in ROW.findall(text):
        for n in [int(x) for x in re.split(r"\s*,\s*", group.strip()) if x.strip().isdigit()]:
            for tok in [x for x in toks.split("、") if x]:
                out.append((n, tok))
    return out


def src_hits(lines: list[str]) -> list[tuple[int, str, bool]]:
    """(行号, token, 是否合法)——合法＝在 `*_check` 体内，或 token 落在带「核查／登记型」的注释里。"""
    hits = []
    inside = False
    for n, line in enumerate(lines, 1):
        if line.startswith("def "):
            inside = line[4:].split("(")[0].endswith("_check")
        h = line.find("#")
        in_comment = h >= 0 and ("核查" in line[h:] or "登记型" in line[h:])
        for tok in TOKENS:
            if tok not in line:
                continue
            pos = line.find(tok)
            hits.append((n, tok, bool(inside or (in_comment and pos > h))))
    return hits


def judge(claims: list[tuple[int, str]], lines: list[str], hits: list[tuple[int, str, bool]]) -> list[str]:
    fails = []
    for n, tok in claims:
        if not (1 <= n <= len(lines)):
            fails.append(f"文档声称第 {n} 行有「{tok}」，但源码只有 {len(lines)} 行——地图越界")
        elif tok not in lines[n - 1]:
            fails.append(f"文档声称第 {n} 行有「{tok}」，该行现在没有——行号漂移，地图过期")
    bad = [(n, t) for n, t, ok in hits if not ok]
    for n, t in bad:
        fails.append(f"strength.py:{n} 的「{t}」不在登记型核查里——判据会误报，要么改代码要么改地图")
    if len(claims) != len(hits) and not bad:
        fails.append(f"文档登记 {len(claims)} 处／源码实测 {len(hits)} 处——地图与现场不符，重跑 §二")
    pat = next((i for i, l in enumerate(lines, 1) if '"pattern": pattern,' in l), None)
    calls = [i for i, l in enumerate(lines, 1) if re.search(r'"pattern_(tou_gan|hui_zhi|jian_ge|yin_cai)":', l)]
    if pat is None:
        fails.append("返回体里找不到 `\"pattern\": pattern,`——结构证据断了")
    elif calls and pat > min(calls):
        fails.append(f"`pattern` 在第 {pat} 行、却在第 {min(calls)} 行的核查之后赋值——登记型可能覆盖定格")
    return fails


def main() -> int:
    lines = read_lines(SRC)
    text = io.open(DOC, encoding="utf-8").read()
    claims = doc_claims(text)
    hits = src_hits(lines)
    known = dict(((n, t), True) for n, t, ok in hits if ok)

    if "--selftest" in sys.argv:
        base = judge(claims, lines, hits)
        if base:
            print("✗ 正例未过：")
            for f in base:
                print("  ", f)
            return 1
        print(f"  正例：文档锚 {len(claims)} 处＝源码命中 {len(hits)} 处；全部落在登记型核查里；`pattern` 仍在核查之前")
        moved = [(claims[0][0] + 1, claims[0][1])] + claims[1:]
        f1 = judge(moved, lines, hits)
        faked = lines[:]
        faked[5] = faked[5] + "  # 透干改取"
        f2 = judge(claims, faked, src_hits(faked))
        shifted = [l for l in lines if '"pattern": pattern,' not in l]
        shifted.insert(next(i for i, l in enumerate(shifted, 1) if '"pattern_hui_zhi"' in l), '        "pattern": pattern,')
        f3 = judge(claims, shifted, src_hits(shifted))
        ghost = claims + [(len(lines) + 9, "源L")]
        f4 = judge(ghost, lines, hits)
        ok1 = any("行号漂移" in x for x in f1) or any("该行现在没有" in x for x in f1)
        ok2 = any("不在登记型核查里" in x for x in f2)
        ok3 = any("核查之后赋值" in x for x in f3)
        ok4 = any("地图越界" in x for x in f4)
        for label, v in (("①（行号漂一位）", ok1), ("②（裸 token）", ok2),
                          ("③（pattern 后置）", ok3), ("④（幽灵行）", ok4)):
            print(f"  负例{label}判红={v}")
        ok = all((ok1, ok2, ok3, ok4))
        print(f"[selftest] {'√ 四个负例都判红' if ok else '× 负例自证未过'}")
        return 0 if ok else 1

    fails = judge(claims, lines, hits)
    for f in fails:
        print("×", f)
    if fails:
        return 1
    print(f"√ 书证行锚：文档 {len(claims)} 处锚点与 `strength.py` 逐行相符；全部落在四个登记型核查内；"
          f"`pattern` 仍在核查调用之前（登记型不改定格）")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
