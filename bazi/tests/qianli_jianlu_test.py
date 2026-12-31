"""《千里命稿》月禄优先于月支其他藏干。独立读底本校验十干十二月。"""
from __future__ import annotations

from pathlib import Path
import re
import sys


BAZI = Path(__file__).resolve().parent.parent
# 同名内核可能已由前面的测试载入。仅移除来自本科目录之外的缓存。
for _folder in (str(BAZI / "scripts"), str(BAZI / "core")):
    while _folder in sys.path:
        sys.path.remove(_folder)
    sys.path.insert(0, _folder)
for _name, _module in tuple(sys.modules.items()):
    if _name.split(".", 1)[0] in {"yishu_core", "chart", "analyze", "render", "narrate", "input_normalize", "rule_trace"}:
        _file = getattr(_module, "__file__", None)
        if _file and not Path(_file).resolve().is_relative_to(BAZI):
            sys.modules.pop(_name, None)

from chart import chart  # noqa: E402
from analyze import analyze  # noqa: E402
from bazi_factors.qianli import PROFILE, pattern  # noqa: E402
from narrate import brief  # noqa: E402
from render import render  # noqa: E402


def test_jianlu_uses_month_lu_even_when_other_stems_are_visible():
    # 1319 明写丙戊见巳，1798 同处作「已月」。不改底本，不从引擎反推。
    lines = (BAZI / "data/sources/qianli_minggao_dz.dz.txt").read_text(encoding="utf-8").splitlines()
    assert "禄刃非在八格之内" in lines[1382 - 1]
    assert "凡月支为日干之禄" in lines[1798 - 1] and "皆为建禄格" in lines[1798 - 1]
    pairs = re.findall(r"(?:按|，)([^，见]+)见(.)", lines[1319 - 1])
    lu = {day: branch for days, branch in pairs for day in days}
    assert len(lu) == 10
    covered = set()
    for month in range(1, 13):
        for date in range(11, 21):
            c = chart("取格", datetime_str=f"1985-{month:02}-{date} 04:30")
            day = c["pillars"]["day"]["stem"]
            branch = c["pillars"]["month"]["branch"]
            covered.add((day, branch))
            name, _, candidates = pattern(c, [])
            assert (name == "建禄格") == (lu[day] == branch)
            if lu[day] == branch:
                assert candidates == []
    assert len(covered) == 120


def _ask(date, question="是建禄格吗，怎么取用神？"):
    c = chart(question, datetime_str=f"1985-{date} 04:30", gender="男")
    return analyze(c, PROFILE, year=2027)


def test_month_lu_does_not_borrow_eight_pattern_use_or_year_relations():
    a = _ask("05-27")
    assert a["conclusion"]["pattern"] == "建禄格"
    assert a["strength"]["pattern_use"] == []
    annual = a["conclusion"]["liunian"][0]
    assert not annual["use_element"] and not annual["use_relations"] and not annual["use_hits"]
    assert annual["stem_branch_relation"]
    trace = {step["rule_id"]: step for step in a["rule_trace"]}
    assert not ({"qianli.eight_use", "qianli.strong_use", "qianli.years"} & trace.keys())
    assert trace["qianli.pattern"]["result"] == "建禄格"
    assert any(c["claim_id"] == "B010-A08" for c in trace["qianli.pattern"]["evidence"])
    for text in (brief(a), render(a)):
        assert "主格为建禄格" in text and "月支巳为日干丙之禄" in text
        assert "偏财格" not in text and "格局用神取财" not in text


def test_month_lu_does_not_resolve_tentative_transformation():
    a = _ask("11-09")
    assert a["strength"]["pattern"] == "建禄格"
    assert a["strength"]["tentative_special"] == "丁壬化木待辨"
    assert not a["conclusion"]["useful_gods"] and not a["strength"]["pattern_use"]
    assert "丁壬化木待辨" in brief(a)


def test_month_blade_and_ordinary_patterns_stay_separate():
    # 《千里命稿》1812 及 1818–1819。丙戊禄在巳，刃在午，午月仍查其他藏干。
    assert "主格为月刃格" in brief(_ask("01-03", "是月刃格吗，怎么取用神？"))
    assert _ask("06-06")["strength"]["pattern"] == "伤官格"
    assert _ask("06-08")["strength"]["pattern"] == "正印格"


def test_official_checks_month_even_when_another_pair_has_the_same_punishment():
    # 《千里命稿》565、625 子卯相刑，1540 正官格遇刑。年卯与时子已刑，
    # 不能从整盘中扣掉月卯与时子的同名刑。日时自刑则不能扣到无关月支。
    def check(when):
        a = analyze(chart("格局", datetime_str=when, gender="男"), PROFILE)
        assert a["strength"]["pattern"] == "正官格"
        return a["conclusion"]

    repeated = check("1987-03-10 00:30")
    assert "月支涉刑" in repeated["pattern_cheng_bai_basis"]
    assert "作用尤轻" in repeated["pattern_cheng_bai_basis"]
    assert repeated["pattern_cheng_bai"] == "未定"
    separate = check("1985-03-20 12:30")
    assert "月支涉刑" not in separate["pattern_cheng_bai_basis"]
    assert separate["pattern_cheng_bai"] == "有成格条件"
    pair = check("1987-01-25 04:30")
    assert "月支涉刑" in pair["pattern_cheng_bai_basis"]
    assert "作用尤轻" not in pair["pattern_cheng_bai_basis"]
    assert pair["pattern_cheng_bai"] == "未定"


def test_qianli_month_pairs_are_weak_counterevidence_and_exclude_clashes():
    from collections import Counter
    from bazi_factors.qianli import official

    # 《千里命稿》2476–2482。「己刑申」据同节「巳刑申」读巳。
    def check(month, other):
        pillars = {k: {"branch": b} for k, b in zip(
            ("year", "month", "day", "hour"), (other, month, other, other))}
        return official(pillars, {"strength": "未定"}, Counter(), Counter(), [])

    for pair in ("寅巳", "巳申", "丑戌", "戌未", "子卯", "辰辰", "午午", "酉酉", "亥亥"):
        for left, right in (pair, pair[::-1]):
            label, reason = check(left, right)
            assert label == "未定" and "月支涉刑" in reason and "不单凭刑判破" in reason
            assert "月支逢冲" not in reason
    for pair in ("申寅", "未丑"):
        for left, right in (pair, pair[::-1]):
            _, reason = check(left, right)
            assert "月支逢冲" in reason and "月支涉刑" not in reason
    assert "月支涉刑" not in check("巳", "巳")[1]
