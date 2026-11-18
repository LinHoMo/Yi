# -*- utf-8 -*-
"""测试清单 ↔ tests 目录实存，必须一一对应（第六百六十六批）。

背景：`bridge_test.py` 的 `MAIN_STYLE_TESTS` 是「main 式测试」的唯一真源，conftest 的
`collect_ignore` 也从它派生。于是有三种文件会**悄悄没人跑**：
  ① 登记了但盘上没这个文件（幽灵登记，桥接子进程必失败——这个会红，尚可见）；
  ② 盘上有文件却没登记、且不是原生 pytest（顶层 `def test_`）——pytest 按 `*_test.py` 会
     import 它，但收集到 0 个用例，于是「跑了却等于没跑」；
  ③ 同一路径登记两次。
本批实抓到第 ②种一例：`liuyao/tests/use_god_dedup_test.py`（668 批建的取用去重齿，
`if __name__ == "__main__":` 式、没有 `def main()`）从未被任何收集器跑到，已在本批登记进桥接。

判据（纯函数，输入取在盘实存，便于负例只改内存）：
  1. 登记项无重复、路径一律 `<科>/tests/<文件>.py`、每个都在盘存在（不得幽灵）；
  2. 每个 `<科>/tests/*.py`（`__init__.py` 除外）必须**恰好**属一类：已登记 / 原生 pytest /
     被同目录其他测试 import 的辅助模块；三类都不是 ⇒ 判红（说明它既不会进 CI，也不会被谁用）；
  3. 计数非零（防「扫了 0 个文件」式假绿）。

负例自证（--selftest，只改内存）：① 登记一条不存在的路径 → 幽灵；② 从登记表删一条真实文件
→ 该文件归类失败；③ 同一项写两遍 → 重复登记。
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

if sys.stdout.encoding and sys.stdout.encoding.lower() not in ("utf-8", "utf8"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parents[2]
BRIDGE = ROOT / "bridge_test.py"
DEPTS = ("bazi", "liuyao")
NATIVE = re.compile(r"^def test_[0-9A-Za-z_]+\(.*\)", re.M)


def read_registry() -> list[str]:
    txt = BRIDGE.read_text(encoding="utf-8")
    i = txt.find("MAIN_STYLE_TESTS: tuple")
    block = txt[i:].split(")", 1)[0]
    return re.findall(r'"([^"]+)"', block)


def scan() -> dict[str, dict]:
    # 跨科只读：本门读两科 tests 目录的文件名与源码，只为核对清单，不写任何一科
    out = {}
    for dept in DEPTS:
        d = ROOT / dept / "tests"
        for p in sorted(d.glob("*.py")):
            if p.name == "__init__.py":
                continue
            src = p.read_text(encoding="utf-8", errors="replace")
            out[f"{dept}/tests/{p.name}"] = {"native": bool(NATIVE.search(src)), "src": src}
    return out


def check(registry: list[str], files: dict[str, dict]) -> tuple[list[str], dict]:
    fails = []
    info = {"registry": len(registry), "files": len(files), "registered": 0, "native": 0, "helper": 0}
    if len(registry) < 80:
        fails.append(f"清单只有 {len(registry)} 项——0 结果 ≠ 通过（清单解析是否失败？）")
    if len(files) < 80:
        fails.append(f"两科 tests 只扫到 {len(files)} 个 .py——0 结果 ≠ 通过")
    dup = sorted({x for x in registry if registry.count(x) > 1})
    if dup:
        fails.append(f"清单里有重复登记：{dup}")
    for rel in registry:
        if not re.fullmatch(r"(bazi|liuyao)/tests/[^/]+\.py", rel):
            fails.append(f"清单项路径不合规（应为 <科>/tests/<文件>.py）：{rel}")
        if rel not in files:
            fails.append(f"幽灵登记：清单有 {rel}，盘上没有这个文件")
    reg_set = set(registry)
    helpers = set()
    for rel, meta in files.items():
        stem = Path(rel).stem
        for other in files:
            if other == rel:
                continue
            src = files[other]["src"]
            if re.search(rf"(^|\n)(from|import)\s+.*\b{re.escape(stem)}\b", src):
                helpers.add(rel)
                break
    for rel, meta in files.items():
        if rel in reg_set:
            info["registered"] += 1
        elif meta["native"]:
            info["native"] += 1
        elif rel in helpers:
            info["helper"] += 1
        else:
            fails.append(f"{rel}：既没登记 bridge、也不是原生 pytest、也没被同目录测试 import"
                         f"——pytest 会 import 它却收集到 0 个用例，等于没跑")
    return fails, info


def selftest(registry: list[str], files: dict[str, dict]) -> int:
    fails, info = check(registry, files)
    if fails:
        print("✗ 正例未过，先修在盘清单")
        for f in fails:
            print("  ", f)
        return 1
    f1, _ = check(registry + ["bazi/tests/__no_such__probe_test.py"], files)
    ok1 = any("幽灵登记" in x for x in f1)
    victim = sorted(files)[0]
    f2, _ = check([x for x in registry if x != victim], files)
    ok2 = any(victim in x and "等于没跑" in x for x in f2)
    f3, _ = check(registry + [registry[0]], files)
    ok3 = any("重复登记" in x for x in f3)
    print(f"  负例①（登记一条不存在的路径）判红={bool(f1)}，点名幽灵={ok1}")
    print(f"  负例②（从清单删掉 {victim}）判红={bool(f2)}，点名等于没跑={ok2}")
    print(f"  负例③（同一项写两遍）判红={bool(f3)}，点名重复={ok3}")
    ok = ok1 and ok2 and ok3
    print(f"[selftest] {'√ 三个负例都判红：' if ok else '× 负例自证未过：'}"
          f"清单 {info['registry']} 项／实存 {info['files']} 个（已登记 {info['registered']}、"
          f"原生 {info['native']}、辅助 {info['helper']}）")
    return 0 if ok else 1


def main() -> int:
    registry, files = read_registry(), scan()
    if "--selftest" in sys.argv:
        return selftest(registry, files)
    fails, info = check(registry, files)
    for f in fails:
        print("×", f)
    if fails:
        return 1
    print(f"√ 测试清单一一对应：登记 {info['registry']} 项全部在盘、无重复；"
          f"两科 tests 实存 {info['files']} 个（已登记 {info['registered']}｜原生 pytest "
          f"{info['native']}｜辅助模块 {info['helper']}），没有「收集不到＝没跑」的文件")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
