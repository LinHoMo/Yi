# -*- coding: utf-8 -*-
"""版本血缘覆盖面回归（六爻侧）：规则册进哈希、脏工作区显形、坏缓存不采信。

背景（全局审计批次）：`rule_set_version` 旧口径只哈希 `data/rules/`，而规则仲裁层
实际读取的是 `rules/registry.json`（cap 与 verdict_overrides）——改判词覆写不动版本号；
`engine_revision` 只取 git HEAD；磁盘缓存命中时不校验 hash12 形态。

只改内存与临时目录，不动真盘。原生 pytest 风格；不进 bridge_test.py 注册表。
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

_DISC = Path(__file__).resolve().parents[1]
for _p in (_DISC / "scripts", _DISC / "core"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import lineage  # noqa: E402


@pytest.fixture(autouse=True)
def _clear_cache(monkeypatch, tmp_path):
    lineage._rule_cache = None
    lineage._engine_cache = None
    lineage._disk_cache = None
    # 磁盘缓存改指临时目录：测试不得写真盘 data/cache
    monkeypatch.setattr(lineage, "CACHE_DIR", tmp_path / "cache")
    monkeypatch.setattr(lineage, "CACHE_PATH", tmp_path / "cache" / "lineage_cache.json")
    yield
    lineage._rule_cache = None
    lineage._engine_cache = None
    lineage._disk_cache = None


def test_rule_face_covers_registry():
    lines = lineage._rule_face_lines(stat=False)
    assert any(x.startswith("rules/registry.json:") for x in lines), "规则册未进规则面"
    assert any(x.startswith("data/rules/") for x in lines)
    assert len(lines) > 5, "规则面过小＝扫描失效（0 结果 ≠ 通过）"


def test_rule_version_changes_with_registry_content(tmp_path, monkeypatch):
    (tmp_path / "data" / "rules").mkdir(parents=True)
    (tmp_path / "data" / "rules" / "a.json").write_text('{"k": 1}', encoding="utf-8")
    (tmp_path / "rules").mkdir()
    reg = tmp_path / "rules" / "registry.json"
    reg.write_bytes(b'{"rules": []}\r\n')
    monkeypatch.setattr(lineage, "DISC_ROOT", tmp_path)
    monkeypatch.setattr(lineage, "DISCIPLINE", "liuyao")
    first = lineage.rule_set_version()
    reg.write_bytes(b'{"rules": []}\n')
    lineage._rule_cache = None
    assert lineage.rule_set_version() == first
    reg.write_text('{"rules": [{"rule_id": "x"}]}', encoding="utf-8")
    lineage._rule_cache = None
    lineage._disk_cache = None
    assert lineage.rule_set_version() != first


def test_bad_cache_hash_not_trusted():
    """缓存里的 hash12 形态不合法即当作未命中（坏缓存不采信）。"""
    stat = ["rules/registry.json:1:2"]
    cache = {"rules": {"stat_lines": stat, "hash12": "zzz"}}
    assert lineage._cached_version(cache, "rules", stat) is None
    cache["rules"]["hash12"] = "0123456789ab"
    assert lineage._cached_version(cache, "rules", stat) == "0123456789ab"


def test_cache_stat_mismatch_not_trusted():
    cache = {"rules": {"stat_lines": ["a:1:2"], "hash12": "0123456789ab"}}
    assert lineage._cached_version(cache, "rules", ["a:1:3"]) is None


class _Proc:
    def __init__(self, rc: int, out: str = ""):
        self.returncode = rc
        self.stdout = out
        self.stderr = ""


def _fake_git(state):
    """state: True＝脏／False＝净／None＝git 失败（判不了）。

    引擎版本现在一次 `git status --porcelain=v2 --branch -uno` 取全（省一次子进程）。
    """
    def run(argv, **_kw):
        if state is None:
            return _Proc(128)
        out = "# branch.oid abc1234def5678\n# branch.head main\n"
        if state:
            out += "1 .M N... 100644 100644 100644 aaa bbb liuyao/scripts/chart.py\n"
        return _Proc(0, out)
    return run


def test_dirty_worktree_marked(monkeypatch):
    monkeypatch.setattr(lineage.subprocess, "run", _fake_git(True))
    assert lineage.engine_revision() == ("abc1234-dirty", None)


def test_clean_worktree_not_marked(monkeypatch):
    monkeypatch.setattr(lineage.subprocess, "run", _fake_git(False))
    assert lineage.engine_revision() == ("abc1234", None)


def test_engine_cache_invalidated_when_head_changes(monkeypatch):
    monkeypatch.setattr(lineage, "_engine_stat_sig", lambda: ["same:1:1"])
    heads = iter(["head-a", "head-b"])
    monkeypatch.setattr(lineage, "_head_token", lambda: next(heads))
    revs = iter([("aaa1111", False, None), ("bbb2222", False, None)])
    monkeypatch.setattr(lineage, "_git_head_and_dirty", lambda: next(revs))
    assert lineage.engine_revision() == ("aaa1111", None)
    lineage._engine_cache = None
    assert lineage.engine_revision() == ("bbb2222", None)


def test_unknown_worktree_state_warns(monkeypatch):
    monkeypatch.setattr(lineage.subprocess, "run", _fake_git(None))
    rev, warn = lineage.engine_revision()
    assert rev.startswith("unknown:") and warn == "ENGINE_REVISION_UNKNOWN"


def test_lineage_block_stays_three_keys():
    block, warns = lineage.build_lineage()
    assert set(block) == {"engine_revision", "rule_set_version", "sources_revision"}
    assert isinstance(warns, list)
    assert block["rule_set_version"].startswith("liuyao.rules@")
