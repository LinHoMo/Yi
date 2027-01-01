# -*- coding: utf-8 -*-
"""通用机械工具（util）——六爻科 scripts 层共享的纯函数集（CONTRACT §六-6 还账）。

从 narrative_utils 拆出：这里只有结构与五行的机械工具（safe_get / 支五行 / 爻位名 /
旬空 / 十二长生 / 伏藏强弱评估…），不含任何断语装载与措辞——断语取用一律走
chain_verdicts。依赖方向：util → core / chain_tables（数据表），任何段都可安全 import。
"""

from __future__ import annotations

import os as _ks_os, sys as _ks_sys   # 内核定位规则只在 kernel_path.py 一份实现

_ks_d = _ks_os.path.dirname(_ks_os.path.abspath(__file__))

if _ks_d not in _ks_sys.path:
    _ks_sys.path.insert(0, _ks_d)

from kernel_path import ensure_kernel_on_path as _ensure_kernel

_ensure_kernel(__file__)

from yishu_core.symbols import (  # noqa: E402  象数基元唯一真值源
    ADVANCE_PAIRS,
    BRANCH_ELEMENTS,
    CHONG_PAIRS,
    EIGHT_PALACES,
    HEXAGRAM_TRIGRAMS,
    HE_PAIRS,
    KE_CYCLE,
    NAJIA_BRANCHES,
    RETREAT_PAIRS,
    SHENG_CYCLE,
    TOMB_MAP,
    palace_of_key,
)

from chain_tables import (  # noqa: E402
    JUE_MAP,
    KE_WO,
    SHENG_WO,
    STEMS,
    TWELVE_GROWTH_STAGES,
    TWELVE_GROWTH_TABLES,
    XUN_KONG,
    _TWELVE_GROWTH_SCORE,
)


# ══════════════════════════════════════════════════════════════════════════════
# ── chain_support 部分 ──
# ══════════════════════════════════════════════════════════════════════════════


def get_relation_from_element(element: str, palace_element: str) -> str:
    """根据地支五行确定六亲"""
    if element == palace_element:
        return "兄弟"
    if SHENG_WO.get(palace_element) == element:
        return "父母"
    if SHENG_CYCLE.get(palace_element) == element:
        return "子孙"
    if KE_WO.get(palace_element) == element:
        return "官鬼"
    if KE_CYCLE.get(palace_element) == element:
        return "妻财"
    return "未知"


def get_elements_for_relation(relation: str, palace_element: str) -> list[str]:
    """
    给定六亲类型和宫五行，返回该六亲对应的五行列表。
    注意：一个六亲对应一个五行（除"兄弟"即宫五行本身外）。
    "世爻"不预设五行——调用方须从世爻实际地支推算。
    """
    if relation == "世爻":
        return []  # 世爻五行须从爻支反推，此处留空
    if relation == "兄弟":
        return [palace_element]
    elif relation == "父母":
        return [SHENG_WO.get(palace_element, "")]
    elif relation == "子孙":
        return [SHENG_CYCLE.get(palace_element, "")]
    elif relation == "官鬼":
        return [KE_WO.get(palace_element, "")]
    elif relation == "妻财":
        return [KE_CYCLE.get(palace_element, "")]
    return []


def _branch_element(branch: str) -> str:
    """获取地支五行"""
    return BRANCH_ELEMENTS.get(branch, "未知")


def _pos_to_name(pos: int) -> str:
    """爻位数字到中文名称"""
    names = {1: "初爻", 2: "二爻", 3: "三爻", 4: "四爻", 5: "五爻", 6: "上爻"}
    return names.get(pos, f"第{pos}爻")


def _is_he(b1: str, b2: str) -> bool:
    """判断两地支是否六合"""
    for a, b in HE_PAIRS:
        if (b1 == a and b2 == b) or (b1 == b and b2 == a):
            return True
    return False


def _is_chong(b1: str, b2: str) -> bool:
    """判断两地支是否六冲"""
    for a, b in CHONG_PAIRS:
        if (b1 == a and b2 == b) or (b1 == b and b2 == a):
            return True
    return False


