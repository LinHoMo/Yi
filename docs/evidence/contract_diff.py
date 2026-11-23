# -*- coding: utf-8 -*-
"""域一/域四：实跑输出键集 vs layer_contract.json 白名单逐项比对。
只读仓库契约与 scratch/audit-evidence/run 下产物，不写源码。
"""
import json
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")

REPO = Path(__file__).resolve().parents[2]

CASES = [
    ("bazi", REPO / "bazi/data/rules/layer_contract.json", {
        "chart": REPO / "scratch/audit-evidence/run/bazi_chart.json",
        "analyze": REPO / "scratch/audit-evidence/run/bazi_analyze.json",
    }),
    ("liuyao", REPO / "liuyao/data/rules/domain/layer_contract.json", {
        "chart": REPO / "scratch/audit-evidence/run/ly_chart.json",
        "analyze": REPO / "scratch/audit-evidence/run/ly_analyze.json",
    }),
]

report = []
for disc, contract_path, outputs in CASES:
    contract = json.load(open(contract_path, encoding="utf-8"))
    report.append(f"=== {disc}  contract={contract_path.relative_to(REPO)} batch={contract.get('batch')} ===")
    for stage, out_path in outputs.items():
        if not out_path.exists():
            report.append(f"  [{stage}] 产物缺失: {out_path.name}")
            continue
        out = json.load(open(out_path, encoding="utf-8"))
        stage_c = contract["stages"][stage]
        allowed = set(stage_c["allowed"])
        actual = set(out.keys())
        extra = sorted(actual - allowed)
        missing_required = sorted(set(stage_c.get("required", [])) - actual)
        report.append(f"  [{stage}] 实际 {len(actual)} 键 / 白名单 {len(allowed)} 键")
        report.append(f"    越界(实际∉白名单): {extra if extra else '无'}")
        report.append(f"    缺 required: {missing_required if missing_required else '无'}")
        for nested, nc in stage_c.get("nested", {}).items():
            if nested not in out or not isinstance(out[nested], dict):
                report.append(f"    嵌套 {nested}: 整块缺省（optional）")
                continue
            n_allowed = set(nc["allowed"])
            n_actual = set(out[nested].keys())
            n_extra = sorted(n_actual - n_allowed)
            n_missing = sorted(set(nc.get("required", [])) - n_actual)
            report.append(f"    嵌套 {nested}: 实际 {len(n_actual)} / 白名单 {len(n_allowed)}；越界 {n_extra if n_extra else '无'}；缺 required {n_missing if n_missing else '无'}")

print("\n".join(report))
(REPO / "scratch/audit-evidence/contract_diff.log").write_text("\n".join(report), encoding="utf-8")
