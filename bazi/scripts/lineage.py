# -*- coding: utf-8 -*-
"""结构化告警注册表装载 + 规则集／来源／引擎版本血缘（第八百零八批）。

本模块是两科各自 scripts/ 下的副本（零耦合，不跨科 import）。三个版本号
只在此处计算一份：analyze 与门禁共同调用，不在多个模块各算一份。

- ``rule_set_version``：``data/rules/`` 下全部 ``*.json`` 排序后逐文件 sha256，
  再对逐行清单哈希，取前 12 位；格式 ``<科>.rules@<hash12>``。
- ``sources_revision``：``data/sources/`` 清单逐文件 sha256 再哈希前 12 位；
  取不到时记 ``unknown:<原因>`` 并随附告警码。
- ``engine_revision``：git HEAD 短哈希；取不到时记 ``unknown:<原因>`` 并随附告警码。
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

DISCIPLINE = DISC_ROOT.name  # "bazi"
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


def rule_set_version() -> str:
    """规则集版本：data/rules 下全部 .json 的确定性内容哈希前 12 位。"""
    global _rule_cache
    if _rule_cache is None:
        lines = _dir_file_digest_lines(RULES_DIR, "*.json")
        _rule_cache = "%s.rules@%s" % (DISCIPLINE, _combined_hash12(lines))
    return _rule_cache


def sources_revision() -> tuple[str, str | None]:
    """返回 ``(sources_revision, 告警码或 None)``；取不到时记 ``unknown:<原因>``。"""
    global _sources_cache
    if _sources_cache is None:
        try:
            lines = _dir_file_digest_lines(SOURCES_DIR, "*")
            _sources_cache = ("%s.sources@%s" % (DISCIPLINE, _combined_hash12(lines)), None)
        except OSError as exc:
            _sources_cache = ("unknown:sources-unreadable:%s" % type(exc).__name__,
                              "SOURCES_REVISION_UNKNOWN")
    return _sources_cache


def engine_revision() -> tuple[str, str | None]:
    """返回 ``(engine_revision, 告警码或 None)``；git 取不到时记 ``unknown:<原因>``。"""
    global _engine_cache
    if _engine_cache is None:
        try:
            proc = subprocess.run(
                [_git_exe(), "rev-parse", "--short", "HEAD"],
                cwd=str(DISC_ROOT.parent), capture_output=True, text=True,
                encoding="utf-8", errors="replace", timeout=10,
            )
        except (OSError, subprocess.SubprocessError) as exc:
            _engine_cache = ("unknown:git-unavailable:%s" % type(exc).__name__,
                             "ENGINE_REVISION_UNKNOWN")
            return _engine_cache
        if proc.returncode != 0:
            reason = (proc.stderr or "git 退出非 0").strip().splitlines()[0][:80]
            _engine_cache = ("unknown:git-failed:%s" % reason, "ENGINE_REVISION_UNKNOWN")
            return _engine_cache
        rev = proc.stdout.strip()
        if not rev:
            _engine_cache = ("unknown:git-empty", "ENGINE_REVISION_UNKNOWN")
        else:
            _engine_cache = (rev, None)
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
