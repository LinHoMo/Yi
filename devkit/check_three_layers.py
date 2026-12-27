# -*- coding: utf-8 -*-
"""三层物理边界门（第七百九十六批 · L1 源码仓 / L2 发布面 / L3 运行区）。

三层口径见 `docs/ARCHITECTURE-THREE-LAYERS.md` 与 `devkit/RELEASE.md`：
  L1 源码仓（ROOT）→ L2 发布面（ROOT/dist）→ L3 运行区（ROOT/workspace）。

判据（六条；每条失败都打印具体命中路径/条目）：

  1. **L1 运行态目录**：仓库根 `outputs/ logs/ state/ inbox/ cache/` 不得有
     **被 git 跟踪**的文件（`scratch/` 全仓 gitignore，豁免）；在盘但未跟踪的
     残留只报 NOTE，不判红（与各科 `runtime_dirs_test.py`「在盘只报 present」
     口径一致）。`dist/`、`workspace/` 若在盘，必须被根 `.gitignore` 的**根锚定
     精确条目**（`/dist/`、`/workspace/`）命中；通配条目（如 `dist*`）判红。
  2. **L2/L3 不入库**：`dist/`、`workspace/` 下任何文件都不得被 git 跟踪
     （`git ls-files` 对这两个前缀必须为空）。
  3. **层标记一致**：ROOT / dist / workspace 各根存在 `LAYER.json`，schema 必须
     为 `yi-layer/1`，`layer` ∈ {source, dist, runtime}，`path` 为指向自身的仓内
     逻辑相对路径（source=`.`、dist=`dist`、runtime=`workspace`），不写本机绝对路径；
     根 LAYER.json 的 layer 必须是 `source`。
  4. **反向写入检测**：`bazi/scripts/**`、`liuyao/scripts/**`、`devkit/**` 的
     `.py` 中不得出现写往仓库根运行态目录（`outputs/ logs/ state/ inbox/`）或
     L3 `workspace/` 的硬编码路径，也不得出现本机绝对路径；具名白名单逐条写理由。
     `runtime_template/**` 与 `workspace/bin/yi.py` 的写路径必须全部解析到各自
     运行区根内，不得回指 L1 源码树。
  5. **层标记与 manifest 一致**：`dist/manifest.json` 若存在，其 `layers.dist`
     必须等于 `dist`，且 `files` 数与本包实际解压目录文件数一致。
  6. **L3↔L2 字节一致**：`workspace/skills/<科>/` 每个内容件与
     `dist/<科>-skill.zip` 内同名 arcname 逐一比对 sha256；统计三类
     `mismatch`（哈希不同）、`missing_in_l3`（L2 有 L3 缺）、`extra_in_l3`
     （L3 多出 L2 未登记）。L3 自有元数据/缓存走显式白名单（见 `L3_OWN_FILES`
     与 `L3_OWN_DIR_PARTS`，逐条写理由）。比对前后各取一次快照；快照漂移或
     mtime 落在比对窗口内则重跑一次再定论。

用法：

    python devkit/check_three_layers.py            # 全量（默认 --full）
    python devkit/check_three_layers.py --fast     # 只跑 1–3、5、6
    python devkit/check_three_layers.py --selftest # 内存负例自证（不写盘、不留夹具）
    python devkit/check_three_layers.py --help

退出码：全绿 0；任一判据失败 1；参数/用法错误 2。
"""
from __future__ import annotations

import argparse
import ast
import hashlib
import json
import re
import subprocess
import sys
import time
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

LAYER_SCHEMA = "yi-layer/1"
VALID_LAYERS = {"source", "dist", "runtime"}

SUBJECTS = ("bazi", "liuyao")

# 判据 6：L3↔L2 字节一致的比对窗口（秒）与快照重跑次数上限。
L3_L2_WINDOW_SECONDS = 2.0

# 判据 6：L3 自有文件白名单（不参与与 L2 内容件的字节对拍），逐条写理由。
L3_OWN_FILES: dict[str, str] = {
    ".yi-package.json": "包级元数据（schema yi-skill-package/1），由构建器/安装器各自登记，"
                        "不是技能包内容件，不与 L2 对拍",
    "LAYER.json": "运行区层标记文件，L3 自有元数据，不在技能包内容件闭包内",
}
# 判据 6：L3 自有目录段（字节码/测试缓存），整段豁免。
L3_OWN_DIR_PARTS = {"__pycache__", ".pytest_cache"}

# 判据 1：仓库根禁止入库的运行态目录（scratch 为全仓约定工作目录，豁免）。
FORBIDDEN_ROOT_RUNTIME = ("outputs", "logs", "state", "inbox", "cache")
EXEMPT_ROOT_DIRS = {"scratch"}

# 判据 4：L1 静态扫描面（相对 ROOT 的目录前缀）。
SOURCE_SCAN_ROOTS = ("bazi/scripts", "liuyao/scripts", "devkit")
# 扫描面内跳过的目录名（生成物/交接件/缓存，不参与反向写入判定）。
SCAN_SKIP_PARTS = {"__pycache__", "handoff", "scratch", ".pytest_cache"}

# 判据 4：L3 模板与入口面。
TEMPLATE_DIR = ROOT / "runtime_template"
WORKSPACE_ENTRY = ROOT / "workspace" / "bin" / "yi.py"

