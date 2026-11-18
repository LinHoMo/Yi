# -*- utf-8 -*-
"""「通神论·NN、篇名 / 六亲论·N、篇名 / 下篇·篇名」这类章节锚，须与底本标题结构三向一致（第六百六十三批）。

背景：662 之后余下 50 例真自由形态，其中 **41 例**属《滴天髓阐微》——`ZC001–015` 写「下篇·从象／假从」，
`ZE001–026` 写「通神论·十七、衰旺」这种「篇名 ＋ 中文序号 ＋ 章名」。此前没有门看过它们。

判据：
  1. **章标题结构自洽**：底本 wikitext 只有两篇（`==通神论==`、`==六亲论==`），下设 `===N、名===` 共 63 章；
     每一章的**中文序号必须等于它在篇内的序位**（63/63）——序号自说自话即红；
  2. **锚 ↔ 章**：`location` 里的章名必须是底本里真实存在的章标题；带序号的还须与篇内序位一致；
  3. **锚 ↔ 引文**：引文在底本里的**每一处**命中都必须落在该章的行区间内（章节区间＝本章标题行至下一章标题行）。
  `下篇·X` 是另一版本的容器名（底本无「下篇」小节），X 必须是六亲论里的章名——这一口径在 663 文档里写明。

负例自证（--selftest，只改内存）：① `ZE001` 序号 十七→十八 → 序号≠序位；② `ZE022` 章名改成不存在的
「无此章节名」 → 章名不存在；③ `ZC003` 从象→化象 → 章存在但引文不在该章区间。
（②③ 各验一条分支：带序号时改章名会先撞序位那条，所以「章区间」分支用不带序号的 `下篇` 例来验。）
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
WI = DISC / "data" / "sources" / "di-tian-sui-chan-wei.wikitext.txt"
CASES = DISC / "data" / "cases"

CN = "零一二三四五六七八九十"
TOP = re.compile(r"^==([^=]+)==$")
SUB = re.compile(r"^===([" + CN + r"]+)、([^=]+)===$")
LOC_CHAPTER = re.compile(r"(通神论|六亲论)·([" + CN + r"]+)、(.*)")
LOC_DOWN = re.compile(r"下篇·(.*)")
DROP = set("""'{}|[]*_　 ・，。、；：！？「」『』（）()《》—…．\n\r\t""")

# 登记口径：底本无「下篇」小节，`下篇` 是另一版本的容器名，只作前缀不参与判章
DOWN_PREFIX_NOTE = "底本无「下篇」小节：`下篇·X` 的 X 按六亲论章名核"


def _norm(s: str) -> str:
    return "".join(ch for ch in s if ch not in DROP)


def _cn2i(s: str) -> int:
    if s == "十":
        return 10
    if s.startswith("十"):
        return 10 + CN.index(s[1])
    if len(s) == 3 and s[1] == "十":
        return CN.index(s[0]) * 10 + CN.index(s[2])
    if s.endswith("十"):
        return CN.index(s[0]) * 10
    return CN.index(s)


def _load():
    lines = WI.read_text(encoding="utf-8", errors="replace").splitlines()
    tops, subs = [], []
    for i, line in enumerate(lines):
        s = line.strip()
        m = TOP.match(s)
        if m:
            tops.append((i + 1, m.group(1)))
            continue
        m = SUB.match(s)
        if m:
            subs.append((i + 1, m.group(1), m.group(2)))
    chapters = []  # (top, num, name, start, end, pos)
    for idx, (ln, num, name) in enumerate(subs):
        end = subs[idx + 1][0] if idx + 1 < len(subs) else len(lines) + 1
        top = [t for t in tops if t[0] <= ln][-1]
        pos = sum(1 for s in subs if top[0] < s[0] <= ln)
        chapters.append({"top": top[1], "num": num, "name": name,
                         "start": ln, "end": end, "pos": pos, "n": _cn2i(num)})
    cases = []
    for p in sorted(CASES.glob("*.json")):
        obj = json.loads(p.read_text(encoding="utf-8"))
        items = obj if isinstance(obj, list) else (obj.get("cases") or [])
        for c in items:
            if not (isinstance(c, dict) and c.get("id")):
                continue
            if str(c.get("book") or "") != "滴天髓阐微":
                continue
            loc = str(c.get("location") or "").strip()
            mc, md = LOC_CHAPTER.fullmatch(loc), LOC_DOWN.fullmatch(loc)
            if not (mc or md):
                continue
            cases.append({
                "id": c["id"],
                "loc": loc,
                "top": mc.group(1) if mc else None,
                "num": mc.group(2) if mc else None,
                "name": mc.group(3).strip() if mc else md.group(1).strip(),
                "quote": str(c.get("source_quote") or ""),
                "file": p.name,
            })
    return lines, tops, chapters, cases


