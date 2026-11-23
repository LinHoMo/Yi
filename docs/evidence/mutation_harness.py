# -*- coding: utf-8 -*-
"""域二 变异测试 harness：在系统临时目录的副本上注入变异，跑既有测试/门，记录谁判红。
真仓不被改动：所有变异只发生在 TEMP 副本；每步变异后还原文件。
用法: python scratch/audit-evidence/mutation_harness.py [--setup-only]
"""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")

REPO = Path(__file__).resolve().parents[2]
TMP = Path(tempfile.gettempdir()) / ("yi-mut-" + time.strftime("%Y%m%d-%H%M%S"))

PY = sys.executable

# ---------- 变异定义 ----------
# kind: "text"  old→new 精确替换；json 由专用脚本在 mutate 回调里处理
MUTATIONS = [
    {
        "id": "M1",
        "title": "天干顺序错位（甲↔乙互换）",
        "file": "bazi/core/yishu_core/ganzhi_calendar.py",
        "kind": "text",
        "old": 'HEAVENLY_STEMS = "甲乙丙丁戊己庚辛壬癸"',
        "new": 'HEAVENLY_STEMS = "乙甲丙丁戊己庚辛壬癸"',
        "oracle": {"kind": "script", "scripts": ["bazi/tests/jichu_biaodui_test.py", "bazi/tests/tiangan_texi_test.py"]},
    },
    {
        "id": "M13",
        "title": "地支顺序错位（子↔丑互换）",
        "file": "bazi/core/yishu_core/ganzhi_calendar.py",
        "kind": "text",
        "old": 'EARTHLY_BRANCHES = "子丑寅卯辰巳午未申酉戌亥"',
        "new": 'EARTHLY_BRANCHES = "丑子寅卯辰巳午未申酉戌亥"',
        "oracle": {"kind": "script", "scripts": ["bazi/tests/dizhi_guanxi_test.py", "bazi/tests/sanxing_test.py"]},
    },
    {
        "id": "M2",
        "title": "纳音表一格性质名被改（海中金→海木金）",
        "file": "bazi/core/yishu_core/symbols.py",
        "kind": "text",
        "old": '("海中金", "甲子", "乙丑")',
        "new": '("海木金", "甲子", "乙丑")',
        "oracle": {"kind": "script", "scripts": ["bazi/tests/nayin_couplets_test.py"]},
    },
    {
        "id": "M3",
        "title": "十神映射错位（兄弟：比肩/劫财互换）",
        "file": "bazi/core/yishu_core/relations.py",
        "kind": "text",
        "old": '"兄弟": ("比肩", "劫财"),',
        "new": '"兄弟": ("劫财", "比肩"),',
        "oracle": {"kind": "script", "scripts": ["bazi/tests/relations_shishen_test.py", "bazi/tests/canggan_shishen_test.py"]},
    },
    {
        "id": "M4",
        "title": "default_profile 指向非默认口径（注册面不一致）",
        "file": "bazi/data/rules/schools.json",
        "kind": "json",
        "op": ("set", "default_profile", "bazi.profile.qianli_minggao"),
        "oracle": {"kind": "pytest", "nodes": ["bazi/tests/profile_selection_test.py"]},
    },
    {
        "id": "M5",
        "title": "analyze 透传 input_status 的兜底被删",
        "file": "bazi/scripts/analyze.py",
        "kind": "text",
        "old": '    status.setdefault("unavailable_outputs", [])\n    out["input_status"] = status\n    return out',
        "new": '    status.setdefault("unavailable_outputs", [])\n    return out',
        "oracle": {"kind": "pytest", "nodes": ["bazi/tests/input_contract_test.py"]},
    },
    {
        "id": "M6",
        "title": "profile 拒绝口径退出码 rc=2 被改成 rc=0",
        "file": "bazi/scripts/analyze.py",
        "kind": "text",
        "old": '        print(f"× 口径选择失败：{exc}", file=sys.stderr)\n        return 2',
        "new": '        print(f"× 口径选择失败：{exc}", file=sys.stderr)\n        return 0',
        "oracle": {"kind": "pytest", "nodes": ["bazi/tests/profile_selection_test.py"]},
    },
    {
        "id": "M7",
        "title": "analyze 输出键 profile 被改名 profile_meta",
        "file": "bazi/scripts/analyze.py",
        "kind": "text",
        "old": '        "profile": profile_block,',
        "new": '        "profile_meta": profile_block,',
        "oracle": {"kind": "pytest", "nodes": ["bazi/tests/profile_selection_test.py", "bazi/tests/report_views_test.py"]},
    },
    {
        "id": "M8",
        "title": "案例 expected 一位天干被改（MP052 年柱天干丙→丁）",
        "file": "bazi/data/cases/bazi_classical_cases.json",
        "kind": "caseflip",
        "oracle": {"kind": "gate", "argv": ["bazi/dev_tools/check_case_pillars.py"]},
    },
    {
        "id": "M9",
        "title": "render --view 默认值被改 None→audit",
        "file": "bazi/scripts/render.py",
        "kind": "text",
        "old": 'ap.add_argument("--view", choices=("summary", "evidence", "audit"), default=None,',
        "new": 'ap.add_argument("--view", choices=("summary", "evidence", "audit"), default="audit",',
        "oracle": {"kind": "pytest", "nodes": ["bazi/tests/report_views_test.py"]},
    },
    {
        "id": "M10",
        "title": "devkit manifest 共享件清单删一条（check_house_conventions）",
        "file": "devkit/MANIFEST.json",
        "kind": "json",
        "op": ("remove_from_list", "files.shared", "check_house_conventions.py"),
        "oracle": {"kind": "gate", "argv": ["devkit/sync_devkit.py", "--check"]},
    },
    {
        "id": "M11",
        "title": "analyze 新增写仓根的落盘点（绕过写点登记）",
        "file": "bazi/scripts/analyze.py",
        "kind": "text",
        "old": "    text = json.dumps(out, ensure_ascii=False, indent=2, default=str)",
        "new": '    (Path(__file__).resolve().parents[2] / "root_dump_mutation.json").write_text("x", encoding="utf-8")\n    text = json.dumps(out, ensure_ascii=False, indent=2, default=str)',
        "oracle": {"kind": "script", "scripts": ["bazi/tests/write_sites_test.py"]},
    },
    {
        "id": "M12",
        "title": "schools.json 出现两条 is_default（默认不唯一）",
        "file": "bazi/data/rules/schools.json",
        "kind": "json",
        "op": ("dup_default",),
        "oracle": {"kind": "gate", "argv": ["devkit/check_divergence_registry.py"]},
    },
]


