# -*- coding: utf-8 -*-
"""古籍歌诀 → 引擎逐项对账（六爻科）：把《卜筮全书》《增删卜易》的歌诀变成机器可验的断言。

563 批立。本文件把四组古籍结构知识固化成回归测试：
  ① 「无某六亲」各卦歌诀（《卜筮全书》源L651-655，非逐字：类目标目）→ 引擎按纳甲实算的缺六亲卦集；
  ② 游魂／归魂八卦歌（源L667／源L672，非逐字：类目标目）→ 引擎八宫序里的游魂／归魂标记；
  ③ 六神起例歌诀（源L627，另见《增删卜易》六神章第十八，非逐字：类目标目）→ 引擎日干起六神表；
  ④ 缺六亲歌诀的**已知一处差异**（见下），如实钉住，不静默放过。

**为什么要固化成测试**：这些歌诀是"机械可验"的——歌诀列的卦集若与引擎算出的不一致，
要么是引擎错了，要么是底本讹字；无论哪种，都该立刻见红而不是等人翻书。
"""
from __future__ import annotations

import os

import sys
from pathlib import Path

_SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
if str(_SCRIPTS) not in sys.path:
    sys.path.insert(0, str(_SCRIPTS))

from chain_assembly import _collect_pattern_tags  # noqa: E402
from chart_tables import DAY_STEM_SPIRIT_START, SIX_SPIRITS  # noqa: E402
from engine_chart import determine_six_relations, get_palace_element, get_palace_info  # noqa: E402
from timing import (_empty_fill_first, _he_chong_days, _huahe_break_day, _is_real_tomb,
                    _promote_value_first)  # noqa: E402
from yishu_core.najia import najia_branch  # noqa: E402
from yishu_core.symbols import EIGHT_PALACES, HEXAGRAM_TRIGRAMS  # noqa: E402

# ── ① 《卜筮全书》源L651-655「无某六亲」歌诀（原书名单）
# 「孚」即中孚、「二过」即大过（底本字形），「儿」为讹字——见 KNOWN_DIFF 说明。
BOOK_NO_SIX_RELATION = {
    "父母": "泰 复 夬 需 旅 鼎 解 大畜 豫 贲",
    "兄弟": "观 剥 恒 升 井 大过",
    "妻财": "遁 履 姤 中孚 渐 谦 涣 屯 睽 既济 革 明夷 小过 咸 蒙 蹇",
    "子孙": "大过 否 蛊 颐 随 大畜 贲 观 中孚 井 遁 升 归妹 晋 损",
    "官鬼": "小畜 未济 家人 旅 讼 涣 益 颐",
}
# 563 批实测：歌诀「无子孙」十六卦里未列「小过」，而引擎按纳甲算得小过亦无子孙；
# 书末另有一讹字「儿」。此处如实记为**唯一一处差异**，不判引擎错、不改歌诀，只钉住。
KNOWN_DIFF_NO_SUNSUN = {"小过"}

# ── ② 《卜筮全书》源L667、源L672 游魂／归魂歌（非逐字：类目标目）
BOOK_YOUHUN = "明夷 颐 晋 需 讼 中孚 小过 大过"
BOOK_GUIHUN = "归妹 同人 师 随 蛊 渐 比 大有"

# ── ③ 六神起例：《增删卜易》源L711-717 六列六行（行＝上爻→初爻）×《卜筮全书》源L627 歌诀
#     书用异体「腾蛇」「元武」，本仓统一「螣蛇」「玄武」。
_BOOK_ROWS_UP_TO_LOW = [
    ["元武", "青龙", "朱雀", "勾陈", "滕蛇", "白虎"],
    ["白虎", "元武", "青龙", "朱雀", "勾陈", "滕蛇"],
    ["滕蛇", "白虎", "元武", "青龙", "朱雀", "勾陈"],
    ["勾陈", "滕蛇", "白虎", "元武", "青龙", "朱雀"],
    ["朱雀", "勾陈", "滕蛇", "白虎", "元武", "青龙"],
    ["青龙", "朱雀", "勾陈", "滕蛇", "白虎", "元武"],
]
_COL_GROUPS = ("甲乙", "丙丁", "戊", "己", "庚辛", "壬癸")
_ALIAS = {"腾蛇": "螣蛇", "滕蛇": "螣蛇", "元武": "玄武"}
# 《卜筮全书》源L627「甲乙起青龙，丙丁起朱雀，戊日起勾陈，己日起螣（1）蛇，庚辛起白虎，壬癸起玄武。」
# ——与《增删卜易》六神章**独立互证**（第二书证），亦与下表同。
# （底本「螣（1）蛇」中的「（1）」为原书脚注号，断言时按「螣蛇」取。）
_QIQSHU_SONG_STARTS = {"甲": "青龙", "乙": "青龙", "丙": "朱雀", "丁": "朱雀", "戊": "勾陈",
                       "己": "螣蛇", "庚": "白虎", "辛": "白虎", "壬": "玄武", "癸": "玄武"}
# 书证逐字（含脚注号）：《卜筮全书》源L627「甲乙起青龙，丙丁起朱雀，戊日起勾陈，己日起螣（1）蛇，庚辛起白虎，壬癸起玄武。」


def _norm(name: str) -> str:
    return _ALIAS.get(name, name)


def _engine_missing_six_relation() -> dict[str, set[str]]:
    out: dict[str, set[str]] = {r: set() for r in BOOK_NO_SIX_RELATION}
    for name in HEXAGRAM_TRIGRAMS:
        palace, _ = get_palace_info(name)
        element = get_palace_element(palace)
        rels = {determine_six_relations(najia_branch(name, pos), element) for pos in range(1, 7)}
        for rel in out:
            if rel not in rels:
                out[rel].add(name)
    return out


