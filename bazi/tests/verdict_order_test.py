# -*- utf-8 -*-
"""结论句只有一个出口，判红不许半途吞掉（第七百三十八批）。

734–737 把下限、覆盖文件、集级分母、维级分母四条锁住，但**结算这一步**没核过：

1. `八字科质量门通过` 是整门的结论句——它必须只在 `fails` 为空时出现。若它被挪到
   `if fails: return 1` 之前，任何判红都会在"通过"之后才退出，读日志的人先看到绿字。
2. `--fast` 的免责行必须出现在结论句**之前**，否则读者先读到"通过"再读到"本次不生效"。
3. `[7]` 的维度循环里**不许有 `continue`**：一维判红就跳过同 split 其余维度的话，
   读者会以为只坏了一维，而其余维度根本没被量。
4. `[7]` 收到的 `fails` 必须是 main 的**同一个列表**（直传，不许传副本）——
   传副本时判红说明写进了副本，最后 `if fails` 看不见它。

负例自证（`--selftest`，只改内存）：① 把结论句挪到 `if fails` 之前；
② 维度循环塞一个 `continue`；③ 调用处改传 `list(fails)`；④ `--fast` 免责行挪到结论句之后。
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

VERDICT = "八字科质量门通过"


def dim_loop(src: str) -> str:
    i = src.find("for dim in sorted(set(want) | seen):")
    if i < 0:
        return ""
    indent = len(src[:i].split("\n")[-1])
    rest = src[i:].split("\n")[1:]
    out = []
    for line in rest:
        if line.strip() and (len(line) - len(line.lstrip())) <= indent:
            break
        out.append(line)
    return "\n".join(out)


def judge(src: str) -> list[str]:
    fails = []
    occ = [m.start() for m in re.finditer(re.escape(VERDICT), src)]
    if len(occ) != 1:
        fails.append(f"结论句「{VERDICT}」出现 {len(occ)} 次——必须唯一出口")
    elif occ:
        guard = src.rfind("if fails:", 0, occ[0])
        ret = src.find("return 1", guard) if guard >= 0 else -1
        if guard < 0 or ret < 0 or ret > occ[0]:
            fails.append(f"结论句出现在 `if fails: return 1` 之前或没有该守卫——"
                         f"判红时会先打出绿字")
        fast = src.find("本次为 --fast")
        if fast >= 0 and fast > occ[0]:
            fails.append("`--fast` 免责行在结论句之后——读者先读到「通过」再读到「不生效」")
        elif fast < 0:
            fails.append("找不到 `--fast` 免责行")
    body = dim_loop(src)
    if not body:
        fails.append("找不到 `[7]` 的维度循环")
    elif "continue" in body:
        fails.append("维度循环里有 `continue`——一维判红会跳过同 split 其余维度")
    seg = None
    for m in re.finditer(r"\n(\s*)_alignment_floor\(", src):
        tail = src[m.start():].split("\n")
        text = "\n".join(tail[:3])
        if "def " in text:
            continue
        seg = text
        break
    if not seg:
        fails.append("找不到 `_alignment_floor(...)` 调用")
    elif not re.search(r",\s*fails\b", seg):
        fails.append("`_alignment_floor` 收到的不是 `fails` 本体——判红会写进副本，结论看不见")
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
        print("  正例：结论句唯一且在有守卫之后｜`--fast` 免责在前｜维度循环无 `continue`｜`fails` 直传")
        i = src.find(VERDICT)
        line_start = src.rfind("\n", 0, i) + 1
        line_end = src.find("\n", i)
        moved = src[:line_start] + src[line_end + 1:]
        guard = moved.find("    if fails:")
        moved = moved[:guard] + "    print(\"" + VERDICT + "。\")\n" + moved[guard:]
        v2 = src.replace("            if dim in want:\n                need = want[dim]",
                         "            if dim in want:\n                need = want[dim]", 1)
        v2 = v2.replace("                if not hit_ok:",
                        "                if not hit_ok:\n                    continue", 1)
        v3 = src.replace(", fails, measured", ", list(fails), measured", 1)
        lines = src.split("\n")
        note_i = next(k for k, ln in enumerate(lines) if "本次为 --fast" in ln and "print(" in ln)
        note = lines[note_i]
        verdict_i = next(k for k, ln in enumerate(lines) if VERDICT in ln)
        lines = [ln for k, ln in enumerate(lines) if k != note_i]
        verdict_i2 = next(k for k, ln in enumerate(lines) if VERDICT in ln)
        lines.insert(verdict_i2 + 1, note)
        v4 = "\n".join(lines)
        f1, f2, f3, f4 = judge(moved), judge(v2), judge(v3), judge(v4)
        ok1 = any("之前" in x or "唯一出口" in x for x in f1)
        ok2 = any("continue" in x for x in f2)
        ok3 = any("副本" in x for x in f3)
        ok4 = any("之后" in x for x in f4)
        for label, v in (("①（结论句前移）", ok1), ("②（维度循环塞 continue）", ok2),
                          ("③（传 fails 副本）", ok3), ("④（责任行后移）", ok4)):
            print(f"  负例{label}判红={v}")
        ok = all((ok1, ok2, ok3, ok4))
        print(f"[selftest] {'√ 四个负例都判红' if ok else '× 负例自证未过'}")
        return 0 if ok else 1

    fails = judge(src)
    for f in fails:
        print("×", f)
    if fails:
        return 1
    print("√ 结论句唯一且在有 `if fails` 守卫之后｜`--fast` 免责在前｜维度循环无 `continue`｜`fails` 直传不副本")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