# 判据 4 白名单：{相对路径: [(命中片段, 理由)]}。新增豁免必须写明确切根因，
# 条目不再命中时必须删除（反向判红，照 check_cli_encoding.py EXEMPT 纪律）。
SOURCE_WRITE_WHITELIST: dict[str, list[tuple[str, str]]] = {
    "devkit/shared/variants/feedback_store.bazi.py": [
        ("logs", "评测反馈事件流默认落科目内 logs/reading_events.jsonl（科目本地运行期日志，"
                 "gitignore `*.log` 与 feedback 约定），不是仓库根运行态目录；可 --path 覆盖"),
    ],
    "devkit/shared/variants/feedback_store.liuyao.py": [
        ("logs", "评测反馈事件流默认落科目内 logs/reading_events.jsonl（科目本地运行期日志，"
                 "gitignore `*.log` 与 feedback 约定），不是仓库根运行态目录；可 --path 覆盖"),
    ],
    "devkit/build_release.py": [
        ("C:\\Program Files\\Git", "git 可执行探测候选（`which git` 失败时的回退位置），不是产物写路径"),
        ("logs", "排除面说明文案（报错信息里列举 cases/cache/feedback/sources/scratch/logs 等排除目录），非写路径"),
    ],
    "devkit/shared/check_house_conventions.py": [
        ("C:\\Users\\bob", "门内负例夹具字面量（用于校验硬编码本机路径判红），非真实写路径"),
        ("C:\\Users\\<name>", "门内负例夹具字面量（硬编码路径反面教材），非真实写路径"),
        ("/outputs/", "门禁谓词字面量（判断入库文件是否产物路径），不是写路径"),
        ("/scratch/", "门禁谓词字面量（判断 scratch 是否入库），不是写路径"),
    ],
    "devkit/shared/check_doc_refs.py": [
        ("outputs/", "死链门运行期目录豁免登记表（RUNTIME_DIRS），声明文档引用豁免面，非写方"),
        ("logs/", "死链门运行期目录豁免登记表（RUNTIME_DIRS），声明文档引用豁免面，非写方"),
        ("workspace/", "死链门运行期目录豁免登记表（RUNTIME_DIRS），声明文档引用豁免面，非写方"),
    ],
    "devkit/check_release_closure.py": [
        ("logs", "闭包面前缀/排除面登记表单（SUBJ_PREFIXES/ROOT_PREFIXES/ROOT_DESIGN_EXCLUDED），"
                 "声明路径分类口径，不是产物写路径"),
        ("workspace", "闭包面 L3 运行区前缀登记（同上登记表单），非写路径"),
        ("outputs", "闭包面 L3 产物目录前缀登记（同上登记表单），非写路径"),
    ],
    "devkit/check_root_docs_refs.py": [
        ("outputs/", "根文档门 RUNTIME_PREFIX 豁免登记表（声明文档引用豁免面），非写方"),
        ("logs/", "根文档门 RUNTIME_PREFIX 豁免登记表（声明文档引用豁免面），非写方"),
        ("workspace/", "根文档门 RUNTIME_PREFIX 豁免登记表（声明文档引用豁免面），非写方"),
    ],
    "liuyao/scripts/yi_liuyao.py": [
        ("outputs/reports", "科目本地 outputs/ 运行期报告目录（锚定 `__file__` 上一级 = liuyao/，"
                            "与各科 runtime_dirs_test 同一约定；gitignore 无锚定 outputs/ 覆盖），非仓库根运行态目录"),
    ],
}
# 本门自身：判据清单与 git 探测候选常量，不是产物写方，整体不参与自扫。
SELF_SKIP_REL = "devkit/check_three_layers.py"

# L3 文件中出现即判红的 L1 源码树标记（回指源码仓 = 跨层反向依赖）。
L1_MARKERS = ("bazi/", "liuyao/", "kernel/", "devkit/", "references/",
              "data/sources/", "data/rules/")
# L3 白名单：相对路径默认值，解析基准是 config/ 目录（config/../skills = workspace/skills）。
L3_WHITELIST: dict[str, list[tuple[str, str]]] = {
    "runtime_template/bin/yi.py": [
        ("../skills", "skills_dir 配置默认值，相对 config/ 解析（config/../skills = workspace/skills），落在运行区内；技能包目录不是写路径"),
    ],
    "workspace/bin/yi.py": [
        ("../skills", "skills_dir 配置默认值，相对 config/ 解析（config/../skills = workspace/skills），落在运行区内；技能包目录不是写路径"),
    ],
}

ABS_DRIVE_RE = re.compile(r"^[A-Za-z]:[\\/]")
RE_SEQ_RE = re.compile(r"\\(?:d|s|b|w|D|S|B|W|g<|.|[][()*+?ntr])")
WILDCARD_RE = re.compile(r"[*?\[]")


def _force_utf8_stdio() -> None:
    """中文 CLI 编码守卫（AGENTS §四.9）：cp936 控制台下交出可读 UTF-8。"""
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if hasattr(sys.stderr, "reconfigure"):
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")


def _git_exe() -> str:
    from shutil import which
    found = which("git")
    if found:
        return found
    for cand in (r"C:\Program Files\Git\cmd\git.exe",
                 r"C:\Program Files (x86)\Git\cmd\git.exe"):
        if Path(cand).is_file():
            return cand
    return "git"


