# -*- coding: utf-8 -*-
"""结构化告警注册表装载 + 规则集／来源／引擎版本血缘（第八百零八批）。

本模块是两科各自 scripts/ 下的副本（零耦合，不跨科 import）。三个版本号
只在此处计算一份：analyze 与门禁共同调用，不在多个模块各算一份。

- ``rule_set_version``：``data/rules/`` 下全部 ``*.json`` 排序后逐文件 sha256，
  再对逐行清单哈希，取前 12 位；格式 ``<科>.rules@<hash12>``。
- ``sources_revision``：``data/sources/`` 清单逐文件 sha256 再哈希前 12 位；
  取不到时记 ``unknown:<原因>`` 并随附告警码。
- ``engine_revision``：git HEAD 短哈希；取不到时记 ``unknown:<原因>``。

缓存策略（与八字侧 819 批保持一致，并在此基础上加跨进程磁盘缓存）：
  1. 进程级缓存：同一进程内版本号静态不变，只算一次，避免 analyze 逐例
     重复 rglob＋sha256 全量规则/底本文件及启 git 子进程（剖析显示此部分曾
     占单例 analyze 耗时约 89%）。
  2. 跨进程磁盘缓存：落在 gitignore 的 ``data/cache/lineage_cache.json``，按文件
     mtime_ns+size 快速判段，命中则跳过全量哈希；命中则跳过全量哈希；缓存写
     失败不影响正确性（重算即可），不改推演、不碰 expected／评分。
"""
from __future__ import annotations

import hashlib
import json
import os
import subprocess
from pathlib import Path
from shutil import which

DISC_ROOT = Path(__file__).resolve().parents[1]
RULES_DIR = DISC_ROOT / "data" / "rules"
SOURCES_DIR = DISC_ROOT / "data" / "sources"
WARNINGS_PATH = RULES_DIR / "warnings.json"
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


def _git_head() -> str | None:
    """取 git HEAD 短哈希；失败返回 None（由上层记 unknown 告警）。"""
    try:
        proc = subprocess.run(
            [_git_exe(), "rev-parse", "--short", "HEAD"],
            cwd=str(DISC_ROOT.parent), capture_output=True, text=True,
            encoding="utf-8", errors="replace", timeout=10,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    if proc.returncode != 0 or not proc.stdout.strip():
        return None
    return proc.stdout.strip()


def _cached_version(cache: dict, section: str, stat_lines: list[str]) -> str | None:
    """若缓存段的 stat 清单与当前一致，返回缓存的 hash12；否则 None。"""
    seg = cache.get(section)
    if not isinstance(seg, dict):
        return None
    if seg.get("stat_lines") != stat_lines:
        return None
    return seg.get("hash12")


def rule_set_version() -> str:
    """规则集版本：data/rules 下全部 .json 的确定性内容哈希前 12 位。"""
    global _rule_cache
    if _rule_cache is None:
        stat_lines = _dir_stat_lines(RULES_DIR, "*.json")
        cache = _load_disk_cache()
        hit = _cached_version(cache, "rules", stat_lines)
        if hit is not None:
            _rule_cache = "%s.rules@%s" % (DISCIPLINE, hit)
        else:
            digest_lines = _dir_file_digest_lines(RULES_DIR, "*.json")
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
    """
    global _sources_cache
    if _sources_cache is None:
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


def engine_revision() -> tuple[str, str | None]:
    """返回 ``(engine_revision, 告警码或 None)``；取不到时记 ``unknown:<原因>``。"""
    global _engine_cache
    if _engine_cache is None:
        rev = _git_head()
        if rev is None:
            _engine_cache = ("unknown:git-unavailable:subprocess", "ENGINE_REVISION_UNKNOWN")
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
