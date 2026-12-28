# -*- utf-8 -*-
"""CHANGELOG 滑窗与历史索引（六爻侧，第七百五十三批对齐八字制式）。

口径：`liuyao/docs/CHANGELOG.md` 是**十五批滑窗**，更早条目滚到
`CHANGELOG-HISTORY-INDEX.md` 的一行式索引（`- 日期 第N批（标题）`）。
滚出是手工/脚本动作，漏一步不会有别的门喊，所以本门只判两边**能机械对上**的部分：

  1. 滑窗恰 15 条、批号严格递减、无重复，每条为 `## YYYY-MM-DD 第N批…` 且正文非空；
  2. 滑窗内只允许登记的缺号 `{896}`（该号在任何版本 CHANGELOG 与任何提交信息里都不存在，
     是编号跳号，不是滚丢——本批核实后登记，不做修饰）；
  3. 两文件批号**不相交**（滚出不得留双份）；
  4. 紧邻：滑窗最小批号 − 1 == 索引里的最大批号（漏滚一步即红）；
  5. 索引是「一行式」：除 `- ` 条目、`#` 标题、`>` 引注与空行外无其它非空行，
     且 `- ` 行数 == 索引条目数；
  6. 索引重复批号集合恰为已登记例外 `{820}`（同一批被登记两次，内容不同）。

索引本身**不求连续**：本文件最早只到第五百六十一批，再早的不在此处，只在 git 历史里。

负例自证（--selftest，只改内存）：① 篡改滑窗首条批号 → 点名非递减／紧邻；
② 删滑窗末条 → 点名条数与紧邻；③ 往索引塞一条与滑窗同号的条目 → 点名相交。
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

if sys.stdout.encoding and sys.stdout.encoding.lower() not in ("utf-8", "utf8"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parents[2]
CHANGELOG = ROOT / "liuyao" / "docs" / "CHANGELOG.md"
INDEX = ROOT / "liuyao" / "docs" / "CHANGELOG-HISTORY-INDEX.md"

WINDOW = 15
KNOWN_GAPS = {896}
KNOWN_DUPLICATE_BATCHES = {820}

DIGITS = {"零": 0, "〇": 0, "一": 1, "二": 2, "两": 2, "三": 3,
          "四": 4, "五": 5, "六": 6, "七": 7, "八": 8, "九": 9}
BATCH = re.compile(r"第([零〇一二两三四五六七八九十百千]+)批")
HEAD = re.compile(r"^## (\d{4}-\d{2}-\d{2}) 第[零〇一二两三四五六七八九十百千]+批（.+）$")
ROW = re.compile(r"^- (\d{4}-\d{2}-\d{2}) 第([零〇一二两三四五六七八九十百千]+)批")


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
        elif ch == "千":
            total += (cur or 1) * 1000
            cur = 0
    return total + cur


def int2cn(n: int) -> str:
    """整数转中文批号，包含跨入千位的跳号负例。"""
    digits = "零一二三四五六七八九"
    out = ""
    thousands, rest = divmod(n, 1000)
    if thousands:
        out = digits[thousands] + "千"
        if 0 < rest < 100:
            out += "零"
    h, rest = divmod(rest, 100)
    t_, u = divmod(rest, 10)
    if h:
        out += digits[h] + "百"
        if not (t_ or u):
            return out
        if not t_:
            out += "零"
    if t_:
        out += ("" if t_ == 1 and not out else digits[t_]) + "十"
    if u:
        out += digits[u]
    return out


def entries(text: str) -> list[tuple[int, str]]:
    out, cur = [], None
    for line in text.splitlines():
        if line.startswith("## "):
            m = BATCH.search(line)
            cur = [cn2int(m.group(1)) if m else None, [line]]
            out.append(cur)
        elif cur is not None:
            cur[1].append(line)
    return [(n, "\n".join(ls)) for n, ls in out if n is not None]


def index_rows(text: str) -> list[tuple[int, str]]:
    out = []
    for line in text.splitlines():
        m = ROW.match(line)
        if m:
            out.append((cn2int(m.group(2)), line))
    return out


def check(ch_text: str, ix_text: str) -> tuple[list[str], dict]:
    fails = []
    ch = entries(ch_text)
    ix = index_rows(ix_text)
    info = {"window": len(ch), "index": len(ix),
            "index_rows": sum(1 for l in ix_text.splitlines() if l.startswith("- "))}
    if len(ch) != WINDOW:
        fails.append(f"滑窗口径应为 {WINDOW} 条，实为 {len(ch)} 条")
    if len(ix) < 100:
        fails.append(f"索引只认到 {len(ix)} 条——0 结果 ≠ 通过")
    ch_nums = [n for n, _ in ch]
    for i, (n, body) in enumerate(ch):
        if not HEAD.match(body.splitlines()[0]):
            fails.append(f"滑窗第 {i + 1} 条不是 `## YYYY-MM-DD 第N批（标题）` 形式：{body.splitlines()[0][:50]}")
        if sum(1 for l in body.splitlines()[1:] if l.strip()) < 1:
            fails.append(f"滑窗第 {i + 1} 条（第{n}批）正文为空")
    for a, b in zip(ch_nums, ch_nums[1:]):
        if a - b != 1 and (a - b) != 2:
            fails.append(f"滑窗批号跳跃过大：第{a}批 后是第{b}批（应差 1）")
        elif a - b == 2 and (b + 1) not in KNOWN_GAPS:
            fails.append(f"滑窗中间缺第{b + 1}批，但该号未登记为跳号")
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
    if ch_nums and ix_nums:
        gap_at_boundary = (min(ch_nums) - 1) in KNOWN_GAPS and (min(ch_nums) - 2) == max(ix_nums)
        if not (min(ch_nums) - 1 == max(ix_nums)) and not gap_at_boundary:
            fails.append(f"滑窗与索引不紧邻：滑窗最小第{min(ch_nums)}批，索引最大第{max(ix_nums)}批"
                         f"（应差 1，或差 2 且中间那一号已在 KNOWN_GAPS 登记）")
    stray = [l for l in ix_text.splitlines()
             if l.strip() and not l.startswith(("- ", "# ", ">"))]
    if stray:
        fails.append(f"索引不是一行式：{len(stray)} 行非条目文本，首行 {stray[0][:40]}")
    if info["index_rows"] != len(ix):
        fails.append(f"索引 `- ` 行数 {info['index_rows']} ≠ 批号条目 {len(ix)}——有几行不成条目")
    return fails, info


def selftest(ch_text: str, ix_text: str) -> int:
    fails, info = check(ch_text, ix_text)
    if fails:
        print("✗ 正例未过，先修文档")
        for f in fails:
            print("  ", f)
        return 1
    ch_lines = ch_text.splitlines()
    headers = [i for i, line in enumerate(ch_lines) if line.startswith("## ") and BATCH.search(line)]
    i1, i2 = headers[0], headers[-1]
    bad1 = list(ch_lines)
    m = BATCH.search(bad1[i1])
    bad1[i1] = bad1[i1].replace(m.group(0), "第" + int2cn(cn2int(m.group(1)) + 3) + "批")
    f1, _ = check("\n".join(bad1), ix_text)
    ok1 = any("跳跃" in x or "未登记" in x for x in f1)
    f2, _ = check("\n".join(ch_lines[:i2]), ix_text)
    ok2 = any("应为 15 条" in x for x in f2) and any("不紧邻" in x for x in f2)
    f3, _ = check(ch_text, ix_text + "\n" + "- " + ch_lines[i1][3:].strip() + "\n")
    ok3 = any("相交" in x for x in f3)
    print(f"  负例①（改滑窗首条批号）判红={bool(f1)}，点名跳跃/未登记={ok1}")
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
    print(f"√ 滑窗 {info['window']} 条递减（第{ch[0][0]}批 → 第{ch[-1][0]}批，缺号仅 {sorted(KNOWN_GAPS)}）"
          f"｜索引 {info['index']} 条（最大第{max(n for n, _ in index_rows(ix_text))}批）"
          f"｜紧邻差 1｜无相交｜重复仅登记例外 {sorted(KNOWN_DUPLICATE_BATCHES)}｜索引一行式")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