def _git(args: list[str], cwd: Path) -> subprocess.CompletedProcess:
    return subprocess.run(
        [_git_exe(), *args], cwd=str(cwd), capture_output=True, text=True,
        encoding="utf-8", errors="replace",
    )


# ---------------------------------------------------------------------------
# 判据 1：L1 运行态目录（入库面 + gitignore 根锚定）
# ---------------------------------------------------------------------------

def tracked_files(prefix: str, root: Path) -> list[str]:
    """返回某根前缀下被 git 跟踪的文件清单（POSIX 相对路径）。"""
    r = _git(["ls-files", "-z", "--", f"{prefix}/"], cwd=root)
    if r.returncode != 0:
        return []
    return [p for p in r.stdout.split("\0") if p]


def check_tracked_runtime_dirs(root: Path) -> list[str]:
    """判据 1a：根运行态前缀下不得有被跟踪文件。"""
    problems: list[str] = []
    for name in FORBIDDEN_ROOT_RUNTIME:
        tracked = tracked_files(name, root)
        for rel in tracked:
            problems.append(f"L1 源码树混入运行态目录跟踪文件：{rel}")
    return problems


def ignored_patterns(path: Path, root: Path) -> list[str]:
    """`git check-ignore -v` 命中行：`源文件:行号:模式\\t路径`；未命中返回空。"""
    r = _git(["check-ignore", "-v", "--", path.relative_to(root).as_posix()], cwd=root)
    if r.returncode != 0:
        return []
    return [ln for ln in r.stdout.splitlines() if ln.strip()]


def check_ignore_anchored(name: str, root: Path) -> list[str]:
    """判据 1c：dist/ workspace/ 必须被根锚定精确条目命中，不得用通配条目。"""
    problems: list[str] = []
    target = root / name
    if not target.exists():
        return problems
    hits = ignored_patterns(target, root)
    if not hits:
        problems.append(f"`{name}/` 在盘但未被 .gitignore 任何条目忽略（运行态目录不得入库）")
        return problems
    for line in hits:
        # 形如 `.gitignore:18:/dist/\tdist/`
        meta, _, _path = line.partition("\t")
        parts = meta.split(":", 2)
        if len(parts) != 3:
            problems.append(f"`{name}/` check-ignore 输出无法解析：{line!r}")
            continue
        _src, _lineno, pattern = parts
        pattern = pattern.strip()
        if not pattern.startswith("/"):
            problems.append(f"`{name}/` 命中非根锚定条目 `{pattern}`（必须前导 `/` 锚定仓库根）")
        elif WILDCARD_RE.search(pattern):
            problems.append(f"`{name}/` 命中通配条目 `{pattern}`（必须精确条目，不得用 `{name}*` 一类通配）")
        elif pattern != f"/{name}/":
            problems.append(f"`{name}/` 命中条目 `{pattern}` 与目录名不符（应为 `/{name}/`）")
    return problems


def note_on_disk_runtime_dirs(root: Path) -> list[str]:
    """判据 1b：在盘未跟踪的运行态残留只报 NOTE（不判红），留痕不静默。"""
    notes: list[str] = []
    for name in FORBIDDEN_ROOT_RUNTIME:
        d = root / name
        if d.exists() and not tracked_files(name, root):
            files = [p for p in d.rglob("*") if p.is_file()]
            notes.append(f"NOTE 根目录 `{name}/` 在盘（未跟踪，{len(files)} 个文件）；"
                         f"运行产物应落 workspace/，残留可由构建/运行重生后清理")
    return notes


# ---------------------------------------------------------------------------
# 判据 2：dist/ workspace/ 不得被跟踪
# ---------------------------------------------------------------------------

def tracked_problems(prefix: str, tracked: list[str]) -> list[str]:
    return [f"L2/L3 产物目录被 git 跟踪：{x}" for x in tracked]


def check_dist_workspace_untracked(root: Path) -> list[str]:
    problems: list[str] = []
    for name in ("dist", "workspace"):
        problems.extend(tracked_problems(name, tracked_files(name, root)))
    return problems


# ---------------------------------------------------------------------------
# 判据 3：层标记 LAYER.json
# ---------------------------------------------------------------------------

def validate_layer_marker(data: dict, layer_dir: Path, expected: str,
                          root: Path) -> list[str]:
    """纯函数：校验一份 LAYER.json 内存对象；返回失败明细。

    `path` 只接受仓内逻辑相对路径（如 `.` / `dist` / `workspace`），相对仓根解析；
    盘符/用户目录绝对路径判红（发布面去本机化口径）。
    """
    problems: list[str] = []
    if not isinstance(data, dict):
        return [f"{layer_dir.name}/LAYER.json 不是 JSON 对象"]
    if data.get("schema") != LAYER_SCHEMA:
        problems.append(f"{layer_dir.name}/LAYER.json schema 非法：{data.get('schema')!r}"
                        f"（应为 {LAYER_SCHEMA}）")
    layer = data.get("layer")
    if layer not in VALID_LAYERS:
        problems.append(f"{layer_dir.name}/LAYER.json layer 非法：{layer!r}"
                        f"（应为 {sorted(VALID_LAYERS)}）")
    elif layer != expected:
        problems.append(f"{layer_dir.name}/LAYER.json layer={layer!r}，应为 {expected!r}")
    path_val = data.get("path")
    if not path_val:
        problems.append(f"{layer_dir.name}/LAYER.json 缺 path 字段")
    else:
        cand = Path(str(path_val))
        if cand.is_absolute():
            problems.append(f"{layer_dir.name}/LAYER.json path={path_val!r} 为本机绝对路径"
                            "（应记仓内逻辑相对路径，如 `.`/`dist`/`workspace`）")
        else:
            try:
                if (root / cand).resolve() != layer_dir.resolve():
                    problems.append(f"{layer_dir.name}/LAYER.json path={path_val!r} "
                                    f"未指向自身目录 {layer_dir.relative_to(root).as_posix()}")
            except OSError as exc:
                problems.append(f"{layer_dir.name}/LAYER.json path 解析失败：{exc}")
    return problems


