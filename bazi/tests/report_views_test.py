# -*- coding: utf-8 -*-
"""阶段 C（第七百九十批）报告三视图测试：summary／evidence／audit。

覆盖规划 §6.2 最低验收包与阶段 C 完成判据：
  · 默认路径输出与本批固定基线指纹逐字节一致；
  · 三视图从同一 analyze JSON 产出、rc=0、要素齐；
  · 四类标注（书源原句／引擎映射／解释／未知）齐全；unknown 盘出现未知标注且不出强弱结论；
  · 内存注入负例（每条打印判红证据）：结构外事实、漏标未知、成格→富贵措辞、证据来源列丢失。

原生 pytest 风格（无 main()）；不进 bridge_test.py；测试自身不写盘。
"""
from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
BAZI = HERE.parent
_BAZI_SCRIPTS = str(BAZI / "scripts")
_BAZI_CORE = str(BAZI / "core")
for _p in (_BAZI_SCRIPTS, _BAZI_CORE):
    while _p in sys.path:
        sys.path.remove(_p)
sys.path[:0] = [_BAZI_CORE, _BAZI_SCRIPTS]
for _m in ("chart", "analyze", "narrate", "render", "input_normalize", "yishu_core"):
    sys.modules.pop(_m, None)
for _sub in list(sys.modules):
    if _sub.startswith("yishu_core."):
        sys.modules.pop(_sub, None)

from chart import chart, chart_from_normalized  # noqa: E402
from analyze import ProfileSelectionError, analyze  # noqa: E402
from narrate import brief  # noqa: E402
from render import render, render_view, validate_view  # noqa: E402
from input_normalize import (  # noqa: E402
    PRECISION_UNKNOWN,
    NormalizedInput,
    make_warning,
)

RENDER_PY = BAZI / "scripts" / "render.py"

# 本批固定基线：1984-02-15 08:30 男，默认 render() 输出的 md5（阶段 B 完成后口径）。
# 默认路径逐字节不变是阶段 C 硬约束；改默认正文必须同批改这个指纹并说明原因。
# 第八百四十六批：默认首段补原问题、时刻精度、主格依据及调候与扶抑异同。
# 第八百六十六批：问题先答，按步骤列证。复核索引独立验证，纯排版基线用空证据。
_BASELINE_MD5 = "7eb0f247351781feba40843092f099f4"


def _minute() -> dict:
    c = chart("x", datetime_str="1984-02-15 08:30", gender="男")
    return analyze(c)


def _unknown() -> dict:
    c = chart_from_normalized(NormalizedInput(
        precision=PRECISION_UNKNOWN, birth_date="1984-02-15",
        warnings=[make_warning("hour_unknown"), make_warning("limited_reading")],
        limits=["hour_unknown", "limited_reading"],
    ))
    return analyze(c)


# ------------------------------------------------------------ 默认路径零漂移
def test_requested_year_uses_lichun_and_concurrent_decade_only():
    from datetime import datetime
    from yishu_core.ganzhi_calendar import ganzhi_pair, year_ganzhi_index

    c = chart("2026 年行运和流月", datetime_str="1990-05-20 12:00", gender="男")
    a = analyze(c, year=2026)
    con = a["conclusion"]
    midyear = year_ganzhi_index(datetime(2026, 7, 1), boundary="instant")
    assert [(y["year"], y["ganzhi"]) for y in con["liunian"]] == [(2026, ganzhi_pair(midyear))]
    assert a["liu_yue"][0]["ganzhi"] == "庚寅"
    assert [x["dayun"] for x in con["dayun_liunian"]] == ["乙酉"]
    for text in (brief(a), render(a)):
        assert text.count("2026 流年") == 1 and "乙酉（自 2025-12-24 起）" in text
        assert "大运起点" not in text and "大运壬午" not in text
        assert "庚寅" in text
    before_spring = chart("流年", datetime_str="1990-01-01 12:00", gender="男")
    year = analyze(before_spring, year=2026)["conclusion"]["liunian"][0]
    assert (year["age"], year["ganzhi"]) == (37, "丙午")


def test_year_with_two_decades_and_years_outside_the_table():
    import pytest

    c = chart("岁运", datetime_str="1990-05-20 12:00", gender="男")
    transition = analyze(c, year=2005)
    assert [row["dayun"] for row in transition["conclusion"]["dayun_liunian"]] == ["壬午", "癸未"]
    assert "中途交运" in brief(transition)
    for year in (1990, 2076):
        a = analyze(c, year=year)
        assert not a["conclusion"]["dayun_liunian"]
        assert "不在已排的大运区间" in brief(a)
    for year in (1989, 9999):
        with pytest.raises(ValueError, match="流年"):
            analyze(c, year=year)


def test_brief_distinguishes_unknown_boundary_and_missing_gender():
    text = brief(_unknown())
    assert "三柱" in text and "四柱：" not in text and "不判强弱" in text
    a = analyze(chart("格局", datetime_str="2024-02-04 16:26", gender="女"))
    for text in (brief(a), render(a)):
        assert "年柱候选" in text and "月柱候选" in text
        assert all(gz in text for gz in ("癸卯", "甲辰", "乙丑", "丙寅"))
        assert not any(word in text for word in ("None", "{", "时辰未知", "主格为"))
    text = brief(analyze(chart("2026年流年", datetime_str="1990-05-20 12:00"), year=2026))
    assert "未提供性别" in text and "丙午" in text and "同期大运" not in text


def test_brief_uses_the_asked_topic_and_keeps_competing_readings_separate():
    def answer(q, when="1990-05-20 12:00"):
        return brief(analyze(chart(q, datetime_str=when, gender="男")))
    assert "日柱 乙酉" in answer("婚姻宫") and "子女宫" not in answer("婚姻宫")
    assert "干十神=日主" in answer("十神藏干")
    assert "主格为伤官格" in answer("格局") and "候选" in answer("格局")
    conflict = answer("调候和扶抑", "1990-02-09 04:30")
    assert "调候主神为丙" in conflict and "分歧" in conflict and "喜用印、比劫" in conflict
    assert "调候主神与扶抑喜用一致" in answer("调候")


def test_brief_explains_tiaohou_priority_only_with_matching_trace():
    a = analyze(chart("调候和扶抑如果意见不同，以哪个为先，为什么？",
                      datetime_str="1990-02-09 04:30", gender="男"))
    answer = brief(a)
    assert "初春还冷" in answer and "没有统一的先后" in answer
    trace = a.pop("rule_trace")
    assert "初春还冷" not in brief(a)
    a["rule_trace"] = trace
    step = next(item for item in trace if item["rule_id"] == "ming.tiaohou")
    step["lookup"]["month_branch"] = "酉"
    assert "初春还冷" not in brief(a)


