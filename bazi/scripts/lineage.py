# -*- coding: utf-8 -*-
"""结构化告警注册表装载 + 规则集／来源／引擎版本血缘（第八百零八批）。

本模块是两科各自 scripts/ 下的副本（零耦合，不跨科 import）。三个版本号
只在此处计算一份：analyze 与门禁共同调用，不在多个模块各算一份。

- ``rule_set_version``：**引擎实际消费的规则面**逐文件 sha256 再哈希前 12 位——
  ``data/rules/`` 排除案例见证与豁免后的 JSON ＋ ``data/`` 顶层 ``*.json``（判词表／叙述模板／
  取象表等，见 ``RULE_TOP_GLOBS``）；格式 ``<科>.rules@<hash12>``。
- ``sources_revision``：``data/sources/`` 清单逐文件 sha256 再哈希前 12 位；
  取不到时记 ``unknown:<原因>`` 并随附告警码。
- ``engine_revision``：git HEAD 短哈希；引擎源码面有未提交改动时加 ``-dirty`` 后缀
  （旧口径只取 HEAD，改了引擎不提交也报同一个版本号）；取不到时记 ``unknown:<原因>``。

口径变更（全局审计批次）：规则哈希此前只覆盖 ``data/rules/``，而 ``data/verdicts.json``
等判词／模板表同样被引擎消费，改它们不动版本号——属血缘盲区。扩面后**新旧
``rule_set_version`` 不可比**（AGENTS.md §四.4）。
"""
from __future__ import annotations

import hashlib
import json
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
    ("data", "*.json"),          # 顶层判词／叙述模板／取象表（非递归，不含 lunar/solar_terms 子目录）
)
# 引擎源码面（相对仓根）：判「未提交改动」只看这些目录，避免文档改动误标 dirty。
ENGINE_PATHS: tuple[str, ...] = (
    "%s/scripts" % DISC_ROOT.name, "%s/core" % DISC_ROOT.name, "kernel",
)

DISCIPLINE = "bazi"
SEVERITY_LEVELS = ("info", "notice", "caution")


def _git_exe() -> str:
    found = which("git")
    if found:
        return found
    return "git"


def _dir_file_digest_lines(root: Path, glob_pat: str) -> list[str]:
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
        h.update(b"\n")
    return h.hexdigest()[:12]


# 进程级缓存（819 批）：三个版本号都是**静态树**的内容哈希／git HEAD——
# 规则集、底本清单在同一进程运行期间不会变，git HEAD 同理。批跑时 `analyze` 逐例调用
# `build_lineage()`，旧版每例都重新 rglob＋sha256 全部规则/底本文件，并再起一次 git
# 子进程；剖析显示这部分占单例 analyze 耗时约九成（git 子进程冷起 + 全量重哈希）。
# 缓存只在进程生命周期内有效：跨进程（门禁确定性对拍、CLI 多次调用）仍各算一份，
# 版本血缘的可复现口径不变；本缓存不碰 expected／评分，只省重复的机械重算。
_rule_cache: str | None = None
_sources_cache: tuple[str, str | None] | None = None
_engine_cache: tuple[str, str | None] | None = None


def _rule_digest_lines() -> list[str]:
    """规则面逐文件「相对学科根路径:sha256」清单（排序稳定，跨面不撞名）。"""
    lines: list[str] = []
    for rel_dir, pat in RULE_GLOBS:
        root = DISC_ROOT / rel_dir
        if not root.is_dir():
            raise FileNotFoundError("目录不存在：%s" % root)
        for p in sorted(root.rglob(pat) if rel_dir == "data/rules" else root.glob(pat)):
            if p.is_file():
                # 文档门自检会短暂把 `_selftest_deadref.json` 写进真实 rules 目录；它不是规则表，
                # 不参与规则面哈希，否则并发跑门时会把正常的血缘算成漂移。
                if p.name.startswith(("_selftest_", "expected")):
                    continue
                rel = p.relative_to(DISC_ROOT).as_posix()
                if rel in ("data/rules/pattern_book_cases.json", "data/rules/case_quote_exempt.json"):
                    continue
                # 规则按发布包的 LF 口径比对，底本仍对原始字节取摘要。
                data = p.read_bytes().replace(b"\r\n", b"\n")
                lines.append("%s:%s" % (rel, hashlib.sha256(data).hexdigest()))
    if not lines:
        raise FileNotFoundError("规则面为空：0 份文件不得当作「已哈希」")
    return sorted(lines)