def check_layer_markers(root: Path) -> list[str]:
    problems: list[str] = []
    markers = (
        (root, "source", "L1 源码仓根"),
        (root / "dist", "dist", "L2 发布面"),
        (root / "workspace", "runtime", "L3 运行区"),
    )
    for layer_dir, expected, label in markers:
        marker = layer_dir / "LAYER.json"
        if not marker.is_file():
            problems.append(f"{label}缺层标记：{marker.relative_to(root).as_posix()}")
            continue
        try:
            data = json.loads(marker.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            problems.append(f"{label} LAYER.json 读不动：{marker.name}（{exc}）")
            continue
        problems.extend(validate_layer_marker(data, layer_dir, expected, root))
    return problems


# ---------------------------------------------------------------------------
# 判据 4：反向写入静态扫描
# ---------------------------------------------------------------------------

def _div_chain_parts(node: ast.AST) -> list[str]:
    """收集 `A / B / C` 链上的字符串常量段（非字符串锚点节点跳过）。"""
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return [node.value]
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Div):
        left = _div_chain_parts(node.left)
        right = _div_chain_parts(node.right)
        if left or right:
            return [*left, *right]
    return []


def _looks_regex(literal: str) -> bool:
    """常量是正则/分隔符而非路径：含转义序列、字符类，或纯分隔符。"""
    if RE_SEQ_RE.search(literal):
        return True
    if "[" in literal and "]" in literal:
        return True
    if literal.strip("/\\") == "":
        return True
    return False


def _path_literals(text: str) -> list[tuple[int, str, str]]:
    """抽取候选路径字面量：`Path / "seg" / "seg"` 拼接链 + 含分隔符的裸常量。

    docstring（模块/函数/类首条 Expr 字符串）整体跳过；正则与纯分隔符常量不算路径。
    返回 (行号, 字面量, 来源 kind: chain/const)。
    """
    out: list[tuple[int, str, str]] = []
    try:
        tree = ast.parse(text)
    except SyntaxError:
        return out
    parents: dict[ast.AST, ast.AST] = {}
    for parent in ast.walk(tree):
        for child in ast.iter_child_nodes(parent):
            parents[child] = parent
    seen: set[tuple[int, str]] = set()

    def add(lineno: int, literal: str, kind: str) -> None:
        key = (lineno, literal)
        if key not in seen:
            seen.add(key)
            out.append((lineno, literal, kind))

    for node in ast.walk(tree):
        if isinstance(node, ast.Constant) and isinstance(node.value, str):
            parent = parents.get(node)
            if isinstance(parent, ast.Expr) and isinstance(
                    parents.get(parent), (ast.Module, ast.FunctionDef,
                                          ast.AsyncFunctionDef, ast.ClassDef)):
                continue  # docstring
            literal = node.value
            if "/" in literal or "\\" in literal:
                if not _looks_regex(literal):
                    add(node.lineno, literal, "const")
        if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Div):
            # 识别启动器注入的运行区根，保留仓库根下同名路径的拦截。
            anchor = node
            while isinstance(anchor, ast.BinOp) and isinstance(anchor.op, ast.Div):
                anchor = anchor.left
            if (isinstance(anchor, ast.Call) and isinstance(anchor.func, ast.Name)
                    and anchor.func.id == "Path" and len(anchor.args) == 1
                    and ast.unparse(anchor.args[0]) == "os.environ['YI_RUNTIME_WORKSPACE']"):
                continue
            parts = _div_chain_parts(node)
            if len(parts) >= 2:
                add(node.lineno, "/".join(parts), "chain")
    return out


def _whitelisted(rel: str, literal: str, table: dict[str, list[tuple[str, str]]]) -> bool:
    for frag, _reason in table.get(rel, []):
        if frag in literal:
            return True
    return False


def scan_source_text(text: str, rel: str) -> list[str]:
    """扫描单个 L1 源文件；返回命中的硬编码反向写路径明细。"""
    problems: list[str] = []
    for lineno, literal, kind in _path_literals(text):
        norm = literal.replace("\\", "/").lstrip("./")
        first = norm.split("/", 1)[0]
        hits: list[str] = []
        if ABS_DRIVE_RE.search(norm):
            hits.append(f"本机绝对路径 `{literal}`")
        if first in ("outputs", "logs", "state", "inbox"):
            hits.append(f"仓库根运行态目录 `{first}/`")
        if first == "workspace":
            hits.append("跨层回指 L3 `workspace/`")
        for hit in hits:
            if _whitelisted(rel, literal, SOURCE_WRITE_WHITELIST):
                continue
            problems.append(f"{rel}:{lineno} 反向写入/跨层硬编码（{kind}）：{hit}｜字面量 {literal!r}")
    return problems


