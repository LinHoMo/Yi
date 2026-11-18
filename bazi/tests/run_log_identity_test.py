# -*- utf-8 -*-
"""运行日志自己说是哪一次运行（第七百一十三批）。

707 批给 `check.py` 装了 `_Tee`（stdout 旁路落 `scratch/_check_run.log`），708 批让崩栈不跨次，
709 批让崩栈自己说断在哪。剩下一件事没人管：**日志本身是哪一次跑的？**

706 批的老病是"崩了以后前面所有小节一起丢"，707 的对策是落盘。但如果日志只写到固定路径、
且不带任何运行标识，那么三种情形读的人分不出：

- 本次运行半途被杀 → 留下一份**看着像成功**的半截日志；
- 两次运行并发（711 批已证互踩）→ 后起的把先起的**截断**，读到的尾部是别人的；
- 日志文件被人手工动过。

713 批在 `_Tee.__init__` 里补一行运行头：`# run pid=<pid> start=<时间戳带时区>`，只写进文件、
**不打进控制台**（对门禁行为零影响）。判据：

  ① `_Tee` 必须以 `"w"` 打开（覆盖，不追加——追加会让体积无界增长且新旧混排）；
  ② 盘上日志首行必须是运行头（正则 + 时间戳带时区）；
  ③ 运行头在整份日志里只出现 **1 次**（2 次以上＝有人追加／两跑混在一起）；
  ④ 体积上限（`MAX_KB`）——追加退化一到期就超；
  ⑤ 崩栈文件（存在时）首行必须是 `# crash pid=<pid> start=…`（714 批补）；
  ⑥ 崩栈的 pid 必须与日志的运行头 pid **一致**——两件东西必须来自同一次运行。

【跨科只读】只读源码与日志，不执行、不写六爻目录。
负例自证（`--selftest`，只改内存）：① 没运行头；② 追加式（`"a"`）打开；③ 两枚运行头；
④ 体积超限。
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

if sys.stdout.encoding and sys.stdout.encoding.lower() not in ("utf-8", "utf8"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "bazi" / "dev_tools" / "check.py"
LOG = ROOT / "bazi" / "scratch" / "_check_run.log"
HEAD = re.compile(r"^# run pid=(\d+) start=(\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}[+-]\d{4}) log=_check_run\.log$")
CHEAD = re.compile(r"^# crash pid=(\d+) start=(\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}[+-]\d{4})$")
CRASH = ROOT / "bazi" / "scratch" / "_check_crash.txt"
MAX_KB = 200


def checks(src: str, log_text: str | None, size: int) -> list[str]:
    fails = []
    if not re.search(r'open\(path,\s*"w"', src):
        fails.append('`_Tee` 不是以 `"w"` 打开日志——追加会让体积无界、新旧混排')
    if log_text is None:
        return fails
    lines = log_text.splitlines()
    if not lines or not HEAD.match(lines[0].strip()):
        fails.append(f"日志首行不是运行头（实际：{lines[0][:60] if lines else '（空）'}）")
    heads = sum(1 for ln in lines[:50] if "# run pid=" in ln)
    heads += sum(1 for ln in lines[50:] if ln.startswith("# run pid="))
    if heads != 1:
        fails.append(f"运行头出现 {heads} 次——日志被追加过或两跑混在一份里")
    if size > MAX_KB * 1024:
        fails.append(f"日志 {size} 字节 超过上限 {MAX_KB}KB——追加式写入退化了")
    return fails


def crash_checks(crash_text: str | None, log_text: str | None) -> list[str]:
    """714 批：崩栈也要带身份，且必须与日志同源。"""
    if crash_text is None:
        return []
    fails = []
    lines = crash_text.splitlines()
    m = CHEAD.match(lines[0].strip()) if lines else None
    if not lines or not m:
        fails.append(f"崩栈首行不是 `# crash pid=…` 头（实际：{lines[0][:60] if lines else '（空）'}）")
        return fails
    if not re.search(r"# crash pid=", src_hook()):
        fails.append("`_crash_dump` 源码里没有崩栈身份行——盘上有头而代码不写，头就是手工加的")
    log_head = HEAD.match(log_text.splitlines()[0].strip()) if log_text else None
    if log_head and log_head.group(1) != m.group(1):
        fails.append(f"崩栈 pid={m.group(1)} 与日志 pid={log_head.group(1)} 不是同一次运行——"
                     f"两份记录必须同源")
    return fails


_SRC_CACHE: dict[str, str] = {}


def src_hook() -> str:
    if "s" not in _SRC_CACHE:
        _SRC_CACHE["s"] = SRC.read_text(encoding="utf-8", errors="replace")
    return _SRC_CACHE["s"]


def load_crash() -> str | None:
    return CRASH.read_text(encoding="utf-8", errors="replace") if CRASH.is_file() else None


def main() -> int:
    src = SRC.read_text(encoding="utf-8", errors="replace")
    log_text, size = None, 0
    if LOG.is_file():
        log_text = LOG.read_text(encoding="utf-8", errors="replace")
        size = LOG.stat().st_size

    if "--selftest" in sys.argv:
        crash_text = load_crash()
        base = checks(src, log_text, size) + crash_checks(crash_text, log_text)
        if base:
            print("✗ 正例未过：")
            for f in base:
                print("  ", f)
            return 1
        good = "# run pid=1 start=2026-11-16T00:00:00+0800 log=_check_run.log\n[1] x √\n"
        ok1 = any("首行不是运行头" in x for x in checks(src, "[1] x √\n", 10))
        ok2 = any('不是以 `"w"` 打开' in x for x in
                  checks(src.replace('open(path, "w"', 'open(path, "a"'), log_text, size))
        ok3 = any("出现 2 次" in x for x in checks(src, good + good, 10))
        ok4 = any("超过上限" in x for x in checks(src, good, MAX_KB * 1024 + 1))
        cgood = "# crash pid=2 start=2026-11-16T00:00:05+0800\n末小节：[44] x\n"
        ok5 = any("崩栈首行不是" in x for x in crash_checks("末小节：[44] x\n", good))
        ok6 = any("不是同一次运行" in x for x in crash_checks(cgood, good))
        for label, v in (("①（无运行头）", ok1), ("②（追加式打开）", ok2),
                          ("③（两枚运行头）", ok3), ("④（体积超限）", ok4),
                          ("⑤（崩栈无身份头）", ok5), ("⑥（崩栈与日志不同源）", ok6)):
            print(f"  负例{label}判红={v}，点名={v}")
        ok = all((ok1, ok2, ok3, ok4, ok5, ok6))
        print(f"[selftest] {'√ 六个负例都判红' if ok else '× 负例自证未过'}")
        return 0 if ok else 1

    crash_text = load_crash()
    fails = checks(src, log_text, size) + crash_checks(crash_text, log_text)
    if log_text is None:
        print("（盘上还没有运行日志：本次未跑过 check.py，只核对源码侧判据①）")
    for f in fails:
        print("×", f)
    if fails:
        return 1
    m = HEAD.match(log_text.splitlines()[0].strip()) if log_text else None
    print("√ 运行日志自带身份："
          + (f"pid={m.group(1)} start={m.group(2)}" if m else "（暂无日志）")
          + f"｜覆盖写、运行头 1 枚、体积 {size} 字节 ≤ {MAX_KB}KB"
          + ("；崩栈无（本次没崩）" if crash_text is None else "；崩栈头在同源 pid 上"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
