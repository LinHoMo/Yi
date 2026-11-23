# -*- coding: utf-8 -*-
"""域五/域九证据：对发布目录做 manifest↔包内文件 sha256/bytes 对拍、排除面穿透扫描、
zip 条目计数（含 .yi-package.json meta）、LICENSE/NOTICE 存在性检查。
只读发布目录；输出 release_verify.json。"""
import argparse
import hashlib
import json
import sys
import zipfile
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

EXCLUDED_PREFIXES = (
    "data/cases/", "data/cache/", "data/feedback/", "data/sources/",
    "scratch/", "logs/", "tests/", "dev_tools/", "eval/", "docs/",
)
EXCLUDED_GLOBS = ("expected*", "*.pyc")


def sha256_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True, type=Path)
    ap.add_argument("--json", required=True, type=Path)
    args = ap.parse_args()
    out = args.out

    manifest = json.loads((out / "manifest.json").read_text(encoding="utf-8"))
    records = manifest["files"]

    mismatches = []
    missing = []
    for r in records:
        arc = r["arc"]
        f = out / arc
        if not f.exists():
            missing.append(arc)
            continue
        data = f.read_bytes()
        if len(data) != r["bytes"] or sha256_bytes(data) != r["sha256"]:
            mismatches.append({"arc": arc, "expected": r["sha256"],
                                "actual": sha256_bytes(data), "bytes": r["bytes"],
                                "actual_bytes": len(data)})

    penetrated = []
    for r in records:
        arc = r["arc"]
        rel = arc.split("/", 1)[1] if "/" in arc else arc
        if any(rel.startswith(p) for p in EXCLUDED_PREFIXES):
            penetrated.append(arc)
        if Path(rel).name.startswith("expected") or rel.endswith(".pyc"):
            penetrated.append(arc)

    zip_entries = {}
    license_present = {}
    for zname in ("bazi-skill.zip", "liuyao-skill.zip"):
        zf_path = out / zname
        with zipfile.ZipFile(zf_path) as zf:
            names = zf.namelist()
            zip_entries[zname] = len(names)
            license_present[zname] = [n for n in names
                                      if n.upper().endswith(("LICENSE", "NOTICE"))
                                      or Path(n).name.upper() in ("LICENSE", "NOTICE")]

    result = {
        "manifest_records": len(records),
        "hash_bytes_mismatch_count": len(mismatches),
        "hash_bytes_mismatch": mismatches,
        "missing_count": len(missing),
        "missing": missing,
        "excluded_penetration_count": len(penetrated),
        "excluded_penetration": penetrated,
        "zip_entry_counts": zip_entries,
        "license_notice_in_zip": license_present,
        "selfcheck_ok": manifest.get("minimal_selfcheck", {}).get("ok"),
    }
    args.json.write_text(json.dumps(result, ensure_ascii=False, indent=2),
                         encoding="utf-8")
    print(json.dumps({k: result[k] for k in (
        "manifest_records", "hash_bytes_mismatch_count", "missing_count",
        "excluded_penetration_count", "zip_entry_counts", "license_notice_in_zip",
        "selfcheck_ok")}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
