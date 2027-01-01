"""列出两科可复算材料和正在检验的目标。只检查开发资料，绝不读取个人记录。"""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parent.parent
PROGRAM = {
    "bazi": ("强弱及格局对日界和时干的敏感性", "用八字结构特征研究首门兴趣课能否在 90 天内结课",
             "在注册前核对特征与弃权条件，用原始出生信息与全背景对照检验结构增量，并确定历史来源和先导规模",
             ("zi_boundary", "check_zi_series", "zi_effects", "calendar_sensitivity", "bazi_features",
              "birth_control")),
    "liuyao": ("六亲参照与取用次序、动静变化、得分交互及改档条件", "用六爻方向研究指定朋友能否在 7 天内以文字回复私信",
               "在注册前核对取用、判向、弃权和期限的一致性，并用全背景对照检验增量是否只是背景遗漏",
               ("motion_effects", "kinship", "liuyao_direction", "horizon")),
}
COMMON = ("paired_power", "study_common", "background", "forecast_audit", "matched_control",
          "verify_study", "nonlinear", "event_pilot", "social_context", "blind_assignment",
          "strong_background",
          "availability_probe", "transport", "transport_metrics", "transport_probe",
          "confirmation", "confirmation_design", "confirmation_probe", "confirmation_bounds",
          "confirmation_counts", "confirmation_planning")


def inventory(root=ROOT, subject=None):
    result = {}
    subjects = PROGRAM if subject is None else (subject,)
    for name in subjects:
        scope, candidate, next_step, scripts = PROGRAM[name]
        paths = [f"{name}/docs/MATH-MODEL.md", f"{name}/docs/EVENT-PILOT.md",
                 "docs/FORECAST-PROTOCOL.md", "docs/INTERDISCIPLINARY.md", "docs/BLIND-ASSIGNMENT.md",
                 "docs/CONFIRMATION-SAMPLING.md",
                 *(f"devkit/research/{script}.py" for script in (*scripts, *COMMON))]
        if name == "liuyao":
            paths.append("docs/EVENT-HORIZONS.md")
        files = {}
        for path in paths:
            data = (root / path).read_bytes()
            if not data.strip():
                raise ValueError(f"研究材料为空 {path}")
            files[path] = hashlib.sha256(data).hexdigest()
        result[name] = dict(structural_scope=scope, files=files, next_step=next_step,
                            event_candidate=candidate, coverage_check="synthetic_only",
                            registered=False, confirmatory=False,
                            primary="background_with_fallback", secondary="historical",
                            release_scope="research_only", real_world_gain="not_established")
    return result


def selftest(root=ROOT):
    catalog = inventory(root)
    # 独立列出归属，避免新增材料从清单中漏掉时，负例也随之消失。
    modules = {"bazi": "bazi_features", "liuyao": "liuyao_direction"}
    owners = {"docs/FORECAST-PROTOCOL.md": set(modules),
              "docs/INTERDISCIPLINARY.md": set(modules),
              "docs/BLIND-ASSIGNMENT.md": set(modules),
              "docs/CONFIRMATION-SAMPLING.md": set(modules),
              "devkit/research/blind_assignment.py": set(modules),
              "devkit/research/calendar_sensitivity.py": {"bazi"},
              "devkit/research/birth_control.py": {"bazi"},
              "devkit/research/strong_background.py": set(modules),
              "devkit/research/social_context.py": set(modules),
              "devkit/research/event_pilot.py": set(modules),
              "devkit/research/availability_probe.py": set(modules),
              "devkit/research/transport.py": set(modules),
              "devkit/research/transport_metrics.py": set(modules),
              "devkit/research/transport_probe.py": set(modules),
              "devkit/research/confirmation.py": set(modules),
              "devkit/research/confirmation_design.py": set(modules),
              "devkit/research/confirmation_probe.py": set(modules),
              "devkit/research/confirmation_bounds.py": set(modules),
              "devkit/research/confirmation_counts.py": set(modules),
              "devkit/research/confirmation_planning.py": set(modules),
              "devkit/research/nonlinear.py": set(modules),
              "devkit/research/horizon.py": {"liuyao"},
              "devkit/research/kinship.py": {"liuyao"},
              "docs/EVENT-HORIZONS.md": {"liuyao"}}
    for subject, module in modules.items():
        for path in (f"{subject}/docs/MATH-MODEL.md", f"{subject}/docs/EVENT-PILOT.md",
                     f"devkit/research/{module}.py"):
            owners[path] = {subject}
    for path, expected in owners.items():
        actual = {s for s, item in catalog.items() if path in item["files"]}
        if actual != expected:
            raise ValueError(f"研究材料归属有误 {path}")
    with tempfile.TemporaryDirectory() as work:
        base = Path(work)
        for item in catalog.values():
            for path in item["files"]:
                f = base / path
                f.parent.mkdir(parents=True, exist_ok=True)
                f.write_bytes(b"sample")
        clean = inventory(base)
        for path, expected in owners.items():
            p = base / path
            p.unlink()
            for subject in PROGRAM:
                if subject not in expected:
                    if inventory(base, subject) != {subject: clean[subject]}:
                        raise ValueError(f"{subject} 清单受其它学科影响 {path}")
                    continue
                try:
                    inventory(base, subject)
                except FileNotFoundError as exc:
                    if Path(exc.filename) != p:
                        raise
                else:
                    raise ValueError(f"{subject} 材料缺失未拒绝 {path}")
            p.write_bytes(b"  \n")
            for subject in expected:
                try:
                    inventory(base, subject)
                except ValueError as exc:
                    if path not in str(exc):
                        raise
                else:
                    raise ValueError(f"{subject} 空白材料未拒绝 {path}")
            p.write_bytes(b"change")  # 等长改动也必须让受影响科目的摘要失效。
            changed = inventory(base)
            if {s for s in PROGRAM if clean[s] != changed[s]} != expected:
                raise ValueError(f"材料摘要未按科更新 {path}")
            p.write_bytes(b"sample")
    return {"selftest": "ok", "missing_documents_rejected": list(PROGRAM),
            "missing_and_empty_rejected": sorted(owners), "subject_isolation": "ok",
            "content_change_detected": "ok"}