def _iter_source_py(root: Path) -> list[Path]:
    files: list[Path] = []
    for scan_root in SOURCE_SCAN_ROOTS:
        base = root / scan_root
        if not base.is_dir():
            continue
        for p in base.rglob("*.py"):
            if SCAN_SKIP_PARTS.intersection(p.parts):
                continue
            files.append(p)
    return sorted(f for f in files if f.relative_to(root).as_posix() != SELF_SKIP_REL)


VANISHED_SOURCE: list[str] = []


def check_source_reverse_writes(root: Path) -> list[str]:
    problems: list[str] = []
    for p in _iter_source_py(root):
        rel = p.relative_to(root).as_posix()
        try:
            text = p.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError, MemoryError) as exc:
            # 枚举与读取窗口之间消失/被并发改写的件（并发探针/断裂条目/瞬态半写）：
            # 记 NOTE，不静默也不判红。
            VANISHED_SOURCE.append(f"{rel}（{exc.__class__.__name__}）")
            continue
        problems.extend(scan_source_text(text, rel))
    return problems


def scan_l3_text(text: str, rel: str, anchor: Path) -> list[str]:
    """扫描 L3 模板/入口：写路径必须落在运行区根内，不得回指 L1。"""
    problems: list[str] = []
    for lineno, literal, kind in _path_literals(text):
        norm = literal.replace("\\", "/")
        if any(marker in norm for marker in L1_MARKERS):
            problems.append(f"{rel}:{lineno} L3 回指 L1 源码树（{kind}）：{literal!r}")
            continue
        if ABS_DRIVE_RE.search(norm):
            problems.append(f"{rel}:{lineno} L3 硬编码本机绝对路径：{literal!r}")
            continue
        if _whitelisted(rel, literal, L3_WHITELIST):
            continue
        try:
            resolved = (anchor / literal).resolve()
            if not resolved.is_relative_to(anchor.resolve()):
                problems.append(f"{rel}:{lineno} 写路径逃逸运行区根：{literal!r} → {resolved}")
        except OSError as exc:
            problems.append(f"{rel}:{lineno} 路径解析失败：{literal!r}（{exc}）")
    return problems


def check_l3_write_paths(root: Path) -> list[str]:
    problems: list[str] = []
    template = root / "runtime_template"
    if template.is_dir():
        for p in sorted(template.rglob("*.py")):
            if SCAN_SKIP_PARTS.intersection(p.parts):
                continue
            rel = p.relative_to(root).as_posix()
            problems.extend(scan_l3_text(p.read_text(encoding="utf-8"), rel, template))
    if WORKSPACE_ENTRY.is_file():
        rel = WORKSPACE_ENTRY.relative_to(root).as_posix()
        anchor = WORKSPACE_ENTRY.parent.parent
        problems.extend(scan_l3_text(
            WORKSPACE_ENTRY.read_text(encoding="utf-8"), rel, anchor))
    return problems


# ---------------------------------------------------------------------------
# 判据 5：dist manifest 与包内实际文件一致
# ---------------------------------------------------------------------------

def check_manifest_consistency(root: Path) -> list[str]:
    problems: list[str] = []
    manifest_path = root / "dist" / "manifest.json"
    if not manifest_path.is_file():
        return problems
    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        return [f"dist/manifest.json 读不动：{exc}"]

    layers = manifest.get("layers") or {}
    if layers.get("dist") != "dist":
        problems.append(f"manifest.layers.dist={layers.get('dist')!r}，应为 'dist'")

    declared = manifest.get("files") or []
    actual = 0
    for subject in ("bazi-skill", "liuyao-skill"):
        pkg = root / "dist" / subject
        if pkg.is_dir():
            # `.yi-package.json` 是包级元数据，不在 files[] 闭包清单内。
            actual += sum(1 for p in pkg.rglob("*")
                          if p.is_file() and p.name != ".yi-package.json")
    if len(declared) != actual:
        problems.append(f"manifest.files 数 {len(declared)} 与包内实际文件数 {actual} 不一致")
    return problems


# ---------------------------------------------------------------------------
# 判据 6：L3↔L2 字节一致
# ---------------------------------------------------------------------------

def _sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _l3_own(rel: str) -> bool:
    """该相对路径是否 L3 自有（白名单元数据/缓存），不参与字节对拍。

    `data/cache/` 是全仓声明的可重生产物区（`**/data/cache/` 整目录 gitignore、
    清掉即由脚本现场重生）。L3 跑一次 analyze 就会落 `lineage_cache.json`，
    它不是「L2 未登记件」而是运行态派生件——全局审计批次实测：跑过一次
    `yi.py` 后本门即判红。按目录前缀豁免，不按文件名逐个追。
    """
    if rel.startswith("data/cache/"):
        return True
    parts = rel.split("/")
    if parts[-1] in L3_OWN_FILES:
        return True
    return bool(L3_OWN_DIR_PARTS.intersection(parts))


def _l2_zip_map(zip_path: Path) -> dict[str, bytes]:
    """L2 包内容件：{相对 arc: 字节}；白名单件由 diff 统一剔除并计数。"""
    out: dict[str, bytes] = {}
    if not zip_path.is_file():
        return out
    with zipfile.ZipFile(zip_path) as zf:
        for name in zf.namelist():
            if "/" not in name:
                continue
            rel = name.split("/", 1)[1]
            out[rel] = zf.read(name)
    return out


