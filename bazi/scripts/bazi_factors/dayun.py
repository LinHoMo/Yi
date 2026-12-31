# -*- coding: utf-8 -*-
"""dayun —— 大运 / 流年 / 大运×流年交互 / 胎元 / 流月 / 小运。
"""
from __future__ import annotations

from calendar import monthrange
from datetime import datetime, timedelta
from pathlib import Path

import sys as _sys
_sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "core"))

from ._common import (
    BRANCH_ELEMENTS,
    DAYS_PER_LUCK_YEAR,
    EARTHLY_BRANCHES,
    HEAVENLY_STEMS,
    MONTHS_PER_DAY,
    PILLAR_LABEL,
    PILLAR_ORDER,
    SAN_HE_GROUPS,
    SHENG_CYCLE,
    KE_CYCLE,
    CHONG_PAIRS,
    HE_PAIRS,
    TIGER_MONTH_STEM,
    dayun_direction,
    sanxing_hits,
    stems_wuhe,
    ten_god,
    STEM_ELEMENTS,
)
from yishu_core.ganzhi_calendar import ganzhi_of, next_jie_after, prev_jie_before, qualified_term
from yishu_core.symbols import xunkong_of


def _birth_instant_dt(chart_json: dict) -> datetime | None:
    """大运／流年所用的出生瞬间（instant 轴，北京墙钟 naive）。

    ``time_input.time_base.instant_beijing_datetime`` 是物理瞬间折回的北京墙钟；
    缺省路径（无时区）回落 ``birth.datetime``，保持旧读数零漂移。
    """
    tb = (chart_json.get("time_input") or {}).get("time_base") or {}
    inst = tb.get("instant_beijing_datetime")
    if inst:
        try:
            return datetime.strptime(str(inst)[:16], "%Y-%m-%d %H:%M")
        except ValueError:
            pass
    birth_dt_s = (chart_json.get("birth") or {}).get("datetime") or ""
    if birth_dt_s:
        try:
            return datetime.strptime(str(birth_dt_s)[:16], "%Y-%m-%d %H:%M")
        except ValueError:
            return None
    return None


def _add_months(dt: datetime, months: int) -> datetime:
    """沿公历推整月，目标月没有同日时取月末。"""
    year, month0 = divmod(dt.year * 12 + dt.month - 1 + months, 12)
    month = month0 + 1
    return dt.replace(year=year, month=month, day=min(dt.day, monthrange(year, month)[1]))


def dayun_table(chart_json: dict, *, remainder_in_days: bool = False) -> list[dict]:
    """大运 8 步（顺逆按年干阴阳×性别；起运岁按距节气日数折算）。"""
    pillars = chart_json.get("pillars") or {}
    year_stem = (pillars.get("year") or {}).get("stem") or ""
    month_gz = (pillars.get("month") or {}).get("ganzhi") or ""
    gender = (chart_json.get("birth") or {}).get("gender") or ""
    day_stem = (pillars.get("day") or {}).get("stem") or ""

    direction = dayun_direction(year_stem, gender) if year_stem and gender else None
    if not direction or len(month_gz) < 2:
        return []

    # 折算常量（内核真源 ming_tables.bazi）：3 折算日 = 1 起运年；1 折算日 = 4 月。
    # 《命理探原》源 L315「三日为一岁」「十年一易」、L317「多一时，乃零一旬」。
    # 先在三十日制折算整月与余日，再在北京墙钟上加实历月。逆行只改变取节方向。
    #
    # 无公历锚点可按月柱列运序，交运时间与岁数一律留空。求节失败直接上抛。
    years_decimal = None
    first_start = None
    whole_months = 0
    rem_days_after = 0.0
    approximate = True
    bdt = _birth_instant_dt(chart_json)
    if bdt is not None:
        jie = next_jie_after(bdt) if direction == "forward" else prev_jie_before(bdt)
        jie_dt = jie.get("instant") if isinstance(jie, dict) else None
        jie_precision = (jie.get("precision") if isinstance(jie, dict) else None)
        # 规格 §B：approximate 只在节气时刻回退 Meeus（approx_meeus）时为真；
        # 表内 table 瞬间折算的起运岁不标近似。
        approximate = jie_precision == "approx_meeus"
        if not isinstance(jie_dt, datetime):
            raise ValueError("起运所需的交节时刻缺失")
        gap = abs(jie_dt - bdt)
        years_decimal = gap / timedelta(days=DAYS_PER_LUCK_YEAR)
        if remainder_in_days:
            # B010-A03。整三日先折实历年，余数每一日折一百二十天。
            years, remainder = divmod(gap, timedelta(days=DAYS_PER_LUCK_YEAR))
            months = 12 * years
            extra = remainder * 120
        else:
            # 用 timedelta 整除，防止恰好满月被浮点截断成上月。
            months, remainder = divmod(gap * MONTHS_PER_DAY, timedelta(days=1))
            whole_months = months % 12
            extra = remainder * 30
        rem_days_after = extra / timedelta(days=1)
        first_start = _add_months(bdt, months) + extra

    stems, branches = HEAVENLY_STEMS, EARTHLY_BRANCHES
    ms, mb = month_gz[0], month_gz[1]
    try:
        si = stems.index(ms)
        bi = branches.index(mb)
    except ValueError:
        return []

    step = 1 if direction == "forward" else -1
    out = []
    for i in range(8):
        s = stems[(si + step * (i + 1)) % 10]
        b = branches[(bi + step * (i + 1)) % 12]
        gz = s + b
        main_god = ten_god(day_stem, s) if day_stem else None
        step_years = years_decimal + i * 10 if years_decimal is not None else None
        a0 = round(step_years, 1) if step_years is not None else None
        if first_start is not None:
            step_dt = _add_months(first_start, i * 10 * 12)
            start_datetime = step_dt.strftime("%Y-%m-%d %H:%M")
        else:
            start_datetime = None
        out.append({
            "index": i + 1,
            "ganzhi": gz,
            "start_age": a0,
            "start_age_years_decimal": round(step_years, 4) if step_years is not None else None,
            "start_age_months": whole_months if first_start is not None else None,
            "start_age_days": round(rem_days_after, 2) if first_start is not None else None,
            "start_datetime": start_datetime,
            "end_age": round(a0 + 9.9, 1) if a0 is not None else None,
            "ten_god": main_god or "",
            "approximate": approximate,
        })
    return out