def test_missing_six_relation_sets_match_book_song() -> None:
    """歌诀列出的卦，引擎必须同样「无该六亲」；引擎多出的只允许已知差异。"""
    engine = _engine_missing_six_relation()
    for rel, song in BOOK_NO_SIX_RELATION.items():
        book = set(song.split())
        extra = engine[rel] - book - KNOWN_DIFF_NO_SUNSUN
        assert not extra, f"引擎多出无{rel}之卦（歌诀未列）：{sorted(extra)}"
        missing = book - engine[rel]
        assert not missing, f"歌诀称无{rel}而引擎实有：{sorted(missing)}"


def test_known_diff_is_exactly_one_hexagram() -> None:
    """已知差异必须**恰好**是「小过」一处——差异扩大或消失都要见红。"""
    engine = _engine_missing_six_relation()
    book = set(BOOK_NO_SIX_RELATION["子孙"].split())
    assert engine["子孙"] - book == KNOWN_DIFF_NO_SUNSUN


def test_youhun_guihun_match_book_song() -> None:
    engine_you, engine_gui = set(), set()
    for _palace, info in EIGHT_PALACES.items():
        for name, tag in info["order"]:
            if "游魂" in tag:
                engine_you.add(name)
            elif "归魂" in tag:
                engine_gui.add(name)
    assert engine_you == set(BOOK_YOUHUN.split()), f"游魂卦集与歌诀不合：{sorted(engine_you)}"
    assert engine_gui == set(BOOK_GUIHUN.split()), f"归魂卦集与歌诀不合：{sorted(engine_gui)}"


def test_six_spirit_start_matches_zengshan_table() -> None:
    for ci, group in enumerate(_COL_GROUPS):
        low_to_high = [_norm(_BOOK_ROWS_UP_TO_LOW[r][ci]) for r in range(5, -1, -1)]
        for stem in group:
            start = DAY_STEM_SPIRIT_START[stem]
            rolled = [SIX_SPIRITS[(start + i) % len(SIX_SPIRITS)] for i in range(6)]
            assert rolled == low_to_high, f"{stem}日六神与《增删卜易》源L711-717 不合"


def test_six_spirit_start_matches_bushi_quanshu_song() -> None:
    """《卜筮全书》起六神歌（第二书证，逐字见本文件上方）逐干核对初爻所临之神。"""
    for stem, spirit in _QIQSHU_SONG_STARTS.items():
        start = DAY_STEM_SPIRIT_START[stem]
        assert SIX_SPIRITS[start] == _norm(spirit), (
            f"{stem}日初爻六神与《卜筮全书》起六神歌（源L627，非逐字：错误信息不引底本）不合：{SIX_SPIRITS[start]} ≠ {spirit}"
        )


def test_jue_map_is_derived_from_twelve_growth() -> None:
    """577 批：化绝表必须与内核十二长生同源，禁止手抄第二份。

    旧表把「土」写作亥——火土同宫派（命科）的绝地，与本科 core「土从水、
    长生申、临官亥、绝巳」自相矛盾。书证《卜筮正宗》源L3200「辰土发动…
    化亥水乃是临官」＋同句「辰土死于卯日」，与 core 表逐位相符。
    """
    from chain_tables import JUE_MAP
    from yishu_core.symbols import TWELVE_GROWTH_TABLES

    assert set(JUE_MAP) == set(TWELVE_GROWTH_TABLES), "化绝表五行集合与内核不一致"
    for elem, table in TWELVE_GROWTH_TABLES.items():
        assert JUE_MAP[elem] == table[9], f"{elem}绝地应为内核表第 9 位 {table[9]}，实为 {JUE_MAP[elem]}"
    # 逐字书证锁定：土在亥为临官、绝在巳
    assert JUE_MAP["土"] == "巳"


def test_use_god_candidates_carry_at_day_flag() -> None:
    """577 批：`is_at_day` 必须由 step2 写入（旧实现只写 is_at_month，日辰一格恒失效）。

    断言的是**结构不变量**：每个候选都带该键，且取值严格等于「支 == 日支」。
    """
    from engine import build_hexagram_result
    from engine.pipeline.step2 import step2_identify_use_god

    r = build_hexagram_result([7, 7, 7, 7, 7, 7], "占父病", "manual", 2024, 3, 5, 10)
    s2 = step2_identify_use_god(r)
    day_branch = r["divination_time"]["day_stem_branch"][1:]
    cands = s2["use_god_positions"]
    assert cands, "静卦乾为天应能定位父母用神"
    for p in cands:
        assert "is_at_day" in p, "用神候选缺少 is_at_day 标记（日辰优先级将再次失效）"
        assert p["is_at_day"] == (p["earthly_branch"] == day_branch)


def test_use_god_shishou_uses_guij() -> None:
    """579 批：占尸首以官鬼为用（《卜筮正宗》源L2870「凡占尸首以鬼爻为用神」）。

    负例自证：同一「弟」字，问病仍取兄弟；只有题面明写尸首才改取官鬼。
    """
    from engine import build_hexagram_result
    from engine.pipeline.step2 import step2_identify_use_god

    r = build_hexagram_result([7, 7, 7, 7, 7, 7], "一人占弟死太湖尸首可见否", "manual", 2024, 3, 5, 10)
    assert step2_identify_use_god(r)["use_god_category"] == "官鬼", "占尸首未取官鬼"
    r2 = build_hexagram_result([7, 7, 7, 7, 7, 7], "占弟病", "manual", 2024, 3, 5, 10)
    assert step2_identify_use_god(r2)["use_god_category"] == "兄弟", "问弟病不该取官鬼"


