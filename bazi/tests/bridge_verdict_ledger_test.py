# -*- utf-8 -*-
"""桥测名单的**逐件实跑账**：在盘 ≠ 能绿（第七百四十一批）。

740 批的教训：`bridge_track_test` 只核「名单里的件在盘」，不核「这扇门自己绿不绿」，
于是 `runtime_dirs_test` 红了 13 批没人知道。本门补的是**这一半**：

- 真源仍是 `bridge_test.py` 的 `MAIN_STYLE_TESTS`（本门不改名单，只对账）；
- 账本是 `bazi/references/bazi_bridge_verdicts.md`：名单上**每一件**一行，记 741 批真跑的读数；
- 判据三条：① 账本覆盖名单全部件、逐件一次（缺件／幽灵件／重复都判红）；
  ② 账本判红的件**必须**登记在下面的 `KNOWN_RED` 里（新红无人登记＝判红，逼你同批写清责任方）；
  ③ `KNOWN_RED` 里登记的红**必须**在账本里仍为红（悄悄转绿也要回来改账，不能留假事实）。

`--run` 会真跑名单里的**全部件**（`python <件>`，逐件独立进程，数分钟；件数以
`bridge_test.py` 的 `MAIN_STYLE_TESTS` 为准，不在这里钉数字），把实测与账本逐条对拍；
默认不跑——所以默认模式核的是**账本自洽**，不是「此刻仍全绿」。

负例自证（`--selftest`，只改内存）：① 账本缺一行；② 账本多一条幽灵件；
③ 账本里某件判红而 `KNOWN_RED` 没登记；④ `KNOWN_RED` 登记了红但账本写成绿。
"""
from __future__ import annotations

import argparse
import ast
import io
import re
import subprocess
import sys
from pathlib import Path

