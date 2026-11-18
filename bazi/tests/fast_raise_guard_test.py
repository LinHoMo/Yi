# -*- utf-8 -*-
"""`--fast` 下不许"看起来通过"，更不许拿半份读数抬基线（第七百三十二批）。

模块 docstring 承诺三件事：`--fast` 跳过 [7] 案例评测、输出里**显式**写明「未生效」、
合入前必须重跑不带 `--fast` 的整门。731 之后复查这条承诺的机器面，发现真正危险的不是
"跳过"，而是**跳过之后还能登记基线**：

- `--fast` 时 `measured` 是空 dict（[7] 在 `if fast: return` 处就回去了）；
- `--raise` 的写点在 `if measured:` 里，空 dict 走 `else` → 打印「本次未取到任何对齐分，
  拒绝登记基线」并 `return 1`。

**实测**（隔离跑，不落盘）：`python bazi/dev_tools/check.py --fast --raise` → 输出第 10 行
「[7] 未生效」、第 823 行「拒绝登记基线」、退出码 1、`check_baseline.json` **未创建**。

本门把这三条钉成源码级判据（不跑 `--fast`，那一跑要几分钟）：

1. `_alignment_floor` 的 `if fast:` 分支必须以 `return` 结束，且出现在测量循环**之前**；
2. `--raise` 的写点必须在 `if measured:` 之内（空读数不许写基线）；
3. 跳过提示与收尾提示各有一处「未生效」，且收尾提示在 `if args.fast:` 之下。

负例自证（`--selftest`，只改内存）：① 去掉 fast 分支的 `return`；② 写点脱掉 `if measured:`
守卫；③ 删掉收尾提示；④ 收尾提示改成无条件打印。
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
    floor = func_src(src, "_alignment_floor")
    if not floor:
        fails.append("找不到 `_alignment_floor()`")
        return fails
    i_fast = floor.find("if fast:")
    i_loop = floor.find('for split in ("tune", "holdout")')
    if i_fast < 0:
        fails.append("`_alignment_floor` 里没有 `if fast:` 分支——`--fast` 会静默跑满")
    else:
        head = floor[i_fast: i_fast + 400]
        if "return" not in head:
            fails.append("`if fast:` 分支没有 `return`——跳过之后会继续测量")
        if i_loop < 0:
            fails.append("找不到测量循环 `for split in (…)`")
        elif i_fast > i_loop:
            fails.append("`if fast:` 分支出现在测量循环之后——顺序反了，跳不过去")
    # --raise 写点必须在 if measured: 之内
    i_w = src.find("BASELINE_FILE.write_text")
    i_g = src.rfind("if measured:", 0, i_w) if i_w > 0 else -1
    if i_w < 0:
        fails.append("找不到 `BASELINE_FILE.write_text` 写点")
    elif i_g < 0:
        fails.append("`--raise` 写点不在 `if measured:` 之内——空读数也能写基线")
    else:
        seg = src[i_g: i_w]
        if re.search(r"\n\s*else:", seg) and "return 1" not in seg:
            fails.append("`if measured:` 的 else 分支没有 `return 1`（拒绝登记要显式失败）")
    # 两处提示
    if src.count("未生效") < 3:  # 跳过提示、收尾提示、docstring
        fails.append("「未生效」的提示少于 3 处（跳过提示／收尾提示／说明）")
    # 注意 `[7]` 是正则字符类，必须转义，否则永远匹配不上（727 批踩过同型坑）
    m = re.search(r'if args\.fast:\s*\n\s*print\("注意：本次为 --fast，\[7\] 对齐分下限未生效', src)
    if not m:
        fails.append("收尾提示不在 `if args.fast:` 之下——--fast 时会假装没跳过")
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
        print("  正例：fast 分支先 return｜写点在 if measured: 内｜两处「未生效」齐")
        v1 = src.replace('              "合入前请重跑不带 --fast 的 python dev_tools/check.py")\n        return',
                         '              "合入前请重跑不带 --fast 的 python dev_tools/check.py")', 1)
        v2 = src.replace("        if measured:\n            # 241 批修", "        if True:\n            # 241 批修", 1)
        v3 = src.replace('        print("注意：本次为 --fast，[7] 对齐分下限未生效；此结论不代表合入门槛。")\n', "", 1)
        v4 = src.replace("    if args.fast:\n        print(\"注意：本次为 --fast",
                         "    if True:\n        print(\"注意：本次为 --fast", 1)
        f1, f2, f3, f4 = judge(v1), judge(v2), judge(v3), judge(v4)
        ok1 = any("没有 `return`" in x for x in f1)
        ok2 = any("if measured" in x for x in f2)
        ok3 = any("少于 3 处" in x or "收尾提示" in x for x in f3)
        ok4 = any("收尾提示不在" in x for x in f4)
        for label, v in (("①（fast 去掉 return）", ok1), ("②（写点脱守卫）", ok2),
                          ("③（删收尾提示）", ok3), ("④（收尾提示无条件）", ok4)):
            print(f"  负例{label}判红={v}")
        ok = all((ok1, ok2, ok3, ok4))
        print(f"[selftest] {'√ 四个负例都判红' if ok else '× 负例自证未过'}")
        return 0 if ok else 1

    fails = judge(src)
    for f in fails:
        print("×", f)
    if fails:
        return 1
    print("√ `--fast` 的承诺有机器面：跳过即 `return`（在测量之前）｜提示两处「未生效」｜"
          "`--raise` 只在有读数时写基线")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