def test_single_topic_report_preserves_question_and_focus():
    import pytest

    def birth(q):
        return chart(q, datetime_str="1990-05-20 12:00", gender="男")

    c = birth("1990年出生，求测2026年财运")
    a = analyze(c)
    assert [y["year"] for y in a["conclusion"]["liunian"]] == [2026]
    for text in (brief(a), render(a)):
        assert "月支藏戊为正财" in text and "乙酉（自 2025-12-24 起）" in text
        assert "日主体性" not in text and "父母宫" not in text
    with pytest.raises(ValueError, match="不一致"):
        analyze(c, year=2025)
    assert "主格" not in render(analyze(birth("我想看婚姻宫")))
    assert "日主体性" in render(analyze(birth("完整命局和调候")))
    assert "壬午运" not in render(analyze(birth("流年如何")))
    assert "所问年份" in brief(analyze(birth("2024年和2026年流年")))


def test_requested_year_distinguishes_events_birth_and_relative_dates():
    from datetime import date
    from input_normalize import question_years, requested_year

    def ask(q, year=None):
        return analyze(chart(q, datetime_str="1990-05-20 12:00", gender="男"), year=year)

    for question in ("我1990年生，2026年换工作", "2026 年能不能升职", "流年看2026年",
                     "2024年换工作后，2026年跳槽如何", "2026年适合结婚吗"):
        result = ask(question)
        assert [item["year"] for item in result["conclusion"]["liunian"]] == [2026]
        assert "2026 流年" in brief(result)
    text = render(ask("2026年跳槽合适吗"))
    assert "新旧岗位" in text and "能确定录用" not in text and "调候主神" not in text
    assert "不能确定婚期" in brief(ask("2026年适合结婚吗"))
    assert requested_year("1990年5月20日出生，想看看今年的工作", None) == date.today().year
    assert requested_year("去年换了工作，明年能升职吗", None) == date.today().year + 1
    assert requested_year("明年能升职吗", 2026) == 2026
    for q in ("1990年生人婚姻怎么样", "我生于1990年", "月薪5000工作如何", "2024年换过工作"):
        assert not question_years(q)
    for q in ("2024年和2026年财运", "2024-2026年事业", "今年与明年能赚到钱吗"):
        assert "分别指定所问年份" in brief(ask(q))
        assert "本次只对照" in brief(ask(q, 2026))


def test_dahounian_is_not_read_as_hounian():
    """大后年是 +3；不能因包含“后年”被截成 +2，显式目标年仍可复现。"""
    from datetime import date
    from input_normalize import requested_months, requested_year

    assert requested_year("大后年财运如何", None) == date.today().year + 3
    assert requested_year("大后年财运如何", 2030) == 2030
    assert requested_months("大后年下半年事业", 2030) == [7, 8, 9, 10, 11, 12]
    assert requested_year("后年财运如何", None) == date.today().year + 2
    result = analyze(chart("大后年财运如何", datetime_str="1990-05-20 12:00", gender="男"), year=2030)
    assert [item["year"] for item in result["conclusion"]["liunian"]] == [2030]
    assert "2030 流年" in brief(result)


def test_chinese_numeral_year_and_year_ranges_are_not_dropped():
    from input_normalize import question_year_range, question_years, requested_year

    def ask(q, year=None):
        return analyze(chart(q, datetime_str="1990-05-20 12:00", gender="男"), year=year)

    for question in ("二〇二六年运势如何", "二零二六年财运", "２０２６年运势", "2026年1月到6月运势"):
        result = ask(question)
        assert [item["year"] for item in result["conclusion"]["liunian"]] == [2026]
        assert "2026 流年" in brief(result)
    assert "所问月份" in brief(ask("2026年1月到6月运势"))
    ranged = ask("2026年以前的事业运")
    assert "年份区间" in brief(ranged) and "2026 流年" not in brief(ranged)
    assert requested_year("二〇二六年运势", None) == 2026
    assert requested_year("2026年以前的事业运", None) is None
    assert question_year_range("2026年以前的事业运")
    assert not question_years("1990年5月20日出生")


def test_year_suffixes_and_no_nian_forms_are_read_as_target_year():
    from input_normalize import question_year_range, question_years, requested_year

    def ask(q):
        return analyze(chart(q, datetime_str="1990-05-20 12:00", gender="男"))

    for question in ("2026年底运势", "2026年度运势", "2026年尾运势",
                     "2026年上半年运势", "2026年第一季度运势", "二〇二六运势"):
        result = ask(question)
        assert [item["year"] for item in result["conclusion"]["liunian"]] == [2026]
        assert "2026 流年" in brief(result)
    assert requested_year("2026年前运势", None) is None
    assert question_year_range("2026年前运势")
    assert requested_year("从2026年开始的运势", None) is None
    assert question_year_range("从2026年开始的运势")
    assert "2026-02-17" in brief(ask("2026年春节前运势"))
    assert not question_years("2026年前途")


def test_year_run_questions_and_reference_topics_are_answered():
    def ask(q):
        return analyze(chart(q, datetime_str="1990-05-20 12:00", gender="男"))

    for question in ("2026年交运", "2026年换大运", "2026年起运"):
        result = ask(question)
        assert [item["year"] for item in result["conclusion"]["liunian"]] == [2026]
        text = brief(result)
        assert "2026 流年" in text and "大运起点" not in text
    shensha = brief(ask("神煞有哪些"))
    assert "文昌贵人" in shensha and "不批吉凶" in shensha
    assert "主格为" not in shensha
    gong = brief(ask("我的命宫身宫"))
    assert "命宫：壬午" in gong and "身宫：戊子" in gong
    assert "胎元：壬申" in brief(ask("胎元是什么"))
    nayin = brief(ask("纳音是什么"))
    assert all(word in nayin for word in ("路旁土", "白蜡金", "泉中水", "杨柳木"))


def test_requested_civil_months_get_core_month_ganzhi():
    from datetime import date
    from input_normalize import requested_months

    def ask(q):
        return analyze(chart(q, datetime_str="1990-05-20 12:00", gender="男"))

    assert requested_months("2026年1月到6月运势", 2026) == [1, 2, 3, 4, 5, 6]
    assert requested_months("2026年第一季度运势", 2026) == [1, 2, 3]
    assert requested_months("2026年5月运势", 2026) == [5]
    assert not requested_months("1990年5月20日出生，2026年运势", 2026)
    this = date.today().year
    assert requested_months("今年1月到6月运势", this) == [1, 2, 3, 4, 5, 6]
    assert requested_months("明年上半年运势", this + 1) == [1, 2, 3, 4, 5, 6]
    assert requested_months("明年上半年运势", this) == [1, 2, 3, 4, 5, 6]
    assert requested_months("去年换工作，明年上半年运势", this + 1) == [1, 2, 3, 4, 5, 6]
    text = brief(ask("2026年1月到6月运势"))
    assert "所问月份" in text and "1月己丑" in text and "6月甲午" in text
    assert "交节前后以具体日期为准" in text
    assert "所问月份" not in brief(ask("2026年流月"))
    single = brief(ask("2026年5月运势"))
    assert "5月癸巳" in single and "1月己丑" not in single
    assert "所问月份" in brief(ask("今年1月到6月运势"))