def calendar_segments(chart: dict, calendar: dict, runs: list[dict]) -> list[dict]:
    """所问公历时段按交节、交运切开，均为北京时左闭右开区间。"""
    if calendar.get("date"):
        clock = calendar.get("time")
        start = datetime.fromisoformat(calendar["date"] + "T" + (clock or "00:00"))
        stop = start + (timedelta(minutes=1) if clock else timedelta(days=1))
    elif calendar.get("months"):
        months = calendar["months"]
        start = datetime(calendar["year"], months[0]["month"], 1)
        stop = _add_months(datetime(calendar["year"], months[-1]["month"], 1), 1)
    else:
        return []
    birth = _birth_instant_dt(chart)
    if not birth:
        return []
    if stop <= birth:
        raise ValueError("所问公历时段早于出生时刻，请核对日期")
    start = max(start, birth)
    # 只用本口径实际给出的交运点。最后一运也有终点，不能无限延长。
    starts = [datetime.fromisoformat(r["start_datetime"]) for r in runs if r.get("start_datetime")]
    bounds = starts + [_add_months(starts[0], len(starts) * 120)] if starts else []
    cuts = {start, stop}
    cuts.update(t for t in bounds if start < t < stop)
    terms = {}
    cursor = start
    while True:
        jie = next_jie_after(cursor)
        cursor = jie["instant"]
        if cursor >= stop:
            break
        terms[cursor] = jie["name"]
        cuts.add(cursor)
    day_stem = chart["pillars"]["day"]["stem"]
    segments = []
    points = sorted(cuts)
    for lo, hi in zip(points, points[1:]):
        gz = ganzhi_of(lo, boundary="instant")
        run = next((r for r, left, right in zip(runs, starts, bounds[1:]) if left <= lo < right), None)
        state = "active" if run else ("unknown" if not starts else "before" if lo < starts[0] else "after")
        segments.append({
            "start": lo.isoformat(timespec="seconds"), "stop": hi.isoformat(timespec="seconds"),
            "term": terms.get(lo, ""), "transition": lo in bounds,
            "year": lo.year if lo >= gz.li_chun_dt else lo.year - 1,
            "year_ganzhi": gz.year_ganzhi, "month_ganzhi": gz.month_ganzhi,
            "year_ten_god": ten_god(day_stem, gz.year_ganzhi[0]),
            "month_ten_god": ten_god(day_stem, gz.month_ganzhi[0]),
            "dayun": run["ganzhi"] if run else "", "run_state": state,
            "approximate": gz.solar_term_precision != "table" or bool(run and run.get("approximate")),
        })
    return segments


def liunian_table(chart_json: dict, n: int = 12, *, year: int | None = None) -> list[dict]:
    """默认从出生干支年起列 n 行。指定 year 时只取该立春年。"""
    pillars = chart_json.get("pillars") or {}
    year_gz = (pillars.get("year") or {}).get("ganzhi") or ""
    day_stem = (pillars.get("day") or {}).get("stem") or ""
    if len(year_gz) < 2:
        return []

    stems, branches = HEAVENLY_STEMS, EARTHLY_BRANCHES
    try:
        yi, yb = stems.index(year_gz[0]), branches.index(year_gz[1])
    except ValueError:
        return []

    birth_instant = _birth_instant_dt(chart_json)
    if birth_instant is None:
        if year is not None:
            raise ValueError("指定流年需要出生日期，不能从四柱占位纪元推算")
        return []
    # 出生所属年号必须和用于顺推的原局年柱同界。显式 day 在立春当日零时
    # 已换年，若此处仍按瞬间归入上年，整张流年表都会错移一位。
    lichun = qualified_term(birth_instant.year, "立春")["instant"]
    if (chart_json.get("calendar_policy") or {}).get("boundary") == "day":
        lichun = datetime.combine(lichun.date(), datetime.min.time())
    base_label = birth_instant.year if birth_instant >= lichun else birth_instant.year - 1
    if year is not None:
        if not base_label <= year <= 9998:
            raise ValueError(f"流年须从出生所属干支年 {base_label} 起，且能确定下一年立春")
    offsets = range(int(n)) if year is None else (year - base_label,)
    out = []
    for i in offsets:
        s = stems[(yi + i) % 10]
        b = branches[(yb + i) % 12]
        gz = s + b
        out.append({
            # `year`＝归属公历年（按立春切）：该干支年所属的民用公历年；与条目干支同锚。
            "year": base_label + i,
            "age": i,
            "ganzhi": gz,
            "ten_god": (ten_god(day_stem, s) if day_stem else "") or "",
        })
    return out


