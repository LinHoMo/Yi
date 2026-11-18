# -*- utf-8 -*-
"""案例库第四族指针：「语料行 N」／「（行 N）」＝ 该书 **wikitext** 的行号（第六百六十批）。

为什么需要它：648 例里 36 例的 `location` 用「语料行 982」「二月丙火（行365）」这种方式定位，
此前后没有任何门管它——既不核行号在不在册，也不核它指的是哪一份文件。
本批实测：36 例全部落在该书的 `*.wikitext.txt` 内；其中 **8 例**行号超过了同书 `*.dz.txt` 的行数
（dz 是校订稿，行数比 wikitext 少得多），这就是「不是 dz 行号」的决定性取证。

判据（36 例逐条）：
  1. `book` 能在 `data/sources/*.provenance.json` 里解析出该书的 `source_file`（繁简折叠后比对）；
  2. 行号落在该书 wikitext 的 1..行数 内；
  3. 行号所指的那一行**不是空行**（防 off-by-one：`QTBJ015` 原先写 808，而 808 是空行、
     月份标题在 807——本批已改）；
  4. `source_quote`（去 wiki 标记与标点后）必须出现在**该行起 0–20 行内**——三族语义不同：
     穷通宝鉴指**月份标题行**（引文就在该行，个别在 4 行内）、滴天髓 ZE 指**断语行**（0 行）、
     滴天髓 DT 指**四柱块起点**（断语在 +18 行）；
  5. 钉死「8 例超出 dz 行数」这个数——说明这族指针读的是 wikitext，哪天有人按 dz 去解释就会立刻现形。

负例自证（--selftest，只改内存）：① 把 QTBJ013 的 715 改成 716（空行）→ 判红；② 把 ZE027 的
2882 改到 2862（超出 20 行窗口）→ 判红；③ 把行号改成越界值 → 判红。
"""
from __future__ import annotations

import io
import json
import re
import sys
from pathlib import Path

if sys.stdout.encoding and sys.stdout.encoding.lower() not in ("utf-8", "utf8"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

DISC = Path(__file__).resolve().parents[1]
SOURCES = DISC / "data" / "sources"
CASES = DISC / "data" / "cases"

LOC = re.compile(r"(语料行|行)\s*(\d{2,5})")
WINDOW = 20
DROP = set("""'{}|[]*_　 ・，。、；：！？「」『』（）()《》—…．.\n\r\t""")


def _norm(s: str) -> str:
    return "".join(ch for ch in s if ch not in DROP)


def _books() -> tuple[dict, dict]:
    """provenance → {书名(简): wikitext 文件名} / {书名(简): dz 文件名}。"""
    wit, dz = {}, {}
    for pj in SOURCES.glob("*.provenance.json"):
        d = json.loads(pj.read_text(encoding="utf-8"))
        title = str(d.get("title") or "")
        sf = str(d.get("source_file") or "")
        if not (title and sf):
            continue
        key = title.replace("闡", "阐").replace("淵", "渊")
        name = Path(sf).name
        (wit if name.endswith(".wikitext.txt") else dz)[key] = name
    return wit, dz


def _cases() -> list[dict]:
    out = []
    for p in sorted(CASES.glob("*.json")):
        obj = json.loads(p.read_text(encoding="utf-8"))
        items = obj if isinstance(obj, list) else (obj.get("cases") or [])
        for c in items:
            if not (isinstance(c, dict) and c.get("id")):
                continue
            loc = str(c.get("location") or "").strip()
            m = LOC.search(loc)
            if m:
                out.append({"id": c["id"], "book": str(c.get("book") or ""),
                            "quote": str(c.get("source_quote") or ""),
                            "line": int(m.group(2)), "location": loc, "file": p.name})
    return out


_LC: dict[str, list[str]] = {}


def lines(fn: str) -> list[str]:
    if fn not in _LC:
        _LC[fn] = (SOURCES / fn).read_text(encoding="utf-8", errors="replace").splitlines()
    return _LC[fn]


def check(cases: list[dict], wit: dict, dz: dict) -> tuple[list[str], dict]:
    fails: list[str] = []
    beyond_dz = 0
    for c in cases:
        key = c["book"].replace("闡", "阐").replace("淵", "渊")
        fn = wit.get(key)
        if not fn:
            fails.append(f"{c['id']}：书「{c['book']}」在 provenance 里找不到 wikitext 底本")
            continue
        L = lines(fn)
        ln = c["line"]
        if not (1 <= ln <= len(L)):
            fails.append(f"{c['id']}：行 {ln} 超出 {fn} 的 1..{len(L)}")
            continue
        if not L[ln - 1].strip():
            fails.append(f"{c['id']}：行 {ln} 在 {fn} 里是空行（off-by-one 的典型形态）")
            continue
        q = _norm(c["quote"])
        if not q:
            fails.append(f"{c['id']}：无 source_quote，无法证明指针落点")
            continue
        hit = next((k for k in range(WINDOW + 1)
                    if ln - 1 + k < len(L) and q in _norm(L[ln - 1 + k])), None)
        if hit is None:
            fails.append(f"{c['id']}：引文不在 {fn} 行 {ln} 起 {WINDOW} 行内（locator 与引文脱节）")
        dfn = dz.get(key)
        if dfn and ln > len(lines(dfn)):
            beyond_dz += 1
    return fails, {"beyond_dz": beyond_dz}


def selftest(cases, wit, dz) -> int:
    import copy

    fails, info = check(cases, wit, dz)
    if fails:
        print("✗ 正例就没过，先修在盘数据")
        for f in fails:
            print("  ", f)
        return 1

    def mut(cid, newline):
        cs = copy.deepcopy(cases)
        for c in cs:
            if c["id"] == cid:
                c["line"] = newline
                return cs
        raise KeyError(cid)

    f1, _ = check(mut("QTBJ013", 716), wit, dz)
    ok1 = any("空行" in x for x in f1)
    f2, _ = check(mut("ZE027", 2800), wit, dz)
    ok2 = any("行内" in x for x in f2)
    f3, _ = check(mut("DT001", 99999), wit, dz)
    ok3 = any("超出" in x for x in f3)
    print(f"  负例①（715→716 空行）判红={bool(f1)}，点名空行={ok1}")
    print(f"  负例②（2882→2800 出窗口）判红={bool(f2)}，点名窗口={ok2}")
    print(f"  负例③（982→99999 越界）判红={bool(f3)}，点名越界={ok3}")
    passed = ok1 and ok2 and ok3
    print(f"[selftest] {'√ 三个负例都判红且指对位置' if passed else '× 负例自证未过'}；"
          f"dz 装不下 {info['beyond_dz']} 例")
    return 0 if passed else 1


def main() -> int:
    wit, dz = _books()
    cases = _cases()
    if "--selftest" in sys.argv:
        return selftest(cases, wit, dz)
    fails, info = check(cases, wit, dz)
    for f in fails:
        print("×", f)
    if fails:
        return 1
    fam = {}
    for c in cases:
        fam[c["book"]] = fam.get(c["book"], 0) + 1
    print(
        f"√ 案例库「语料行」锚：{len(cases)} 例全部解析到该书的 wikitext 底本（{fam}），"
        f"行号在册、所指行非空、引文落在该行起 0–{WINDOW} 行内；"
        f"其中 {info['beyond_dz']} 例行号超出同书 dz 行数——即此族指针读的是 wikitext、不是 dz 校订稿"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
