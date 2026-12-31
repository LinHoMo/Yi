"""正官格财伤并透，按《子平真诠评注》的先后与间隔判别。"""
from itertools import permutations
from pathlib import Path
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
from bazi_factors.congrge import judge_pattern_cheng_bai  # noqa: E402
from bazi_factors.strength import strength_and_pattern  # noqa: E402
from yishu_core.relations import stems_wuhe, ten_god  # noqa: E402
from yishu_core.symbols import HEAVENLY_STEMS  # noqa: E402


def test_order_sources():
    lines = (BAZI / "data/sources/ziping_zhenquan_pingzhu_dz.dz.txt").read_text(encoding="utf-8").splitlines()
    assert "正官逢财而又逢伤" in lines[142 - 1]
    assert "官逢伤而透印以解之" in lines[146 - 1]
    assert "丁先戊后，则以财为解伤" in lines[251 - 1]
    assert "若戊先而丁后时，则为官遇财生，而后因伤破" in lines[251 - 1]
    assert "伤因财间，伤之无力" in lines[259 - 1]
    assert "假如癸己产并而中无辛隔，格尽破矣" in lines[259 - 1]
    assert "辛生申月，年壬月戊，时上丙官，不愁隔戊之壬" in lines[261 - 1]
    assert "年丙月壬而时戊，或年戊月丙而时壬，则壬能克丙" in lines[261 - 1]
    assert ten_god("甲", "戊") == "偏财"
    assert ten_god("丙", "辛") == "正财"
    assert ten_god("辛", "戊") == "正印"


def test_order_in_real_charts():
    for moment, label, basis in (
        ("1990-01-01 04:00", "救应成格", "伤先财后"),
        ("1990-11-08 16:00", "破格", "财先伤后"),
        ("1990-01-07 10:00", "救应成格", "财隔官伤"),
        ("1990-10-15 04:00", "救应成格", "救应透:印"),
        ("1991-09-11 18:00", "破格", "正印未隔官伤"),
        ("1993-09-10 06:00", "破格", "正印未隔官伤"),
        ("1994-02-12 12:00", "救应成格", "正印隔官伤"),
    ):
        result = strength_and_pattern(chart(datetime_str=moment, gender="男"))
        assert result["pattern"] == "正官格"
        assert result["pattern_cheng_bai"] == label, moment
        assert basis in result["pattern_cheng_bai_basis"], moment


def _judge(gods):
    # 只排列年、月、时三个透干，隔离格局选取及其他结构。
    stems = {ten_god("甲", stem): stem for stem in HEAVENLY_STEMS}
    pillars = {key: {"ten_god": god, "stem": stems[god]}
               for key, god in zip(("year", "month", "hour"), gods)}
    return judge_pattern_cheng_bai("正官格", {"pillars": pillars})


def test_visible_official_requires_intervening_wealth():
    for wealth in ("正财", "偏财"):
        for order in permutations(("正官", wealth, "伤官")):
            result = _judge(order)
            assert result["pattern_cheng_bai"] == ("救应成格" if order[1] == wealth else "破格"), order
            assert "第259行" in result["basis"] and "第261行" not in result["basis"]


def test_zhengyin_position_in_source_examples():
    for day in HEAVENLY_STEMS:
        stems = {ten_god(day, stem): stem for stem in HEAVENLY_STEMS}
        assert not any(stems_wuhe(stems["伤官"], stems[god]) for god in ("正印", "正官"))
    # 原书讨论透干间隔，直接给判官传正官格，另在上面真实排盘验证该分支可达。
    for stems, expected in (("壬戊丙", "救应成格"), ("丙壬戊", "破格"), ("戊丙壬", "破格")):
        pillars = {key: {"stem": stem, "ten_god": ten_god("辛", stem)}
                   for key, stem in zip(("year", "month", "hour"), stems)}
        result = judge_pattern_cheng_bai("正官格", {"pillars": pillars})
        assert result["pattern_cheng_bai"] == expected
        assert "第261行" in result["basis"] and "第259行" not in result["basis"]
        assert ("救应透:印" in result["basis"]) == (expected == "救应成格")
    assert "第261行" not in _judge(("偏印", "正官", "伤官"))["basis"]


def test_order_limited_to_unambiguous_wealth_and_hurting_officer():
    for order in (("食神", "偏财", "比肩"), ("偏财", "伤官", "正财"), ("伤官", "伤官", "偏财"),
                  (ten_god("甲", "庚"), "正财", "伤官")):
        assert "财伤先后" not in _judge(order)["basis"]
    assert _judge(("正印", "伤官", "偏财"))["pattern_cheng_bai"] == "救应成格"
    assert _judge(("比肩", "伤官", "比肩"))["pattern_cheng_bai"] == "破格"


def test_order_does_not_settle_mixed_or_incomplete_structures():
    for order in permutations(("食神", "偏财", "伤官")):
        basis = _judge(order)["basis"]
        assert "食伤并透" in basis and "第251行" not in basis
    # 财在年、伤在月而时另透，不能称时上伤官。
    assert "第251行" not in _judge(("正财", "伤官", "比肩"))["basis"]
