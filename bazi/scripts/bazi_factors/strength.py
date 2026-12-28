# -*- coding: utf-8 -*-
"""strength —— 日主强弱判据 / 扶抑用神 / 格局成败救应入口。

从 ``pattern.py`` 拆出的强弱主干：``strength_and_pattern``、
``_god_detail`` / ``_has_yang_ren`` / ``_role_of_elem`` / ``_element_of_stem`` /
``_role`` / ``_ke_wo`` 均在 ``_common``；子判 ``_from_judge`` / ``judge_pattern_cheng_bai``
走 ``congrge``。
"""
from __future__ import annotations

from input_normalize import birth_side_of_boundary
from yishu_core.ganzhi_calendar import qualified_term
from .dayun import _birth_instant_dt
from ._common import (
    _CB,
    _CONG,
    _god_detail,
    _has_yang_ren,
    _role,
    _role_of_elem,
    _element_of_stem,
    JU_BONUS_W,
    LAYER_WEIGHT,
    PATTERN_BY_MONTH_GOD,
    ROOT_HEAVY_STAGES,
    ROOT_HEAVY_W,
    ROOT_LIGHT_W,
    ROOT_STAGE_ELEMENTS,
    SHENG_CYCLE,
    KE_CYCLE,
    STRONG_THRESHOLD,
    WEAK_THRESHOLD,
    BRANCH_ELEMENTS,
    SAN_HE_GROUPS,
    SAN_HUI_GROUPS,
    CHONG_PAIRS,
    twelve_growth,
    STEM_ELEMENTS,
    tiaohou_of,
)
from .congrge import _from_judge, hua_judge, judge_pattern_cheng_bai

try:  # 十神推演走内核真源（643 批会支核查用）
    from yishu_core.relations import ten_god as _ten_god
except ImportError:  # pragma: no cover
    _ten_god = None

# 三合／三会各局定「旺神干」的工程口径：取该局中支（旺支）本气
#   水局→子中癸、木局→卯中乙、火局→午中丁、金局→酉中辛。
# 书只说「伤化为财」这类十神**类别**，不辨正偏；本表为正偏之唯一来源，故单列可审。
_HUI_WANG_STEM = {"水": "癸", "木": "乙", "火": "丁", "金": "辛"}


def _tou_gan_check(chart_json: dict, month_main_god: str, pattern: str) -> dict:
    """月令透干核查（642 批）：报「本气透没透、透出了谁、按书取格会是什么格」。

    书证（《子平真诠评注》dz 底本）：
      · 源L150「假使寅月为提，不透甲而透丙」——寅藏甲丙戊，透丙即「非本气透」；
      · 源L152「藏庚透壬，则化为财」——申藏庚壬戊，天干透壬（中气）即「化财」。
    两条书例的「透」都是**同字**（申藏壬而天干见壬、寅藏丙而天干见丙），故本函数按同字判，
    不按同五行判；同五行异字的情况单列在 `同五行异字` 里备查，**不参与取格**。

    口径（**登记型，不覆盖 pattern**）：
      · 本气透 → `本气透=True`，候选格即本气之格（与现行格应一致）；
      · 本气不透而他神透 → 候选格＝该神之格（书「另取」）；
      · 全不透 → 候选格空（书源L150 只规定「透出时另取」，未规定「全不透另取」，故不强改）。
      · 比肩／劫财透出不入候选格：源L134「日与月同，本身不可为用…另取用神」，建禄月劫须另取。
      · 本气透而他神亦透时取谁，书未写死（616／626 批待裁）——此处并列，不选优。
    """
    factors = chart_json.get("factors") or {}
    pillars = chart_json.get("pillars") or {}
    hidden = (factors.get("month") or {}).get("ten_gods") or []
    outer = []
    for p in ("year", "month", "hour"):
        stem = (pillars.get(p) or {}).get("stem") or ""
        if stem:
            outer.append({"pillar": p, "stem": stem,
                          "ten_god": (factors.get(p) or {}).get("stem_ten_god") or ""})
    outer_chars = {o["stem"] for o in outer}

    main = next((h for h in hidden if (h.get("layer") or "本气") == "本气"), None)
    main_stem = (main or {}).get("stem") or ""
    main_god = (main or {}).get("ten_god") or month_main_god
    main_tou = bool(main_stem and main_stem in outer_chars)

    tou = []
    for h in hidden:
        s = h.get("stem") or ""
        if s and s in outer_chars:
            tou.append({"stem": s, "layer": h.get("layer") or "本气",
                        "ten_god": h.get("ten_god") or ""})

    # 同五行异字：月支所藏之五行在天干出现、但字不同（备查，不参与取格）
    elem_diff = []
    for h in hidden:
        s = h.get("stem") or ""
        if not s or s in outer_chars:
            continue
        he = STEM_ELEMENTS.get(s) or ""
        hit = [o["stem"] for o in outer if (STEM_ELEMENTS.get(o["stem"]) or "") == he]
        if hit:
            elem_diff.append({"藏干": s, "同五行透出": hit})

    cands = []
    for t in tou:
        god = t["ten_god"]
        if god in ("比肩", "劫财"):
            continue                      # 源L134：日与月同，本身不可为用（建禄／月劫另取）
        g = PATTERN_BY_MONTH_GOD.get(god) or ""
        if g and g not in cands:
            cands.append(g)

    return {
        "月支": (pillars.get("month") or {}).get("branch") or "",
        "本气": {"干": main_stem, "十神": main_god, "透": main_tou},
        "透出": tou,
        "同五行异字": elem_diff,
        "候选格": cands,
        "现行格": pattern,
        "与现格一致": (pattern in cands) if cands else True,
        "书则": "《子平真诠评注》源L150 逐字「假使寅月为提，不透甲而透丙」；"
                "源L152 逐字「藏庚透壬，则化为财」——本气不透则取透出者为格",
        "未决": "本气透而他神亦透时取谁，书未写死（616 批待裁）；本条只登记不覆盖现行格",
    }


