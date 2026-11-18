# -*- utf-8 -*-
"""references 文档的「首屏自证」：要么说清用途、要么标出真源（第六百七十五批）。

`bazi/references/` 有上百份文档。读者打开一份时，前十二行决定他能不能判断「这跟我现在的问题有关吗」。
本仓形成过两种体例，都合格：

  - **说明用途**：开头写「这篇解决什么／这篇的定位／本文…」；
  - **标出真源**：开头写「真源：…／真值源：…／书源：…／机器断言：…」——读者据此能反查判据。

本门判四条：
  1. 每份文档首屏（前 12 行）**至少命中上述标记之一**；
  2. 首行必须是 H1（`# ` 开头）——否则索引里点进来第一眼是断的；
  3. 首屏不得以表格行（`|`）起手——一上来就是表、没有导语，等于让人自己猜表头语义；
  4. 计数非零（文档 ≥ 50）。

实测（675 批）：107 份里只有 `api_spec.md` 落在两体例之外（它开头是一句散文，意思对但没有标记），
同批补了三行「这篇解决什么＋机器判据＋无命运断言」——**只把已有内容写成体例，不加新论断**。

判据关键字表刻意含「真值源」「书源」两个变体：初版只认「真源」，把 `bazi_summary_projection_registry.md`
（写「真值源」）与 `bazi_ziping_zhenquan.md`（写「书源」）误判成缺定位——**先怀疑词表，再怀疑文档**。

负例自证（--selftest，只改内存）：① 抹掉某文档首屏全部标记 → 点名缺定位；② 把某文档首行降成 H2 → 点名非 H1；
③ 让某文档首屏以表格起手 → 点名起手为表。
"""
from __future__ import annotations

import sys
from pathlib import Path

if sys.stdout.encoding and sys.stdout.encoding.lower() not in ("utf-8", "utf8"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parents[2]
REFS = ROOT / "bazi" / "references"
HEAD_LINES = 12
MARKERS = ("真源", "真值源", "书源", "定位", "解决什么", "这篇", "本文", "用途", "目的",
           "为什么", "机器断言", "机器判据", "判据")


def scan() -> dict[str, str]:
    return {p.name: p.read_text(encoding="utf-8") for p in sorted(REFS.glob("*.md"))}


def check(texts: dict[str, str]) -> tuple[list[str], dict]:
    fails = []
    info = {"docs": len(texts), "marked": 0}
    if len(texts) < 50:
        fails.append(f"只读到 {len(texts)} 份 references 文档——0 结果 ≠ 通过")
    for name, text in sorted(texts.items()):
        lines = text.splitlines()
        head = "\n".join(lines[:HEAD_LINES])
        if any(k in head for k in MARKERS):
            info["marked"] += 1
        else:
            fails.append(f"{name}：首屏（前 {HEAD_LINES} 行）既没说「这篇解决什么」也没标真源／判据")
        if lines and not lines[0].startswith("# "):
            fails.append(f"{name}：首行不是一级标题（{lines[0][:40] if lines else '空文件'}）")
        first_body = next((l for l in lines[1:] if l.strip()), "")
        if first_body.lstrip().startswith("|"):
            fails.append(f"{name}：首屏以表格起手（没有导语，读者只能自己猜表头语义）")
    return fails, info


def selftest(texts: dict[str, str]) -> int:
    import copy

    fails, info = check(texts)
    if fails:
        print("✗ 正例未过：")
        for f in fails:
            print("  ", f)
        return 1
    victim = sorted(texts)[0]
    t1 = copy.deepcopy(texts)
    lines = t1[victim].splitlines()
    t1[victim] = "\n".join([lines[0], "", "正文第一段，不带任何体例标记。", ""])
    f1, _ = check(t1)
    ok1 = any(victim in x and "首屏" in x for x in f1)
    t2 = copy.deepcopy(texts)
    t2[victim] = "\n".join(["## " + t2[victim].splitlines()[0][2:]] + t2[victim].splitlines()[1:])
    f2, _ = check(t2)
    ok2 = any(victim in x and "一级标题" in x for x in f2)
    t3 = copy.deepcopy(texts)
    lines3 = t3[victim].splitlines()
    t3[victim] = "\n".join([lines3[0], "", "| 列A | 列B |", "|---|---|", "| 1 | 2 |"])
    f3, _ = check(t3)
    ok3 = any(victim in x and "表格起手" in x for x in f3)
    print(f"  正例：文档 {info['docs']} 份、首屏有标记 {info['marked']} 份")
    print(f"  负例①（抹掉 `{victim}` 首屏标记）判红={bool(f1)}，点名缺定位={ok1}")
    print(f"  负例②（`{victim}` 首行降成 H2）判红={bool(f2)}，点名非一级标题={ok2}")
    print(f"  负例③（`{victim}` 首屏表格起手）判红={bool(f3)}，点名表格起手={ok3}")
    ok = ok1 and ok2 and ok3
    print(f"[selftest] {'√ 三个负例都判红' if ok else '× 负例自证未过'}")
    return 0 if ok else 1


def main() -> int:
    texts = scan()
    if "--selftest" in sys.argv:
        return selftest(texts)
    fails, info = check(texts)
    for f in fails:
        print("×", f)
    if fails:
        return 1
    print(f"√ references 首屏自证：{info['docs']} 份文档全部「有定位或标真源」、首行均为 H1、无表格起手")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
