# -*- utf-8 -*-
"""`scratch/` 是不是真的"可随手清"（第七百一十批）。

707–709 把产物（运行日志、崩栈）都落进 `scratch/`。而 `scratch/` 的规矩是**工作目录**：被 gitignore、
可随手清。于是必须问一句：**有没有谁把它当数据源读？** 一旦有，"可随手清"就是假话。

实测（710）：全仓（除 `scratch/` 自身）**读 `scratch/` 的调用 4 处**，其中 2 处是真读：

| 位置 | 读什么 | 谁写的 |
|---|---|---|
| `bazi/dev_tools/check.py:444` | `scratch/analyze.json` | **同一段代码**的上一行：`run(["scripts/analyze.py", "scratch/chart.json", "-o", "scratch/analyze.json"])` |
| `liuyao/dev_tools/readout_ledger.py:781` | `scratch/_ledger_probe_a.json` | 它自己的自证分支现场写的探针件 |

另 2 处只是**排除**（`"scratch" not in p.parts`），不算读。

结论：两处**都是"同一次运行里先写后读"**，`scratch` 被清掉也能现场重生——所以"可随手清"成立。
但这条成立是**靠配对**：写点用相对路径 `-o scratch/analyze.json`（子进程 cwd=学科根），读点用绝对
`DISC / "scratch" / "analyze.json"`，两边**没有任何地方强制它们同名**。改一边忘了另一边，读点就
`FileNotFoundError`——而那是**崩**，不是一条失败。

判据：
  ① `check.py` 里每个 `scratch/<x>` 读点，必须在同文件里存在同名写点（`-o`／`--out` 参数或 `write_text`）；
  ② 全仓（除 `scratch/` 自身）读 `scratch/` 的调用，必须登记在 `SCRATCH_READERS` 里并写理由；
  ③ 扫描面非零。

负例自证（`--selftest`，只改内存）：① 读点改成没有写点的名字；② 未登记的读方；③ 扫描面清空；
④ 登记的读方在盘上找不到。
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
READERS = {"read_text", "read_bytes", "open", "glob", "rglob", "iterdir"}

# 已登记：读 `scratch/` 的调用（必须写清"谁写的这个文件"）
SCRATCH_READERS = {
    ("bazi/dev_tools/check.py", "analyze.json"):
        "同一段代码上一行的 `scripts/analyze.py … -o scratch/analyze.json` 现场写出；"
        "读点用绝对路径、写点用相对 cwd 路径，靠这份登记把它们绑在一起",
    ("liuyao/dev_tools/readout_ledger.py", "_ledger_probe_a.json"):
        "它自己的自证分支现场写的探针件（本文件内先写后读），跨科只读",
}


def _read_targets(path: Path) -> list[tuple[int, str, str]]:
    """返回 (行, 文件名, 片段)：从 `scratch` 读文件的调用。"""
    src = path.read_text(encoding="utf-8", errors="replace")
    tree = ast.parse(src)
    lines = src.splitlines()
    out = []
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        f = node.func
        name = f.attr if isinstance(f, ast.Attribute) else getattr(f, "id", "")
        if name not in READERS:
            continue
        seg = "\n".join(lines[node.lineno - 1:(node.end_lineno or node.lineno)])
        if "scratch" not in seg:
            continue
        if name == "open" and re.search(r"['\"]w", seg):
            continue
        m = re.search(r'scratch["\s/,]*([A-Za-z0-9_.\-]+\.(?:json|txt|log|md))', seg)
        if not m:
            continue
        item = (node.lineno, m.group(1), seg.replace("\n", " ")[:110])
        if item not in out:
            out.append(item)
    return out


def _write_names(path: Path) -> set[str]:
    src = path.read_text(encoding="utf-8", errors="replace")
    tree = ast.parse(src)
    lines = src.splitlines()
    names: set[str] = set()
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        seg = "\n".join(lines[node.lineno - 1:(node.end_lineno or node.lineno)])
        if "scratch" not in seg:
            continue
        for m in re.finditer(r'scratch/([A-Za-z0-9_.\-]+\.(?:json|txt|log|md))', seg):
            names.add(m.group(1))
    return names


def scan() -> dict[str, list[tuple[int, str, str]]]:
    out = {}
    for p in sorted(ROOT.rglob("*.py")):
        if "scratch" in p.parts or ".git" in p.parts:
            continue
        try:
            tg = _read_targets(p)
        except SyntaxError:
            continue
        if tg:
            out[p.relative_to(ROOT).as_posix()] = tg
    return out


def check(reads: dict[str, list[tuple[int, str, str]]], registry: dict[tuple[str, str], str],
          writes: dict[str, set[str]] | None = None) -> tuple[list[str], dict]:
    writes = writes or {}
    fails: list[str] = []
    n = 0
    for rel, items in sorted(reads.items()):
        for line, name, seg in items:
            n += 1
            if rel not in writes:
                writes[rel] = _write_names(ROOT / rel)
            if name not in writes[rel]:
                fails.append(f"`{rel}:{line}` 读 `scratch/{name}`，但本文件里**没有**写同名文件——"
                             f"`scratch` 一清就 FileNotFoundError（那是崩，不是失败）")
            if (rel, name) not in registry:
                fails.append(f"`{rel}:{line}` 读 `scratch/{name}` 未登记——`scratch` 是工作目录，"
                             f"谁读它必须写清'谁写的这个文件'")
    for rel, name in sorted(registry):
        if not (ROOT / rel).is_file():
            fails.append(f"登记的读方 `{rel}` 不在盘——删了就同批删这条登记")
    if n == 0:
        fails.append("一处 `scratch` 读点都没扫到——0 结果 ≠ 通过")
    return fails, {"n": n, "files": len(reads)}


def main() -> int:
    reads = scan()
    if "--selftest" in sys.argv:
        f0, info = check(reads, SCRATCH_READERS)
        if f0:
            print("✗ 正例未过：")
            for f in f0:
                print("  ", f)
            return 1
        print(f"  正例：{info['files']} 份文件、{info['n']} 处读 `scratch`，全部有同名写点且在册")
        fake_rename = {"bazi/dev_tools/check.py": [(444, "analyze2.json", "…")]}
        f1, _ = check(fake_rename, SCRATCH_READERS, {"bazi/dev_tools/check.py": {"chart.json", "analyze.json"}})
        ok1 = any("没有**写同名文件" in x for x in f1)
        f2, _ = check({"x/" + "reader.py": [(1, "analyze.json", "…")]}, SCRATCH_READERS,
                      {"x/reader.py": {"analyze.json"}})
        ok2 = any("未登记" in x for x in f2)
        f3, _ = check({}, SCRATCH_READERS)
        ok3 = any("0 结果 ≠ 通过" in x for x in f3)
        f4, _ = check(reads, {**SCRATCH_READERS, ("bazi/" + "gone.py", "analyze.json"): "幽灵"})
        ok4 = any("不在盘" in x for x in f4)
        for label, v in (("①（读点没有同名写点）", ok1), ("②（未登记的读方）", ok2),
                          ("③（扫描面清空）", ok3), ("④（幽灵登记）", ok4)):
            print(f"  负例{label}判红={v}，点名={v}")
        ok = all((ok1, ok2, ok3, ok4))
        print(f"[selftest] {'√ 四个负例都判红' if ok else '× 负例自证未过'}")
        return 0 if ok else 1

    fails, info = check(reads, SCRATCH_READERS)
    for f in fails:
        print("×", f)
    if fails:
        return 1
    print(f"√ `scratch` 依赖面：{info['files']} 份文件、{info['n']} 处读点，全部"
          f"「同一次运行里先写后读」且在册——`scratch` 真的可以随手清")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