def test_use_god_sao_uses_qicai() -> None:
    """579 批：嫂／弟媳／弟妇皆「兄弟之妻」，以财爻为用。

    书证《卜筮正宗》源L1016「占兄弟之妻、妻之姊妹，以财爻为用」。
    负例：単「兄弟」问病仍取兄弟，不被这条抢走。
    """
    from engine import build_hexagram_result
    from engine.pipeline.step2 import step2_identify_use_god

    r = build_hexagram_result([7, 7, 7, 7, 7, 7], "嫂复病吉凶何如", "manual", 2024, 3, 5, 10)
    assert step2_identify_use_god(r)["use_god_category"] == "妻财", "嫂病未取妻财"
    r2 = build_hexagram_result([7, 7, 7, 7, 7, 7], "占兄弟病", "manual", 2024, 3, 5, 10)
    assert step2_identify_use_god(r2)["use_god_category"] == "兄弟", "兄弟病被嫂条抢走"


def test_spirit_void_nullifies_adjustment() -> None:
    """579 批：六神空亡则六神之力不作。

    书证《卜筮全书》源L3408「青龙空亡家虚喜」、源L3410「白虎空亡病可痊」。
    同一卦：用神不空 → 青龙给正分；用神旬空 → 归零且文案换成空亡句。
    负例即「is_empty=False 仍归零」，实现若恒归零会在此断言处判红。
    """
    from engine.pipeline.step5 import compute_spirit_adjustment

    hex_info = {"yao_lines": [{"position": 2, "six_spirit": "青龙"}]}
    base = {"use_god_position": 2}

    off = compute_spirit_adjustment({**base, "is_empty": False}, hex_info, "甲子")
    assert off[0] > 0, "用神不空时青龙应给正分"
    assert not any("空亡" in x for x in off[1])

    on = compute_spirit_adjustment({**base, "is_empty": True}, hex_info, "甲子")
    assert on[0] == 0.0, "用神旬空时六神之力应归零"
    assert any("空亡" in x for x in on[1]), "归零必须换空亡文案"


def test_world_self_ke_detected() -> None:
    """579 批：世爻动化回头克＝自伤（《黄金策·千金赋》），用神即世时不重复计。"""
    from engine.pipeline.step5 import compute_world_self_ke_adjustment

    s1 = {"world_position": 4}
    s3 = {"use_god_position": 2}
    s4 = {"details": [{"position": 4, "change_type": "回头克"}]}
    adj, note = compute_world_self_ke_adjustment(s1, s3, s4)
    assert adj < 0 and "自伤" in note, "世爻回头克未识别为自伤"

    # 负例①：用神即世——已按用神回头克计 −2.0，不可重复扣
    assert compute_world_self_ke_adjustment(s1, {"use_god_position": 4}, s4)[0] == 0.0
    # 负例②：非世爻的回头克不算自伤
    s4b = {"details": [{"position": 6, "change_type": "回头克"}]}
    assert compute_world_self_ke_adjustment(s1, s3, s4b)[0] == 0.0


def test_spirit_song_qinglong_jin_voids_good() -> None:
    """580 批：六神歌断「惟忌临金与落空」（《卜筮全书》源L3454）。

    青龙临金爻而发动 → 青龙之吉被金夺（归零）。
    负例①临木不当忌（仍给正分）；负例②静爻不取（歌只论发动）。
    """
    from engine.pipeline.step5 import compute_spirit_adjustment

    def line(branch, moving=True, spirit="青龙"):
        return {"yao_lines": [{"position": 2, "six_spirit": spirit,
                               "earthly_branch": branch, "is_moving": moving}]}

    s3 = {"use_god_position": 2, "is_empty": False}
    jin = compute_spirit_adjustment(s3, line("申"), "甲子")
    assert jin[0] == 0.0, "青龙临金应夺其吉"
    assert any("临金" in x for x in jin[1])

    mu = compute_spirit_adjustment(s3, line("寅"), "甲子")
    assert mu[0] > 0, "青龙临木不应被夺"

    static = compute_spirit_adjustment(s3, line("申", moving=False), "甲子")
    assert static[0] > 0, "静爻不在歌断范围内"


def test_spirit_void_song_class_turns_favorable() -> None:
    """580 批：空亡诀分事类（《卜筮全书》源L3408「朱雀空亡讼得理」）。

    朱雀持空 + 讼事 → 取吉（+0.3）；负例：同为空亡但占求财 → 仍归零。
    """
    from engine.pipeline.step5 import compute_spirit_adjustment

    hex_info = {"yao_lines": [{"position": 2, "six_spirit": "朱雀",
                               "earthly_branch": "寅", "is_moving": False}]}
    s3 = {"use_god_position": 2, "is_empty": True, "is_an_dong": False}

    song = compute_spirit_adjustment(s3, hex_info, "甲子", question_class="官非词讼")
    assert song[0] > 0, "朱雀空亡而占讼应作「讼得理」"
    assert any("讼得理" in x for x in song[1])

    cai = compute_spirit_adjustment(s3, hex_info, "甲子", question_class="求财")
    assert cai[0] == 0.0, "非讼事不得套用「讼得理」"


def test_false_tomb_by_void_break_and_day_chong() -> None:
    """580 批：伪墓（《易冒》随墓章 源L526「戌空自伪，戌破非真」「辰日冲而成伪」）。

    负例：墓支既空、又不逢月破日冲 → 墓成，不得判伪。
    """
    from engine.pipeline.step5 import is_false_tomb

    assert is_false_tomb("戌", ["戌"], "未", "辰"), "戌空应自伪"
    assert is_false_tomb("戌", [], "辰", "子"), "戌逢辰月应非真"
    assert is_false_tomb("戌", [], "未", "辰"), "日辰冲墓应成伪"
    assert not is_false_tomb("戌", [], "未", "子"), "无空无破无冲，墓仍成立"
    assert not is_false_tomb("", [], "未", "子"), "无墓支时不得判伪"


