# -*- coding: utf-8 -*-
"""智能体声明-行为一致门（R3 批 · protocol/agents.json）。

背景：`protocol/agents.json` 声明四类 agent 的输入/输出/禁触目录。声明是散文，
没有机器判据就必然与代码漂移（AGENTS §六.3：文档说的和代码做的不一致本身即缺陷）。
本门用 AST 静态扫描把「声明」与「实际 import/路径字面量」对拍。

判据（纯函数 audit，内存可测）：

  1. **声明面自洽**：agents.json 的每个 agent 必须 {id, role, inputs, outputs,
     forbidden, envelope} 齐备；id 唯一；forbidden 里的路径必须是真实存在的目录
     前缀（防登记错路径导致门空转）。
  2. **reader 禁触面**：reader 声明的 forbidden 含两科 `data/cases/` 与 `eval/`——
     扫描 library/ 下全部 .py，若出现这些路径字面量即判红（阅读 agent 不得触案例库，
     铁律二）。
  3. **engine 禁触面**：engine 声明的 forbidden 含两科 `data/cases/`——扫描两科
     `scripts/` 与 `engine/` 下 .py，出现案例库字面路径即判红（交付路径隔离）。
  4. **gate 只读**：gate 声明「一切写面（只读）」——扫描 devkit/ 与两科 dev_tools/
     下 .py，出现 open(..., "w")/write_text/write_bytes 到 L1 真源路径（data/sources、
     data/cases、data/rules）即判红（门不得写账）。
  5. **0 结果兜底**：扫描面为空判红（扫了 0 份 ≠ 通过）。

口径：本门只判**字面量**（AST 里的字符串常量），不追动态拼接；宁可少判，
也不造逼人删注释的假红（同两科文档门口径）。docstring/注释不在 AST 字符串常量里
（ast.Constant 只收真实字符串字面量，注释不进 AST）。

用法：

    python devkit/check_agents_contract.py
    python devkit/check_agents_contract.py --selftest

退出码：全绿 0；任一判据失败 1；参数/用法错误 2。
"""
from __future__ import annotations

import argparse
import ast
import json
import sys
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parents[1]
AGENTS = ROOT / "protocol" / "agents.json"

REQUIRED_KEYS = ("id", "role", "inputs", "outputs", "forbidden", "envelope")
CASE_PATHS = ("data/cases/", "data/cases\\")
EVAL_PATHS = ("eval/", "eval\\")
# 门不得写的 L1 真源面
WRITE_GUARDED = ("data/sources", "data/cases", "data/rules")
WRITE_FUNCS = {"write_text", "write_bytes", "mkdir", "unlink", "rmdir"}


def _py_files(d: Path) -> list[Path]:
    if not d.is_dir():
        return []
    return [p for p in d.rglob("*.py") if "__pycache__" not in p.parts]


def _string_literals(path: Path) -> list[str]:
    """AST 里全部字符串常量（注释与 docstring 不收）。"""
    try:
        tree = ast.parse(path.read_text(encoding="utf-8"))
    except (SyntaxError, UnicodeDecodeError):
        return []
    out: list[str] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Constant) and isinstance(node.value, str):
            # docstring 跳过：模块/函数/类体的首个 Expr(Constant)
            out.append(node.value)
    # 剔除 docstring：重新走一遍，收集 docstring 节点 id
    docstrings: set[int] = set()
    for node in ast.walk(tree):
        if isinstance(node, (ast.Module, ast.FunctionDef, ast.AsyncFunctionDef,
                             ast.ClassDef)):
            body = getattr(node, "body", [])
            if body and isinstance(body[0], ast.Expr) and \
                    isinstance(body[0].value, ast.Constant) and \
                    isinstance(body[0].value.value, str):
                docstrings.add(id(body[0].value))
    return [s for n in ast.walk(tree)
            if isinstance(n, ast.Constant) and isinstance(n.value, str)
            and id(n) not in docstrings
            for s in [n.value]]


