# -*- utf-8 -*-
"""超时口径（第七百零六批）：60 秒一到不是"失败"，是**整个门崩**。

705 证明相对路径的锚定全靠各科 `check.py` 的本地 `run()` 包装器。那个包装器里除 `cwd` 还钉了
`timeout=60`。本批拷问它：
① 实测余量：`bazi/dev_tools/check.py` 里 34 个字面量步骤合计 **27.1s**，最慢
   `check_cli_encoding.py --selftest` **12.38s ＝ 60s 的 21%**——今天余量充足。
② 真缺陷（已复现）：`core/yishu_core/gate_kit.py:run_step()` 直接调
   `subprocess.run(..., timeout=timeout)` 且**不捕** `TimeoutExpired` → 任何一步超时，整条门
   以 **traceback 崩掉**，报出来的不是"某步超时"，而是"这个门自己炸了"。复现：
   `run_step(["slow.py"], cwd=tmp, python=True, timeout=2)` → `TimeoutExpired` 抛出（睡 5 秒的脚本）。
③ 缺陷为什么不能就地修：`gate_kit.py` 是**生成产物**（由 `kernel/` 写出、`[35]` 字节比对），
   改它必须改 `kernel/` 再 `sync_kernel.py --write`，两科核心一起动——**需 owner 点头**。
   故本批只登记，并留**触发线**：一旦有人在 `gate_kit` 里捕了 `TimeoutExpired`，本门会红，
   要求同批撤登记。

判据：
  ① `check.py` 的 `run()` 包装器必须钉一个 `timeout=<数>`；
  ② `SLOW`（实测表）里任何一步的耗时不得超过该超时的 **50%**（要涨就同批抬超时，别让它悄悄贴顶）；
  ③ `SLOW` 里的脚本必须仍在盘；
  ④ **触发线**：`gate_kit.run_step` 里若出现 `except …TimeoutExpired`，判红（缺陷已修，须改账）；
  ⑤ 扫描面非零；
  ⑥ **崩溃不是黑屏**（707 批）：`check.py` 必须把 stdout 旁路落 `scratch/` 的运行日志
     （`_Tee`），且在入口处把崩栈落 `scratch/_check_crash.txt`（`_crash_dump`）——否则一崩，
     前面所有小节结论随崩栈一起消失，只能全文重跑。
  ⑦ **崩栈不许跨次**（708 批）：`main()` 开跑即复位——上次留下的崩栈文件必须被清掉，
     否则这次跑通了它还躺着，读的人以为"又崩了"（陈旧崩栈＝假事实）。
  ⑧ **崩栈自己说断在哪**（709 批）：崩栈文件头必须抄一行「末小节：…」（取自旁路日志最后一个
     `[N] …`）——只写 traceback 的话，读的人还得自己翻日志对时序。

【跨科只读】只读源码文本。
负例自证（`--selftest`，只改内存）：① SLOW 塞一个超 50% 的耗时；② 包装器没有 `timeout=`；
③ 扫描面无步骤；④ 触发线翻转（假装 gate_kit 已修）。
"""
from __future__ import annotations

import ast
import re
import sys
from pathlib import Path