def dayun_liunian_interactions(chart_json: dict, dayun: list[dict] | None = None,
                               liunian: list[dict] | None = None, *,
                               concurrent: bool = False) -> list[dict]:
    """默认可列组合关系。同期模式只列与各立春年实际相交的运段。"""
    pillars = chart_json.get("pillars") or {}
    day_stem = (pillars.get("day") or {}).get("stem") or ""
    if dayun is None:
        dayun = dayun_table(chart_json)
    if liunian is None:
        liunian = liunian_table(chart_json, n=12)
    intervals = {}
    if concurrent and dayun:
        if not all(d.get("start_datetime") for d in dayun):
            return []  # 纯干支输入无公历锚点，不能认定同期。
        starts = [datetime.fromisoformat(d["start_datetime"]) for d in dayun]
        stops = starts[1:] + [_add_months(starts[0], len(starts) * 120)]
        intervals = {d["index"]: (lo, hi) for d, lo, hi in zip(dayun, starts, stops)}
        terms = {y["year"] + offset for y in liunian for offset in (0, 1)}
        spring = {year: qualified_term(year, "立春")["instant"] for year in terms}

    he_set = {frozenset(p) for p in HE_PAIRS}
    chong_set = {frozenset(p) for p in CHONG_PAIRS}
    sanhe = {k: set(v) for k, v in SAN_HE_GROUPS.items()}

    out = []
    for d in dayun or []:
        d_gz = d.get("ganzhi") or ""
        if len(d_gz) < 2:
            continue
        d_stem, d_branch = d_gz[0], d_gz[1]
        for y in liunian or []:
            if concurrent:
                lo, hi = intervals[d["index"]]
                if lo >= spring[y["year"] + 1] or hi <= spring[y["year"]]:
                    continue
            y_gz = y.get("ganzhi") or ""
            if len(y_gz) < 2:
                continue
            y_stem, y_branch = y_gz[0], y_gz[1]
            rels = []
            if d_gz == y_gz:
                rels.append({"kind": "sui_yun_bing_lin",
                             "text": f"岁运并临（大运{d_gz}=流年{y_gz}，干支相同；"
                                     "《渊海子平》有此结构之名——只标记，不批吉凶）"})
            tg = ten_god(d_stem, y_stem) if day_stem else None
            if tg:
                rels.append({"kind": "ten_god_stem",
                             "text": f"流年干{y_stem}对运干{d_stem}={tg}", "value": tg})

            # ── 《滴天髓·歲運論》五式：戰（伐）／和／好（373 批）──────────────
            # 书证逐字：data/sources/di-tian-sui.wikitext.txt
            #   L365「如丙運庚年，謂之運伐（剋）歲。」
            #   L370「如庚運丙年，謂之歲伐（剋）運，日主喜庚，得戊己以和丙者吉（通關）。」
            #   L382「如乙運庚年，庚運乙年，則和（乙庚化金），日主喜金則吉，日主喜木則不吉。」
            #   L383「如子運丑年，丑運子年，則和（子丑合而化土），日主喜土則吉。喜水則不吉。」← 支合，已由 liuhe 承担
            #   L387「如庚運辛年，辛運庚年，申運酉年，酉運申年，則好。」
            # 只标**结构名**，不判吉凶：書把吉凶挂在「日主喜X」上（方向），且明说「勢大則太歲無權」
            # 要看力量对比——那是量级判断，本层不做（与 363 批 `dayun_cheng_bai` 同一口径）。
            _de = STEM_ELEMENTS.get(d_stem) or ""
            _ye = STEM_ELEMENTS.get(y_stem) or ""
            if _de and _ye:
                # 次序要紧：**合先于克**。乙庚既合又克（庚金克乙木），而书明写「如乙運庚年…則和
                # （乙庚化金）」——若把克判在合前面，书上这条例就被标成「歲伐運」，与书相反。
                # （374 批由五式定义例门当场抓出：运乙酉/年庚辰 旧输出 sui_fa_yun。）
                if stems_wuhe(d_stem, y_stem):
                    rels.append({"kind": "sui_yun_he_gan", "value": f"{d_stem}{y_stem}",
                                 "text": f"运干{d_stem}与岁干{y_stem}五合——《歲運論》谓之「和」",
                                 "basis": "《滴天髓·歲運論》源L382 逐字「如乙運庚年，庚運乙年，則和"
                                          "（乙庚化金），日主喜金則吉，日主喜木則不吉。」"})
                elif KE_CYCLE.get(_de) == _ye:
                    rels.append({"kind": "yun_fa_sui", "value": f"{d_stem}{y_stem}",
                                 "text": f"运干{d_stem}剋岁干{y_stem}——《歲運論》谓之「運伐歲」",
                                 "basis": "《滴天髓·歲運論》源L365 逐字「如丙運庚年，謂之運伐（剋）歲。」"})
                elif KE_CYCLE.get(_ye) == _de:
                    rels.append({"kind": "sui_fa_yun", "value": f"{y_stem}{d_stem}",
                                 "text": f"岁干{y_stem}剋运干{d_stem}——《歲運論》谓之「歲伐運」",
                                 "basis": "《滴天髓·歲運論》源L370 逐字「如庚運丙年，謂之歲伐（剋）運，"
                                          "日主喜庚，得戊己以和丙者吉（通關）。」"})
                elif _de == _ye and d_gz != y_gz:
                    rels.append({"kind": "sui_yun_hao", "value": _de,
                                 "text": f"运干{d_stem}与岁干{y_stem}同类（{_de}）——《歲運論》谓之「好」",
                                 "basis": "《滴天髓·歲運論》源L387 逐字「如庚運辛年，辛運庚年，申運酉年，"
                                          "酉運申年，則好。」（支同类已由 bihe 承担，此处只标干）"})
            pair = frozenset((d_branch, y_branch))
            if d_branch == y_branch:
                # 运支与岁支同支（岁运并临必属此列）：**同支之间不构成三合/比和/生克**。
                # 373 批修复：旧写法会让「丁卯运·丁卯年」标出「三合木局」——三合须三支，
                # 两支（且同支）不是局；同支也不是「比和」（比和指同五行不同支，如寅卯）。
                pass
            elif pair in he_set:
                rels.append({"kind": "liuhe",
                             "text": f"流年支{y_branch}与运支{d_branch}六合"})
            elif pair in chong_set:
                rels.append({"kind": "liuchong",
                             "text": f"流年支{y_branch}与运支{d_branch}六冲"})
            else:
                hits = sanxing_hits([d_branch, y_branch])
                if hits:
                    rels.append({"kind": "sanxing",
                                 "text": f"流年支{y_branch}与运支{d_branch}见{'/'.join(hits)}",
                                 "value": hits})
                for elem, bs in sanhe.items():
                    if d_branch in bs and y_branch in bs:
                        rels.append({"kind": "sanhe",
                                     "text": f"流年支{y_branch}与运支{d_branch}三合{elem}局",
                                     "value": elem})
                de, ye = BRANCH_ELEMENTS.get(d_branch), BRANCH_ELEMENTS.get(y_branch)
                if de and ye:
                    if de == ye:
                        rels.append({"kind": "bihe",
                                     "text": f"流年支{y_branch}与运支{d_branch}比和（{de}）"})
                    elif SHENG_CYCLE.get(ye) == de or SHENG_CYCLE.get(de) == ye:
                        rels.append({"kind": "sheng",
                                     "text": f"流年支{y_branch}与运支{d_branch}有相生"})
                    elif KE_CYCLE.get(ye) == de or KE_CYCLE.get(de) == ye:
                        rels.append({"kind": "ke",
                                     "text": f"流年支{y_branch}与运支{d_branch}有相克"})
            out.append({
                "year": y.get("year"),
                "liunian": y_gz,
                "dayun": d_gz,
                "dayun_index": d.get("index"),
                "start_age": d.get("start_age"),
                "relations": rels,
                "basis": "干支对照（core.relations / symbols）；只记关系，不批吉凶",
            })
    return out


