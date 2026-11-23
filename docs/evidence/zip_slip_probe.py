# -*- coding: utf-8 -*-
"""域五/六 zip slip 探针：构造含 ../ 与绝对路径条目的恶意 zip，走与 build_release 相同的
zipfile.extractall 解压到临时目录，记录是否拒绝、是否有文件逃逸出目标目录。"""
import json
import os
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
REPO = Path(__file__).resolve().parents[2]
PY = sys.executable

malicious = [
    ("../evil_traversal.txt", b"escape"),
    ("../../evil_deep.txt", b"escape2"),
    ("normal/inside.txt", b"ok"),
]
if os.name == "nt":
    malicious.append(("C:/Windows/evil_abs.txt", b"abs"))

with tempfile.TemporaryDirectory(prefix="yi_zipslip_") as td:
    zpath = Path(td) / "evil.zip"
    with zipfile.ZipFile(zpath, "w") as zf:
        for arc, data in malicious:
            zi = zipfile.ZipInfo(arc)
            zf.writestr(zi, data)
    extract_root = Path(td) / "extract"
    extract_root.mkdir()
    result = {"entries": [a for a, _ in malicious], "guard": None, "escaped": [], "error": None}
    try:
        with zipfile.ZipFile(zpath) as zf:
            zf.extractall(extract_root)
        result["guard"] = "extractall 未抛错"
    except Exception as exc:
        result["guard"] = f"extractall 拒绝: {type(exc).__name__}: {exc}"
    # 扫描是否有文件落到 extract_root 之外
    for root, _, files in os.walk(td):
        for f in files:
            fp = Path(root) / f
            if fp == zpath:
                continue
            if not str(fp).startswith(str(extract_root)):
                result["escaped"].append(str(fp))

print(json.dumps(result, ensure_ascii=False, indent=2))
(REPO / "scratch/audit-evidence/zip_slip_probe.json").write_text(
    json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
