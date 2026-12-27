# -*- coding: utf-8 -*-
"""版本血缘覆盖面回归：规则哈希须覆盖引擎真正读取的规则册；未提交改动须显形。

背景（全局审计批次）：`rule_set_version` 旧口径只哈希 `data/rules/`，而
`data/verdicts.json` 等判词／模板表同样被引擎消费——改它们不动版本号；
`engine_revision` 只取 git HEAD，改了引擎不提交也报同一个号。

本测试证明：① 规则面清单含 data 顶层判词册；② 规则面任一文件内容变化即换版本号；
③ 引擎源码面脏时带 `-dirty`，判不了脏净时记 unknown 并发告警（不谎称干净）。
只改内存与临时目录，不动真盘。

原生 pytest 风格（无 main()）；不进 bridge_test.py 注册表。
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest

BAZI = Path(__file__).resolve().parents[1]
for _p in (str(BAZI / "scripts"), str(BAZI / "core")):
    while _p in sys.path:
        sys.path.remove(_p)
sys.path[:0] = [str(BAZI / "core"), str(BAZI / "scripts")]
for _m in ("chart", "analyze", "yishu_core"):
    sys.modules.pop(_m, None)

import lineage  # noqa: E402


@pytest.fixture(autouse=True)
def _clear_cache():
    lineage._rule_cache = None
    lineage._engine_cache = None
    yield
    lineage._rule_cache = None
    lineage._engine_cache = None


def test_rule_face_covers_verdict_table():
    lines = lineage._rule_digest_lines()
    assert any(x.startswith("data/verdicts.json:") for x in lines), "判词册未进规则面"
    assert any(x.startswith("data/rules/") for x in lines)
    assert len(lines) > 5, "规则面过小＝扫描失效（0 结果 ≠ 通过）"


def test_rule_version_changes_with_rule_content(tmp_path, monkeypatch):
    """规则面任一文件内容变化即换版本号（用临时面证明机制，不动真盘）。"""
    (tmp_path / "data" / "rules").mkdir(parents=True)
    (tmp_path / "data" / "rules" / "a.json").write_text('{"k": 1}', encoding="utf-8")
    (tmp_path / "data").mkdir(exist_ok=True)
    table = tmp_path / "data" / "verdicts.json"
    table.write_bytes(b'{"v": 1}\r\n')
    monkeypatch.setattr(lineage, "DISC_ROOT", tmp_path)
    monkeypatch.setattr(lineage, "DISCIPLINE", "bazi")
    first = lineage.rule_set_version()
    table.write_bytes(b'{"v": 1}\n')
    lineage._rule_cache = None
    assert lineage.rule_set_version() == first
    table.write_bytes(b'{"v": 2}\n')
    lineage._rule_cache = None
    assert lineage.rule_set_version() != first


def test_rule_face_empty_raises(tmp_path, monkeypatch):
    """空规则面不得当作「已哈希」（0 结果 ≠ 通过）。"""
    (tmp_path / "data" / "rules").mkdir(parents=True)
    (tmp_path / "data").mkdir(exist_ok=True)
    monkeypatch.setattr(lineage, "DISC_ROOT", tmp_path)
    with pytest.raises(FileNotFoundError):
        lineage.rule_set_version()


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
            out += "1 .M N... 100644 100644 100644 aaa bbb bazi/scripts/chart.py\n"
        return _Proc(0, out)
    return run


def test_dirty_worktree_marked(monkeypatch):
    monkeypatch.setattr(lineage.subprocess, "run", _fake_git(True))
    rev, warn = lineage.engine_revision()
    assert rev == "abc1234-dirty" and warn is None


def test_clean_worktree_not_marked(monkeypatch):
    monkeypatch.setattr(lineage.subprocess, "run", _fake_git(False))
    rev, warn = lineage.engine_revision()
    assert rev == "abc1234" and warn is None


def test_unknown_worktree_state_warns(monkeypatch):
    monkeypatch.setattr(lineage.subprocess, "run", _fake_git(None))
    rev, warn = lineage.engine_revision()
    assert rev.startswith("unknown:") and warn == "ENGINE_REVISION_UNKNOWN"


def test_git_missing_still_unknown(monkeypatch):
    def boom(*_a, **_k):
        raise OSError("no git")
    monkeypatch.setattr(lineage.subprocess, "run", boom)
    rev, warn = lineage.engine_revision()
    assert rev.startswith("unknown:") and warn == "ENGINE_REVISION_UNKNOWN"


def test_lineage_block_stays_three_keys():
    """键面不变：仍是三键块（本批只改口径，不扩键）。"""
    block, warns = lineage.build_lineage()
    assert set(block) == {"engine_revision", "rule_set_version", "sources_revision"}
    assert isinstance(warns, list)
    assert block["rule_set_version"].startswith("bazi.rules@")
    assert json.dumps(block, ensure_ascii=False)
