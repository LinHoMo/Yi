# -*- utf-8 -*-
"""运行期文件有没有人读（第七百二十三批）。

722 批钉住了"代码拼出哪些运行期路径"。这一批问下一步：**拼出来的那些，谁在读？**

只写不读的文件不会喊。它每次跑都被写一遍、没人消费，写坏了也不会有任何门看见——
`scratch/golden_ming_before.json` 就是一件：`golden.py` 把快照交给 `out=OUT` 写盘，
全仓**没有任何读点**（只在注释与登记表里被提到）。这不是缺陷，但必须**现形**并写明为什么留着，
否则下次有人以为它在被校验。

两个探测口（缺一个就会漏）：

1. **变量追踪**：`P = DISC / "logs" / "x.log"` 之后 `P.read_text()` —— 读的那行不含文件名；
2. **直读**：`(DISC / "scratch" / "analyze.json").read_text()` —— 这一行同时含文件名与读法，
   但没有赋值可追。

判据：

1. 每对登记路径要么有读点（登记的文件逐项仍在读），要么在 `WRITE_ONLY` 里且**写明理由**；
2. 新增读方文件要同批登记（读点棘轮：掉一个判红、多一个也判红）；
3. 扫描面非零。

负例自证（`--selftest`，只改内存）：① 只写件未登记；② 读点消失；③ 只写登记没写理由；④ 扫描面清空。
"""
from __future__ import annotations

import ast
import io
import re
import sys
from pathlib import Path

if sys.stdout.encoding and sys.stdout.encoding.lower() not in ("utf-8", "utf8"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parents[2]
DIRS = {"assets", "cache", "logs", "outputs", "scratch"}
READ = re.compile(r"read_text|read_bytes|open\(.{0,40}[\"']r|json\.load|is_file|exists\(|glob\(|stat\(")

# 读点登记（723 实测：谁读这份文件）
KNOWN_READERS = {
    ("cache", "eval_all.json"): {"bazi/dev_tools/corpus_reports.py", "bazi/dev_tools/corpus_wiring_report.py"},
    ("logs", "check_crash.log"): {"bazi/dev_tools/check.py", "bazi/tests/crash_survival_test.py"},
    ("logs", "reading_events.jsonl"): {"bazi/dev_tools/check_feedback.py", "bazi/dev_tools/feedback_store.py"},
    ("scratch", "_check_crash.txt"): {"bazi/tests/crash_survival_test.py", "bazi/tests/run_log_identity_test.py"},
    ("scratch", "_check_run.log"): {"bazi/tests/run_log_identity_test.py"},
    ("scratch", "analyze.json"): {"bazi/dev_tools/check.py"},
    ("scratch", "corpus_reports.txt"): {"bazi/dev_tools/check.py", "bazi/dev_tools/corpus_wiring_report.py"},
}

# 只写不读（保留有理由）
WRITE_ONLY = {
    ("scratch", "golden_ming_before.json"):
        "603 批落盘的措辞快照，供人比对用；全仓无读点，`golden.py` 每次覆盖写。"
        "留着是因为它能在事后人工对照，不是门的一部分。",
}


def seg(node: ast.AST) -> list[str]:
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Div):
        return seg(node.left) + seg(node.right)
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return [node.value]
    return []


def pair_of(parts: list[str]) -> tuple[str, str] | None:
    d = [p for p in parts if p in DIRS]
    nm = [p for p in parts if "." in p and p not in DIRS]
    if len(d) == 1 and len(nm) == 1:
        return (d[0], nm[0])
    return None