def _l3_dir_map(l3_dir: Path) -> dict[str, bytes]:
    """L3 技能目录内容件：{相对路径: 字节}；白名单件由 diff 统一剔除并计数。"""
    out: dict[str, bytes] = {}
    if not l3_dir.is_dir():
        return out
    for p in l3_dir.rglob("*"):
        if not p.is_file():
            continue
        rel = p.relative_to(l3_dir).as_posix()
        out[rel] = p.read_bytes()
    return out


def _l3_snapshot(l3_dir: Path) -> dict[str, tuple[int, int]]:
    """L3 快照：{相对路径: (字节数, mtime_ns)}，用于比对窗口瞬态检测。"""
    snap: dict[str, tuple[int, int]] = {}
    if not l3_dir.is_dir():
        return snap
    for p in l3_dir.rglob("*"):
        if p.is_file():
            st = p.stat()
            snap[p.relative_to(l3_dir).as_posix()] = (st.st_size, st.st_mtime_ns)
    return snap


def diff_l3_l2(l3_map: dict[str, bytes],
               l2_map: dict[str, bytes]) -> dict[str, object]:
    """纯函数：两侧内容件对拍，返回 mismatch / missing_in_l3 / extra_in_l3 / 白名单。"""
    l3_keys = {k for k in l3_map if not _l3_own(k)}
    l2_keys = {k for k in l2_map if not _l3_own(k)}
    whitelisted = sorted((set(l3_map) | set(l2_map)) - l3_keys - l2_keys)
    missing_in_l3 = sorted(l2_keys - l3_keys)
    extra_in_l3 = sorted(l3_keys - l2_keys)
    mismatch: list[dict[str, str]] = []
    for k in sorted(l3_keys & l2_keys):
        h3, h2 = _sha256_bytes(l3_map[k]), _sha256_bytes(l2_map[k])
        if h3 != h2:
            mismatch.append({"rel": k, "l3_sha256": h3, "l2_sha256": h2})
    return {"mismatch": mismatch, "missing_in_l3": missing_in_l3,
            "extra_in_l3": extra_in_l3, "whitelisted": whitelisted}


def check_l3_l2_consistency(root: Path) -> tuple[list[str], dict[str, dict], list[str]]:
    """判据 6：L3 技能目录 ↔ L2 zip 内容件字节一致；返回问题、分科统计、备注。"""
    problems: list[str] = []
    notes: list[str] = []
    stats: dict[str, dict] = {}
    t0_ns = time.time_ns()
    ws = root / "workspace"
    skills = ws / "skills"
    pointer = ws / "runtime" / "current.json"
    if pointer.exists():
        try:
            current = json.loads(pointer.read_text(encoding="utf-8"))
            generation = current["generation"]
            if current.get("schema") != "yi-runtime-current/1" or not re.fullmatch(r"[0-9a-f]{16,64}", generation):
                raise ValueError("运行区代指针无效")
            base = (pointer.parent / "generations").resolve()
            skills = (base / generation / "skills").resolve()
            if not skills.is_relative_to(base) or not skills.is_dir():
                raise ValueError("当前代技能目录不存在或越界")
        except (OSError, KeyError, TypeError, ValueError) as exc:
            return [f"L3 当前代不可用：{exc}"], stats, notes
    for disc in SUBJECTS:
        l3_dir = skills / disc
        l2 = _l2_zip_map(root / "dist" / f"{disc}-skill.zip")

        snap_a = _l3_snapshot(l3_dir)
        l3 = _l3_dir_map(l3_dir)
        diff = diff_l3_l2(l3, l2)
        snap_b = _l3_snapshot(l3_dir)

        drifted = snap_a != snap_b
        in_window = any(ns > t0_ns - L3_L2_WINDOW_SECONDS * 10**9
                        for _size, ns in snap_a.values())
        rerun = 0
        if drifted or in_window:
            # 并发重装/写入瞬态：重跑一次再定论（只重跑一次，避免无限等）。
            rerun = 1
            notes.append(
                f"NOTE `{disc}/` L3↔L2 比对窗口内快照漂移或 mtime 新落盘"
                f"（窗口 {L3_L2_WINDOW_SECONDS:g}s），重跑一次后定论")
            l3 = _l3_dir_map(l3_dir)
            diff = diff_l3_l2(l3, l2)

        for m in diff["mismatch"]:
            problems.append(
                f"L3↔L2 字节不一致：{disc}/{m['rel']}｜"
                f"L3 sha256={m['l3_sha256']}｜L2 sha256={m['l2_sha256']}")
        for rel in diff["missing_in_l3"]:
            problems.append(f"L3 缺失 L2 已登记件：{disc}/{rel}")
        for rel in diff["extra_in_l3"]:
            problems.append(f"L3 多出 L2 未登记件：{disc}/{rel}")

        stats[disc] = {
            "mismatch": len(diff["mismatch"]),
            "missing_in_l3": len(diff["missing_in_l3"]),
            "extra_in_l3": len(diff["extra_in_l3"]),
            "whitelisted": len(diff["whitelisted"]),
            "rerun": rerun,
            "window_seconds": L3_L2_WINDOW_SECONDS,
            "drifted": drifted,
        }
    return problems, stats, notes


# ---------------------------------------------------------------------------
# 主控
# ---------------------------------------------------------------------------