def test_day_boundary_does_not_shift_all_annual_pillars_before_spring():
    from yishu_core.ganzhi_calendar import ganzhi_of, qualified_term
    from bazi_factors.dayun import liunian_table
    for boundary, first in (("day", 1990), ("instant", 1989)):
        c = chart("2027年流年", datetime_str="1990-02-04 05:30", gender="男", boundary=boundary)
        rows = liunian_table(c)
        assert rows[0]["year"] == first and rows[0]["ganzhi"] == c["pillars"]["year"]["ganzhi"]
        for row in rows:
            spring = qualified_term(row["year"], "立春")["instant"]
            assert row["ganzhi"] == ganzhi_of(spring, "instant").year_ganzhi
        for profile in (None, "bazi.profile.qianli_minggao"):
            a = analyze(c, profile_id=profile)
            annual, = a["conclusion"]["liunian"]
            assert (annual["year"], annual["ganzhi"], annual["age"]) == (2027, "丁未", 2027 - first)
            assert all(m["liunian"] == annual["ganzhi"] for m in a["conclusion"]["dayun_liunian"])


def test_calendar_day_uses_the_actual_jie_and_the_requested_minute():
    from datetime import datetime, timedelta
    from yishu_core.ganzhi_calendar import qualified_term
    at = qualified_term(2026, "立春")["instant"]
    birth = "1990-05-20 12:00"
    for profile in (None, "bazi.profile.qianli_minggao"):
        def ask(q):
            return analyze(chart(q, datetime_str=birth, gender="男"), profile_id=profile)

        full = ask("二〇二六年二月四日流月和大运")
        before, after = full["question_calendar"]["segments"]
        assert before["stop"] == after["start"] == at.isoformat(timespec="seconds")
        assert (before["year"], after["year"], after["term"]) == (2025, 2026, "立春")
        assert before["month_ganzhi"] != after["month_ganzhi"]
        for text in (brief(full), render(full)):
            assert "立春" in text and "从寅月起依次" not in text and "请指定所问年份" not in text
            assert all(s["year_ganzhi"] in text and s["month_ganzhi"] in text for s in (before, after))
        # 分钟本身跨界也不能强取其中一侧。
        for offset, expected in ((-1, [before]), (0, [before, after]), (1, [after])):
            tick = at + timedelta(minutes=offset)
            day = ask(f"{tick:%Y-%m-%d %H:%M}流月")["question_calendar"]
            assert [s["year"] for s in day["segments"]] == [s["year"] for s in expected]
            assert datetime.fromisoformat(day["segments"][0]["start"]) == tick.replace(second=0)


def test_calendar_month_scopes_comparison_and_replay():
    from unittest.mock import patch
    c = chart("我1990年5月20日出生，问2026年1月流月", datetime_str="1990-05-20 12:00", gender="男")
    a = analyze(c, compare_profile="bazi.profile.qianli_minggao")
    rows = a["question_calendar"]["segments"]
    assert rows[0]["start"] == "2026-01-01T00:00:00" and rows[-1]["stop"] == "2026-02-01T00:00:00"
    assert {r["year"] for r in rows} == {2025} and rows[1]["term"] == "小寒"
    compare = {s["step"]: s for s in a["profile_comparison"]["steps"]}
    assert compare["所问流年"]["primary"] == compare["所问流年"]["secondary"] == rows[0]["year_ganzhi"]
    with patch("yishu_core.ganzhi_calendar.ganzhi_of", side_effect=AssertionError):
        for text in (brief(a), render(a), render_view(a, "evidence")):
            assert rows[0]["year_ganzhi"] in text and "丙午" not in text


def test_calendar_run_limits_and_invalid_dates():
    import pytest

    def ask(q, gender="男", year=None):
        return analyze(chart(q, datetime_str="1990-05-20 12:00", gender=gender), year=year)

    day = ask("看2025-12-24交运")
    left, right = day["question_calendar"]["segments"]
    assert left["dayun"] != right["dayun"] and right["transition"]
    assert left["stop"] == right["start"] == "2025-12-24T08:36:00"
    assert left["dayun"] not in brief(ask("2025年12月24日08:36的大运"))
    assert "大运未定" in brief(ask("2026年1月1日大运", gender=None))
    assert "尚未起运" in brief(ask("1991年1月1日大运"))
    assert "超出已排大运" in brief(ask("2090年1月1日大运"))
    assert ask("二〇二六年二月四号上午八点流月")["question_calendar"]["time"] == "08:00"
    assert ask("2026年2月4日下午4点半大运")["question_calendar"]["time"] == "16:30"
    assert ask("看2月4日流月", year=2026)["question_calendar"]["date"] == "2026-02-04"
    assert ask("2025年2月1日换了工作，想问2026年1月工作如何")["question_calendar"]["year"] == 2026
    assert ask("2026年1至3月运势")["question_calendar"] == ask("2026年一季度流月")["question_calendar"]
    assert not ask("1990-05-20 12:00出生，问2026年事业")["question_calendar"].get("segments")
    assert ask("明年2月29日流月", year=2028)["question_calendar"]["date"] == "2028-02-29"
    for q in ("2026年2月29日工作", "2026年13月流月", "2026年2月4日至5日流月", "1990年3月1日大运",
              "2026年2月4日25:01流月", "农历2026年2月4日流月", "2026年3月到1月运势",
              "2026年1月、3月流月", "2026年2月4日04:01:51流月", "2026年1月8日之前大运"):
        with pytest.raises(ValueError):
            ask(q)
    with pytest.raises(ValueError, match="不一致"):
        ask("2026-02-04流月", year=2025)


def test_calendar_scope_excludes_same_year_background_and_preserves_clock_precision():
    import pytest
    from input_normalize import question_calendar, requested_year

    def scope(question):
        return question_calendar(question, requested_year(question, None))

    assert scope("1990年5月出生，1990年12月大运") == scope("1990年12月大运")
    assert scope("2026年1月生意如何") == scope("2026年1月流月")
    assert scope("1990年农历五月初五出生，问2026年1月流月") == scope("2026年1月流月")
    for clock, expected in (("四点零一分", "04:01"), ("四点零二分", "04:02"), ("下午两点一刻", "14:15"),
                            ("上午四点三刻", "04:45"), ("4时零5分", "04:05")):
        assert scope(f"2026年2月4日{clock}流月")["time"] == expected
    for q in ("2026年农历五月初五流月", "2026年2月4日4时01分55秒大运", "2026年2月4日子时大运",
              "2026年2月4日4点后大运", "2026年2月4日23:00到次日大运"):
        with pytest.raises(ValueError):
            scope(q)


