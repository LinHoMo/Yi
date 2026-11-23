# -*- coding: utf-8 -*-
"""域二 属性测试：确定性（重复 N 次逐字节一致）+ 等价输入写法一致。只读真仓。"""
import json
import subprocess
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
REPO = Path(__file__).resolve().parents[2]
PY = sys.executable
RUN = REPO / "scratch/audit-evidence/run"
RUN.mkdir(parents=True, exist_ok=True)


def run(argv, cwd=REPO, out=None):
    r = subprocess.run([PY, *argv], cwd=cwd, capture_output=True, text=True,
                       timeout=60, encoding="utf-8", errors="replace")
    if out:
        return r, Path(out).read_text(encoding="utf-8") if Path(out).exists() else ""
    return r, r.stdout


def chart_bazi(tag, *extra):
    out = RUN / f"prop_bazi_{tag}.json"
    argv = ["bazi/scripts/chart.py", "--datetime", "1990-05-20 08:00", "--gender", "男",
            "--question", "命局排盘", "-o", str(out), *extra]
    r, _ = run(argv)
    return r.returncode, json.loads(out.read_text(encoding="utf-8")) if out.exists() else None


report = []

# 1) 确定性：八字 chart 重复 5 次
hashes = []
for i in range(5):
    rc, d = chart_bazi(f"det{i}")
    hashes.append(json.dumps(d, ensure_ascii=False, sort_keys=True))
det_bazi = len(set(hashes)) == 1
report.append(f"八字 chart 重复 5 次逐字节一致: {det_bazi}（不同快照数={len(set(hashes))}）")

# 2) 确定性：六爻 coin seed 重复 5 次
ly_hashes = []
for i in range(5):
    out = RUN / f"prop_ly_det{i}.json"
    r, _ = run(["liuyao/scripts/chart.py", "--mode", "coin", "--seed", "42",
                "--question", "占事业", "-o", str(out)], cwd=REPO)
    ly_hashes.append(out.read_text(encoding="utf-8"))
det_ly = len(set(ly_hashes)) == 1
report.append(f"六爻 coin(seed=42) 重复 5 次逐字节一致: {det_ly}（不同快照数={len(set(ly_hashes))}）")

# 3) 等价写法：minute 08:00  vs  --date + --hour-branch 辰（代表时刻 08:00）
rc1, d1 = chart_bazi("eq_dt")
out2 = RUN / "prop_bazi_eq_branch.json"
run(["bazi/scripts/chart.py", "--date", "1990-05-20", "--hour-branch", "辰",
     "--gender", "男", "--question", "命局排盘", "-o", str(out2)])
d2 = json.loads(out2.read_text(encoding="utf-8"))
p1 = d1.get("pillars", {})
p2 = d2.get("pillars", {})
eq_pillars = p1 == p2
report.append(f"等价写法（datetime 08:00 ≡ date+hour-branch 辰）四柱一致: {eq_pillars}")
if not eq_pillars:
    report.append(f"  minute={json.dumps(p1, ensure_ascii=False)}")
    report.append(f"  branch={json.dumps(p2, ensure_ascii=False)}")

# 4) 等价写法：分参数 datetime 解析（同一时刻两次调用）
rc2, d3 = chart_bazi("eq_again")
report.append(f"同一 datetime 两次调用四柱一致: {d1.get('pillars') == d3.get('pillars')}")

print("\n".join(report))
(REPO / "scratch/audit-evidence/property_check.log").write_text("\n".join(report), encoding="utf-8")
