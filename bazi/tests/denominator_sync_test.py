# -*- utf-8 -*-
"""分母要三方对账：splits 登记例数 = 实评 n = `BASELINE_N`（第七百三十六批）。

734／735 把"下限"从字面量、快照、覆盖文件三个方向锁住了，但**分母**这条侧门没核：

- `[7]` 的 `n` 来自 `eval_metrics`（它先删旧落盘再重跑，不会拿旧值冒充）——这一层没问题；
- 但 `splits` 里若有**孤儿 id**（指向 `cases` 里不存在的例），评测会静默跳过它：
  `n` 比登记少，而 `n < BASELINE_N` 的判红文案会把它说成"删例"——责任方判错，
  下一步就容易去改登记而不是修 `splits`。

736 处置：`[7]` 先算 `n_ids = len(ids)`，`n != n_ids` 即判红，文案点明"splits 与 cases 不同步"。
这一条**不改任何计分口径**：它只核"登记了多少例、实际评了多少例"。

本门（源码级＋跨文件）核三件事：

1. `check.py` 有 `n_ids` 与 `n` 的比较分支，且比较失败后 `continue`（不许带着坏分母往下判）；
2. `bazi_classical_cases.json` 的 `splits` 例数与 `BASELINE_N` 逐键相等（61／279）；
3. `BASELINE_N` 的键与 `splits` 的键集合一致（有 split 没登分母、或登了分母没 split，都算漏）。

负例自证（`--selftest`）：① 抽掉比较分支；② 把 holdout 的登记例数当 278 比对；③ 塞一个幽灵
split 名。
"""
from __future__ import annotations

import io
import json
import re
import sys
from pathlib import Path

if sys.stdout.encoding and sys.stdout.encoding.lower() not in ("utf-8", "utf8"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parents[2]
CHECK = ROOT / "bazi" / "dev_tools" / "check.py"
CASES = ROOT / "bazi" / "data" / "cases" / "bazi_classical_cases.json"
SPLITS = ("tune", "holdout")


def judge(src: str, counts: dict) -> list[str]:
    fails = []
    if "n_ids = len(ids)" not in src:
        fails.append("`[7]` 没有 `n_ids = len(ids)`——分母少一环，孤儿 id 会被静默丢弃")
    if "n != n_ids" not in src:
        fails.append("`[7]` 没比较 `n != n_ids`——登记例数与实评例数对不上时不判红")
    seg = src[src.find("n != n_ids"): src.find("n != n_ids") + 400] if "n != n_ids" in src else ""
    if "continue" not in seg:
        fails.append("分母对不上时没有 `continue`——会带着坏分母往下判维度")
    if "不同步" not in seg:
        fails.append("分母对不上的文案没说清「splits 与 cases 不同步」——责任方判不出来")
    base_n = re.search(r"BASELINE_N = \{(.*?)\}", src, re.S)
    if not base_n:
        fails.append("`BASELINE_N` 取不到")
        return fails
    registered = {k: int(v) for k, v in re.findall(r'"(\w+)":\s*(\d+)', base_n.group(1))}
    for split in SPLITS:
        have = counts.get(split)
        want = registered.get(split)
        if want is None:
            fails.append(f"`BASELINE_N` 没登记 {split} 的分母")
        elif have != want:
            fails.append(f"{split} 的 splits 登记 {have} 例、`BASELINE_N` 写 {want}——分母对不上")
    for k in registered:
        if k not in SPLITS:
            fails.append(f"`BASELINE_N` 里有未知 split `{k}`")
    for k in counts:
        if k not in SPLITS and counts[k]:
            fails.append(f"splits 里有 `{k}`（{counts[k]} 例）但 `BASELINE_N` 没登记它")
    return fails


def main() -> int:
    src = io.open(CHECK, encoding="utf-8", errors="replace").read()
    doc = json.loads(io.open(CASES, encoding="utf-8").read())
    counts = {k: len(v) for k, v in (doc.get("splits") or {}).items()}

    if "--selftest" in sys.argv:
        base = judge(src, counts)
        if base:
            print("✗ 正例未过：")
            for f in base:
                print("  ", f)
            return 1
        print(f"  正例：splits tune={counts['tune']}／holdout={counts['holdout']} ＝ BASELINE_N")
        v1 = src.replace("        if n is not None and n != n_ids:", "        if False:", 1)
        c2 = dict(counts)
        c2["holdout"] = 278
        c3 = dict(counts)
        c3["external_holdout"] = 12
        f1, f2, f3 = judge(v1, counts), judge(src, c2), judge(src, c3)
        ok1 = any("n != n_ids" in x or "n_ids" in x for x in f1)
        ok2 = any("holdout 的 splits 登记 278" in x for x in f2)
        ok3 = any("external_holdout" in x for x in f3)
        for label, v in (("①（抽掉比较分支）", ok1), ("②（holdout 对不上）", ok2),
                          ("③（幽灵 split）", ok3)):
            print(f"  负例{label}判红={v}")
        ok = all((ok1, ok2, ok3))
        print(f"[selftest] {'√ 三个负例都判红' if ok else '× 负例自证未过'}")
        return 0 if ok else 1

    fails = judge(src, counts)
    for f in fails:
        print("×", f)
    if fails:
        return 1
    print(f"√ 分母三方对账：splits tune {counts['tune']}／holdout {counts['holdout']}"
          f"＝实评 n＝`BASELINE_N`；孤儿 id 会判红并点名责任方")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