def motion_kind(source: str, changed: str | None, source_element: str, changed_element: str,
                month_branch: str, day_branch: str) -> str:
    """月破生扶与察变共用同一动变优先序，变支只作用于本位。"""
    if not changed:
        return "无变爻"
    if SHENG_CYCLE.get(changed_element) == source_element:
        return "六合" if _is_he(source, changed) else "回头生"
    if KE_CYCLE.get(changed_element) == source_element:
        return "六合" if _is_he(source, changed) else "回头克"
    if ADVANCE_PAIRS.get(source) == changed:
        return "化进神"
    if RETREAT_PAIRS.get(source) == changed:
        return "化退神"
    if TOMB_MAP.get(source_element) == changed:
        return "化墓"
    if JUE_MAP.get(source_element) == changed:
        return "化绝"
    if _ks_os.environ.get("YI_HUA_PO_SAN", "1") != "0":
        if _is_chong(changed, month_branch):
            return "化破"
        if _is_chong(changed, day_branch):
            return "化散"
    if _is_he(source, changed):
        return "六合"
    if _is_chong(source, changed):
        return "反吟"
    return "化合"


def use_day_support(strength: dict, day_branch: str = "") -> bool:
    """《增删卜易》692、1443 行。明爻实受日生或同气扶助，须能受生。"""
    if strength.get("has_fu_cang") or strength.get("is_true_void"):
        return False
    if strength.get("is_month_break") and not strength.get("month_break_recoverable"):
        return False
    source = strength.get("day_element")
    target = strength.get("use_god_element")
    branch = strength.get("use_god_branch")
    day_mod = strength.get("day_modifier")
    if not branch or not isinstance(day_mod, (int, float)) or day_mod <= 0:
        return False
    # 同气和制日均可能记 +0.5，制日不是日生。冲支另有暗动、日破专判。
    return (source in SHENG_CYCLE and target in (source, SHENG_CYCLE[source])
            and not _is_chong(branch, day_branch))


def use_has_root(strength: dict, day_branch: str = "") -> bool:
    """综合旺相或明爻实得日辰生扶。月破再受克者不凭表面生扶升档（561 行）。"""
    return strength.get("strength_level") in ("旺", "相", "极旺") or use_day_support(strength, day_branch)


def _unbroken_day_tomb(element: str, day_branch: str, active_branches: list, month_branch: str) -> bool:
    """《增删卜易》934、952、1306、1330 行。日墓取本五行，旺相或墓被冲开另辨。"""
    tomb = TOMB_MAP.get(element)
    if not tomb or tomb != day_branch or _ks_os.environ.get("YI_RI_MU", "1") == "0":
        return False
    month_state = element_strength_in_month(element, _branch_element(month_branch))
    broken = _is_chong(month_branch, tomb) or any(_is_chong(b, tomb) for b in active_branches)
    return month_state not in ("旺", "相") and not broken


def ji_change_disabled(kind: str, element: str, month_branch: str) -> bool:
    """《增删卜易》553 行。化破、化散沿用察变中本位旺相仍有余力的例外。"""
    if kind in ("回头克", "化墓", "化绝"):
        return True
    if kind not in ("化破", "化散"):
        return False
    return not month_branch or element_strength_in_month(element, _branch_element(month_branch)) not in ("旺", "相")


def ji_restraint(kind: str, source: str, element: str, day_branch: str, active_branches: list,
                 month_branch: str) -> str:
    """《增删卜易》552、553 行。只在无专论的动变中，逐位辨日墓与休囚受克。"""
    if kind not in ("化合", "反吟", "无变爻", "其他") or not month_branch or not day_branch:
        return ""
    # 仇神生扶、原神同动另判，勿让月破复核越过察变的优先序。
    if any(SHENG_CYCLE.get(BRANCH_ELEMENTS.get(b)) == element
           or SHENG_CYCLE.get(element) == BRANCH_ELEMENTS.get(b) for b in active_branches):
        return ""
    # 552、692、991 行。临日、月破逢日合优先。金墓于丑须按 935 行先辨墓破及土动。
    if source == day_branch or (_is_chong(source, month_branch) and _is_he(source, day_branch)):
        return ""
    if _unbroken_day_tomb(element, day_branch, active_branches, month_branch):
        return "day_tomb"
    # 《增删卜易》989–991 行。动破有后效，得日生扶不等于已经逢值、逢合。
    if _is_chong(source, month_branch):
        return "await_break_recovery"
    day_element = _branch_element(day_branch)
    if not _is_chong(source, day_branch) and element in (day_element, SHENG_CYCLE.get(day_element)):
        return ""
    month_element = _branch_element(month_branch)
    if (_ks_os.environ.get("YI_JISHEN_RUIQIU_KE", "1") != "0"
            and element_strength_in_month(element, month_element) in ("休", "囚", "死")
            and element in (KE_CYCLE.get(month_element), KE_CYCLE.get(day_element))):
        return "weak_control"
    return ""


