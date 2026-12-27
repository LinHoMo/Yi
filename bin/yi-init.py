# -*- coding: utf-8 -*-
"""Yi 一键初始化与事务化升级：模板→运行区、构建发布面、安装不可变版本代。

运行布局（全在 L3 workspace/ 内）：
  runtime/generations/<id>/{bin/yi.py,skills/<科>,meta.json}
  runtime/current.json                 —— 单文件原子指针，同时选择两科与入口
  bin/yi.py                            —— 稳定引导器，从 current.json 加载对应代

配置、输入、报告、日志和用户 state 永远不参与安装交换。默认 skills_dir 使用
当前代的随包技能；配置了自定义目录时保持用户选择。失败前旧代与旧入口不改动。
旧版平铺 skills/ 不删除，首次迁移期间仍可供旧入口使用。

    python bin/yi-init.py                  # 初始化／升级（幂等）
    python bin/yi-init.py --check          # 只体检，不写盘
    python bin/yi-init.py --status         # 查看当前代、版本与可回滚代
    python bin/yi-init.py --rollback       # 切到上一安装代（可显式给代 id）
    python bin/yi-init.py --rebuild        # 强制重建 dist/ 并安装新代
    python bin/yi-init.py --selftest       # 隔离负例自证
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import uuid
from contextlib import contextmanager
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parents[1]
TEMPLATE = ROOT / "runtime_template"
WORKSPACE = ROOT / "workspace"
DIST = ROOT / "dist"
BUILD = ROOT / "devkit" / "build_release.py"
SUBJECTS = ("bazi", "liuyao")
GEN_RE = re.compile(r"[0-9a-f]{16,64}\Z")
AUTO_DIRS = ("inbox", "out", "logs", "state")


def _sha_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _sha_file(path: Path) -> str:
    # 与发布清单同口径：原始字节，不归一化行尾。
    return _sha_bytes(path.read_bytes())


def _atomic_write(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(prefix=f".{path.name}.", suffix=".tmp", dir=str(path.parent))
    tmp = Path(tmp_name)
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(data)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(tmp, path)
    finally:
        try:
            tmp.unlink()
        except FileNotFoundError:
            pass


def _atomic_json(path: Path, value: dict) -> None:
    _atomic_write(path, (json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True)
                         + "\n").encode("utf-8"))


def _pid_alive(pid: int) -> bool:
    if pid <= 0:
        return False
    if os.name == "nt":
        import ctypes
        kernel = ctypes.windll.kernel32
        handle = kernel.OpenProcess(0x1000, False, pid)
        if not handle:
            return False
        try:
            code = ctypes.c_ulong()
            if not kernel.GetExitCodeProcess(handle, ctypes.byref(code)):
                return False
            return code.value == 259  # STILL_ACTIVE
        finally:
            kernel.CloseHandle(handle)
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    return True


@contextmanager
def install_lock(runtime: Path, timeout: float = 5.0):
    """独占安装锁；持锁进程已死时可回收陈旧锁，不依赖固定暂存目录。"""
    runtime.mkdir(parents=True, exist_ok=True)
    path = runtime / "install.lock"
    token = uuid.uuid4().hex
    deadline = time.monotonic() + timeout
    while True:
        try:
            fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
        except FileExistsError:
            try:
                old = json.loads(path.read_text(encoding="utf-8"))
                alive = _pid_alive(int(old.get("pid", 0)))
            except (OSError, ValueError, TypeError):
                # 对方刚创建尚未写完或内容损坏；年轻则等待，陈旧则回收。
                try:
                    alive = time.time() - path.stat().st_mtime < 2.0
                except OSError:
                    alive = False
            if not alive:
                try:
                    path.unlink()
                except FileNotFoundError:
                    pass
                continue
            if time.monotonic() >= deadline:
                raise RuntimeError(f"另一个初始化进程持有安装锁：{path}")
            time.sleep(0.05)
            continue
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            json.dump({"pid": os.getpid(), "token": token}, handle)
        break
    try:
        yield
    finally:
        try:
            current = json.loads(path.read_text(encoding="utf-8"))
            if current.get("token") == token:
                path.unlink()
        except (OSError, ValueError, TypeError):
            pass


def _read_pointer(ws: Path) -> dict:
    try:
        current = json.loads((ws / "runtime" / "current.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return current if isinstance(current, dict) else {}


def _check_workspace(ws: Path, template: Path | None = None, *, pointer: dict | None = None) -> list[str]:
    problems: list[str] = []
    if not (ws / "bin" / "yi.py").is_file():
        problems.append(f"缺运行区入口：{ws / 'bin' / 'yi.py'}")
    if not (ws / "config" / "local.json").is_file():
        problems.append(f"缺本机配置：{ws / 'config' / 'local.json'}")
    if not (ws / "LAYER.json").is_file():
        problems.append(f"缺层标记：{ws / 'LAYER.json'}")
    current = _read_pointer(ws) if pointer is None else pointer
    gid = current.get("generation")
    if not current:
        problems.append("缺少可读的 runtime/current.json 安装指针（运行 init 建立）")
    elif current.get("schema") != "yi-runtime-current/1" or not isinstance(gid, str) or not GEN_RE.fullmatch(gid):
        problems.append("当前安装指针格式非法")
    else:
        problems.extend(f"当前代：{p}" for p in _verify_generation(ws, gid))
    bootstrap = (template or TEMPLATE) / "bin" / "yi-bootstrap.py"
    if bootstrap.is_file() and (ws / "bin" / "yi.py").is_file():
        if _sha_file(ws / "bin" / "yi.py") != _sha_file(bootstrap):
            problems.append("稳定入口与模板不一致（旧入口未升级；运行 init）")
    return problems


def check_all(ws: Path, dist: Path, template: Path | None = None) -> list[str]:
    problems = _check_workspace(ws, template)
    problems.extend(_verify_dist(dist))
    # L3 的可见安装副本用于兼容工具/用户查看；受管调用读取代内包。
    for subj in SUBJECTS:
        pkg = ws / "skills" / subj
        if not pkg.is_dir():
            # 首次受管安装没有平铺副本不算失败；仅提示由代提供。
            continue
        if not (pkg / ".yi-package.json").is_file() or not (pkg / "scripts" / "chart.py").is_file():
            problems.append(f"兼容技能副本不完整：{pkg}")
    return problems


def _verify_dist(dist: Path) -> list[str]:
    problems: list[str] = []
    try:
        manifest = json.loads((dist / "manifest.json").read_text(encoding="utf-8"))
        files = manifest["files"]
        revision = manifest["revision"]["full"]
        if not isinstance(files, list):
            raise TypeError("files 不是数组")
    except (OSError, ValueError, KeyError, TypeError) as exc:
        return [f"发布清单不可读：{dist / 'manifest.json'}（{exc}）"]
    expected: dict[str, str] = {}
    for row in files:
        arc = row.get("arc") if isinstance(row, dict) else None
        sha = row.get("sha256") if isinstance(row, dict) else None
        if not isinstance(arc, str) or not isinstance(sha, str):
            problems.append("发布清单含非法文件记录")
            continue
        parts = arc.replace("\\", "/").split("/")
        if arc.startswith("/") or ".." in parts or len(parts) < 2 or parts[0] not in {f"{s}-skill" for s in SUBJECTS}:
            problems.append(f"发布清单文件路径非法：{arc!r}")
            continue
        expected[arc] = sha
    for subj in SUBJECTS:
        pkg = dist / f"{subj}-skill"
        if not pkg.is_dir():
            problems.append(f"发布面缺包：{pkg}")
            continue
        actual = {p.relative_to(dist).as_posix(): p for p in pkg.rglob("*") if p.is_file()}
        for arc, target in actual.items():
            if arc.endswith("/.yi-package.json"):
                try:
                    meta = json.loads(target.read_text(encoding="utf-8"))
                    if meta.get("subject") != subj or meta.get("revision") != revision:
                        problems.append(f"包元数据科目或 revision 与清单不符：{arc}")
                except (OSError, ValueError, TypeError) as exc:
                    problems.append(f"包元数据不可读：{arc}（{exc}）")
                continue
            if arc not in expected:
                problems.append(f"发布面包含清单未登记文件：{arc}")
                continue
            if actual and _sha_file(target) != expected[arc]:
                problems.append(f"发布包内容与清单不符：{arc}")
        for arc in expected:
            if arc.startswith(f"{subj}-skill/") and arc not in actual:
                problems.append(f"发布面缺文件：{arc}")
        if not (pkg / ".yi-package.json").is_file():
            problems.append(f"发布包缺元数据：{subj}")
    return problems


def _load_builder(root: Path):
    """从指定源码根加载构建器（只读），用于按当前源码重算发布闭包。"""
    import importlib.util
    path = root / "devkit" / "build_release.py"
    if not path.is_file():
        raise FileNotFoundError(f"找不到构建器：{path}")
    spec = importlib.util.spec_from_file_location(f"_yi_build_release_{uuid.uuid4().hex}", path)
    if spec is None or spec.loader is None:
        raise ImportError("构建器不可加载")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _current_release_digest(root: Path) -> dict[str, str]:
    builder = _load_builder(root)
    out: dict[str, str] = {}
    for subj in SUBJECTS:
        for row in builder.collect_subject(subj):
            out[row["path"]] = row["sha256"]
    return out


def _stale_by_manifest(dist: Path, src_root: Path, files: list[dict]) -> list[str]:
    """分别核对包自身完整性与当前源码闭包：新增、删除、改值都判 stale。"""
    stale: list[str] = []
    for entry in files:
        arc = entry.get("arc") or ""
        src_rel = entry.get("path") or ""
        want = entry.get("source_sha256") or entry.get("sha256") or ""
        if not arc or not src_rel:
            continue
        packed = dist / arc
        if not packed.is_file():
            stale.append(f"包内缺 {arc}")
            continue
        if entry.get("sha256") and _sha_file(packed) != entry["sha256"]:
            stale.append(f"{arc} 内容与清单不符（包被改过）")
    try:
        current = _current_release_digest(src_root)
    except (OSError, ImportError, ValueError) as exc:
        return stale + [f"无法重算源码闭包：{exc}"]
    # 清单中的 packed hash 对 .md 已裁剪，故当前闭包按 packed 结果对比。
    packed_recorded = {e["path"]: e.get("sha256") for e in files if e.get("path") and e.get("sha256")}
    for path in sorted(set(packed_recorded) | set(current)):
        if path not in current:
            stale.append(f"源码已删除 {path}")
        elif path not in packed_recorded:
            stale.append(f"源码新增进包文件 {path}")
        elif current[path] != packed_recorded[path]:
            stale.append(f"源码已改 {path}")
    return stale


def _stale_by_mtime(dist: Path, src_root: Path) -> list[str]:
    stale: list[str] = []
    if not dist.is_dir():
        return ["dist/ 不存在"]
    for subj in SUBJECTS:
        pkg = dist / f"{subj}-skill"
        if not pkg.is_dir():
            stale.append(f"缺 {subj}-skill/")
            continue
        for src in (src_root / subj).rglob("*"):
            if not src.is_file():
                continue
            rel = src.relative_to(src_root / subj)
            if any(part in ("data", "tests", "dev_tools", "eval", "docs", "scratch",
                            "logs", "__pycache__") for part in rel.parts[:1]):
                continue
            dst = pkg / rel
            if dst.is_file() and src.stat().st_mtime > dst.stat().st_mtime + 1e-6:
                stale.append(f"{subj}: {rel.as_posix()} 比包内新")
    return stale


def dist_is_stale(dist: Path, src_root: Path = ROOT) -> list[str]:
    manifest = dist / "manifest.json"
    if manifest.is_file():
        try:
            files = json.loads(manifest.read_text(encoding="utf-8")).get("files") or []
        except (OSError, ValueError, TypeError):
            files = []
        if files:
            return _stale_by_manifest(dist, src_root, files)
    return _stale_by_mtime(dist, src_root)


def scaffold(template: Path, ws: Path) -> list[str]:
    """复制 L3 骨架；不复制可变入口（由 install_bootstrap 在代就绪后原子安装）。"""
    written: list[str] = []
    if not template.is_dir():
        raise FileNotFoundError(f"模板不存在：{template}")
    for src in template.rglob("*"):
        if not src.is_file():
            continue
        rel = src.relative_to(template)
        if rel.as_posix() in ("bin/yi.py", "bin/yi-bootstrap.py"):
            continue
        dst = ws / rel
        if dst.exists():
            continue
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst)
        written.append(rel.as_posix())
    cfg = ws / "config" / "local.json"
    example = ws / "config" / "local.example.json"
    if not cfg.exists() and example.is_file():
        shutil.copy2(example, cfg)
        written.append("config/local.json")
    return written


def _generation_files(root: Path) -> list[dict]:
    return [{"path": p.relative_to(root).as_posix(), "sha256": _sha_file(p),
             "bytes": p.stat().st_size}
            for p in sorted(root.rglob("*"), key=lambda q: q.relative_to(root).as_posix())
            if p.is_file() and p.relative_to(root).as_posix() != "meta.json"]


def _verify_generation(ws: Path, gid: str) -> list[str]:
    if not GEN_RE.fullmatch(gid):
        return ["代编号非法"]
    runtime = ws / "runtime"
    gen = runtime / "generations" / gid
    try:
        if not gen.is_dir() or not gen.resolve().is_relative_to((runtime / "generations").resolve()):
            return [f"{gid}：代目录不存在或越界"]
        meta = json.loads((gen / "meta.json").read_text(encoding="utf-8"))
        if meta.get("schema") != "yi-runtime-generation/1" or meta.get("id") != gid:
            return [f"{gid}：代元数据格式或编号不符"]
        for row in meta.get("files", []):
            p = gen / row["path"]
            if not p.is_file():
                return [f"{gid}：缺文件 {row['path']}"]
            if _sha_file(p) != row["sha256"]:
                return [f"{gid}：文件内容与安装登记不符 {row['path']}"]
        if _generation_files(gen) != meta.get("files"):
            return [f"{gid}：存在未登记或缺失文件"]
    except (OSError, ValueError, TypeError, KeyError) as exc:
        return [f"{gid}：代不可读（{exc}）"]
    return []


def create_generation(dist: Path, ws: Path, template: Path, root: Path = ROOT) -> str:
    """把两科与配套启动实现收进唯一暂存目录；完全验证后才发布不可变代。"""
    problems = _verify_dist(dist)
    if problems:
        raise RuntimeError("发布面未通过校验：" + "；".join(problems[:3]))
    manifest = json.loads((dist / "manifest.json").read_text(encoding="utf-8"))
    runtime = ws / "runtime"
    generations = runtime / "generations"
    generations.mkdir(parents=True, exist_ok=True)
    stage = runtime / f".staging-{uuid.uuid4().hex}"
    try:
        (stage / "bin").mkdir(parents=True)
        shutil.copy2(template / "bin" / "yi.py", stage / "bin" / "yi.py")
        for subj in SUBJECTS:
            shutil.copytree(dist / f"{subj}-skill", stage / "skills" / subj)
        files = _generation_files(stage)
        gid = _sha_bytes(json.dumps(files, sort_keys=True, separators=(",", ":")).encode("utf-8"))[:32]
        meta = {
            "schema": "yi-runtime-generation/1",
            "id": gid,
            "created_ns": time.time_ns(),
            "files": files,
            "build": {
                "revision": manifest.get("revision", {}),
                "built_at_utc": manifest.get("built_at_utc"),
                "manifest_sha256": _sha_file(dist / "manifest.json"),
                "source": manifest.get("source"),
            },
        }
        _atomic_json(stage / "meta.json", meta)
        final = generations / gid
        if final.exists():
            old_problems = _verify_generation(ws, gid)
            if old_problems:
                raise RuntimeError("已存在的代损坏，拒绝覆盖：" + "；".join(old_problems[:2]))
            shutil.rmtree(stage)
            return gid
        os.replace(stage, final)
        return gid
    finally:
        if stage.exists():
            shutil.rmtree(stage, ignore_errors=True)


def _read_generation(ws: Path, gid: str) -> dict:
    return json.loads((ws / "runtime" / "generations" / gid / "meta.json").read_text(encoding="utf-8"))


def activate_generation(ws: Path, gid: str) -> None:
    problems = _verify_generation(ws, gid)
    if problems:
        raise RuntimeError("目标代不可用：" + "；".join(problems[:3]))
    pointer = {"schema": "yi-runtime-current/1", "generation": gid}
    _atomic_json(ws / "runtime" / "current.json", pointer)


def install_bootstrap(ws: Path, template: Path) -> None:
    source = template / "bin" / "yi-bootstrap.py"
    target = ws / "bin" / "yi.py"
    data = source.read_bytes()
    if not target.is_file() or target.read_bytes() != data:
        _atomic_write(target, data)


def install(dist: Path, ws: Path, template: Path | None = None) -> str:
    """事务安装：先完整建代 → 原子切指针 → 原子装稳定入口。"""
    template = template or TEMPLATE
    gid = create_generation(dist, ws, template)
    activate_generation(ws, gid)
    install_bootstrap(ws, template)
    return gid


def build(dist: Path, rebuild: bool) -> int:
    if not rebuild and dist.is_dir() and not _verify_dist(dist) and not dist_is_stale(dist):
        print("  · dist/ 已完整且与当前源码一致，跳过构建（--rebuild 可强制）")
        return 0
    if not BUILD.is_file():
        raise FileNotFoundError(f"找不到构建器：{BUILD}")
    print("  · 构建发布面 dist/ …")
    r = subprocess.run([sys.executable, str(BUILD), "--out", str(dist)],
                       cwd=str(ROOT), capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
    if r.returncode != 0:
        print("  × 构建失败：", (r.stderr or r.stdout).strip()[-400:], file=sys.stderr)
        return r.returncode
    problems = _verify_dist(dist)
    if problems:
        print("  × 构建后发布面校验失败：" + "；".join(problems[:3]), file=sys.stderr)
        return 1
    return 0


def _generation_rows(ws: Path) -> list[dict]:
    root = ws / "runtime" / "generations"
    rows: list[dict] = []
    if not root.is_dir():
        return rows
    for p in root.iterdir():
        if p.is_dir() and GEN_RE.fullmatch(p.name) and not _verify_generation(ws, p.name):
            meta = _read_generation(ws, p.name)
            rows.append(meta)
    rows.sort(key=lambda m: (m.get("created_ns", 0), m["id"]), reverse=True)
    return rows


def rollback_generation(ws: Path, target: str | None = None,
                        template: Path | None = None) -> str:
    rows = _generation_rows(ws)
    if not rows:
        raise RuntimeError("没有可用的已安装代")
    current = _read_pointer(ws).get("generation")
    if target in (None, "previous"):
        others = [m for m in rows if m["id"] != current]
        if not others:
            raise RuntimeError("没有上一安装代可供回滚")
        target = others[0]["id"]
    if not any(m["id"] == target for m in rows):
        raise RuntimeError(f"找不到完整且可用的代：{target}")
    activate_generation(ws, target)
    install_bootstrap(ws, template or TEMPLATE)
    return target


def prune_generations(ws: Path, keep: int = 1) -> list[str]:
    """显式清理旧代：保留当前代与最近 keep 个旧代；只删除受管代目录。"""
    if keep < 1:
        raise ValueError("keep 至少为 1（必须保留一个可回滚旧代）")
    rows = _generation_rows(ws)
    current = _read_pointer(ws).get("generation")
    if not any(row["id"] == current for row in rows):
        raise RuntimeError("当前安装代无法核实，保留所有代")
    keep_ids = {current}
    keep_ids.update(m["id"] for m in [r for r in rows if r["id"] != current][:keep])
    base = (ws / "runtime" / "generations").resolve()
    removed: list[str] = []
    for row in rows:
        if row["id"] in keep_ids:
            continue
        target = (base / row["id"]).resolve()
        if target.parent != base or not GEN_RE.fullmatch(target.name):
            raise RuntimeError(f"拒绝删除非受管路径：{target}")
        shutil.rmtree(target)
        removed.append(row["id"])
    return removed


def _status(ws: Path, template: Path | None = None) -> int:
    # 先取得已发布的不可变代，再枚举。若期间发生切换，刷新一次视图。
    pointer = _read_pointer(ws)
    rows = _generation_rows(ws)
    latest = _read_pointer(ws)
    if latest != pointer:
        pointer = latest
        rows = _generation_rows(ws)
    current = pointer.get("generation")
    print(f"当前安装代：{current or '（无）'}")
    for row in rows:
        rev = ((row.get("build") or {}).get("revision") or {}).get("short") or "—"
        print(f"  {'*' if row['id'] == current else ' '} {row['id']}  revision={rev}")
    problems = _check_workspace(ws, template, pointer=pointer)
    if not any(row["id"] == current for row in rows):
        problems.append("当前指针不指向任何完整代")
    if problems:
        print("× 状态体检失败：" + "；".join(problems[:4]))
        return 1
    print("√ 当前代、稳定入口与指针完整")
    return 0


def selftest() -> int:
    fails: list[str] = []
    with tempfile.TemporaryDirectory(prefix="yi-init-test-") as td:
        base = Path(td)
        template = base / "runtime_template"
        (template / "bin").mkdir(parents=True)
        (template / "config").mkdir()
        (template / "bin" / "yi.py").write_text("print('entry')\n", encoding="utf-8")
        (template / "bin" / "yi-bootstrap.py").write_text("print('bootstrap')\n", encoding="utf-8")
        (template / "config" / "local.example.json").write_text('{"skills_dir":"../skills"}\n', encoding="utf-8")
        (template / "LAYER.json").write_text('{"layer":"runtime"}\n', encoding="utf-8")
        ws = base / "workspace"

        def fake_dist(tag: str) -> Path:
            d = base / f"dist-{tag}"
            files = []
            for subj in SUBJECTS:
                pkg = d / f"{subj}-skill"
                (pkg / "scripts").mkdir(parents=True)
                payload = f"# {tag} {subj}\n".encode()
                (pkg / "scripts" / "chart.py").write_bytes(payload)
                files.append({"path": f"{subj}/scripts/chart.py", "arc": f"{subj}-skill/scripts/chart.py",
                              "sha256": _sha_bytes(payload), "bytes": len(payload)})
                (pkg / ".yi-package.json").write_text(json.dumps({"subject": subj, "revision": "a" * 40}), encoding="utf-8")
            (d / "manifest.json").write_text(json.dumps({"schema": "yi-release-manifest/1", "revision": {"full": "a" * 40, "short": "aaaaaaaaaaaa"},
                                                         "built_at_utc": "2000-01-01T00:00:00Z", "files": files}), encoding="utf-8")
            return d

        written = scaffold(template, ws)
        if (ws / "bin" / "yi.py").exists() or "config/local.json" not in written:
            fails.append("骨架正例：入口不应提前存在，配置应生成")
        d1, d2 = fake_dist("one"), fake_dist("two")
        g1 = install(d1, ws, template)
        if _verify_generation(ws, g1) or (ws / "bin" / "yi.py").read_bytes() != (template / "bin" / "yi-bootstrap.py").read_bytes():
            fails.append("首次安装：代或稳定入口不完整")
        (ws / "config" / "local.json").write_text('{"user":true}\n', encoding="utf-8")
        (ws / "out").mkdir()
        (ws / "out" / "report.md").write_text("keep\n", encoding="utf-8")
        g2 = install(d2, ws, template)
        if g1 == g2 or _read_generation(ws, g2)["files"] != _generation_files(ws / "runtime" / "generations" / g2):
            fails.append("升级正例：新代身份或登记不符")
        before_entry = (ws / "bin" / "yi.py").read_bytes()
        if _check_workspace(ws, template):
            fails.append("正例体检误报：" + "；".join(_check_workspace(ws, template)))
        a = workspace_entry = ws / "bin" / "yi.py"
        g3 = rollback_generation(ws, template=template)
        if g3 != g1 or workspace_entry.read_bytes() != before_entry:
            fails.append("回滚：未切到上一代或破坏入口")
        if rollback_generation(ws, template=template) != g2:
            fails.append("回滚：再次切换应回到最近代")
        # 在代列表枚举结束时发布下一代，复现读到旧列表与新指针的竞争。
        from unittest.mock import patch
        current_rows = _generation_rows(ws)
        activate_generation(ws, g1)

        def list_during_switch(workspace: Path) -> list[dict]:
            if _read_pointer(workspace)["generation"] == g1:
                activate_generation(workspace, g2)
                return [row for row in current_rows if row["id"] == g1]
            return current_rows

        with patch.dict(globals(), _generation_rows=list_during_switch):
            if _status(ws, template) != 0:
                fails.append("升级时状态查询误报当前安装代缺失")
        pointer_path = ws / "runtime" / "current.json"
        _atomic_json(pointer_path, {"generation": []})
        try:
            prune_generations(ws)
            fails.append("指针损坏时允许清理旧代")
        except RuntimeError:
            pass
        finally:
            activate_generation(ws, g2)
        if (ws / "config" / "local.json").read_text(encoding="utf-8").strip() != '{"user":true}' or not (ws / "out" / "report.md").is_file():
            fails.append("升级改动了用户配置或报告")

        # 安装失败注入：目标代目录被占成普通文件，不应切指针或覆盖入口。
        pointer_before = (ws / "runtime" / "current.json").read_bytes()
        bad = fake_dist("bad")
        original_replace, calls = os.replace, {"n": 0}

        def faulty_replace(src, dst):
            calls["n"] += 1
            if Path(dst).name == "current.json":
                raise OSError("injected pointer failure")
            return original_replace(src, dst)

        os.replace = faulty_replace
        try:
            try:
                install(bad, ws, template)
                fails.append("负例：指针写失败被吞掉")
            except OSError:
                pass
        finally:
            os.replace = original_replace
        if (ws / "runtime" / "current.json").read_bytes() != pointer_before or workspace_entry.read_bytes() != before_entry:
            fails.append("负例：切换失败却破坏旧代或入口")
        if list((ws / "runtime").glob(".staging-*")):
            fails.append("失败暂存未清理")

        # 源删除（无 mtime 依据）必须 stale；包被改也 stale。
        files = _stale_by_manifest(d1, ROOT, json.loads((d1 / "manifest.json").read_text(encoding="utf-8"))["files"])
        if not files:
            fails.append("负例：修改内容后发布清单未报陈旧")
        manifest_file = d1 / "manifest.json"
        payload = json.loads(manifest_file.read_text(encoding="utf-8"))
        payload["files"].append({"path": "bazi/scripts/__deleted__.py", "arc": "bazi-skill/scripts/__deleted__.py", "sha256": "0" * 64})
        manifest_file.write_text(json.dumps(payload), encoding="utf-8")
        if not any("源码已删除" in p for p in _stale_by_manifest(d1, ROOT, payload["files"])):
            fails.append("负例：源文件删除未判 stale")

        # 篡改已安装代必须被完整性检查抓到。
        victim = ws / "runtime" / "generations" / g1 / "skills" / "bazi" / "scripts" / "chart.py"
        victim.write_text("tampered\n", encoding="utf-8")
        if not _verify_generation(ws, g1):
            fails.append("负例：代内容篡改未判红")
        # 自定义 skills_dir 由真正入口测试；此处只核不覆盖用户配置。

    if fails:
        print("× yi-init selftest 失败：")
        for f in fails:
            print("  -", f)
        return 1
    print("√ yi-init selftest：模板/代身份/升级/并发查询/回滚/清理保护/故障注入/用户数据保留/篡改检测均通过")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="Yi 一键初始化：模板→workspace、构建 dist/、事务安装与回滚")
    ap.add_argument("--check", action="store_true", help="只体检，不写盘")
    ap.add_argument("--status", action="store_true", help="当前代、修订与可回滚代")
    ap.add_argument("--rebuild", action="store_true", help="强制重建 dist/")
    ap.add_argument("--rollback", nargs="?", const="previous", metavar="ID", help="切到上一安装代或指定代")
    ap.add_argument("--prune", type=int, metavar="KEEP", help="显式清理旧代，保留当前代及最近 KEEP 个旧代（须 ≥1）")
    ap.add_argument("--selftest", action="store_true", help="隔离负例自证（不碰真盘）")
    args = ap.parse_args()

    if args.selftest:
        return selftest()
    for_only = sum(bool(x) for x in (args.check, args.status, args.rollback is not None, args.prune is not None))
    if for_only > 1 or (for_only and args.rebuild):
        ap.error("--check／--status／--rollback／--prune 互斥，且不能与 --rebuild 同给")
    if args.check:
        try:
            problems = check_all(WORKSPACE, DIST)
            stale = dist_is_stale(DIST)
        except (OSError, RuntimeError, ValueError, ImportError) as exc:
            print(f"× 体检失败：{exc}", file=sys.stderr)
            return 1
        if stale:
            problems.append(f"dist/ 与当前源码不一致 {len(stale)} 处（首个：{stale[0]}）——跑本器重建")
        if problems:
            print(f"× 体检发现 {len(problems)} 项问题：")
            for p in problems:
                print("  -", p)
            print("  处置：跑 python bin/yi-init.py")
            return 1
        print("√ 运行区体检全绿：稳定入口／配置／层标记／当前代／两科包／dist 均一致")
        return 0
    if args.status:
        return _status(WORKSPACE)
    if args.rollback is not None:
        try:
            with install_lock(WORKSPACE / "runtime", timeout=10.0):
                gid = rollback_generation(WORKSPACE, args.rollback)
        except (OSError, RuntimeError, ValueError) as exc:
            print(f"× 回滚失败：{exc}", file=sys.stderr)
            return 1
        print(f"√ 已切回安装代 {gid}（用户配置与产物未改）")
        return 0
    if args.prune is not None:
        try:
            with install_lock(WORKSPACE / "runtime", timeout=10.0):
                removed = prune_generations(WORKSPACE, args.prune)
        except (OSError, RuntimeError, ValueError) as exc:
            print(f"× 清理失败：{exc}", file=sys.stderr)
            return 1
        print(f"√ 已清理 {len(removed)} 个旧代" + (f"：{'、'.join(removed)}" if removed else ""))
        return 0

    print("Yi 初始化：")
    lock_root = DIST
    lock_root.mkdir(parents=True, exist_ok=True)
    try:
        with install_lock(lock_root):
            with install_lock(WORKSPACE / "runtime", timeout=10.0):
                written = scaffold(TEMPLATE, WORKSPACE)
                print(f"  · 骨架：写入 {len(written)} 个文件（已有文件不覆盖）" if written else "  · 骨架：已有文件保留")
                rc = build(DIST, args.rebuild)
                if rc != 0:
                    return rc
                gid = install(DIST, WORKSPACE, TEMPLATE)
                print(f"  · 安装代：{gid}（两科与入口由同一指针切换）")
    except (OSError, RuntimeError, FileNotFoundError) as exc:
        print(f"× 初始化失败：{exc}", file=sys.stderr)
        return 1
    problems = check_all(WORKSPACE, DIST)
    if problems:
        print(f"× 初始化后体检仍有 {len(problems)} 项问题：", file=sys.stderr)
        for p in problems:
            print("  -", p, file=sys.stderr)
        return 1
    print("\n√ 初始化完成。试跑：")
    print('    python workspace/bin/yi.py bazi --datetime "1990-05-20 12:00" --gender 男')
    print('    python workspace/bin/yi.py liuyao --mode manual --yao "7,8,9,7,6,8" --question "求财"')
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
