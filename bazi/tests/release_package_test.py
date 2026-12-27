# -*- coding: utf-8 -*-
"""发布包生成器接线测试（第七百九十一批·阶段 D 之一）。

只通过 subprocess 调 `python devkit/build_release.py`：测试自身不写盘，
写盘逻辑全部在生成器内。本文件在 `tests/` 豁免面内，仍保持零写操作字面量，
避免触发 bazi 写入点台账门的任何静态扫描。

覆盖：
  · `--selftest` rc=0，输出含可核字样（两次构建 sha256 相同／排除面生效／manifest 含 revision）；
  · 真实 `both` 构建产出两个 zip 与 manifest；manifest 的 files 清单与 zip 内实际文件
    逐项相符（sha256、字节数），且 zip 内不存在排除面路径；
  · 两个 zip 各带根目录法律件 `LICENSE` / `NOTICE.md`，字节与根目录逐字节一致。
"""
from __future__ import annotations

import hashlib
import json
import subprocess
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BUILDER = ROOT / "devkit" / "build_release.py"

# 与生成器 EXCLUDED_PREFIXES／EXCLUDED_FILES 同口径的回核片段。
EXCLUDED_PATTERNS = (
    "data/cases/",
    "data/cache/",
    "data/feedback/",
    "data/sources/",
    "/scratch/",
    "/logs/",
    "/tests/",
    "/dev_tools/",
    "/eval/",
    "case_library.md",
    "test_seal.json",
    "pattern_book_cases.json",
    "case_quote_exempt.json",
    "expected",
    ".git",
    "__pycache__",
    ".pyc",
)


def _run_builder(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, str(BUILDER), *args],
        cwd=str(ROOT), capture_output=True, text=True,
        encoding="utf-8", errors="replace",
    )


def test_selftest_passes_with_reproducibility_evidence() -> None:
    r = _run_builder("--selftest")
    assert r.returncode == 0, r.stderr + r.stdout
    assert "两次构建 sha256 相同" in r.stdout
    assert "排除面生效" in r.stdout
    assert "manifest 含 revision" in r.stdout


def test_real_build_manifest_matches_zips(tmp_path: Path) -> None:
    out = tmp_path / "release"
    # tmp_path 在仓外；默认 --out 限仓内，临时目录构建须显式 --allow-outside。
    r = _run_builder("--subject", "both", "--out", str(out), "--allow-outside")
    assert r.returncode == 0, r.stderr + r.stdout

    manifest_path = out / "manifest.json"
    assert manifest_path.is_file()
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))

    assert manifest["schema"] == "yi-release-manifest/1"
    rev = manifest["revision"]
    assert len(rev["full"]) == 40
    assert rev["short"] == rev["full"][:12]

    zip_by_subject = {z["subject"]: out / z["name"] for z in manifest["zips"]}
    assert set(zip_by_subject) == {"bazi", "liuyao"}
    assert len(list(out.glob("*.zip"))) == 2

    opened = {subject: zipfile.ZipFile(path) for subject, path in zip_by_subject.items()}
    try:
        for record in manifest["files"]:
            # 学科归属按 arc 前缀（根法律件 path 为根相对名，无学科段）。
            subject = record["arc"].split("/", 1)[0].removesuffix("-skill")
            arc = opened[subject]
            arcname = record.get("arc", record["path"])
            assert arcname in arc.namelist(), arcname
            raw = arc.read(arcname)
            assert hashlib.sha256(raw).hexdigest() == record["sha256"], arcname
            assert len(raw) == record["bytes"], arcname
            for bad in EXCLUDED_PATTERNS:
                assert bad not in record["path"], record["path"]
                assert bad not in arcname, arcname
        for arc in opened.values():
            for name in arc.namelist():
                for bad in EXCLUDED_PATTERNS:
                    assert bad not in name, name
    finally:
        for arc in opened.values():
            arc.close()

    # 两个 zip 各带 LICENSE / NOTICE.md，且与根目录逐字节一致。
    for subject, path in zip_by_subject.items():
        with zipfile.ZipFile(path) as arc:
            names = set(arc.namelist())
            for legal in ("LICENSE", "NOTICE.md"):
                arcname = f"{subject}-skill/{legal}"
                assert arcname in names, arcname
                assert arc.read(arcname) == (ROOT / legal).read_bytes(), arcname