def check(lines, tops, chapters, cases) -> tuple[list[str], dict]:
    fails = []
    info = {"total": len(cases), "with_num": 0, "chapters": len(chapters)}
    if len(tops) != 2:
        fails.append(f"篇标题应为 2 个（通神论/六亲论），实得 {len(tops)}——0 结果 ≠ 通过")
    if len(chapters) != 63:
        fails.append(f"章标题应为 63 个（通神论 34 ＋ 六亲论 29），实得 {len(chapters)}")
    for ch in chapters:
        if ch["n"] != ch["pos"]:
            fails.append(f"章节序号自说自话：{ch['top']}·{ch['num']}、{ch['name']} 是篇内第 {ch['pos']} 章")
    for c in cases:
        q = _norm(c["quote"])
        if not q:
            fails.append(f"{c['id']}：无 source_quote，章节锚无从回验")
            continue
        pool = [ch for ch in chapters if ch["name"] == c["name"]]
        if c["top"]:
            pool = [ch for ch in pool if ch["top"] == c["top"]]
        if not pool:
            fails.append(f"{c['id']}：锚里的章名「{c['name']}」在底本里没有这个章标题")
            continue
        ch = pool[0]
        if c["num"]:
            info["with_num"] += 1
            if ch["n"] != _cn2i(c["num"]):
                fails.append(f"{c['id']}：锚写「{c['top']}·{c['num']}」，底本里「{ch['name']}」是第 {ch['pos']} 章")
                continue
        hits = [i + 1 for i, line in enumerate(lines) if q in _norm(line)]
        if not hits:
            fails.append(f"{c['id']}：引文在 {WI.name} 里找不到")
            continue
        off = [h for h in hits if not (ch["start"] <= h < ch["end"])]
        if off:
            fails.append(f"{c['id']}：引文有 {len(off)} 处在「{ch['name']}」章区间外（行 {off[0]}）")
    return fails, info


def selftest(lines, tops, chapters, cases) -> int:
    fails, info = check(lines, tops, chapters, cases)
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

    f1, _ = check(lines, tops, chapters, mut("ZE001", num="十八"))
    ok1 = any("是第" in x and "章" in x for x in f1)
    f2, _ = check(lines, tops, chapters, mut("ZE022", name="无此章节名"))
    ok2 = any("没有这个章标题" in x for x in f2)
    f3, _ = check(lines, tops, chapters, mut("ZC003", name="化象"))
    ok3 = any("章区间外" in x for x in f3)
    print(f"  负例①（ZE001 序号 十七→十八）判红={bool(f1)}，点名序位={ok1}")
    print(f"  负例②（ZE022 女命章→无此章节名）判红={bool(f2)}，点名章名存在={ok2}")
    print(f"  负例③（ZC003 从象→化象）判红={bool(f3)}，点名章区间={ok3}")
    ok = ok1 and ok2 and ok3
    print(f"[selftest] {'√ 三个负例都判红且指对位置：' if ok else '× 负例自证未过：'}"
          f"{info['total']} 例（带序号 {info['with_num']}）／{info['chapters']} 章")
    return 0 if ok else 1


def main() -> int:
    lines, tops, chapters, cases = _load()
    if "--selftest" in sys.argv:
        return selftest(lines, tops, chapters, cases)
    fails, info = check(lines, tops, chapters, cases)
    for f in fails:
        print("×", f)
    if fails:
        return 1
    print(
        f"√ 滴天髓章节锚：{info['total']} 例（下篇·从象/假从 ＋ 通神论·NN、名）章名全部命中底本标题、"
        f"引文全在章区间内；带序号 {info['with_num']} 例与篇内序位一致；"
        f"{info['chapters']} 章序号自洽；{DOWN_PREFIX_NOTE}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