def test_use_god_world_beats_idle_response() -> None:
    """581 批：世、应两爻皆是用神时，「持世」优先于「闲应」。

    书证《卜筮正宗》第十七问（源L3560）「舍其闲爻而用持世，舍其无权而用月日」：
    应爻只有在自带病/权标记（旬空／月破／临月建）时才压过持世，否则属闲爻。
    取乾为天（世六爻戌、应三爻辰，两爻皆父母）三种盘面：
      ① 丑月亥日：两爻皆无标记 → 取**世**戌；
      ② 辰月午日：应辰临月建 → 取**应**辰；
      ③ 巳月申日：应辰旬空 → 取**应**辰（「舍其不空而用旬空」）。
    """
    from engine import build_hexagram_result
    from engine.pipeline.step2 import step2_identify_use_god

    def sel(y: int, m: int, d: int) -> str:
        r = build_hexagram_result([7, 7, 7, 7, 7, 7], "占父病", "manual", 2024, m, d, 10)
        s2 = step2_identify_use_god(r)
        cands = [p for p in s2["use_god_positions"] if p["position"] in (3, 6)]
        assert len(cands) == 2, f"{y}-{m}-{d} 盘面应有两现父母（辰／戌）"
        return s2["selected_use_god"]["earthly_branch"]

    assert sel(2024, 1, 12) == "戌", "两爻皆无病无权的闲应，不该压过持世"
    assert sel(2024, 4, 12) == "辰", "应爻临月建时须取应（舍其无权而用月日）"
    assert sel(2024, 6, 1) == "辰", "应爻旬空时须取应（舍其不空而用旬空）"


def test_two_present_audit_marks_date_conflict_undecidable() -> None:
    """582 批：底本自相抵的两现例不得计入一致数分母。

    BZ0862 底本排盘表记「空亡 午未」（丁亥日属甲申旬，辰不空），断语却以「应爻旬空」
    立论、并称「甲辰日……实空之日」，底本括注自疑「应是己亥日？」——排盘与断语相抵。
    处理是照录不改日期（§三.4 禁回填），由 `provenance.date_conflict` 标为不可判。
    本测试钉住三点：① 该例带 `date_conflict`；② 它落在「不可判」而**不**落在
    一致/不一致两表；③ 两条真缺口（书取之支不在候选集内）仍留在「不一致」表里，
    不被不可判口径顺手吞掉。
    """
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from dev_tools import use_god_two_present_audit as audit_mod

    rows, missed, undecidable = audit_mod.audit_all()
    assert isinstance(rows, list) and isinstance(missed, list) and isinstance(undecidable, list)

    und = {r["id"] for r in undecidable}
    assert "BZ0862" in und, "BZ0862 的底本相抵未标为不可判"
    assert "BZ0862" not in {r["id"] for r in rows}, "相抵例不得计入一致数分母"
    assert "BZ0862" not in {r["id"] for r in missed}, "相抵例不得计入不一致"

    for cid in ("WS014", "WS019"):
        hit = [r for r in missed if r["id"] == cid]
        assert hit, f"{cid} 应留在不一致表（书取之支不在候选集内）"
        assert hit[0]["why"].startswith("书支不在候选里"), f"{cid} 归因应为取用类别而非排序"


def test_he_then_chong_resolves_near_illness_he() -> None:
    """582 批：近病「逢合」之后必须再判一次「冲」——合处逢冲则解，不作病气难退论。

    书证《卜筮正宗》源L3175 逐字「酉金兄弟为用神，日辰合之，近病不宜逄合，幸明日交卯月，
    即可即愈．果验，此亦合逄冲也」；同书源L3308「凡六合卦有日辰相冲．变爻相冲，谓之合处逄冲」。
    取乾为天（五爻兄弟申）两盘对照：
      ① 乙巳日·子月 → 日辰巳合申，次月建丑不冲申 ⇒ 仍按「近病逢合为凶」；
      ② 辛巳日·丑月 → 日辰巳合申，次月建寅冲申     ⇒ 「合处逢冲·近病将愈」。
    """
    from engine import build_hexagram_result
    from engine.pipeline.step2 import step2_identify_use_god
    from engine.pipeline.step4 import _detect_classical_illness_pattern

    def pat(y: int, m: int, d: int) -> tuple[str, float]:
        r = build_hexagram_result([7, 7, 7, 7, 7, 7], "兄近病吉凶", "manual", y, m, d, 10)
        s2 = step2_identify_use_god(r)
        assert s2.get("use_god_category") == "兄弟", "乾为天占兄病应用兄弟申"
        res = _detect_classical_illness_pattern("兄近病吉凶", s2, {}, {}, hex_result=r)
        return res.get("pattern") or "", float(res.get("score_adjustment") or 0)

    p1, a1 = pat(2024, 12, 7)      # 子月乙巳日：合而无冲
    assert p1 == "近病逢合为凶", f"无冲对照盘应仍判逢合为凶，实得 {p1}"
    assert a1 < 0, "逢合为凶不应给出正向加分"

    p2, a2 = pat(2025, 1, 12)      # 丑月辛巳日：次月建寅冲申
    assert p2 == "合处逢冲·近病将愈", f"合处逢冲应解，实得 {p2}"
    assert a2 > 0, "合逢冲而解应为正向"


