# -*- utf-8 -*-
"""CHANGELOG 滑窗与历史索引：滚出那一批不能凭空消失（第六百六十九批）。

口径：`bazi/docs/CHANGELOG.md` 是**十五批滑窗**（新批插到顶部，最末一批滚出到
`CHANGELOG-HISTORY-INDEX.md` 的一行式索引）。滚出由 `scratch/_chlog_append.py` 做，
而这个脚本**每次只报它自己看到的条目数**——漏写一步不会有人喊，历史就断一截。

本门只判两边**能机械对上**的部分：
  1. 滑窗恰 15 条、批号连续递减 1、无重复，每条为 `## YYYY-MM-DD · 第N批…` 且正文非空；
  2. 两文件批号**不相交**（滚出不得留双份）；
  3. 滑窗紧邻：主文件最小批号 − 1 == 索引里的最大批号（漏滚一步即红）；
  4. 索引批号重复集恰为已登记例外 `{614, 615}`（现状各两条、内容不同——历史错记，本批只登记）；
  5. 索引是「一行式」：除 `## ` 条目、`#` 标题、`>` 引注与空行外无其它非空行。
索引本身**不求连续**：早期批次多留在 git 历史与已清理的全量归档，本文件从不完整
（300–653 缺 118 个号是既成事实），所以本门不判连续、只判「近窗紧邻」。

负例自证（--selftest，只改内存）：① 篡改滑窗某条批号 → 点名连续性；② 删滑窗末条 → 点名条数／紧邻；
③ 往索引塞一条与滑窗同号的条目 → 点名两文件相交。
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

if sys.stdout.encoding and sys.stdout.encoding.lower() not in ("utf-8", "utf8"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parents[2]
CHANGELOG = ROOT / "bazi" / "docs" / "CHANGELOG.md"
INDEX = ROOT / "bazi" / "docs" / "CHANGELOG-HISTORY-INDEX.md"

WINDOW = 15
KNOWN_DUPLICATE_BATCHES = {614, 615}

DIGITS = {"零": 0, "〇": 0, "一": 1, "二": 2, "两": 2, "三": 3, "四": 4, "五": 5, "六": 6, "七": 7, "八": 8, "九": 9}
BATCH = re.compile(r"第([零〇一二两三四五六七八九十百]+)批")
HEAD = re.compile(r"^## (\d{4}-\d{2}-\d{2}) · 第[零〇一二两三四五六七八九十百]+批")


def cn2int(s: str) -> int:
    total = 0
    cur = 0
    for ch in s:
        if ch in DIGITS:
            cur = DIGITS[ch]
        elif ch == "十":
            total += (cur or 1) * 10
            cur = 0
        elif ch == "百":
            total += (cur or 1) * 100
            cur = 0
    return total + cur


def int2cn(n: int) -> str:
    """整数转中文批号写法（本门只需 3 位数以内，够用到第 999 批）。"""
    digits = "零一二三四五六七八九"
    out = ""
    h, rest = divmod(n, 100)
    t_, u = divmod(rest, 10)
    if h:
        out += digits[h] + "百"
        if not (t_ or u):
            return out
        if not t_:
            out += "零"
    if t_:
        out += ("" if t_ == 1 and not h else digits[t_]) + "十"
    if u:
        out += digits[u]
    return out


def entries(text: str) -> list[tuple[int, str]]:
    """返回 [(批号, 该条全部行)]，按文件出现顺序。"""
    out = []
    cur = None
    for line in text.splitlines():
        if line.startswith("## "):
            m = BATCH.search(line)
            cur = [cn2int(m.group(1)) if m else None, [line]]
            out.append(cur)
        elif cur is not None:
            cur[1].append(line)
    return [(n, "\n".join(ls)) for n, ls in out if n is not None]


def check(ch_text: str, ix_text: str) -> tuple[list[str], dict]:
    fails = []
    ch = entries(ch_text)
    ix = entries(ix_text)
    info = {"window": len(ch), "index": len(ix), "index_rows": sum(1 for l in ix_text.splitlines() if l.startswith("## "))}
    if len(ch) != WINDOW:
        fails.append(f"滑窗口径应为 {WINDOW} 条，实为 {len(ch)} 条")
    if len(ix) < 100:
        fails.append(f"索引只认到 {len(ix)} 条批号条目——0 结果 ≠ 通过")
    ch_nums = [n for n, _ in ch]
    for i, (n, body) in enumerate(ch):
        if not HEAD.match(body.splitlines()[0]):
            fails.append(f"滑窗第 {i + 1} 条不是 `## YYYY-MM-DD · 第N批…` 形式：{body.splitlines()[0][:40]}")
        if len(body.splitlines()) < 3 or sum(1 for l in body.splitlines()[1:] if l.strip()) < 1:
            fails.append(f"滑窗第 {i + 1} 条（第{n}批）正文为空")
    for a, b in zip(ch_nums, ch_nums[1:]):
        if a - b != 1:
            fails.append(f"滑窗批号不连续：第{a}批 后是第{b}批（应差 1）")
    if len(set(ch_nums)) != len(ch_nums):
        fails.append(f"滑窗批号重复：{sorted(n for n in set(ch_nums) if ch_nums.count(n) > 1)}")
    ix_nums = [n for n, _ in ix]
    both = sorted(set(ch_nums) & set(ix_nums))
    if both:
        fails.append(f"两文件批号相交（滚出后仍留在滑窗）：{both}")
    ix_dups = sorted(n for n in set(ix_nums) if ix_nums.count(n) > 1)
    if set(ix_dups) != KNOWN_DUPLICATE_BATCHES:
        fails.append(f"索引重复批号集合变了：{ix_dups}（登记例外 {sorted(KNOWN_DUPLICATE_BATCHES)}）；"
                     f"新增重复＝又有一批被登记两次")
    for n in ix_dups:
        bodies = {b for m, b in ix if m == n}
        if len(bodies) < 2:
            fails.append(f"索引第{n}批重复但内容不完全相异——同一行被复制了两遍")
    if ch_nums and ix_nums and min(ch_nums) - 1 != max(ix_nums):
        fails.append(f"滑窗与索引不紧邻：滑窗最小第{min(ch_nums)}批，索引最大第{max(ix_nums)}批"
                     f"（应差 1，否则中间有一批既不在滑窗也不在索引）")
    stray = [l for l in ix_text.splitlines()
             if l.strip() and not l.startswith(("## ", "# ", ">"))]
    if stray:
        fails.append(f"索引不是一行式：{len(stray)} 行非条目文本，首行 {stray[0][:40]}")
    if info["index_rows"] != len(ix) + 3:
        fails.append(f"索引 `## ` 行数 {info['index_rows']} ≠ 批号条目 {len(ix)} ＋ 3 条无号历史条目——"
                     f"条目形态变了，请核对历史索引的无号条目")
    return fails, info


def selftest(ch_text: str, ix_text: str) -> int:
    fails, info = check(ch_text, ix_text)
    if fails:
        print("✗ 正例未过，先修文档")
        for f in fails:
            print("  ", f)
        return 1
    ch_lines = ch_text.splitlines()
    i1 = next(i for i, l in enumerate(ch_lines) if l.startswith("## "))
    bad1 = list(ch_lines)
    m = BATCH.search(bad1[i1])
    bad1[i1] = bad1[i1].replace(m.group(0), "第" + int2cn(cn2int(m.group(1)) + 2) + "批")
    f1, _ = check("\n".join(bad1), ix_text)
    ok1 = any("不连续" in x for x in f1)
    # 末尾还可能有无批号的历史小节，负例必须删到实际窗口里的末批。
    i2 = max(i for i, line in enumerate(ch_lines) if HEAD.match(line))
    f2, _ = check("\n".join(ch_lines[:i2]), ix_text)
    ok2 = any("应为 15 条" in x for x in f2) and any("不紧邻" in x for x in f2)
    f3, _ = check(ch_text, ix_text + "\n" + ch_lines[i1] + "\n")
    ok3 = any("相交" in x for x in f3)
    print(f"  负例①（改滑窗首条批号）判红={bool(f1)}，点名不连续={ok1}")
    print(f"  负例②（删滑窗末条）判红={bool(f2)}，点名条数/紧邻={ok2}")
    print(f"  负例③（索引塞入同号条目）判红={bool(f3)}，点名相交={ok3}")
    ok = ok1 and ok2 and ok3
    print(f"[selftest] {'√ 三个负例都判红：' if ok else '× 负例自证未过：'}"
          f"滑窗 {info['window']} 条｜索引 {info['index']} 条")
    return 0 if ok else 1


def main() -> int:
    if not CHANGELOG.exists() or not INDEX.exists():
        print("× 找不到 CHANGELOG.md 或 CHANGELOG-HISTORY-INDEX.md")
        return 1
    ch_text = CHANGELOG.read_text(encoding="utf-8")
    ix_text = INDEX.read_text(encoding="utf-8")
    if "--selftest" in sys.argv:
        return selftest(ch_text, ix_text)
    fails, info = check(ch_text, ix_text)
    for f in fails:
        print("×", f)
    if fails:
        return 1
    ch = entries(ch_text)
    print(f"√ 滑窗 {info['window']} 条连续（第{ch[0][0]}批 → 第{ch[-1][0]}批）｜索引 {info['index']} 条批号"
          f"（最大第{max(n for n, _ in entries(ix_text))}批）｜紧邻差 1｜无相交｜重复仅登记例外 "
          f"{sorted(KNOWN_DUPLICATE_BATCHES)}｜索引一行式")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