def yuan_tomb(kind: str, source: str, element: str, day_branch: str, active_branches: list,
              month_branch: str = "") -> str:
    """与察变的优先序一致。入动墓看别位动支，不能取本动支自己。"""
    if kind in ("回头生", "回头克", "化进神", "化退神", "化绝", "化墓", "六合"):
        return ""
    tomb = TOMB_MAP.get(element)
    if not tomb:
        return ""
    if tomb != source and tomb in active_branches and _ks_os.environ.get("YI_DONG_MU", "1") != "0":
        return "动墓"
    if _unbroken_day_tomb(element, day_branch, active_branches, month_branch):
        return "日墓"
    return ""


def yuan_can_generate(kind: str, source: str, element: str, month_state: str, day_branch: str) -> bool:
    """《增删卜易》541、551 行。与察变同判休囚失力和化绝得日扶。"""
    if kind in ("回头克", "化墓"):
        return False
    if kind == "化绝" and day_branch:
        if source == day_branch or SHENG_CYCLE.get(BRANCH_ELEMENTS.get(day_branch)) == element:
            return True
    if kind in ("化绝", "化破", "化散", "化退神"):
        return month_state in ("旺", "相")
    return True


def source_binding(line: dict, yao_lines: list, element: str, month_branch: str, day_branch: str) -> str:
    """原神传生的限制。返回合住它的支，不改变原爻本身的化扶属性。"""
    source = line.get("earthly_branch")
    # 《增删卜易》738、1480 行，原爻逢日月合。630 行的变爻另按本位看。
    for branch in (day_branch, month_branch):
        if _is_he(source, branch):
            return branch
    changed = line.get("changed_branch") or line.get("changed_earthly_branch")
    if not _is_he(source, changed) or _is_chong(day_branch, changed) or _is_chong(day_branch, source):
        return ""
    # 539 行的动化合遇旁忌日冲起动。在这一条件下，原神暂不向用神传生。
    for other in yao_lines:
        branch = other.get("earthly_branch")
        if (not other.get("is_moving") and _is_chong(branch, day_branch)
                and KE_CYCLE.get(BRANCH_ELEMENTS.get(branch)) == element
                and (other.get("is_empty") or element_strength_in_month(
                    BRANCH_ELEMENTS.get(branch), _branch_element(month_branch)) in ("旺", "相"))):
            return changed
    return ""


def generating_lines(yao_lines: list, element: str, month_branch: str, day_branch: str, *,
                     include_bound: bool = False):
    """逐位找有力明动原神，保留本位供空破复核。"""
    active = [line.get("earthly_branch") for line in yao_lines if line.get("is_moving")]
    for yao in yao_lines:
        source = yao.get("earthly_branch")
        source_element = BRANCH_ELEMENTS.get(source)
        if not yao.get("is_moving") or SHENG_CYCLE.get(source_element) != element:
            continue
        changed = yao.get("changed_branch") or yao.get("changed_earthly_branch")
        kind = motion_kind(source, changed, source_element, BRANCH_ELEMENTS.get(changed),
                           month_branch, day_branch)
        if yuan_tomb(kind, source, source_element, day_branch, active, month_branch):
            continue
        state = element_strength_in_month(source_element, _branch_element(month_branch))
        if not yuan_can_generate(kind, source, source_element, state, day_branch):
            continue
        if include_bound or not source_binding(yao, yao_lines, element, month_branch, day_branch):
            yield yao


def moving_births_use(yao_lines: list, element: str, month_branch: str, day_branch: str) -> bool:
    return any(generating_lines(yao_lines, element, month_branch, day_branch))