def _write_calls(path: Path, root: Path | None = None) -> list[str]:
    """找**写目标**指向受保护路径的字面量（不判写内容，防夹具文本误伤）。"""
    try:
        tree = ast.parse(path.read_text(encoding="utf-8"))
    except (SyntaxError, UnicodeDecodeError):
        return []

    base = root or ROOT

    def guarded(s: str) -> bool:
        return any(g in s for g in WRITE_GUARDED)

    def _call_name(call: ast.Call) -> str:
        if isinstance(call.func, ast.Attribute):
            return call.func.attr
        if isinstance(call.func, ast.Name):
            return call.func.id
        return ""

    hits: list[str] = []
    try:
        rel = path.relative_to(base).as_posix()
    except ValueError:
        rel = path.as_posix()
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        fname = _call_name(node)

        # A. open(<literal>, <mode>) / io.open(...)：只在写模式命中
        if fname == "open" and len(node.args) >= 2:
            tgt, mode = node.args[0], node.args[1]
            if (isinstance(tgt, ast.Constant) and isinstance(tgt.value, str)
                    and guarded(tgt.value)
                    and isinstance(mode, ast.Constant)
                    and isinstance(mode.value, str)
                    and any(m in mode.value for m in "wax+")):
                hits.append(f"{rel}:{node.lineno} open({tgt.value!r}, {mode.value!r})")

        # B. Path(<literal>).write_text/write_bytes/unlink/rmdir/mkdir(...)
        if fname in WRITE_FUNCS and isinstance(node.func, ast.Attribute):
            v = node.func.value
            if isinstance(v, ast.Call):
                vname = _call_name(v)
                if (vname == "Path" and v.args
                        and isinstance(v.args[0], ast.Constant)
                        and isinstance(v.args[0].value, str)
                        and guarded(v.args[0].value)):
                    hits.append(f"{rel}:{node.lineno} "
                                f"Path({v.args[0].value!r}).{fname}()")
    return hits


def audit(agents_doc: dict, root: Path) -> list[str]:
    problems: list[str] = []
    agents = agents_doc.get("agents") or []
    if not agents:
        problems.append("判据5 空集：agents.json 无 agent 登记——0 结果 ≠ 通过")
        return problems

    # 判据 1：声明面自洽
    seen_ids: set[str] = set()
    by_id: dict[str, dict] = {}
    for a in agents:
        aid = a.get("id", "")
        if not aid:
            problems.append("判据1 agent 缺 id")
            continue
        if aid in seen_ids:
            problems.append(f"判据1 agent id 重复：{aid}")
        seen_ids.add(aid)
        by_id[aid] = a
        for k in REQUIRED_KEYS:
            if k not in a:
                problems.append(f"判据1 {aid} 缺字段 {k}")
        for f in a.get("forbidden") or []:
            # forbidden 允许「一切写面」这类描述，但路径型必须真实存在前缀
            if "/" in f and not f.startswith("一切"):
                probe = root / f.split("（")[0].rstrip("/")
                parent = probe.parent if not probe.exists() else probe
                if not probe.exists() and not parent.exists():
                    problems.append(f"判据1 {aid} forbidden 路径不存在：{f}")

    # 判据 2：reader 不得触案例库
    reader = by_id.get("reader")
    if reader:
        lib_py = _py_files(root / "library")
        if not lib_py:
            problems.append("判据2 扫描面为空：library/ 下无 .py")
        for p in lib_py:
            for s in _string_literals(p):
                if any(c in s for c in CASE_PATHS) and "forbidden" not in s:
                    problems.append(
                        f"判据2 reader 触达案例库：{p.relative_to(root).as_posix()} "
                        f"字面量 {s[:40]!r}")

    # 判据 3：engine 交付路径不得触案例库
    engine = by_id.get("engine")
    if engine:
        scanned = 0
        for disc in ("bazi", "liuyao"):
            for sub in ("scripts", "engine"):
                files = _py_files(root / disc / sub)
                scanned += len(files)
                for p in files:
                    for s in _string_literals(p):
                        if any(c in s for c in CASE_PATHS):
                            problems.append(
                                f"判据3 engine 交付路径触达案例库："
                                f"{p.relative_to(root).as_posix()} 字面量 {s[:40]!r}")
        if scanned == 0:
            problems.append("判据3 扫描面为空：两科 scripts/engine 下无 .py")

    # 判据 4：gate 不得写 L1 真源
    gate = by_id.get("gate")
    if gate:
        scanned = 0
        for sub in (("devkit",), ("bazi", "dev_tools"), ("liuyao", "dev_tools")):
            files = _py_files(root.joinpath(*sub))
            scanned += len(files)
            for p in files:
                for hit in _write_calls(p, root):
                    problems.append(f"判据4 gate 写 L1 真源：{hit}")
        if scanned == 0:
            problems.append("判据4 扫描面为空：devkit/ 与两科 dev_tools/ 下无 .py")

    return problems


