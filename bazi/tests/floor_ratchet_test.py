# -*- utf-8 -*-
"""下限表"只准前进"必须有机器面（第七百三十四批）。

`check.py` 里有六组下限：`BASELINE`（均分）、`BASELINE_N`（分母）、`DIM_HITS`（维度命中数）、
`FULL_CASES`（满分例数）、`AGENTS_TUNE_FLOOR`（§四.2 硬下限）、`FLOOR_REFS`／`FLOOR_TESTS`
（[44] 检视面）。它们都是**字面量**——谁都能一行改小，除了人看 diff，没有任何东西拦。

AGENTS §四.2 说"只准前进"，§六.2 说"改了判据要回头改登记"。本批把这两条落成一件可执行的账：
`bazi/dev_tools/check_floors.snapshot.json` 存**已登记下限**，门每次核：

1. `check.py` 的每个下限值 **≥** 快照值（改小即红，点名哪张表哪个键）；
2. 快照里**不许有** `check.py` 里已不存在的键（幽灵下限）；
3. `check.py` 的值**大于**快照 → 同样判红，但提示是"长大了，请同批更新快照"——
   这一步让"抬门槛"也留下登记，而不是悄悄变严（悄悄变严同样会让人下次莫名撞红）。

负例自证（`--selftest`，只改内存）：① `DIM_HITS` holdout `pillars` 改小；② 快照塞一个幽灵键；
③ `FLOOR_REFS` 改大而快照未跟；④ 快照文件缺失。
"""
from __future__ import annotations

import ast
import io
import json
import sys
from pathlib import Path

if sys.stdout.encoding and sys.stdout.encoding.lower() not in ("utf-8", "utf8"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parents[2]
CHECK = ROOT / "bazi" / "dev_tools" / "check.py"
SNAP = ROOT / "bazi" / "dev_tools" / "check_floors.snapshot.json"

NAMES = ("BASELINE", "BASELINE_N", "DIM_HITS", "DIM_APPLICABLE", "FULL_CASES",
         "AGENTS_TUNE_FLOOR", "FLOOR_REFS", "FLOOR_TESTS")


def current(src: str) -> dict:
    """用 AST 取模块级这几个赋值的字面值（不用正则，免得被注释带偏）。"""
    tree = ast.parse(src)
    out = {}
    for node in tree.body:
        if isinstance(node, ast.Assign) and len(node.targets) == 1:
            t = node.targets[0]
            if isinstance(t, ast.Name) and t.id in NAMES:
                try:
                    out[t.id] = ast.literal_eval(node.value)
                except (ValueError, SyntaxError):
                    pass
    return out


def walk(cur, snap, path: str, fails: list[str]) -> None:
    if isinstance(snap, dict):
        if not isinstance(cur, dict):
            fails.append(f"`{path}` 在 check.py 里不是表（快照说是）")
            return
        for k, v in snap.items():
            if k not in cur:
                fails.append(f"`{path}.{k}` 在快照里有、check.py 里没有——幽灵下限")
                continue
            walk(cur[k], v, f"{path}.{k}", fails)
    else:
        if not isinstance(cur, (int, float)):
            fails.append(f"`{path}` 不是数（快照是 {snap!r}）")
            return
        if cur < snap:
            fails.append(f"`{path}` 现值 {cur} < 已登记 {snap}——只准前进，禁止悄悄放宽")
        elif cur > snap:
            fails.append(f"`{path}` 现值 {cur} > 已登记 {snap}——抬门槛要同批更新快照"
                         f"（`check_floors.snapshot.json`）并在 CHANGELOG 登记")


def judge(src: str, snap_obj: dict | None) -> list[str]:
    if snap_obj is None:
        return ["快照文件不在盘（`bazi/dev_tools/check_floors.snapshot.json`）——没有账，只准前进无从核"]
    cur = current(src)
    floors = snap_obj.get("floors") or {}
    fails = []
    if not floors:
        return ["快照里没有 `floors`"]
    for name, snap in floors.items():
        if name not in cur:
            fails.append(f"`{name}` 在快照里登记、`check.py` 里取不到——幽灵下限")
            continue
        walk(cur[name], snap, name, fails)
    for name in cur:
        if name not in floors:
            fails.append(f"`{name}` 在 `check.py` 里有、快照里没登记——新下限未入账")
    return fails


def main() -> int:
    src = io.open(CHECK, encoding="utf-8", errors="replace").read()
    snap_obj = json.loads(io.open(SNAP, encoding="utf-8").read()) if SNAP.is_file() else None

    if "--selftest" in sys.argv:
        base = judge(src, snap_obj)
        if base:
            print("✗ 正例未过：")
            for f in base:
                print("  ", f)
            return 1
        tiers = len((snap_obj or {}).get("floors") or {})
        print(f"  正例：{tiers} 组下限与快照逐键相等")
        s1 = json.loads(json.dumps(snap_obj))
        s1["floors"]["DIM_HITS"]["holdout"]["pillars"] = 500
        f1 = judge(src, s1)
        s2 = json.loads(json.dumps(snap_obj))
        s2["floors"]["ZZ_GHOST"] = 1
        f2 = judge(src, s2)
        s3 = json.loads(json.dumps(snap_obj))
        s3["floors"]["FLOOR_REFS"] = 1
        s3["floors"]["FLOOR_REFS"] = 149
        f3 = judge(src.replace("FLOOR_REFS = 149", "FLOOR_REFS = 151", 1), s3)
        f4 = judge(src, None)
        ok1 = any("只准前进" in x for x in f1)
        ok2 = any("幽灵下限" in x for x in f2)
        ok3 = any("抬门槛要同批更新快照" in x for x in f3)
        ok4 = any("快照文件不在盘" in x for x in f4)
        for label, v in (("①（下限改小）", ok1), ("②（幽灵键）", ok2),
                          ("③（改大未跟快照）", ok3), ("④（快照缺失）", ok4)):
            print(f"  负例{label}判红={v}")
        ok = all((ok1, ok2, ok3, ok4))
        print(f"[selftest] {'√ 四个负例都判红' if ok else '× 负例自证未过'}")
        return 0 if ok else 1

    fails = judge(src, snap_obj)
    for f in fails:
        print("×", f)
    if fails:
        return 1
    print(f"√ 下限只准前进：{len(snap_obj['floors'])} 组与快照逐键相等"
          f"（BASELINE／BASELINE_N／DIM_HITS／FULL_CASES／AGENTS_TUNE_FLOOR／FLOOR_REFS·FLOOR_TESTS）")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