def static_day_clash(line: dict, month_branch: str, day_branch: str, empty_branches=(),
                     *, month_score: float | None = None) -> str:
    """《增删卜易》692、833、1506 行。静爻日冲先辨冲空，另辨月破、月令旺衰。

    传 None 表示另核冲空爻有无独立的月旺相依据。冲空本身不能补足月令。
    month_score 只兼容旧接口仅有月分的调用，非月日合分。
    """
    branch = line.get("earthly_branch") or line.get("branch")
    if line.get("is_moving") or line.get("moving") or not _is_chong(branch, day_branch):
        return ""
    if empty_branches is not None and (line.get("is_empty") or branch in empty_branches):
        return "void"
    if line.get("is_month_break") or _is_chong(branch, month_branch):
        return "month_break"
    if month_branch in BRANCH_ELEMENTS:
        month_score = strength_to_score(element_strength_in_month(
            _branch_element(branch), _branch_element(month_branch)))
    if not month_score:
        return ""
    return "hidden" if month_score >= 4 else "broken"


def hidden_births_use(yao_lines: list, element: str, month_branch: str, day_branch: str) -> bool:
    """《增删卜易》692、833 行。旺相静爻逢日冲可生，旬空逢冲为实。"""
    for line in yao_lines:
        if static_day_clash(line, month_branch, day_branch, None) != "hidden":
            continue
        source = BRANCH_ELEMENTS.get(line.get("earthly_branch") or line.get("branch"))
        if SHENG_CYCLE.get(source) == element:
            return True
    return False


def month_break_support(line: dict, day_branch: str, day_element: str, element: str,
                        yao_lines: list, *, opposed: bool = False, month_branch: str = "") -> str:
    """月冲已定后，区分当值、日合、生扶、动变与无助。《增删卜易》692、991、1493 行。"""
    branch = line.get("earthly_branch")
    moving_support = False
    active = [y.get("earthly_branch") for y in yao_lines if y.get("is_moving")]
    for other in yao_lines:
        if not other.get("is_moving"):
            continue
        source = other.get("earthly_branch")
        source_element = BRANCH_ELEMENTS.get(source)
        changed = other.get("changed_branch") or other.get("changed_earthly_branch")
        # 551、553 行，回头克的动爻失力。合绊另论，与 step4 的回头克判据相同。
        return_control = (changed and KE_CYCLE.get(BRANCH_ELEMENTS.get(changed)) == source_element
                          and not _is_he(source, changed))
        if other.get("position") == line.get("position"):
            # 692 行，本位动化回头克与旁爻动克并列。化出之支和伏神不能借用本爻的回头克。
            if return_control and line.get("is_moving") and source == branch:
                return "self_controlled"
            continue
        if return_control:
            continue
        if KE_CYCLE.get(source_element) == element:
            # 《增删卜易》553、692 行。受制者不能一边无力、一边又作克伤用神的旁爻。
            kind = motion_kind(source, changed, source_element, BRANCH_ELEMENTS.get(changed),
                               month_branch, day_branch)
            if (not ji_change_disabled(kind, source_element, month_branch)
                    and not ji_restraint(kind, source, source_element, day_branch, active, month_branch)):
                opposed = True
        if source_element == element:
            moving_support = True
    if opposed:
        return "opposed"
    if branch and branch == day_branch:
        return "on_day"
    if _is_he(branch, day_branch):
        return "day_join"
    if day_element in SHENG_CYCLE and element in (day_element, SHENG_CYCLE[day_element]):
        return "day_support"
    if moving_support or moving_births_use(yao_lines, element, month_branch, day_branch):
        return "moving_support"
    if hidden_births_use(yao_lines, element, month_branch, day_branch):
        return "hidden_support"
    if line.get("is_moving") or line.get("huachu"):
        return "moving"
    if any(generating_lines(yao_lines, element, month_branch, day_branch, include_bound=True)):
        return "bound_support"
    return "unsupported"


def get_empty_branches(day_stem: str) -> list[str]:
    """获取当日旬空的地支。

    古籍出处：以日柱定旬首——甲乙同甲子旬、丙丁同甲戌旬、戊己同甲申旬、
    庚辛同甲午旬、壬癸同甲辰旬、癸末尾归甲寅旬。原实现用 stem_idx % 6 推旬首，
    除甲子日（idx=0）外全部错误；改为 stem_idx // 2 十干两两同旬。
    """
    if day_stem in XUN_KONG:
        return XUN_KONG[day_stem]
    # 天干两两同旬：甲乙→甲子旬(idx 0)，丙丁→甲戌旬(1)，戊己→甲申旬(2)，
    # 庚辛→甲午旬(3)，壬癸→甲辰旬(4)，癸末尾→甲寅旬(5 备用）
    try:
        stem_idx = STEMS.index(day_stem)
    except ValueError:
        return []
    xun_stems = ["甲子", "甲戌", "甲申", "甲午", "甲辰", "甲寅"]
    xun_idx = stem_idx // 2
    if xun_idx >= len(xun_stems):
        xun_idx = 0
    return XUN_KONG.get(xun_stems[xun_idx], [])


