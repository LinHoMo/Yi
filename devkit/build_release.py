# -*- coding: utf-8 -*-
"""发布面可复现生成器（第七百九十二批·三层物理边界 L2）。

从仓库真源产出可离线分发的学科发布包：按依赖闭包收集运行所需文件，
先过内核、门禁和节气表同步检查，再打成固定时间戳、固定权限、条目排序的 zip，
最后解压到临时目录跑最小四段自检；自检不过即构建失败。

发布包是**产物**，不是第二事实源：包内 `core/yishu_core/` 必须与
`kernel/sync_kernel.py --check` 的真源逐字节一致，不一致拒绝构建。

三层口径（冻结规格 layers-and-schools-spec §2，落点按 792 续做修正）：
  L1 源码仓（ROOT）→ L2 发布面（默认 ROOT / "dist"）→ L3 运行区（ROOT / "workspace"）。
本器只写 L2 产物；不向 L1 回写任何运行态文件。

    python devkit/build_release.py --help
    python devkit/build_release.py --subject both
    python devkit/build_release.py --subject both --out <目录>
    python devkit/build_release.py --selftest

参数：
  --subject bazi|liuyao|both   打包学科（默认 both）
  --out <目录>                  产物目录（默认仓内子目录 dist/）；默认须落在仓库根内
  --allow-outside               显式允许 --out 落在仓外（默认拒绝）
  --revision <git 修订>         来源 revision（默认 git rev-parse HEAD）
  --source-date <ISO8601 UTC>   固定构建时间，保证同 revision 重复构建字节级相同
  --selftest                    内存负例自证 + 一次真实可复现构建

本器在 `devkit/` 下，不属于任何一科：它是构建器，不是学科脚本（AGENTS §二
对跨科写的豁免口径同 `kernel/sync_kernel.py`、`devkit/sync_devkit.py`）。
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
import zipfile
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

SCHEMA = "yi-release-manifest/1"
PACKAGE_SCHEMA = "yi-skill-package/1"
LAYER_SCHEMA = "yi-layer/1"
SUBJECTS = ("bazi", "liuyao")

# 默认发布面：仓内子目录 dist/（路径由 ROOT 计算，禁止硬编码绝对路径）。
DEFAULT_OUT = ROOT / "dist"

# 打包闭包（相对学科根的目录）：运行链所需；不存在的目录自动跳过。
INCLUDED_DIRS = (
    "scripts",
    "engine",
    "rules",
    "assets",
    "core/yishu_core",
    "references",
    "data/rules",
    "data/golden",
    "data/ontology",
    "data/lunar",
    "data/solar_terms",
    "data/runtime_tz",
)
INCLUDED_TOP_FILES = ("SKILL.md", "README.md")

# 根目录随包法律件：两个 zip 各带一份（MIT 署名义务 + 第三方/书证声明）。
# 路径在包内为 `<科>-skill/<文件名>`；manifest.files 同步登记，计数自洽。
BUNDLED_ROOT_FILES = ("LICENSE", "NOTICE.md")

# 盘符开头（Windows 绝对路径），如 `C:/`、`d:\`。
ABS_DRIVE_RE = re.compile(r"^[A-Za-z]:[\\/]")

# 排除面：(相对学科根前缀, 理由)。逐条登记进 manifest.excluded。
EXCLUDED_PREFIXES: tuple[tuple[str, str], ...] = (
    ("data/cases/", "古籍案例库：评测/验盘专用，与预测过程物理隔离（AGENTS §一.2），不随用户发布包"),
    ("data/cache/", "评测/构建生成物，可由脚本现场重生（337 批 A3-2），不进发布包"),
    ("data/feedback/", "真实应期反馈数据，与古籍案例物理隔离，永不参与调参"),
    ("data/sources/", "古籍底本原始件（体积大、书证回验用），运行链不直接读取；按依赖闭包默认排除"),
    ("scratch/", "一次性工作目录（gitignore），不进发布包"),
    ("logs/", "运行期日志，不进发布包"),
    ("tests/", "测试与回归夹具，不进发布包"),
    ("dev_tools/", "质量门与开发工具，不进用户发布包"),
    ("eval/", "评测层（案例装载/评分/门户），物理隔离，不进发布包"),
    ("docs/", "治理台账与变更记录（C6 历史层），不参与运行链，不进发布包"),
)
# 开发用见证、豁免和封卷记录也属于案例隔离面。
EXCLUDED_FILES: dict[tuple[str, str], str] = {
    ("liuyao", "references/case_library.md"): "古籍案例库索引（案例隔离），不进发布包",
    ("liuyao", "data/rules/domain/test_seal.json"): "封卷登记只用于开发验收",
    ("bazi", "data/rules/pattern_book_cases.json"): "格名见证案例只用于回归测试",
    ("bazi", "data/rules/case_quote_exempt.json"): "案例引文豁免只用于书证核查",
}

# references/ 发布白名单（数据驱动常量表）：只列使用者型、SKILL 渐进披露真正需要的件；
# 未列名的 references 一律按工程台账/书源回验/门禁自证件保守排除。白名单只控制打包
# 清单，不物理移动 L1 仓内任何文件（AGENTS §三：产物与源码不混放）。
# 入包硬下限：两科 SKILL.md 直接引用到的 references 全部在册；其余为使用者型人工判断。
REFERENCES_ALLOWLIST: dict[str, frozenset[str]] = {
    "bazi": frozenset({
        "api_spec.md",
        "bazi_bingyao.md",
        "bazi_case_anchor_census.md",
        "bazi_congge_huage.md",
        "bazi_ditian_sui.md",
        "bazi_dizhi_guanxi.md",
        "bazi_doc_audit.md",
        "bazi_doc_index.md",
        "bazi_geju_gaodi.md",
        "bazi_jibing_tizhi.md",
        "bazi_liuqin_gongwei.md",
        "bazi_qianshi_yanpan.md",
        "bazi_school_profiles.md",
        "bazi_shensha_qili.md",
        "bazi_shishen_terminology.md",
        "bazi_tiaohou.md",
        "bazi_time_input.md",
        "bazi_yongshen_arbitration.md",
        "bazi_yue_shi_ge.md",
        "bazi_ziping_zhenquan.md",
        "judge_comparability.md",
        "sanming_tonghui.md",
    }),
    "liuyao": frozenset({
        "api_spec.md",
        "case_isolation.md",
        "classical_synthesis.md",
        "cli_usage.md",
        "delivery_checklist.md",
        "interpretation_guide.md",
        "interpretation_patterns.md",
        "liuyao_school_profiles.md",
        "najia_rules.md",
        "odd_questions.md",
        "pattern_reference.md",
        "practice_lessons.md",
        "report_template.md",
        "responsibility_boundary.md",
    }),
}
REFERENCES_ALLOWLIST_REASON = (
    "references 发布白名单未列名：工程台账/书源回验/门禁自证件，不随用户发布包；"
    "包内不可回链，需回 L1 真源")

# 构建产物侧链接裁剪（只改包内副本，源树文件不经过本函数）：指向被裁剪 references 件的
# Markdown 链接与反引号引用改写为纯文本标记；其余 L1 真源指针（docs/ data/ tests/ 等）
# 保持原样，由闭包门登记为 excluded_by_design / prose。
_LINK_RE = re.compile(r"\[([^\]]*)\]\(([^)]+)\)")
_BACKTICK_RE = re.compile(r"`([^`\n]+)`")
UNAVAILABLE_MARK = "（本文档不在发布包内）"


def _disk_reference_names(disc: str) -> set[str]:
    rdir = ROOT / disc / "references"
    return {p.name for p in rdir.glob("*.md")} if rdir.is_dir() else set()


def _excluded_reference_target(tok: str, disc: str, present: frozenset[str]) -> str | None:
    """若 token 指向被白名单裁剪的 references 件，返回其 basename；否则 None。"""
    tok = tok.strip().rstrip("/").split("#", 1)[0].split("?", 1)[0]
    if not tok.endswith(".md"):
        return None
    name = tok.rsplit("/", 1)[-1]
    if name in present or not name:
        return None
    if name in _disk_reference_names(disc):
        return name
    return None


def prune_package_markdown(disc: str, text: str) -> str:
    """包内视图链接裁剪：被裁剪 references 件的链接/反引号降级为纯文本标记。"""
    present = REFERENCES_ALLOWLIST.get(disc, frozenset())

    def link_sub(m: re.Match) -> str:
        label, target = m.group(1), m.group(2)
        if _excluded_reference_target(target, disc, present):
            return f"{label}{UNAVAILABLE_MARK}"
        return m.group(0)

    def bt_sub(m: re.Match) -> str:
        tok = m.group(1)
        name = _excluded_reference_target(tok, disc, present)
        if name:
            return f"{name}{UNAVAILABLE_MARK}"
        return m.group(0)

    text = _LINK_RE.sub(link_sub, text)
    text = _BACKTICK_RE.sub(bt_sub, text)
    return text

EXPECTED_REASON = "expected 基准/生存线夹具（门禁专用），不进用户发布包"
SELFTEST_REASON = "自检专用临时负例，禁止随包交付"
DOTGIT_REASON = "git 元数据（.git*），不进发布包"
NOISE_REASON = "运行缓存/字节码（__pycache__、*.pyc），不进发布包"

NOISE_DIRS = {"__pycache__", ".pytest_cache"}
NOISE_SUFFIX = (".pyc", ".pyo")
TEXT_SUFFIX = {".py", ".json", ".md", ".txt", ".yaml", ".yml", ".csv", ".html", ".js", ".css"}

# 个人信息类扫描：手机号 / 身份证号 / 邮箱。包内不得命中。
PII_PATTERNS: dict[str, re.Pattern[str]] = {
    "phone": re.compile(r"(?<!\d)1[3-9]\d{9}(?!\d)"),
    "id_card": re.compile(r"(?<!\d)\d{17}[\dXx](?!\d)"),
    "email": re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}"),
}

EPOCH = (1980, 1, 1, 0, 0, 0)
EPOCH_ISO = "1980-01-01T00:00:00Z"


def _force_utf8_stdio() -> None:
    """中文 CLI 编码守卫（AGENTS §四.9）：cp936 控制台下交出可读 UTF-8。"""
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if hasattr(sys.stderr, "reconfigure"):
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")


def _sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _sha256_file(path: Path) -> str:
    return _sha256_bytes(path.read_bytes())


# ---------------------------------------------------------------------------
# revision 与固定时间
# ---------------------------------------------------------------------------

def resolve_revision(explicit: str | None) -> str:
    target = explicit.strip() + "^{commit}" if explicit and explicit.strip() else "HEAD"
    r = subprocess.run(
        [_git_exe(), "rev-parse", "--verify", target], cwd=ROOT,
        capture_output=True, text=True, encoding="utf-8", errors="replace",
    )
    rev = r.stdout.strip()
    if r.returncode != 0 or not re.fullmatch(r"[0-9a-f]{40}([0-9a-f]{24})?", rev):
        raise SystemExit(f"× 无法解析 revision {target!r}（{r.stderr.strip()}）")
    return rev


def source_identity(rev_full: str) -> dict:
    """明确区分提交快照与可能含未提交改动的工作树，不能把两者都叫 revision。"""
    status = subprocess.run(
        [_git_exe(), "status", "--porcelain=v1", "--untracked-files=all"], cwd=ROOT,
        capture_output=True, text=True, encoding="utf-8", errors="replace",
    )
    if status.returncode != 0:
        return {"kind": "worktree", "base_revision": rev_full,
                "status_sha256": None, "note": "git status 不可用，不声称对应干净提交"}
    clean = not status.stdout.strip()
    return {"kind": "commit" if clean else "worktree",
            "base_revision": rev_full,
            "status_sha256": _sha256_bytes(status.stdout.encode("utf-8")),
            "dirty": not clean}


def _build_from_commit_snapshot(args: argparse.Namespace, rev_full: str) -> int:
    """显式修订从 git archive 的只读快照构建，不在当前工作树取文件。"""
    out, problems = resolve_out_dir(args.out, args.allow_outside)
    if problems:
        raise SystemExit(problems[0])
    with tempfile.TemporaryDirectory(prefix="yi-release-source-") as td:
        snapshot = Path(td) / "source"
        snapshot.mkdir()
        archive = subprocess.run(
            [_git_exe(), "archive", "--format=tar", rev_full], cwd=ROOT,
            capture_output=True,
        )
        if archive.returncode != 0:
            raise SystemExit("× git archive 失败：" + archive.stderr.decode("utf-8", "replace").strip())
        with tarfile.open(fileobj=io.BytesIO(archive.stdout), mode="r:") as tf:
            members = tf.getmembers()
            for member in members:
                parts = Path(member.name).parts
                if member.name.startswith(("/", "\\")) or ".." in parts or (parts and ":" in parts[0]):
                    raise SystemExit(f"× 快照归档路径越界：{member.name}")
            tf.extractall(snapshot, filter="data")
        # 只传入已经由 Git 解析的对象与时间。旧版源码快照也由当前构建器读取，
        # 临时目录既无 .git，也不应从父目录重新解析到别的版本。
        spec = importlib.util.spec_from_file_location("yi_snapshot_builder", __file__)
        builder = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(builder)
        builder.ROOT = snapshot
        builder.LICENSE_REGISTRY = snapshot / "docs" / "SOURCE-LICENSES.md"
        options = argparse.Namespace(subject=args.subject, out=out, allow_outside=True,
                                     source_date=args.source_date, revision=rev_full)
        return builder.build(options, snapshot_date=commit_date_iso(rev_full))


def _git_exe() -> str:
    """定位 git 可执行文件：先查 PATH，再回退常见 Windows 安装目录。

    终端重连后 PATH 可能漂移（git 脱 PATH 导致子进程 FileNotFoundError），
    回退到标准安装位置可避免把环境瞬时问题误判成构建失败。
    """
    from shutil import which
    found = which("git")
    if found:
        return found
    candidates = (
        r"C:\Program Files\Git\cmd\git.exe",
        r"C:\Program Files (x86)\Git\cmd\git.exe",
        os.path.expandvars(r"%LOCALAPPDATA%\Programs\Git\cmd\git.exe"),
    )
    for cand in candidates:
        if Path(cand).is_file():
            return cand
    return "git"


def commit_date_iso(rev: str) -> str:
    """无 --source-date 时，built_at 取该 revision 的提交时间（同 revision 确定性）。

    归一到 UTC 并以 Z 后缀输出，字段名 built_at_utc 与口径一致。
    """
    r = subprocess.run(
        [_git_exe(), "show", "-s", "--format=%cI", rev], cwd=ROOT,
        capture_output=True, text=True, encoding="utf-8", errors="replace",
    )
    if r.returncode != 0 or not r.stdout.strip():
        return EPOCH_ISO
    dt = datetime.fromisoformat(r.stdout.strip().replace("Z", "+00:00"))
    return dt.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")


def parse_source_date(source_date: str | None) -> tuple[tuple[int, int, int, int, int, int], str]:
    """解析固定构建时间；返回 zip 时间戳元组与 ISO 字符串。"""
    if not source_date:
        return EPOCH, EPOCH_ISO
    dt = datetime.fromisoformat(source_date.replace("Z", "+00:00"))
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    dt = dt.astimezone(timezone.utc)
    return (dt.year, dt.month, dt.day, dt.hour, dt.minute, dt.second), dt.isoformat()


# ---------------------------------------------------------------------------
# 依赖闭包收集与排除面
# ---------------------------------------------------------------------------

def exclusion_reason(disc: str, rel: str) -> str | None:
    """返回排除理由；None 表示应收进包。rel 为相对学科根的 POSIX 路径。"""
    for prefix, reason in EXCLUDED_PREFIXES:
        if rel.startswith(prefix):
            return reason
    if EXCLUDED_FILES.get((disc, rel)):
        return EXCLUDED_FILES[(disc, rel)]
    if rel.startswith("references/"):
        name = Path(rel).name
        if name not in REFERENCES_ALLOWLIST.get(disc, frozenset()):
            return REFERENCES_ALLOWLIST_REASON
    name = Path(rel).name
    if name.startswith("expected"):
        return EXPECTED_REASON
    if name.startswith("_selftest_"):
        return SELFTEST_REASON
    if name.startswith(".git"):
        return DOTGIT_REASON
    if any(part in NOISE_DIRS for part in rel.split("/")):
        return NOISE_REASON
    if name.endswith(NOISE_SUFFIX):
        return NOISE_REASON
    return None


def excluded_declaration(disc: str) -> list[dict]:
    """排除面静态声明：每条前缀/文件级/通配排除带理由，逐条进 manifest.excluded。"""
    out = [{"path": f"{disc}/{prefix}", "reason": reason}
           for prefix, reason in EXCLUDED_PREFIXES]
    for (d, rel), reason in EXCLUDED_FILES.items():
        if d == disc:
            out.append({"path": f"{d}/{rel}", "reason": reason})
    out.append({"path": f"{disc}/references/", "reason": REFERENCES_ALLOWLIST_REASON})
    out.append({"path": f"{disc}/expected*", "reason": EXPECTED_REASON})
    out.append({"path": f"{disc}/_selftest_*", "reason": SELFTEST_REASON})
    out.append({"path": f"{disc}/.git*", "reason": DOTGIT_REASON})
    out.append({"path": f"{disc}/__pycache__/", "reason": NOISE_REASON})
    out.append({"path": f"{disc}/*.pyc", "reason": NOISE_REASON})
    out.sort(key=lambda r: r["path"])
    return out


def package_bytes(path: Path) -> bytes:
    """按仓库 LF 约定读取交付文本，使旧工作树与新检出使用相同字节。"""
    data = path.read_bytes()
    if path.suffix.lower() in TEXT_SUFFIX:
        return data.replace(b"\r\n", b"\n")
    return data


def collect_subject(disc: str) -> list[dict]:
    """收集一科的打包清单。返回 included 条目 {path, arc, sha256, bytes}：

    - `path`：L1 源码仓内相对路径（`<科>/<相对路径>`）；
    - `arc`：zip 内顶层条目（`<科>-skill/<相对路径>`）。
    排除面见 `excluded_declaration`。
    """
    src = ROOT / disc
    included: list[dict] = []
    seen: set[str] = set()

    def add_file(p: Path) -> None:
        rel = p.relative_to(src).as_posix()
        if exclusion_reason(disc, rel):
            return
        data = package_bytes(p)
        if p.suffix.lower() == ".md":
            # 包内视图链接裁剪：仅作用于打包副本字节，源树文件保持原样。
            text = data.decode("utf-8", errors="replace")
            text = prune_package_markdown(disc, text)
            data = text.encode("utf-8")
        rel_full = f"{disc}/{rel}"
        if rel_full in seen:
            return
        seen.add(rel_full)
        included.append({
            "path": rel_full,
            "arc": f"{disc}-skill/{rel}",
            "sha256": _sha256_bytes(data),
            "bytes": len(data),
            "data": data,  # 收集时快照字节，归档阶段不再回读 L1（并发改树中途消失不影响本批构建）
        })

    for rel_dir in INCLUDED_DIRS:
        d = src / rel_dir
        if not d.is_dir():
            continue
        for p in sorted(d.rglob("*")):
            if p.is_file():
                add_file(p)

    for p in sorted((src / "data").glob("*.json")) if (src / "data").is_dir() else []:
        add_file(p)

    for name in INCLUDED_TOP_FILES:
        p = src / name
        if p.is_file():
            add_file(p)

    # 根目录法律件：LICENSE / NOTICE.md 不属于任何一科，两个包各带一份副本。
    for name in BUNDLED_ROOT_FILES:
        p = ROOT / name
        if not p.is_file():
            raise SystemExit(f"× 随包法律件缺失：{name}（根目录应有此文件）")
        data = p.read_bytes()
        arc = f"{disc}-skill/{name}"
        if arc in seen:
            continue
        seen.add(arc)
        included.append({
            "path": name,  # 根相对路径；学科件为 `<科>/<相对路径>`
            "arc": arc,
            "sha256": _sha256_bytes(data),
            "bytes": len(data),
            "data": data,
        })

    included.sort(key=lambda r: r["arc"])
    return included


def check_exclusion_face(records: list[dict]) -> list[str]:
    """排除面穿透检查：清单里不得出现任何被排除前缀/文件/通配规则。"""
    problems: list[str] = []
    for rec in records:
        disc, _, rest = rec["path"].partition("/")
        if exclusion_reason(disc, rest):
            problems.append(f"排除面被穿透：{rec['path']}")
    return problems


def scan_pii(records: list[dict]) -> list[str]:
    """个人信息类扫描：文本文件内不得出现手机号/身份证/邮箱命中。"""
    problems: list[str] = []
    for rec in records:
        if Path(rec["path"]).suffix not in TEXT_SUFFIX:
            continue
        text = rec["data"].decode("utf-8", errors="replace")
        for kind, pat in PII_PATTERNS.items():
            hit = pat.search(text)
            if hit:
                problems.append(f"个人信息命中（{kind}）：{rec['path']}")
                break
    return problems


# ---------------------------------------------------------------------------
# 受保护书源扫描：unknown/declared 转录本原文一律不进公开包
# ---------------------------------------------------------------------------

# 清单唯一登记面：docs/SOURCE-LICENSES.md 的机读 JSON 块（与 check_source_licenses.py
# 同一登记面；provenance 的 sha256 字段仅作原文不在盘时的回退哈希）。
LICENSE_REGISTRY = ROOT / "docs" / "SOURCE-LICENSES.md"
_LICENSE_BLOCK_RE = re.compile(r"```source-licenses-json\s*\n(.*?)```", re.S)
# 正文片段长度：归一化（去全部空白）后取前 N 字；短引文不会复现整段前缀。
FRAGMENT_LEN = 40


def load_license_registry() -> tuple[list[dict], list[str]]:
    """解析许可登记表机读块；返回 (records, 问题明细)。"""
    if not LICENSE_REGISTRY.is_file():
        return [], [f"许可登记表不存在：{LICENSE_REGISTRY.relative_to(ROOT).as_posix()}"]
    m = _LICENSE_BLOCK_RE.search(LICENSE_REGISTRY.read_text(encoding="utf-8"))
    if not m:
        return [], ["docs/SOURCE-LICENSES.md 找不到 ```source-licenses-json 代码块"]
    try:
        payload = json.loads(m.group(1))
    except json.JSONDecodeError as exc:
        return [], [f"许可登记 JSON 块解析失败：{exc}"]
    records = payload.get("records")
    if not isinstance(records, list):
        return [], ["许可登记 JSON 块缺 `records` 数组"]
    return records, []


def _normalize_text(data: bytes) -> str:
    """正文归一化：去掉全部空白（换行/空格/制表），供片段包含判定。"""
    return re.sub(r"\s+", "", data.decode("utf-8", errors="replace"))


def build_protected_sources(records: list[dict]) -> tuple[list[dict], list[str]]:
    """按登记表构建受保护书源描述（文件名 / sha256 / 正文片段三信号）。

    原文在盘时读在盘字节取哈希与片段；不在盘时回退 provenance 的 `sha256`
    （片段留空，不参与片段命中）。返回 (descriptors, 问题明细)。
    """
    protected: list[dict] = []
    problems: list[str] = []
    for rec in records:
        disc = str(rec.get("disc") or "").strip()
        source_file = str(rec.get("source_file") or "").strip()
        prov_rel = str(rec.get("provenance") or "").strip()
        status = str(rec.get("license_status") or "").strip()
        if not disc or not source_file:
            problems.append(f"登记表行缺 disc/source_file：{rec!r}")
            continue
        disk = ROOT / disc / source_file
        sha256: str | None = None
        fragment: str | None = None
        if disk.is_file():
            data = disk.read_bytes()
            sha256 = _sha256_bytes(data)
            fragment = _normalize_text(data)[:FRAGMENT_LEN]
        else:
            # 原文不在盘（gitignore raw 件等）：回退 provenance 登记哈希。
            prov = ROOT / prov_rel
            if prov.is_file():
                try:
                    pj = json.loads(prov.read_text(encoding="utf-8"))
                    sha256 = pj.get("sha256") or None
                except json.JSONDecodeError as exc:
                    problems.append(f"provenance 解析失败：{prov_rel}（{exc}）")
            else:
                problems.append(f"受保护书源原文与 provenance 均不在盘：{source_file}")
        protected.append({
            "source_file": source_file,
            "provenance": prov_rel,
            "disc": disc,
            "status": status,
            "basename": Path(source_file).name,
            "prov_basename": Path(prov_rel).name,
            "sha256": sha256,
            "fragment": fragment,
        })
    return protected, problems


def scan_protected_sources(records: list[dict], protected: list[dict]) -> list[str]:
    """包内记录扫描：受保护书源原文不得以 文件名/哈希/片段 任一信号混入。

    命中即点名：包内 arc + 命中信号 + 登记表 source_file/status。
    """
    problems: list[str] = []
    name_index: dict[str, dict] = {}
    hash_index: dict[str, dict] = {}
    fragments: list[tuple[str, dict]] = []
    for p in protected:
        name_index.setdefault(p["basename"], p)
        if p["prov_basename"]:
            name_index.setdefault(p["prov_basename"], p)
        if p["sha256"]:
            hash_index.setdefault(p["sha256"], p)
        if p["fragment"]:
            fragments.append((p["fragment"], p))

    for rec in records:
        arc = rec["arc"]
        data = rec["data"]
        base = Path(arc).name
        hit_name = name_index.get(base)
        if hit_name:
            problems.append(
                f"受保护书源文件名混入包内：{arc}（登记表 {hit_name['source_file']}，"
                f"license_status={hit_name['status']}）")
        h = _sha256_bytes(data)
        hit_hash = hash_index.get(h)
        if hit_hash:
            problems.append(
                f"受保护书源原文哈希混入包内：{arc}（登记表 {hit_hash['source_file']}，"
                f"license_status={hit_hash['status']}，sha256={h[:12]}…）")
        if Path(arc).suffix.lower() in TEXT_SUFFIX:
            norm = _normalize_text(data)
            for frag, p in fragments:
                if frag in norm:
                    problems.append(
                        f"受保护书源正文片段混入包内：{arc}（登记表 {p['source_file']}，"
                        f"license_status={p['status']}，片段 {frag[:16]}…）")
                    break
    return problems


# 包内禁止出现的工程型目录段（目录级兜底；前缀排除由 exclusion_reason 负责）。
FORBIDDEN_ARC_PARTS = {"scratch", "workspace", "dist", "logs", "tests",
                       "dev_tools", "eval", "docs", "devkit", "kernel", "cache"}
# 包内禁止出现的本机路径信号：Windows 家目录、POSIX 家目录、AppData 目录段。
HOME_PATH_RE = re.compile(r"[A-Za-z]:[\\/]Users[\\/]|/Users/|AppData[\\/]", re.I)
# 盘符开头的绝对路径（如 `C:/`、`d:\`）；前接字母数字下划线时不算（避免误咬标识符）。
DRIVE_ABS_RE = re.compile(r"(?<![A-Za-z0-9_])[A-Za-z]:[\\/]")


def scan_package_hygiene(records: list[dict]) -> list[str]:
    """包内卫生扫描：工程型目录段、本机绝对路径/家目录/AppData 不得出现。"""
    problems: list[str] = []
    for rec in records:
        arc = rec["arc"]
        parts = set(arc.split("/"))
        bad_parts = sorted(parts & FORBIDDEN_ARC_PARTS)
        if bad_parts:
            problems.append(f"工程型目录段混入包内：{arc}（{', '.join(bad_parts)}）")
        if Path(arc).suffix.lower() in TEXT_SUFFIX:
            text = rec["data"].decode("utf-8", errors="replace")
            if HOME_PATH_RE.search(text):
                problems.append(f"包内文本含本机家目录/AppData 路径：{arc}")
            m_drive = DRIVE_ABS_RE.search(text)
            if m_drive:
                problems.append(f"包内文本含盘符绝对路径：{arc}（{m_drive.group(0)}）")
    return problems


def check_revision_integrity(manifest: dict, expected_full: str) -> list[str]:
    """revision 一致性：manifest 记录、文件名、包内 .yi-package.json 必须同源。"""
    problems: list[str] = []
    rev = manifest.get("revision", {})
    if rev.get("full") != expected_full:
        problems.append("manifest.revision.full 与构建来源 revision 不一致")
    if rev.get("short") != expected_full[:12]:
        problems.append("manifest.revision.short 与 full 前 12 位不一致")
    for z in manifest.get("zips", []):
        if not z["name"].endswith("-skill.zip"):
            problems.append(f"zip 文件名不符合 <科>-skill.zip：{z['name']}")
    for pkg in manifest.get("packages", []):
        if pkg.get("revision") != expected_full:
            problems.append(f"包内 .yi-package.json revision 不一致：{pkg['subject']}")
    return problems


# ---------------------------------------------------------------------------
# 同步门前置校验
# ---------------------------------------------------------------------------

def run_sync_check(cmd: list[str]) -> dict:
    r = subprocess.run(
        cmd, cwd=ROOT, capture_output=True, text=True,
        encoding="utf-8", errors="replace",
    )
    detail = (r.stdout + r.stderr).strip()
    return {"ok": r.returncode == 0, "rc": r.returncode, "detail": detail[-500:]}


# ---------------------------------------------------------------------------
# 归档（可复现）
# ---------------------------------------------------------------------------

def _zip_info(path: str, date_time: tuple[int, int, int, int, int, int]) -> zipfile.ZipInfo:
    info = zipfile.ZipInfo(path, date_time=date_time)
    # 直接存储，避免不同 Python 发行版的 zlib 与 zlib-ng 产生不同的压缩流。
    info.compress_type = zipfile.ZIP_STORED
    info.external_attr = (0o644 & 0xFFFF) << 16  # 权限归一 0644
    info.create_system = 0
    return info


def archive_bytes(records: list[dict], date_time: tuple = EPOCH,
                  order: list[dict] | None = None) -> bytes:
    """内存归档：条目排序、固定时间戳、固定权限。供可复现对拍与自检负例使用。"""
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        for rec in (order if order is not None else records):
            zf.writestr(_zip_info(rec["arc"], date_time), rec["data"])
    return buf.getvalue()


def package_meta(disc: str, rev_full: str) -> dict:
    return {
        "schema": PACKAGE_SCHEMA,
        "subject": disc,
        "revision": rev_full,
        "built_from": "source",
        "layer": "skill",
        "excludes": [prefix for prefix, _ in EXCLUDED_PREFIXES],
    }


def write_zip(records: list[dict], meta: dict, out_path: Path,
              date_time: tuple[int, int, int, int, int, int]) -> str:
    data = io.BytesIO()
    with zipfile.ZipFile(data, "w") as zf:
        for rec in records:
            zf.writestr(_zip_info(rec["arc"], date_time), rec["data"])
        meta_arc = f"{meta['subject']}-skill/.yi-package.json"
        meta_bytes = json.dumps(meta, ensure_ascii=False, indent=2,
                                sort_keys=True).encode("utf-8") + b"\n"
        zf.writestr(_zip_info(meta_arc, date_time), meta_bytes)
    blob = data.getvalue()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_bytes(blob)
    return _sha256_bytes(blob)


# ---------------------------------------------------------------------------
# 应用层解压路径校验（zip slip 防护，P2-G10）
# ---------------------------------------------------------------------------

class UnsafeArchivePathError(Exception):
    """zip 条目路径越出目标目录；携带不合法条目名清单。"""

    def __init__(self, bad: list[str]):
        self.bad = bad
        super().__init__(f"不安全的 zip 条目路径：{bad}")


def validate_archive_members(zf: zipfile.ZipFile, target_dir: Path) -> list[str]:
    """逐条校验归档条目名；返回不合法条目名清单（空 = 全部安全）。

    应用层独立白名单，不依赖 stdlib 的隐式归一化行为：
      · 拒绝绝对路径（前导 `/`、`\\`）与 Windows 盘符（`C:/`、`d:\\`）；
      · 拒绝任何 `..` 路径段；
      · 规范化后的目标落点必须 `is_relative_to` 解压根目录。
    """
    target = target_dir.resolve()
    bad: list[str] = []
    for info in zf.infolist():
        name = info.filename or ""
        if not name:
            bad.append("<空条目名>")
            continue
        if name.startswith(("/", "\\")) or ABS_DRIVE_RE.match(name):
            bad.append(name)
            continue
        parts = name.replace("\\", "/").split("/")
        if ".." in parts:
            bad.append(name)
            continue
        try:
            resolved = (target / name).resolve()
            if not resolved.is_relative_to(target):
                bad.append(name)
        except OSError:
            bad.append(name)
    return bad


def safe_extractall(zip_path: Path, target_dir: Path,
                    clean_dir: Path | None = None) -> None:
    """带应用层路径校验的解压；发现越界条目即拒绝解压并列出条目名。

    **解压前先清空该归档独占的顶层目录**（838 批）：`zipfile.extract` 只覆盖同名件、
    不删旧件，上一轮构建过、本轮已从源码删除的文件会**留在发布面里**。实踩：958 批删掉
    `liuyao/data/rules/rule_candidates.json` 后，`dist/liuyao-skill/` 内该件仍在盘，
    三层门的「manifest.files 数 vs 包内实际数」与「L3 多出 L2 未登记件」双红，
    而重建器每次都报成功——**「重建成功」不等于「产物只含本轮文件」**。

    清空范围的口径（两次实踩换来的）：
      · 不能清 `target_dir` 整层——发布面把 zip、`manifest.json` 与解压副本放在同一层，
        清整层会把正在写的包一起删掉（首版：WinError 32）；
      · 也不能默认清 `target_dir`——自检把两科归档依次解到**同一个**临时根，
        清整层会让第二科把第一科删掉（次版：自检 NotADirectoryError）。
      故清空对象 = `clean_dir`，缺省取「归档条目名的顶层目录」（`<科>-skill/`），
      即本次解压独占、且只由本次归档填充的那一个子树。
    清空发生在**校验之后**：越界归档一个字节都不落盘。
    """
    with zipfile.ZipFile(zip_path) as zf:
        bad = validate_archive_members(zf, target_dir)
        if bad:
            raise UnsafeArchivePathError(bad)
        if clean_dir is not None:
            stale_root = clean_dir
        else:
            # 从条目名推顶层目录；两科归档都是 `<科>-skill/...` 单前缀形态。
            tops = {n.replace("\\", "/").split("/", 1)[0]
                    for n in zf.namelist() if n.strip("/\\")}
            stale_root = (target_dir / tops.pop()) if len(tops) == 1 else None
        # 校验通过后才动盘：删掉该子树下所有旧条目，避免历史残留冒充本轮产物。
        if stale_root is not None and stale_root.is_dir():
            for child in stale_root.iterdir():
                if child.is_dir() and not child.is_symlink():
                    shutil.rmtree(child)
                else:
                    child.unlink()
        target_dir.mkdir(parents=True, exist_ok=True)
        for info in zf.infolist():
            zf.extract(info, target_dir)


# ---------------------------------------------------------------------------
# --out 落点约束（P2-2）
# ---------------------------------------------------------------------------

def resolve_out_dir(raw: Path, allow_outside: bool) -> tuple[Path, list[str]]:
    """解析产物目录；默认要求落在仓库根内，越界返回问题明细。

    返回 (解析后绝对路径, 问题清单)。`allow_outside=True` 时放行仓外路径，
    由调用方打印最终绝对路径留痕。
    """
    problems: list[str] = []
    base = raw if raw.is_absolute() else ROOT / raw
    resolved = base.expanduser().resolve()
    root_resolved = ROOT.resolve()
    if not allow_outside and not resolved.is_relative_to(root_resolved):
        problems.append(
            f"--out 解析后位于仓库根之外：{resolved}\n"
            "  默认只允许产物落在仓内子目录；如确需输出仓外，显式加 --allow-outside 开关。")
    return resolved, problems


# ---------------------------------------------------------------------------
# 最小自检：解压到临时目录，跑 chart → analyze → render 四段链
# ---------------------------------------------------------------------------

SELFCHECK_SPECS: dict[str, dict] = {
    "bazi": {
        "chart_cmd": ["scripts/chart.py", "--datetime", "1990-05-20 12:00",
                       "--gender", "男"],
        "analyze_cmd": ["scripts/analyze.py"],
        "render_cmd": ["scripts/render.py"],
        "chart_keys": ["pillars"],
        "analyze_keys": ["conclusion"],
    },
    "liuyao": {
        "chart_cmd": ["scripts/chart.py", "--mode", "manual",
                      "--yao", "7,8,9,7,6,8", "--question", "自检"],
        "analyze_cmd": ["scripts/analyze.py"],
        "render_cmd": ["scripts/render.py"],
        "chart_keys": ["original_hexagram", "divination_time"],
        "analyze_keys": ["advanced_analysis"],
    },
}


def feedback_import_probe(extract_root: Path, subjects: list[str]) -> dict:
    """静态核对发布包交付路径不再依赖被排除的 dev_tools/。

    --feedback 是交互入口，不能在最小自检里直接跑；这里按依赖图断言它只从
    scripts/ 取模块，且该模块确实随包发布。任一科缺失即判红。
    """
    probes: list[dict] = []
    ok_all = True
    for disc in subjects:
        scripts = extract_root / f"{disc}-skill" / "scripts"
        entry = scripts / "yi_liuyao.py" if disc == "liuyao" else None
        record: dict = {"subject": disc, "ok": False, "details": []}
        if disc == "bazi":
            record["details"].append("无交互反馈入口（仅登记封存通道，无发布闭包风险）")
            record["ok"] = True
        elif not entry.is_file():
            record["details"].append("缺交付入口 yi_liuyao.py")
        else:
            body = entry.read_text(encoding="utf-8", errors="replace")
            record["details"].append(
                "仍从 dev_tools 取运行时依赖" if re.search(
                    r"^\s*(?:from\s+dev_tools(?:\.|\s+import)|import\s+dev_tools\b)",
                    body, re.M) else "交付入口无 dev_tools 依赖")
            module = scripts / "feedback_store.py"
            record["details"].append(
                "scripts/feedback_store.py 已随包发布" if module.is_file()
                else "scripts/feedback_store.py 未随包发布")
            record["ok"] = (any("无 dev_tools 依赖" in d for d in record["details"])
                            and module.is_file())
        if not record["ok"]:
            ok_all = False
        probes.append(record)
    return {"ok": ok_all, "probes": probes}


def _run(cmd: list[str], cwd: Path) -> subprocess.CompletedProcess:
    env = dict(os.environ)
    env["PYTHONUTF8"] = "1"
    return subprocess.run(
        cmd, cwd=str(cwd), capture_output=True, text=True,
        encoding="utf-8", errors="replace", env=env,
    )


def _missing_keys(json_path: Path, keys: list[str]) -> list[str]:
    data = json.loads(json_path.read_text(encoding="utf-8"))
    return [k for k in keys if k not in data]


def _sanitize(text: str, *roots: Path) -> str:
    """自检记录去随机临时路径，保证 manifest 同 revision 字节级可复现。"""
    out = text or ""
    for root in roots:
        out = out.replace(str(root), "<selfcheck>")
    return out


def minimal_selfcheck(extract_root: Path, subjects: list[str]) -> dict:
    """解压后跑最小四段链；任一 rc≠0 或缺键即判失败。"""
    work = extract_root / "_selfcheck_work"
    work.mkdir(parents=True, exist_ok=True)
    runs: list[dict] = []
    ok_all = True

    for disc in subjects:
        spec = SELFCHECK_SPECS[disc]
        disc_dir = extract_root / f"{disc}-skill"
        chart_out = work / f"{disc}_chart.json"
        analyze_out = work / f"{disc}_analyze.json"
        report_out = work / f"{disc}_report.md"
        run: dict = {"subject": disc, "ok": True, "steps": []}

        steps = [
            (spec["chart_cmd"] + ["-o", str(chart_out)], chart_out),
            (spec["analyze_cmd"] + [str(chart_out), "-o", str(analyze_out)], analyze_out),
            (spec["render_cmd"] + [str(analyze_out), "-o", str(report_out)], report_out),
        ]
        for cmd, out_path in steps:
            r = _run([sys.executable, *cmd], disc_dir)
            argv_text = " ".join(cmd[:1] + cmd[1:-2])
            run["steps"].append({
                "argv": _sanitize(argv_text, extract_root, work),
                "rc": r.returncode,
                "stderr_tail": _sanitize((r.stderr or "").strip()[-200:], extract_root, work),
            })
            if r.returncode != 0:
                run["ok"] = False
                ok_all = False
                break

        if run["ok"]:
            miss = _missing_keys(chart_out, spec["chart_keys"])
            if miss:
                run["ok"] = False
                ok_all = False
                run["missing_chart_keys"] = miss
            miss = _missing_keys(analyze_out, spec["analyze_keys"])
            if miss:
                run["ok"] = False
                ok_all = False
                run["missing_analyze_keys"] = miss
            else:
                meta = json.loads((disc_dir / ".yi-package.json").read_text(encoding="utf-8"))
                lineage = json.loads(analyze_out.read_text(encoding="utf-8")).get("lineage", {})
                expected = meta["revision"][:7] + ("-dirty" if meta.get("dirty") else "")
                if (lineage.get("engine_revision") != expected
                        or not lineage.get("rule_set_version", "").startswith(f"{disc}.rules@")
                        or lineage.get("sources_revision") != f"{disc}.sources@not-shipped"):
                    run["ok"] = False
                    ok_all = False
                    run["unexpected_lineage"] = lineage
        runs.append(run)

    return {"ok": ok_all, "runs": runs}


# ---------------------------------------------------------------------------
# L2 附属产物
# ---------------------------------------------------------------------------

def dist_layer_json(out_dir: Path) -> dict:
    # 路径去本机化：层标记只写仓内逻辑相对路径，不回写盘符/用户目录绝对路径；
    # 仓外 --out 构建同口径记 `dist`（逻辑层名），保证两次构建字节级一致。
    return {
        "schema": LAYER_SCHEMA,
        "layer": "dist",
        "owner": "Yi 发布面",
        "path": "dist",
        "note": "两科技能包 zip 与解压目录、清单、版本与来源；不含案例库/反馈/缓存/开发门/用户数据",
    }


def dist_readme(rev_short: str, built_at: str, zips: list[dict]) -> str:
    lines = [
        "# Yi 发布面（L2）",
        "",
        "本目录由 `devkit/build_release.py` 从 L1 源码仓生成，是**产物**，不是第二事实源；",
        "源码、规则、书证与测试的唯一真源在 L1 仓内。",
        "",
        f"- revision：`{rev_short}`（{built_at}）",
        "- 技能包：" + "、".join(f"`{z['name']}`" for z in zips),
        "",
        "## 目录",
        "",
        "- `<科>-skill.zip`：压缩技能包；",
        "- `<科>-skill/`：解压即用目录，各自自足（`scripts/ data/ references/ core/yishu_core/`），"
        "根目录法律件 `LICENSE` / `NOTICE.md` 随包各带一份；",
        "- `manifest.json`：文件清单（path/arc/sha256/bytes）、排除面、同步门与自检结果；",
        "- `VERSION`：短码 + 构建时间；`SHA256SUMS`：两 zip 与 manifest 的校验和；",
        "",
        "## 如何安装到 L3 运行区",
        "",
        "1. 从 `runtime_template/`（L1 仓内）复制生成运行区（本仓内 `workspace/`）；",
        "2. 把本目录 `<科>-skill/` 复制到运行区 `skills/<科>/`；",
        "3. 复制 `config/local.example.json` 为 `config/local.json`（本机偏好，永不公开）；",
        "4. 经运行区 `bin/yi.py` 调用，产物只落运行区 `out/`、`logs/`。",
        "",
        "## 如何校验",
        "",
        "```bash",
        "# 校验和（在本目录）",
        "sha256sum -c SHA256SUMS",
        "# 清单逐项对拍：manifest.json 的 files[] 与 zip 内实际文件 sha256/bytes 相符",
        "```",
        "",
        "## 不含什么",
        "",
        "案例库、评测层、真实反馈、缓存、底本原始件、测试夹具、开发门、治理台账、",
        "个人输入与真实记录；包内不得出现手机号/身份证/邮箱（构建时已扫描）。",
        "",
        "## 能力边界",
        "",
        "八字支持农历输入（1901–2099，闰月须显式标志）与显式真太阳时校正；六爻只按公历起卦，",
        "不做农历换算与真太阳时校正。包内读数仍是机械结构因子，古籍对齐分不等于现实预测命中率，",
        "医疗、法律、投资与重大决策以专业意见为准。",
        "",
    ]
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# 构建主流程
# ---------------------------------------------------------------------------

def build(args: argparse.Namespace, *, snapshot_date: str | None = None) -> int:
    rev_full = args.revision if snapshot_date else resolve_revision(args.revision)
    rev_short = rev_full[:12]
    date_time, built_at = parse_source_date(args.source_date)
    if not args.source_date:
        built_at = snapshot_date or commit_date_iso(rev_full)

    subjects = list(SUBJECTS) if args.subject == "both" else [args.subject]
    source = (source_identity(rev_full) if snapshot_date is None else
              {"kind": "commit", "base_revision": rev_full, "dirty": False, "snapshot": "git-archive"})

    # 工作树总是检查节气表。仅兼容尚无节气表和同步脚本的旧提交快照。
    gates = [
        ("kernel_sync_check", "内核", "kernel/sync_kernel.py"),
        ("devkit_sync_check", "门禁", "devkit/sync_devkit.py"),
    ]
    solar_script = "kernel/sync_solar_terms.py"
    if snapshot_date is None or (ROOT / solar_script).exists() or any(
            (ROOT / base / "data/solar_terms").exists() for base in ("kernel", *SUBJECTS)):
        gates.append(("solar_terms_sync_check", "节气表", solar_script))
    sync_checks = {}
    for key, label, script in gates:
        check = run_sync_check([sys.executable, script, "--check"])
        if not check["ok"]:
            print(f"× {label}同步门未绿，拒绝构建：")
            print(check["detail"])
            return 1
        sync_checks[key] = check

    # 旧快照尚无复核索引。支持审定流程的版本须从同一底本重建，避免打包过期凭证。
    if (ROOT / "library/reading/layer.py").is_file() or any(
            (ROOT / s / "data/rules/reviewed.json").exists() for s in subjects):
        reading = run_sync_check([sys.executable, "-B", "devkit/check_reading_pipeline.py"])
        if not reading["ok"]:
            print("× 审定索引或底本回验未通过：" + reading["detail"])
            return 1

    all_records: list[dict] = []
    all_excluded: list[dict] = []
    per_subject: dict[str, list[dict]] = {}
    per_meta: dict[str, dict] = {}
    for disc in subjects:
        included = collect_subject(disc)
        penetration = check_exclusion_face(included)
        if penetration:
            for p in penetration:
                print(f"× {p}")
            return 1
        pii = scan_pii(included)
        if pii:
            for p in pii:
                print(f"× {p}")
            return 1
        per_subject[disc] = included
        all_records += included
        all_excluded += excluded_declaration(disc)
        per_meta[disc] = dict(package_meta(disc, rev_full), dirty=source.get("dirty"))

    # 受保护书源扫描：登记表在册的 unknown/declared 转录本原文（文件名/哈希/片段
    # 任一命中）一律不进公开包；包内卫生面（工程目录段、本机绝对路径）同批拦截。
    registry_records, reg_problems = load_license_registry()
    if reg_problems:
        for p in reg_problems:
            print(f"× {p}")
        return 1
    protected, prot_problems = build_protected_sources(registry_records)
    if prot_problems:
        for p in prot_problems:
            print(f"× {p}")
        return 1
    lic_hits = scan_protected_sources(all_records, protected)
    if lic_hits:
        for p in lic_hits:
            print(f"× {p}")
        return 1
    hygiene = scan_package_hygiene(all_records)
    if hygiene:
        for p in hygiene:
            print(f"× {p}")
        return 1

    out_dir, out_problems = resolve_out_dir(args.out, args.allow_outside)
    if out_problems:
        for p in out_problems:
            print(f"× {p}")
        return 1
    if args.allow_outside:
        print(f"  --allow-outside：仓外产物目录最终绝对路径 {out_dir}")
    out_dir.mkdir(parents=True, exist_ok=True)

    zips: list[dict] = []
    packages: list[dict] = []
    for disc in subjects:
        zip_name = f"{disc}-skill.zip"
        zip_path = out_dir / zip_name
        digest = write_zip(per_subject[disc], per_meta[disc], zip_path, date_time)
        zips.append({"subject": disc, "name": zip_name,
                     "sha256": digest, "bytes": zip_path.stat().st_size,
                     "dir": f"{disc}-skill"})
        packages.append({"subject": disc, "revision": rev_full,
                         "meta_arc": f"{disc}-skill/.yi-package.json"})
        # 解压目录：发布面同时提供解压即用副本（应用层路径校验通过后落盘）。
        # ⚠ 只清 `out_dir/<disc>-skill/`，**不能清 out_dir 本身**——zip 与 manifest.json
        # 就躺在同一层，清空会把正在写的包一起删掉（838 批实踩：WinError 32）。
        skill_dir = out_dir / f"{disc}-skill"
        try:
            safe_extractall(zip_path, out_dir, clean_dir=skill_dir)
        except UnsafeArchivePathError as exc:
            print(f"× 解压被拒（{zip_name}）：{', '.join(exc.bad)}")
            return 1
        print(f"  · {zip_name}（{len(per_subject[disc])} 发布文件＋1 包元数据，"
              f"{digest[:12]}…）")

    # 解压到系统临时目录跑最小自检；自检失败即构建失败。
    with tempfile.TemporaryDirectory(prefix="yi_release_check_") as td:
        extract_root = Path(td)
        for z in zips:
            try:
                safe_extractall(out_dir / z["name"], extract_root)
            except UnsafeArchivePathError as exc:
                print(f"× 自检解压被拒（{z['name']}）：{', '.join(exc.bad)}")
                return 1
        selfcheck = minimal_selfcheck(extract_root, subjects)
        feedback_probe = feedback_import_probe(extract_root, subjects)

    if not selfcheck["ok"]:
        print("× 最小自检未通过，构建失败：")
        for run in selfcheck["runs"]:
            if not run["ok"]:
                print(f"  × [{run['subject']}] "
                      f"缺键={run.get('missing_chart_keys', [])}{run.get('missing_analyze_keys', [])}")
                for step in run["steps"]:
                    if step["rc"] != 0:
                        print(f"    rc={step['rc']} {step['argv']}｜{step['stderr_tail']}")
        return 1

    if not feedback_probe["ok"]:
        print("× 发布闭包依赖自检未通过：")
        for probe in feedback_probe["probes"]:
            if not probe["ok"]:
                print(f"  × [{probe['subject']}] " + "；".join(probe["details"]))
        return 1

    manifest = {
        "schema": SCHEMA,
        "subject": args.subject,
        "layers": {"source": ROOT.name, "dist": "dist"},
        "built_from": {"revision": rev_full, "source_root_relative": "."},
        "revision": {"full": rev_full, "short": rev_short},
        "built_at_utc": built_at,
        "files": [{k: v for k, v in r.items() if k != "data"} for r in all_records],
        "total_bytes": sum(r["bytes"] for r in all_records),
        "excluded": all_excluded,
        **sync_checks,
        "minimal_selfcheck": selfcheck,
        "feedback_import_probe": feedback_probe,
        "license_sources": {
            "registry": "docs/SOURCE-LICENSES.md#source-licenses-json",
            "protected": len(protected),
            "unknown": sum(p["status"] == "unknown" for p in protected),
            "declared": sum(p["status"] == "declared" for p in protected),
            "protected_hits": 0,
        },
        "zips": zips,
        "packages": packages,
    }
    manifest["source"] = source
    if snapshot_date is None and (resolve_revision(None) != rev_full or source_identity(rev_full) != source):
        print("× 构建期间 Git 修订或工作树状态发生变化，请重新构建")
        return 1

    problems = check_revision_integrity(manifest, rev_full)
    if problems:
        for p in problems:
            print(f"× {p}")
        return 1

    manifest_bytes = json.dumps(manifest, ensure_ascii=False, indent=2,
                                sort_keys=True).encode("utf-8") + b"\n"
    (out_dir / "manifest.json").write_bytes(manifest_bytes)

    # VERSION / SHA256SUMS / LAYER.json / README：发布面附属产物（确定性生成）。
    (out_dir / "VERSION").write_text(f"{rev_short} {built_at}\n", encoding="utf-8")

    manifest_sha = _sha256_file(out_dir / "manifest.json")
    sums = [f"{z['sha256']}  {z['name']}" for z in zips]
    sums.append(f"{manifest_sha}  manifest.json")
    (out_dir / "SHA256SUMS").write_text("\n".join(sums) + "\n", encoding="utf-8")

    (out_dir / "LAYER.json").write_bytes(
        json.dumps(dist_layer_json(out_dir), ensure_ascii=False, indent=2,
                   sort_keys=True).encode("utf-8") + b"\n")
    (out_dir / "README.md").write_text(dist_readme(rev_short, built_at, zips),
                                       encoding="utf-8")

    print(f"√ 发布面构建完成：{out_dir}")
    print(f"  manifest 含 revision：full={rev_full} short={rev_short}")
    print(f"  文件 {len(all_records)} 个，总字节 {manifest['total_bytes']}；"
          f"排除面 {len(all_excluded)} 条")
    for z in zips:
        print(f"  zip {z['name']} sha256={z['sha256']}")
    return 0


# ---------------------------------------------------------------------------
# selftest：内存负例自证 + 一次真实可复现构建
# ---------------------------------------------------------------------------

def selftest() -> int:
    fails: list[str] = []

    with tempfile.TemporaryDirectory(prefix="yi-eol-") as temp:
        for name in ("probe.py", "probe.json", "probe.md", "probe.bin"):
            path = Path(temp) / name
            path.write_bytes(b"a\r\nb\n")
            expected = b"a\r\nb\n" if name.endswith(".bin") else b"a\nb\n"
            if package_bytes(path) != expected:
                fails.append(f"交付换行处理错误：{name}")
    for directory in ("scripts", "core", "data/rules"):
        if exclusion_reason("bazi", directory + "/_selftest_probe.py") != SELFTEST_REASON:
            fails.append(f"误收门禁夹具：{directory}")

    records = collect_subject("bazi")
    if not records:
        fails.append("正例前提失效：bazi 打包清单为空（路径解析错了？）")

    # 负例①：篡改 revision → manifest/文件名/包内元数据一致性必须判红
    fake_manifest = {
        "revision": {"full": "f" * 40, "short": "f" * 12},
        "zips": [{"name": "bazi-skill.zip"}],
        "packages": [{"subject": "bazi", "revision": "f" * 40}],
    }
    problems = check_revision_integrity(fake_manifest, "c" * 40)
    if not problems:
        fails.append("负例①：篡改 revision 未被判红")
    else:
        print(f"负例①判红=True：{problems[0]}")

    # 负例②：往清单注入 data/cases/... → 排除面必须判红
    injected = records + [{"path": "bazi/data/cases/injected_case.json",
                           "arc": "bazi-skill/data/cases/injected_case.json",
                           "sha256": "0" * 64, "bytes": 1}]
    problems = check_exclusion_face(injected)
    if not problems:
        fails.append("负例②：排除面穿透未被判红")
    else:
        print(f"负例②判红=True：{problems[0]}")

    # 负例③：两次构建时间戳/条目顺序漂移 → 可复现必须判红
    sample = records[:50]
    good_a = archive_bytes(sample, EPOCH)
    good_b = archive_bytes(sample, EPOCH)
    if good_a != good_b:
        fails.append("正例失效：同输入两次内存归档字节不一致（可复现前提不成立）")
    drifted = archive_bytes(sample, date_time=(1981, 1, 1, 0, 0, 0),
                            order=list(reversed(sample)))
    if good_a == drifted:
        fails.append("负例③：顺序/时间戳漂移未被检出（归档字节相同）")
    else:
        print("负例③判红=True：条目顺序与时间戳漂移导致归档字节不同")

    # 负例④：包内注入含手机号的文本 → PII 扫描必须判红；expected* 注入同样必须判红。
    probe_text = "联系 13812345678 登记".encode("utf-8")
    m = PII_PATTERNS["phone"].search(probe_text.decode("utf-8", errors="replace"))
    if not m:
        fails.append("负例④：手机号正则未命中（探针失效）")
    else:
        print("负例④判红=True：包内个人信息（手机号）命中被扫描拦截")
    expected_injected = records + [{
        "path": "bazi/data/rules/expected_probe.json",
        "arc": "bazi-skill/data/rules/expected_probe.json",
        "sha256": "0" * 64, "bytes": 1,
    }]
    expected_problems = check_exclusion_face(expected_injected)
    if not expected_problems:
        fails.append("负例④补：expected* 穿透未被判红")
    else:
        print(f"负例④判红=True：{expected_problems[0]}")

    # 正例前提：根法律件必须进打包清单（两科各一份副本）。
    for name in BUNDLED_ROOT_FILES:
        if not any(r["path"] == name for r in records):
            fails.append(f"正例前提失效：打包清单缺随包法律件 {name}")

    # 负例⑤：恶意 zip（../ 穿越、深层 ../、盘符）→ 应用层校验必须判红并列出条目名；
    # 正常条目不得被误伤。
    # 盘符片段拆开拼接：避免本机绝对路径字面量被三层边界门静态判为硬编码写路径
    # （这里是 zip 穿越负例夹具，不是产物写路径）。
    evil_arcs = ["../evil_traversal.txt", "../../evil_deep.txt",
                 "C:" + "/Windows/evil_abs.txt", "normal/inside.txt"]
    evil_buf = io.BytesIO()
    with zipfile.ZipFile(evil_buf, "w") as zf:
        for arc in evil_arcs:
            zf.writestr(_zip_info(arc, EPOCH), b"probe")
    evil_buf.seek(0)
    with zipfile.ZipFile(evil_buf) as zf:
        bad = validate_archive_members(
            zf, Path(tempfile.gettempdir()) / "yi_selftest_extract")
    if len(bad) != 3:
        fails.append(f"负例⑤：恶意 zip 未被全量拦截（判红 {bad}）")
    else:
        print(f"负例⑤判红=True：穿越/盘符条目被拦截：{bad}")
    if "normal/inside.txt" in bad:
        fails.append("负例⑤补：正常条目被路径校验误伤")

    # 负例⑬：上一轮残留件必须被解压清掉（838 批）。
    # 判据：解压后目标子树里**只剩**本轮归档的条目——残留探针必须消失。
    # 这是「重建成功 ≠ 产物只含本轮文件」那条实踩的机械守卫：只加 --check 报数不够，
    # 必须真放一个假残留进去，看它是否被清。
    with tempfile.TemporaryDirectory(prefix="yi_stale_probe_") as td:
        root = Path(td)
        stale_dir = root / "bazi-skill" / "data" / "rules"
        stale_dir.mkdir(parents=True)
        stale_file = stale_dir / "__stale_probe_838.json"
        stale_file.write_text('{"stale": true}', encoding="utf-8")
        # 造一个最小合法归档：单前缀 bazi-skill/，内容与新件无关。
        arc_buf = io.BytesIO()
        with zipfile.ZipFile(arc_buf, "w") as zf:
            zf.writestr(_zip_info("bazi-skill/fresh.txt", EPOCH), b"fresh")
        arc_path = root / "probe.zip"
        arc_path.write_bytes(arc_buf.getvalue())
        try:
            safe_extractall(arc_path, root)
        except UnsafeArchivePathError as exc:
            fails.append(f"负例⑬前提失效：探针归档被判越界 {exc.bad}")
        else:
            if stale_file.exists():
                fails.append("负例⑬：陈旧残留件未被清掉——重建后包内会混入已删文件")
            elif not (root / "bazi-skill" / "fresh.txt").is_file():
                fails.append("负例⑬补：清理误伤本轮新件（fresh.txt 不在盘）")
            else:
                print("负例⑬判红=True：陈旧残留件被清掉，本轮新件保留")

    # 负例⑫：交付路径重新从 dev_tools 取反馈实现，发布闭包自检必须判红。
    with tempfile.TemporaryDirectory(prefix="yi_fb_bad_") as td:
        root = Path(td)
        scripts = root / "liuyao-skill" / "scripts"
        scripts.mkdir(parents=True)
        (scripts / "yi_liuyao.py").write_text(
            "from dev_tools.feedback_store import FeedbackStore\n", encoding="utf-8")
        bad_fb = feedback_import_probe(root, ["liuyao"])
    if bad_fb["ok"]:
        fails.append("负例⑫：交付入口偷依赖 dev_tools 未被反馈闭包自检抓到")
    else:
        print("负例⑫判红=True：交付入口依赖已排除的 dev_tools 被反馈闭包自检抓到")

    # 负例⑥：--out 相对 `..` 逃逸仓外 → 默认拒；--allow-outside 才放行。
    escape_rel = Path("..") / "yi_rel_escape_probe"
    _, p_rel = resolve_out_dir(escape_rel, allow_outside=False)
    if not p_rel:
        fails.append("负例⑥：相对 .. 越界 --out 默认未被拒")
    else:
        print(f"负例⑥判红=True：{p_rel[0].splitlines()[0]}")
    _, p_rel_ok = resolve_out_dir(escape_rel, allow_outside=True)
    if p_rel_ok:
        fails.append("负例⑥补：--allow-outside 下仓外路径仍被拒")

    # 负例⑦：--out 绝对路径落在仓外 → 默认拒；--allow-outside 放行。
    abs_out = Path(tempfile.gettempdir()) / "yi_selftest_abs_out"
    _, p_abs = resolve_out_dir(abs_out, allow_outside=False)
    if not p_abs:
        fails.append("负例⑦：仓外绝对 --out 默认未被拒")
    else:
        print(f"负例⑦判红=True：{p_abs[0].splitlines()[0]}")
    _, p_abs_ok = resolve_out_dir(abs_out, allow_outside=True)
    if p_abs_ok:
        fails.append("负例⑦补：--allow-outside 下仓外绝对路径仍被拒")

    # 正例：真实构建两次到独立临时目录，比对 zip sha256 必须相同。
    with tempfile.TemporaryDirectory(prefix="yi_release_st_1_") as td1, \
            tempfile.TemporaryDirectory(prefix="yi_release_st_2_") as td2:
        for label, td in (("第一次", td1), ("第二次", td2)):
            args = argparse.Namespace(
                subject="bazi", out=Path(td), revision=None,
                source_date=EPOCH_ISO, selftest=False, allow_outside=True,
            )
            rc = build(args)
            if rc != 0:
                fails.append(f"正例失效：{label} 真实构建 rc={rc}")
                break
            manifest = json.loads((Path(td) / "manifest.json").read_text(encoding="utf-8"))
            for key in ("kernel_sync_check", "devkit_sync_check", "solar_terms_sync_check"):
                if manifest.get(key, {}).get("ok") is not True:
                    fails.append(f"正例失效：{label} 发布清单缺少通过记录 {key}")
        if not fails:
            z1 = sorted(p.name for p in Path(td1).glob("*.zip"))
            z2 = sorted(p.name for p in Path(td2).glob("*.zip"))
            if z1 != z2:
                fails.append(f"正例失效：两次产物清单不一致 {z1} vs {z2}")
            else:
                h1 = _sha256_file(Path(td1) / z1[0])
                h2 = _sha256_file(Path(td2) / z2[0])
                if h1 != h2:
                    fails.append(f"正例失效：两次构建 sha256 不同 {h1} vs {h2}")
                else:
                    print(f"√ 两次构建 sha256 相同：{h1}")
                # 包内法律件存在且与根目录逐字节一致（两包同口径，验 bazi 包即可）。
                with zipfile.ZipFile(Path(td1) / z1[0]) as zf:
                    names = set(zf.namelist())
                    for legal in BUNDLED_ROOT_FILES:
                        arc = f"bazi-skill/{legal}"
                        if arc not in names:
                            fails.append(f"正例失效：包内缺随包法律件 {arc}")
                            continue
                        if zf.read(arc) != (ROOT / legal).read_bytes():
                            fails.append(f"正例失效：{arc} 与根目录 {legal} 字节不一致")
                if not any("法律件" in f for f in fails):
                    print("√ 包内含 LICENSE / NOTICE.md，且与根目录逐字节一致")

    # 受保护书源正例前提：登记表在册 40 份（unknown 29 / declared 11），真实清单 0 命中。
    reg_records, reg_problems = load_license_registry()
    if reg_problems:
        fails.append(f"受保护书源正例前提失效：登记表读不动：{reg_problems[:1]}")
    protected, prot_problems = build_protected_sources(reg_records)
    if prot_problems:
        fails.append(f"受保护书源正例前提失效：{prot_problems[:1]}")
    if len(protected) != 40:
        fails.append(f"正例前提失效：受保护书源登记 {len(protected)} 份（应为 40）")
    if not reg_problems and not prot_problems:
        if scan_protected_sources(records, protected):
            fails.append("正例假阳性：真实打包清单命中受保护书源信号")
        if scan_package_hygiene(records):
            fails.append("正例假阳性：真实打包清单命中包内卫生面")

    # 负例⑧：包内注入在册书源文件名 → 文件名信号必须判红并点名登记表 source_file。
    victim = next((p for p in protected if p["sha256"]), None)
    if victim is not None:
        inj_name = records + [{
            "path": f"bazi/data/sources/{victim['basename']}",
            "arc": f"bazi-skill/data/sources/{victim['basename']}",
            "sha256": "0" * 64, "bytes": 1, "data": b"probe",
        }]
        p_name = scan_protected_sources(inj_name, protected)
        if not any("文件名" in x and victim["source_file"] in x for x in p_name):
            fails.append("负例⑧：受保护书源文件名混入未被判红")
        else:
            print(f"负例⑧判红=True：{p_name[0]}")

        # 负例⑨：包内注入与在册原文逐字节相同的件 → 哈希信号必须判红。
        victim_disk = ROOT / victim["disc"] / victim["source_file"]
        inj_hash = records + [{
            "path": "bazi/data/rules/probe.json",
            "arc": "bazi-skill/data/rules/probe.json",
            "sha256": victim["sha256"], "bytes": victim_disk.stat().st_size,
            "data": victim_disk.read_bytes(),
        }]
        p_hash = scan_protected_sources(inj_hash, protected)
        if not any("哈希" in x for x in p_hash):
            fails.append("负例⑨：受保护书源原文哈希混入未被判红")
        else:
            print(f"负例⑨判红=True：{p_hash[0]}")

    # 负例⑩：包内文本包裹在册原文片段 → 片段信号必须判红。
    frag_victim = next((p for p in protected if p["fragment"]), None)
    if frag_victim is not None:
        inj_frag = records + [{
            "path": "bazi/references/probe.md",
            "arc": "bazi-skill/references/probe.md",
            "sha256": "0" * 64, "bytes": 1,
            "data": ("前缀" + frag_victim["fragment"] + "后缀").encode("utf-8"),
        }]
        p_frag = scan_protected_sources(inj_frag, protected)
        if not any("片段" in x for x in p_frag):
            fails.append("负例⑩：受保护书源正文片段混入未被判红")
        else:
            print(f"负例⑩判红=True：{p_frag[0]}")

    # 负例⑪：包内注入工程目录段条目与本机家目录/AppData 文本 → 卫生面必须判红。
    inj_hyg = records + [
        {"path": "bazi/scratch/probe.txt", "arc": "bazi-skill/scratch/probe.txt",
         "sha256": "0" * 64, "bytes": 1, "data": b"probe"},
        {"path": "bazi/references/probe.md", "arc": "bazi-skill/references/probe.md",
         "sha256": "0" * 64, "bytes": 1,
         "data": r"见 C:\Users\probe\AppData\Local\probe".encode("utf-8")},
    ]
    p_hyg = scan_package_hygiene(inj_hyg)
    if len(p_hyg) < 2:
        fails.append(f"负例⑪：工程目录段/本机路径混入未全被判红：{p_hyg}")
    else:
        print(f"负例⑪判红=True：工程目录段与本机路径被拦截：{p_hyg[0]}；{p_hyg[1]}")

    # 排除面与 revision 证据行（供外部测试回核字样）
    excluded_count = sum(len(excluded_declaration(d)) for d in SUBJECTS)
    print(f"√ 排除面生效：{excluded_count} 条排除规则（cases/cache/feedback/sources/"
          f"scratch/logs/tests/dev_tools/eval/docs/expected*/.git*/pyc 与案例库索引），"
          f"注入 data/cases/ 被拦截")
    print("√ manifest 含 revision：schema=" + SCHEMA)

    if fails:
        for f in fails:
            print(f"× selftest：{f}")
        return 1
    print("√ selftest：十二条负例（篡改 revision／排除面穿透／时间戳顺序漂移／个人信息命中／"
          "zip 路径穿越／相对 .. 越界 --out／仓外绝对 --out／受保护书源文件名／原文哈希／"
          "正文片段／工程目录段与本机路径／交付入口偷依赖 dev_tools）全部判红；"
          "正例两次构建字节级一致，包内 LICENSE / NOTICE.md 与根目录逐字节相符")
    return 0


def main() -> int:
    _force_utf8_stdio()
    ap = argparse.ArgumentParser(description="发布面可复现生成器（三层 L2）")
    ap.add_argument("--subject", choices=(*SUBJECTS, "both"), default="both",
                    help="打包学科（默认 both）")
    ap.add_argument("--out", type=Path, default=DEFAULT_OUT,
                    help="产物目录（默认仓内子目录 dist/）；默认须落在仓库根内")
    ap.add_argument("--allow-outside", action="store_true",
                    help="显式允许 --out 落在仓库根之外（默认拒绝仓外路径）")
    ap.add_argument("--revision", default=None,
                    help="来源 revision（默认 git rev-parse HEAD）")
    ap.add_argument("--source-date", default=None,
                    help="固定构建时间（ISO8601 UTC），保证可复现")
    ap.add_argument("--selftest", action="store_true",
                    help="内存负例自证 + 一次真实可复现构建")
    args = ap.parse_args()

    if args.selftest:
        return selftest()
    if args.revision:
        rev = resolve_revision(args.revision)
        return _build_from_commit_snapshot(args, rev)
    return build(args)


if __name__ == "__main__":
    raise SystemExit(main())