def _hui_zhi_check(chart_json: dict, month_main_god: str, pattern: str) -> dict:
    """会支改格核查（643 批）：支成三合局／三会方，本气之格是否「化」成局之十神格。

    书证（《子平真诠评注》dz 底本）：源L154「癸生寅月，月令伤官秉令，藏甲透丙，会午会戌，
    则寅午戌三合，伤化为财」——月令本气是伤官，但支成火局（对癸为财），故「伤化为财」。

    口径：
      · 局成立＝三支齐且三支之间无冲（与 `strength_and_pattern` 内 `ju_bonus` 同一判法，
        但此处**不**限「局与日主同类」——强弱加成只算生扶，格之变化财官食印皆可）。
      · 局十神＝以「旺神干」对日主推（`_HUI_WANG_STEM`：水癸／木乙／火丁／金辛），
        书只说「财」这类类别、不辨正偏，故正偏由该表落定，属可审的工程口径。
      · 局十神 == 月令本气十神 → 不构成「化」，候选格空（书讲的是「化」，同则无需化）。
      · 登记型：不覆盖现行 `pattern`；「会支与透干同时发生时谁先」——743 已裁定：书给的是「透与会并用」（源L221），不排序，见 references/bazi_ge_precedence.md。
    """
    pillars = chart_json.get("pillars") or {}
    day_stem = (pillars.get("day") or {}).get("stem") or ""
    month_branch = (pillars.get("month") or {}).get("branch") or ""
    branches = [(pillars.get(p) or {}).get("branch") or "" for p in ("year", "month", "day", "hour")]
    branches = [b for b in branches if b]

    ju_chong: dict = {}
    for b in branches:
        for o in branches:
            if o != b and ((b, o) in CHONG_PAIRS or (o, b) in CHONG_PAIRS):
                ju_chong.setdefault(b, set()).add(o)

    formed = []
    for table, kind in ((SAN_HE_GROUPS, "三合局"), (SAN_HUI_GROUPS, "三会方")):
        for elem, grp in table.items():
            members = sorted({b for b in branches if b in grp})
            if len(members) != 3:
                continue
            if any(BRANCH_ELEMENTS.get(o) != BRANCH_ELEMENTS.get(m)
                   for m in members for o in ju_chong.get(m, ())):
                continue
            wang = _HUI_WANG_STEM.get(elem) or ""
            god = (_ten_god(day_stem, wang) if (_ten_god and day_stem and wang) else "") or ""
            formed.append({"kind": kind, "element": elem, "branches": members,
                           "含月支": month_branch in members, "旺神干": wang, "十神": god})

    cands = []
    for f in formed:
        god = f["十神"]
        if not god or god == month_main_god:
            continue                       # 同神不构成「化」
        g = PATTERN_BY_MONTH_GOD.get(god) or ""
        if g and g not in cands:
            cands.append(g)

    return {
        "月支": month_branch,
        "月令本气十神": month_main_god,
        "成局": formed,
        "候选格": cands,
        "现行格": pattern,
        "与现格一致": (pattern in cands) if cands else True,
        "书则": "《子平真诠评注》源L154 逐字「癸生寅月，月令伤官秉令，藏甲透丙，会午会戌，"
                "则寅午戌三合，伤化为财」——会支成局则本气之格化",
        "未决": "会支与透干同时发生时的先后——743 已裁定：书给的是「并用」不是先后（源L221），本条只登记不覆盖现行格",
    }