GONG_POS = {"year": "年", "month": "月", "day": "日", "hour": "时"}

# 《神峰通考》源L917 逐字清单：「拱禄有五日…此五日五时而拱禄格…此五日五时为拱贵格」
# 日柱→时柱：拱禄 癸亥/癸丑·癸丑/癸亥·丁巳/丁未·己未/己巳·戊辰/戊午；
# 拱贵 甲申/甲戌·甲寅/甲子·戊申/戊午·乙未/乙酉·辛丑/辛卯。
# 同书源L1848 却在清单之外用「庚戌 戊子 壬辰 壬寅…行辛卯运填实卒」——书内两处不一致，
# 故本仓不擅自扩清单，只给标签加 in_roster 分档（通则外推者一律标 false，不称已验）。
GONG_ROSTER = {("癸亥", "癸丑"), ("癸丑", "癸亥"), ("丁巳", "丁未"), ("己未", "己巳"),
               ("戊辰", "戊午"), ("甲申", "甲戌"), ("甲寅", "甲子"), ("戊申", "戊午"),
               ("乙未", "乙酉"), ("辛丑", "辛卯")}


def _gong_zhi(day_branch: str, hour_branch: str) -> str:
    """日时两支隔一位 ⇒ 虚拱中间那支（《神峰通考》拱贵拱禄 源L1848）。"""
    if not day_branch or not hour_branch:
        return ""
    i, j = EARTHLY_BRANCHES.index(day_branch), EARTHLY_BRANCHES.index(hour_branch)
    for lo, hi in ((i, j), (j, i)):
        if (hi - lo) % 12 == 2:
            return EARTHLY_BRANCHES[(lo + 1) % 12]
    return ""


def dayun_ming_yindong(chart_json: dict, dayun: list[dict] | None = None) -> list[dict]:
    """大运对**本命四柱**的引动结构标签（只标结构名与书据，不批吉凶，不覆写本命结论）。

    五条判据逐条取自《渊海子平》《神峰通考》的逐字书例（行运书例见证集，由八字科门禁 [18]
    回验；该集只作见证，解读路径不读取它），不是自造机制：
      ①补第三支——命局已具某三合局两支、运支补第三支 ⇒ 会局（《神峰通考》源L1856「行丁丑，是巳酉丑会金局」）
      ②半合——命局只具一支、运支补成该局两支 ⇒ 半合（《神峰通考》源L2531「直运至辛亥，亥卯合局印授扶身」）
      ③引出已具之局——命局三合本自齐全，运干五行即该局五行 ⇒ 引动（《渊海子平》源L387「纔交乙巳运，为己之七杀，
        引出亥卯未木局」：乙＝木＝局神）
      ④冲——运支六冲命局某支，逐位指名（《神峰通考》源L1848「入庚子运…又是午月，冲破甲子」）
      ⑤填实——日时同干、支隔一位而虚拱中间支，命柱不占该支，运支到 ⇒ 填实（《神峰通考》源L1848「行辛卯运填实卒」）
      ⑥入墓——三合生旺墓序之墓支再临岁运，且命局确有该五行之神 ⇒ 其神入墓（《千里命稿》源L1955
        「正官格，行墓运，即是官星入墓」；土无墓库位、诸家异说，一律不标）
    判据本体在 `yindong_relations`（六条机制唯一实现），大运与流年共用。
    """
    if dayun is None:
        dayun = dayun_table(chart_json)

    ctx = _yindong_ctx(chart_json)
    if not ctx["ming"]:
        return []
    out = []
    for d in dayun or []:
        rels = yindong_relations(ctx, d.get("ganzhi") or "", "大运")
        if rels:
            out.append({"dayun": d.get("ganzhi"), "dayun_index": d.get("index"),
                        "start_age": d.get("start_age"), "relations": rels,
                        "basis": "运支运干与本命四柱的结构对照；只记结构，不批吉凶（SKILL.md 铁律三）"})
    return out