def test_is_real_tomb_three_mu():
    """「三墓」判据（587 批）：日墓／动墓／化墓算真墓，**月建不算**。

    书据《增删卜易》源L952 逐字「三墓即用爻入日墓、入动墓、动而化墓，非古法之世墓、
    身墓、命墓」——三墓只此三格，月建不在其列。
    另据《增删卜易》源L1330「此三墓者，自占看世爻，旺相者非真」——旺者不作真墓论
    （本批三档 A/B 已实测：用它做应期门控反成净负，故只作判伪口径，不入应期）。
    """
    moving = [{"earthly_branch": "辰", "is_moving": True},
              {"earthly_branch": "亥", "is_moving": False}]
    # 用神亥，水墓在辰：辰为日建＝日墓
    assert _is_real_tomb("辰", "辰", moving, []) is True
    # 辰只作月建、不动不化 ⇒ 非真墓（旧实现把它算成墓，是 BZ0361 排错首条的原因）
    assert _is_real_tomb("辰", "申", [], []) is False
    # 动墓：辰爻发动
    assert _is_real_tomb("辰", "申", moving, []) is True
    # 化墓：动爻化出辰
    assert _is_real_tomb("辰", "申", [], [("亥", "辰")]) is True
    # 空墓支不判（无墓支）
    assert _is_real_tomb("", "辰", moving, []) is False


def test_promote_value_first_only_when_static_strong_unburied():
    """静旺且非真墓时把「用神值日」提首位；动者／空者／破者／真墓者一律不动（587 批）。"""
    ladder = [("戌日", "用神入墓，冲墓之日"), ("亥日", "用神值日"), ("巳日", "用神安静，逢冲之日")]
    moved = _promote_value_first(ladder, False, False, False, False, "旺")
    assert moved[0][1] == "用神值日" and moved[1][1] == "用神入墓，冲墓之日", \
        f"静旺非真墓应把值提首位，实得 {moved}"
    # 真入墓（日墓／动墓／化墓）⇒ 冲墓仍为先
    assert _promote_value_first(ladder, False, False, False, True, "旺") == ladder
    # 用神发动 ⇒ 书另立「动而逢合逢值」，不改
    assert _promote_value_first(ladder, True, False, False, False, "旺") == ladder
    # 空／月破 ⇒ 由填实、冲空专条接手
    assert _promote_value_first(ladder, False, True, False, False, "旺") == ladder
    assert _promote_value_first(ladder, False, False, True, False, "旺") == ladder
    # 衰者 ⇒ 书「衰绝者遇生遇旺」，生扶为先
    assert _promote_value_first(ladder, False, False, False, False, "衰") == ladder


def test_he_chong_days_gives_two_branches_when_static():
    """用神被合的两支冲日（587 批，《增删卜易》源L962 逐字「主象临子，与丑作合，后逢午未日应之」）。"""
    days = _he_chong_days("子", "丑", False)      # 子水静，与丑合
    toks = [t for t, _ in days]
    assert toks == ["未", "午"], f"应先给冲合神(未)、再给冲用神(午)，实得 {toks}"
    # 用神发动：书另立「动而逢合逢值」（《增删卜易》源L958），只报冲合神一支
    days_mv = _he_chong_days("子", "丑", True)
    assert [t for t, _ in days_mv] == ["未"], f"动用神不应补冲用神，实得 {days_mv}"
    # 无合则不产条目
    assert _he_chong_days("子", "", False) == []


def test_empty_fill_first_only_when_buried_in_day():
    """旬空＋回头生：只有「墓于日辰」才让出空填实先行（588 批）。

    书据《增删卜易》源L643「待至出空之日则不空也」、源L1060「出空之日则出矣」；
    BZ0812 断语「子水旬空……墓库于日……交甲子日用神出空」。
    """
    assert _empty_fill_first(True, True, "辰", "辰") is True
    # 不墓于日：书例 ZS005 答巳日（＝生我之日），不提前填实
    assert _empty_fill_first(True, True, "辰", "申") is False
    # 不空 / 无回头生，都不属于本格
    assert _empty_fill_first(False, True, "辰", "辰") is False
    assert _empty_fill_first(True, False, "辰", "辰") is False


def test_huahe_break_day_chong_open():
    """动而化合：应「冲开合神」之日（589 批）。

    书据《增删卜易》源L962「如主事爻与月作合，或动而化合，吉凶必待冲开之月日应之」；
    BZ1012 书句「丑土化子水合，合要冲开之年月也」，YI031 书句「待丁未日冲破丑合」。
    """
    # 子化丑（六合，丑土克子水）：冲丑＝未
    assert _huahe_break_day(True, "子", "丑", []) == "未"
    # 化出支回头生用神者不补（ZS011／ZS028 书以化出之支为应）
    assert _huahe_break_day(True, "未", "午", ["午"]) == ""
    # 化出支与本爻不成六合、用神安静，都不属本格
    assert _huahe_break_day(True, "子", "寅", []) == ""
    assert _huahe_break_day(False, "子", "丑", []) == ""


def test_chukong_tag_on_moving_empty_and_changed_empty():
    """「出空」标签只落在两条结构事实上：动而旬空、动而化空（590 批）。

    书据《增删卜易》源L643「待至出空之日则不空也」。
    《增删卜易》源L1230「果卒于甲戌日，乃戌土出空之日也」（未动化戌空）。
    《增删卜易》源L1214「果于甲戌出空即愈，此乃父爻休囚而化空也」。
    《卜筮正宗》源L3086「子孙出空填破之月也」。
    """
    ctx = {"empty_branches": ["戌", "亥"], "original_hexagram": {"yao_lines": [
        {"earthly_branch": "未", "is_moving": True, "changed_branch": "戌", "six_relation": "父母"},
        {"earthly_branch": "子", "is_moving": False, "six_relation": "子孙"},
        {"earthly_branch": "辰", "is_moving": True, "six_relation": "兄弟"},
    ]}}
    tags = " ".join(_collect_pattern_tags(ctx, {}, {}, {}))
    assert "出空" in tags and "化空" in tags          # 未动化戌空 → 出空／化空
    # 静而空的爻不标出空（空支十日常见，泛标即口头禅）
    ctx2 = {"empty_branches": ["戌", "亥"], "original_hexagram": {"yao_lines": [
        {"earthly_branch": "亥", "is_moving": False, "six_relation": "子孙"}]}}
    tags2 = " ".join(_collect_pattern_tags(ctx2, {}, {}, {}))
    assert "出空" not in tags2