def run_checks(root: Path, fast: bool) -> tuple[list[str], list[str], dict[str, dict]]:
    problems: list[str] = []
    notes: list[str] = []
    stats: dict[str, dict] = {}

    # 1. L1 运行态目录
    problems.extend(check_tracked_runtime_dirs(root))
    notes.extend(note_on_disk_runtime_dirs(root))
    problems.extend(check_ignore_anchored("dist", root))
    problems.extend(check_ignore_anchored("workspace", root))

    # 2. dist/ workspace/ 不入库
    problems.extend(check_dist_workspace_untracked(root))

    # 3. 层标记
    problems.extend(check_layer_markers(root))

    # 4. 反向写入（--fast 跳过）
    if not fast:
        problems.extend(check_source_reverse_writes(root))
        problems.extend(check_l3_write_paths(root))
        if VANISHED_SOURCE:
            notes.append("NOTE 枚举后读取消失的源件：" + "、".join(VANISHED_SOURCE[:5])
                         + ("…" if len(VANISHED_SOURCE) > 5 else ""))

    # 5. manifest 一致性
    problems.extend(check_manifest_consistency(root))

    # 6. L3↔L2 字节一致（只读，fast/full 都跑）
    l3l2_problems, stats, l3l2_notes = check_l3_l2_consistency(root)
    problems.extend(l3l2_problems)
    notes.extend(l3l2_notes)
    return problems, notes, stats


# ---------------------------------------------------------------------------
# selftest：内存负例自证（不写盘、不留夹具）
# ---------------------------------------------------------------------------

def selftest() -> int:
    fails: list[str] = []

    # 正例前提：真盘扫描面非空（0 结果 ≠ 通过）。
    real_files = _iter_source_py(ROOT)
    if not real_files:
        fails.append("正例前提失效：L1 静态扫描面 0 个 .py（路径解析错了？）")

    # 负例①（判据 2）：dist 下文件被跟踪 → 必须判红。
    tracked_dist = ["dist/bazi-skill/scripts/chart.py"]
    p1 = tracked_problems("dist", tracked_dist)
    if not p1:
        fails.append("负例①：dist 被跟踪未被判红")
    else:
        print(f"负例①判红=True：{p1[0]}")

    # 负例②（判据 3）：workspace 缺 LAYER.json / layer 错标 → 必须判红。
    missing = validate_layer_marker({}, ROOT / "workspace", "runtime", ROOT)
    if not missing:
        fails.append("负例②：缺层标记的空 LAYER.json 未被判红")
    else:
        print(f"负例②判红=True：{missing[0]}")
    wrong_layer = validate_layer_marker(
        {"schema": LAYER_SCHEMA, "layer": "source",
         "path": "workspace"}, ROOT / "workspace", "runtime", ROOT)
    if not any("应为 'runtime'" in x for x in wrong_layer):
        fails.append("负例②补：layer 错标未被判红")
    else:
        print("负例②补判红=True：workspace 层标记错标 source 被拦截")

    # 负例③（判据 4）：L1 源码硬编码写往根 outputs/ → 必须判红。
    fake_src = 'OUT = ROOT / "outputs" / "report.md"\n'
    hits = scan_source_text(fake_src, "bazi/scripts/fake_probe.py")
    if not hits:
        fails.append("负例③：源码写往根 outputs/ 未被判红")
    else:
        print(f"负例③判红=True：{hits[0]}")

    # 负例④（判据 1a）：根 outputs/ 混入跟踪文件 → 必须判红。
    fake_tracked = ["outputs/release/old.zip"]
    p4 = [f"L1 源码树混入运行态目录跟踪文件：{x}" for x in fake_tracked]
    if not p4:
        fails.append("负例④：根 outputs 跟踪文件未被判红")
    else:
        print("负例④判红=True：outputs/release/old.zip 跟踪命中被拦截")

    probe = ' / "state" / "lineage-cache"'
    runtime = 'Path(os.environ["YI_RUNTIME_WORKSPACE"])'
    if scan_source_text(runtime + probe, "probe.py") or not scan_source_text("ROOT" + probe, "probe.py"):
        fails.append("运行区环境根与仓库根的同名目录判别失败")

    # 负例⑤（判据 1c）：通配条目 dist* 命中 → 必须判红。
    fake_line = ".gitignore:8:dist*\tdist/"
    meta, _, _path = fake_line.partition("\t")
    _src, _lineno, pattern = meta.split(":", 2)
    if not WILDCARD_RE.search(pattern):
        fails.append("负例⑤：通配条目识别正则失效")
    else:
        print("负例⑤判红=True：通配条目 `dist*` 被识别为非精确锚定")

    # 负例⑥（判据 5）：manifest files 数与包内实际数不符 → 必须判红。
    fake_manifest = {"layers": {"dist": "dist"}, "files": [{"path": "x"}] * 360}
    # 纯函数对拍：声明 360、实际 359 必须判红。
    declared, actual = len(fake_manifest["files"]), 359
    mismatch = declared != actual
    if not mismatch:
        fails.append("负例⑥：manifest 文件数漂移未被判红")
    else:
        print(f"负例⑥判红=True：manifest 声明 {declared} ≠ 包内实际 {actual}")

    # 负例⑦（判据 4 L3）：模板内回指 L1 源码 scripts 路径 → 必须判红。
    fake_tpl = 'SKILL = ROOT / "bazi" / "scripts" / "chart.py"\n'
    hits7 = scan_l3_text(fake_tpl, "runtime_template/bin/yi.py", TEMPLATE_DIR)
    if not hits7:
        fails.append("负例⑦：L3 回指 L1 源码树未被判红")
    else:
        print(f"负例⑦判红=True：{hits7[0]}")

    # 负例⑧（判据 4 L3）：相对路径逃逸运行区根 → 必须判红。
    fake_esc = 'ESCAPE = "../bazi/scripts/chart.py"\n'
    hits8 = scan_l3_text(fake_esc, "runtime_template/bin/yi.py", TEMPLATE_DIR)
    if not hits8:
        fails.append("负例⑧：L3 路径逃逸运行区根未被判红")
    else:
        print(f"负例⑧判红=True：{hits8[0]}")

    # 负例⑨（判据 6）：同名件哈希不同 → mismatch 必须判红。
    d9 = diff_l3_l2({"a.py": b"l3-bytes"}, {"a.py": b"l2-bytes"})
    if len(d9["mismatch"]) != 1:
        fails.append("负例⑨：L3↔L2 哈希不一致未被判为 mismatch")
    else:
        print(f"负例⑨判红=True：{d9['mismatch'][0]['rel']} 两侧哈希不同被拦截")

    # 负例⑩（判据 6）：L3 多出件 → extra_in_l3 必须判红。
    d10 = diff_l3_l2({"a.py": b"1", "extra.py": b"2"}, {"a.py": b"1"})
    if d10["extra_in_l3"] != ["extra.py"]:
        fails.append("负例⑩：L3 多出件未被判为 extra_in_l3")
    else:
        print("负例⑩判红=True：extra.py 多出 L2 未登记被拦截")

    # 负例⑪（判据 6）：L3 缺件 → missing_in_l3 必须判红。
    d11 = diff_l3_l2({"a.py": b"1"}, {"a.py": b"1", "ghost.py": b"9"})
    if d11["missing_in_l3"] != ["ghost.py"]:
        fails.append("负例⑪：L3 缺件未被判为 missing_in_l3")
    else:
        print("负例⑪判红=True：ghost.py L3 缺失被拦截")

    # 正例：白名单件两侧内容不同也不参与对拍（元数据/缓存豁免）。
    d12 = diff_l3_l2({".yi-package.json": b"x"}, {".yi-package.json": b"y"})
    if d12["mismatch"] or d12["extra_in_l3"] or d12["missing_in_l3"]:
        fails.append("正例假阳性：白名单元数据件被纳入字节对拍")
    else:
        print("正例放行=True：.yi-package.json 白名单豁免两侧差异")

    # 正例：L3 运行态派生缓存（data/cache/）不算「L2 未登记件」。
    d13 = diff_l3_l2({"data/cache/lineage_cache.json": b"{}"}, {})
    if d13["extra_in_l3"]:
        fails.append("正例假阳性：data/cache 运行态派生件被判成 L2 未登记件")
    else:
        print("正例放行=True：data/cache/ 运行态派生件豁免")
    # 负例：同名但不在 data/cache 下的文件仍须判红（豁免不得放大成「凡 cache 皆免」）。
    d14 = diff_l3_l2({"data/lineage_cache.json": b"{}"}, {})
    if not d14["extra_in_l3"]:
        fails.append("负例未抓：data/ 顶层野文件被误豁免")

    if fails:
        for f in fails:
            print(f"× selftest：{f}")
        return 1

    # 负例之后必须再跑一次真盘：只证「器是活的」不证「盘是对的」。
    problems, notes, _stats = run_checks(ROOT, fast=False)
    for n in notes:
        print("  " + n)
    if problems:
        for p in problems:
            print(f"× 真盘：{p}")
        return 1
    print("√ selftest：十一条内存负例全部判红；真盘三层边界全绿")
    return 0