def liunian_ming_yindong(chart_json: dict, liunian: list[dict] | None = None) -> list[dict]:
    """流年对**本命四柱**的引动——与 `dayun_ming_yindong` 共用 `yindong_relations`（判据单一真值源）。

    书据（岁支会局的两条逐字例，此前「岁支引动未接」即指此）：
      《神峰通考》源L2528「再行卯运，及岁支财神会局，受职州判，大发财利」
      《渊海子平》源L388「行己巳运金生之地，见庚子年；庚金为七杀，又见子水，死于非命」
    """
    if liunian is None:
        liunian = liunian_table(chart_json, n=12)
    ctx = _yindong_ctx(chart_json)
    if not ctx["ming"]:
        return []
    out = []
    for y in liunian or []:
        rels = yindong_relations(ctx, y.get("ganzhi") or "", "流年")
        if rels:
            out.append({"liunian": y.get("ganzhi"), "year": y.get("year"), "age": y.get("age"),
                        "relations": rels,
                        "basis": "流年干支与本命四柱的结构对照；只记结构，不批吉凶（SKILL.md 铁律三）"})
    return out


def _yindong_ctx(chart_json: dict) -> dict:
    """命局侧预计算（三合局/中神/六冲/虚拱所依），供运、岁两个枚举器共用同一套前件。"""
    pillars = chart_json.get("pillars") or {}
    ming: list[tuple[str, str]] = []      # (位置名, 支)
    for key in ("year", "month", "day", "hour"):
        b = (pillars.get(key) or {}).get("branch") or ""
        if b in EARTHLY_BRANCHES:
            ming.append((GONG_POS[key], b))
    mset = {b for _, b in ming}
    d_stem = (pillars.get("day") or {}).get("stem") or ""
    h_stem = (pillars.get("hour") or {}).get("stem") or ""
    d_branch = (pillars.get("day") or {}).get("branch") or ""
    h_branch = (pillars.get("hour") or {}).get("branch") or ""
    gong = _gong_zhi(d_branch, h_branch) if (d_stem and d_stem == h_stem) else ""
    if gong and gong in mset:
        gong = ""                          # 书：四柱不可占了贵禄之宫，则填实不容物
    day_gz = (pillars.get("day") or {}).get("ganzhi") or ""
    hour_gz = (pillars.get("hour") or {}).get("ganzhi") or ""
    kong = xunkong_of(day_gz) if len(day_gz) == 2 else []
    # 书内两处不一致，如实并存而不代书择一：
    #   源L922 逐字「既为拱亡，则拱不信贵人，所以不取此日时为拱贵也」（落空 ⇒ 格废）
    #   源L1848 却仍用王郎中（甲寅日甲子时，甲寅旬空子丑 ⇒ 所拱之丑正落空）断「辛丑除通判、
    #   庚子运…乃天中杀，即空亡，夹贵不住」（落空 ⇒ 格仍起用，至岁运方败）
    # ⇒ 本仓不清空 gong、不擅自取一侧，改为另发 `gong_ge_luo_kong` 标签，把分歧摆到读数面上。
    gong_luo_kong = bool(gong) and gong in kong
    return {"ming": ming, "mset": mset,
            "sanhe": {k: set(v) for k, v in SAN_HE_GROUPS.items()},
            "wang": {k: v[1] for k, v in SAN_HE_GROUPS.items()},   # 中神＝生旺墓序第二位
            "chong_set": {frozenset(p) for p in CHONG_PAIRS},
            "mu": {k: v[2] for k, v in SAN_HE_GROUPS.items()},   # 生旺墓序第三位＝该五行之墓支
            "elems": [STEM_ELEMENTS.get((chart_json.get("pillars") or {}).get(k or {}).get("stem") or "")
                      for k in ("year", "month", "day", "hour")]
                     + [BRANCH_ELEMENTS.get((chart_json.get("pillars") or {}).get(k or {}).get("branch") or "")
                        for k in ("year", "month", "day", "hour")],
            "gong": gong, "gong_luo_kong": gong_luo_kong,
            "gong_in_roster": (day_gz, hour_gz) in GONG_ROSTER,
            "d_branch": d_branch, "h_branch": h_branch,
            "day_stem": d_stem, "day_gz": day_gz, "hour_gz": hour_gz, "kong": kong}