if sys.stdout.encoding and sys.stdout.encoding.lower() not in ("utf-8", "utf8"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parents[2]
BRIDGE = ROOT / "bridge_test.py"
LEDGER = ROOT / "bazi" / "references" / "bazi_bridge_verdicts.md"

# 741 批实测判红的三件：全部是 616／617 批登记与引擎现状不符（登记过期），口径归 owner，本批只登记。
# 741 批实测三红（`pattern_dingge`／`strength_weight`／`useful_gods`）已在 742 批转绿：
# 红因是**判据范围过大**（「全文出现即红」），不是引擎改了口径；742 收窄为位置判据并保留结构断言。
# 现在没有任何红——这个字典留空是刻意的：空表意味着「此刻逐件全绿」，谁再红谁登记。
KNOWN_RED: dict[str, str] = {}

ROW = re.compile(r"^\|\s*\d+\s*\|\s*`([^`]+)`\s*\|\s*(绿|红)\s*\|$", re.M)


def main_list() -> list[str]:
    tree = ast.parse(io.open(BRIDGE, encoding="utf-8").read())
    for node in ast.walk(tree):
        if isinstance(node, ast.AnnAssign) and getattr(node.target, "id", "") == "MAIN_STYLE_TESTS":
            return list(ast.literal_eval(node.value))
    raise SystemExit("bridge_test.py 里找不到 `MAIN_STYLE_TESTS`（真源改名了？改本门）")


def read_ledger(text: str) -> list[tuple[str, str]]:
    return ROW.findall(text)


def judge(names: list[str], rows: list[tuple[str, str]], known: dict[str, str]) -> list[str]:
    fails = []
    seen: dict[str, str] = {}
    for path, verdict in rows:
        if path in seen:
            fails.append(f"账本里 `{path}` 出现两次——一件一行，重复会让人以为跑了两遍")
        seen[path] = verdict
    for path in names:
        if path not in seen:
            fails.append(f"账本缺 `{path}`——名单上的件必须逐件有读数，缺行就是没跑")
    for path in seen:
        if path not in names:
            fails.append(f"账本里 `{path}` 不在 `MAIN_STYLE_TESTS`——幽灵件，删掉")
    for path, verdict in seen.items():
        if verdict == "红" and path not in known:
            fails.append(f"`{path}` 判红却没在 `KNOWN_RED` 登记——新红无人认领，同批写清责任方")
    for path, why in known.items():
        if seen.get(path) != "红":
            fails.append(f"`KNOWN_RED` 登记了 `{path}`，账本却不是红——已修好就回来改账，别留假事实（{why}）")
    return fails


def run_all(names: list[str]) -> dict[str, str]:
    out = {}
    for rel in names:
        p = ROOT / rel
        if not p.is_file():
            out[rel] = "红"
            continue
        try:
            r = subprocess.run([sys.executable, str(p)], cwd=str(ROOT), capture_output=True,
                               text=True, encoding="utf-8", errors="replace", timeout=150)
            out[rel] = "绿" if r.returncode == 0 else "红"
        except subprocess.TimeoutExpired:
            out[rel] = "红"
    return out


def main() -> int:
    ap = argparse.ArgumentParser(
        description="桥测名单逐件实跑账：账本自洽（默认）／真跑对账（--run）／负例自证（--selftest）")
    ap.add_argument("--run", action="store_true",
                    help="真跑名单全部件（数分钟），把实测与账本逐条对拍")
    ap.add_argument("--selftest", action="store_true", help="四个内存负例自证")
    args = ap.parse_args()

    names = main_list()
    text = io.open(LEDGER, encoding="utf-8").read()
    rows = read_ledger(text)
    known = dict(KNOWN_RED)

    if args.selftest:
        base = judge(names, rows, known)
        if base:
            print("✗ 正例未过：")
            for f in base:
                print("  ", f)
            return 1
        print(f"  正例：名单 {len(names)} 件，账本 {len(rows)} 行一一对上；红 {sum(1 for _, v in rows if v == '红')} 件全部登记")
        missing = rows[1:]
        f1 = judge(names, missing, known)
        ghost = rows + [("bazi/tests/" + "幽灵件.py", "绿")]
        f2 = judge(names, ghost, known)
        newred = [(p, "红") if p == names[0] else (p, v) for p, v in rows]
        f3 = judge(names, newred, known)
        quiet = dict(known)
        quiet[("bazi/tests/" + "已修好.py")] = "理由"
        f4 = judge(names, rows, quiet)
        ok1 = any("缺" in x for x in f1)
        ok2 = any("幽灵件" in x for x in f2)
        ok3 = any("新红无人认领" in x for x in f3)
        ok4 = any("别留假事实" in x for x in f4)
        for label, v in (("①（账本缺行）", ok1), ("②（幽灵件）", ok2),
                          ("③（新红未登记）", ok3), ("④（已修好没改账）", ok4)):
            print(f"  负例{label}判红={v}")
        ok = all((ok1, ok2, ok3, ok4))
        print(f"[selftest] {'√ 四个负例都判红' if ok else '× 负例自证未过'}")
        return 0 if ok else 1

    fails = judge(names, rows, known)

    if args.run:
        actual = run_all(names)
        for path, verdict in rows:
            if actual.get(path) != verdict:
                fails.append(f"实跑与账本不符：`{path}` 账本 {verdict}／实测 {actual.get(path)}"
                             f"——改账或修门，并写清是哪一批动的")
        print(f"  （--run 实跑 {len(actual)} 件：绿 {sum(1 for v in actual.values() if v == '绿')}"
              f"／红 {sum(1 for v in actual.values() if v == '红')}）")

    for f in fails:
        print("×", f)
    if fails:
        return 1
    reds = sorted(p for p, v in rows if v == "红")
    print(f"√ 桥测逐件账：名单 {len(names)} 件＝账本 {len(rows)} 行；绿 {len(rows) - len(reds)}／红 {len(reds)}"
          "（741 批的三条红已在 742 批按位置判据结案，无遗留红）")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