def test_lunar_and_qingming_festival_dates_are_converted():
    def ask(q):
        return analyze(chart(q, datetime_str="1990-05-20 12:00", gender="男"))

    assert "2026-02-17" in brief(ask("2026年春节前运势"))
    assert "2027-02-06" in brief(ask("2027年春节前运势"))
    assert "2028-05-28" in brief(ask("2028年端午前运势"))
    assert "2026-04-05" in brief(ask("2026年清明前运势"))
    relative = brief(ask("今年中秋前运势"))
    assert "中秋按农历表换算为" in relative and "公历" in relative


def test_ten_god_topics_list_the_roles_mechanically():
    def ask(q):
        return analyze(chart(q, datetime_str="1990-05-20 12:00", gender="男"))

    yin = brief(ask("我的印星怎么样"))
    assert "命局中的印星" in yin and "时干壬为正印" in yin and "十神关系" in yin
    guan = brief(ask("我的官杀怎么样"))
    assert "年干庚为正官" in guan and "月干辛为七杀" in guan
    shi = brief(ask("我的食伤怎么样"))
    assert "年支藏丁为食神" in shi and "月支藏丙为伤官" in shi
    bi = brief(ask("我的比劫怎么样"))
    assert "命局中的比劫" in bi and "均未见" in bi


def test_xiaoyun_topic_lists_ages_and_ten_gods():
    text = brief(analyze(chart("我的小运", datetime_str="1990-05-20 12:00", gender="男")))
    assert "小运（1–12岁）" in text
    assert "1岁癸未（偏印）" in text and "12岁甲午（劫财）" in text
    assert "小运只作参考" in text


def test_related_evidence_is_selected_without_promising_an_outcome():
    def answer(q):
        return brief(analyze(chart(q, datetime_str="1990-05-20 12:00", gender="男")))
    assert "未见土" in answer("五行缺什么") and "不另计藏干" in answer("五行缺什么")
    assert "夫妻宫" in answer("什么时候结婚") and "不能确定事件发生的时间" in answer("什么时候结婚")
    assert "医生" in answer("健康如何") and "主格" not in answer("健康如何")
    assert "性格定型" in answer("性格怎么样")
    assert "不能替你选职业" in answer("适合创业还是考公")


def test_default_render_matches_baseline_fingerprint():
    a = _minute()
    for step in a["rule_trace"]:
        step["evidence"] = []
    text = render(a)
    assert hashlib.md5(text.encode("utf-8")).hexdigest() == _BASELINE_MD5


def test_default_render_differs_from_views():
    a = _minute()
    default = render(a)
    for view in ("summary", "evidence", "audit"):
        assert render_view(a, view) != default


# ------------------------------------------------------------ 三视图要素
def test_summary_view_elements():
    a = _minute()
    text = render_view(a, "summary")
    for section in ("输入质量", "核心结构", "关键依据", "边界提醒"):
        assert section in text, f"summary 缺段落：{section}"
    # 先结论后依据：核心结构段在关键依据段之前
    assert text.index("核心结构") < text.index("关键依据")


def test_evidence_view_elements():
    a = _minute()
    text = render_view(a, "evidence")
    for section in ("四柱", "藏干十神", "强弱评分", "格局与成败", "调候", "大运", "神煞"):
        assert section in text, f"evidence 缺段落：{section}"
    assert "来源" in text


def test_audit_view_elements():
    a = _minute()
    text = render_view(a, "audit")
    for section in ("输入假设", "警告逐条", "引文位置", "字段来源", "版本信息"):
        assert section in text, f"audit 缺段落：{section}"
    assert "zi_policy_explicit" in text


def test_four_source_labels_present():
    minute_evidence = render_view(_minute(), "evidence")
    # 精确盘：书源原句／引擎映射／解释三类可在证据视图出现
    assert "书源原句" in minute_evidence
    assert "引擎映射" in minute_evidence
    assert "解释" in minute_evidence
    # unknown 盘：未知标注必须出现
    unknown_evidence = render_view(_unknown(), "evidence")
    assert "未知" in unknown_evidence or "不可用" in unknown_evidence


def test_unknown_view_gives_no_strength_conclusion():
    a = _unknown()
    for view in ("summary", "evidence", "audit"):
        text = render_view(a, view)
        problems = validate_view(view, text, a)
        assert problems == [], f"unknown {view} 校验未过：{problems}"
        # 不得把强弱档写成真实结论档
        for level in ("偏弱", "偏强", "中和", "从旺", "从强"):
            assert f"强弱档：{level}" not in text


# ------------------------------------------------------------ CLI rc=0
def _run_cli(*args: str) -> subprocess.CompletedProcess:
    env = dict(os.environ, PYTHONUTF8="1", PYTHONIOENCODING="utf-8")
    return subprocess.run(
        [sys.executable, str(RENDER_PY), *args],
        capture_output=True, text=True, encoding="utf-8", env=env, cwd=str(BAZI),
    )


def test_cli_views_and_help_rc_zero():
    analyze_file = HERE / "_report_views_tmp.json"
    try:
        analyze_file.write_text(json.dumps(_minute(), ensure_ascii=False), encoding="utf-8")
        for view in ("summary", "evidence", "audit"):
            r = _run_cli(str(analyze_file), "--view", view)
            assert r.returncode == 0, f"{view} rc={r.returncode}: {r.stderr}"
            assert r.stdout.strip(), f"{view} 无产出"
        r = _run_cli(str(analyze_file))
        assert r.returncode == 0, f"默认 rc={r.returncode}: {r.stderr}"
        r = _run_cli("--help")
        assert r.returncode == 0, f"--help rc={r.returncode}: {r.stderr}"
    finally:
        if analyze_file.exists():
            analyze_file.unlink()


# ------------------------------------------------------------ 内存注入负例
def test_injected_out_of_scope_fact_is_flagged():
    a = _minute()
    text = render_view(a, "evidence") + "\n某年必升职，今后必富。"
    problems = validate_view("evidence", text, a)
    print("判红证据（结构外事实）：", problems)
    assert problems, "注入结构外事实后校验未判红"
    assert any("必" in p or "升职" in p for p in problems)


def test_missing_unknown_marker_is_flagged():
    a = _unknown()
    text = render_view(a, "audit").replace("未知", "").replace("不可用", "")
    problems = validate_view("audit", text, a)
    print("判红证据（漏标未知）：", problems)
    assert problems, "删掉未知标注后校验未判红"
    assert any("未知" in p for p in problems)