def _elem_rel(day_stem: str, elem: str) -> str:
    """局五行对日主的五类关系（书的命名法：「岁支**财**神会局」「乃**杀**重」）。"""
    de = STEM_ELEMENTS.get(day_stem) or ""
    if not de or not elem:
        return ""
    if de == elem:
        return "比劫"
    if KE_CYCLE.get(de) == elem:
        return "财"
    if KE_CYCLE.get(elem) == de:
        return "官杀"
    if SHENG_CYCLE.get(de) == elem:
        return "食伤"
    if SHENG_CYCLE.get(elem) == de:
        return "印"
    return ""


def yindong_relations(ctx: dict, gz: str, prefix: str = "大运") -> list[dict]:
    """一条外来干支（大运或流年）对命局的引动判据——**六条机制的唯一实现处**。"""
    if len(gz) < 2:
        return []
    ys, yb = gz[0], gz[1]
    mset, ming, day_stem = ctx["mset"], ctx["ming"], ctx["day_stem"]
    rels = []
    for elem, trio in ctx["sanhe"].items():
        have = mset & trio
        if yb == ctx["mu"][elem] and elem in ctx["elems"]:
            rel = _elem_rel(day_stem, elem)
            rels.append({"kind": "xing_ru_mu", "value": elem, "shishen_rel": rel,
                         "text": f"{prefix}{gz}支{yb}为{elem}之墓，命局之{elem}"
                                 + (f"（{rel}星）随以入墓" if rel else "入墓"),
                         "basis": "三合生旺墓序之墓支再临于岁运 ⇒ 其神入墓（《千里命稿》源L1955 逐字"
                                  "「正官格，行墓运，即是官星入墓」；《三命通会》源L253 逐字"
                                  "「然火命逢之则为入墓」定火墓在戌；"
                                  "《神峰通考》源L1868 逐字「后大运行己丑，流年丙寅四月破家…庚入墓也」）"})
        if yb in have:
            continue                     # 外来支已具于命局 ⇒ 非「运/岁来引动」（墓支例外，见上）
        rel = _elem_rel(day_stem, elem)
        tag = f"（{elem}对日主为{rel}）" if rel else ""
        if yb in trio:
            if len(have) == 2:
                rels.append({"kind": "bu_san_he_di_san_zhi", "value": elem, "shishen_rel": rel,
                             "text": f"{prefix}{gz}支{yb}补命局{''.join(sorted(have))}成{elem}三合局{tag}",
                             "basis": f"命局已具{elem}局两支＋外来支补第三支（《神峰通考》源L1856 逐字"
                                      f"「行丁丑，是巳酉丑会金局，乃杀重」同型）"})
            elif len(have) == 1 and ctx["wang"][elem] in (have | {yb}):
                rels.append({"kind": "san_he_ban_he", "value": elem, "shishen_rel": rel,
                             "text": f"{prefix}{gz}支{yb}与命局{next(iter(have))}成{elem}局半合{tag}",
                             "basis": f"命局仅具{elem}局一支、外来支补一支且须含中神{ctx['wang'][elem]}"
                                      f"（《神峰通考》源L2531 逐字「直运至辛亥，亥卯合局印授扶身」"
                                      f"／源L2528 逐字「及岁支财神会局」同型；三支未齐，故只标半合）"})
        elif have == trio and STEM_ELEMENTS.get(ys) == elem:
            rels.append({"kind": "gan_yin_chu_yi_ju", "value": elem,
                         "shishen_rel": ten_god(day_stem, ys) or "",
                         "text": f"{prefix}{gz}干{ys}（{elem}，对日主为{ten_god(day_stem, ys) or '未取'}）"
                                 f"引出命局本具之{elem}三合局",
                         "basis": "命局三合已具，外来干即局神 ⇒ 引出（《渊海子平》源L387 逐字"
                                  "「纔交乙巳运，为己之七杀，引出亥卯未木局」）"})
    for pos, b in ming:
        if frozenset((yb, b)) in ctx["chong_set"]:
            rels.append({"kind": "zhi_chong_ming", "value": f"{pos}支{b}",
                         "text": f"{prefix}{gz}支{yb}冲命局{pos}支{b}"
                                 + ("（冲提纲）" if pos == "月" else ""),
                         "basis": "外来支六冲命局之支（《神峰通考》源L1848 逐字"
                                  "「入庚子运，庚金克甲木，又是午月，冲破甲子」同型）"})
    if ctx["gong"] and yb == ctx["gong"]:
        in_roster = ctx["gong_in_roster"]
        rels.append({"kind": "zhi_tian_shi", "value": ctx["gong"], "in_roster": in_roster,
                     "text": f"{prefix}{gz}支{yb}填实命局日时{ctx['d_branch']}{ctx['h_branch']}虚拱之{ctx['gong']}"
                             + ("（在源L917 十日清单内）" if in_roster else "（不在十日清单，按通则外推）"),
                     "basis": "日时同干、支隔一位而虚拱中间支，命柱不占其宫、不落空亡；外来支到即填实"
                              "（《神峰通考》源L1848 逐字「行辛卯运填实卒」；"
                              "「四柱不可占了贵禄之宫，则填实不容物」；"
                              "「亦忌禄贵落空」＋源L922 逐字「既为拱亡，则拱不信贵人」）"})
    # 拱格受伤：书给的是两条明文判据——
    #   源L917 逐字「忌刑冲了日时拱位，又怕四柱中有伤日干七杀，皆拱不信禄贵」
    #   源L836 逐字「不要填实虚位，怕冲月时，或冲日干七杀」
    # ⇒ ①外来支冲**日支或时支**（拱位所在）；②外来干**克日干**（＝日干之七杀）。仅在虚拱成立时判。
    if ctx["gong"]:
        hurt = []
        for pos, b in (("日", ctx["d_branch"]), ("时", ctx["h_branch"])):
            if b and frozenset((yb, b)) in ctx["chong_set"]:
                hurt.append(f"支{yb}刑冲{pos}支{b}（拱位）")
        if day_stem and ys and KE_CYCLE.get(STEM_ELEMENTS.get(ys)) == STEM_ELEMENTS.get(day_stem):
            hurt.append(f"干{ys}克日干{day_stem}（＝日干之七杀，书「伤日干七杀」）")
        if ctx["gong_luo_kong"] and (hurt or yb == ctx["gong"]):
            rels.append({"kind": "gong_ge_luo_kong", "value": ctx["gong"],
                         "text": f"命局日时{ctx['day_gz']}{ctx['hour_gz']}(旬){'、'.join(ctx['kong'])}"
                                 f"所拱之{ctx['gong']}落空亡，拱格破（无格可伤）",
                         "basis": "日柱旬空含所拱之支 ⇒ 禄贵落空、拱格破。《三命通会》源L1816 逐字「伤了日时拱不住贵气大忌塡实空亡」；"
                                  "同段又逐字「完则能盛破则无用所以怕见空亡歳运同」；《三命通会》源L3331 逐字「得拱大贵忌空亡填实」；"
                                  "《神峰通考》源L922 逐字「既为拱亡，则拱不信贵人」。"
                                  "异说如实保留（不抹平）：同书源L1848 王郎中一造（甲寅旬空子丑、所拱之丑正落空）"
                                  "仍按拱格断命 ⇒ 书内两说并存，本仓从**三处同证明文**裁为破拱；"
                                  "落空时不发「伤拱格」（无格可伤），填实仍作结构标签保留（书以填实、空亡并列大忌）"})
        if hurt and not ctx["gong_luo_kong"]:
            rels.append({"kind": "gong_ge_shou_shang", "value": "、".join(hurt),
                         "text": f"{prefix}{gz}伤拱格：" + "；".join(hurt),
                         "basis": "拱格本成而言，外来支冲日/时拱位或外来干克日干（＝日干之七杀）⇒ 伤拱。《神峰通考》源L917 逐字「忌刑冲了日时拱位，又怕四柱中有伤日干七杀，"
                                  "皆拱不信禄贵」；源L836 逐字「不要填实虚位，怕冲月时，或冲日干七杀」；"
                                  "《三命通会》源L1902 逐字「大忌塡实库位及刑冲破害空亡」"})
    return rels