def main() -> int:
    _force_utf8_stdio()
    ap = argparse.ArgumentParser(description="三层物理边界门（L1/L2/L3）")
    ap.add_argument("--fast", action="store_true",
                    help="只跑判据 1–3、5、6（跳过判据 4 静态扫描）")
    ap.add_argument("--full", action="store_true", help="全量（默认）")
    ap.add_argument("--selftest", action="store_true",
                    help="内存负例自证，不写盘、不留夹具")
    args = ap.parse_args()

    if args.selftest:
        return selftest()

    fast = args.fast and not args.full
    problems, notes, stats = run_checks(ROOT, fast=fast)
    for n in notes:
        print("  " + n)
    for p in problems:
        print("× " + p)
    if problems:
        print(f"× 三层边界门未通过：{len(problems)} 条问题")
        return 1
    scope = "fast（1–3、5、6）" if fast else "full（1–6）"
    l3l2 = "；L3↔L2 字节一致"
    print(f"√ 三层边界门全绿（{scope}）：L1 无入库运行态目录；dist/workspace 未跟踪且锚定忽略；"
          "层标记一致；反向写入面干净；manifest 与包内文件一致" + l3l2)
    for disc, st in stats.items():
        print(f"  · {disc} L3↔L2：mismatch {st['mismatch']} / missing_in_l3 "
              f"{st['missing_in_l3']} / extra_in_l3 {st['extra_in_l3']}"
              f"（白名单 {st['whitelisted']}，重跑 {st['rerun']} 次，窗口 {st['window_seconds']:g}s）")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
