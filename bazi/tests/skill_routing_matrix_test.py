# -*- coding: utf-8 -*-
"""第八百零九批：Skill 路由互斥夹具测试（数据驱动 + 确定性规则匹配）。

## 与既有 `skill_routing_test.py` 的分工（为何新建而不并入）

既有 `bazi/tests/skill_routing_test.py` 是**文档陈述门**：核对两科 SKILL.md 里的
分流句、最少必要输入约束、README 命令可达性，判据写在测试函数内。本文件是另一族：

  1. 读 `devkit/fixtures/skill_routing_matrix.json` 夹具表（≥12 条，含歧义句）；
  2. 用共享模块 `devkit/fixtures/skill_routing.py` 的确定性规则匹配（域词命中数比较、
     平局走 ask）逐条对账；
  3. 断言两科 description 的专属域词互斥，交集仅限显式白名单中性词。

两族判据与数据源不同，并入同一文件会把「文档陈述核对」与「夹具规则对账」混在一起，
故按族新建；共享解析/匹配实现只存在于 devkit/fixtures 一处，测试不另写第二套规则。

【跨科只读】本测试只读 `liuyao/SKILL.md` 做双科 description 对账；不写六爻目录、
不执行六爻代码、不构造六爻产物（与既有 skill_routing_test.py 同口径）。
"""
from __future__ import annotations

import importlib.util
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
MATRIX_PATH = ROOT / "devkit" / "fixtures" / "skill_routing_matrix.json"
BAZI_SKILL = ROOT / "bazi" / "SKILL.md"
LIUYAO_SKILL = ROOT / "liuyao" / "SKILL.md"

_spec = importlib.util.spec_from_file_location(
    "skill_routing_matrix", ROOT / "devkit" / "fixtures" / "skill_routing.py")
sr = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(sr)


@pytest.fixture(scope="module")
def matrix() -> dict:
    return sr.load_matrix(MATRIX_PATH)


@pytest.fixture(scope="module")
def descriptions() -> tuple[str, str]:
    bazi_text = BAZI_SKILL.read_text(encoding="utf-8")
    liuyao_text = LIUYAO_SKILL.read_text(encoding="utf-8")
    return (sr.frontmatter_description(bazi_text),
            sr.frontmatter_description(liuyao_text))


# ---------- 正例 ----------

def test_fixture_table_structurally_valid(matrix: dict) -> None:
    problems = sr.validate_fixtures(matrix)
    assert not problems, problems
    assert len(matrix["fixtures"]) >= 12
    asks = [f for f in matrix["fixtures"] if f["expected_skill"] == "ask"]
    assert len(asks) >= 2, "至少 2 条歧义句期望 ask 追问"


def test_description_mutex_clean(matrix: dict, descriptions: tuple[str, str]) -> None:
    bazi_desc, liuyao_desc = descriptions
    problems = sr.check_description_mutex(bazi_desc, liuyao_desc, matrix)
    assert not problems, problems


@pytest.mark.parametrize("fixture", [f for f in json.loads(
    MATRIX_PATH.read_text(encoding="utf-8"))["fixtures"]],
    ids=lambda f: f["utterance"][:12])
def test_fixture_matches_expected(matrix: dict, fixture: dict) -> None:
    result = sr.match_utterance(fixture["utterance"], matrix)
    assert result["skill"] == fixture["expected_skill"], (
        f"句「{fixture['utterance']}」期望 {fixture['expected_skill']}，"
        f"规则判 {result['skill']}，命中 {result['matched_terms']}")


def test_whitelist_terms_carry_reasons(matrix: dict) -> None:
    for w in matrix["whitelist_neutral"]:
        assert w.get("term") and str(w.get("reason", "")).strip(), w


# ---------- 负例（内存注入，必须判红；不写盘） ----------

def test_negative_mislabeled_liuyao_case_must_red(matrix: dict) -> None:
    """负例①：把六爻句错标成 bazi → 规则判定与期望不一致，必须判红。"""
    bad = {"utterance": "纳甲装卦，看世应和动爻怎么说",
           "expected_skill": "bazi", "reason": "负例错标：六爻句写成 bazi"}
    probe = json.loads(json.dumps(matrix))
    probe["fixtures"].append(bad)
    problems = sr.validate_fixtures(probe)
    red = any("判定不一致" in p and "纳甲装卦" in p for p in problems)
    print(f"负例①（六爻句错标 bazi）判红={red}，明细={problems}")
    assert red


def test_negative_unregistered_shared_term_must_red(matrix: dict,
                                                     descriptions: tuple[str, str]) -> None:
    """负例②：专属词被塞进对侧 description（白名单外共享）→ 互斥门必须判红。"""
    bazi_desc, liuyao_desc = descriptions
    bad_desc = bazi_desc + "；也可占卜问事"
    problems = sr.check_description_mutex(bad_desc, liuyao_desc, matrix)
    red = any("占卜" in p for p in problems)
    print(f"负例②（八字 description 注入六爻专属词「占卜」）判红={red}，明细={problems}")
    assert red


def test_negative_fixture_missing_reason_must_red(matrix: dict) -> None:
    """负例③：fixture 条目缺 reason 字段 → 校验必须判红。"""
    probe = json.loads(json.dumps(matrix))
    probe["fixtures"].append({"utterance": "随便问一句", "expected_skill": "ask"})
    problems = sr.validate_fixtures(probe)
    red = any("缺 reason" in p for p in problems)
    print(f"负例③（fixture 缺 reason）判红={red}，明细={problems}")
    assert red


def test_negative_bazi_term_in_liuyao_description_must_red(
        matrix: dict, descriptions: tuple[str, str]) -> None:
    """负例④：八字专属词出现在六爻 description → 互斥门必须判红。"""
    bazi_desc, liuyao_desc = descriptions
    bad_desc = liuyao_desc + "；亦可看八字命盘"
    problems = sr.check_description_mutex(bazi_desc, bad_desc, matrix)
    red = any(("八字" in p or "命盘" in p) for p in problems)
    print(f"负例④（六爻 description 注入八字专属词）判红={red}，明细={problems}")
    assert red