def test_chengge_rewritten_as_wealth_talk_is_flagged():
    a = _minute()
    text = render_view(a, "evidence").replace("成格", "必富之格")
    problems = validate_view("evidence", text, a)
    print("判红证据（成格→富贵措辞）：", problems)
    assert problems, "把成格改写成富贵措辞后校验未判红"
    assert any("必富" in p for p in problems)


def test_evidence_source_column_removed_is_flagged():
    a = _minute()
    text = render_view(a, "evidence").replace("| 来源 |", "|  |").replace("来源", "读数")
    problems = validate_view("evidence", text, a)
    print("判红证据（来源列丢失）：", problems)
    assert problems, "删掉 evidence 来源列后校验未判红"
    assert any("来源" in p for p in problems)


def test_clean_outputs_have_no_problems():
    minute = _minute()
    unknown = _unknown()
    for view in ("summary", "evidence", "audit"):
        assert validate_view(view, render_view(minute, view), minute) == []
        assert validate_view(view, render_view(unknown, view), unknown) == []


def test_weakness_first_and_fuyi_conditions_are_part_of_answer():
    for question in ("我是身强还是身弱", "日元旺衰如何", "八字偏弱吗"):
        a = analyze(chart(question, datetime_str="1990-02-09 04:30", gender="男"))
        text = render(a)
        assert text.index("偏弱") < text.index("四柱：")
        assert "身体健康" in text and "交节" in text and "项目权重" in text
        assert "主格为" not in text and "调候主神" not in text
        assert "ming.strength" in text and "ming.pattern" not in text
    assert "偏弱" not in render(_unknown())
    a = _minute()
    a.pop("rule_trace")
    assert "旧记录未保存" in render(a)


def test_auto_review_keeps_only_supported_differences_for_the_actual_question(tmp_path):
    from unittest.mock import patch
    c = chart("身强还是身弱", datetime_str="1982-03-03 12:00", gender="男")
    normal = analyze(c)
    a = analyze(c, auto_review=True)
    comparison = a["profile_comparison"]
    assert comparison["auto_review"] is True
    assert comparison["steps"] == [{"step": "日主强弱", "primary": "偏弱", "secondary": "偏旺", "status": "不同"}]
    assert all(s["domain"] == "strength" for s in comparison["rule_trace"])
    assert "profile_comparison" not in normal and a["conclusion"] == normal["conclusion"]
    for text in (brief(a), render(a)):
        assert "按默认口径" in text and "偏弱" in text and "偏旺" in text
        assert "《千里命稿》专题" in text and "帮扶4字" in text and "生扶2.2" in text
        assert "## 同盘对照" not in text and "qianli.start" not in text
    with patch("bazi_factors.rule_trace.reviewed_rules", return_value={}):
        assert "profile_comparison" not in analyze(c, auto_review=True)
    assert "profile_comparison" not in analyze(c, profile_id=normal["profile"]["id"], auto_review=True)
    for q, dt in (("五行缺什么", "1982-03-03 12:00"), ("强弱", "1990-02-04 10:14"),
                  ("强弱", "1990-02-09 04:30"), ("强弱", "1989-05-25 20:00")):
        assert "profile_comparison" not in analyze(chart(q, datetime_str=dt, gender="男"), auto_review=True)
    source = tmp_path / "chart.json"
    source.write_text(json.dumps(c), encoding="utf-8")
    raw = subprocess.check_output([sys.executable, str(BAZI / "scripts" / "analyze.py"), str(source), "--auto-review"])
    assert json.loads(raw)["profile_comparison"]["steps"] == comparison["steps"]


def test_auto_review_tracks_the_subject_of_strength_and_explicit_exclusions():
    def ask(q):
        return analyze(chart(q, datetime_str="1982-03-03 12:00", gender="男"), auto_review=True)
    for q in ("不问身强身弱，只问五行缺什么", "财星的旺衰如何", "事业运势强弱如何", "五行旺衰如何"):
        result = ask(q)
        assert "profile_comparison" not in result
        assert "按默认口径，日主" not in brief(result)
    assert "本身计数" in brief(ask("不用看身强身弱只问五行缺什么"))
    assert "profile_comparison" in ask("不问财星旺衰，只看日主强弱")
    assert "profile_comparison" in ask("财星旺衰和日主强弱都看")
    wealth = brief(ask("只问财星的旺衰"))
    assert "月支余气" in wealth and "财星旺衰暂不定" in wealth
    assert "月令、通根与生克" in wealth
    assert "财星旺衰暂不定" not in brief(ask("不问财星旺衰，只问收入"))
    assert "偏财旺衰暂不定" in brief(ask("只问偏财强弱"))
    assert "为正财" not in brief(ask("只问偏财强弱"))
    assert brief(ask("事业与官杀旺衰")).count("命局中的官杀") == 1
    for star in ("正印", "七杀", "食神", "比肩"):
        assert star + "旺衰暂不定" in brief(ask("只问" + star + "旺衰"))


def test_auto_review_compares_overlapping_runs_not_birth_offset_alone():
    def read(q):
        return analyze(chart(q, datetime_str="1990-05-20 12:00", gender="男"), auto_review=True)
    a = read("2025年12月22日走哪步大运")
    assert a["profile_comparison"]["steps"] == [
        {"step": "所问运段", "primary": "甲申", "secondary": "乙酉", "status": "不同"}]
    for text in (brief(a), render(a)):
        assert "甲申" in text and "乙酉" in text and "四个公历月" in text and "一百二十天" in text
    step = a["profile_comparison"]["steps"][0]
    step["secondary"] = step["primary"]
    assert "《千里命稿》专题" not in brief(a)
    assert "## 关键分歧" not in render_view(a, "evidence")
    for q in ("2025年12月19日大运", "2025年12月25日大运", "2026年走哪一步大运", "2025年12月22日五行缺什么"):
        assert "profile_comparison" not in read(q)


def test_auto_replay_requires_both_live_evidence_chains_and_preserves_original_answer():
    from copy import deepcopy
    for birth, q in (("1982-03-03 12:00", "身强还是身弱"), ("1990-05-20 12:00", "2025年12月22日走哪步大运")):
        c = chart(q, datetime_str=birth, gender="男")
        normal = brief(analyze(c))
        original = analyze(c, auto_review=True)
        assert "《千里命稿》专题" in brief(original)
        for primary in (True, False):
            for remove in (True, False):
                damaged = deepcopy(original)
                reading = damaged if primary else damaged["profile_comparison"]
                for step in reading["rule_trace"]:
                    if remove:
                        step["evidence"] = []
                    else:
                        for entry in step["evidence"]:
                            entry["summary"] = "失效的旧凭证"
                assert brief(damaged) == normal
                assert "## 关键分歧" not in render_view(damaged, "evidence")
    for q in ("2025年12月22日五行缺什么", "2025年12月五行缺什么"):
        a = analyze(chart(q, datetime_str="1990-05-20 12:00", gender="男"), auto_review=True)
        assert "按四柱天干" in brief(a) and "流月" not in brief(a) and "交节前后" not in brief(a)


