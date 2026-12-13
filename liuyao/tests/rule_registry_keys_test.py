# -*- coding: utf-8 -*-
"""规则注册表键面校验回归（fail-loud：规则写错不许当「不命中」）。

旧口径：`_eval_predicate` 遇未知谓词键 `return False`、`_ovr_match` 遇未知覆写条件
`return False`、`_detail` 模板替换失败原样返回模板。于是 registry.json 里一个拼错的键
会让整条古籍规则永久失效而全仓无一处报错（AGENTS.md §一.1）。

现在：装载期 `_validate_registry` 校验键面，求值期遇未知键抛 `RuleSchemaError`。
本测试既验真盘键面全认识（正例），也逐类注入错键证明会判红（负例自证）。

原生 pytest 风格（无 main()）；不进 bridge_test.py 注册表。
"""
from __future__ import annotations

import copy
import json
import sys
from pathlib import Path

import pytest

_DISC = Path(__file__).resolve().parents[1]
for _p in (_DISC / "rules", _DISC / "scripts"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import rule_engine as re_mod  # noqa: E402

REG_PATH = _DISC / "rules" / "registry.json"


def _doc() -> dict:
    return json.loads(REG_PATH.read_text(encoding="utf-8"))


def test_real_registry_keys_all_known() -> None:
    """正例：在册 21 条规则＋7 条覆写的键面全部被引擎认识。"""
    doc = _doc()
    re_mod._validate_registry(doc.get("rules") or [], doc.get("verdict_overrides") or [])


def test_key_extraction_is_not_empty() -> None:
    """键面抽取不得为 0（0 结果 ≠ 通过）。"""
    known = re_mod._known_keys()
    assert len(known["when"]) >= 20
    assert len(known["ovr"]) >= 8
    assert len(known["tmpl"]) >= 8


def test_unknown_when_key_rejected() -> None:
    doc = _doc()
    bad = copy.deepcopy(doc["rules"])
    bad[0].setdefault("when", {})["world_movng_typo"] = True
    with pytest.raises(re_mod.RuleSchemaError, match="world_movng_typo"):
        re_mod._validate_registry(bad, doc.get("verdict_overrides") or [])


def test_unknown_gate_key_rejected() -> None:
    doc = _doc()
    bad = copy.deepcopy(doc["rules"])
    bad[0]["gates"] = {"qcls_not_typo": ["求财"]}
    with pytest.raises(re_mod.RuleSchemaError, match="qcls_not_typo"):
        re_mod._validate_registry(bad, doc.get("verdict_overrides") or [])


def test_unknown_nested_when_key_rejected() -> None:
    doc = _doc()
    bad = copy.deepcopy(doc["rules"])
    bad[0]["when"] = {"any_of": [{"world_moving": True}, {"no_such_pred": True}]}
    with pytest.raises(re_mod.RuleSchemaError, match="no_such_pred"):
        re_mod._validate_registry(bad, doc.get("verdict_overrides") or [])


def test_unknown_rescue_line_key_rejected() -> None:
    doc = _doc()
    bad = copy.deepcopy(doc["rules"])
    bad[0]["rescue_any"] = [{"line_exists": {"six_relatin": "妻财"}}]
    with pytest.raises(re_mod.RuleSchemaError, match="six_relatin"):
        re_mod._validate_registry(bad, doc.get("verdict_overrides") or [])


def test_unknown_template_placeholder_rejected() -> None:
    doc = _doc()
    bad = copy.deepcopy(doc["rules"])
    bad[0]["detail_tmpl"] = "世爻{no_such_var}化出"
    with pytest.raises(re_mod.RuleSchemaError, match="no_such_var"):
        re_mod._validate_registry(bad, doc.get("verdict_overrides") or [])


def test_unknown_override_condition_rejected() -> None:
    doc = _doc()
    bad = copy.deepcopy(doc["verdict_overrides"])
    bad[0].setdefault("when", {})["verdict_eqq"] = "吉"
    with pytest.raises(re_mod.RuleSchemaError, match="verdict_eqq"):
        re_mod._validate_registry(doc.get("rules") or [], bad)


def test_runtime_unknown_predicate_raises() -> None:
    """求值期兜底：即使绕过装载校验，未知谓词也必须抛而不是静默 False。"""
    ctx = re_mod._Ctx([], {}, {}, "子", "午", [])
    with pytest.raises(re_mod.RuleSchemaError, match="no_such_pred"):
        re_mod._eval_predicate(ctx, "no_such_pred", True)


def test_runtime_unknown_override_condition_raises() -> None:
    with pytest.raises(re_mod.RuleSchemaError, match="no_such_cond"):
        re_mod._ovr_match("吉", {"no_such_cond": True}, {})


def test_runtime_template_failure_raises() -> None:
    ctx = re_mod._Ctx([], {}, {}, "子", "午", [])
    with pytest.raises(re_mod.RuleSchemaError, match="占位替换失败"):
        re_mod._detail({"detail_tmpl": "世爻{no_such_var}"}, ctx)
