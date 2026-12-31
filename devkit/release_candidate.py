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
from collections import defaultdict
from functools import lru_cache
from pathlib import Path

import build_release as builder
import check_reading_pipeline as reading
import research_status
from build_school_index import research_matrix
from library.reading.review import digest

ROOT = builder.ROOT
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")


def read(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


@lru_cache(maxsize=1)
def plugin_shell() -> dict[str, str]:
    root = ROOT / "plugins/dsh"
    paths = [root / name for name in ("README.md", "cordis.patch.yml", "icon.svg", "package.json")]
    for name in ("src", "locale", "docs"):
        paths.extend(p for p in (root / name).rglob("*") if p.is_file())
    shell = {p.relative_to(root).as_posix(): builder._sha256_file(p) for p in paths}
    for name in ("LICENSE", "NOTICE.md"):
        shell[name] = builder._sha256_file(ROOT / name)
    for name in ("bin/yi.py", "config/local.example.json"):
        shell["engine/" + name] = builder._sha256_file(ROOT / "runtime_template" / name)
    version = read(root / "package.json")["version"]
    shell["engine/dist/VERSION"] = builder._sha256_bytes((version + "\n").encode())
    skill = subprocess.check_output(["node", "scripts/build.mjs", "--print-skill"], cwd=root)
    shell["skills/yi-divination/SKILL.md"] = builder._sha256_bytes(skill)
    return shell


def codex_manifest() -> bytes:
    manifest = {"$schema": "https://agent-plugins.org/schemas/1.0.0/plugin.schema.json",
                "name": "yi", "version": read(ROOT / "plugins/dsh/package.json")["version"],
                "description": "六爻与八字排盘、推演、书证检索与原盘导出"}
    return (json.dumps(manifest, ensure_ascii=False, indent=2) + "\n").encode()


def delivery_texts(subject: str) -> dict[str, str]:
    if subject == "codex":
        # 工具定义与技能随 DSH 同批复核，另登记 Codex 独有的接入文件。
        texts = {name: builder._sha256_file(ROOT / name) for name in (
            "plugins/magpie/server.mjs", "plugins/codex/mcp.json", "plugins/codex/marketplace.json")}
        texts["plugins/codex/plugin.json"] = builder._sha256_bytes(codex_manifest())
        return texts
    if subject == "dsh":
        return {"plugins/dsh/" + name: sha for name, sha in plugin_shell().items()
                if name.startswith(("docs/", "locale/", "skills/", "src/")) or name == "README.md"}
    # 以裁剪后的入包字节为准。索引在 reading.check 单独重建，历表等机械数据走专门门禁。
    skip = ("data/golden/", "data/lunar/", "data/solar_terms/", "data/runtime_tz/")
    texts = {}
    for item in builder.collect_subject(subject):
        name = item["path"]
        rel = name.removeprefix(subject + "/")
        if rel == name or rel.startswith(skip) or rel == "data/rules/reviewed.json":
            continue
        if rel.endswith(("/layer_contract.json", "/test_seal.json")):
            continue
        if (rel.endswith((".md", ".json")) or rel.startswith(("scripts/narrat", "scripts/render"))
                or (rel.endswith(".py") and "《".encode() in item["data"])):
            texts[name] = item["sha256"]
    return texts


def rule_inventory(subject: str, registry: dict, entries: list[dict]) -> tuple[dict, dict, dict]:
    groups = defaultdict(list)
    for row in registry["rules"] + registry.get("profile_rules", []):
        groups[row["rule_id"]].append(row)
    if subject == "liuyao":
        active = read(ROOT / subject / "rules/registry.json")
        for row in active["rules"] + active["verdict_overrides"]:
            groups[row["rule_id"]].append(row)
    bound = defaultdict(set)
    for entry in entries:
        if entry["kind"] == "rule":
            bound[entry["rule_id"]].add(entry["claim_id"])
    hashes = {}
    implementations = {}
    for key, rows in groups.items():
        impl = {}
        for row in rows:
            rel = row.get("impl", "rules/rule_engine.py").split(":")[0].removeprefix(subject + "/")
            impl[rel] = builder._sha256_bytes(builder.package_bytes(ROOT / subject / rel))
        hashes[key] = digest({"rules": rows, "implementation": impl})
        implementations[key] = {f"{subject}/{path}" for path in impl}
    return hashes, bound, implementations


def implementation_digest(subject: str, files: list[str]) -> str:
    """把复核者实际核过的上下游文件名和交付字节一起绑定。"""
    if not isinstance(files, list) or not files or not all(isinstance(f, str) for f in files):
        raise ValueError("缺执行依赖清单")
    if len(files) != len(set(files)):
        raise ValueError("重复的执行依赖")
    hashes = {}
    for rel in files:
        path = (ROOT / rel).resolve()
        if (not path.is_relative_to(ROOT / subject) or path.relative_to(ROOT).as_posix() != rel
                or not path.is_file() or path.suffix not in (".py", ".json")):
            raise ValueError(f"执行依赖无效 {rel}")
        hashes[rel] = builder._sha256_bytes(builder.package_bytes(path))
    return digest(hashes)


def source_digest(subject: str, evidence: list[dict]) -> str:
    """逐行核实复核者的独立取证。换本、换字或修改取证说明须重新绑定。"""
    if not isinstance(evidence, list) or not evidence:
        raise ValueError("缺独立原文证据")
    sources = {book["file"]: book["sha256"] for book in read(ROOT / "library/books/registry.json")["books"]
               if book["subject"] == subject}
    versions, texts = {}, {}
    for item in evidence:
        if not isinstance(item, dict) or not all(isinstance(item.get(k), str) and item[k].strip()
                                                 for k in ("book", "quote", "warrant")):
            raise ValueError("独立取证缺书名、引文或理由")
        book, line = item["book"], item.get("line")
        if book not in sources:
            raise ValueError(f"本科底本未登记 {book}")
        if book not in texts:
            raw = (ROOT / "library/books" / subject / book).read_bytes()
            versions[book] = hashlib.sha256(raw).hexdigest()
            if versions[book] != sources[book]:
                raise ValueError(f"底本与登记字节不符 {book}")
            texts[book] = raw.decode("utf-8").splitlines()
        if (type(line) is not int or not 1 <= line <= len(texts[book])
                or item["quote"] not in texts[book][line - 1]):
            raise ValueError(f"{book} 第 {line} 行缺逐字证据")
    return digest({"sources": versions, "evidence": evidence})


def decision_digest(record: dict) -> str:
    """归档后如有改判、改范围或改依赖，旧复核凭证失效。"""
    return digest({key: value for key, value in record.items() if key != "decision_sha256"})


def verified_chain(record: dict) -> bool:
    if record.get("decision_sha256") != decision_digest(record):
        return False
    previous = record.get("base_implementation_sha256", record.get("implementation_sha256"))
    reviews = record.get("incremental_reviews", [])
    if not isinstance(reviews, list):
        return False
    for review in reviews:
        if (not isinstance(review, dict) or review.get("decision") != "accepted"
                or review.get("target") != record["target"]
                or review.get("previous_implementation_sha256") != previous
                or not all(isinstance(review.get(k), str) and review[k].strip()
                           for k in ("reviewer_id", "warrant", "implementation_sha256"))
                or review["reviewer_id"].strip() == record["author_id"].strip()):
            return False
        previous = review["implementation_sha256"]
    return previous == record.get("implementation_sha256")


def reviewed_targets(records: list, targets: dict, evidence: dict, bindings: dict, *,
                     subject: str, implementations: dict, claim_locations: dict | None = None) -> set[str]:
    """原理卡只支持该主张。整条规则、逐件文案另核内容、适用范围和例外。"""
    if not isinstance(records, list):
        raise ValueError("交付复核须为记录数组")
    if claim_locations is None and subject in builder.SUBJECTS:
        claim_locations = direct_locations(read(ROOT / subject / "data/rules/reviewed.json")["entries"])
    accepted, seen = set(), set()
    for row in records:
        if not isinstance(row, dict) or not isinstance(row.get("target"), str):
            raise ValueError("交付复核缺目标")
        name = row["target"]
        if name in seen or name not in targets:
            raise ValueError(f"交付复核目标重复或不在包内 {name}")
        seen.add(name)
        if row.get("decision") != "accepted" or row.get("sha256") != targets[name]:
            continue
        if (row.get("review_status") not in ("external", "independent_model")
                or not all(isinstance(row.get(k), str) and row[k].strip()
                           for k in ("author_id", "reviewer_id", "scope", "warrant"))
                or row["author_id"].strip() == row["reviewer_id"].strip()):
            continue
        refs = row.get("claims")
        if not isinstance(refs, dict) or any(cid not in evidence or evidence[cid] != sha for cid, sha in refs.items()):
            continue
        if name.startswith("rule/"):
            rid = name[5:]
            required = bindings.get(rid)
            if not required or not required.issubset(refs) or not verified_chain(row):
                continue
            files = row.get("implementation_files")
            try:
                if (row.get("implementation_sha256") != implementation_digest(subject, files)
                        or not implementations[rid].issubset(files)
                        or row.get("source_evidence_sha256") != source_digest(subject, row.get("evidence"))):
                    continue
                # 同科真引文未必支持这条规则。独立复核须覆盖所据各主张的直接出处，
                # 可以增列反例及异文，不能用旁证替换原书或漏掉其中一行。
                found = {(e["book"], e["line"]) for e in row["evidence"]}
                if not claim_locations or any(not claim_locations.get(cid)
                                              or not claim_locations[cid] <= found for cid in refs):
                    continue
            except (ValueError, OSError):
                continue
        if refs:
            if row.get("independent_retrieval") is not True:
                continue
        elif row.get("scope") != "usage_only" or not (name.startswith(("plugins/dsh/", "plugins/codex/", "plugins/magpie/"))
                or name.endswith(("/README.md", "/SKILL.md", "/api_spec.md", "/cli_usage.md"))):
            continue
        accepted.add(name)
    return accepted


def inventory(subject: str) -> dict:
    rules = ROOT / subject / "data/rules"
    registry = read((rules / "legacy" if subject == "liuyao" else rules) / "rule_registry.json")
    entries = read(rules / "reviewed.json")["entries"]
    registered, bound, implementations = rule_inventory(subject, registry, entries)
    profiles = read(rules / "schools.json")["profiles"]
    issues = read(rules / "divergences.json")["entries"]
    eligible = research_matrix(subject, profiles, issues, rankings_only=True)
    texts = delivery_texts(subject)
    targets = texts | {"rule/" + rid: sha for rid, sha in registered.items()}
    done = review_coverage(subject, entries, targets, bound, implementations)
    uncovered = []
    if subject == "bazi":
        # 一条月令旁证不能解除整张调候表的审定阻断。
        table = read(ROOT / subject / "data/tiaohou_quotes.json")
        cells = {e["lookup"]["month_branch"] + e["lookup"]["day_stem"]: e["lookup"]
                 for e in entries if e.get("rule_id") == "ming.tiaohou"}
        for row in table.values():
            cell = row["branch"] + row["stem"]
            if cell not in cells:
                uncovered.append(cell)
            elif (cells[cell]["main"], cells[cell]["assist"]) != (row["main"], row["assist"] or ""):
                raise ValueError(f"调候 {cell} 主佐与审定范围不符")
        if uncovered:
            done.discard("rule/ming.tiaohou")
    return {"eligible_alternatives": [p for p, _ in eligible],
            "unreviewed_lookup_cells": uncovered,
            "rules_fully_reviewed": sorted(rid for rid in bound if "rule/" + rid in done),
            "rules_without_review": sorted(registered.keys() - bound.keys()),
            "rules_pending_full_review": sorted(rid for rid in bound if "rule/" + rid not in done),
            "reviewed_entries": len(entries), "legacy_texts_pending_review": sorted(texts.keys() - done),
            "review_targets": targets}


def direct_locations(entries: list[dict]) -> dict:
    return {entry["claim_id"]: {(entry["edition"], loc["line"]) for loc in entry["locations"]}
            for entry in entries}


def review_coverage(subject: str, entries: list[dict], targets: dict, bindings: dict,
                    implementations: dict | None = None) -> set[str]:
    path = ROOT / "library/reading" / f"delivery-{subject}.json"
    records = read(path) if path.is_file() else []
    evidence = {e["claim_id"]: e["review_sha256"] for e in entries}
    return reviewed_targets(records, targets, evidence, bindings, subject=subject,
                            implementations=implementations or {}, claim_locations=direct_locations(entries))


def blockers(info: dict) -> list[str]:
    errors = []
    if not info["eligible_alternatives"]:
        errors.append("缺少主干完整并通过审定的第二口径")
    for key, label in (("rules_without_review", "登记规则缺独立复核绑定"),
                       ("rules_pending_full_review", "已绑定主张，整条执行规则待核"),
                       ("legacy_texts_pending_review", "随包文案与知识材料待逐件审定")):
        if info[key]:
            errors.append(f"{label} {len(info[key])} 项")
    return errors


def check_plugin_files(actual: dict, expected: dict) -> None:
    if actual != expected:
        diff = sorted(k for k in actual.keys() | expected.keys() if actual.get(k) != expected.get(k))
        raise ValueError(f"插件与源码或技能 ZIP 差异 {len(diff)} 件，首件 {diff[0]}")


def verify_plugin(archive: Path, folder: Path) -> dict[str, str]:
    """对拍两科技能 ZIP 和 npm 实际归档的每一个文件，包括隐藏的包元数据。"""
    hashes, manifest = {}, None
    with tarfile.open(archive) as package:
        for member in package:
            if not member.isfile() or not member.name.startswith("package/"):
                raise ValueError(f"插件非普通包文件 {member.name}")
            name = member.name.removeprefix("package/")
            if name in hashes or ".." in Path(name).parts or Path(name).is_absolute():
                raise ValueError(f"重复或非法路径 {name}")
            data = package.extractfile(member).read()
            hashes[name] = hashlib.sha256(data).hexdigest()
            if name == "engine/build-manifest.json":
                manifest = json.loads(data)
    expected = plugin_shell().copy()
    counts = {}
    for subject in builder.SUBJECTS:
        with zipfile.ZipFile(folder / f"{subject}-skill.zip") as skill:
            counts[subject] = {"files": len(skill.infolist()), "from": "dist"}
            for item in skill.infolist():
                path = item.filename.removeprefix(f"{subject}-skill/")
                expected[f"engine/skills/{subject}/{path}"] = hashlib.sha256(skill.read(item)).hexdigest()
    generated = {k: v for k, v in expected.items() if k.startswith(("engine/", "skills/"))}
    if manifest != {"version": read(ROOT / "plugins/dsh/package.json")["version"],
                    "subjects": counts, "generated_files": generated}:
        raise ValueError("插件构建清单缺失或与实际发行内容不符")
    check_plugin_files({k: v for k, v in hashes.items() if k != "engine/build-manifest.json"}, expected)
    return hashes


def pack_codex(archive: Path, hashes: dict[str, str], *, node: str = "node") -> Path:
    """从验过的 npm 包取同一份引擎和技能，独立启动归档里的 MCP。"""
    base = "plugins/yi/"
    src = ROOT / "plugins/codex"
    files = {
        ".agents/plugins/marketplace.json": (src / "marketplace.json").read_bytes(),
        base + "plugin.json": codex_manifest(),
        base + "mcp.json": (src / "mcp.json").read_bytes(),
        base + "magpie/server.mjs": (ROOT / "plugins/magpie/server.mjs").read_bytes(),
    }
    # 只复制已核验的运行依赖，保持 stdio 入口在源码树中的相对路径。
    with tarfile.open(archive) as package:
        for name, expected in hashes.items():
            if name in ("LICENSE", "NOTICE.md", "skills/yi-divination/SKILL.md"):
                dest = base + name
            elif name == "package.json" or name.startswith(("src/", "engine/")):
                if name == "engine/build-manifest.json":
                    continue  # DSH 原安装清单采用另一套目录结构。
                dest = base + "dsh/" + name
            else:
                continue
            data = package.extractfile("package/" + name).read()
            if hashlib.sha256(data).hexdigest() != expected:
                raise ValueError(f"插件归档内容已变更 {name}")
            files[dest] = data
    result = archive.with_name("yi-codex.zip")
    with zipfile.ZipFile(result, "x") as pkg:
        for name, data in sorted(files.items()):
            pkg.writestr(builder._zip_info(name, builder.EPOCH), data)
    with tempfile.TemporaryDirectory(prefix="yi-codex-") as tmp:
        builder.safe_extractall(result, Path(tmp))
        subprocess.run([node, str(src / "selftest.mjs"), tmp], check=True, timeout=180)
    return result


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
        pack_codex(plugin, report["plugin_files"])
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
        # 同步走实际取件路径，防止规则定位符缺分隔符，只到打包时才报错。
        for subject in builder.SUBJECTS:
            if not inventory(subject)["review_targets"]:
                return 1
        invalid = {"rules": [{"rule_id": "probe", "impl": "scripts/_missing_probe.py（位置）"}]}
        try:
            rule_inventory("bazi", invalid, [])
        except FileNotFoundError as exc:
            if "_missing_probe.py" not in str(exc):
                raise
        else:
            return 1
        sample = {"eligible_alternatives": ["example"], "rules_without_review": [],
                  "rules_pending_full_review": [], "legacy_texts_pending_review": []}
        if blockers(sample):
            return 1
        for key in sample:
            bad = {**sample, key: [] if sample[key] else ["__missing"]}
            if len(blockers(bad)) != 1:
                return 1
        target = "rule/example"
        files = ["bazi/scripts/chart.py", "bazi/scripts/analyze.py"]
        evidence = [{"book": "qiong_tong_bao_jian_dz.dz.txt", "line": 100,
                     "quote": "正月乙木", "warrant": "负例夹具，核对月份和日干"}]
        row = {"target": target, "sha256": "a" * 64, "decision": "accepted", "scope": "调候夹具",
               "author_id": "first", "reviewer_id": "second", "review_status": "independent_model",
               "implementation_files": files, "implementation_sha256": implementation_digest("bazi", files),
               "evidence": evidence, "source_evidence_sha256": source_digest("bazi", evidence),
               "independent_retrieval": True, "warrant": "夹具", "claims": {"C1": "b" * 64, "C2": "c" * 64}}
        direct = {(evidence[0]["book"], 100)}
        def valid(record, second=direct):
            return reviewed_targets([record], {target: row["sha256"]}, row["claims"], {"example": {"C1", "C2"}},
                                    subject="bazi", implementations={"example": {files[0]}},
                                    claim_locations={"C1": direct, "C2": second})

        row["decision_sha256"] = decision_digest(row)
        if valid(row) != {target} or valid(row | {"scope": "另一范围"}):
            return 1
        for needed in (set(), {("ditian_sui_chanwei_dz.dz.txt", 100)}, direct | {(evidence[0]["book"], 101)}):
            if valid(row, needed):
                print(f"× 所据主张的直接出处未覆盖仍通过 {needed}")
                return 1
        for change in ({"reviewer_id": "first"}, {"decision": "hold"}, {"sha256": "x"},
                       {"claims": {"C1": "b" * 64}}, {"evidence": []}, {"independent_retrieval": False},
                       {"base_implementation_sha256": "missing", "incremental_reviews": []},
                       {"evidence": [evidence[0] | {"line": 101}]}, {"source_evidence_sha256": "old"},
                       {"implementation_files": files[:1]}, {"implementation_sha256": "old"},
                       {"implementation_files": files[1:], "implementation_sha256": implementation_digest("bazi", files[1:])},
                       {"claims": {"C1": "old"}}, {"claims": {}, "scope": "usage_only"}):
            changed = row | change
            changed["decision_sha256"] = decision_digest(changed)
            if valid(changed):
                print(f"× 交付复核负例被放行 {change}")
                return 1
        try:
            check_plugin_files({"engine/skills/item": "a"}, {"engine/skills/item": "a", "src/index.js": "b"})
        except ValueError as exc:
            if "src/index.js" not in str(exc):
                return 1
        else:
            return 1
        print("√ 第二口径、规则与文本漏审、自评、失效凭证及归档漏件分别判红")
        return 0
    errors, _ = reading.check()
    if errors:
        raise ValueError("；".join(errors))
    revision = builder.resolve_revision(None)
    if builder.source_identity(revision).get("dirty") is not False:
        errors.append("工作树与提交快照不一致")
    report = {s: inventory(s) for s in builder.SUBJECTS}
    # 研究包声明可复算的数学范围。书证完整度和安装通过均不能提升现实能力声明。
    research = research_status.inventory()
    for name, info in report.items():
        info["research"] = research[name]
        errors.extend(f"{name} {msg}" for msg in blockers(info))
        print(name, "研究用途，尚未证实超过同题背景基线")
    entries = [e for s in builder.SUBJECTS for e in read(ROOT / s / "data/rules/reviewed.json")["entries"]]
    for host in ("dsh", "codex"):
        texts = delivery_texts(host)
        pending = sorted(texts.keys() - review_coverage(host, entries, texts, {}))
        report[host] = {"legacy_texts_pending_review": pending, "review_targets": texts}
        if pending:
            errors.append(f"{host} 插件文案待逐件审定 {len(pending)} 项")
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