def setup_copy() -> None:
    TMP.mkdir(parents=True, exist_ok=True)
    excl_dirs = ["dist", "workspace", "outputs", "scratch", ".git", ".pytest_cache",
                 "__pycache__", "cache", "collation", "feedback", ".worktrees"]
    args = ["robocopy", str(REPO), str(TMP), "/E", "/NFL", "/NDL", "/NJH", "/NJS", "/NP"]
    for d in excl_dirs:
        args += ["/XD", d]
    r = subprocess.run(args, capture_output=True, text=True)
    if r.returncode >= 8:
        raise SystemExit(f"robocopy 失败 rc={r.returncode}: {r.stderr[-500:]}")
    print(f"[setup] 副本就绪: {TMP} (robocopy rc={r.returncode})")


def apply_text(mut: dict, target: Path) -> None:
    text = target.read_text(encoding="utf-8")
    if mut["old"] not in text:
        raise RuntimeError(f"{mut['id']}: 未找到待替换原文 -> {target.relative_to(TMP)}")
    target.write_text(text.replace(mut["old"], mut["new"], 1), encoding="utf-8")


def apply_json(mut: dict, target: Path) -> None:
    data = json.loads(target.read_text(encoding="utf-8"))
    op = mut["op"]
    if op[0] == "set":
        data[op[1]] = op[2]
    elif op[0] == "remove_from_list":
        sec, key = op[1].split(".")
        data[sec][key].remove(op[2])
    elif op[0] == "dup_default":
        for p in data["profiles"]:
            if p["id"] == "bazi.profile.qianli_minggao":
                p["is_default"] = True
    target.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def apply_caseflip(mut: dict, target: Path) -> None:
    data = json.loads(target.read_text(encoding="utf-8"))
    cases = data.get("cases", data)
    c = cases[0]
    pillars = c["expected"]["pillars"]
    # 年柱「丙午」→「丁午」（天干翻一位，地支不动）
    if pillars.get("year", "").startswith("丙"):
        pillars["year"] = "丁" + pillars["year"][1:]
    target.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def run_oracle(oracle: dict) -> tuple[int, str]:
    if oracle["kind"] == "pytest":
        argv = [PY, "-m", "pytest", *oracle["nodes"], "-q", "--no-header",
                "-p", "no:cacheprovider"]
        r = subprocess.run(argv, cwd=TMP, capture_output=True, text=True, timeout=180,
                           encoding="utf-8", errors="replace")
        return r.returncode, (r.stdout or "") + "\n" + (r.stderr or "")
    if oracle["kind"] == "script":
        worst = 0
        tails = []
        for rel in oracle["scripts"]:
            r = subprocess.run([PY, str(TMP / rel)], cwd=TMP, capture_output=True,
                               text=True, timeout=180, encoding="utf-8", errors="replace")
            worst = max(worst, r.returncode)
            tails.append(f"--- {rel} rc={r.returncode}\n" +
                         "\n".join((r.stdout or "").splitlines()[-4:]))
        return worst, "\n".join(tails)
    argv = [PY, *oracle["argv"]]
    r = subprocess.run(argv, cwd=TMP, capture_output=True, text=True, timeout=180,
                       encoding="utf-8", errors="replace")
    return r.returncode, (r.stdout or "") + "\n" + (r.stderr or "")


