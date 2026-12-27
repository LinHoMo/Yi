# -*- coding: utf-8 -*-
"""用神病药与盘面星煞 —— 机械结构化，无吉凶成段断语（AGENTS 铁律一）。

病药（《增删卜易》通行口径，子平/六爻皆用「有病有药」思路）：
  病：休囚死、旬空、月破、受日月克、伏藏受压、入墓
  药：原神动来生、日月生扶、冲空填实、冲开墓库、飞神受制出伏
星煞：安星自 core.shensha（原在 core.ming_tables，2026-09-29 按「命卜两科共用」拆出），
  是否临爻由本模块比对后挂到爻位。

病药思想出处溯源（OPT-shenfeng_tongkao_dz-05，2026-10-07 补注，**不改动判定**）：
  本模块头部原仅称《增删卜易》单一书源。《神峰通考》给出「病」「药」二字的
  逐字定义与命理地位，bazi/data/sources/shenfeng_tongkao_dz.dz.txt L40：
    「何以为之病？原八字中原所害之神也；何以为之药？如八字原有所害之字，
      而得一字以去之谓了，如朱子所谓各因其病而药之也。故书云：
      “有病方为贵，无伤不是奇；格中如去病，财禄两相随。”
      命书万卷，则四名为之括要。」
  ——「有病方为贵，无伤不是奇」即本模块病/药二分的**书源原句**（此前只作
  「有病有药」泛称而未溯及此句）。故本段为**双书源**：病药机制取《增删卜易》
  通行口径（机械可复算），病药**命名与命理地位**取《神峰通考》L40。
  该书对本项目采「先中和后病药」路径有批判性立场（见本书解读档 §四），
  故只取其定义句与出处，**不取其「病药重于财官」的取舍**。
"""
from __future__ import annotations

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from kernel_path import disc_path, load_data_json

_CORE = disc_path("core")
if str(_CORE) not in sys.path:
    sys.path.insert(0, str(_CORE))

from yishu_core.shensha import shensha_at_branches  # noqa: E402
from yishu_core.relations import RELATION_KE_WO, RELATION_SHENG_WO, wuxing_relation  # noqa: E402
BING_YAO_LABELS = load_data_json('rules', 'domain', 'verdict_texts.json', required=('bing_yao_labels',))['bing_yao_labels']


_WEAK_LEVELS = {"极弱", "弱", "偏弱", "休囚", "囚", "死"}
_STRONG_LEVELS = {"旺", "极旺"}