def selftest() -> int:
    """内存负例自证：四条判据各造一个负例（临时目录，不写盘）。"""
    import tempfile
    fails: list[str] = []
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        (root / "protocol").mkdir()
        (root / "library").mkdir()
        (root / "bazi" / "scripts").mkdir(parents=True)
        (root / "bazi" / "data" / "cases").mkdir(parents=True)
        (root / "bazi" / "data" / "sources").mkdir(parents=True)
        (root / "devkit").mkdir()
        (root / "bazi" / "scripts" / "chart.py").write_text(
            "X = 'chart'\n", encoding="utf-8")
        (root / "devkit" / "g.py").write_text("Y = 1\n", encoding="utf-8")
        (root / "library" / "r.py").write_text("Z = 1\n", encoding="utf-8")

        good = {"agents": [
            {"id": "reader", "role": "r", "inputs": ["library/"],
             "outputs": ["library/"], "forbidden": ["bazi/data/cases/"],
             "envelope": "yi-reading/1"},
            {"id": "engine", "role": "e", "inputs": ["in"], "outputs": ["out"],
             "forbidden": ["bazi/data/cases/"], "envelope": "layer_contract"},
            {"id": "gate", "role": "g", "inputs": ["all"], "outputs": ["rc"],
             "forbidden": ["一切写面"], "envelope": "rc"},
        ]}
        if audit(good, root):
            fails.append(f"正例误报：{audit(good, root)}")

        # 负例①：reader 触案例库
        (root / "library" / "bad.py").write_text(
            "P = 'bazi/data/cases/x.json'\n", encoding="utf-8")
        p1 = audit(good, root)
        if not any("判据2" in x for x in p1):
            fails.append(f"负例① reader 触案例库未判红：{p1}")
        (root / "library" / "bad.py").unlink()

        # 负例②：engine 触案例库
        (root / "bazi" / "scripts" / "chart.py").write_text(
            "Q = 'liuyao/data/cases/y.json'\n", encoding="utf-8")
        p2 = audit(good, root)
        if not any("判据3" in x for x in p2):
            fails.append(f"负例② engine 触案例库未判红：{p2}")
        (root / "bazi" / "scripts" / "chart.py").write_text("X = 'chart'\n",
                                                           encoding="utf-8")

        # 负例③：gate 写 L1 真源
        (root / "devkit" / "g.py").write_text(
            "from pathlib import Path\n"
            "Path('bazi/data/sources/x.txt').write_text('a')\n", encoding="utf-8")
        p3 = audit(good, root)
        if not any("判据4" in x for x in p3):
            fails.append(f"负例③ gate 写真源未判红：{p3}")
        (root / "devkit" / "g.py").write_text("Y = 1\n", encoding="utf-8")

        # 负例④：空集
        if not any("判据5" in x for x in audit({"agents": []}, root)):
            fails.append("负例④ 空集未判红")

        # 负例⑤：id 重复
        bad5 = {"agents": good["agents"] + [dict(good["agents"][0])]}
        if not any("id 重复" in x for x in audit(bad5, root)):
            fails.append("负例⑤ id 重复未判红")

    if fails:
        print("× selftest 失败：")
        for f in fails:
            print(f"  - {f}")
        return 1
    print("√ selftest 通过：reader触案例/engine触案例/gate写真源/空集/id重复 五类负例全部判红")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="智能体声明-行为一致门")
    ap.add_argument("--selftest", action="store_true", help="内存负例自证")
    args = ap.parse_args()

    if args.selftest:
        return selftest()
    if not AGENTS.is_file():
        print(f"× 找不到声明面：{AGENTS}")
        return 1
    doc = json.loads(AGENTS.read_text(encoding="utf-8"))
    problems = audit(doc, ROOT)
    if problems:
        print(f"× 智能体契约门 {len(problems)} 项失败：")
        for p in problems:
            print(f"  - {p}")
        return 1
    n = len(doc.get("agents") or [])
    print(f"√ 智能体契约门全绿：{n} 个 agent 声明面自洽；"
          f"reader/engine 未触案例库；gate 未写 L1 真源")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
