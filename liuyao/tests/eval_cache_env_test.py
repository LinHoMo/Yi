# -*- coding: utf-8 -*-
"""评测缓存键必须区分 Yi_* 行为开关。

YI_YINGQI_DYN 等开关真实改变推演输出；若缓存键只看 git 状态，切换开关会命中
同一缓存而读到错误读数。本测试守住开关进入内容寻址键与无关变量不影响键。
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

import pytest

DISC = Path(__file__).resolve().parents[1]
if str(DISC / "eval") not in sys.path:
    sys.path.insert(0, str(DISC / "eval"))

import evaluate  # noqa: E402


def _key(monkeypatch, env):
    for name in list(os.environ):
        if name.startswith("YI_"):
            monkeypatch.delenv(name, raising=False)
    for name, value in env.items():
        monkeypatch.setenv(name, value)
    return evaluate._engine_git_key(["T001", "T002"], verbose=False)


def test_env_switch_changes_cache_key(monkeypatch):
    base = _key(monkeypatch, {})
    off = _key(monkeypatch, {"YI_YINGQI_DYN": "0"})
    assert base != off
    rule_off = _key(monkeypatch, {"YI_DYN_JINGHE": "0"})
    assert base != rule_off
    assert off != rule_off


def test_engine_cache_separates_profiles():
    ids = ["T001", "T002"]
    assert evaluate._engine_git_key(ids) != evaluate._engine_git_key(ids, profile_id="liuyao.profile.yimao")


@pytest.mark.parametrize("name", [
    "YI_YINGQI_DYN", "YI_DYN_LINRI", "YI_DYN_DUFA", "YI_DYN_CHUXUN",
    "YI_DYN_JINGHE", "YI_DYN_XINGREN", "YI_ZHI_FIRST",
])
def test_each_behavior_switch_is_hashed(monkeypatch, name):
    base = _key(monkeypatch, {})
    assert _key(monkeypatch, {name: "0"}) != base


def test_unrelated_env_does_not_change_key(monkeypatch):
    base = _key(monkeypatch, {})
    monkeypatch.setenv("UNRELATED_BUILD_FLAG", "yes")
    assert evaluate._engine_git_key(["T001", "T002"], verbose=False) == base
    monkeypatch.delenv("UNRELATED_BUILD_FLAG", raising=False)
    assert evaluate._engine_git_key(["T001", "T002"], verbose=False) == base


def test_restoring_switch_restores_key(monkeypatch):
    original = _key(monkeypatch, {"YI_YINGQI_DYN": "1"})
    changed = _key(monkeypatch, {"YI_YINGQI_DYN": "0"})
    restored = _key(monkeypatch, {"YI_YINGQI_DYN": "1"})
    assert original != changed
    assert restored == original