def replay(subject):
    # 每科以单独进程重放，不共享排盘模块。合成明细只落临时目录。
    with tempfile.TemporaryDirectory() as td:
        def run(script, *args):
            subprocess.run([sys.executable, "-B", str(ROOT / script), *args], cwd=ROOT, check=True)

        if subject == "bazi":
            csv = str(Path(td) / "series.csv")
            run("devkit/research/zi_boundary.py", "--output", csv)
            run("devkit/research/check_zi_series.py", csv)
            run("devkit/research/zi_effects.py")
            run("devkit/research/calendar_sensitivity.py")
            run("devkit/research/calendar_sensitivity.py", "--selftest", "--json")
            run("devkit/research/birth_control.py", "--selftest", "--json")
        else:
            run("devkit/research/motion_effects.py")
            run("devkit/research/kinship.py", "--selftest", "--json")
            run("devkit/research/horizon.py", "--selftest", "--json")
        for script in ("devkit/research/background.py", "devkit/research/forecast_audit.py",
                       "devkit/research/verify_study.py"):
            run(script, "--selftest")
        run("devkit/research/nonlinear.py", "--selftest", "--json")
        run("devkit/research/strong_background.py", "--selftest", "--json")
        run("devkit/research/blind_assignment.py", "--selftest", "--json")
        run("devkit/research/event_pilot.py", "--selftest", "--subject", subject)
        run("devkit/research/availability_probe.py", "--selftest", "--subject", subject)
        run("devkit/research/transport.py", "--selftest", "--subject", subject)
        run("devkit/research/confirmation.py", "--selftest", "--subject", subject)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    modes = ap.add_mutually_exclusive_group()
    modes.add_argument("--selftest", action="store_true", help="核对材料归属，在临时目录验证缺件与空白拒绝")
    modes.add_argument("--json", action="store_true", help="列出工具与资料的文件摘要")
    modes.add_argument("--replay", choices=PROGRAM, help="重放本科结构实验、事件候选覆盖检验和公共合成自检")
    args = ap.parse_args()
    try:
        if args.selftest:
            print(json.dumps(selftest()))
            return
        catalog = inventory(subject=args.replay)
        if args.json:
            print(json.dumps(catalog, ensure_ascii=False, indent=2))
            return
        if args.replay:
            replay(args.replay)
        print("主比较采用同题背景基线。覆盖检验仅使用合成输入，未评阅个人结果。")
        print("研究方案未注册，现实增益未证实，暂不作确认性结论。")
        for subject, data in catalog.items():
            print(subject, data["structural_scope"], "｜研究候选", data["event_candidate"],
                  "｜下一步", data["next_step"])
    except (OSError, ValueError, subprocess.CalledProcessError) as exc:
        ap.error(str(exc))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    main()