def evaluate_bing_yao(step2: dict, step3: dict, step5: dict | None = None) -> dict:
    """从 step2/step3 汇总用神「病」与「药」。

    返回 {illness: [{code, label, basis}], medicine: [...], has_illness: bool, has_medicine: bool}
    """
    illness: list[dict] = []
    medicine: list[dict] = []

    level = str((step3 or {}).get("strength_level") or "")
    is_empty = bool((step3 or {}).get("is_empty"))
    # 《增删卜易》692、708 行。月冲仍在盘面，主链判定临日全解时不再列作待补项。
    is_month_break = bool((step3 or {}).get("is_month_break")) and step3.get("month_break_modifier") != 1.0
    has_fu = bool((step2 or {}).get("has_fu_cang"))
    yuan = (step2 or {}).get("yuan_shen") or {}
    yuan_pos = yuan.get("positions") or []
    yuan_moving = any(isinstance(p, dict) and p.get("is_moving") for p in yuan_pos)

    ug_branch = str((step3 or {}).get("use_god_branch") or "")
    ug_element = str((step3 or {}).get("use_god_element") or "")
    month_el = str((step3 or {}).get("month_element") or "")
    day_el = str((step3 or {}).get("day_element") or "")

    def add_environment(target: list, code: str, relation: str) -> None:
        matches = [(name, element) for name, element in (("月", month_el), ("日", day_el))
                   if wuxing_relation(ug_element, element) == relation]
        if matches:
            label = BING_YAO_LABELS[code]
            source = "日月" if len(matches) == 2 else matches[0][0]
            details = "、".join(name + element for name, element in matches)
            target.append({"code": code, "label": label["label"].format(source=source),
                           "basis": label["basis"].format(details=details, element=ug_element)})

    if level in _WEAK_LEVELS:
        illness.append({"code": "weak", "label": BING_YAO_LABELS["weak"]["label"], "basis": BING_YAO_LABELS["weak"]["basis"].format(level=level)})
    if is_empty:
        illness.append({"code": "void", "label": BING_YAO_LABELS["void"]["label"], "basis": BING_YAO_LABELS["void"]["basis"]})
    if is_month_break:
        illness.append({"code": "month_break", "label": BING_YAO_LABELS["month_break"]["label"], "basis": BING_YAO_LABELS["month_break"]["basis"]})
    if has_fu:
        illness.append({"code": "hidden", "label": BING_YAO_LABELS["hidden"]["label"], "basis": BING_YAO_LABELS["hidden"]["basis"]})
    add_environment(illness, "controlled", RELATION_KE_WO)

    if level in _STRONG_LEVELS:
        medicine.append({"code": "strong_root", "label": BING_YAO_LABELS["strong_root"]["label"], "basis": BING_YAO_LABELS["strong_root"]["basis"].format(level=level)})
    add_environment(medicine, "day_month_sheng", RELATION_SHENG_WO)
    if yuan_moving and (step3 or {}).get("moving_births_use", True):
        medicine.append({"code": "yuan_moving", "label": BING_YAO_LABELS["yuan_moving"]["label"], "basis": BING_YAO_LABELS["yuan_moving"]["basis"]})
    elif (step3 or {}).get("hidden_births_use"):
        medicine.append({"code": "yuan_hidden", **BING_YAO_LABELS["yuan_hidden"]})
    elif yuan_pos and not yuan_moving and not (step3 or {}).get("month_break_unsupported"):
        medicine.append({"code": "yuan_present", "label": BING_YAO_LABELS["yuan_present"]["label"], "basis": BING_YAO_LABELS["yuan_present"]["basis"]})
    if is_empty and ug_branch:
        medicine.append({"code": "fill_void", "label": BING_YAO_LABELS["fill_void"]["label"], "basis": BING_YAO_LABELS["fill_void"]["basis"].format(ug_branch=ug_branch)})
    if has_fu and not step3.get("month_break_unsupported"):
        medicine.append({"code": "out_of_hiding", "label": BING_YAO_LABELS["out_of_hiding"]["label"], "basis": BING_YAO_LABELS["out_of_hiding"]["basis"]})
    if is_month_break and ug_branch and step3.get("month_break_recoverable"):
        medicine.append({"code": "heal_break", "label": BING_YAO_LABELS["heal_break"]["label"], "basis": BING_YAO_LABELS["heal_break"]["basis"]})

    return {
        "illness": illness,
        "medicine": medicine,
        "has_illness": bool(illness),
        "has_medicine": bool(medicine),
        "illness_codes": [x["code"] for x in illness],
        "medicine_codes": [x["code"] for x in medicine],
        "basis": "《增删卜易》有病取药；本模块只做结构化识别，吉凶仍由 step5 综合",
    }


def attach_shensha(chart_result: dict, step3: dict | None = None) -> dict:
    """把常见神煞挂到卦中爻位/日月。纯安星，无吉凶措辞。"""
    dt = (chart_result or {}).get("divination_time") or {}
    day_stem = str(dt.get("day_stem") or "")
    day_branch = str(dt.get("day_branch") or "")
    year_stem = str(dt.get("year_stem") or "")
    year_branch = str(dt.get("year_branch") or "")
    # chart 输出为合写干支（如「癸卯」）
    if not day_stem and dt.get("day_stem_branch"):
        pair = str(dt["day_stem_branch"])
        day_stem, day_branch = pair[0], pair[1:]
    if not year_stem and dt.get("year_stem_branch"):
        pair = str(dt["year_stem_branch"])
        year_stem, year_branch = pair[0], pair[1:]
    if len(day_stem) == 2:
        day_branch = day_stem[1:]
        day_stem = day_stem[0]
    if len(year_stem) == 2:
        year_branch = year_stem[1:]
        year_stem = year_stem[0]
    if not day_stem and not day_branch:
        return {"shensha": [], "shensha_note": "缺日柱，未安星",
            "shensha_policy": "旁参不进主分（《卜筮正宗》辟星煞之谬；《增删卜易》删星煞）"}

    stars = shensha_at_branches(day_stem, day_branch, year_stem or None, year_branch or None)
    oh = (chart_result or {}).get("original_hexagram") or {}
    lines = oh.get("yao_lines") or []
    branch_to_lines: dict[str, list[str]] = {}
    for ln in lines:
        b = str(ln.get("earthly_branch") or "")
        if b:
            branch_to_lines.setdefault(b, []).append(str(ln.get("name") or ln.get("position") or ""))

    hit: list[dict] = []
    for s in stars:
        targets = s.get("target_branches") or []
        on_lines = []
        for b in targets:
            on_lines.extend(branch_to_lines.get(b, []))
        hit.append({
            "name": s["name"],
            "target_branches": targets,
            "basis": s.get("basis", ""),
            "on_lines": on_lines,
            "on_day": day_branch in targets,
        })
    return {
        "shensha": hit,
        "day_stem": day_stem,
        "day_branch": day_branch,
        "basis": "core.shensha 安星；是否吉凶由 narrate 按语境表述，不在此断",
    }