def test_explicit_strength_comparison_distinguishes_no_verdict_from_conflict():
    from bazi_factors.qianli import PROFILE
    c = chart("身强还是身弱", datetime_str="1990-02-09 04:30", gender="男")
    a = analyze(c, compare_profile=PROFILE, auto_review=True)
    assert "auto_review" not in a["profile_comparison"]
    assert len(a["profile_comparison"]["steps"]) > 1
    for text in (brief(a), render(a)):
        assert "其中一侧未定" in text and "不能据此反推" in text
    a["profile_comparison"]["rule_trace"] = []
    assert "缺少可核对的强弱依据" in brief(a) and "结论为未定" not in brief(a)


def test_profile_comparison_runs_each_branch_and_reports_limitations():
    from copy import deepcopy
    import pytest
    from bazi_factors.qianli import PROFILE

    c = chart("格局与2026年大运", datetime_str="1990-02-09 04:30", gender="男")
    original = deepcopy(c)
    a = analyze(c, compare_profile=PROFILE)
    b = analyze(c, profile_id=PROFILE, compare_profile=a["profile"]["id"])
    assert c == original
    assert b["profile"]["maturity"] == "research"
    assert b["rule_trace"] == a["profile_comparison"]["rule_trace"]
    assert a["rule_trace"] == b["profile_comparison"]["rule_trace"]
    steps = {step["step"]: step for step in a["profile_comparison"]["steps"]}
    assert steps["四柱"]["status"] == steps["首运"]["status"] == "相同"
    assert steps["取格"]["primary"] == "月刃格" and steps["取格"]["secondary"] == "正财格"
    assert steps["交运时间"]["status"] == steps["见刃"]["status"] == "不同"
    assert b["strength"]["strength"] == "未定" and not b["conclusion"]["useful_gods"]
    assert b["tiaohou"] is None and not b.get("xiang")
    assert "同盘对照" in render(a) and "专题研究" in render(b)
    with pytest.raises(ProfileSelectionError, match="两套不同口径"):
        analyze(c, profile_id=PROFILE, compare_profile=PROFILE)


def test_boundary_comparison_reports_both_profiles_without_choosing_pillars():
    from copy import deepcopy
    from bazi_factors.qianli import PROFILE

    c = chart("格局与大运", datetime_str="1990-02-04 10:14", gender="男")
    single = analyze(c)
    default = single["profile"]["id"]
    legacy = deepcopy(single)
    legacy.pop("profile")
    legacy.pop("rule_trace")

    def reports(a):
        yield render(a)
        for view in ("summary", "audit", "default", "full", "evidence", "time"):
            text = render_view(a, view)
            assert not validate_view(view, text, a)
            yield text

    for a in (single, legacy):
        for text in reports(a):
            assert "同盘对照" not in text and PROFILE not in text
            assert "年柱候选" in text and "月柱候选" in text
    for primary, other in ((default, PROFILE), (PROFILE, default)):
        a = analyze(c, profile_id=primary, compare_profile=other)
        assert a["profile_comparison"]["steps"] == [
            {"step": "四柱", "primary": "未定", "secondary": "未定", "status": "条件不足或未覆盖"}
        ]
        original = deepcopy(a)
        for text in reports(a):
            assert text.count("同盘对照") == 1
            assert f"本次口径：{primary}" in text and f"对照口径：{other}" in text
            assert text.count("停判") == 2 and "专题研究" in text
            assert all(reason in text for reason in a["conclusion"]["undetermined_reason"])
            assert "年柱候选" in text and "月柱候选" in text
            assert "| 四柱 |" not in text and "主格为" not in text and "大运起点" not in text
        assert a == original


def test_qianli_rules_activate_only_under_their_conditions():
    from bazi_factors.qianli import PROFILE
    from chart import chart_from_pillars

    def run(date):
        return analyze(chart("用神与2027年流年", datetime_str=f"1985-{date} 04:30", gender="男"), PROFILE)

    strong, weak = run("03-08"), run("02-09")
    assert (strong["strength"]["grade"], strong["strength"]["pattern_use"]) == ("最强", ["财"])
    assert (weak["strength"]["grade"], weak["strength"]["pattern_use"]) == ("最弱", ["印"])
    assert weak["conclusion"]["liunian"][0]["use_hits"] == ["干"]
    assert weak["conclusion"]["dayun_liunian"][0]["periods"][0]["weights"] == [7, 3]
    assert run("01-03")["strength"]["pattern"] == "月刃格"
    assert run("01-08")["strength"]["tentative_special"] == ""
    assert run("02-08")["strength"]["tentative_special"] == "从杀待辨"
    assert run("12-13")["strength"]["pattern_use"] == ["印"]
    dates = ("01-01", "01-03", "01-08", "02-08", "02-09", "03-08", "03-10", "12-13")
    active = {step["rule_id"] for date in dates for step in run(date)["rule_trace"]}
    secondary = analyze(chart("日主强弱如何", datetime_str="1971-09-26 06:00"), PROFILE)
    active.update(step["rule_id"] for step in secondary["rule_trace"])
    registry = json.loads((BAZI / "data/rules/rule_registry.json").read_text(encoding="utf-8"))
    assert active == {row["rule_id"] for row in registry["profile_rules"] if row["profile"] == PROFILE} | {"ming.dayun"}
    direct = chart_from_pillars(dict(year="壬子", month="壬辰", day="丁酉", hour="甲辰"), gender="男")
    limited = analyze(direct, PROFILE)
    assert limited["strength"]["season"] is None and not limited["dayun"]
    assert "ming.dayun" not in {step["rule_id"] for step in limited["rule_trace"]}


