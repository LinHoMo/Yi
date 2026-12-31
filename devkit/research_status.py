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
    "bazi": ("强弱及格局对日界和时干的敏感性", "明确结构到限期事件的映射和弃权条件",
             ("zi_boundary", "check_zi_series", "zi_effects", "calendar_sensitivity")),
    "liuyao": ("动静变化、得分交互及改档条件", "核对用神、方向与约定期限的对应关系",
               ("motion_effects",)),
}
COMMON = ("paired_power", "study_common", "background", "forecast_audit", "matched_control", "verify_study")


def inventory(root=ROOT):
    result = {}
    for subject, (scope, next_step, scripts) in PROGRAM.items():
        paths = [f"{subject}/docs/MATH-MODEL.md", "docs/FORECAST-PROTOCOL.md",
                 *(f"devkit/research/{name}.py" for name in (*scripts, *COMMON))]
        files = {}
        for path in paths:
            data = (root / path).read_bytes()
            if not data.strip():
                raise ValueError(f"研究材料为空 {path}")
            files[path] = hashlib.sha256(data).hexdigest()
        result[subject] = dict(structural_scope=scope, files=files, next_step=next_step,
                               primary="background_with_fallback", secondary="historical",
                               release_scope="research_only", real_world_gain="not_established")
    return result


def selftest():
    with tempfile.TemporaryDirectory() as work:
        base = Path(work)
        catalog = inventory()
        for item in catalog.values():
            for path in item["files"]:
                f = base / path
                f.parent.mkdir(parents=True, exist_ok=True)
                f.write_bytes(b"sample")
        for subject in PROGRAM:
            p = base / subject / "docs/MATH-MODEL.md"
            p.unlink()
            try:
                inventory(base)
            except FileNotFoundError as exc:
                if Path(exc.filename) != p:
                    raise
            else:
                raise ValueError(f"{subject} 模型说明缺失未拒绝")
            p.write_bytes(b"sample")
    return {"selftest": "ok", "missing_documents_rejected": list(PROGRAM)}


def replay(subject):
    # 每科以单独进程重放，不共享排盘模块。合成明细只落临时目录。
    with tempfile.TemporaryDirectory() as td:
        def run(name, *args):
            subprocess.run([sys.executable, "-B", str(ROOT / "devkit/research" / (name + ".py")),
                            *args], cwd=ROOT, check=True)

        if subject == "bazi":
            csv = str(Path(td) / "series.csv")
            run("zi_boundary", "--output", csv)
            run("check_zi_series", csv)
            run("zi_effects")
            run("calendar_sensitivity")
        else:
            run("motion_effects")
        for script in ("devkit/research/background.py", "devkit/research/forecast_audit.py",
                       "devkit/research/verify_study.py"):
            subprocess.run([sys.executable, "-B", script, "--selftest"], cwd=ROOT, check=True)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    modes = ap.add_mutually_exclusive_group()
    modes.add_argument("--selftest", action="store_true", help="仅用临时目录检查漏件")
    modes.add_argument("--json", action="store_true", help="列出工具与资料的文件摘要")
    modes.add_argument("--replay", choices=PROGRAM, help="重放本科结构实验及背景对照工具合成自检")
    args = ap.parse_args()
    try:
        if args.selftest:
            print(json.dumps(selftest()))
            return
        catalog = inventory()
        if args.json:
            print(json.dumps(catalog, ensure_ascii=False, indent=2))
            return
        if args.replay:
            replay(args.replay)
        print("研究资料清单，主比较为同题背景基线。未评阅任何个人结果。")
        for subject, data in catalog.items():
            print(subject, data["structural_scope"], "｜下一步", data["next_step"], "｜现实增益未证实")
    except (OSError, ValueError, subprocess.CalledProcessError) as exc:
        ap.error(str(exc))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    main()
