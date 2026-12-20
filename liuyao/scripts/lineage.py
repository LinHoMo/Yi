# -*- coding: utf-8 -*-
"""结构化告警注册表装载 + 规则集／来源／引擎版本血缘（第八百零八批）。

本模块是两科各自 scripts/ 下的副本（零耦合，不跨科 import）。三个版本号
只在此处计算一份：analyze 与门禁共同调用，不在多个模块各算一份。

- ``rule_set_version``：**引擎实际消费的规则面**逐文件 sha256 再哈希前 12 位——
  ``data/rules/`` 全部 ``*.json`` ＋ ``rules/registry.json``（规则仲裁层真正读取的
  cap／verdict_overrides 册）；格式 ``<科>.rules@<hash12>``。
- ``sources_revision``：``data/sources/`` 清单逐文件 sha256 再哈希前 12 位；
  取不到时记 ``unknown:<原因>`` 并随附告警码。
- ``engine_revision``：git HEAD 短哈希；引擎源码面有未提交改动时加 ``-dirty`` 后缀；
  取不到时记 ``unknown:<原因>``。

口径变更（全局审计批次）：规则哈希此前只覆盖 ``data/rules/``，改 ``rules/registry.json``
的判词覆写不动版本号——属血缘盲区。扩面后**新旧 ``rule_set_version`` 不可比**
（AGENTS.md §四.4）。磁盘缓存命中时另校验 hash12 形如 12 位十六进制，坏缓存重算。

缓存策略（与八字侧 819 批保持一致，并在此基础上加跨进程磁盘缓存）：
  1. 进程级缓存：同一进程内版本号静态不变，只算一次，避免 analyze 逐例
     重复 rglob＋sha256 全量规则/底本文件及启 git 子进程（剖析显示此部分曾
     占单例 analyze 耗时约 89%）。
  2. 跨进程磁盘缓存：落在 gitignore 的 ``data/cache/lineage_cache.json``，按文件
     mtime_ns+size 快速判段，命中则跳过全量哈希；命中则跳过全量哈希；缓存写
     失败不影响正确性（重算即可），不改推演、不碰 expected／评分。``engine`` 段
     另存 HEAD token，提交或切分支后即使源码 mtime/size 未变也会失效重算。
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import subprocess
from pathlib import Path
from shutil import which

DISC_ROOT = Path(__file__).resolve().parents[1]
RULES_DIR = DISC_ROOT / "data" / "rules"
SOURCES_DIR = DISC_ROOT / "data" / "sources"
WARNINGS_PATH = RULES_DIR / "warnings.json"

# 规则面真源清单（相对学科根）：目录＋glob。改这张表＝改 rule_set_version 口径，
# 须同批改 CONTRACT.md §四-quinqu、references/api_spec.md 与 docs/CHANGELOG.md。
RULE_GLOBS: tuple[tuple[str, str], ...] = (
    ("data/rules", "*.json"),
    ("rules", "registry.json"),   # 规则仲裁层实际读取的 cap／verdict_overrides 册
)
# 引擎源码面（相对仓根）：判「未提交改动」只看这些目录。
ENGINE_PATHS: tuple[str, ...] = (
    "%s/scripts" % DISC_ROOT.name, "%s/engine" % DISC_ROOT.name,
    "%s/rules" % DISC_ROOT.name, "%s/core" % DISC_ROOT.name, "kernel",
)
# 版本血缘跨进程磁盘缓存：纯派生产物，清掉即由脚本现场重生（712 批口径）。
CACHE_DIR = DISC_ROOT / "data" / "cache"
CACHE_PATH = CACHE_DIR / "lineage_cache.json"

DISCIPLINE = DISC_ROOT.name  # "liuyao"
SEVERITY_LEVELS = ("info", "notice", "caution")


def _git_exe() -> str:
    found = which("git")
    if found:
        return found
    return "git"


def _dir_stat_lines(root: Path, glob_pat: str) -> list[str]:
    """逐文件「相对路径:mtime_ns:size」清单，用作缓存命中/失效的快速判据。

    文件内容一经修改，mtime 或 size 必变，由此担保不回脏缓存。
    """
    if not root.is_dir():
        raise FileNotFoundError("目录不存在：%s" % root)
    lines: list[str] = []
    for p in sorted(root.rglob(glob_pat)):
        if p.is_file():
            st = p.stat()
            lines.append("%s:%d:%d" % (p.relative_to(root).as_posix(), st.st_mtime_ns, st.st_size))
    return lines


def _dir_file_digest_lines(root: Path, glob_pat: str) -> list[str]:
    """逐文件「相对路径:sha256」清单，用于计算内容哈希（现行口径，不动）。"""
    if not root.is_dir():
        raise FileNotFoundError("目录不存在：%s" % root)
    lines: list[str] = []
    for p in sorted(root.rglob(glob_pat)):
        if p.is_file():
            rel = p.relative_to(root).as_posix()
            lines.append("%s:%s" % (rel, hashlib.sha256(p.read_bytes()).hexdigest()))
    return lines


def _combined_hash12(lines: list[str]) -> str:
    h = hashlib.sha256()
    for line in lines:
        h.update(line.encode("utf-8"))
        h.update(b"\\n")
    return h.hexdigest()[:12]


# 进程级缓存（同一进程内，版本号静态不变，只算一次）。
_rule_cache: str | None = None
_sources_cache: tuple[str, str | None] | None = None
_engine_cache: tuple[str, str | None] | None = None

# 跨进程磁盘缓存（冷启动/多进程门禁复用；进程内只读一次磁盘）。
_disk_cache: dict | None = None


def _load_disk_cache() -> dict:
    global _disk_cache
    if _disk_cache is None:
        try:
            _disk_cache = json.loads(CACHE_PATH.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            _disk_cache = {}
    if not isinstance(_disk_cache, dict):
        _disk_cache = {}
    return _disk_cache


def _save_disk_cache(cache: dict) -> None:
    try:
        CACHE_DIR.mkdir(parents=True, exist_ok=True)
        # 进程唯一 tmp 名：多进程并发写同一 data/cache 时互不踩踏（写坏最坏只是下次重算）
        tmp = CACHE_PATH.with_suffix(".json.%d.tmp" % os.getpid())
        tmp.write_text(json.dumps(cache, ensure_ascii=False, sort_keys=True), encoding="utf-8")
        tmp.replace(CACHE_PATH)
    except OSError:
        # 缓存写失败不影响正确性：下次重算即可，绝不向上抛。
        pass


def _cached_version(cache: dict, section: str, stat_lines: list[str]) -> str | None:
    """若缓存段的 stat 清单与当前一致且 hash12 形态合法，返回缓存值；否则 None。

    形态校验（全局审计批次）：缓存是 gitignore 的派生件，被改坏或写残时不许直接
    采信——不合法即当作未命中，现场重算。
    """
    seg = cache.get(section)
    if not isinstance(seg, dict):
        return None
    if seg.get("stat_lines") != stat_lines:
        return None
    hit = seg.get("hash12")
    if not isinstance(hit, str) or not re.fullmatch(r"[0-9a-f]{12}", hit):
        return None
    return hit


def _rule_face_lines(stat: bool) -> list[str]:
    """规则面逐文件清单（相对学科根路径为键）；stat=True 取 mtime_ns:size 快速判段。"""
    lines: list[str] = []
    for rel_dir, pat in RULE_GLOBS:
        root = DISC_ROOT / rel_dir
        if not root.is_dir():
            raise FileNotFoundError("目录不存在：%s" % root)
        walker = root.rglob(pat) if rel_dir == "data/rules" else root.glob(pat)
        for p in sorted(walker):
            if not p.is_file():
                continue
            rel = p.relative_to(DISC_ROOT).as_posix()
            if stat:
                st = p.stat()
                lines.append("%s:%d:%d" % (rel, st.st_mtime_ns, st.st_size))
            else:
                lines.append("%s:%s" % (rel, hashlib.sha256(p.read_bytes()).hexdigest()))
    if not lines:
        raise FileNotFoundError("规则面为空：0 份文件不得当作「已哈希」")
    return sorted(lines)


def rule_set_version() -> str:
    """规则集版本：引擎实际消费的规则面内容哈希前 12 位（见 RULE_GLOBS）。"""
    global _rule_cache
    if _rule_cache is None:
        stat_lines = _rule_face_lines(stat=True)
        cache = _load_disk_cache()
        hit = _cached_version(cache, "rules", stat_lines)
        if hit is not None:
            _rule_cache = "%s.rules@%s" % (DISCIPLINE, hit)
        else:
            digest_lines = _rule_face_lines(stat=False)
            hash12 = _combined_hash12(digest_lines)
            _rule_cache = "%s.rules@%s" % (DISCIPLINE, hash12)
            cache["rules"] = {
                "stat_lines": stat_lines,
                "digest_lines": digest_lines,
                "hash12": hash12,
            }
            _save_disk_cache(cache)
    return _rule_cache


def sources_revision() -> tuple[str, str | None]:
    """返回 ``(sources_revision, 告警码或 None)``；取不到时记 ``unknown:<原因>``。

    打包件（`build_release.py` 的依赖闭包）**默认排除 `data/sources/`**，故运行区里该目录
    可能不存在。缺目录/不可读必须回退到 ``unknown:`` 并随附 ``SOURCES_REVISION_UNKNOWN``
    告警（文档契约），绝不抛异常——否则 `analyze` 在发布包自检里会崩。

    **2026-12-14 修正**：把「目录整体缺席」与「目录在却读不了」分开。前者是发布包的
    **正常形态**（底本按设计不进包），记 ``not-shipped`` 且**不发告警**；后者才是真故障，
    仍记 ``unknown:`` ＋ ``SOURCES_REVISION_UNKNOWN``。旧口径把两者混成一条，于是每份
    L3 报告尾部都印「书源版本 unknown」＋一条 notice，读者会以为软件坏了。
    """
    global _sources_cache
    if _sources_cache is None:
        if not SOURCES_DIR.is_dir():
            _sources_cache = ("%s.sources@not-shipped" % DISCIPLINE, None)
            return _sources_cache
        try:
            stat_lines = _dir_stat_lines(SOURCES_DIR, "*")
            cache = _load_disk_cache()
            hit = _cached_version(cache, "sources", stat_lines)
            if hit is not None:
                _sources_cache = ("%s.sources@%s" % (DISCIPLINE, hit), None)
            else:
                digest_lines = _dir_file_digest_lines(SOURCES_DIR, "*")
                hash12 = _combined_hash12(digest_lines)
                _sources_cache = ("%s.sources@%s" % (DISCIPLINE, hash12), None)
                cache["sources"] = {
                    "stat_lines": stat_lines,
                    "digest_lines": digest_lines,
                    "hash12": hash12,
                }
                _save_disk_cache(cache)
        except OSError as exc:
            _sources_cache = ("unknown:sources-unreadable:%s" % type(exc).__name__,
                              "SOURCES_REVISION_UNKNOWN")
    return _sources_cache


def _git_head_and_dirty() -> tuple[str | None, bool | None, str | None]:
    """一次 git 调用同时取 HEAD 与引擎源码面脏净（两次子进程合一次，省冷启动）。

    返回 ``(短哈希或 None, 脏净或 None, 失败原因或 None)``。
    """
    try:
        proc = subprocess.run(
            [_git_exe(), "status", "--porcelain=v2", "--branch", "-uno", "--", *ENGINE_PATHS],
            cwd=str(DISC_ROOT.parent), capture_output=True, text=True,
            encoding="utf-8", errors="replace", timeout=30,
        )
    except (OSError, subprocess.SubprocessError) as exc:
        return None, None, "git-unavailable:%s" % type(exc).__name__
    if proc.returncode != 0:
        reason = (proc.stderr or "git 退出非 0").strip().splitlines()
        return None, None, "git-failed:%s" % (reason[0][:80] if reason else "unknown")
    oid, dirty = None, False
    for line in proc.stdout.splitlines():
        if line.startswith("# branch.oid "):
            oid = line.split(" ", 2)[2].strip()
        elif line and not line.startswith("#"):
            dirty = True
    if not oid or oid == "(initial)":
        return None, None, "git-empty"
    return oid[:7], dirty, None


def _engine_stat_sig() -> list[str]:
    """引擎源码面的「相对路径:mtime_ns:size」清单，用作 git 结果的失效判据。

    为什么需要它（R4 性能批实测）：一次 `git status` 子进程实测 100–133ms，占
    `--inproc` 全链（≈0.40s）的四分之一；而 stat 全部 111 个引擎文件只要 1.5ms。
    引擎脏净只在源码文件被改动时才会变，故把「git 结果 + 当时的面签名」落盘缓存，
    签名不变即复用，省掉整条 git 子进程。

    **正确性**：mtime 或 size 任一变化都会让签名不同 → 缓存失效 → 重新问 git。
    这比「按时间窗缓存」诚实：不会把改动后的旧脏净读数当成新读数。
    """
    lines: list[str] = []
    repo = DISC_ROOT.parent
    for rel_dir in ENGINE_PATHS:
        d = repo / rel_dir
        if not d.is_dir():
            continue
        for p in sorted(d.rglob("*.py")):
            if "__pycache__" in p.parts:
                continue
            try:
                st = p.stat()
            except OSError:
                continue
            lines.append("%s:%d:%d" % (
                p.relative_to(repo).as_posix(), st.st_mtime_ns, st.st_size))
    return lines


def _head_token() -> str:
    """轻量读取当前 HEAD 指向的提交号；供引擎版本磁盘缓存随提交失效。"""
    git_dir = DISC_ROOT.parent / ".git"
    try:
        head = (git_dir / "HEAD").read_text(encoding="utf-8").strip()
        if not head.startswith("ref: "):
            return head
        ref = head[5:].strip()
        ref_file = git_dir / ref
        if ref_file.is_file():
            return ref_file.read_text(encoding="utf-8").strip()
        packed = git_dir / "packed-refs"
        if packed.is_file():
            for line in packed.read_text(encoding="utf-8").splitlines():
                if line and not line.startswith(("#", "^")):
                    oid, name = line.split(" ", 1)
                    if name.strip() == ref:
                        return oid.strip()
    except OSError:
        pass
    return ""


def engine_revision() -> tuple[str, str | None]:
    """返回 ``(engine_revision, 告警码或 None)``；取不到时记 ``unknown:<原因>``。

    引擎源码面有未提交改动时加 ``-dirty``；判不了脏净时记 unknown 并发告警。

    R4 性能批：git 结果按「引擎面 stat 签名」跨进程缓存——签名不变即复用，
    省掉整条 git 子进程（实测 100–133ms → 1.5ms）。签名变（任一文件 mtime/size 变）
    即重新问 git，不会把旧脏净读数当新读数。缓存坏掉/形态不合法即视为未命中。
    """
    global _engine_cache
    if _engine_cache is None:
        sig = _engine_stat_sig()
        head_token = _head_token()
        cache = _load_disk_cache()
        cached = cache.get("engine") if isinstance(cache.get("engine"), dict) else None
        if (cached and head_token and cached.get("stat_sig") == sig
                and cached.get("head_token") == head_token):
            rev_c = cached.get("rev")
            dirty_c = cached.get("dirty")
            reason_c = cached.get("reason")
            if isinstance(rev_c, str) and rev_c and len(rev_c) >= 7:
                _engine_cache = (rev_c, reason_c if reason_c else None)
                return _engine_cache
        rev, dirty, reason = _git_head_and_dirty()
        if rev is None:
            _engine_cache = ("unknown:%s" % reason, "ENGINE_REVISION_UNKNOWN")
        elif dirty is None:
            _engine_cache = ("unknown:worktree-state-unknown", "ENGINE_REVISION_UNKNOWN")
        else:
            _engine_cache = (rev + ("-dirty" if dirty else ""), None)
        cache["engine"] = {
            "stat_sig": sig,
            "head_token": head_token,
            "rev": _engine_cache[0],
            "reason": _engine_cache[1],
        }
        _save_disk_cache(cache)
    return _engine_cache


def load_registry() -> dict[str, dict]:
    """读取 warnings 码表；返回 ``{code: entry}``。"""
    data = json.loads(WARNINGS_PATH.read_text(encoding="utf-8"))
    return {entry["code"]: entry for entry in data.get("codes") or []}


def make_warning(code: str, message: str | None = None,
                  evidence: str | None = None) -> dict:
    """按注册码装配一条告警；未注册的码直接抛 KeyError（不许发野码）。"""
    registry = load_registry()
    if code not in registry:
        raise KeyError("未注册告警码：%s（须先登记 data/rules/warnings.json）" % code)
    entry = registry[code]
    return {
        "code": code,
        "severity": entry["severity"],
        "message": message or entry["meaning"],
        "evidence": evidence,
    }


def build_lineage() -> tuple[dict, list[dict]]:
    """装配 lineage 三元组；版本取不到时同步返回对应告警条目。"""
    rs = rule_set_version()
    er, er_warn = engine_revision()
    sr, sr_warn = sources_revision()
    lineage = {"engine_revision": er, "rule_set_version": rs, "sources_revision": sr}
    warns: list[dict] = []
    if er_warn:
        warns.append(make_warning(er_warn, evidence="lineage.engine_revision"))
    if sr_warn:
        warns.append(make_warning(sr_warn, evidence="lineage.sources_revision"))
    return lineage, warns