def tai_yuan(month_ganzhi: str) -> dict | None:
    """胎元：月柱天干进一位、地支进三位（《命理探源》源L563 逐字「生月干前一位，支前三位即是」）。"""
    if len(month_ganzhi) < 2:
        return None
    s, b = month_ganzhi[0], month_ganzhi[1]
    if s not in HEAVENLY_STEMS or b not in EARTHLY_BRANCHES:
        return None
    si = (HEAVENLY_STEMS.index(s) + 1) % 10
    bi = (EARTHLY_BRANCHES.index(b) + 3) % 12
    return {"ganzhi": HEAVENLY_STEMS[si] + EARTHLY_BRANCHES[bi],
            "basis": "月干进一位、月支进三位（《命理探源》源L563 逐字「生月干前一位，支前三位即是」；"
                     "《三命通会》源L342 录其法而议之「今人多以法取胎元未审精当」）"}


def liuyue_table(year_stem: str, day_stem: str = "", n: int = 12) -> list[dict]:
    """流月：正月（寅）起，五虎遁配干，顺行 n 月；十神取流月干对日主。"""
    if year_stem not in TIGER_MONTH_STEM:
        return []
    start = TIGER_MONTH_STEM[year_stem]
    out = []
    for i in range(int(n)):
        b = EARTHLY_BRANCHES[(2 + i) % 12]
        s = HEAVENLY_STEMS[(start + i) % 10]
        out.append({
            "month_index": i + 1,
            "branch": b,
            "ganzhi": s + b,
            "ten_god": (ten_god(day_stem, s) if day_stem else "") or "",
        })
    return out


def xiao_yun_table(chart_json: dict, n: int = 12) -> list[dict]:
    """小运：自生时干支起，顺逆同大运，一岁一位。"""
    pillars = chart_json.get("pillars") or {}
    year_stem = (pillars.get("year") or {}).get("stem") or ""
    day_stem = (pillars.get("day") or {}).get("stem") or ""
    hour_gz = (pillars.get("hour") or {}).get("ganzhi") or ""
    gender = (chart_json.get("birth") or {}).get("gender") or ""
    if len(hour_gz) < 2 or not year_stem:
        return []
    direction = dayun_direction(year_stem, gender) if gender else None
    if not direction:
        return []
    try:
        si = HEAVENLY_STEMS.index(hour_gz[0])
        bi = EARTHLY_BRANCHES.index(hour_gz[1])
    except ValueError:
        return []
    step = 1 if direction == "forward" else -1
    out = []
    for k in range(1, int(n) + 1):
        s = HEAVENLY_STEMS[(si + step * k) % 10]
        b = EARTHLY_BRANCHES[(bi + step * k) % 12]
        out.append({
            "age": k,
            "ganzhi": s + b,
            "ten_god": (ten_god(day_stem, s) if day_stem else "") or "",
            "verified": False,
        })
    return out


