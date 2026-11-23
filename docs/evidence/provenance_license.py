# -*- coding: utf-8 -*-
"""域九审计：统计 data/sources 下 provenance.json 的来源渠道与 license 字段登记情况。
只读扫描，不修改任何数据文件。

**输出落点（批次 819 修正）**：结果写到仓根 `scratch/provenance_license.json`
（`scratch/` 已在 `.gitignore`，属可重生生成物区）；**不得写到仓根 `data/cache/`**
——那会在仓根造出游离的 `data/` 顶层目录，令根文档门的「科内相对路径」豁免失效
（批次 4 实测 45 条误报）；也不写到脚本所在的 `docs/evidence/` 跟踪目录旁。
该 JSON 是审计复跑件，不进交付链，重跑即重生。
"""
import json
import re
import sys
from collections import Counter
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
CACHE = REPO / "scratch"
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

sources = []
for sub in ("bazi/data/sources", "liuyao/data/sources"):
    d = REPO / sub
    if d.exists():
        sources.extend(p for p in d.rglob("*.provenance.json") if p.is_file())

by_channel = Counter()
missing_license = []
records = []
for p in sorted(sources):
    try:
        data = json.loads(p.read_text(encoding="utf-8"))
    except Exception as exc:  # noqa: BLE001
        records.append({"file": str(p.relative_to(REPO)), "parse_error": str(exc)})
        continue
    site = str(data.get("site") or "")
    source = str(data.get("source") or "")
    url = str(data.get("url") or data.get("source_url") or data.get("api") or "")
    blob = " ".join([site, source, url])
    if "zh.wikisource.org" in blob:
        channel = "wikisource"
    elif "garychowcmu/daizhigev20" in blob or "daizhige" in blob:
        channel = "daizhige_v2"
    elif not site and not source and not url:
        channel = "unknown_site"
    else:
        channel = "other"
    by_channel[channel] += 1
    license_val = data.get("license")
    has_explicit = bool(license_val and str(license_val).strip())
    if not has_explicit:
        missing_license.append(str(p.relative_to(REPO)))
    records.append({
        "file": str(p.relative_to(REPO)),
        "channel": channel,
        "license_field": license_val,
        "has_explicit_license": has_explicit,
        "url": url or source,
    })

out = {
    "total_provenance": len(sources),
    "by_channel": dict(by_channel),
    "missing_license_count": len(missing_license),
    "missing_license_files": missing_license,
    "records": records,
}
CACHE.mkdir(parents=True, exist_ok=True)
(CACHE / "provenance_license.json").write_text(
    json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8"
)
print(json.dumps({"total": out["total_provenance"], "by_channel": out["by_channel"],
                  "missing_license": out["missing_license_count"]}, ensure_ascii=False))