if sys.stdout.encoding and sys.stdout.encoding.lower() not in ("utf-8", "utf8"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parents[2]
CHECK = ROOT / "bazi" / "dev_tools" / "check.py"
GATE = ROOT / "bazi" / "core" / "yishu_core" / "gate_kit.py"
MAX_RATIO = 0.5
# 706 批实测（2026-11-15，cwd=学科根、不设超时、逐条单跑）：34 步合计 27.1s
SLOW = {
    "dev_tools/check_cli_encoding.py": 12.38,
    "dev_tools/check_regex_lists.py": 3.24,
    "dev_tools/check_source_readings.py": 1.26,
}


def wrapper_timeout(check_src: str) -> float | None:
    """取 `def run(...)` 里那次调用钉的 timeout 值。

    805 批：步级超时可覆盖，调用处写成 `timeout=timeout`（形参名），此时取形参默认值
    （Constant 60）；默认步仍走默认帽，单独上调的步在调用点另传常数，不进本包装器判定。
    """
    tree = ast.parse(check_src)
    for n in ast.walk(tree):
        if isinstance(n, ast.FunctionDef) and n.name == "run":
            for c in ast.walk(n):
                if not isinstance(c, ast.Call):
                    continue
                for k in c.keywords:
                    if k.arg != "timeout":
                        continue
                    if isinstance(k.value, ast.Constant):
                        return float(k.value.value)
                    if isinstance(k.value, ast.Name) and k.value.id == "timeout":
                        defaults = n.args.defaults
                        args = n.args.args
                        for d, a in zip(reversed(defaults), reversed(args)):
                            if a.arg == "timeout" and isinstance(d, ast.Constant):
                                return float(d.value)
    return None


def steps(check_src: str) -> list[str]:
    tree = ast.parse(check_src)
    out = []
    for n in ast.walk(tree):
        if not isinstance(n, ast.Call):
            continue
        f = n.func
        if not (isinstance(f, ast.Name) and f.id == "run"):
            continue
        if len(n.args) == 1 and isinstance(n.args[0], ast.List):
            els = [e.value for e in n.args[0].elts
                   if isinstance(e, ast.Constant) and isinstance(e.value, str)]
            if els and els[0].endswith(".py"):
                out.append(els[0])
    return out


def gate_catches_timeout(gate_src: str) -> bool:
    return bool(re.search(r"except\s*\(?\s*(subprocess\.)?TimeoutExpired", gate_src))


def journal_ok(check_src: str) -> tuple[bool, list[str]]:
    """707 批：stdout 旁路 + 崩栈落盘，两个都要在。"""
    miss = []
    if "class _Tee" not in check_src:
        miss.append("`check.py` 没有 `_Tee`——stdout 不落盘，崩了前面的结论一起丢")
    if "sys.stdout = _Tee(" not in check_src:
        miss.append("`check.py` 的 `main()` 没把 stdout 接到 `_Tee` 上")
    if "_crash_dump()" not in check_src:
        miss.append("`check.py` 入口没调 `_crash_dump()`——崩栈只活在控制台里")
    if "_stale_crash.unlink()" not in check_src:
        miss.append("`check.py` 开跑没复位陈旧崩栈——上次的 `scratch/_check_crash.txt` 会跨次留下")
    if "末小节：" not in check_src or "_last_section()" not in check_src:
        miss.append("崩栈文件头没有「末小节：…」——崩了还得自己翻日志对时序")
    return (not miss), miss


def check(wt: float | None, sl: dict[str, float], n_steps: int,
          caught: bool, journal: tuple[bool, list[str]] = (True, [])) -> list[str]:
    fails: list[str] = []
    if wt is None:
        fails.append("`check.py` 的 `run()` 没有钉 `timeout=`——超时保护整个不设防")
        return fails
    for rel, sec in sorted(sl.items()):
        if not (ROOT / "bazi" / rel).is_file():
            fails.append(f"实测表里的 `{rel}` 不在盘——删了就同批删这一行")
        elif sec > wt * MAX_RATIO:
            fails.append(f"`{rel}` 实测 {sec:.2f}s 超过超时 {wt:.0f}s 的 {MAX_RATIO:.0%}"
                         f"（{wt * MAX_RATIO:.0f}s）——要么抬超时，要么先查它为什么变慢")
    if n_steps == 0:
        fails.append("`check.py` 里一个字面量步骤都没解析到——0 结果 ≠ 通过")
    if caught:
        fails.append("`gate_kit.run_step()` 已经捕了 `TimeoutExpired`——本批登记的缺陷已修，"
                     "同批撤登记并把这里改成正向断言")
    if not journal[0]:
        fails.extend(journal[1])
    return fails


def main() -> int:
    check_src = CHECK.read_text(encoding="utf-8", errors="replace")
    gate_src = GATE.read_text(encoding="utf-8", errors="replace")
    wt = wrapper_timeout(check_src)
    sl = steps(check_src)
    caught = gate_catches_timeout(gate_src)

    jok, jmiss = journal_ok(check_src)
    if "--selftest" in sys.argv:
        base = check(wt, SLOW, len(sl), caught, (jok, jmiss))
        if base:
            print("✗ 正例未过：")
            for f in base:
                print("  ", f)
            return 1
        print(f"  正例：包装器超时 {wt:.0f}s；字面量步骤 {len(sl)} 个；实测表 {len(SLOW)} 条"
              f"（最慢 {max(SLOW.values()):.2f}s ＝ {max(SLOW.values()) / wt:.0%}）")
        f1 = check(wt, {**SLOW, "dev_tools/check_cli_encoding.py": wt * 0.8}, len(sl), caught)
        ok1 = any("超过超时" in x for x in f1)
        f2 = check(None, SLOW, len(sl), caught)
        ok2 = any("没有钉 `timeout=`" in x for x in f2)
        f3 = check(wt, SLOW, 0, caught)
        ok3 = any("0 结果 ≠ 通过" in x for x in f3)
        f4 = check(wt, SLOW, len(sl), True)
        ok4 = any("已经捕了" in x for x in f4)
        f5 = check(wt, {**SLOW, "dev_tools/" + "gone_step.py": 1.0}, len(sl), caught)
        ok5 = any("不在盘" in x for x in f5)
        f6 = check(wt, SLOW, len(sl), caught, (False, ["`check.py` 没有 `_Tee`"]))
        ok6 = any("没有 `_Tee`" in x for x in f6)
        f7 = check(wt, SLOW, len(sl), caught,
                   (False, ["`check.py` 开跑没复位陈旧崩栈"]))
        ok7 = any("陈旧崩栈" in x for x in f7)
        f8 = check(wt, SLOW, len(sl), caught, (False, ["崩栈文件头没有「末小节：…」"]))
        ok8 = any("末小节" in x for x in f8)
        for label, v in (("①（耗时超 50%）", ok1), ("②（没有 timeout）", ok2),
                          ("③（扫描面无步骤）", ok3), ("④（触发线翻转）", ok4),
                          ("⑤（实测表幽灵项）", ok5), ("⑥（旁路日志被拆）", ok6),
                          ("⑦（不复位陈旧崩栈）", ok7), ("⑧（崩栈不写末小节）", ok8)):
            print(f"  负例{label}判红={v}，点名={v}")
        ok = all((ok1, ok2, ok3, ok4, ok5, ok6, ok7, ok8))
        print(f"[selftest] {'√ 八个负例都判红' if ok else '× 负例自证未过'}")
        return 0 if ok else 1

    fails = check(wt, SLOW, len(sl), caught, (jok, jmiss))
    for f in fails:
        print("×", f)
    if fails:
        return 1
    print(f"√ 超时口径：包装器 {wt:.0f}s、{len(sl)} 步、最慢实测 {max(SLOW.values()):.2f}s；"
          f"`TimeoutExpired` 仍未捕（已登记为待 owner 处置的缺陷，见"
          f"`references/bazi_timeout_basis.md`）")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