def _jian_ge_check(chart_json: dict, month_main_god: str, pattern: str) -> dict:
    """兼格核查（644 批）：本气之格为「正格」，其余透出之格并记为「兼格」。

    书证（《子平真诠评注》dz 底本）：源L157「又有变之而不失本格者。如辛生寅月，透丙化官，
    而又透甲，格成正财，正官乃其兼格也」——寅本气甲（对辛为正财）成**正格**，丙（正官）
    虽透，只作**兼格**，不改正格。

    口径：
      · 正格＝现行 `pattern`（月令本气之格），本条**不动它**；
      · 兼格＝「月支所藏之干同字透到年／月／时天干」且**非本气**、非比劫（源L134 建禄月劫另取）者之格；
      · 兼格与正格同名者不记（否则等于把正格抄一遍）；
      · 登记型：`pattern` 仍是单个字符串、没有「正格+兼格」合并写法————743 已裁定：书是「格成正财，正官乃其兼格也」（源L157），正格一名、兼格一名分列，不要求合并。
    """
    factors = chart_json.get("factors") or {}
    pillars = chart_json.get("pillars") or {}
    hidden = (factors.get("month") or {}).get("ten_gods") or []
    outer_chars = {(pillars.get(p) or {}).get("stem") or "" for p in ("year", "month", "hour")}
    outer_chars.discard("")

    main = next((h for h in hidden if (h.get("layer") or "本气") == "本气"), None)
    main_stem = (main or {}).get("stem") or ""
    main_god = (main or {}).get("ten_god") or month_main_god

    tou = []
    jian = []
    for h in hidden:
        s = h.get("stem") or ""
        god = h.get("ten_god") or ""
        if not s or s not in outer_chars:
            continue
        g = PATTERN_BY_MONTH_GOD.get(god) or ""
        item = {"干": s, "层": h.get("layer") or "本气", "十神": god, "格": g}
        tou.append(item)
        if s == main_stem or god == main_god or god in ("比肩", "劫财"):
            continue
        if g and g != pattern and g not in jian:
            jian.append(g)

    return {
        "月支": (pillars.get("month") or {}).get("branch") or "",
        "本气": {"干": main_stem, "十神": main_god},
        "正格": pattern,
        "兼格": jian,
        "透出": tou,
        "书则": "《子平真诠评注》源L157 逐字「又有变之而不失本格者。如辛生寅月，透丙化官，"
                "而又透甲，格成正财，正官乃其兼格也」——本气之格为正，他神并记为兼",
        "未决": "正格与兼格是否合并成一个格名——743 已裁定：书分列不合并（源L157）；"
                "会支成局时的兼格书未给例，本条只取透出者；本条只登记不覆盖现行格",
    }