# —— 行运成格变格裁决层（第三百六十三批；关闭第九十三批起登记的「行运成格变格」欠账）——
# 书《子平真诠评注》源L325 逐字「命之格局，成于八字，然配之以运，亦有成格变格之要权。
# 其成格变格，较之喜忌祸福尤重」；《穷通宝鉴》源L11 把本命层通则明确延伸到行运。
# 但书只给方向（运亦须折衷）不给量级与优先序，故本层**只做结构命名、不赋吉凶分、
# 不覆写本命格局成败结论**——纯分列读数（CONTRACT §五-bis「象与断分界」同型：运层是
# 结构读数，不是判决）。判定只依赖 dayun_ming_yindong 已逐字回验的机制 kind，不重新推导本命格局。
# 类别与书据（复用 yindong_relations 各机制之 basis 源行，避免另起一套未回验判据）：
_CHENG_VERDICT_BY_KIND = {
    # 成格引动：运支补命局三合局第三支／补半合／运干引出本具之局 ⇒ 运成局、引动成格
    "bu_san_he_di_san_zhi": ("成格引动",
        "运支补命局三合局第三支 ⇒ 会局成格（《神峰通考》源L1856 逐字「行丁丑，是巳酉丑会金局」同型）"),
    "san_he_ban_he": ("成格引动",
        "运支补成三合半合 ⇒ 引动成局（《神峰通考》源L2531 逐字「亥卯合局印授扶身」／源L2528「及岁支财神会局」同型）"),
    "gan_yin_chu_yi_ju": ("成格引动",
        "运干引出本具之局 ⇒ 成格引动（《渊海子平》源L387 逐字「引出亥卯未木局」）"),
    # 变格引动：运至墓支某神入墓／运支六冲命支（冲提纲尤重）／运伤拱格／所拱落空破拱 ⇒ 变格破损
    "xing_ru_mu": ("变格引动",
        "运至墓支、命局某神入墓 ⇒ 变格破损（《千里命稿》源L1955「正官格，行墓运，即是官星入墓」；《三命通会》源L253「火命逢之则为入墓」）"),
    "zhi_chong_ming": ("变格引动",
        "运支六冲命局之支（冲提纲尤重）⇒ 变格引动（《神峰通考》源L1848 逐字「冲破甲子」同型）"),
    "gong_ge_shou_shang": ("变格引动",
        "运伤拱格（冲拱位／克日干七杀）⇒ 变格破损（《神峰通考》源L917「忌刑冲了日时拱位，又怕四柱中有伤日干七杀」）"),
    "gong_ge_luo_kong": ("变格引动",
        "所拱落空 ⇒ 拱格破、无格可伤（分列读数，不等同吉凶）（《三命通会》源L1816「伤了日时拱不住贵气大忌塡实空亡」）"),
    # 填实引动：运支填实日时虚拱之支
    "zhi_tian_shi": ("填实引动",
        "运支填实日时虚拱之支 ⇒ 填实（《神峰通考》源L1848 逐字「行辛卯运填实卒」；「四柱不可占了贵禄之宫，则填实不容物」）"),
}
# 书未给优先级，故 verdict 保留**触发的所有类别**（可多类并存），不强行压成单一胜者。


def judge_dayun_cheng_bai(chart_json: dict, dayun: list[dict] | None = None,
                          yindong: list[dict] | None = None) -> list[dict]:
    """大运成格变格裁决层：把「运↔本命四柱」结构引动标签映射为成格/变格/填实/守局四类读数。

    每步独立成列（分列读数），只命名结构、不批吉凶、不覆写本命格局成败结论。
    判定只看 dayun_ming_yindong 的机制 kind（已逐字回验），不重新推导本命格局。
    """
    if dayun is None:
        dayun = dayun_table(chart_json)
    if yindong is None:
        yindong = dayun_ming_yindong(chart_json, dayun=dayun)
    rel_map = {h.get("dayun"): h.get("relations") or [] for h in (yindong or [])}
    out = []
    for d in dayun or []:
        gz = d.get("ganzhi") or ""
        if len(gz) < 2:
            continue
        rels = rel_map.get(gz, [])
        cats: dict[str, list[tuple[str, str, str]]] = {}
        for r in rels:
            kind = r.get("kind")
            if kind in _CHENG_VERDICT_BY_KIND:
                cat, basis = _CHENG_VERDICT_BY_KIND[kind]
                cats.setdefault(cat, []).append((kind, str(r.get("text", "")), basis))
        if cats:
            verdict = sorted(cats.keys())
            detail = "；".join(dict.fromkeys(t for _, t, _ in
                              [item for items in cats.values() for item in items]))
            basis = "；".join(sorted({b for items in cats.values() for _, _, b in items}))
            out.append({"dayun": gz, "dayun_index": d.get("index"),
                        "start_age": d.get("start_age"),
                        "verdict": verdict, "detail": detail, "basis": basis,
                        "不覆写本命结论": True, "不批吉凶": True})
        else:
            out.append({"dayun": gz, "dayun_index": d.get("index"),
                        "start_age": d.get("start_age"),
                        "verdict": ["守局"], "detail": "",
                        "basis": "该运步无成格/变格结构引动（运支运干不补局、不冲克本命四柱），"
                                 "本命格局成败结论维持不变（分列读数，不覆写）",
                        "不覆写本命结论": True, "不批吉凶": True})
    return out
