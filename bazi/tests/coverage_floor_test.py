# -*- utf-8 -*-
"""覆盖水位的守护：`check.py [44]` 的下限不许被写成"永不判红"（第六百九十四批）。

694 批在干净克隆上实跑 `bazi/dev_tools/check.py`：**EXIT=0**——因为本门只跑 2 个老测试，
`references/` 与 `tests/` 的 100+ 份新件没进版本库时它一个都不看。同一次实测里书证门从
120 份文档／775 条可验掉到 11 份／170 条，无人报。故在 `check.py` 加 `[44] 覆盖水位`。

水位这种东西最容易退化成"永不判红"：把 `FLOOR_REFS` 写成 1，门就永远绿而看着像有门（679／688 批
都踩过同型）。本门守三件事：

  ① `check.py` 里真有 `[44]` 这一节，且判据本体是 `coverage_floor_fails()`（不是散在 main 里）；
  ② 下限与现状同量级：`0 < FLOOR_REFS ≤ 现份数` 且差额不超过 8 份／个——既不许写死到 1，
     也不许写成高于现状（那会让本机直接红、逼人在批次里改门而不是查缺件）；
  ③ 判据本体的三条负例：份数低于下限必报、恰等于下限不报、高于下限不报。

负例自证（`--selftest`，只改内存）：① floor 调到 1；② floor 调过现状；③ 判据本体喂入不足份数。
"""
from __future__ import annotations

import importlib.util
import re
import sys
from pathlib import Path

if sys.stdout.encoding and sys.stdout.encoding.lower() not in ("utf-8", "utf8"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parents[2]
DISC = ROOT / "bazi"
CHECK = DISC / "dev_tools" / "check.py"
MAX_SLACK = 8


def load_check():
    spec = importlib.util.spec_from_file_location("bazi_check_mod", CHECK)
    mod = importlib.util.module_from_spec(spec)
    sys.modules["bazi_check_mod"] = mod
    spec.loader.exec_module(mod)  # 只执行模块级定义，不跑 main()
    return mod


def counts() -> tuple[int, int]:
    refs_n = len(list((DISC / "references").glob("*.md")))
    tests_n = len([p for p in (DISC / "tests").glob("*.py") if p.name != "__init__.py"])
    return refs_n, tests_n


def check(mod, text: str, refs_n: int, tests_n: int) -> tuple[list[str], dict]:
    fails: list[str] = []
    floor_refs = getattr(mod, "FLOOR_REFS", None)
    floor_tests = getattr(mod, "FLOOR_TESTS", None)
    has_mod = hasattr(mod, "coverage_floor_fails") and callable(mod.coverage_floor_fails)
    info = {"refs": refs_n, "tests": tests_n, "floor_refs": floor_refs, "floor_tests": floor_tests}
    if "[44]" not in text or "覆盖水位" not in text:
        fails.append("`dev_tools/check.py` 里没有 `[44] 覆盖水位` 这一节")
    if not has_mod:
        fails.append("`check.py` 没有 `coverage_floor_fails()` 判据本体（散在 main 里就没法负例自证）")
    for name, floor, cur in (("FLOOR_REFS", floor_refs, refs_n), ("FLOOR_TESTS", floor_tests, tests_n)):
        if not isinstance(floor, int) or floor <= 1:
            fails.append(f"`{name}` = {floor!r}——写成极小值等于永不判红（水位形同虚设）")
        elif floor > cur:
            fails.append(f"`{name}` = {floor} 高于现状 {cur}——本机直接红，等于把缺件问题挪成改门问题")
        elif cur - floor > MAX_SLACK:
            fails.append(f"`{name}` = {floor} 比现状 {cur} 低出 {cur - floor}，超过 {MAX_SLACK} 份头寸"
                         f"——留了太多余量，缺件可以悄悄发生")
    if has_mod:
        if not mod.coverage_floor_fails(0, 0, floor_refs if isinstance(floor_refs, int) else 118,
                                        floor_tests if isinstance(floor_tests, int) else 110):
            fails.append("判据本体对 0 份不报红——永不判红")
        if mod.coverage_floor_fails(10_000, 10_000, 1, 1):
            fails.append("判据本体对充足份数报红——会误伤正常树")
    return fails, info


def selftest(mod, text, refs_n, tests_n) -> int:
    fails, info = check(mod, text, refs_n, tests_n)
    if fails:
        print("✗ 正例未过：")
        for f in fails:
            print("  ", f)
        return 1
    print(f"  正例：refs {info['refs']}／下限 {info['floor_refs']}；tests {info['tests']}／下限 "
          f"{info['floor_tests']}；判据本体在 `check.py` 里")
    f1, _ = check(mod, text, refs_n, tests_n)  # 基线
    mod_floor = mod.FLOOR_REFS
    mod.FLOOR_REFS = 1
    f2, _ = check(mod, text, refs_n, tests_n)
    mod.FLOOR_REFS = mod_floor
    ok1 = not f1 and any("永不判红" in x for x in f2)
    saved = mod.FLOOR_TESTS
    mod.FLOOR_TESTS = tests_n + 5
    f3, _ = check(mod, text, refs_n, tests_n)
    mod.FLOOR_TESTS = saved
    ok2 = any("高于现状" in x for x in f3)
    ok3 = not mod.coverage_floor_fails(refs_n, tests_n, mod.FLOOR_REFS, mod.FLOOR_TESTS) \
        and bool(mod.coverage_floor_fails(3, 3, mod.FLOOR_REFS, mod.FLOOR_TESTS))
    print(f"  负例①（下限调到 1）判红={bool(f2)}，点名={ok1}")
    print(f"  负例②（下限调过现状）判红={bool(f3)}，点名={ok2}")
    print(f"  负例③（判据本体：不足份数红、充足不红）={ok3}")
    ok = ok1 and ok2 and ok3
    print(f"[selftest] {'√ 三个负例都判红' if ok else '× 负例自证未过'}")
    return 0 if ok else 1


def main() -> int:
    mod = load_check()
    text = CHECK.read_text(encoding="utf-8")
    refs_n, tests_n = counts()
    if "--selftest" in sys.argv:
        return selftest(mod, text, refs_n, tests_n)
    fails, info = check(mod, text, refs_n, tests_n)
    for f in fails:
        print("×", f)
    if fails:
        return 1
    print(f"√ 覆盖水位在位：references {info['refs']} 份（下限 {info['floor_refs']}）｜"
          f"tests {info['tests']} 个（下限 {info['floor_tests']}）；判据本体可负例自证")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