def element_strength_in_month(element: str, month_element: str) -> str:
    """
    五行在月建中的旺衰（旺相休囚死）。
    《黄金策》：旺者—临月建也，相者—月建生之也，
    休者—生月建也，囚者—克月建也，死者—月建克之也。
    """
    if element == month_element:
        return "旺"
    if SHENG_CYCLE.get(month_element) == element:
        return "相"
    if SHENG_CYCLE.get(element) == month_element:
        return "休"
    if KE_CYCLE.get(month_element) == element:
        return "死"
    if KE_CYCLE.get(element) == month_element:
        return "囚"
    return "未知"


def _twelve_growth_at_day(element: str, day_branch: str) -> str:
    """
    查询五行元素在日辰的十二长生阶段。

    Args:
        element: 五行（木/火/土/金/水）
        day_branch: 地支（子/丑/.../亥）

    Returns:
        十二长生阶段名称，如 "帝旺"、"临官" 等；未找到返回空字符串。
    """
    # 《增删卜易》933、935 行，伏神同用六爻土从水表。
    stage = get_twelve_growth_stage(element, day_branch)
    return stage[0] if stage else ""


def _evaluate_fu_cang_strength(fu_detail: dict, month_branch: str, day_branch: str, empty_branches: list = None, can_emerge=None) -> dict:
    """
    评估伏藏用神的旺衰。

    综合判断伏神的五行旺衰（月建+日辰）、飞伏关系、十二长生，
    得出 0-5 分的强度评分。

    Args:
        fu_detail: step2 中 _check_fu_cang 返回的字典，包含 results 列表
        month_branch: 月建地支
        day_branch: 日辰地支
        can_emerge: 伏神得出真实结构判据（缺陷 C 修复，2026-10-09）。调用方
            （step3）从 advanced_analysis.hidden_spirit_analysis 读取；
            旧版读的是 step2 的恒真占位，「不得出 -0.5 压制」永不可达。
            None＝无判据可依，不施加压制。

    Returns:
        {"score": float, "level": str, "analysis": str}
    """
    month_element = _branch_element(month_branch)
    day_element = _branch_element(day_branch)

    results = fu_detail.get("results", [])
    if not results:
        return {"score": 2.5, "level": "中和", "analysis": "伏藏信息不足，默认中和。"}

    # 取第一个伏神结果（通常只有一个）
    entry = results[0]
    fu_shen = entry.get("fu_shen", {})
    fei_shen = entry.get("fei_shen") or {}

    fu_element = fu_shen.get("element", "")
    fu_branch = fu_shen.get("branch", "")
    fu_relation = fu_shen.get("six_relation", "")
    fei_element = fei_shen.get("element", "")
    fei_branch = fei_shen.get("branch", "")
    if can_emerge is None:
        # step2 已不再写 can_emerge（旧为恒真占位）；无真实判据时按可出处理，
        # 与修复前的既有行为一致，不新增未经证实的压制。
        can_emerge = entry.get("can_emerge", True)

    if not fu_element:
        return {"score": 2.5, "level": "中和", "analysis": "伏神五行不明，默认中和。"}

    analysis_parts = []

    # ── 1. 月建旺衰 ──
    fu_month_strength = element_strength_in_month(fu_element, month_element)
    fu_month_score = strength_to_score(fu_month_strength)

    # ── 2. 日辰旺衰 ──
    fu_day_strength = element_strength_in_month(fu_element, day_element)
    fu_day_score = strength_to_score(fu_day_strength)

    # 基础分（月建为主 0.6，日辰为辅 0.4）
    base_score = fu_month_score * 0.6 + fu_day_score * 0.4

    analysis_parts.append(
        f"伏神五行{fu_element}，月建{month_branch}（{month_element}）→ {fu_month_strength}（{fu_month_score}分），"
        f"日辰{day_branch}（{day_element}）→ {fu_day_strength}（{fu_day_score}分），基础分{base_score:.2f}"
    )

    # ── 3. 十二长生修正 ──
    growth_stage = _twelve_growth_at_day(fu_element, day_branch)
    growth_modifier = _TWELVE_GROWTH_SCORE.get(growth_stage, 0.0)
    if growth_stage:
        if growth_modifier > 0:
            analysis_parts.append(f"伏神处于{growth_stage}（日辰十二长生），+{growth_modifier}")
        elif growth_modifier < 0:
            analysis_parts.append(f"伏神临{growth_stage}（日辰十二长生），{growth_modifier}")
        else:
            analysis_parts.append(f"伏神临{growth_stage}（日辰十二长生），无修正")
    effective_score = base_score + growth_modifier

    # ── 4. 飞伏关系修正 ──
    fu_fei_modifier = 0.0
    fu_fei_reason = ""

    if fei_element:
        # 伏神绝于飞神地支 → 伏神气绝难出（《卜筮正宗》十二长生绝地）；
        # 但日辰冲伏神者为"冲空则实/拔伏"，豁免（ZS003 子冲午得拔）。
        fei_growth = _twelve_growth_at_day(fu_element, fei_branch)
        day_chongs_fu = _is_chong(fu_branch, day_branch)
        if fei_growth == "绝" and not day_chongs_fu:
            fu_fei_modifier = -1.0
            fu_fei_reason = f"伏神{fu_element}绝于飞神{fei_branch}（{fei_growth}），伏神气绝难出，-1.0"
        #书源原词（《易隐》源L224逐字）：「伏克飞为出暴，飞克伏则伤身。伏生飞曰泄气，飞生伏而叨生。飞伏比和，则相助而吉也。」
        # 五态与引擎标签对应：伏克飞=出暴(已落,+0.8)／飞克伏=伤身(已落,-0.8)／伏生飞=泄气(已落,-0.3)／飞生伏=叨生(已落,+0.5)／比和=相助而吉(已落,+0.3)。
        # 2026-10-07 补注(OPT-yiin_dz-02)：四态语义引擎早已全部落地，缺的是《易隐》原词标签与出处挂靠，本轮仅补注记，判定值与权重零变更。
        elif SHENG_CYCLE.get(fei_element) == fu_element:  # 飞生伏
            fu_fei_modifier = 0.5
            fu_fei_reason = f"飞神{fei_element}生伏神{fu_element}（飞生伏），伏得出，+0.5"
        elif KE_CYCLE.get(fei_element) == fu_element:  # 飞克伏
            fu_fei_modifier = -0.8
            fu_fei_reason = f"飞神{fei_element}克伏神{fu_element}（飞克伏），伏难出，-0.8"
        elif fei_element == fu_element:  # 比和
            fu_fei_modifier = 0.3
            fu_fei_reason = f"飞{fu_element}伏{fu_element}比和，+0.3"
        elif SHENG_CYCLE.get(fu_element) == fei_element:  # 伏生飞（泄气）
            fu_fei_modifier = -0.3
            fu_fei_reason = f"伏神{fu_element}生飞神{fei_element}（伏泄气于飞），-0.3"
        elif KE_CYCLE.get(fu_element) == fei_element:
            # 伏克飞为出暴（伏神有力反克飞神，出暴主吉）
            fu_fei_modifier = 0.8
            fu_fei_reason = f"伏神{fu_element}克飞神{fei_element}（伏克飞为出暴），伏有力得出，+0.8"
        else:
            fu_fei_reason = f"伏神{fu_element}与飞神{fei_element}关系无显著生克，无修正"
    else:
        fu_fei_reason = "飞神缺失，无法判断飞伏关系"

    effective_score += fu_fei_modifier

    # ── 4b. 飞神旬空（飞空得出）── 伏神得出有力，且免于泄气之扣
    fei_branch_tmp = fei_branch or ""
    if empty_branches and fei_branch_tmp in empty_branches:
        effective_score += 1.0
        analysis_parts.append(f"飞神{fei_branch_tmp}旬空（飞空得出），伏神得出有力，+1.0")
    if fu_fei_reason:
        analysis_parts.append(fu_fei_reason)

    # ── 5. 能否得出 ──
    if not can_emerge:
        effective_score -= 0.5
        analysis_parts.append("伏神受压制难以得出，-0.5")

    # ── 伏藏压制修正 ──────────────────────────────────────────────────
    # 古籍:《增删卜易·用神伏藏章》"用神伏藏，纵月建日辰旺相，只论七成，
    #         盖为飞神所压，隐而不显，其力不能全伸"；
    #       《卜筮正宗·飞神伏神论》"伏神者，谓卦中之六亲不全，须借伏神，
    #         伏者，隐而不出，纵旺相必减二等"；
    #       《黄金策·千金赋》"伏神得日辰生旺，亦需乘时而出"——得出得时
    #         仅论得出与否，旺相仍需压制。
    # 语义: 伏藏用神不论飞伏生克关系，月日旺衰俱以「中和」为上限；
    #       「伏克飞为出暴」(fu_fei_modifier=+0.8) 仍属伏藏，不得直断旺相；
    #       压制上限 3.4 恰落于「中和」上界(2.5–3.5), 合古籍「减二等」之义。
    effective_score = min(effective_score, 3.4)
    analysis_parts.append("伏藏隐而不显，力不能全伸，压制至多为中和(≤3.4)")

    # 上下限
    effective_score = max(0.5, min(5.0, effective_score))

    # ── 旺衰定性 ──
    if effective_score >= 4.5:
        strength_level = "极旺"
    elif effective_score >= 3.5:
        strength_level = "旺"
    elif effective_score >= 2.5:
        strength_level = "中和"
    elif effective_score >= 1.5:
        strength_level = "偏弱"
    elif effective_score >= 0.8:
        strength_level = "弱"
    else:
        strength_level = "极弱"

    # 构建分析文本
    fei_desc = f"飞神{fei_branch}（{fei_element}）" if fei_branch else "飞神不明"
    fu_desc = f"{fu_relation}伏于{fu_branch}（{fu_element}）"
    analysis = f"用神伏藏（{fu_desc}），{fei_desc}。{'；'.join(analysis_parts)}。综合评分：{effective_score:.2f}（{strength_level}）。"

    return {
        "score": round(effective_score, 2),
        "level": strength_level,
        "analysis": analysis,
    }