def test_qianli_three_branches_can_outweigh_the_count():
    from bazi_factors.qianli import PROFILE

    def read(stamp):
        return analyze(chart("日主强弱和喜用如何", datetime_str=stamp), PROFILE)

    # 强弱篇 981–983，天干无助而三支得气。下一时刻的组合仅作条件对照。
    strong = read("1971-09-26 06:00")
    weak = read("1992-03-19 16:00")
    for a, grade, band, useful in ((strong, "次强", "偏旺", ["官杀", "食伤", "财"]),
                                    (weak, "次弱", "偏弱", ["印", "比劫"])):
        assert a["strength"]["grade"] == grade and a["conclusion"]["strength"] == band
        assert a["conclusion"]["useful_gods"] == useful
        trace = {step["rule_id"]: step for step in a["rule_trace"]}
        assert "qianli.extremes" not in trace
        assert grade in trace["qianli.strength"]["condition"]
        assert [e["claim_id"] for e in trace["qianli.secondary"]["evidence"]] == ["B010-A19"]
        for text in (brief(a), render(a), render_view(a, "default")):
            assert grade in text and band in text and "、".join(useful) in text
    assert read("1971-09-26 16:00")["strength"]["grade"] != "次强"
    assert read("1974-12-27 12:00")["strength"]["grade"] == ""
    assert read("1974-03-24 00:00")["strength"]["grade"] == "最强"
    assert read("2028-09-06 12:00")["strength"]["grade"] == "最弱"
    for stamp in ("2023-03-19 14:00", "1963-04-03 14:00", "2018-08-07 18:00"):
        unresolved = read(stamp)
        assert unresolved["strength"]["strength"] == "未定"
        assert not unresolved["conclusion"]["useful_gods"]
        assert "印当令且多" in brief(unresolved)
        assert not any(t["rule_id"] in ("qianli.extremes", "qianli.secondary") for t in unresolved["rule_trace"])
    assert read("2041-09-25 12:00")["strength"]["grade"] == "最强"


def test_true_child_follows_output_and_wealth_only_when_supported():
    from bazi_factors.qianli import PROFILE

    def read(stamp):
        return analyze(chart("日主强弱和喜用如何", datetime_str=stamp), compare_profile=PROFILE)

    # 《滴天髓阐微》1658–1667、5265–5267，顺局与巳月乙木调候需分列。
    a = read("1989-05-25 20:00")
    c = a["conclusion"]
    assert c["strength"] == "偏弱" and c["useful_gods"] == ["食伤", "财"]
    assert c["taboo_gods"] == ["印", "官杀"] and c["tiaohou_fuyi_conflict"]["conflict"]
    assert a["tiaohou"]["main"] == "癸"
    assert a["chart_summary"]["喜用"] == "食伤、财"
    for text in (brief(a), render(a), render_view(a, "default")):
        assert "从儿顺势" in text and "食伤、财" in text
        assert "调候主神与扶抑喜用一致" not in text
    assert "食伤再生财" in brief(a)
    use = [s for s in a["rule_trace"] if s["domain"] == "use"]
    assert use[0]["rule_id"] == "ming.cong_er_use" and use[0]["result"] == "食伤、财"
    assert [e["claim_id"] for e in use[0]["evidence"]] == ["B007-A13"]
    assert "从儿" in c["tiaohou_fuyi_conflict"]["fuyi_perspective"]
    assert "扶抑喜用" not in {row["step"] for row in a["profile_comparison"]["steps"]}
    assert all(e["claim_id"] != "B007-A02" for e in use[0]["evidence"])
    for stamp, reason in (("1989-01-16 20:00", "印或官杀透干"), ("1989-10-12 20:00", "月支本气未见食伤")):
        limited = read(stamp)
        assert not limited["conclusion"]["useful_gods"] and not limited["conclusion"]["taboo_gods"]
        assert limited["conclusion"]["tiaohou_fuyi_conflict"] is None
        assert reason in brief(limited) and reason in render_view(limited, "default")
    other = read("1989-04-06 20:00")
    assert other["strength"]["from_type"] == "假从"
    assert "从儿顺势" not in brief(other)


def test_qianli_year_retains_natal_links_without_a_decade():
    from bazi_factors.qianli import PROFILE

    def ask(gender=None, year=2015):
        return analyze(chart(f"{year}年流年", datetime_str="1990-01-05 10:00", gender=gender), PROFILE)

    male, missing = ask("男"), ask()
    row = missing["conclusion"]["liunian"][0]
    assert row == male["conclusion"]["liunian"][0] == ask("女")["conclusion"]["liunian"][0]
    assert row["ganzhi"] == "乙未" and row["use_hits"] == ["支"]
    assert row["use_element"] == "土" and row["use_relations"] == ["岁干克用神", "岁支与用神同类"]
    assert row["stem_branch_relation"] == "岁干克岁支"
    # 乙庚五合与金克木并列，午未六合。仅有配对，不能径断合去。
    natal = [r["text"] for r in row["natal_relations"]]
    assert natal == ["岁干与原局日干合", "原局日干克岁干", "岁支与原局日支合", "原局时干克岁干"]
    for report in (brief(male), brief(missing), render(missing)):
        assert all(note in report for note in natal + row["use_relations"])
        assert "岁干克岁支" in report and "位置和力量" in report
    assert "同期大运" not in brief(missing) and "未提供性别" in brief(missing)
    early = ask("男", 1990)
    assert "不在已排的大运区间" in brief(early) and "岁支克岁干" in brief(early)
    for limited in (missing, early):
        assert not limited["conclusion"]["dayun_liunian"]
        assert not any(r["rule_id"] == "qianli.years" for r in limited["rule_trace"])
    links = male["conclusion"]["dayun_liunian"][0]["relations"]
    assert [r["text"] for r in links if r["scope"] == "run_year"] == [
        "岁干与运干同类", "运干克岁支", "岁支与运支同类"]
    assert [r["text"] for r in links if r["scope"] == "run_natal"] == [
        "运干生原局日支", "运支生原局日干", "运支生原局时干"]
    assert all(r["text"] in brief(male) for r in links)


def test_qianli_year_support_control_and_period_boundaries():
    from bazi_factors.qianli import PROFILE

    def ask(year, birth="1990-01-05 10:00"):
        return analyze(chart("流年", datetime_str=birth, gender="男"), PROFILE, year=year)

    mid = ask(2014)
    assert "岁干生岁支" in brief(mid) and "岁干克用神，岁支生用神" in brief(mid)
    assert "运干生岁支" in brief(mid) and "运支克原局月支" in brief(mid)
    first, last = mid["conclusion"]["dayun_liunian"][0]["periods"]
    assert first["weights"] == [7, 3] and last["weights"] == [3, 7]
    assert first["stop"] == last["start"] == "2014-08-26T16:06"
    assert "岁支生岁干" in brief(ask(2000)) and "岁支克岁干" in brief(ask(2003))
    transition = ask(2019)
    before, after = transition["conclusion"]["dayun_liunian"]
    assert before["periods"][0]["stop"] == after["periods"][0]["start"] == "2019-08-26T16:06"
    prior, later = brief(transition).split("同期大运：癸酉")
    assert "运支克岁支" in prior and "运支生岁支" in later
    assert "运支生岁支" not in prior and "运支克岁支" not in later
    assert "上半年" not in render(transition) and "下半年" not in render(transition)
    clear = ask(2018)
    assert "岁干与岁支同类" in brief(clear) and not clear["conclusion"]["liunian"][0]["natal_relations"]
    assert not any(r["scope"] == "run_natal" for r in clear["conclusion"]["dayun_liunian"][0]["relations"])
    unknown = ask(2015, "1990-02-09 04:30")
    assert not unknown["conclusion"]["liunian"][0]["use_relations"]
    assert "格局用神待定" in brief(unknown) and "岁干克岁支" in brief(unknown)
    assert not any(r["rule_id"] == "qianli.years" for r in unknown["rule_trace"])