def test_yuejian_he_world():
    """世爻与月建六合 → 「月建合世／六合」（591 批）。

    书据《增删卜易》源L2240「世爻虽空，月建合之，亥日生之」；YI022 书句《易隐》源L1929
    「所嫌旁爻申金持世，与月建六合来克官」。旧实现只有「日辰合世」，月合这一格不标。
    """
    def tags_for(world_br, month):
        ctx = {"divination_time": {"month_stem_branch": "己" + month}, "empty_branches": [],
               "original_hexagram": {"yao_lines": [
                   {"earthly_branch": world_br, "is_world": True, "six_relation": "子孙"}]}}
        return " ".join(_collect_pattern_tags(ctx, {}, {}, {}))

    assert "月建合世" in tags_for("申", "巳")      # 巳申六合（YI022 格）
    assert "月建合世" not in tags_for("申", "寅")   # 寅申相冲，不是合
    # 关档后不标（`YI_YUEHE=0`）
    os.environ["YI_YUEHE"] = "0"
    try:
        assert "月建合世" not in tags_for("申", "巳")
    finally:
        os.environ.pop("YI_YUEHE", None)


def test_jue_chu_feng_sheng_structural_tag():
    """绝处逢生的结构判据：化绝＋日/动爻生（592 批）。

    书据《增删卜易》源L1706「大凡世与用神或绝于日或化绝，若得日月动爻生者，谓之绝处逢生」；
    YI036 书句《易隐》源L2241「只因化绝在巳……次日戊申，财爻绝处逢生」——用神亥水化巳（水绝于巳），
    丁酉日酉金生亥水，两条同时成立。
    """
    def tags_for(use_el, day_br, chg, role="用神"):
        ctx = {"divination_time": {"month_stem_branch": "丁卯", "day_stem_branch": "丁" + day_br},
               "empty_branches": [], "original_hexagram": {"yao_lines": []}}
        st3 = {"use_god_element": use_el}
        st4 = {"details": [{"line_role": role, "changed_branch": chg}]}
        return " ".join(_collect_pattern_tags(ctx, st3, st4, {}))

    assert "绝处逢生" in tags_for("水", "酉", "巳")     # 亥水化巳绝＋酉金生水（YI036 格）
    assert "绝处逢生" not in tags_for("水", "卯", "巳")  # 卯木不生水（只有化绝，不足两条）
    assert "绝处逢生" not in tags_for("水", "酉", "丑")  # 无化绝
    # 关档（`YI_JUE_SHENG=0`）
    os.environ["YI_JUE_SHENG"] = "0"
    try:
        assert "绝处逢生" not in tags_for("水", "酉", "巳")
    finally:
        os.environ.pop("YI_JUE_SHENG", None)


def test_gua_fanyin_by_trigram_clash():
    """卦之反吟按**经卦相冲**判，与「爻之反吟」分开（593 批）。

    《卜筮正宗》源L1070 逐字「有卦之反吟，有爻之反吟，卦有反吟，卦变相冲也」——卦反吟＝经卦相冲。
    《卜筮正宗》源L1073 逐字「山地剥卦变谦，地山谦卦变剥，此艮坤二卦相冲反吟卦也」；另三对乾巽、
    坎离、震兑见同章源L1071、源L1072、源L1074（综合数条书义、非逐字）。
    """
    def tags_for(o, n):
        ctx = {"original_hexagram": {"name": o}, "changed_hexagram": {"name": n},
               "empty_branches": [], "original_hexagram_lines": []}
        ctx["original_hexagram"]["yao_lines"] = []
        ctx["changed_hexagram"]["yao_lines"] = []
        return " ".join(_collect_pattern_tags(ctx, {}, {}, {}))

    # 剥（上艮下坤）变坤：外卦艮→坤，正是书里的艮坤反吟
    t = tags_for("剥", "坤")
    assert "卦反吟" in t and "外卦反吟" in t
    # 谦（上坤下艮）变剥（上艮下坤）：内外卦皆冲 → 全卦级
    assert "卦反吟" in tags_for("谦", "剥")
    # 剥变观（上巽下坤）：外卦艮→巽，不是四对之一，不标卦反吟
    assert "卦反吟" not in tags_for("剥", "观")


def test_chou_shen_heavy_when_yuan_unhelped():
    """仇神发动：原神无救护才按书加重（598 批）。

    《卜筮正宗》源L1024 逐字「如卦中仇神发动，则原神被伤，用神无根，忌神倍力，其祸可胜道耶」——
    仇神动的危害在于「原神被伤」；原神自己动则有救护，不该按同一档记。
    """
    _ENG = Path(__file__).resolve().parents[1] / "engine" / "pipeline"
    if str(_ENG) not in sys.path:
        sys.path.insert(0, str(_ENG))
    from step4 import _analyze_effect_on_use_god as eff

    ct = {"type": "其他", "detail": ""}
    common = dict(orig_branch="申", chg_branch="亥", orig_element="金", chg_element="水",
                  use_god_element="土", change_type=ct, line_role="仇神", month_branch="丑")
    r_helped = eff(yuan_moving=True, chou_heavy=True, **common)
    r_hurt = eff(yuan_moving=False, chou_heavy=True, **common)
    r_off = eff(yuan_moving=False, chou_heavy=False, **common)
    assert r_hurt["score"] == -1.0, r_hurt
    assert r_helped["score"] == -0.2, r_helped
    assert r_off["score"] == -0.2, r_off