def _yin_cai_tui_wei_check(chart_json: dict, month_main_god: str, pattern: str) -> dict:
    """印逢财退位核查（649 批）：印与财同透时，印是否让位——只出读数，不改 `pattern`。

    书证（《子平真诠评注》dz 底本）：源L157「乙生申月，透壬化印，而又透戊，则财能生官，
    印逢财而退位，虽通月令，格成伤官，戊官忌见」——同一盘里印透、财又透，书说**印退位**，
    且明写「虽通月令」也不改结论。

    这是本条与「会支／透干」两条的根本差别：那两条是**几何**（成局、透字），
    这一条是**关系**（财克印）——648 批的影子对照证明几何判据无论怎么做都补不了 PBC002，
    因为 PBC002 缺的是这一层。

    口径（全部只登记，不覆盖 `pattern`、不进评分）：
      · `印透[]／财透[]`：年月时天干上的印（正印／偏印）与财（正财／偏财）；
      · `印财同透`：两侧皆非空——「财能克印」的**前置**成立，但书没给「夺尽」的权重；
      · `退位`：`True` 仅当印财同透**且**月令本气之十神不是印（印来自他柱时才算「被夺位」）；
        本气即印时印有根，书未言退，一律记 `False` 并写进 `未决`；
      · `剩余格`：退位后按本气仍定的格（＝现行 `pattern`），**只用于对照**；
      · `未决`：书只给「退位」这一结论，没给「退位后取谁」的判据——PBC002 书说「格成伤官」，
        而本盘剩余格是本气之正官格，两者不同；「伤官」在书里由哪一步推出，文本未交代，
        故本条**不替书补这一步**，只把分歧摆出来。
    """
    factors = chart_json.get("factors") or {}
    pillars = chart_json.get("pillars") or {}
    outer = {p: (pillars.get(p) or {}).get("stem") or "" for p in ("year", "month", "hour")}

    yin, cai = [], []
    day_stem = (pillars.get("day") or {}).get("stem") or ""
    for pos, stem in outer.items():
        if not stem:
            continue
        god = _ten_god(day_stem, stem)
        if god in ("正印", "偏印"):
            yin.append({"柱": pos, "干": stem, "十神": god})
        elif god in ("正财", "偏财"):
            cai.append({"柱": pos, "干": stem, "十神": god})

    both = bool(yin) and bool(cai)
    tui = both and month_main_god not in ("正印", "偏印")

    return {
        "月支": (pillars.get("month") or {}).get("branch") or "",
        "本气十神": month_main_god,
        "印透": yin,
        "财透": cai,
        "印财同透": both,
        "退位": tui,
        "剩余格": pattern,
        "书则": "《子平真诠评注》源L157 逐字「乙生申月，透壬化印，而又透戊，则财能生官，"
                "印逢财而退位，虽通月令，格成伤官，戊官忌见」——印财同透则印让位",
        "未决": "书给了「印退位」这个结论，没给「退位后取谁」的判据；PBC002 书说「格成伤官」而"
                "剩余格为本气正官格，书里的「伤官」由哪一步推出文本未交代，本条不替书补，只摆分歧",
    }


def _seasonal_use(chart: dict, month: str, day: str) -> tuple[dict | None, str]:
    if (month, day) != ("酉", "乙"):
        return tiaohou_of(month, day), ""
    instant = _birth_instant_dt(chart)
    if instant is None:
        return None, "秋分前后未定"
    term = qualified_term(instant.year, "秋分")
    side = birth_side_of_boundary(chart, term["instant"], approximate=not term["in_table"])
    if side is None:
        return None, "秋分前后未定"
    before = side == "before"
    return tiaohou_of(month, day, before_equinox=before), "秋分前" if before else "秋分后"


