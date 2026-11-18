# -*- utf-8 -*-
"""基线旁边的 n，必须跟机器常量同值（第七百三十一批）。

AGENTS §六.3：**文档说的和代码做的不一致，本身就是已知问题**，优先级等同代码缺陷。
`check.py` 的 `BASELINE` 两个键旁边各写着一个 `n=<例数>` 注释，而机器口径在 `BASELINE_N`。
731 复查发现两处都是**旧数**：

    "tune": 100.0,     # n=60   ← `BASELINE_N["tune"]` 是 61
    "holdout": 100.0,  # n=276  ← `BASELINE_N["holdout"]` 是 279

注释是给人读的唯一入口：读的人据此判断"这次 100.0% 是在多少例上算的"。写错就等于
**在不改代码的前提下把分母说小**，读者会以为样本比实际更少、结论更弱或更强——两种都错。

本门只读 `check.py`：从 `BASELINE = { … }` 与 `BASELINE_N = { … }` 两处取数，逐键比对
`n=<N>` 注释与机器值；缺注释也判红（没有注释就没有可核的说法）。

负例自证（`--selftest`，只改内存）：① tune 注释改回 60；② holdout 注释改回 276；
③ 删掉 tune 那行注释；④ `BASELINE_N` 自己改成 999（机器值变了而注释没跟上）。
"""
from __future__ import annotations

import io
import re
import sys
from pathlib import Path

if sys.stdout.encoding and sys.stdout.encoding.lower() not in ("utf-8", "utf8"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parents[2]
CHECK = ROOT / "bazi" / "dev_tools" / "check.py"


def block(src: str, head: str) -> str:
    i = src.find(head)
    if i < 0:
        return ""
    j = src.find("\n}", i)
    return src[i: j + 2] if j > 0 else src[i:]


def ns(src: str) -> tuple[dict[str, int], dict[str, int]]:
    """返回 (注释里的 n={键:值}, BASELINE_N 的机器值)"""
    bl = block(src, "BASELINE = {")
    bn = block(src, "BASELINE_N = {")
    claims, truth = {}, {}
    for key in ("tune", "holdout"):
        m = re.search(rf'"{key}":\s*[0-9.]+\s*,\s*#\s*n=(\d+)', bl)
        if m:
            claims[key] = int(m.group(1))
        m2 = re.search(rf'"{key}":\s*(\d+)', bn)
        if m2:
            truth[key] = int(m2.group(1))
    return claims, truth


def judge(src: str) -> list[str]:
    fails = []
    claims, truth = ns(src)
    if not truth:
        fails.append("取不到 `BASELINE_N`——机器口径都没了，无从对账")
        return fails
    for key in ("tune", "holdout"):
        if key not in truth:
            fails.append(f"`BASELINE_N` 缺 `{key}`")
            continue
        if key not in claims:
            fails.append(f"`BASELINE` 的 `{key}` 旁边没有 `n=<例数>` 注释——没有可核的说法")
            continue
        if claims[key] != truth[key]:
            fails.append(f"`{key}` 注释写 n={claims[key]}，机器口径 n={truth[key]}"
                         f"——注释在把分母说错（AGENTS §六.3）")
    if "BASELINE_N" not in src:
        fails.append("找不到 `BASELINE_N`")
    return fails


def main() -> int:
    src = io.open(CHECK, encoding="utf-8", errors="replace").read()

    if "--selftest" in sys.argv:
        base = judge(src)
        if base:
            print("✗ 正例未过：")
            for f in base:
                print("  ", f)
            return 1
        claims, truth = ns(src)
        print(f"  正例：注释 n={claims}｜机器 n={truth}")
        v1 = src.replace("# n=61（731 批按", "# n=60（731 批按", 1)
        v2 = src.replace("# n=279（731 批按", "# n=276（731 批按", 1)
        v3 = re.sub(r'"tune":\s*100\.0,\s*#\s*n=\d+[^\n]*\n', '"tune": 100.0,\n', src, count=1)
        v4 = src.replace('BASELINE_N = {"tune": 61, "holdout": 279}',
                         'BASELINE_N = {"tune": 999, "holdout": 279}', 1)
        f1, f2, f3, f4 = judge(v1), judge(v2), judge(v3), judge(v4)
        ok1 = any("tune" in x and "注释写" in x for x in f1)
        ok2 = any("holdout" in x and "注释写" in x for x in f2)
        ok3 = any("没有可核的说法" in x for x in f3)
        ok4 = any("tune" in x and "注释写" in x for x in f4)
        for label, v in (("①（tune 改回 60）", ok1), ("②（holdout 改回 276）", ok2),
                          ("③（删掉 tune 注释）", ok3), ("④（机器值改 999）", ok4)):
            print(f"  负例{label}判红={v}")
        ok = all((ok1, ok2, ok3, ok4))
        print(f"[selftest] {'√ 四个负例都判红' if ok else '× 负例自证未过'}")
        return 0 if ok else 1

    fails = judge(src)
    for f in fails:
        print("×", f)
    if fails:
        return 1
    claims, truth = ns(src)
    print(f"√ 基线注释与机器同值：n={claims}，`BASELINE_N`={truth}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