def test_qianli_official_does_not_infer_pair_break_from_zi_you():
    from bazi_factors.qianli import PROFILE

    a = analyze(chart("格局", datetime_str="1984-09-17 08:30", gender="男"), PROFILE)
    assert a["pillars"]["year"]["branch"] == "子" and a["pillars"]["month"]["branch"] == "酉"
    assert a["strength"]["pattern"] == "正官格"
    assert "月支逢破" not in a["strength"]["pattern_cheng_bai_basis"]
    assert "底本未列地支相破的配对" in render(a)


def test_evidence_uses_reviewed_matching_rule_only(monkeypatch, tmp_path):
    from bazi_factors import rule_trace
    from yishu_core.review_index import catalog_digest

    monkeypatch.setattr(rule_trace, "_MING_DATA", tmp_path)
    folder = tmp_path / "rules"
    folder.mkdir()
    entry = {"kind": "rule", "rule_id": "ming.strength", "claim_id": "__verified",
             "summary": "复核范围测试", "book": "__测试", "edition": "甲本", "source_sha256": "a" * 64,
             "locations": [{"chapter": "首章", "line": 7, "anchor": "__ref"}],
             "review_status": "external", "review_sha256": "b" * 64}
    payload = {"schema": "yi-reviewed/1", "subject": "bazi", "entries": [entry,
               dict(entry, claim_id="__pending", review_status="engineering"),
               dict(entry, claim_id="__missing", review_sha256=""),
               dict(entry, claim_id="__unused", rule_id="qianli.pattern")]}
    payload["catalog_sha256"] = catalog_digest(payload)
    (folder / "reviewed.json").write_text(json.dumps(payload), encoding="utf-8")
    a = _minute()
    text = render(a)
    assert "__verified" in text and "第7行" in text
    assert all(key not in text for key in ("__pending", "__missing", "__unused"))
    for view in ("summary", "default", "full", "evidence", "audit"):
        assert "源L" not in render_view(a, view)
    for key, value in (("rule_id", "qianli.strength"), ("summary", "改写"), ("review_sha256", "c" * 64)):
        broken = dict(payload, entries=[dict(entry, **{key: value}), *payload["entries"][1:]])
        (folder / "reviewed.json").write_text(json.dumps(broken), encoding="utf-8")
        assert rule_trace.reviewed_rules() == {}
    malformed = dict(entry, locations=[dict(entry["locations"][0], line=True)])
    invalid = dict(payload, entries=[malformed])
    del invalid["catalog_sha256"]
    invalid["catalog_sha256"] = catalog_digest(invalid)
    (folder / "reviewed.json").write_text(json.dumps(invalid), encoding="utf-8")
    assert rule_trace.reviewed_rules() == {}
    monkeypatch.setattr(rule_trace, "_MING_DATA", tmp_path / "absent")
    assert "__verified" not in render(a) and "原复核凭证已失效" in render(a)


def test_tiaohou_uses_only_the_executed_cell_and_rechecks_saved_evidence():
    def run(stamp):
        result = analyze(chart("调候与扶抑", datetime_str=stamp, gender="男"))
        step = next(s for s in result["rule_trace"] if s["rule_id"] == "ming.tiaohou")
        return result, step

    first, spring = run("1990-02-09 04:30")
    autumn, ninth = run("1984-10-18 10:00")
    assert [e["claim_id"] for e in spring["evidence"]] == ["B011-A01"]
    assert [e["claim_id"] for e in ninth["evidence"]] == ["B011-A09"]
    assert "B011-A01" in render(first) and "B011-A01" not in render(autumn)
    assert "B011-A09" in render_view(autumn, "evidence")
    ninth["evidence"] = spring["evidence"]
    assert "原复核凭证已失效" in render(autumn) and "B011-A01" not in render(autumn)
    first["tiaohou"]["main"] = "癸"
    assert "B011-A01" not in render(first)
    missing, step = run("1984-01-12 10:00")
    assert missing["tiaohou"] is None and not step["evidence"] and "未列调候主佐" in render(missing)


def test_yi_autumn_and_no_civil_anchor():
    from chart import chart_from_pillars
    from narrate import narrate

    for stamp, phase, expected in (("1984-09-08 10:00", "秋分前", ("癸", "")),
                                   ("1984-09-28 10:00", "秋分后", ("丙", "癸"))):
        a = analyze(chart("调候", datetime_str=stamp, gender="男"))
        assert (a["tiaohou"]["main"], a["tiaohou"]["assist"]) == expected
        assert phase in brief(a)
    four = {key: item["ganzhi"] for key, item in a["pillars"].items()}
    a = analyze(chart_from_pillars(four, gender="男", question="完整调候与流年"))
    assert "秋分前后未定" in brief(a) and not a["tiaohou"]
    assert len(a["dayun"]) == 8 and not a["conclusion"]["liunian"]
    assert all(d["start_age"] is d["end_age"] is None for d in a["dayun"])
    # 旧存档保留占位岁数与纪元。重放只能显示无日期的运序。
    a["dayun"][0].update(start_age=3.0, end_age=12.9)
    a["conclusion"]["liunian"] = [{"year": 2026, "ganzhi": "甲子"}] * 2
    a["tian_ke_di_chong"] = [{"kind": "dayun", "text": "大运辛未与日柱丁丑天克地冲"},
                            {"kind": "liunian", "text": "流年辛未与日柱丁丑天克地冲"}]
    assert "大运辛未" in narrate(a) and "流年辛未" not in narrate(a)
    a["conclusion"]["verdicts"].append({"code": "tian_ke_di_chong", "label": "天克地冲 2 处"})
    assert "天克地冲 1 处" in render_view(a, "summary")
    for view in ("summary", "time", "default", "full", "evidence"):
        text = render_view(a, view)
        assert not any(w in text for w in ("精确时刻", "天克地冲 2 处", "无缩限限制", "起运岁为近似"))
    for text in (render(a), narrate(a), render_view(a, "evidence"), render_view(a, "full")):
        assert not any(w in text for w in ("3.0–12.9", "3.0岁起", "2026甲子", "2026年甲子", "| 2026 |", "None岁", "流年辛未"))
    a["tian_ke_di_chong"] = {"天克": [a["tian_ke_di_chong"][1]], "地冲": []}
    for view in ("summary", "full", "evidence"):
        text = render_view(a, view)
        assert "天克地冲 2 处" not in text and "天克地冲：2 项" not in text