def rule_set_version() -> str:
    """规则集版本：引擎实际消费的规则面内容哈希前 12 位（见 RULE_GLOBS）。"""
    global _rule_cache
    if _rule_cache is None:
        _rule_cache = "%s.rules@%s" % (DISCIPLINE, _combined_hash12(_rule_digest_lines()))
    return _rule_cache


def sources_revision() -> tuple[str, str | None]:
    """返回 ``(sources_revision, 告警码或 None)``；取不到时记 ``unknown:<原因>``。"""
    global _sources_cache
    if _sources_cache is None:
        # 发布包按设计不含 data/sources（`devkit/build_release.py` 的排除面：
        # 「古籍底本原始件，运行链不直接读取」）。**目录整体缺席是正常形态**，
        # 不是故障——但旧口径把它与「目录在却读不了」混成同一条 unknown 告警，
        # 于是每一份 L3 报告尾部都印着「书源版本 unknown」+ 一条 notice，
        # 读者会以为软件坏了（2026-12-14 实测）。两者必须分开：
        #   · 缺席 → `not-shipped`（无告警；版本号如实说「本包未随附底本」）
        #   · 存在但读不了 → 仍记 unknown 并发告警（那是真故障）
        if not SOURCES_DIR.is_dir():
            _sources_cache = ("%s.sources@not-shipped" % DISCIPLINE, None)
            return _sources_cache
        try:
            lines = _dir_file_digest_lines(SOURCES_DIR, "*")
            _sources_cache = ("%s.sources@%s" % (DISCIPLINE, _combined_hash12(lines)), None)
        except OSError as exc:
            _sources_cache = ("unknown:sources-unreadable:%s" % type(exc).__name__,
                              "SOURCES_REVISION_UNKNOWN")
    return _sources_cache


def _git_head_and_dirty() -> tuple[str | None, bool | None, str | None]:
    """一次 git 调用同时取 HEAD 与引擎源码面脏净（性能：两次子进程合一次）。

    返回 ``(短哈希或 None, 脏净或 None, 失败原因或 None)``。
    ``git status --porcelain=v2 --branch -uno -- <ENGINE_PATHS>``：
    ``# branch.oid`` 给完整 HEAD，任何非 ``#`` 行即该路径面有已跟踪改动。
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


def engine_revision() -> tuple[str, str | None]:
    """返回 ``(engine_revision, 告警码或 None)``；git 取不到时记 ``unknown:<原因>``。

    引擎源码面有未提交改动时加 ``-dirty`` 后缀；判不了脏净时记 unknown 并发告警
    （不谎称干净）。
    """
    global _engine_cache
    if _engine_cache is None:
        if (DISC_ROOT / ".yi-package.json").is_file():
            from yishu_core.runtime import package_revision
            _engine_cache = package_revision(DISC_ROOT, DISCIPLINE)
            return _engine_cache
        rev, dirty, reason = _git_head_and_dirty()
        if rev is None:
            _engine_cache = ("unknown:%s" % reason, "ENGINE_REVISION_UNKNOWN")
        elif dirty is None:
            _engine_cache = ("unknown:worktree-state-unknown", "ENGINE_REVISION_UNKNOWN")
        else:
            _engine_cache = (rev + ("-dirty" if dirty else ""), None)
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
