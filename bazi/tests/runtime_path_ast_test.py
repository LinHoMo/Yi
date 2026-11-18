# -*- utf-8 -*-
"""运行期路径的拼法：只看 `/` 运算链，不看正则（第七百二十二批）。

720／721 两批都在**正则**上摔过：取"代码写过的运行期名字"时，`DISC / "scratch" / "_check_run.log"`
这种分段拼法按整串匹配会漏，按"目录名附近 3 行内的文件名"又会把**不相干的字符串**配成一对
（实测把 `crash_survival_test.py` 里另一句的 `"check_crash.log"` 配给了 `"scratch"`，凭空造出
`scratch/check_crash.log` 这个代码根本不会写的东西）。

本门换成 **AST**：只认 `a / "段" / "文件名"` 这种 `/` 运算链，`/` 两侧都是字符串常量。
这样既不漏分段拼法，也不会把散文里的字符串配成路径。

三条判据：

1. 生产代码（`dev_tools/`、`eval/`）AST 拼出的 (目录段, 文件名) 对，必须全部在登记表里（棘轮）；
2. 同一个文件名不得挂到两个运行期目录（`scratch/x.log` 与 `logs/x.log` 并存＝两处留存分不清，
   读点写错就不报错地读空）——当前实测 **0 对**，登记例外为空；
3. 生产代码用到的运行期目录段集合必须是登记的三个（`cache`／`logs`／`scratch`）——`assets`／`outputs`
   在八字侧只有文档与测试假名，一旦开始真写要同批登记。

负例自证（`--selftest`，只改内存）：① 新增未登记的一对；② 同名挂两个目录；③ 段集合多出一个；
④ 扫描面清空。
"""
from __future__ import annotations

import ast
import io
import sys
from pathlib import Path

if sys.stdout.encoding and sys.stdout.encoding.lower() not in ("utf-8", "utf8"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parents[2]
DIRS = ("assets", "cache", "logs", "outputs", "scratch")
PROD = ("bazi/dev_tools", "bazi/eval")

# 720／721 实测所得：生产代码由 `/` 运算链拼出的运行期路径（7 对）
KNOWN_PAIRS = {
    ("cache", "eval_all.json"),            # corpus_reports / corpus_wiring_report 的取数缓存
    ("logs", "check_crash.log"),           # 716 批的跨次崩栈留档
    ("logs", "reading_events.jsonl"),      # feedback_store / check_feedback 的事件流
    ("scratch", "_check_run.log"),         # 707 批 _Tee 运行日志
    ("scratch", "analyze.json"),           # check.py 的 analyze 产物
    ("scratch", "corpus_reports.txt"),     # 语料报告
    ("scratch", "golden_ming_before.json"),# golden 前的金标准快照
}
KNOWN_SEGMENTS = {"cache", "logs", "scratch"}
KNOWN_DUP: set[str] = set()   # 同名挂两目录：当前 0，登记例外为空


def chains(node: ast.AST) -> list[str]:
    if isinstance(node, ast.BinOp) and isinstance(node.op, (ast.Div,)):
        return chains(node.left) + chains(node.right)
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return [node.value]
    return []


def pairs_of(text: str) -> set[tuple[str, str]]:
    out: set[tuple[str, str]] = set()
    try:
        tree = ast.parse(text)
    except SyntaxError:
        return out
    for n in ast.walk(tree):
        if not isinstance(n, ast.BinOp):
            continue
        parts = chains(n)
        seg = [p for p in parts if p in DIRS]
        names = [p for p in parts if "." in p and p not in DIRS]
        if len(seg) == 1 and len(names) >= 1:
            for name in names:
                out.add((seg[0], name))
    return out


def collect() -> tuple[set[tuple[str, str]], set[str], list[str]]:
    pairs: set[tuple[str, str]] = set()
    segs: set[str] = set()
    files: list[str] = []
    for d in PROD:
        for p in sorted((ROOT / d).rglob("*.py")):
            files.append(p.relative_to(ROOT).as_posix())
            pairs |= pairs_of(io.open(p, encoding="utf-8", errors="replace").read())
    for _, name in pairs:
        pass
    segs = {s for s, _ in pairs}
    return pairs, segs, files


def judge(pairs: set[tuple[str, str]], segs: set[str], n_files: int,
          known=KNOWN_PAIRS, known_seg=None) -> list[str]:
    known_seg = KNOWN_SEGMENTS if known_seg is None else known_seg
    fails = []
    for s, n in sorted(pairs - set(known)):
        fails.append(f"新增运行期路径 `{s}/{n}`：须同批登记（它得真的被代码拼出来、且有人读）")
    for s, n in sorted(set(known) - pairs):
        fails.append(f"登记的运行期路径 `{s}/{n}` 已拼不出来——同批改账")
    by_name: dict[str, set[str]] = {}
    for s, n in pairs:
        by_name.setdefault(n, set()).add(s)
    for n, ss in sorted(by_name.items()):
        if len(ss) > 1 and n not in KNOWN_DUP:
            fails.append(f"同名挂两处：`{n}` 同时出现在 {'、'.join(sorted(ss))}——"
                         f"读点写错就静默读空，要么合一处，要么登记例外")
    for s in sorted(segs - set(known_seg)):
        fails.append(f"生产代码开始用新的运行期目录段 `{s}/`——须同批登记（并说明写什么、谁读）")
    for s in sorted(set(known_seg) - segs):
        fails.append(f"登记的目录段 `{s}/` 已不再被生产代码拼路径——同批改账")
    if n_files == 0:
        fails.append("扫描面为空——0 结果 ≠ 通过")
    return fails


def main() -> int:
    pairs, segs, files = collect()

    if "--selftest" in sys.argv:
        base = judge(pairs, segs, len(files))
        if base:
            print("✗ 正例未过：")
            for f in base:
                print("  ", f)
            return 1
        print(f"  正例：{len(files)} 份生产文件｜{len(pairs)} 对｜段 {sorted(segs)}｜同名跨目录 0")
        f1 = judge(pairs | {("scratch", "zz_new.json")}, segs, len(files))
        f2 = judge(pairs | {("logs", "_check_run.log")}, segs, len(files))
        f3 = judge(pairs, segs | {"assets"}, len(files))
        f4 = judge(set(), set(), 0)
        ok1 = any("新增运行期路径" in x for x in f1)
        ok2 = any("同名挂两处" in x for x in f2)
        ok3 = any("新的运行期目录段" in x for x in f3)
        ok4 = any("扫描面为空" in x for x in f4)
        for label, v in (("①（未登记新对）", ok1), ("②（同名两目录）", ok2),
                          ("③（多出一个段）", ok3), ("④（扫描面清空）", ok4)):
            print(f"  负例{label}判红={v}")
        ok = all((ok1, ok2, ok3, ok4))
        print(f"[selftest] {'√ 四个负例都判红' if ok else '× 负例自证未过'}")
        return 0 if ok else 1

    fails = judge(pairs, segs, len(files))
    for f in fails:
        print("×", f)
    if fails:
        return 1
    print(f"√ 运行期路径拼法：{len(files)} 份生产文件｜{len(pairs)} 对全部登记｜"
          f"段 {sorted(segs)}｜同名跨目录 0")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
