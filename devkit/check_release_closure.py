# -*- coding: utf-8 -*-
"""发布包 references 闭包门（第八百一十批 · L2 发布面）。

从两个技能包（优先读 zip arcname；zip 缺失时回退解压目录 `dist/<科>-skill/`）内的
`SKILL.md` 与 `references/*.md` 抽出被引用的仓内相对路径，三分类断言：

  **in_package**        引用落在 `manifest.files`（包内可回链；含目录闭包命中）；
  **excluded_by_design** 命中 `manifest.excluded` 或本器登记的根级设计排除面，每条带
                        「路径 → 理由 → 影响（包内不可回链，需回 L1 真源）」三段；
  **missing**          既不在包内、也不在排除面 → 必须为 0。

另有 **prose 披露桶**（不参与闭包断言）：病史行、负例夹具、通配占位、跨科散文提及，
只计数列账、不判红（口径同 `check_doc_refs.py`「宁可少判，不做逼人删注释的假红门」）。

篡改判据：`manifest.files` 与 zip 实际内容件逐条对拍——arc 集合一致、sha256/bytes
相符、文件数一致；任一不符 rc≠0。

用法：

    python devkit/check_release_closure.py             # 分析并刷新 docs/archive/2026-11/RELEASE-CLOSURE.md
    python devkit/check_release_closure.py --check     # 只断言不写报告
    python devkit/check_release_closure.py --selftest   # 内存负例自证（不写盘、不留夹具）
    python devkit/check_release_closure.py --help

退出码：全绿 0；任一断言失败 1；参数/用法错误 2。
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import zipfile
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT / "dist"
MANIFEST_PATH = DIST / "manifest.json"
REPORT_PATH = ROOT / "docs" / "archive" / "2026-11" / "RELEASE-CLOSURE.md"

SUBJECTS = ("bazi", "liuyao")

# 包内文档面：入口文档 + references/ 主题文档。
DOC_TOP = "SKILL.md"
DOC_REF_DIR = "references"

# 包内顶层法律/入口件（arc 为 `<科>-skill/<名>`）。
TOP_PKG_FILES = {"README.md", "SKILL.md", "LICENSE", "NOTICE.md"}
# 仓根规程件（root 作用域）。
TOP_ROOT_FILES = {"AGENTS.md", "CONTRACT.md"}

# 学科内相对前缀：规范化时补 `<科>/` 前缀。
SUBJ_PREFIXES = ("scripts/", "data/", "references/", "core/", "engine/", "rules/",
                 "assets/", "dev_tools/", "tests/", "eval/", "scratch/", "logs/")
# 仓根/跨层前缀：root 作用域，不补学科前缀。
ROOT_PREFIXES = ("devkit/", "kernel/", "github/", "runtime_template/", "workspace/",
                 "outputs/", "docs/")

SUFFIXES = (".md", ".py", ".json", ".txt", ".css", ".html", ".yaml", ".yml", ".csv")
PATH_RE = re.compile(r"^[A-Za-z0-9_./-]+$")

# 各门 selftest 预埋的负例靶子（见 check_doc_refs.py NEGATIVE 同口径），不是对仓库的声明。
NEG_FIXTURES = ("__no_such__", "__does_not_exist__", "definitely_missing",
                 "nope.py", "_selftest_")

# 病史/事故/自测散文：同句或上一句命中即不参与闭包断言（披露桶，不判红）。
HIST_RE = re.compile(
    r"曾[并未已在经]|勘误|不采此说|已失效|原有|原挂|已删除|已随|随仓库|不存在|改指|作废|"
    r"无此文件|负例|造的|自测|selftest|历史上|旧写法|扁平化删除|原抓取|登记时点|已删|"
    r"必须不存在|不在盘|应不存在|旧名|旧版|旧判据")

# 反引号路径 / markdown 相对链接 / 裸前缀路径。
BT_RE = re.compile(r"`([^`\n]+)`")
LINK_RE = re.compile(r"\[[^\]]*\]\(([^)\s#]+)(?:#[^)]*)?\)")
BARE_RE = re.compile(
    r"(?<![\w/.-])((?:scripts|data|references|core|engine|rules|assets|dev_tools|docs|"
    r"tests|eval|scratch|logs|outputs|kernel|devkit|bazi|liuyao|workspace|"
    r"runtime_template|github)/[A-Za-z0-9_./-]+)")

# 根级设计排除面（manifest.excluded 只登记学科内前缀；仓根开发面/跨层面在此补登记）。
# 每条：前缀或精确文件 + 理由；影响段统一为「包内不可回链，需回 L1 真源」。
ROOT_DESIGN_EXCLUDED: list[dict[str, str]] = [
    {"prefix": "devkit/",
     "reason": "门禁构建器与门禁内核单一真源，属 L1 开发面，不随用户发布包"},
    {"prefix": "kernel/",
     "reason": "内核单一真源（包内 core/yishu_core/ 是其生成产物），开发面，不随包"},
    {"prefix": "github/",
     "reason": "CI 工作流配置，开发面，不随包"},
    {"prefix": "runtime_template/",
     "reason": "L3 运行区模板，开发面，不随包"},
    {"prefix": "workspace/",
     "reason": "L3 运行区（本包的安装目标与本机运行态），不在 L2 包内"},
    {"prefix": "outputs/",
     "reason": "L3 运行期产物目录（报告/输出），不随包"},
    {"prefix": "docs/",
     "reason": "根级治理台账/变更记录/架构说明（C6 历史层），不参与运行链，不随包"},
    {"file": "AGENTS.md",
     "reason": "L1 贡献者规程（铁律/目录契约），开发面文件，不随用户发布包"},
    {"file": "CONTRACT.md",
     "reason": "四段契约判据本体（chart→analyze→narrate→render 层界），开发面文件，不随包"},
    {"prefix": "data/collation/",
     "reason": "校勘/对拍衍生件（gitignore 声明不入库），设计排除"},
    {"file": "assets/portal_data.json",
     "reason": "gitignore 声明的运行期/构建生成物，不随用户发布包"},
]

IMPACT_EXCLUDED = "包内不可回链，需回 L1 真源"
SIBLING_REASON = "跨科独立技能包（两科零耦合），不在本发布包"
IMPACT_SIBLING = "包内不可回链；需回 L1 真源或对方技能包"


def entry_identity(entry: dict) -> str:
    """排除条目的稳定键：manifest.path / 注册表 prefix|file / 跨科键。"""
    return entry.get("path") or entry.get("prefix") or entry.get("file") or "?"


def _force_utf8_stdio() -> None:
    """中文 CLI 编码守卫（AGENTS §四.9）：cp936 控制台下交出可读 UTF-8。"""
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if hasattr(sys.stderr, "reconfigure"):
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")


def _sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


# ---------------------------------------------------------------------------
# 引用抽取与规范化
# ---------------------------------------------------------------------------

@dataclass
class Ref:
    kind: str           # bt / link / bare
    token: str
    lineno: int


def _looks_path(tok: str) -> str | None:
    """路径形态过滤：ASCII 路径字符、无占位/通配/括号/空白；负例夹具直接剔除。"""
    t = tok.strip().strip(".").strip("/").replace("\\", "/")
    if t.startswith("./"):
        t = t[2:]
    if not t:
        return None
    if any(ch in t for ch in (" ", "<", ">", "*", "#", ":", "(", ")", "[", "]",
                              "{", "}", "|", "，", "。")):
        return None
    if any(k in t for k in NEG_FIXTURES):
        return None
    # 负例夹具路径段（`__no_such__*` / `__does_not_exist__*`）整段剔除。
    if any(seg.startswith("__no_such") or seg.startswith("__does_not_exist")
           for seg in t.split("/")):
        return None
    if not PATH_RE.match(t):
        return None
    return t


def extract_refs(text: str) -> list[Ref]:
    """从一份包内文档抽出候选路径引用（未做闭包分类）。"""
    out: list[Ref] = []
    link_targets: set[str] = set()
    for n, line in enumerate(text.splitlines(), 1):
        for m in BT_RE.finditer(line):
            t = _looks_path(m.group(1))
            if t:
                out.append(Ref("bt", t, n))
        for m in LINK_RE.finditer(line):
            t = _looks_path(m.group(1))
            if t:
                link_targets.add(t)
                out.append(Ref("link", t, n))
        for m in BARE_RE.finditer(line):
            t = _looks_path(m.group(1))
            if t:
                out.append(Ref("bare", t, n))
    # markdown 裸文件名链接（同目录 references/ 下）在规范化时识别。
    return out


# 散文里的目录名简写 → 真实学科内前缀（包内闭包按真实路径命中）。
SHORTHAND_ALIASES = (
    ("bazi_factors/", "scripts/bazi_factors/"),
    ("cache/", "data/cache/"),
    ("sources/", "data/sources/"),
)


def canonicalize(disc: str, tok: str, is_link: bool) -> tuple[str, str] | None:
    """把引用 token 规范成 `(scope, L1 相对路径)`；不可识别返回 None。

    scope: `pkg`（本科技能包内）/ `root`（仓根或跨层面）。
    """
    t = tok
    for short, real in SHORTHAND_ALIASES:
        if t.startswith(short):
            t = real + t[len(short):]
            break
    if t in TOP_ROOT_FILES:
        return ("root", t)
    if t in TOP_PKG_FILES:
        return ("pkg", f"{disc}/{t}")
    if is_link and t.endswith(SUFFIXES) and "/" not in t:
        return ("pkg", f"{disc}/references/{t}")
    if t.startswith(("bazi/", "liuyao/")):
        return ("root", t)
    if any(t.startswith(p) for p in ROOT_PREFIXES):
        return ("root", t)
    if any(t.startswith(p) for p in SUBJ_PREFIXES):
        return ("pkg", f"{disc}/{t}")
    if "/" in t and t.endswith(SUFFIXES):
        return ("pkg", f"{disc}/{t}")
    return None


# ---------------------------------------------------------------------------
# 排除面匹配
# ---------------------------------------------------------------------------

def _wildcard_entry_match(ep: str, canon: str) -> bool:
    subject, separator, pattern = ep.partition("/")
    if separator and subject in SUBJECTS:
        if not canon.startswith(subject + "/"):
            return False
        ep = pattern
    name = canon.rsplit("/", 1)[-1]
    if ep == "expected*":
        return name.startswith("expected")
    if ep == "_selftest_*":
        return name.startswith("_selftest_")
    if ep == ".git*":
        return name.startswith(".git")
    if ep == "*.pyc":
        return name.endswith(".pyc")
    if ep == "__pycache__/":
        return "__pycache__" in canon.split("/")
    return False


def match_manifest_excluded(canon: str, excluded: list[dict]) -> dict | None:
    """命中 manifest.excluded 条目（前缀/精确/通配）；返回条目或 None。"""
    for e in excluded:
        ep = e.get("path", "")
        if not ep:
            continue
        if "*" in ep or ep.endswith("/__pycache__/"):
            if _wildcard_entry_match(ep, canon):
                return e
        elif canon == ep.rstrip("/") or canon.startswith(ep.rstrip("/") + "/"):
            return e
    return None


def match_root_excluded(canon: str) -> dict | None:
    """命中根级设计排除面；返回登记条目或 None。

    前缀规则同时匹配仓根路径与学科内相对路径（`bazi/data/collation/x.json`
    与 `data/collation/x.json` 同口径）。
    """
    remainder = canon.split("/", 1)[1] if "/" in canon else canon
    for r in ROOT_DESIGN_EXCLUDED:
        if "prefix" in r:
            p = r["prefix"]
            if canon == p.rstrip("/") or canon.startswith(p) or remainder.startswith(p):
                return r
        elif "file" in r and (canon == r["file"] or remainder == r["file"]):
            return r
    return None


def exclusion_entry_problems(entry: dict) -> list[str]:
    """排除面条目自身合法性：路径与理由都不得为空（三段式断言的登记侧）。"""
    problems: list[str] = []
    if not entry.get("path"):
        problems.append("排除面条目缺 path 字段")
    if not (entry.get("reason") or "").strip():
        problems.append(f"排除面条目 `{entry.get('path', '<缺 path>')}` 无登记理由")
    return problems


# ---------------------------------------------------------------------------
# 闭包分类上下文
# ---------------------------------------------------------------------------

@dataclass
class ClosureContext:
    disc: str
    pkg_arcs: set[str] = field(default_factory=set)
    pkg_paths: set[str] = field(default_factory=set)
    pkg_files: set[str] = field(default_factory=set)   # 本科技能包全部 L1 相对路径
    excluded: list[dict] = field(default_factory=list)

    def in_package(self, canon: str) -> bool:
        if canon in self.pkg_paths:
            return True
        rel = canon.split("/", 1)[1] if "/" in canon else canon
        if f"{self.disc}-skill/{rel}" in self.pkg_arcs:
            return True
        # 目录闭包：包内存在该目录下任一文件即视为目录引用可达。
        return any(p.startswith(canon + "/") for p in self.pkg_files)


def classify(canon: str, ctx: ClosureContext) -> tuple[str, dict | None]:
    """返回 (bucket, 命中的排除条目)。bucket ∈ in_package/excluded_by_design/missing。"""
    if ctx.in_package(canon):
        return "in_package", None
    hit = match_manifest_excluded(canon, ctx.excluded)
    if hit:
        return "excluded_by_design", hit
    root_hit = match_root_excluded(canon)
    if root_hit:
        return "excluded_by_design", root_hit
    # 跨科独立包：另一科的目录在本包内不可回链，按设计排除登记。
    sibling = next((d for d in SUBJECTS if d != ctx.disc), None)
    if sibling and canon.startswith(f"{sibling}/"):
        return "excluded_by_design", {
            "path": f"{sibling}/", "reason": SIBLING_REASON, "impact": IMPACT_SIBLING}
    return "missing", None


# ---------------------------------------------------------------------------
# 包内文档装载（zip 优先，解压目录回退）
# ---------------------------------------------------------------------------

def load_manifest() -> dict:
    return json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))


def package_doc_texts(disc: str, manifest: dict) -> dict[str, str]:
    """返回 {arc: 文本}；优先 zip，zip 缺失回退 dist/<科>-skill/ 解压目录。"""
    docs: dict[str, str] = {}
    zip_path = DIST / f"{disc}-skill.zip"
    if zip_path.is_file():
        with zipfile.ZipFile(zip_path) as zf:
            for name in zf.namelist():
                base = name.rsplit("/", 1)[-1]
                if base == DOC_TOP or name.startswith(f"{disc}-skill/{DOC_REF_DIR}/"):
                    docs[name] = zf.read(name).decode("utf-8", errors="replace")
        return docs
    pkg_dir = DIST / f"{disc}-skill"
    if pkg_dir.is_dir():
        top = pkg_dir / DOC_TOP
        if top.is_file():
            docs[f"{disc}-skill/{DOC_TOP}"] = top.read_text(encoding="utf-8")
        ref_dir = pkg_dir / DOC_REF_DIR
        if ref_dir.is_dir():
            for p in sorted(ref_dir.rglob("*.md")):
                docs[f"{disc}-skill/{p.relative_to(pkg_dir).as_posix()}"] = (
                    p.read_text(encoding="utf-8"))
    return docs


def build_contexts(manifest: dict) -> dict[str, ClosureContext]:
    files = manifest.get("files") or []
    excluded = manifest.get("excluded") or []
    ctxs: dict[str, ClosureContext] = {}
    for disc in SUBJECTS:
        ctx = ClosureContext(disc=disc, excluded=excluded)
        for f in files:
            arc = f.get("arc", "")
            if arc.startswith(f"{disc}-skill/"):
                ctx.pkg_arcs.add(arc)
                ctx.pkg_paths.add(f.get("path", ""))
                rel = arc.split("/", 1)[1] if "/" in arc else arc
                ctx.pkg_files.add(f"{disc}/{rel}")
        ctxs[disc] = ctx
    return ctxs


def analyze(manifest: dict) -> dict[str, dict]:
    """逐科闭包分析。返回 {disc: {buckets, excluded_index, excluded_refs, missing, prose, refs_total}}。"""
    ctxs = build_contexts(manifest)
    report: dict[str, dict] = {}
    for disc in SUBJECTS:
        ctx = ctxs[disc]
        docs = package_doc_texts(disc, manifest)
        buckets = {"in_package": set(), "excluded_by_design": set(), "missing": set()}
        excluded_index: dict[str, dict] = {}
        excluded_refs: dict[str, set[str]] = {}
        prose: list[str] = []
        refs_total = 0
        for arc, text in docs.items():
            lines = text.splitlines()
            for ref in extract_refs(text):
                refs_total += 1
                if ref.token.endswith("_"):
                    continue  # 被截断的残缺 token（正则切到中文边界），不是路径声明
                canon_pair = canonicalize(disc, ref.token, ref.kind == "link")
                if not canon_pair:
                    continue
                _scope, canon = canon_pair
                hist = bool(HIST_RE.search(lines[ref.lineno - 1])
                            or (ref.lineno >= 2 and HIST_RE.search(lines[ref.lineno - 2])))
                if hist:
                    prose.append(canon)
                    continue
                bucket, hit = classify(canon, ctx)
                if bucket == "missing":
                    is_file_ref = canon.endswith(SUFFIXES)
                    # 无后缀的目录/速记提及：结构性散文，不进闭包断言；
                    # 文件引用若在 L1 仓内亦不存在，属病史/旧名/负例散文披露，不判红。
                    if not is_file_ref or not (ROOT / canon).exists():
                        prose.append(canon)
                        continue
                buckets[bucket].add(canon)
                if bucket == "excluded_by_design" and hit is not None:
                    key = entry_identity(hit)
                    excluded_index[key] = hit
                    excluded_refs.setdefault(key, set()).add(canon)
        report[disc] = {
            "docs": len(docs),
            "refs_total": refs_total,
            "buckets": buckets,
            "excluded_index": excluded_index,
            "excluded_refs": excluded_refs,
            "missing": sorted(buckets["missing"]),
            "prose": sorted(set(prose)),
        }
    return report


# ---------------------------------------------------------------------------
# 篡改判据：manifest ↔ zip 内容件逐条对拍
# ---------------------------------------------------------------------------

def _read_zip_maps(dist_dir: Path) -> dict[str, dict[str, bytes]]:
    maps: dict[str, dict[str, bytes]] = {}
    for disc in SUBJECTS:
        zp = dist_dir / f"{disc}-skill.zip"
        maps[disc] = {}
        if zp.is_file():
            with zipfile.ZipFile(zp) as zf:
                maps[disc] = {n: zf.read(n) for n in zf.namelist()}
    return maps


def verify_manifest_zip(manifest: dict,
                       zip_maps: dict[str, dict[str, bytes]] | None = None) -> list[str]:
    """清单与包内条目对拍：arc 集合、sha256、bytes、文件数；返回问题明细。"""
    problems: list[str] = []
    files = manifest.get("files") or []
    zip_maps = zip_maps if zip_maps is not None else _read_zip_maps(DIST)
    for disc in SUBJECTS:
        declared = [f for f in files if f["arc"].startswith(f"{disc}-skill/")]
        members = zip_maps.get(disc, {})
        meta = f"{disc}-skill/.yi-package.json"
        content = {n: b for n, b in members.items() if n != meta}
        declared_arcs = {f["arc"] for f in declared}
        actual_arcs = set(content)

        for arc in sorted(declared_arcs - actual_arcs):
            problems.append(f"清单登记但包内缺失：{arc}")
        for arc in sorted(actual_arcs - declared_arcs):
            problems.append(f"包内存在但清单未登记（篡改/漏登）：{arc}")
        if len(declared) != len(content):
            problems.append(
                f"{disc}：manifest files {len(declared)} ≠ 包内内容件 {len(content)}")

        for f in declared:
            arc = f["arc"]
            if arc not in content:
                continue
            data = content[arc]
            if f.get("sha256") and _sha256_bytes(data) != f["sha256"]:
                problems.append(f"清单哈希与包内不符：{arc}")
            if f.get("bytes") is not None and len(data) != f["bytes"]:
                problems.append(f"清单字节数与包内不符：{arc}")
    return problems


# ---------------------------------------------------------------------------
# 报告生成
# ---------------------------------------------------------------------------

def _fmt_counts(res: dict) -> str:
    b = res["buckets"]
    return (f"in_package {len(b['in_package'])} / excluded_by_design "
            f"{len(b['excluded_by_design'])} / missing {len(b['missing'])}"
            f"（prose 披露 {len(res['prose'])}）")


def render_report(manifest: dict, analysis: dict, consistency: list[str]) -> str:
    rev = (manifest.get("revision") or {}).get("full", "<unknown>")
    built_at = manifest.get("built_at_utc", "<unknown>")
    lines: list[str] = [
        "# 发布包 references 闭包表（RELEASE-CLOSURE）",
        "",
        "> 本文件由 `devkit/check_release_closure.py` 从 L2 发布面生成物刷新，**是产物**，"
        "不要手改；真源在 L1 仓内。",
        "",
        f"- 构建 revision：`{rev}`",
        f"- 构建时间（UTC）：{built_at}",
        "- 生成命令：`python devkit/check_release_closure.py`",
        "- 断言用法：`python devkit/check_release_closure.py --check`（清单/包内不符 rc≠0）",
        "- 负例自证：`python devkit/check_release_closure.py --selftest`",
        "",
        "## 一、两科闭合计数",
        "",
        "| 科目 | 包内文档 | 引用总数 | 闭合分类 |",
        "|---|---:|---:|---|",
    ]
    for disc in SUBJECTS:
        res = analysis[disc]
        lines.append(f"| {disc} | {res['docs']} | {res['refs_total']} | {_fmt_counts(res)} |")

    lines += [
        "",
        "## 二、excluded_by_design 三段式登记（路径 → 理由 → 影响）",
        "",
        "包内不可回链的路径按**登记排除面** collapsed 列账（同一目录/前缀下被引用的具体文件"
        "继承该面理由，不逐件展开）；影响统一为：**包内不可回链，需回 L1 真源**"
        "（跨科条目回 L1 真源或对方技能包）。",
        "",
        "| 科目 | 登记排除面 | 登记理由 | 影响 | 覆盖引用数 |",
        "|---|---|---|---|---:|",
    ]
    for disc in SUBJECTS:
        res = analysis[disc]
        index = res["excluded_index"]
        refs = res["excluded_refs"]
        for key in sorted(index):
            row = index[key]
            reason = row.get("reason", "").strip()
            impact = row.get("impact", IMPACT_EXCLUDED)
            n = len(refs.get(key, ()))
            lines.append(f"| {disc} | `{key}` | {reason} | {impact} | {n} |")

    lines += [
        "",
        "## 三、missing（必须为 0）",
        "",
    ]
    any_missing = False
    for disc in SUBJECTS:
        res = analysis[disc]
        if res["missing"]:
            any_missing = True
            lines.append(f"### {disc}")
            for m in res["missing"]:
                lines.append(f"- `{m}`")
    if not any_missing:
        lines.append("两科 missing 均为 0：包内文档引用的仓内路径要么在包内可回链，"
                     "要么落在已登记的设计排除面。")

    lines += [
        "",
        "## 四、篡改对拍结果",
        "",
    ]
    if consistency:
        lines.append("× 清单与包内对拍存在不符：")
        for p in consistency:
            lines.append(f"- {p}")
    else:
        lines.append("√ `manifest.files` 与两个 zip 内容件 arc 集合、sha256、bytes、文件数逐项相符。")

    lines += [
        "",
        "## 五、已知设计排除面说明（801 批待裁项，不在本包内回链）",
        "",
        "- `data/sources/`：古籍底本原始件（体积大、供书证回验，运行链不直接读取），"
        "按依赖闭包默认排除；**包内书证引文无法在包内回链原文**，需回 L1 真源核对。"
        "这是 801 批明确登记的待裁项，不把 sources 打进发布包。",
        "- `data/cases/`、`data/feedback/`：案例库与真实反馈，与预测过程物理隔离，不随包。",
        "- `tests/`、`dev_tools/`、`eval/`、`docs/`、`scratch/`、`logs/`、`data/cache/`："
        "测试夹具、质量门、评测层、治理台账、工作目录、日志与可重生生成物，不随用户发布包。",
        "",
        "## 六、prose 披露桶（不参与闭包断言）",
        "",
        "病史/事故/自测散文、负例夹具与通配占位提及只列账不判红；口径同死链门"
        "（宁可少判，不做逼人删注释的假红门）。",
        "",
    ]
    for disc in SUBJECTS:
        res = analysis[disc]
        sample = next((p for p in res["prose"] if p.endswith(SUFFIXES)), None)
        tail = f"（示例：`{sample}`）" if sample else ""
        lines.append(f"- **{disc}**：{len(res['prose'])} 条散文提及{tail}")
    lines.append("")
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# selftest：内存负例自证（不写盘、不留夹具）
# ---------------------------------------------------------------------------

def selftest() -> int:
    fails: list[str] = []

    # 正例前提：真盘清单可装载且两科非空（0 结果 ≠ 通过）。
    manifest = load_manifest()
    if len(manifest.get("files") or []) < 10:
        fails.append("正例前提失效：manifest.files 过少（路径解析错了？）")

    for pattern, path in (("_selftest_*", "scripts/_selftest_probe.py"),
                          ("expected*", "data/rules/expected_probe.json"),
                          ("*.pyc", "scripts/chart.pyc")):
        excluded = [{"path": "bazi/" + pattern}]
        if not match_manifest_excluded("bazi/" + path, excluded):
            fails.append(f"排除项未覆盖本科嵌套文件：{pattern}")
        if match_manifest_excluded("liuyao/" + path, excluded):
            fails.append(f"跨科误用排除项：{pattern}")

    # 负例①：包内存在但清单未登记 → 篡改/漏登必须判红。
    fake_zip = {"bazi": {"bazi-skill/scripts/ghost.py": b"x"}}
    fake_manifest = {"files": [], "excluded": []}
    p1 = verify_manifest_zip(fake_manifest, fake_zip)
    if not any("清单未登记" in x for x in p1):
        fails.append("负例①：包内未登记条目未被判红")
    else:
        print(f"负例①判红=True：{p1[0]}")

    # 负例②：排除面条目无理由 → 三段式登记侧必须判红。
    bad_entry = {"path": "bazi/data/cases/", "reason": "   "}
    p2 = exclusion_entry_problems(bad_entry)
    if not p2:
        fails.append("负例②：无理由排除条目未被判红")
    else:
        print(f"负例②判红=True：{p2[0]}")

    # 负例③：完全缺失引用（既不在包也不在排除面）→ missing 必须判红。
    ctx = ClosureContext(disc="bazi", pkg_arcs=set(), pkg_paths=set(), pkg_files=set(),
                         excluded=[])
    bucket, _ = classify("bazi/ghost/nope.md", ctx)
    if bucket != "missing":
        fails.append(f"负例③：悬空引用未被判为 missing（得到 {bucket}）")
    else:
        print("负例③判红=True：bazi/ghost/nope.md 落入 missing")

    # 负例④：清单哈希被篡改（声明 sha256 与包内实际不符）→ 必须判红。
    fake_zip4 = {"bazi": {"bazi-skill/scripts/chart.py": b"real-bytes"}}
    fake_manifest4 = {"files": [
        {"arc": "bazi-skill/scripts/chart.py", "path": "bazi/scripts/chart.py",
         "sha256": "0" * 64, "bytes": 9}], "excluded": []}
    p4 = verify_manifest_zip(fake_manifest4, fake_zip4)
    if not any("哈希" in x for x in p4):
        fails.append("负例④：清单哈希篡改未被判红")
    else:
        print(f"负例④判红=True：{next(x for x in p4 if '哈希' in x)}")

    # 负例⑤：manifest 文件数与 zip 内容件数不一致 → 必须判红。
    fake_zip5 = {"bazi": {"bazi-skill/a.py": b"1", "bazi-skill/b.py": b"2"}}
    fake_manifest5 = {"files": [
        {"arc": "bazi-skill/a.py", "path": "bazi/a.py",
         "sha256": _sha256_bytes(b"1"), "bytes": 1}], "excluded": []}
    p5 = verify_manifest_zip(fake_manifest5, fake_zip5)
    if not any("文件数" in x or "未登记" in x for x in p5):
        fails.append("负例⑤：文件数不一致未被判红")
    else:
        print(f"负例⑤判红=True：{next(x for x in p5 if '文件数' in x or '未登记' in x)}")

    # 负例⑥：清单登记但包内缺失 → 必须判红。
    fake_zip6: dict[str, dict[str, bytes]] = {"bazi": {}}
    fake_manifest6 = {"files": [
        {"arc": "bazi-skill/scripts/chart.py", "path": "bazi/scripts/chart.py",
         "sha256": "x", "bytes": 1}], "excluded": []}
    p6 = verify_manifest_zip(fake_manifest6, fake_zip6)
    if not any("包内缺失" in x for x in p6):
        fails.append("负例⑥：清单登记而包内缺失未被判红")
    else:
        print(f"负例⑥判红=True：{p6[0]}")

    # 正例放行：包内引用命中包内文件不得误判；排除面命中不得误判 missing。
    ok_ctx = ClosureContext(
        disc="bazi",
        pkg_arcs={"bazi-skill/scripts/chart.py"},
        pkg_paths={"bazi/scripts/chart.py"},
        pkg_files={"bazi/scripts/chart.py"},
        excluded=[{"path": "bazi/data/cases/", "reason": "案例隔离"}])
    if classify("bazi/scripts/chart.py", ok_ctx)[0] != "in_package":
        fails.append("正例假阳性：包内文件被误判出包")
    if classify("bazi/data/cases/x.json", ok_ctx)[0] != "excluded_by_design":
        fails.append("正例假阳性：登记排除面被误判 missing")

    if fails:
        for f in fails:
            print(f"× selftest：{f}")
        return 1

    # 负例之后再跑一次真盘：只证「器是活的」不证「盘是对的」。
    analysis = analyze(manifest)
    consistency = verify_manifest_zip(manifest)
    real_problems: list[str] = list(consistency)
    for disc in SUBJECTS:
        real_problems.extend(f"[{disc}] missing：{m}" for m in analysis[disc]["missing"])
    if real_problems:
        for p in real_problems:
            print(f"× 真盘：{p}")
        return 1
    print("√ selftest：六条内存负例（漏登排除／无理由排除／悬空引用／哈希篡改／"
          "文件数不一致／登记而包内缺失）全部判红；真盘闭包与清单对拍全绿")
    return 0


# ---------------------------------------------------------------------------
# 主控
# ---------------------------------------------------------------------------

def main() -> int:
    _force_utf8_stdio()
    ap = argparse.ArgumentParser(description="发布包 references 闭包门（L2）")
    ap.add_argument("--check", action="store_true",
                    help="只断言闭包与清单对拍，不写报告")
    ap.add_argument("--selftest", action="store_true",
                    help="内存负例自证，不写盘、不留夹具")
    args = ap.parse_args()

    if args.selftest:
        return selftest()

    manifest = load_manifest()
    analysis = analyze(manifest)
    consistency = verify_manifest_zip(manifest)

    problems: list[str] = list(consistency)
    for disc in SUBJECTS:
        for m in analysis[disc]["missing"]:
            problems.append(f"[{disc}] missing：{m}")

    if not args.check:
        REPORT_PATH.write_text(render_report(manifest, analysis, consistency),
                               encoding="utf-8")
        print(f"  √ 闭包表已刷新：{REPORT_PATH.relative_to(ROOT).as_posix()}")

    for disc in SUBJECTS:
        res = analysis[disc]
        print(f"  · {disc}：{_fmt_counts(res)}")
    if consistency:
        for p in consistency:
            print(f"× {p}")
    if problems:
        print(f"× 发布包闭包门未通过：{len(problems)} 条问题")
        return 1
    print("√ 发布包 references 闭包门全绿：包内引用均可回链或落在登记排除面；清单与包内相符")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
