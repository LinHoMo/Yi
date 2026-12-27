# -*- coding: utf-8 -*-
"""自检夹具落点。跨科只读，两科及共享门的负例须隔离，源码目录不留历史夹具。"""
from __future__ import annotations

import argparse
import ast
import sys
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parents[2]
DIRS = ("bazi/dev_tools", "liuyao/dev_tools", "devkit/shared")
GATES = ("check_case_isolation.py", "check_doc_refs.py", "check_source_readings.py")
OLD_NAMES = {"_selftest_deadref.md", "_selftest_deadref.json",
             "_selftest_isolation_core_leak.py", "_selftest_isolation_leak.py",
             "_selftest_fake_reference.md", "_selftest_multi_source.md", "_selftest_wikitext_source.md",
             "_selftest_ellipsis_quote.md", "_selftest_fake_source_refs.py", "probe_house_tmp.py"}


def inspect_module(source: str, name: str) -> list[str]:
    """查固定名落点的根变量，兼顾先构造目录再拼文件名的写法。"""
    tree = ast.parse(source)
    roots = {"ROOT", "DISC", "SCRIPTS", "EVAL", "REF_DIR", "SRC_DIR"}
    problems = []
    if name in GATES:
        tests = [node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name == "selftest"]
        if not tests or not any(isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
                                and node.func.attr == "TemporaryDirectory" for node in ast.walk(tests[0])):
            problems.append("自检缺少独立临时目录")
    for line in sorted((n for n in ast.walk(tree) if isinstance(n, ast.Assign)), key=lambda n: n.lineno):
        value = line.value
        if not isinstance(value, ast.BinOp) or not isinstance(value.op, ast.Div):
            continue
        if not any(isinstance(n, ast.Name) and n.id in roots for n in ast.walk(value)):
            continue
        roots.update(t.id for t in line.targets if isinstance(t, ast.Name))
        for token in ast.walk(value):
            if isinstance(token, ast.Constant) and isinstance(token.value, str) and token.value.startswith("_selftest_"):
                problems.append(f"第 {line.lineno} 行固定名夹具直接落在学科目录 {token.value}")
    return problems


def check(root: Path) -> list[str]:
    problems = []
    for folder in DIRS:
        path = root / folder
        for name in GATES:
            if folder == "devkit/shared" and name == "check_source_readings.py":
                continue
            if not (path / name).is_file():
                problems.append(f"缺少扫描目标 {folder}/{name}")
        if folder == "devkit/shared":
            for subject in ("bazi", "liuyao"):
                variant = path / "variants" / f"check_source_readings.{subject}.py"
                try:
                    code = variant.read_text(encoding="utf-8")
                except OSError as exc:
                    problems.append(f"无法读取扫描目标 {variant.relative_to(root)} {exc}")
                    continue
                problems.extend(f"{variant.name} {error}" for error in inspect_module(code, "check_source_readings.py"))
        for module in path.glob("*.py"):
            try:
                source = module.read_text(encoding="utf-8")
            except OSError as exc:
                problems.append(f"无法读取扫描目标 {module.relative_to(root)} {exc}")
                continue
            if module.name in GATES or "_selftest_" in source:
                problems.extend(f"{folder}/{module.name} {error}" for error in inspect_module(source, module.name))
    for subject in ("bazi", "liuyao"):
        for folder in ("core", "scripts", "references", "data/rules"):
            for file in (root / subject / folder).rglob("*"):
                if file.name in OLD_NAMES:
                    problems.append(f"盘上残留 {file.relative_to(root)}")
    return problems


def selftest() -> None:
    import tempfile
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        missing = check(root)
        assert any("缺少扫描目标" in p for p in missing)
        assert any("无法读取扫描目标" in p and "check_source_readings.bazi.py" in p for p in missing)
        folder = root / "bazi" / "core"
        folder.mkdir(parents=True)
        (folder / "_selftest_isolation_core_leak.py").touch()
        assert any("盘上残留" in p for p in check(root))
    assert inspect_module("def selftest(): pass", GATES[0])
    assert inspect_module('bad = DISC / "core" / "_selftest_x.py"', "probe.py")
    assert inspect_module('base = DISC / "references"\nbad = base / "_selftest_x.md"', "probe.py")
    print("√ 空扫描、残留、缺临时目录和两种真源写入负例均判红")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--selftest", action="store_true", help="先验证缺件、残留与目录写入负例")
    if parser.parse_args().selftest:
        selftest()
    problems = check(ROOT)
    for item in problems:
        print("×", item)
    if problems:
        return 1
    print("√ 文档、书证与案例隔离门均使用独立临时目录，学科树无旧夹具残留")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