def strength_and_pattern(chart_json: dict) -> dict:
    """四柱 → {strength, strength_score, pattern, pattern_basis, useful_gods, taboo_gods}。"""
    pillars = chart_json.get("pillars") or {}
    day_stem = (pillars.get("day") or {}).get("stem") or ""
    day_elem = _element_of_stem(day_stem)
    if not day_stem:
        return {
            "strength": "未知",
            "strength_score": 0.0,
            "pattern": "未知",
            "pattern_basis": "缺日主",
            "useful_gods": [],
            "taboo_gods": [],
        }

    # 藏干十神打分
    sheng_fu = 0.0
    ke_xie_hao = 0.0
    month_main_god = ""
    details = []

    factors = chart_json.get("factors") or {}
    for pname in ("year", "month", "day", "hour"):
        block = factors.get(pname) or {}
        gods = block.get("ten_gods") or []
        branch = (pillars.get(pname) or {}).get("branch") or ""
        for item in gods:
            if not isinstance(item, dict):
                continue
            god = item.get("ten_god") or ""
            layer = item.get("layer") or "本气"
            w = LAYER_WEIGHT.get(layer, 0.25)
            role = _role(god)
            root_stage = ""
            if role == "比劫" and day_elem in ROOT_STAGE_ELEMENTS and branch:
                root_stage = twelve_growth(day_elem, branch) or ""
                if root_stage:
                    w = ROOT_HEAVY_W if root_stage in ROOT_HEAVY_STAGES else ROOT_LIGHT_W
            if role in ("印", "比劫"):
                sheng_fu += w
            elif role in ("官杀", "食伤", "财"):
                ke_xie_hao += w
            if pname == "month" and layer == "本气":
                month_main_god = god
            entry = {"pillar": pname, "god": god, "layer": layer, "role": role, "w": w}
            if root_stage:
                entry["root_stage"] = root_stage
            details.append(entry)

    # 得令
    month_branch = (pillars.get("month") or {}).get("branch") or ""
    month_elem = BRANCH_ELEMENTS.get(month_branch, "")
    decree = 0.0
    if month_elem and day_elem:
        if month_elem == day_elem or SHENG_CYCLE.get(month_elem) == day_elem:
            decree = 1.2
            sheng_fu += decree
        elif SHENG_CYCLE.get(day_elem) == month_elem or KE_CYCLE.get(day_elem) == month_elem or KE_CYCLE.get(month_elem) == day_elem:
            decree = -1.2
            ke_xie_hao += 1.2

    score = round(sheng_fu - ke_xie_hao, 2)

    # 三支全会聚合势
    sheng_fu_for_from = sheng_fu
    ju_items = []
    ju_bonus = 0.0
    branch_list = [(pillars.get(p) or {}).get("branch") or ""
                   for p in ("year", "month", "day", "hour")]
    branch_list = [b for b in branch_list if b]
    ju_chong: dict = {}
    for b in branch_list:
        for o in branch_list:
            if o != b and ((b, o) in CHONG_PAIRS or (o, b) in CHONG_PAIRS):
                ju_chong.setdefault(b, set()).add(o)
    for table, kind in ((SAN_HE_GROUPS, "三合局"), (SAN_HUI_GROUPS, "三会方")):
        for elem, grp in table.items():
            members = sorted({b for b in branch_list if b in grp})
            if len(members) != 3:
                continue
            if any(BRANCH_ELEMENTS.get(o) != BRANCH_ELEMENTS.get(m)
                   for m in members for o in ju_chong.get(m, ())):
                continue
            if elem == day_elem or SHENG_CYCLE.get(elem) == day_elem:
                ju_items.append({"kind": kind, "element": elem,
                                 "branches": members, "w": JU_BONUS_W,
                                 "provenance": "engineering_mapping"})
                ju_bonus += JU_BONUS_W
    if ju_bonus:
        sheng_fu += ju_bonus
        score = round(sheng_fu - ke_xie_hao, 2)

    if score >= STRONG_THRESHOLD:
        strength = "偏旺"
    elif score <= WEAK_THRESHOLD:
        strength = "偏弱"
    else:
        strength = "中和"

    pattern = PATTERN_BY_MONTH_GOD.get(month_main_god, "")
    pattern_basis = ""
    if month_main_god:
        pattern = pattern or "杂气/未分类"
        pattern_basis = f"月令本气十神={month_main_god}"
    else:
        pattern = "未知"
        pattern_basis = "缺月令十神"

    from_kind, from_type, from_basis, tentative_from = _from_judge(
        chart_json, details, day_stem, decree=decree, sheng_fu=sheng_fu_for_from,
        strength=strength)

    # 化格（《滴天髓·從化論》真/假两章，383 批）：与从格并列的另一条主线。
    # 只出结构名（真化/假化），不判吉凶——与 373 批岁运五式、363 批 dayun_cheng_bai 同口径。
    hua = hua_judge(chart_json)

    useful_basis = "身旺喜克泄耗（官杀/食伤/财），身弱喜生扶（印/比劫）——扶抑用神通行口径"
    if strength == "偏旺":
        useful = ["官杀", "食伤", "财"]
        taboo = ["印", "比劫"]
    elif strength == "偏弱":
        useful = ["印", "比劫"]
        taboo = ["官杀", "食伤", "财"]
    else:
        useful = ["印", "财", "官杀"]
        taboo = ["比劫"]
        useful_basis = "中和取五行流通（印/财/官杀）"

    # 779 批（BC007）：从格层已判「真从·从旺／从强」的盘，用神改按「顺其势」——
    # 同气（印／比劫）为喜，克泄耗（官杀／食伤／财）为忌。书证：《滴天髓·从象》任注
    # 「从旺者，四柱皆比劫……从其旺神也」＋「从强者，四柱印绶重重，比劫叠叠」；
    # 同章命例「满局金水，反取金水……可顺而不可逆」。只覆盖 from_kind 从旺／从强，
    # 专旺五格（曲直／炎上／稼穑／从革／润下）另行评估，不在本批扩张。
    from_wang_qiang = (from_type == "真从" and from_kind in ("从旺", "从强"))
    if from_wang_qiang:
        useful = ["印", "比劫"]
        taboo = ["官杀", "食伤", "财"]
        useful_basis = ("从旺／从强格顺其势：同气（印/比劫）为喜，克泄耗（官杀/食伤/财）为忌——"
                        "《滴天髓·从象》任注「从其旺神」")
    elif from_type == "真从" and from_kind == "从儿":
        # 《滴天髓阐微》顺局 5265–5267。通用从弱分支也可标从儿，另核提纲、财与透干。
        stems = {_role((pillars.get(k) or {}).get("ten_god", "")) for k in ("year", "month", "hour")}
        has_wealth = "财" in stems or any(d["role"] == "财" for d in details)
        missing = []
        if _role(month_main_god) != "食伤":
            missing.append("月支本气未见食伤")
        if not has_wealth:
            missing.append("局中未见财")
        if stems.intersection({"印", "官杀"}):
            missing.append("印或官杀透干")
        if not missing:
            useful = ["食伤", "财"]
            taboo = ["印", "官杀"]
            useful_basis = "从儿顺势，月支本气为食伤，局中见财，印与官杀未透，取食伤生财"
        else:
            useful, taboo = [], []
            useful_basis = "从儿取用待辨，" + "、".join(missing)

    cb = judge_pattern_cheng_bai(pattern, chart_json,
                                 tentative_from=bool(tentative_from),
                                 strength=strength,
                                 from_type=from_type or "")
    seasonal_use, phase = _seasonal_use(chart_json, month_branch, day_stem)

    return {
        "strength": strength,
        "strength_score": score,
        "decree_bonus": decree,
        "sheng_fu": round(sheng_fu_for_from, 2),
        "ke_xie_hao": round(ke_xie_hao, 2),
        "ju_bonus": {"total": round(ju_bonus, 2), "items": ju_items},
        "pattern": pattern,
        "pattern_basis": pattern_basis,
        # 642 批：月令透干核查（登记型，不覆盖 pattern；见 _tou_gan_check docstring）
        "pattern_tou_gan": _tou_gan_check(chart_json, month_main_god, pattern),
        # 643 批：会支改格核查（登记型，不覆盖 pattern；见 _hui_zhi_check docstring）
        "pattern_hui_zhi": _hui_zhi_check(chart_json, month_main_god, pattern),
        # 644 批：兼格核查（登记型，不覆盖 pattern；见 _jian_ge_check docstring）
        "pattern_jian_ge": _jian_ge_check(chart_json, month_main_god, pattern),
        # 649 批：印逢财退位核查（登记型，不覆盖 pattern；见 _yin_cai_tui_wei_check docstring）
        "pattern_yin_cai": _yin_cai_tui_wei_check(chart_json, month_main_god, pattern),
        "pattern_cheng_bai": cb["pattern_cheng_bai"],
        "pattern_cheng_bai_basis": cb["basis"],
        "tentative_special": tentative_from,
        "from_kind": from_kind,
        "from_type": from_type,
        "from_basis": from_basis,
        "hua_kind": hua.get("kind") or "",
        "hua_type": hua.get("type") or "",
        "hua_basis": hua.get("basis") or "",
        "hua_reason": hua.get("reason") or "",
        "tiaohou": seasonal_use,
        "tiaohou_phase": phase,
        "useful_gods": useful,
        "taboo_gods": taboo,
        "useful_basis": useful_basis,
        "details": details,
    }