def strength_to_score(strength: str) -> int:
    """旺相休囚死到数字分值"""
    return {"旺": 5, "相": 4, "休": 3, "囚": 2, "死": 1, "未知": 0}.get(strength, 0)


def _combined_strength(element: str, month_element: str, day_element: str) -> str:
    """月建、日辰两处旺衰同权累加后分档：旺/相/中和/偏弱/衰。

    effects 与古典增强以此记录综合强弱。step3 和古典增强只在 static_day_clash
    判明旺相暗动后才据此分配暗动力量，合分不能把日破改判为暗动。
    """
    total = (strength_to_score(element_strength_in_month(element, month_element))
             + strength_to_score(element_strength_in_month(element, day_element)))
    if total >= 9:
        return "旺"
    if total >= 7:
        return "相"
    if total >= 5:
        return "中和"
    if total >= 3:
        return "偏弱"
    return "衰"


def get_twelve_growth_stage(element: str, day_branch: str) -> tuple:
    """
    获取某五行元素在指定日支的十二长生阶段。
    返回 (stage_name, index) 或 None
    """
    table = TWELVE_GROWTH_TABLES.get(element)
    if table is None:
        return None
    try:
        idx = table.index(day_branch)
        return TWELVE_GROWTH_STAGES[idx], idx
    except ValueError:
        return None


def get_changed_hexagram_branch(changed_hex_name: str, position: int) -> str | None:
    """
    获取变卦中指定位置(1-6)的地支。
    position: 1=初爻(bottom), ..., 6=上爻(top)
    """
    if changed_hex_name is None:
        return None
    trigrams = HEXAGRAM_TRIGRAMS.get(changed_hex_name)
    if trigrams is None:
        return None
    upper_name, lower_name = trigrams
    if position <= 3:
        return NAJIA_BRANCHES[lower_name]["inner"][position - 1]
    else:
        return NAJIA_BRANCHES[upper_name]["outer"][position - 4]


def get_palace_first_hexagram(palace_name: str) -> str:
    """获取八宫首卦名称。兼容 "艮" 与 "艮宫" 两种写法（内核表以裸宫名为键）。"""
    palace_data = EIGHT_PALACES.get(palace_of_key(palace_name))
    if palace_data:
        return palace_data["order"][0][0]
    return ""


def safe_get(result: dict, *keys, default=None):
    """安全地从嵌套字典中获取值"""
    current = result
    for key in keys:
        if isinstance(current, dict):
            current = current.get(key, default)
        else:
            return default
    return current
