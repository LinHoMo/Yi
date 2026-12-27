"""校验正式发行前置条件，或从同一份构建组装本地开发包。"""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import subprocess
import sys
import tarfile
import tempfile
import zipfile
from pathlib import Path

import build_release as builder
import check_reading_pipeline as reading
from build_school_index import research_matrix

ROOT = builder.ROOT
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")


def read(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def inventory(subject: str) -> dict:
    rules = ROOT / subject / "data/rules"
    registry = read((rules / "legacy" if subject == "liuyao" else rules) / "rule_registry.json")
    registered = registry["rules"] + registry.get("profile_rules", [])
    entries = read(rules / "reviewed.json")["entries"]
    bound = {e["rule_id"] for e in entries if e["kind"] == "rule"}
    profiles = read(rules / "schools.json")["profiles"]
    issues = read(rules / "divergences.json")["entries"]
    eligible = research_matrix(subject, profiles, issues, rankings_only=True)
    # 旧版参考材料和术语未有覆盖整个交付文本的独立凭证。列出实际入包范围。
    texts = [r["path"] for r in builder.collect_subject(subject)
             if r["path"].startswith(subject + "/references/")
             or r["path"].endswith(("/SKILL.md", "/data/narrative_templates.json"))]
    return {"eligible_alternatives": [p for p, _ in eligible],
            "rules_without_review": sorted(r["rule_id"] for r in registered if r["rule_id"] not in bound),
            "reviewed_entries": len(entries), "legacy_texts_pending_review": texts}


def blockers(info: dict) -> list[str]:
    errors = []
    if not info["eligible_alternatives"]:
        errors.append("缺少主干完整并通过审定的第二口径")
    for key, label in (("rules_without_review", "登记规则缺独立复核绑定"),
                       ("legacy_texts_pending_review", "历史参考材料、技能与报告模板待逐件审定")):
        if info[key]:
            errors.append(f"{label} {len(info[key])} 项")
    return errors


def verify_plugin(archive: Path, folder: Path) -> dict[str, str]:
    """对拍两科技能 ZIP 和 npm 实际归档的每一个文件，包括隐藏的包元数据。"""
    hashes = {}
    with tarfile.open(archive) as package:
        for member in package:
            if not member.isfile() or not member.name.startswith("package/"):
                raise ValueError(f"插件非普通包文件 {member.name}")
            name = member.name.removeprefix("package/")
            if name in hashes or ".." in Path(name).parts or Path(name).is_absolute():
                raise ValueError(f"重复或非法路径 {name}")
            hashes[name] = hashlib.sha256(package.extractfile(member).read()).hexdigest()
    expected = {}
    for subject in builder.SUBJECTS:
        with zipfile.ZipFile(folder / f"{subject}-skill.zip") as skill:
            for item in skill.infolist():
                path = item.filename.removeprefix(f"{subject}-skill/")
                expected[f"engine/skills/{subject}/{path}"] = hashlib.sha256(skill.read(item)).hexdigest()
    actual = {k: v for k, v in hashes.items() if k.startswith("engine/skills/")}
    if actual != expected:
        diff = sorted(k for k in actual.keys() | expected.keys() if actual.get(k) != expected.get(k))
        raise ValueError(f"插件与技能 ZIP 差异 {len(diff)} 件，首件 {diff[0]}")
    return hashes


def assemble(report: dict, revision: str) -> Path:
    parent = ROOT / "dist"
    parent.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=parent) as tmp:
        out = Path(tmp) / "candidate"
        subprocess.run(["node", "plugins/dsh/scripts/build.mjs", "--pack", str(out)], cwd=ROOT, check=True)
        meta = read(out / "manifest.json")
        if meta["revision"]["full"] != revision or meta["source"].get("dirty") is not False:
            raise ValueError("开发包需从同一个干净提交构建")
        version = "dev-" + revision[:12]
        target = parent / version
        plugin, = out.glob("*.tgz")
        report["plugin_files"] = verify_plugin(plugin, out)
        report["version"] = version
        report["revision"] = revision
        for name in ("LICENSE", "NOTICE.md", "CAPABILITY.md"):
            shutil.copyfile(ROOT / name, out / name)
        with zipfile.ZipFile(out / "yi-offline.zip", "w") as cli:
            for rel in ("bin/yi.py", "config/local.example.json"):
                cli.writestr(builder._zip_info(rel, builder.EPOCH), (ROOT / "runtime_template" / rel).read_bytes())
            for subject in builder.SUBJECTS:
                with zipfile.ZipFile(out / f"{subject}-skill.zip") as skill:
                    for row in skill.infolist():
                        path = row.filename.replace(subject + "-skill/", "skills/" + subject + "/", 1)
                        cli.writestr(builder._zip_info(path, builder.EPOCH), skill.read(row))
        (out / "VERSION").write_bytes((version + "\n").encode())
        (out / "candidate.json").write_bytes((json.dumps(report, ensure_ascii=False, indent=2,
                                                           sort_keys=True) + "\n").encode())
        guide = (ROOT / "devkit/RELEASE.md").read_text(encoding="utf-8").split("## 离线安装和回滚\n", 1)[1]
        (out / "安装说明.md").write_bytes((f"# 易 开发版 {version}\n" + guide).encode())
        if builder.resolve_revision(None) != revision or builder.source_identity(revision).get("dirty") is not False:
            raise ValueError("构建期间源码发生变化")
        sums = "".join(f"{builder._sha256_file(p)}  {p.name}\n" for p in sorted(out.iterdir()))
        (out / "SHA256SUMS").write_bytes(sums.encode())
        if target.exists():
            if {p.name: builder._sha256_file(p) for p in target.iterdir()} != {
                    p.name: builder._sha256_file(p) for p in out.iterdir()}:
                raise ValueError(f"已有异内容的开发包，保留原目录 {target}")
        else:
            out.rename(target)
        return target


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--check", action="store_true", help="列出正式发行阻断项，有缺口返回 1")
    action.add_argument("--development", action="store_true", help="从干净提交组装本地开发包")
    action.add_argument("--selftest", action="store_true", help="漏证、未完成与缺口反例")
    args = parser.parse_args()
    if args.selftest:
        sample = {"eligible_alternatives": ["example"], "rules_without_review": [], "legacy_texts_pending_review": []}
        if blockers(sample):
            return 1
        for key in sample:
            bad = {**sample, key: [] if sample[key] else ["__missing"]}
            if len(blockers(bad)) != 1:
                return 1
        print("√ 缺少第二口径、规则漏审、历史文本漏审分别判红")
        return 0
    errors, _ = reading.check()
    if errors:
        raise ValueError("；".join(errors))
    revision = builder.resolve_revision(None)
    if builder.source_identity(revision).get("dirty") is not False:
        errors.append("工作树与提交快照不一致")
    report = {s: inventory(s) for s in builder.SUBJECTS}
    for name, info in report.items():
        errors.extend(f"{name} {msg}" for msg in blockers(info))
    for error in errors:
        print("正式发行阻断项 · " + error)
    if args.check:
        return int(bool(errors))
    report["blockers"] = errors
    print(assemble(report, revision))
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (OSError, ValueError, subprocess.CalledProcessError) as exc:
        raise SystemExit(str(exc))
