# -*- utf-8 -*-
"""本地基线覆盖只能"抬"，且不许夹带元信息（第七百三十五批）。

`check.py` 的 `_effective_baseline()` 允许用本地文件 `check_baseline.json`
（gitignore 第 20 行，`--raise` 的写点）抬高基线。734 批把字面量锁进了快照，**覆盖文件这条侧门此前没核**：

1. 覆盖文件写低值会不会被拒？
2. `--raise` 往里写的东西，是不是只有"基线键"？

第 1 条实测有守卫（`value < floor` → `SystemExit`，提示"要下调改字面量并在 CHANGELOG 登记"）。
第 2 条是**真缺口**：`--raise` 曾把 `measured` 里的 `_note`（"n≠登记，均分未登记"）一并
`update` 进覆盖文件——`_note` 不是 float，守卫不管它，`merged` 里就多出一个无下限的键，
"这份覆盖到底改了什么"从此说不清。

735 处置（零行为变更，正常路径没有 `_note`）：
- `_effective_baseline()` 遇到 `BASELINE` 没有的键 → `SystemExit`（不夹带元信息）；
- `--raise` 只写不以 `_` 开头的键。

**现场取证**（真盘、临时占用覆盖文件后删除）：写入 `{"tune": 99.0, "holdout": 100.0}` 跑整门 →
第 8 行即「把 tune 基线从登记值 100.0 降到 99.0——本地覆盖文件不得放宽门槛」，退出码 1，
随后删掉覆盖文件、`check_baseline.json` 不存在。

本门是源码级判据（不跑整门）：

1. `_effective_baseline` 必须有"低于登记值 → `SystemExit`"分支，且提示里同时出现
   「字面量」与 `CHANGELOG`（告诉人正确做法）；
2. 同一函数必须有"未知键 → `SystemExit`"分支；
3. `--raise` 的写点必须过滤 `_` 开头的键。

负例自证（`--selftest`，只改内存）：① 去掉降值守卫；② 去掉未知键守卫；③ 去掉 `_` 过滤；
④ 守卫提示里删掉 CHANGELOG 指向。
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


def func_src(text: str, name: str) -> str:
    m = re.search(rf"\ndef {name}\(", text)
    if not m:
        return ""
    rest = text[m.start() + 1:]
    nx = re.search(r"\ndef |\nclass |\nif __name__", rest)
    return rest[: nx.start()] if nx else rest


def judge(src: str) -> list[str]:
    fails = []
    eff = func_src(src, "_effective_baseline")
    if not eff:
        fails.append("找不到 `_effective_baseline()`")
        return fails
    lower = re.search(r"value\s*<\s*floor", eff)
    if not lower:
        fails.append("`_effective_baseline()` 没有「低于登记值」的比较——覆盖文件能悄悄放宽门槛")
    if "SystemExit" not in eff:
        fails.append("覆盖文件的降值与未知键都没有 `SystemExit`——不会拦，只会静默生效")
    if "字面量" not in eff or "CHANGELOG" not in eff:
        fails.append("降值提示里没写「改字面量＋CHANGELOG 登记」——告诉人错误做法等于没拦")
    if "floor is None" not in eff:
        fails.append("`_effective_baseline()` 没有未知键分支——覆盖文件可夹带元信息")
    # --raise 写点过滤
    i_w = src.find("BASELINE_FILE.write_text")
    seg = src[max(0, i_w - 400): i_w]
    if i_w < 0:
        fails.append("找不到 `BASELINE_FILE.write_text` 写点")
    elif 'startswith("_")' not in seg:
        fails.append("`--raise` 写点没有过滤 `_` 开头的键——`_note` 会落进覆盖文件")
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
        print("  正例：降值守卫在｜未知键守卫在｜`--raise` 过滤 `_` 键｜提示指向字面量＋CHANGELOG")
        v1 = src.replace("                and value < floor:", "                and False:", 1)
        v2 = src.replace("        if floor is None:", "        if False:", 1)
        v3 = src.replace('new.update({k: v for k, v in measured.items() if not k.startswith("_")})',
                         "new.update(measured)", 1)
        v4 = src.replace("本地覆盖文件不得放宽门槛。要下调基线：改本文件字面量（进 git diff）",
                         "本地覆盖文件不得放宽门槛。", 1)
        f1, f2, f3, f4 = judge(v1), judge(v2), judge(v3), judge(v4)
        ok1 = any("低于登记值" in x for x in f1)
        ok2 = any("未知键" in x for x in f2)
        ok3 = any("过滤 `_`" in x for x in f3)
        ok4 = any("字面量＋CHANGELOG" in x for x in f4)
        for label, v in (("①（去掉降值守卫）", ok1), ("②（去掉未知键守卫）", ok2),
                          ("③（去掉 `_` 过滤）", ok3), ("④（提示删掉 CHANGELOG）", ok4)):
            print(f"  负例{label}判红={v}")
        ok = all((ok1, ok2, ok3, ok4))
        print(f"[selftest] {'√ 四个负例都判红' if ok else '× 负例自证未过'}")
        return 0 if ok else 1

    fails = judge(src)
    for f in fails:
        print("×", f)
    if fails:
        return 1
    print("√ 本地覆盖只准抬：降值被拒（提示改字面量＋CHANGELOG）｜未知键被拒｜`--raise` 不写 `_` 键")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
