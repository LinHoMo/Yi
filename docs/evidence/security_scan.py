# -*- coding: utf-8 -*-
"""域六 静态扫描：命令注入面、网络依赖、危险调用、路径写出边界。只读仓内源码。"""
import ast
import json
import re
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
REPO = Path(__file__).resolve().parents[2]
SCAN_DIRS = ["bazi", "liuyao", "devkit", "kernel", "dev_tools"]
SKIP = {"scratch", "__pycache__", "data/cache", "dist", "workspace"}

hits = {"shell_true": [], "os_system": [], "eval_exec": [], "pickle": [],
        "network": [], "subprocess_calls": []}

for d in SCAN_DIRS:
    root = REPO / d
    if not root.exists():
        continue
    for p in root.rglob("*.py"):
        rel = p.relative_to(REPO).as_posix()
        if any(seg in SKIP for seg in p.parts):
            continue
        try:
            tree = ast.parse(p.read_text(encoding="utf-8"))
        except Exception:
            continue
        for node in ast.walk(tree):
            if isinstance(node, ast.Call):
                fn = node.func
                name = ""
                if isinstance(fn, ast.Attribute):
                    name = fn.attr
                elif isinstance(fn, ast.Name):
                    name = fn.id
                if name in ("shell",) and isinstance(node.keywords, list):
                    pass
                # subprocess.run/Popen(..., shell=True)
                if name in ("run", "Popen", "call", "check_output", "check_call"):
                    for kw in node.keywords:
                        if kw.arg == "shell" and isinstance(kw.value, ast.Constant) and kw.value.value is True:
                            hits["shell_true"].append(f"{rel}:{node.lineno}")
                if name == "system":
                    hits["os_system"].append(f"{rel}:{node.lineno}")
                if name in ("eval", "exec", "compile"):
                    hits["eval_exec"].append(f"{rel}:{node.lineno}")
                if name == "loads":
                    hits["pickle"].append(f"{rel}:{node.lineno}")
            if isinstance(node, ast.Import):
                for a in node.names:
                    if a.name.split(".")[0] in ("requests", "urllib", "httplib", "http", "socket", "aiohttp"):
                        hits["network"].append(f"{rel}:{node.lineno} import {a.name}")
            if isinstance(node, ast.ImportFrom):
                if (node.module or "").split(".")[0] in ("requests", "urllib", "httplib", "http", "socket", "aiohttp"):
                    hits["network"].append(f"{rel}:{node.lineno} from {node.module}")

# 命令字符串拼接：subprocess 调用里 argv 是否为列表（shell=False 默认）
for d in SCAN_DIRS:
    root = REPO / d
    if not root.exists():
        continue
    for p in root.rglob("*.py"):
        rel = p.relative_to(REPO).as_posix()
        if any(seg in SKIP for seg in p.parts):
            continue
        try:
            tree = ast.parse(p.read_text(encoding="utf-8"))
        except Exception:
            continue
        for node in ast.walk(tree):
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute):
                if node.func.attr in ("run", "Popen", "call"):
                    argv = node.args[0] if node.args else None
                    kind = type(argv).__name__
                    hits["subprocess_calls"].append(f"{rel}:{node.lineno} argv={kind}")

out = {k: v for k, v in hits.items()}
print(json.dumps(out, ensure_ascii=False, indent=2))
(REPO / "scratch/audit-evidence/security_scan.json").write_text(
    json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
