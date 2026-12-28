# -*- utf-8 -*-
"""书证文案的行锚：文档说的每一行，必须真的长在那一行（第七百四十二批）。

742 批把「零书证／未做改取」三条门从**全文级**收窄成**位置判据**，收窄的依据是一份
逐行锚定的现场表（`bazi/references/bazi_strength_citation_audit.md` §二）。这份表如果
和 `strength.py` 漂移了（引擎加了行、删了行、把 token 挪出去了），收窄就变成"用一份过期
地图放宽判据"——本门就是那张地图的**钉**：

① 文档里每一个 `| 行号 | token |` 断言，该行必须仍含该 token；
② 文档登记的 token 总数必须与源码实测相等（多了＝地图漏标，少了＝地图多标）；
③ 逐行核对四个登记型核查、标明核查的注释和从儿取用分支两处限定文字；
④ `pattern` 的赋值必须早于四个核查调用点（登记型不改定格的**结构**证据）。

负例自证（`--selftest`，只改内存）：① 把文档某条行号挪一位；② 往源码某行塞一个裸 token；
③ 后置定格键；④ 虚构行号；⑤ 从儿分支回写格名；⑥ 从儿分支新增改取文字。
"""
from __future__ import annotations

import ast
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


def child_use_lines(lines: list[str]) -> set[int]:
    """从儿另核喜忌。只认该分支内两处已核文字，回写格名则两处都拒绝。"""
    try:
        tree = ast.parse("\n".join(lines))
    except SyntaxError:
        return set()
    allowed = {
        '# 《滴天髓阐微》顺局 5265–5267。通用从弱分支也可标从儿，另核提纲、财与透干。',
        'missing.append("印或官杀透干")',
    }
    for fn in tree.body:
        if not isinstance(fn, ast.FunctionDef) or fn.name != "strength_and_pattern":
            continue
        for branch in ast.walk(fn):
            if not isinstance(branch, ast.If) or lines[branch.lineno - 1].strip() != (
                'elif from_type == "真从" and from_kind == "从儿":'
            ):
                continue
            if any(isinstance(node, ast.Name) and node.id == "pattern" and isinstance(node.ctx, ast.Store)
                   for node in ast.walk(branch)):
                return set()
            return {n for n in range(branch.lineno + 1, branch.body[-1].end_lineno + 1)
                    if lines[n - 1].strip() in allowed}
    return set()


def src_hits(lines: list[str]) -> list[tuple[int, str, bool]]:
    """(行号, token, 是否属于登记位置)，供行锚与定格两门共用。"""
    hits = []
    child_lines = child_use_lines(lines)
    inside = False
    for n, line in enumerate(lines, 1):
        if line.startswith("def "):
            inside = line[4:].split("(")[0] in {
                "_tou_gan_check", "_hui_zhi_check", "_jian_ge_check", "_yin_cai_tui_wei_check",
            }
        h = line.find("#")
        in_comment = h >= 0 and ("核查" in line[h:] or "登记型" in line[h:])
        for tok in TOKENS:
            if tok not in line:
                continue
            pos = line.find(tok)
            hits.append((n, tok, inside or (in_comment and pos > h) or n in child_lines))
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
        fails.append(f"strength.py:{n} 的「{t}」超出登记位置，须复核是否改变定格")
    if sorted(claims) != sorted((n, t) for n, t, _ in hits) and not bad:
        fails.append(f"文档登记 {len(claims)} 处／源码实测 {len(hits)} 处——地图与现场不符，重跑 §二")
    pat = next((i for i, l in enumerate(lines, 1) if '"pattern": pattern,' in l), None)
    calls = [i for i, l in enumerate(lines, 1) if re.search(r'"pattern_(tou_gan|hui_zhi|jian_ge|yin_cai)":', l)]
    if pat is None:
        fails.append("返回体里找不到 `\"pattern\": pattern,`——结构证据断了")
    elif len(calls) != 4:
        fails.append("登记型核查调用须有四处")
    elif pat > min(calls):
        fails.append(f"`pattern` 在第 {pat} 行、却在第 {min(calls)} 行的核查之后赋值——登记型可能覆盖定格")
    return fails


def main() -> int:
    lines = read_lines(SRC)
    text = io.open(DOC, encoding="utf-8").read()
    claims = doc_claims(text)
    hits = src_hits(lines)

    if "--selftest" in sys.argv:
        base = judge(claims, lines, hits)
        if base:
            print("✗ 正例未过：")
            for f in base:
                print("  ", f)
            return 1
        print(f"  正例：文档锚 {len(claims)} 处＝源码命中 {len(hits)} 处；从儿取用与登记型核查各自定位")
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
        ok2 = any("超出登记位置" in x for x in f2)
        ok3 = any("核查之后赋值" in x for x in f3)
        ok4 = any("地图越界" in x for x in f4)
        pos = next(i for i, line in enumerate(lines) if 'missing.append("印或官杀透干")' in line)
        overwrite = lines[:]
        overwrite.insert(pos + 1, '            pattern = "正印格"')
        ast.parse("\n".join(overwrite))
        ok5 = (pos + 1, "透干", False) in src_hits(overwrite)
        extra = lines[:]
        extra[pos] += "  # 透干改取"
        ok6 = (pos + 1, "透干", False) in src_hits(extra)
        for label, v in (("①（行号漂一位）", ok1), ("②（裸 token）", ok2),
                          ("③（pattern 后置）", ok3), ("④（幽灵行）", ok4),
                          ("⑤（从儿回写格名）", ok5), ("⑥（从儿另加改取）", ok6)):
            print(f"  负例{label}判红={v}")
        ok = all((ok1, ok2, ok3, ok4, ok5, ok6))
        print(f"[selftest] {'√ 六个负例都判红' if ok else '× 负例自证未过'}")
        return 0 if ok else 1

    fails = judge(claims, lines, hits)
    for f in fails:
        print("×", f)
    if fails:
        return 1
    print(f"√ 书证行锚：文档 {len(claims)} 处锚点与 `strength.py` 逐行相符；从儿取用与核查位置相符；"
          f"`pattern` 仍在核查调用之前（登记型不改定格）")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