def test_ji_shen_hua_jue_has_no_claw():
    """忌神动化绝＝无力之忌神（599 批）。

    《增删卜易》源L553 逐字「忌神虽动，不能克用神者有七…忌神动化绝化破、化克、化散六也」，
    同句结论「此忌神者乃无力之忌神也，诸占化凶为吉」。
    """
    _ENG = Path(__file__).resolve().parents[1] / "engine" / "pipeline"
    if str(_ENG) not in sys.path:
        sys.path.insert(0, str(_ENG))
    from step4 import _analyze_effect_on_use_god as eff

    common = dict(orig_branch="子", chg_branch="巳", orig_element="水", chg_element="火",
                  use_god_element="土", line_role="忌神", month_branch="卯",
                  yuan_moving=False)   # 605 批起「原神同动」会改默认档，此处显式限死原神独静
    jue = eff(change_type={"type": "化绝", "detail": ""}, **common)
    other = eff(change_type={"type": "其他", "detail": ""}, **common)
    assert jue["score"] == 1.0, jue
    assert other["score"] == -0.3, other


def test_yuan_shen_hua_jue_split_by_day_help():
    """原神动化绝：休囚无扶才「无用之元神」（600 批）。

    《增删卜易》源L551 逐字「元神休囚动而化绝、化克、化破、化散六也。以上元神无力生用神，
    无用之元神也」；同篇源L541 逐字「元神能生用神者有五：元神旺相或临日月或日月动爻生扶者一也」
    ——故日辰生扶者虽化绝仍作有力。
    """
    _ENG = Path(__file__).resolve().parents[1] / "engine" / "pipeline"
    if str(_ENG) not in sys.path:
        sys.path.insert(0, str(_ENG))
    from step4 import _analyze_effect_on_use_god as eff

    common = dict(orig_branch="子", chg_branch="巳", orig_element="水", chg_element="火",
                  use_god_element="木", change_type={"type": "化绝", "detail": ""},
                  line_role="原神", month_branch="卯")
    helped = eff(day_branch="申", **common)     # 申金生水 → 有气
    bare = eff(day_branch="午", **common)       # 午火不助水 → 休囚无扶
    assert helped["score"] == 1.0, helped
    assert bare["score"] == -1.0, bare


def test_chou_shen_hua_jin_heavier():
    """仇神化进＝背书义（601 批）。

    《易冒》源L296 逐字「（用神元神欲其进，忌神仇神欲其退。）」——仇神欲退，化进即违其宜。
    """
    _ENG = Path(__file__).resolve().parents[1] / "engine" / "pipeline"
    if str(_ENG) not in sys.path:
        sys.path.insert(0, str(_ENG))
    from step4 import _analyze_effect_on_use_god as eff

    common = dict(orig_branch="丑", chg_branch="辰", orig_element="土", chg_element="土",
                  use_god_element="水", line_role="仇神", month_branch="申")
    jin = eff(change_type={"type": "化进神", "detail": ""}, **common)
    tui = eff(change_type={"type": "化退神", "detail": ""}, **common)
    assert jin["score"] == -0.6, jin
    assert tui["score"] == 0.3, tui


def test_yong_shen_hua_jue_split_by_help():
    """用神动化绝：日月有扶不作「气断」（603 批）。

    口径与 600 批原神化绝同源：《增删卜易》源L551「元神休囚动而化绝…」把无力限定在休囚，
    源L541「元神旺相或临日月或日月动爻生扶者一也」即有力。
    """
    _ENG = Path(__file__).resolve().parents[1] / "engine" / "pipeline"
    if str(_ENG) not in sys.path:
        sys.path.insert(0, str(_ENG))
    from step4 import _analyze_effect_on_use_god as eff

    common = dict(orig_branch="亥", chg_branch="巳", orig_element="水", chg_element="火",
                  use_god_element="水", change_type={"type": "化绝", "detail": ""},
                  line_role="用神", month_branch="子")
    helped = eff(day_branch="丑", **common)   # 子月水旺 → 气未断
    common2 = dict(common)
    common2["month_branch"] = "卯"
    bare = eff(day_branch="午", **common2)
    assert helped["score"] == -0.5, helped
    assert bare["score"] == -1.5, bare


def test_ji_shen_tong_dong_yuan_shen():
    """忌神与原神同动＝无力之忌神（605 批）。

    《增删卜易》源L553 逐字「忌神虽动，不能克用神者有七…忌神与元神同动七也。此忌神者乃无力之忌神也，
    诸占化凶为吉」；同篇源L541 逐字「元神能生用神者有五…元神与忌神同动四也」。
    """
    _ENG = Path(__file__).resolve().parents[1] / "engine" / "pipeline"
    if str(_ENG) not in sys.path:
        sys.path.insert(0, str(_ENG))
    from step4 import _analyze_effect_on_use_god as eff

    common = dict(orig_branch="亥", chg_branch="午", orig_element="水", chg_element="火",
                  use_god_element="土", change_type={"type": "其他", "detail": ""},
                  line_role="忌神", month_branch="辰")
    together = eff(yuan_moving=True, **common)
    alone = eff(yuan_moving=False, **common)
    assert together["score"] == 0.3, together
    assert alone["score"] == -0.3, alone