def main() -> None:
    setup_only = "--setup-only" in sys.argv
    setup_copy()
    results = []
    for mut in MUTATIONS:
        target = TMP / mut["file"]
        if not target.exists():
            results.append({"id": mut["id"], "title": mut["title"], "error": "目标文件不存在"})
            continue
        backup = target.read_bytes()
        try:
            if mut["kind"] == "text":
                apply_text(mut, target)
            elif mut["kind"] == "json":
                apply_json(mut, target)
            elif mut["kind"] == "caseflip":
                apply_caseflip(mut, target)
            rc, out = run_oracle(mut["oracle"])
            failed = [ln for ln in out.splitlines() if ln.strip().startswith("FAILED")]
            caught = rc != 0
            results.append({
                "id": mut["id"], "title": mut["title"],
                "oracle": mut["oracle"].get("nodes") or mut["oracle"].get("argv"),
                "rc": rc, "caught": caught,
                "failed_lines": failed[:5],
                "tail": "\n".join(out.splitlines()[-6:])[-600:],
            })
            verdict = "判红(被抓)" if caught else "全绿(未抓)"
            print(f"{mut['id']} {verdict} rc={rc}  {mut['title']}")
        except Exception as exc:
            results.append({"id": mut["id"], "title": mut["title"], "error": repr(exc)})
            print(f"{mut['id']} 实验异常: {exc!r}")
        finally:
            target.write_bytes(backup)  # 还原

    report = REPO / "scratch/audit-evidence/mutation_results.json"
    report.write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\n[done] 结果 -> {report}")
    if not setup_only:
        shutil.rmtree(TMP, ignore_errors=True)
        print(f"[cleanup] 临时副本已删除: {TMP}")


if __name__ == "__main__":
    main()