def readers_of(src: str, rel: str, out: dict[tuple[str, str], set[str]]) -> None:
    lines = src.splitlines()
    try:
        tree = ast.parse(src)
    except SyntaxError:
        return
    # ① 变量追踪
    var2pair: dict[str, tuple[str, str]] = {}
    for n in ast.walk(tree):
        tg = val = None
        if isinstance(n, ast.Assign) and len(n.targets) == 1 and isinstance(n.targets[0], ast.Name):
            tg, val = n.targets[0].id, n.value
        elif isinstance(n, ast.AnnAssign) and isinstance(n.target, ast.Name) and n.value is not None:
            tg, val = n.target.id, n.value
        if tg is None:
            continue
        p = pair_of(seg(val))
        if p:
            var2pair[tg] = p
    for n in ast.walk(tree):
        if isinstance(n, ast.Name) and n.id in var2pair:
            if READ.search(lines[n.lineno - 1]):
                out.setdefault(var2pair[n.id], set()).add(rel)
    # ② 直读（`/` 链后面直接跟读法）
    for n in ast.walk(tree):
        if isinstance(n, ast.Attribute) and isinstance(n.value, ast.BinOp):
            p = pair_of(seg(n.value))
            if p and n.attr in ("read_text", "read_bytes", "is_file", "exists", "stat"):
                out.setdefault(p, set()).add(rel)


def collect() -> tuple[dict[tuple[str, str], set[str], ], int]:
    found: dict[tuple[str, str], set[str]] = {}
    files = 0
    for p in sorted((ROOT / "bazi").rglob("*.py")):
        if "scratch" in p.parts:
            continue
        files += 1
        rel = p.relative_to(ROOT).as_posix()
        readers_of(io.open(p, encoding="utf-8", errors="replace").read(), rel, found)
    return found, files


def judge(found: dict, n_files: int, known=KNOWN_READERS, wo=None) -> list[str]:
    wo = WRITE_ONLY if wo is None else wo
    fails = []
    for pair, files in sorted(known.items()):
        got = found.get(pair, set())
        for f in sorted(files - got):
            fails.append(f"读点消失：`{pair[0]}/{pair[1]}` 的读方 {f} 里读不到了——要么补回读，要么同批改账")
        for f in sorted(got - files):
            fails.append(f"新增读方 {f} 读 `{pair[0]}/{pair[1]}`——同批登记（读点清单也是棘轮）")
    for pair in sorted(set(found) - set(known) - set(wo)):
        fails.append(f"`{pair[0]}/{pair[1]}` 有读点却没登记——同批登记")
    for pair, reason in sorted(wo.items()):
        if pair in found:
            fails.append(f"`{pair[0]}/{pair[1]}` 登记为只写，可现在有读点了——同批改账")
        if not (reason or "").strip():
            fails.append(f"只写件 `{pair[0]}/{pair[1]}` 没写理由——留着必须说得清为什么")
    if n_files == 0:
        fails.append("扫描面为空——0 结果 ≠ 通过")
    return fails


def main() -> int:
    found, n_files = collect()

    if "--selftest" in sys.argv:
        base = judge(found, n_files)
        if base:
            print("✗ 正例未过：")
            for f in base:
                print("  ", f)
            return 1
        print(f"  正例：{n_files} 份文件｜有读点 {len(found)} 对｜只写 {len(WRITE_ONLY)} 件（有理由）")
        f1 = judge(found | {("scratch", "zz_only.json"): set()}, n_files)
        f2 = judge({k: (v - {sorted(v)[0]} if v else v) for k, v in found.items()}, n_files)
        f3 = judge(found, n_files, wo={("scratch", "zz_only.json"): "  "})
        f4 = judge({}, 0)
        ok1 = any("有读点却没登记" in x for x in f1)
        ok2 = any("读点消失" in x for x in f2)
        ok3 = any("没写理由" in x for x in f3)
        ok4 = any("扫描面为空" in x for x in f4)
        for label, v in (("①（只写件未登记）", ok1), ("②（读点消失）", ok2),
                          ("③（只写登记无理由）", ok3), ("④（扫描面清空）", ok4)):
            print(f"  负例{label}判红={v}")
        ok = all((ok1, ok2, ok3, ok4))
        print(f"[selftest] {'√ 四个负例都判红' if ok else '× 负例自证未过'}")
        return 0 if ok else 1

    fails = judge(found, n_files)
    for f in fails:
        print("×", f)
    if fails:
        return 1
    print(f"√ 运行期读点：{n_files} 份文件｜{len(found)} 对有读点（登记相符）｜"
          f"只写 {len(WRITE_ONLY)} 件（写明理由）")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