def test_ji_shen_tong_dong_chou_shen():
    """忌神与仇神同动＝如斧戟之忌神（607 批）。

    《增删卜易》源L552 逐字「忌神动而克害用神者有五…忌神与仇神同动五也。以上之忌神者如斧戟之忌神，
    诸占大凶」。
    """
    _ENG = Path(__file__).resolve().parents[1] / "engine" / "pipeline"
    if str(_ENG) not in sys.path:
        sys.path.insert(0, str(_ENG))
    from step4 import _analyze_effect_on_use_god as eff

    common = dict(orig_branch="巳", chg_branch="未", orig_element="火", chg_element="土",
                  use_god_element="水", change_type={"type": "其他", "detail": ""},
                  line_role="忌神", month_branch="午", yuan_moving=False)
    with_chou = eff(chou_moving=True, **common)
    alone = eff(chou_moving=False, **common)
    assert with_chou["score"] == -0.8, with_chou
    assert alone["score"] == -0.3, alone


def test_month_break_reuses_strength_in_judgment():
    from analyze import analyze
    from chart import chart
    from judge import facts

    for day, lines in (("09-14", "787777"), ("09-14", "877787"), ("08-24", "878887")):
        a = analyze(chart("manual", "我能通过考试吗", yao=",".join(lines), datetime_str=f"2026-{day} 12:00"))
        assert not facts(a)["静破无助"]
        assert "无发动自救" not in a["conclusion"]["judgment"]["why"]
        if day == "09-14":
            assert "month_break" not in a["bing_yao"]["illness_codes"]
            assert "heal_break" not in a["bing_yao"]["medicine_codes"]
            assert not facts(a)["用神月破"]
        else:
            assert facts(a)["原神有力"]
    bound = analyze(chart("manual", "回款能到账吗", yao="7,9,8,8,7,8", datetime_str="2026-11-08 12:00"))
    assert not facts(bound)["原神有力"] and facts(bound)["动变净效"] == -0.3
    assert bound["thinking_chain"]["step5_synthesis"]["change_net_effect"] == -0.3


def test_pending_advance_and_travel_intent():
    from analyze import analyze
    from chart import chart

    for month, reason in (("08", "本爻寅月破"), ("09", "变爻卯月破")):
        a = analyze(chart("manual", "出行能成吗", yao="7,6,8,8,7,8", datetime_str=f"2026-{month}-15 12:00"))
        chain = a["thinking_chain"]
        line = chain["step4_change_analysis"]["details"][0]
        assert line["advance_state"] == "await_fill" and line["effect_score"] == 0
        assert reason in a["advanced_analysis"]["advance_retreat"]["summary"]
        assert "化进神" not in chain["pattern_tags"]
        assert all(x["pattern"] != "进神" for x in chain["step5_synthesis"]["classical_quotes"])
    a = analyze(chart("manual", "占伯何日回", yao="7,6,7,7,9,8", datetime_str="2024-02-05 10:30"))
    chain = a["thinking_chain"]
    assert "travel_huatui_guizhi" in chain["step5_synthesis"]["pattern_flags"]
    assert chain["step4_change_analysis"]["details"][-1]["retreat_state"] == "await_fill"
    for date, reason in (("2024-08-19", "变爻临日"), ("2026-10-03", "变爻得日合补")):
        a = analyze(chart("manual", "出行能成吗", yao="7,6,8,8,7,8", datetime_str=date + " 12:00"))
        line = a["thinking_chain"]["step4_change_analysis"]["details"][0]
        assert reason in line["effect_on_usegod"] and line["effect_score"] == 0
    for date, lines, question, state in (("01-06", "768878", "出行能成吗", "await_strength"),
                                         ("06-29", "777768", "回款何时到账？", "await_fill")):
        a = analyze(chart("manual", question, yao=",".join(lines), datetime_str=f"2026-{date} 12:00"))
        chain = a["thinking_chain"]
        line = chain["step4_change_analysis"]["details"][0]
        assert line["advance_state"] == state and line["effect_score"] == 0
        assert "化进神" not in chain["pattern_tags"]
        assert a["advanced_analysis"]["advance_retreat"]["details"][0]["advance_score"] == 0


def _run_all() -> int:
    """自跑入口（582 批挂进 `dev_tools/check.py` 前的必要件）。

    本仓无 pytest，各科测试靠脚本自带 `__main__` 打汇总行；本文件此前只有函数，
    580／581／582 三批新增的断言**没有任何门在跑**——等于写在文档里的保险单从不兑现。
    汇总行沿用 `dev_tools/check.py` 的 `Passed: n/n` 正则，逐例报名字与失败原因。
    """
    names = [n for n in dir(sys.modules[__name__]) if n.startswith("test_")]
    passed, fails = 0, []
    for n in names:
        try:
            globals()[n]()
            passed += 1
        except Exception as e:  # noqa: BLE001 —— 用例内断言失败即记名，不中断其余用例
            fails.append(f"{n}: {type(e).__name__}: {e}")
    for f in fails:
        print(f"  × {f}")
    print(f"Passed: {passed}/{len(names)}")
    return 0 if not fails else 1


def test_huatui_chong_branch():
    """用神化退神，「冲变出之支」按《增删卜易》源L969 补一支（613 批）。

    《增删卜易》源L969 逐字「化退神、忌值忌冲：如酉化申，乃为退神，为凶为吉，有应申月日者，
    有应寅日月者」。
    """
    _SCR = Path(__file__).resolve().parents[1] / "scripts"
    if str(_SCR) not in sys.path:
        sys.path.insert(0, str(_SCR))
    from timing import huatui_chong_branch as f

    assert f("酉", "申") == "寅", f("酉", "申")
    assert f("午", "巳") == "亥", f("午", "巳")
    # 非退神不动：化进（申化酉）、无关支（酉化亥）都返回空
    assert f("申", "酉") == "", f("申", "酉")
    assert f("酉", "亥") == "", f("酉", "亥")

if __name__ == "__main__":
    try:
        sys.stdout.reconfigure(encoding="utf-8")  # AGENTS §四.9：中文 CLI 的 UTF-8 守卫
    except Exception:  # noqa: BLE001
        pass
    raise SystemExit(_run_all())


