# -*- coding: utf-8 -*-
"""命·正文（narrate 段）—— 叙述机械因子；禁止命运断言。"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

CORE = Path(__file__).resolve().parents[1] / "core"
if str(CORE) not in sys.path:
    sys.path.insert(0, str(CORE))

from bazi_factors.rule_trace import (  # noqa: E402
    is_wealth_candidate, question_focus, reviewed_rules, tiaohou_lookup, wealth_support_note,
)
from input_normalize import question_year_range, question_years  # noqa: E402
from _bazi_cli import _OnceAction, _fail  # noqa: E402
from yishu_core.runtime import force_utf8_stdio  # noqa: E402
from yishu_core.symbols import EARTHLY_BRANCHES  # noqa: E402

_DATA = Path(__file__).resolve().parent.parent / "data"
# 第五百三十九批：交付边界声明外置到 data/*.json（AGENTS.md §一.1 / §三），
# 与六爻 narrative_templates.json#narrate_shell 同一形状。**逐字照搬，不改措辞**——
# 本批是「字面量归位」不是「文案改写」，故 narrate 输出与 golden 措辞指纹不变。
_NARRATIVE_TEMPLATES = json.loads(
    (_DATA / "narrative_templates.json").read_text(encoding="utf-8"))
_ANSWER = _NARRATIVE_TEMPLATES["question_answer"]
_BOUNDARY_LINES = _NARRATIVE_TEMPLATES["narrate_shell"]["boundary_lines"]
_SECTION_LABELS = _NARRATIVE_TEMPLATES["section_labels"]  # 540 批：纯静态段落标签外置
_STATUS_TPL = _NARRATIVE_TEMPLATES["input_status"]  # 阶段 B：输入限制/警告文案外置
_VERDICTS = json.loads((_DATA / "verdicts.json").read_text(encoding="utf-8"))
_TIAO_HOU_QUOTES = json.loads((_DATA / "tiaohou_quotes.json").read_text(encoding="utf-8"))
_DTS = json.loads((_DATA / "ditian_sui.json").read_text(encoding="utf-8"))
# 十神取象旁证素材（OPT-qianli_minggao_dz-03）：**仅本 narrate 层可读**，
# analyze/chart/pattern 不得 import（铁律一：象数解读不归机械推演）。
_LIUSHEN_IMAGE = json.loads((_DATA / "liushen_image.json").read_text(encoding="utf-8"))
# 十神作用枚举旁证素材（OPT-qianli_minggao_dz-02）：与 liushen_image 同一口径——
# **仅本 narrate 层可读**，不进 analyze/chart/pattern，不参与任何评分（铁律一/三）。
_SHI_SHEN_ACTIONS_DOC = json.loads(
    (_DATA / "shi_shen_actions.json").read_text(encoding="utf-8"))
_SHI_SHEN_ACTIONS = _SHI_SHEN_ACTIONS_DOC["shi_shen_actions"]
# 正月建寅：月序表由内核地支序旋转得到，不另抄一份（SKILL.md 唯一真值源）。
_BRANCH_FROM_YIN = EARTHLY_BRANCHES[2:] + EARTHLY_BRANCHES[:2]
_MONTH_ORDINAL = dict(zip(_BRANCH_FROM_YIN, range(1, 13)))
# 纳音取象旁证素材（《五行精纪》纳音性质名）：**仅本 narrate 层可读**，
# analyze/chart/pattern 不得 import（铁律一：象数解读不归机械推演）。
# ⚡ 接线状态：已落地（2026-10-09f）。展示为"物性标签旁证"，**不计格、不评分**，
# 与子平格局层并列输出（engine 为体、纳音性质名为物性标签扩展，并行不混用）。
_NAYIN_QUXIANG = json.loads((_DATA / "nayin_quxiang.json").read_text(encoding="utf-8"))
_NAYIN_QUXIANG_MAP = _NAYIN_QUXIANG.get("纳音性质", {})


def _dts_chapter(name: str) -> dict:
    return (_DTS.get("chapters") or {}).get(name) or {}


def _dts_verse(name: str) -> str:
    """《滴天髓》某章原文（逐字，不改写）。"""
    ch = _dts_chapter(name)
    return "".join(ch.get("verse") or [])


def _dts_block(name: str, label: str) -> list[str]:
    """《滴天髓》某章原文 + 注文（逐字），返回引用块行。"""
    ch = _dts_chapter(name)
    if not ch.get("verse"):
        return []
    out = [f"> **{label}**（《滴天髓》·{name}）：{''.join(ch['verse'])}"]
    for note in ch.get("notes") or []:
        out.append(f"> 　{note}")
    return out


def _dts_line(name: str, label: str) -> list[str]:
    """《滴天髓》某章原文（逐字，只取原文；注文过长时不入报告）。"""
    ch = _dts_chapter(name)
    if not ch.get("verse"):
        return []
    return [f"> **{label}**（《滴天髓》·{name}）：{''.join(ch['verse'])}"]


def _day_stem_block(a: dict) -> list[str]:
    """日主本气体性：《滴天髓》天干論逐字（十日干各一条原文 + 注）。"""
    s = a.get("chart_summary") or {}
    day = str((s.get("四柱") or {}).get("day") or "")
    stem = day[0] if day else ""
    e = (_DTS.get("day_stem") or {}).get(stem)
    if not e:
        return []
    out = [f"**日主体性**（《滴天髓》天干論·{stem}）：{''.join(e.get('verse') or [])}"]
    for note in e.get("notes") or []:
        out.append(f"> 　{note}")
    return out


def _cong_hua_block(pattern: str) -> list[str]:
    """从格／化格：《滴天髓》從化論真、假两段逐字原文。"""
    if not pattern.startswith(("从", "化")):
        return []
    zhen = _dts_verse("從化論－真")
    jia = _dts_verse("從化論－假")
    if not (zhen or jia):
        return []
    return [f"**从化所本**（《滴天髓》從化論）：真——「{zhen}」；假——「{jia}」。"]


def _zhuan_wang_block(from_kind: str) -> list[str]:
    """五行专旺五格（《千里命稿》外格）书证：曲直／炎上／稼穑／从革／润下。

    专旺判据在 `strength.from_kind`（396 批单列门），与 `conclusion.pattern`（如月刃格）
    是两条轴——叙述默认只印 pattern，专旺性质成了「算出来了但看不到」（EVAL-PLAN §六）。
    本块按 from_kind 补印《千里命稿》外格书证，只出书源句、不批吉凶（铁律三）。
    """
    _ZW = {"曲直": "mu", "炎上": "huo", "稼穑": "tu", "从革": "jin", "润下": "shui"}
    key = _ZW.get(from_kind)
    if not key:
        return []
    cg = _VERDICTS.get("从格引文") or {}
    q = cg.get(f"zhuan_wang_{key}") or ""
    if not q:
        return []
    return [f"> **{from_kind}格所本**（《千里命稿·外格·{from_kind}格之构成》）：「{q}」"]


def _geju_line(pattern: str) -> str:
    """格局名 → 《子平真诠》引文行（查 data/verdicts.json；建禄格走「不适用」口径）。"""
    if not pattern:
        return ""
    for side, info in (_VERDICTS.get("格局顺逆") or {}).items():
        if pattern in (info.get("covers") or []):
            tg = _VERDICTS.get("格局提纲") or {}
            return (f"**格局所本**（{tg.get('所本')}）：「{tg.get('text')}」；"
                    f"{pattern}属{side}——「{info.get('text')}」（{info.get('所本')}）。")
    na = (_VERDICTS.get("不适用") or {}).get(pattern)
    if na:
        return f"**格局口径**：{na}"
    cong = _VERDICTS.get("从格引文") or {}
    if cong and pattern.startswith("从"):
        head = (f"**从格所本**：「{cong.get('verse')}」（{cong.get('verse_source')}）"
                f"{cong.get('verse_note') or ''}。")
        # 《三命通会》从煞/从财书源句（OPT-sanming_tonghui_dz-03）：按格局名分流补一句，
        # 与上方《滴天髓》引文并列，不替换。只出书源句，不作吉凶断言（铁律三）。
        extra = ""
        if pattern.startswith("从官杀") or pattern.startswith("从煞"):
            extra = cong.get("cong_sha_sanming") or {}
        elif pattern.startswith("从财"):
            extra = cong.get("cong_cai_sanming") or {}
        if isinstance(extra, dict) and extra.get("verse_quote"):
            head += (f"《三命通会》另立从煞/从财一节：「{extra['verse_quote']}」"
                     f"（{extra.get('locator') or ''}）。")
        return head
    return ""


def _kanming_block() -> list[str]:
    r"""《三命通会》看命总纲方法论引文（OPT-sanming_tonghui_dz-04）。

    只说明「引擎为什么这样取」（月令为命、神煞以五行为本），
    是方法论登记，**不是判据、不进任何评分**（SKILL.md 铁律一）。

    排版约束：① 引文一律用「」包成独立分句，且出处括注以 `（《…` 开头、行号置括注内
    ——历史上 tools/verdict_audit.py 的 NON_VERDICT ① 以「（《」开头豁免出处标注行
    （与 `_dts_line`／`_geju_line` 的 `**X所本**（《书名》…）：「原文」` 同款排版），
    且若行号紧贴引文尾会被并进同一句误判成「未外置断语」。② 引文本体在
    `data/verdicts.json#看命口诀`，属已外置。
    """
    km = _VERDICTS.get("看命口诀") or {}
    out = []
    for label in ("月令为命", "神煞以五行为本"):
        e = km.get(label) or {}
        q = e.get("full_quote") or e.get("quote") or ""
        if not q:
            continue
        loc = (e.get("locator") or "").split(":")[-1]
        out.append(f"> **看命所本**（《三命通会》{loc} 行·{label}）：「{q}」")
    return out


def _tiaohou_quote(a: dict) -> dict | None:
    """调候原文引文（月建×日主 → data/tiaohou_quotes.json 查引文）。"""
    pillars = (a.get("chart_summary") or {}).get("四柱") or {}
    month_gz = str(pillars.get("month") or "")
    day_gz = str(pillars.get("day") or "")
    if len(month_gz) < 2 or not day_gz:
        return None
    n = _MONTH_ORDINAL.get(month_gz[1])
    return _TIAO_HOU_QUOTES.get(f"{n}{day_gz[0]}") if n else None


def _pillar_detail(a: dict) -> list[str]:
    """四柱十神 + 四柱藏干（定义式机械量，不批吉凶）。

    十神按日主对其他三干起（日主自身记作「日主」而非比肩，避免读者把
    「比肩」误读成「命里比肩多」）；藏干取该支所藏，本气在前。
    """
    pil = a.get("pillars") or (a.get("chart_summary") or {}).get("四柱") or {}
    fac = a.get("factors") or {}
    if not pil:
        return []
    rows = []
    for key, cn in (("year", "年"), ("month", "月"), ("day", "日"), ("hour", "时")):
        p = pil.get(key) or {}
        gz = p.get("ganzhi") or "—"
        if key == "day":
            tg = "日主"
        else:
            tg = p.get("ten_god") or (fac.get(key) or {}).get("stem_ten_god") or "—"
        hs = (fac.get(key) or {}).get("hidden_stems") or []
        rows.append(f"- {cn}柱 {gz}：干十神={tg}；支藏干={'、'.join(str(h) for h in hs) or '—'}")
    return ["**四柱十神与四柱藏干**（定义式机械量，不批吉凶）："] + rows


def _gong_text(gong) -> str:
    """命宫/身宫在内核是 {branch, ganzhi, nayin} 结构体，报告里不能直接印 dict。"""
    if not gong:
        return "—"
    if isinstance(gong, str):
        return gong
    gz = gong.get("ganzhi") or gong.get("branch") or ""
    nayin = gong.get("nayin") or ""
    if gz and nayin:
        return f"{gz}（纳音{nayin}）"
    return gz or "—"


def _status(a: dict) -> dict:
    return a.get("input_status") or {}


def _limits(a: dict) -> list[str]:
    return list(_status(a).get("limits") or [])


def _limit_lines(limits: list[str]) -> list[str]:
    """按 limits 码装配缩限段行；措辞全部取自模板，代码不造断语。"""
    out = ["**输入限制**："]
    for code in limits:
        out.append(f"- {_STATUS_TPL['limits_text'].get(code, code)}")
    return out


def boundary_lines(a: dict) -> list[str]:
    """同一交节的年、月两组候选按先后并列，不能拼出一张确定盘。"""
    rows = (a.get("conclusion") or {}).get("candidates") or []
    lines = []
    names = {"year": "年柱", "month": "月柱"}
    for row in rows:
        pair = row.get("candidates") or {}
        before = (pair.get("before") or {}).get("ganzhi")
        after = (pair.get("after") or {}).get("ganzhi")
        if before and after:
            label = names.get(row.get("kind"), "干支")
            lines.append(f"{label}候选：{row.get('term')}前 {before}，交节后 {after}"
                         f"（交节时刻 {row.get('instant')}，北京时）。")
    return lines


def report_years(a: dict) -> list[dict]:
    """旧四柱盘可能保存了占位纪元，重放时只展示有日期锚点的年份。"""
    if (a.get("birth") or {}).get("datetime_source") == "ganzhi":
        return []
    segments = (a.get("question_calendar") or {}).get("segments")
    if segments:
        return list({s["year"]: {"year": s["year"], "ganzhi": s["year_ganzhi"],
                                "ten_god": s["year_ten_god"]} for s in segments}.values())
    return (a.get("conclusion") or {}).get("liunian") or []


def report_clashes(a: dict):
    clashes = a.get("tian_ke_di_chong") or []
    if (a.get("birth") or {}).get("datetime_source") != "ganzhi":
        return clashes
    # 占位流年派生项没有公历依据，保留能从月柱确定的运序项。
    if isinstance(clashes, dict):
        clashes = [row for side in ("天克", "地冲") for row in clashes.get(side) or []]
    return [row for row in clashes if isinstance(row, dict) and row.get("kind") == "dayun"]


def _calendar_lines(calendar: dict) -> list[str]:
    """每行沿用分析保存的交界和同期运，不从运行时年表重推。"""
    rows = calendar["segments"]
    months = calendar["months"]
    if months:
        label = "所问月份按公历分段，交节前后以具体日期为准"
    else:
        label = calendar["date"] + (" " + calendar["time"] + " 这一分钟" if calendar["time"] else " 当天")
    lines = [label + "（北京时，含起点、不含终点）。"]
    states = {"unknown": "大运未定", "before": "尚未起运", "after": "超出已排大运"}
    for row in rows:
        changes = [row["term"]] if row["term"] else []
        if row["transition"]:
            changes.append("交运" if row["dayun"] else "已排运段结束")
        change = "（" + "、".join(changes) + "）" if changes else ""
        run = "大运" + row["dayun"] if row["dayun"] else states[row["run_state"]]
        start, stop = (row[k].replace("T", " ") for k in ("start", "stop"))
        if start[:10] == stop[:10]:
            stop = stop[11:]
        lines.append(f"{start}{change} 至 {stop}，{row['year']} 流年{row['year_ganzhi']}"
                     f"（年干{row['year_ten_god']}），流月{row['month_ganzhi']}"
                     f"（月干{row['month_ten_god']}），{run}。")
    if any(r["approximate"] for r in rows):
        lines.append("部分交界采用近似节气时刻，临界处需复核。")
    lines.append("十神均以日主为参照。分段只说明岁运关系，不能据此确定事件发生的时间。")
    return lines


def _year_lines(a: dict) -> list[str]:
    calendar = a.get("question_calendar") or {}
    if calendar.get("segments"):
        return _calendar_lines(calendar)
    con = a.get("conclusion") or {}
    years = report_years(a)
    if len(years) != 1:
        return []
    y = years[0]
    lines = [f"{y['year']} 流年（立春起）：{y['ganzhi']}，年干相对日主为{y['ten_god']}。"]
    if y.get("stem_branch_relation"):
        stem, branch = y["ganzhi"]
        lines.append(f"全年合看岁干{stem}（{y['roles'][0]}）和岁支{branch}（{y['roles'][1]}），"
                     f"{y['stem_branch_relation']}。")
        if y["use_relations"]:
            use = "、".join(a["strength"]["pattern_use"])
            lines.append(f"格局用神取{use}（{y['use_element']}），" + "，".join(y["use_relations"]) + "。")
        else:
            lines.append("格局用神待定，暂时只能核对干支关系。")
        natal = [item["text"] for item in y["natal_relations"]]
        lines.append("原局与流年：" + ("、".join(natal) or "未见原局克、合岁干或岁支") + "。")
    runs = {row["index"]: row for row in a.get("dayun") or []}
    matches = con.get("dayun_liunian") or []
    if runs and not matches:
        lines.append("该流年不在已排的大运区间内。")
    if len(matches) > 1:
        lines.append("这一流年中途交运，需按交运日期分段看。")
    for match in matches:
        run = runs[match["dayun_index"]]
        text = f"同期大运：{run['ganzhi']}（自 {run['start_datetime'][:10]} 起）"
        if y.get("stem_branch_relation"):
            direct = [r["text"] for r in match["relations"] if r["scope"] == "run_year"]
            indirect = [r["text"] for r in match["relations"] if r["scope"] == "run_natal"]
            lines.append(text + ("，" + "、".join(direct) if direct else "") + "。")
            if indirect:
                lines.append("再看这步运怎样影响原局中与流年有克合的字：" + "、".join(indirect) + "。")
            continue
        # 摘要中的十神一律以日主为参照。岁干相对运干的十神留在结构明细里。
        facts = [r["text"].split("——")[0].replace("=", "为") for r in match["relations"]
                 if r["kind"] != "ten_god_stem"]
        relations = "、".join(facts[:2])
        lines.append(text + (f"，{relations}" if relations else "") + "。")
    for item in a.get("liunian_ming_yindong") or []:
        if item["year"] == y["year"] and item.get("relations"):
            lines.append("对照命局：" + "、".join(r["text"] for r in item["relations"][:2]) + "。")
    if y.get("stem_branch_relation"):
        lines.append("地支按本气看。是否真能克去、合住或解救，还要看位置和力量，不能直接定吉凶。")
    elif matches:
        lines.append("不能单凭一项相合或相克定吉凶。")
    return lines


def _topics(a: dict) -> set[str]:
    q = question_focus(a.get("question") or "")
    topics = {
        "run": "大运|起运|交运|行运|岁运",
        "year": "流年|流月|岁运",
        "pattern": "格局|取格|成格|破格|从格|化格|什么格|建禄|月刃格",
        "strength": "身强|身弱|身旺|强弱|日主.{0,4}[强弱旺衰]|日元.{0,4}[强弱旺衰]|八字.{0,4}[强弱旺衰]|旺衰|身.{0,2}偏[强弱旺]",
        "use": "用神|调候|扶抑|喜忌|喜用|忌神",
        "pillar": "十神|藏干|六亲",
        "family": "宫位|六亲|父母|配偶|子女|婚姻|感情|夫妻|家庭|结婚|恋爱|伴侣|姻缘|正缘",
        "work": "事业|工作|升职|职业|岗位|换岗|跳槽|创业|考公|求职|晋升",
        "health": "治疗|病情|健康|手术|体质|疾病",
        "elements": "五行|缺金|缺木|缺水|缺火|缺土|缺什么",
        "character": "性格|性情|个性",
        "empty": "空亡|旬空",
        "money": "财运|财星|正财|偏财|收入|理财|投资|赚钱",
        "ten_god": "印星|印绶|正印|偏印|官杀|官星|七杀|正官|食神|伤官|食伤|比肩|劫财|比劫",
        "xiaoyun": "小运",
        "shensha": "神煞|贵人|桃花|驿马|文昌|将星|华盖|羊刃|禄神|金舆",
        "gong": "命宫|身宫",
        "taiyuan": "胎元",
        "nayin": "纳音",
    }
    selected = {name for name, terms in topics.items() if re.search(terms, q)}
    if (len((a.get("conclusion") or {}).get("liunian") or []) == 1
            or question_years(q) or question_year_range(q)):
        selected.add("year")
    return selected


def _used_child_rule(a: dict) -> bool:
    """旧档即使出现从儿标签，也可能只用过普通扶抑。"""
    if (a.get("strength") or {}).get("from_kind") == "从财":
        return False
    return any(step.get("rule_id") in ("ming.cong_ge", "ming.cong_er_use") and step.get("domain") == "use"
               for step in a.get("rule_trace") or [])


def wealth_candidate_strength(a: dict) -> dict:
    """旧档缺口径时只认完整标签，千里专题不借用默认口径。"""
    sp = a.get("strength") or {}
    if ((a.get("profile") or {}).get("id") not in (None, "bazi.profile.engine_default")
            or "pattern_use" in sp or not is_wealth_candidate(sp)):
        return {}
    return sp


def wealth_use_lines(a: dict, *, run_only: bool = False) -> list[str]:
    """分列已判正格与从财备参。大运只读当时已筛的结果。"""
    sp = wealth_candidate_strength(a)
    if not sp:
        return []
    support = wealth_support_note(sp)
    lines = [support] if support else []
    if run_only:
        step = next((row for row in a.get("rule_trace") or []
                     if row.get("domain") == "run" and row.get("rule_id") == "ming.dayun_yindong"), {})
        if step.get("use_scope") == "regular_only" and isinstance(step.get("linked_dayun"), list):
            lines.append(step["result"] + "。真从财仅为备参，若成立须另核取用。")
        else:
            lines.append("这里只列运序，正格扶抑的喜用不能直接用于真从财。")
        return lines
    con = a.get("conclusion") or {}
    lines.append(_ANSWER["wealth_regular"].format(
        useful="、".join(con.get("useful_gods") or []) or "未定",
        taboo="、".join(con.get("taboo_gods") or []) or "未列"))
    if support:
        lines.append("真从财在本盘仅作备参。须先核印局能否扶身，再看财势是否足以成格。"
                     "参见《滴天髓阐微》从象第4906行。")
    else:
        lines.append(_ANSWER["wealth_follow"])
    return lines


def _seasonal_reason(a: dict) -> str:
    """优先级追问只复述本盘已挂接、且仍与现行索引一致的调候释义。"""
    lookup = tiaohou_lookup(a)
    if not lookup:
        return ""
    for step in a.get("rule_trace") or []:
        if step.get("rule_id") != "ming.tiaohou" or step.get("lookup") != lookup:
            continue
        for entry in reviewed_rules().get("ming.tiaohou", []):
            if entry.get("lookup") == lookup and entry in (step.get("evidence") or []):
                return entry["summary"]
    return ""


def _review_steps(a: dict) -> dict:
    """显式对照按存档展示，自动提示逐项核验两侧的原有依据。"""
    other = a.get("profile_comparison") or {}
    steps = {s["step"]: s for s in other.get("steps") or []}
    if not other.get("auto_review"):
        return steps
    current = reviewed_rules()

    def supported(reading, rule, domain, value):
        return any(s.get("rule_id") == rule and s.get("domain") == domain and s.get("condition")
                   and s.get("result") and (value is None or s["result"] == value)
                   and any(e in current.get(rule, []) for e in s.get("evidence") or [])
                   for s in reading.get("rule_trace") or [])

    valid = {}
    strength = steps.get("日主强弱")
    if (strength and strength.get("status") == "不同"
            and {strength.get("primary"), strength.get("secondary")} == {"偏旺", "偏弱"}
            and supported(a, "ming.strength", "strength", strength["primary"])
            and supported(other, "qianli.strength", "strength", strength["secondary"])):
        valid["日主强弱"] = strength
    runs = a.get("dayun") or []
    run = steps.get("所问运段") or {}
    if (run.get("status") == "不同" and run.get("primary") and run.get("secondary")
            and run["primary"] != run["secondary"]
            and runs and supported(a, "ming.dayun", "run", runs[0].get("start_datetime"))
            and supported(other, "qianli.start", "run", None)):
        valid["所问运段"] = steps["所问运段"]
    return valid


def comparison_lines(a: dict, steps: dict | None = None) -> list[str]:
    """只复述同一分析内已记录的两侧判断与条件，未定不作反证。"""
    other = a.get("profile_comparison") or {}
    if steps is None:
        steps = _review_steps(a)
    strength = steps.get("日主强弱")
    tpl = _ANSWER["strength_review"]
    lines = []
    if strength and strength["status"] != "相同":
        for side, reading in (("primary", a), ("secondary", other)):
            level = strength[side]
            profile = (reading.get("profile") or {}).get("id")
            name, rule = {
                "bazi.profile.engine_default": ("默认口径", "ming.strength"),
                "bazi.profile.qianli_minggao": ("《千里命稿》专题", "qianli.strength"),
            }.get(profile, ("", ""))
            basis = next((s["condition"] for s in reading.get("rule_trace") or []
                          if s.get("domain") == "strength" and s.get("rule_id") == rule
                          and s.get("result") == level and s.get("condition")), None)
            if not basis:
                lines.append(tpl["incomplete"])
                break
            lines.append(tpl["primary" if side == "primary" else "other"].format(
                source=name, day=a["chart_summary"]["日主"], level=level, basis=basis.rstrip("。")))
        else:
            lines.append(tpl["limited" if "未定" in (strength["primary"], strength["secondary"]) else "switch"])
    if other.get("auto_review") and "所问运段" in steps:
        lines.append(tpl["run"].format(**steps["所问运段"]))
    return lines


def _role_lines(a: dict, question: str, label: str, gods: tuple, pattern: str) -> list[str]:
    """仅展示分析已有的透藏、月支层位，未核全局时不把位置数量折作旺衰。"""
    targets = re.findall(r"(" + pattern + r")(?:的)?(?:强弱|旺衰)", question)
    if targets and set(targets) <= set(gods) and len(set(targets)) == 1:
        label, gods = targets[0], (targets[0],)
    roles = []
    for key, cn in (("year", "年"), ("month", "月"), ("day", "日"), ("hour", "时")):
        info = (a.get("factors") or {}).get(key) or {}
        if key != "day" and info.get("stem_ten_god") in gods:
            roles.append(f"{cn}干{a['pillars'][key]['stem']}为{info['stem_ten_god']}")
        for hidden in info.get("ten_gods") or []:
            if hidden["ten_god"] in gods:
                layer = hidden.get("layer") if targets and key == "month" else ""
                suffix = f"（月支{layer}）" if layer else ""
                roles.append(f"{cn}支藏{hidden['stem']}为{hidden['ten_god']}{suffix}")
    lines = [f"命局中的{label}：" + ("、".join(roles) or "天干与支中藏干均未见") + "。"]
    if targets:
        lines.append(f"{label}旺衰暂不定。这里只核了透干和藏干，尚未综合月令、通根与生克。")
    return lines


def brief(a: dict) -> str:
    """只投影已算事实，供报告开头与宿主工具共用。"""
    s, con, status = a["chart_summary"], a["conclusion"], _status(a)
    pillars = s.get("四柱") or {}
    q = " ".join((a.get("question") or "").split())
    lines = [f"问题：{q}"] if q and q != "命局排盘" else []
    precision = status.get("time_precision")
    label = {"minute": "精确到分钟", "branch": "仅知时辰，按代表时刻估算",
             "unknown": "时辰未知，只读年月日"}.get(precision, "按所给干支")
    if (a.get("birth") or {}).get("datetime_source") == "ganzhi":
        label = "仅给四柱，缺公历时刻"
    affected = status.get("boundary_fields") or []
    fixed = [(name if affected else "") + pillars[k]
             for k, name in (("year", "年柱 "), ("month", "月柱 "), ("day", "日柱 "), ("hour", "时柱 "))
             if k not in affected and pillars.get(k)]
    title = "已定各柱" if affected else ("四柱" if len(fixed) == 4 else "三柱")
    chart_line = f"{title}：{' '.join(fixed)}。日主：{s['日主']}。输入精度：{label}。"
    if affected:
        lines.append("出生时间跨交节边界，强弱、格局、喜用与行运暂不定。请核对出生钟点和时区。")
        lines.extend(boundary_lines(a))
    elif precision == "unknown":
        lines.append("缺时柱，不判强弱、格局、喜用与大运。可补充时辰，不用猜具体分钟。")
    else:
        sp = a.get("strength") or {}
        topics = _topics(a)
        elements_only = ("elements" in topics and topics <= {"elements", "year"}
                         and not re.search("流年|流月|岁运|运势", q))
        year_lines = [] if elements_only else _year_lines(a)
        follows_child = _used_child_rule(a)
        overview = not topics
        asks_pattern = "pattern" in topics
        asks_use = "use" in topics
        asks_work = "work" in topics
        if "year" in topics and (a.get("birth") or {}).get("datetime_source") == "ganzhi":
            lines.append("仅凭四柱无法确定出生年份。请补充出生日期和时刻，再核对所问流年。")
        asks_strength = "strength" in topics
        grade = sp.get("grade")
        level = s["强弱"]
        meaning = _ANSWER["meanings"].get(grade) or _ANSWER["meanings"].get(level, "")
        steps = _review_steps(a)
        review = comparison_lines(a, steps)
        reviewed_strength = "日主强弱" in steps and steps["日主强弱"]["status"] != "相同"
        if review:
            lines.extend(review)
        if not reviewed_strength and (asks_strength or overview):
            lines.append(_ANSWER["strength"].format(day=s["日主"], level=level,
                         meaning=meaning))
            if asks_strength and not asks_use:
                lines.append(_ANSWER["condition"])
        if not reviewed_strength and grade in ("次强", "次弱", "印重待辨") and (overview or asks_use or asks_strength):
            lines.append(sp["strength_basis"] + "。")
        lines.extend(year_lines)
        if "pattern_use" in sp and topics.intersection({"xiaoyun", "gong", "taiyuan", "elements", "family", "character"}):
            lines.append("所问的小运、宫位或取象内容超出本专题研究范围。")
        if "run" in topics and not a.get("dayun") and not (a.get("birth") or {}).get("datetime"):
            lines.append("缺少出生时刻，无法确定实际交运日期。")
        if "run" in topics and not year_lines and a.get("dayun"):
            runs = a["dayun"]
            if re.search("起运|几岁交运", q):
                runs = runs[:1]
            parts = []
            for d in runs:
                start = d.get("start_datetime")
                date = f" {start[:10]}" if start else ""
                parts.append(f"{d['ganzhi']} 约{d['start_age']}岁{date}" if date else d["ganzhi"])
            prefix = "大运起点（折算，北京时）：" if runs[0].get("start_datetime") else "缺出生时刻，仅列运序："
            lines.append(prefix + " → ".join(parts))
            if not (asks_use or asks_pattern or asks_work or re.search("起运|几岁交运", q)):
                lines.extend(wealth_use_lines(a, run_only=True))
        if question_year_range(q):
            if year_lines:
                lines.append("问题涉及年份区间，本次只对照上面这一年，不能据此概括整个区间。")
            else:
                lines.append("问题涉及年份区间，不能只按一个流年回答。请指定具体年份后逐年核对。")
        elif len(question_years(q)) > 1:
            if year_lines:
                lines.append("问题涉及多个年份，本次只对照上面这一年，不能据此比较其余年份。")
            else:
                lines.append("问题涉及多个年份。请分别指定所问年份，逐年核对流年和同期大运。")
        elif not year_lines and re.search("流年|岁运|流月", q) and len(report_years(a)) > 1:
            years = report_years(a)
            lines.append(f"流年表仅覆盖 {years[0]['year']} 至 {years[-1]['year']}，"
                         "请指定所问年份再作对照。")
        calendar = a.get("question_calendar") or {}
        asked_months = calendar.get("months") or []
        if asked_months and not elements_only:
            items = [f"{item['month']}月{item['ganzhi']}" for item in asked_months]
            lines.append("所问月份按每月15日所在节令取月干支：" + "、".join(items) + "。")
        elif year_lines and not calendar.get("segments") and "流月" in q and a.get("liu_yue"):
            lines.append("流月从寅月起依次为" + "、".join(m["ganzhi"] for m in a["liu_yue"]) + "。")
        elif year_lines and not calendar.get("segments") and re.search(
                r"(?:\d{1,2}|[一二三四五六七八九十]{1,3})月|(?:上|下)?半年|第[一二三四1-4]季度|"
                r"(?:年)?(?:底|尾|初|中)", q):
            lines.append("流年以立春为界；问题提到具体月份或年内时段时，1 月可能仍属上一年干支年，需按月核对流月。")
        holiday = calendar.get("holiday")
        if holiday:
            name, solar, basis = holiday["name"], holiday["date"], holiday["basis"]
            year = calendar.get("year")
            if solar:
                lines.append(f"{name}按{basis}换算为 {solar}（公历，按 {year} 年）。"
                             "流年仍以立春为界，节日只作现实期限参照。")
            else:
                lines.append(f"{name}未能换算成公历日期（缺所问年份或超出年表范围），"
                             "请改用具体公历日期。")
        elif "question_calendar" not in a and "year" in topics:
            lines.append("旧记录未保存所问月份或节日的历法换算结果。")
        if "health" in topics:
            lines.append("命盘不能确定身体状况、疾病风险或治疗方案。健康问题请以医生的专业意见为准。")
        if "elements" in topics:
            zf = (a.get("xiang") or {}).get("zangfu") or {}
            counts = zf.get("counts") or {}
            if counts:
                lines.append("按四柱天干和地支本身计数，" + "、".join(f"{e}{n}" for e, n in counts.items()) + "。")
                missing = "、".join(i["五行"] for i in zf.get("缺") or [])
                lines.append((f"这一口径中未见{missing}。" if missing else "这一口径中五行齐全。")
                             + "此处不另计藏干，数量也不能代替旺衰和喜忌。")
        if "character" in topics:
            images = (a.get("xiang") or {}).get("liugin") or {}
            roles = [f"{cn}干{images[cn]['ten_god']}取象为{images[cn]['象意']}"
                     for cn in ("年", "月", "时") if (images.get(cn) or {}).get("象意")]
            if roles:
                lines.append("、".join(roles[:2]) + "。")
            lines.append("十神取象只能提供观察角度，不能据此给性格定型。")
        if "family" in topics:
            palaces = (a.get("xiang") or {}).get("gongwei") or {}
            wanted = {"日": "配偶|婚姻|感情|夫妻|结婚|恋爱|伴侣|姻缘|正缘", "时": "子女", "年": "父母", "月": "父母"}
            keys = [k for k, words in wanted.items() if re.search(words, q)]
            for key, p in palaces.items():
                if (not keys or key in keys) and isinstance(p, dict) and p.get("宫位"):
                    lines.append(f"{key}柱 {p['ganzhi']}，{p['宫位']}。")
            if year_lines and re.search("结婚|婚期|姻缘", q):
                lines.append("夫妻宫和当年岁运不能确定婚期，是否结婚还要看双方意愿与安排。")
            elif re.search("何时|什么时候|哪年|几岁|多久|哪一年|哪天", q):
                lines.append("宫位不能确定事件发生的时间。若要对照某一年，请指定该年查看岁运关系。")
            else:
                lines.append("宫位只表示这段关系在命局中的位置，不能据此推断对方身份或意愿。")
        if "pillar" in topics:
            lines.extend(_pillar_detail(a)[1:])
        if "shensha" in topics:
            items = []
            for item in a.get("shensha") or []:
                at = "、".join(item.get("at") or [])
                basis = item.get("basis") if item.get("basis") in {"日干", "年干", "年支", "日支", "月支", "日干帝旺"} else ""
                items.append(f"{item.get('name', '')}{'@' + at if at else ''}"
                             + (f"（{basis}起）" if basis else ""))
            lines.append("神煞（机械安星，不批吉凶）：" + ("；".join(items) if items else "本盘未列神煞") + "。")
        if "gong" in topics:
            lines.append(f"命宫：{_gong_text(s.get('命宫'))}；身宫：{_gong_text(s.get('身宫'))}。")
        if "taiyuan" in topics:
            tai = a.get("tai_yuan") or {}
            gz = tai.get("ganzhi") if isinstance(tai, dict) else str(tai or "")
            lines.append(f"胎元：{gz or s.get('胎元') or '—'}。")
        if "nayin" in topics:
            items = []
            for key, cn in (("year", "年"), ("month", "月"), ("day", "日"), ("hour", "时")):
                p = (a.get("pillars") or {}).get(key) or {}
                if p.get("nayin"):
                    items.append(f"{cn}柱{p.get('ganzhi') or ''}纳音{p['nayin']}")
            lines.append("四柱纳音：" + ("、".join(items) or "未列") + "。")
        if overview or asks_pattern or (asks_work and not year_lines):
            basis = (sp.get("pattern_basis") or "月令取格").replace("=", "为")
            if s["格局"] == "未定":
                candidates = "、".join(sp.get("candidates") or []) or "无可直接采用的八格"
                lines.append(f"主格未定，{basis}。候选为{candidates}。")
            else:
                lines.append(f"主格为{s['格局']}，依据是{basis}。")
            if sp.get("tentative_special") and not wealth_candidate_strength(a):
                lines.append(f"另有候选「{sp['tentative_special']}」，尚不足以替代主格。")
        if asks_pattern:
            if con.get("pattern_cheng_bai"):
                lines.append(f"按主格论为{con['pattern_cheng_bai']}，只说明结构条件。")
        if overview or asks_use or asks_pattern or (asks_work and not year_lines):
            compare = con.get("tiaohou_fuyi_conflict") or {}
            if sp.get("tiaohou_phase"):
                lines.append("酉月乙日须分秋分前后，本盘" + sp["tiaohou_phase"] + "。")
            if compare.get("tiaohou_perspective"):
                lines.append(compare["tiaohou_perspective"].replace("=", "为") + "。")
            elif follows_child and (a.get("tiaohou") or {}).get("main"):
                lines.append(f"按季节调候，主取{a['tiaohou']['main']}。")
            elif asks_use and "pattern_use" in sp:
                lines.append("本口径没有单独核定调候用神。")
            elif asks_use and not a.get("tiaohou"):
                lines.append("本盘没有可列的调候条目。")
            taboo = "、".join(con.get("taboo_gods") or []) or "未列"
            if asks_use and not asks_strength and not reviewed_strength:
                lines.append(_ANSWER["strength"].format(day=s["日主"], level=level, meaning=meaning))
            wealth = wealth_use_lines(a)
            if wealth:
                lines.extend(wealth)
            elif follows_child and not con.get("useful_gods"):
                lines.append(sp["useful_basis"] + "，暂不定喜忌。")
            elif not con.get("useful_gods"):
                lines.append(_ANSWER["use_withhold"])
            elif follows_child:
                lines.append(_ANSWER["use_follow"].format(kind=sp["from_kind"], useful=s["喜用"], taboo=taboo))
                lines.append("这里的从儿指日主生出食伤、食伤再生财，取用时重在让这条关系延续。")
            elif sp.get("from_type") == "真从" and sp.get("from_kind") in ("从旺", "从强"):
                lines.append(_ANSWER["use_follow"].format(kind=sp["from_kind"], useful=s["喜用"], taboo=taboo))
            else:
                lines.append(f"按扶抑看，日主{s['强弱']}，喜用{s['喜用']}，忌{taboo}。")
            asks_priority = asks_use and re.search("先|优先|主次|轻重|听谁|听哪|以谁为主|以哪|怎么选|如何取舍", q)
            if wealth and compare.get("label"):
                lines.append(f"调候与正格扶抑的对照结果为{compare['label']}，不能据此确认从财。")
                if asks_priority:
                    lines.append("论寒暖燥湿先看调候，论日主强弱先看扶抑。")
            elif follows_child and compare:
                if compare.get("label") == "一致":
                    lines.append("调候主神和从儿所取方向一致。")
                elif compare.get("conflict") or "分歧" in compare.get("label", ""):
                    lines.append("调候看季节的寒暖燥湿，和从儿取用的方向有差别，需分开看。")
            elif "分歧" in (compare.get("label") or "") or compare.get("conflict"):
                if asks_priority:
                    lines.append(_ANSWER["use_priority"].format(label=compare["label"]))
                    reason = _seasonal_reason(a)
                    if reason:
                        lines.append(reason)
                else:
                    lines.append(_ANSWER["use_conflict"].format(label=compare["label"]))
            elif compare.get("label") == "一致":
                lines.append("调候主神与扶抑喜用一致。")
            if asks_use:
                if "pattern_use" in sp and s["格局"] == "建禄格" and not sp["pattern_use"]:
                    lines.append("本专题尚未按建禄格另取用神。")
                elif "pattern_use" in sp:
                    lines.append("格局用神：" + ("、".join(sp["pattern_use"]) or "所核举例条件不足，暂未定") + "。")
                elif not follows_child and not wealth:
                    lines.append(_ANSWER["use_scope"])
        focus = question_focus(q, keep_strength=True)
        for topic, label, gods, pattern in (
                ("work", "官杀", ("正官", "七杀"), r"官杀|官星|正官|七杀"),
                ("money", "财星", ("正财", "偏财"), r"财星|正财|偏财"),
                ("ten_god", "印星", ("正印", "偏印"), r"印星|印绶|正印|偏印"),
                ("ten_god", "食伤", ("食神", "伤官"), r"食伤|食神|伤官"),
                ("ten_god", "比劫", ("比肩", "劫财"), r"比劫|比肩|劫财")):
            explicit = "ten_god" in topics and re.search(pattern, focus)
            if topic not in topics and not explicit:
                continue
            if topic == "ten_god" and not explicit:
                continue
            lines.extend(_role_lines(a, focus, label, gods, pattern))
            if topic == "work" and "work" in topics:
                if re.search("换工作|跳槽|换岗", focus):
                    lines.append("官杀可用来观察岗位职责，不能单凭岁运决定去留。换岗前可对照新旧岗位的职责、试用条件和书面待遇。")
                elif re.search("还是|选择|创业|考公", focus):
                    lines.append("官杀只能说明命局中的职分关系，不能替你选职业。可分别核对准入要求、投入和退路。")
                else:
                    lines.append("这些结构不能确定录用或晋升结果，仍要核对岗位要求和实际评审。")
            elif topic == "money":
                lines.append("财星是十神关系，不能据其多寡判断收入或投资回报。")
            else:
                lines.append(f"{label}是十神关系，不能单凭其多少判断吉凶或结果。")
        if "xiaoyun" in topics:
            xys = a.get("xiao_yun") or []
            if xys:
                lines.append("小运（1–%d岁）：" % len(xys)
                             + "、".join(f"{x['age']}岁{x['ganzhi']}（{x['ten_god']}）" for x in xys)
                             + "。小运只作参考，不参与格局成败。")
        if (overview or "empty" in topics) and s.get("空亡"):
            lines.append("日柱旬空：" + "、".join(s["空亡"]) + "。")
    if re.search("官司|诉讼|投资|理财|股票|买房|创业|重大决策", q):
        lines.append("涉及医疗、法律、投资或重大决策，请以相应专业意见为准。")
    if (a.get("profile") or {}).get("maturity") == "research":
        lines.append("《千里命稿》专题研究口径。强弱核极端档和部分次档，成败仅核正官格。外格核建禄、月刃的构成及从杀、丁壬化木的部分条件。")
    lines.append(chart_line)
    seen = set()
    for source in (status, a.get("time_input") or {}, a):
        for w in source.get("warnings") or []:
            code = w.get("code")
            if code not in seen and code not in {"hour_unknown", "limited_reading", "time_approximate",
                                                 "ENGINE_REVISION_UNKNOWN", "SOURCES_REVISION_UNKNOWN"}:
                if code != "zi_policy_explicit" or status.get("hour_branch") == "子":
                    if code == "DAYUN_SKIPPED_NO_GENDER":
                        lines.append("未提供性别，无法定大运顺逆。可先看命局和流年。")
                    else:
                        lines.append("提示：" + (w.get("message") or code))
                seen.add(code)
    return "\n".join(lines)


def _narrate_unknown(a: dict) -> str:
    """时辰未知缩限正文：只排年月日，不判强弱/喜用/命身宫（规格 §2.5）。"""
    s = a.get("chart_summary") or {}
    pillars = s.get("四柱") or {}
    gz = " ".join(str(pillars.get(k) or "—") for k in ("year", "month", "day"))
    limits = [c for c in ("hour_unknown", "limited_reading") if c in _limits(a)]
    lines = [
        "# 命局因子说明",
        "",
        f"四柱（缺时柱）：{gz}。日主：{s.get('日主') or '—'}。",
        "",
        *_limit_lines(limits),
        "",
        _STATUS_TPL["unavailable"]["closing"],
        "",
    ]
    lines += list(_BOUNDARY_LINES)
    return "\n".join(lines) + "\n"


def _focused_details(a: dict, topics: set[str]) -> str:
    """报告已给短答，只补本题所需的依据。整盘仍由 narrate 的完整路径提供。"""
    con = a["conclusion"]
    notes = []
    sp = a.get("strength") or {}
    if topics.intersection({"strength", "use"}):
        if "strength_basis" in sp:
            notes.append(sp["strength_basis"] + "。" + sp["limits"])
        elif "decree_bonus" in sp:
            reason = next((v["basis"] for v in con["verdicts"] if v["code"] == "strength"), "")
            season = "月令给日主支持" if sp["decree_bonus"] > 0 else "月令增加对日主的牵制或消耗"
            notes.append(_ANSWER["strength_calculation"].format(month=a["pillars"]["month"]["branch"],
                         season=season, formula=reason))
            details = sp.get("details") or []
            names = {"year": "年", "month": "月", "day": "日", "hour": "时"}
            roots = [names[d["pillar"]] + "支" + d["root_stage"] for d in details if d.get("root_stage")]
            if roots:
                notes.append("地支中与日主同类的支持，按通根阶段分别计入：" + "、".join(roots) + "。")
        if "strength" in topics and "use" in topics:
            notes.append(_ANSWER["condition"])
    if len(con.get("liunian") or []) == 1 and not (a.get("question_calendar") or {}).get("segments"):
        for match in con.get("dayun_liunian") or []:
            for period in match.get("periods") or []:
                stem, branch = period["weights"]
                notes.append(f"{period['start']} 至 {period['stop']}，{match['dayun']}运干支分别看{stem}分、{branch}分。")
        if "pattern_use" in sp and not sp["pattern_use"] and "use_relations" not in con["liunian"][0]:
            notes.append("格局用神待定，仅列流年与原局、大运的干支关系。")
        active = {m["dayun_index"] for m in con.get("dayun_liunian") or []}
        for item in a.get("dayun_cheng_bai") or []:
            if item["dayun_index"] in active and item.get("verdict"):
                detail = item.get("detail") or ""
                if item["verdict"] == ["守局"]:
                    detail = "按本命格局看，这步运没有改变原有的成败判断"
                notes.append(f"{item['dayun']}运：{'、'.join(item['verdict'])}"
                             + (f"，{detail}" if detail else "") + "。")
    if "run" in topics and a.get("dayun"):
        notes.append("交运日期按北京时折算。顺行数到下一节，逆行数到上一节，三日折一年，十年一换运。")
    if "pattern" in topics and con.get("pattern_cheng_bai_basis"):
        notes.append("格局成败依据：" + con["pattern_cheng_bai_basis"].replace("=", "为") + "。")
    if "use" in topics and (a.get("tiaohou") or {}).get("main"):
        th, p = a["tiaohou"], a["pillars"]
        assist = f"，佐{th['assist']}" if th.get("assist") else ""
        method = ("从儿取用还要核实食伤生财的条件。" if _used_child_rule(a)
                  else "" if wealth_candidate_strength(a) else "扶抑另按日主强弱取用。")
        notes.append(f"按调候表查{p['month']['branch']}月{p['day']['stem']}日，"
                     f"以{th['main']}为主{assist}。{method}")
    if "work" in topics and "pillar" not in topics and "year" not in topics:
        notes.extend(_pillar_detail(a))
    return "\n\n".join(["## 命局依据", *notes]) if notes else ""


def _report_details(a: dict) -> str:
    """正式报告只投影机械字段，已核释义统一在规则轨迹中展示。"""
    s, sp = a["chart_summary"], a.get("strength") or {}
    notes = [_focused_details(a, {"strength", "pattern", "use", "run"}), "",
             f"日主体性由日干{s['日主']}与其余干支的关系描述。", "", *_pillar_detail(a), ""]
    if s.get("命宫"):
        notes.append(f"命宫：{_gong_text(s['命宫'])}。身宫：{_gong_text(s.get('身宫'))}。")
    if sp.get("tentative_special") and not wealth_candidate_strength(a):
        notes.append(f"外格待辨：{sp['tentative_special']}。")
    if a.get("dayun"):
        notes.extend(["", "### 大运", "", "| 运 | 起点（北京时） | 起运岁数（约） |", "|---|---|---|"])
        for run in a["dayun"]:
            age = run.get("start_age") if run.get("start_datetime") else "未定"
            notes.append(f"| {run['ganzhi']} | {run.get('start_datetime') or '缺出生时刻'} | {age} |")
    annual = report_years(a)
    if len(annual) > 1:
        notes.extend(["", "### 流年", "", "、".join(f"{y['year']}年{y['ganzhi']}" for y in annual)])
    return "\n".join(notes)


def narrate(a: dict, *, details_only: bool = False) -> str:
    """正式 CLI 与 render 使用 details_only。默认全文供历史研究与金标回验。"""
    if _status(a).get("boundary_fields"):
        return "# 交节候选\n\n" + brief(a).replace("\n", "\n\n") + "\n"
    if "hour_unknown" in _limits(a):
        return _narrate_unknown(a)

    s = a.get("chart_summary") or {}
    con = a.get("conclusion") or {}
    if details_only or "pattern_use" in (a.get("strength") or {}):
        topics = _topics(a)
        if topics and not re.search("全盘|完整|全面|综合|整体", a.get("question") or ""):
            return _focused_details(a, topics)
        return _report_details(a)
    pillars = s.get("四柱") or {}
    gz = " ".join(str(pillars.get(k) or "—") for k in ("year", "month", "day", "hour"))
    dayun = a.get("dayun") or con.get("dayun") or []

    lines = [
        "# 命局因子说明", "",
        *([] if details_only else _year_lines(a) + [f"四柱：{gz}（年月日时）。日主：{s.get('日主') or '—'}。"]),
        f"命宫：{_gong_text(s.get('命宫'))}；身宫：{_gong_text(s.get('身宫'))}。",
        "",
    ]
    limits = _limits(a)
    if limits:
        lines += _limit_lines(limits) + [""]
    ds = _day_stem_block(a)
    if ds:
        lines += ds + [""]
    # 四柱十神 / 四柱藏干：这两项都是**计分维度**（ten_gods 16 分、hidden_stems 8 分），
    # 引擎一直算得出却从不进正文——EVAL-PLAN §六 禁的「算出来了但看不到」正是这种。
    pd = _pillar_detail(a)
    if pd:
        lines += pd + [""]
    # 362 批：象段（宫位／六亲／脏腑）——只呈现素材，不进评分、不作命运断言。
    # 装配失败（analyze 未产 xiang）时整段不出，不留空壳。
    try:
        from xiang import format_xiang_text
        _xt = format_xiang_text(a.get("xiang") or {})
    except Exception:  # pragma: no cover - 象段缺失不得拖垮正文
        _xt = ""
    if _xt:
        lines += [_xt, ""]
    lines += [
        f"**强弱**：{con.get('strength') or s.get('强弱') or '—'}（得分 {con.get('strength_score')}）。",
    ]
    lines += _dts_block("衰旺論", "衰旺所本")
    lines += [
        f"**格局**：{con.get('pattern') or s.get('格局') or '—'}。",
    ]
    gy = _geju_line(con.get("pattern") or s.get("格局") or "")
    if gy:
        lines.append(gy)
    # 化格（383 批）：与从格并列的另一条主线——《滴天髓·從化論》真/假两章。
    # 只出结构名与依据，不作吉凶断言（铁律三：凶象用「偏向/有…信号」，此处连方向都不给）。
    _st = a.get("strength") or {}      # 化格字段挂在 strength 段内（chart_summary 不含）
    _hk = _st.get("hua_kind") or ""
    _ht = _st.get("hua_type") or ""
    if _hk and _ht:
        _hq = _VERDICTS.get("化格引文") or {}
        _verb = _hq.get("verse") or ""
        _vv = _verb[1] if isinstance(_verb, list) and len(_verb) > 1 else ""
        lines.append(f"**化格**：{_hk}·{_ht}（{_st.get('hua_reason') or ''}）")
        if _vv:
            lines.append(f"> 化格所本（《滴天髓·從化論》）：{_vv}")
    lines += _cong_hua_block(con.get("pattern") or s.get("格局") or "")
    lines.append("")
    # 五行专旺五格（396 批单列门）：from_kind 在 strength 段、与 conclusion.pattern 不同轴，
    # 叙述默认只印 pattern（如月刃格），专旺性质「算出来了但看不到」（EVAL-PLAN §六）。
    # 按 strength.from_kind 补印《千里命稿》外格书证（旁证、非吉凶断语，铁律三）。
    _zw = (_st or a.get("strength") or {}).get("from_kind") or ""
    if _zw in ("曲直", "炎上", "稼穑", "从革", "润下"):
        lines += _zhuan_wang_block(_zw)
        lines.append("")
    cb = con.get("pattern_cheng_bai") or ""
    if cb:
        cb_basis = con.get("pattern_cheng_bai_basis") or ""
        lines.append(
            f"**格局成败**（《子平真诠》主干判据，机械判定）：{cb}"
            + (f"　— {cb_basis}。" if cb_basis else "。")
        )
    lines += wealth_use_lines(a) or [
        f"**喜用**：{'、'.join(con.get('useful_gods') or []) or '—'}；"
        f"忌：{'、'.join(con.get('taboo_gods') or []) or '—'}。",
    ]
    lines.append("")
    lines += _dts_line("體用論", "体用所本")
    lines += _kanming_block()
    lines.append("")
    xunkong = s.get("空亡") or a.get("xunkong") or []
    th = a.get("tiaohou")
    if th and th.get("main"):
        assist = f"、佐{th['assist']}" if th.get("assist") else "（原文未单列佐神）"
        lines.append(f"**调候**（《穷通宝鉴》月令×日主查表）：主{th['main']}{assist}。")
        huan = _dts_verse("寒暖論")
        if huan:
            lines.append(f"（《滴天髓》寒暖論：「{huan}」）")
        tq = _tiaohou_quote(a)
        if tq and tq.get("quote"):
            # 语料是按句切下来的片段，741 条里有 82 条以「，」起头（切片留下的
            # 句法残留，不是原文标点）；直接拼进「）：{quote}」会印成"）：，自有丙火…"。
            _q = str(tq["quote"]).lstrip("，、。；：")
            lines.append(f"> 调候原文（《穷通宝鉴》·{tq.get('section') or ''}）：{_q}")
        lines.append("")
    shensha = a.get("shensha") or []
    if shensha:
        items = []
        for s_ in shensha:
            at = "、".join(s_.get("at") or [])
            name = s_.get("name", "")
            basis = s_.get("basis", "")
            # 仅展示短起例标注（如「日干」「年支」），不引入完整口诀引文
            # （完整口诀在 data/verdicts.json 与 core/shensha.py 中，进报告会触发断语外置取证门）
            if basis and len(basis) <= 6:
                items.append(f"{name}{'@'+at if at else ''}（{basis}起）")
            else:
                items.append(f"{name}{'@'+at if at else ''}")
        lines.append(f"**神煞**（机械安星，不批吉凶）：{'；'.join(items)}。")
        lines.append("")
    ffz = a.get("female_fu_zi")
    if ffz:
        fu = ffz.get("夫星") or []
        zi = ffz.get("子星") or []
        lines.append(_SECTION_LABELS["female_stars"])
        lines.append("- 夫星（官杀）：" + (
            "；".join(f"{h['柱']}{h['位']}{h['十神']}" for h in fu) or "局中不见"))
        lines.append("- 子星（食伤）：" + (
            "；".join(f"{h['柱']}{h['位']}{h['十神']}" for h in zi) or "局中不见"))
        lines.append("")
    if xunkong:
        lines.append(f"**空亡**：{'、'.join(xunkong)}（日柱旬空）。")
        lines.append("")
    single_year = len(con.get("liunian") or []) == 1
    active = {row["dayun_index"] for row in con.get("dayun_liunian") or []}
    if single_year:
        dayun = [row for row in dayun if row["index"] in active]
    if dayun and not single_year:
        lines.append(_SECTION_LABELS["dayun" if dayun[0].get("start_datetime") else "dayun_order_only"])
        for d in dayun:
            start = d.get("start_datetime")
            ages = f"{d['start_age']}–{d['end_age']} 岁" if start else "起运岁数未定"
            lines.append(
                f"- {ages}　{d.get('ganzhi')}"
                f"（{d.get('ten_god') or '—'}）" + (f"　{start[:10]} 起" if start else "")
            )
        sui = _dts_verse("歲運論")
        if sui:
            lines.append(f"> 岁运所本（《滴天髓》歲運論）：{sui}")
        lines.append("")
    elif not ((a.get("birth") or {}).get("gender") or ""):
        # 缺性别 → 大运算不了。**正文必须说出来**，否则读者会以为此人无大运。
        # 与 analyze 的 DAYUN_SKIPPED_NO_GENDER 告警同源（同一判据两处呈现：
        # JSON 给机器、正文给读者）。
        lines.append("**大运**")
        lines.append("- **本次未排大运**：未提供性别，而大运顺逆由「年干阴阳 × 性别」决定，"
                     "缺其一无法判定，故不按任一方向硬算。")
        if (a.get("birth") or {}).get("datetime_source") == "ganzhi":
            lines.append("- 补性别可核顺逆和运序，确定交运岁数与流年还需要出生日期和时刻。")
        else:
            lines.append("- 四柱、十神、藏干、强弱、格局、调候与流年**不受影响**；"
                         "补 `--gender 男|女` 重跑即得 8 步大运。")
        lines.append("")
    xs = con.get("dayun_liunian") or []
    if xs and len(report_years(a)) > 1:
        lines.append(_SECTION_LABELS["dayun_liunian"])
        for x in xs[:4]:
            rel = "；".join(r.get("text", "") for r in (x.get("relations") or [])[:2])
            lines.append(f"- {x.get('year')}（{x.get('liunian')}）× 运{x.get('dayun')}：{rel or '—'}")
        lines.append("")
    liunian = report_years(a)
    if len(liunian) > 1:
        head = "、".join(f"{x.get('year')}{x.get('ganzhi')}({x.get('ten_god') or '—'})" for x in liunian[:6])
        lines.append(f"**流年前六年**（干支×十神对照，不批吉凶）：{head}…")
        lines.append("")
    # 四柱结构补充因子（三会/胎元/十神组合/天克地冲/流月/小运）——机械标签，不批吉凶
    ty = a.get("tai_yuan")
    sh = a.get("san_hui") or []
    combos = a.get("ten_god_combos") or []
    tkdc = report_clashes(a)
    if ty or sh or combos or tkdc:
        lines.append(_SECTION_LABELS["structure"])
        if ty:
            lines.append(f"- 胎元：{ty.get('ganzhi')}（{ty.get('basis')}）。")
        if sh:
            lines.append("- 三会：" + "、".join(
                f"{x.get('element')}局（{'、'.join(x.get('branches') or [])}）" for x in sh) + "。")
        if combos:
            lines.append("- 十神组合：" + "、".join(c.get("name") for c in combos) + "。")
        if isinstance(tkdc, list) and tkdc:
            lines.append("- 天克地冲：" + "；".join(t.get("text") for t in tkdc) + "。")
        lines.append("")
    # 行运引动（#31②③）：运干/运支对**本命四柱**的结构标签。独立成列——不并入本命判档、
    # 不覆写格局成败结论，只把「运到了哪一步动了命里哪一支」摆出来供回指书例。
    yin = a.get("dayun_ming_yindong") or []
    sui = (a.get("liunian_ming_yindong") or []) if liunian else []
    cheng = a.get("dayun_cheng_bai") or []
    if single_year:
        yin = [h for h in yin if h.get("dayun_index") in active]
        cheng = [h for h in cheng if h.get("dayun_index") in active]
    yin_map = {h.get("dayun"): h for h in yin}
    if yin or sui or cheng:
        lines.append(_SECTION_LABELS["yun_induce"])
        if cheng:
            lines.append(_SECTION_LABELS["yun_pattern"])
            for c in cheng:
                gz = c.get("dayun")
                verdict = "、".join(c.get("verdict") or [])
                seg = "；".join(str(r.get("text") or "") for r in
                              (yin_map.get(gz, {}) or {}).get("relations") or [])
                age = f"（{c['start_age']}岁起）" if c.get("start_age") is not None and any(
                    run.get("start_datetime") and run.get("ganzhi") == gz for run in dayun) else ""
                line = f"- 大运{gz}{age}：裁决【{verdict}】"
                if c.get("detail"):
                    line += f"；{c['detail']}"
                elif seg:
                    line += f"；结构引动：{seg}"
                lines.append(line)
        for h in sui[:6]:      # 岁层只列前六个有引动的流年（表长以可读为限）
            seg = "；".join(str(r.get("text") or "") for r in h.get("relations") or [])
            if seg:
                lines.append(f"- 流年{h.get('liunian')}（{h.get('year')}年）：{seg}。")
        lines.append("")
    # 十神取象旁证（《千里命稿·六神篇》）：**只作象数旁证，不进结构、不评分**。
    # 数据源 data/liushen_image.json 按 OPT-qianli_minggao_dz-03 约定**仅 narrate 可读**；
    # 措辞守铁律三：用「结构上/有…信号」，且逐字引文自带定位，便于回指原文。
    img = _LIUSHEN_IMAGE.get("十神取象") or {}
    if img:
        lines.append(_SECTION_LABELS["shishen_image"])
        # 本书按篇合立（偏正印/偏正财/比劫禄刃），作用表按单星登记 → 合篇取首个单星。
        _HE_PIN = {"偏正印": "正印", "偏正财": "正财", "比劫禄刃": "比劫"}
        for god, e in img.items():
            # 取象（定义式取象句）→ 能力（提纲：泄身/生财/…）→ 构成，逐条引文外置
            # （带行号出处），只作象数旁证、不批吉凶（铁律三）。把此前 G 桶未进报告的
            # 能力/构成叶子补进正文，闭合「算出来了但看不到」（EVAL-PLAN §六）。
            q = e.get("取象") or ""
            if q:
                loc = (e.get("取象_src") or "").split(":")[-1]
                lines.append(f"> **{god}·取象**（《千里命稿》{loc} 行）：「{q}」")
            ab = e.get("能力") or ""
            if ab and ab != q:
                loc2 = (e.get("能力_src") or "").split(":")[-1]
                lines.append(f"> **{god}·能力**（《千里命稿》{loc2} 行）：「{ab}」")
            cz = e.get("构成") or ""
            if cz:
                loc3 = (e.get("构成_src") or "").split(":")[-1]
                lines.append(f"> **{god}·构成**（《千里命稿》{loc3} 行）：「{cz}」")
            note = e.get("注") or ""
            if note:
                lines.append(f"> 　{note}")
            pin = _HE_PIN.get(god, god)
            act = _SHI_SHEN_ACTIONS.get(pin)
            if act and act.get("narrative_hint"):
                # 整行前缀与正文都取自本表（hint_prefix / narrative_hint），代码不组句
                lines.append(f"> {act['hint_prefix']}：{act['narrative_hint']}")
            note2 = (act or {}).get("note") or ""
            if note2:
                # 十神作用篇提纲（《千里命稿·六神篇》直引，带行号）：与取象/能力/构成同属
                # 「算出来了但看不到」的结构化象数旁证，补印闭合 EVAL-PLAN §六。
                # 466 批：source 有两种写法（`file:NNNN` 与 `file LNNNN 附近`），
                # 旧 `split(':')[-1]` 对后者返回整串，渲染成「（《千里命稿》data/sources/… 行）」。
                m = re.search(r"(?:L|:)(\d+)", act.get("source") or "")
                sloc = m.group(1) if m else "?"
                lines.append(f"> 　「{note2}」（《千里命稿》{sloc} 行）")
        lines.append("")

    # 纳音取象旁证（《五行精纪》纳音性质名）：**只作物性标签旁证、不进结构、不评分**。
    # 接线口径（与 liushen_image / shi_shen_actions 同一约束）：仅 narrate 层可读，
    # 不进 analyze/chart/pattern。性质名出自原书逐字引文，只作物性分类标签。
    if _NAYIN_QUXIANG_MAP:
        prs = a.get("pillars") or (a.get("chart_summary") or {}).get("四柱") or {}
        nq_items = []
        for pname in ("year", "month", "day", "hour"):
            if isinstance(prs, dict):
                gz = (prs.get(pname) or {}).get("ganzhi") if pname in prs else None
                if not gz and isinstance(prs.get(pname), str):
                    gz = prs[pname]
            else:
                gz = None
            if not gz or len(gz) < 2:
                continue
            qx = _NAYIN_QUXIANG_MAP.get(gz) or {}
            xm = qx.get("性质名")
            if not xm:
                continue
            loc = str(qx.get("性质行") or "").replace("data/sources/", "").split(".")[0]
            # 带上底本原句：只印一个「从革之金」这类裸标签，读者无从核证它是不是书上的话；
            # 引文字段是逐字抽取物（[14] 同步门逐字回校验底本），贴出来才算可回指的旁证。
            yw = str(qx.get("性质引文") or "").strip()
            nq_items.append(f"{pname}={gz}「{xm}」"
                            + (f"——原书作「{yw}」" if yw else "")
                            + f"（{loc}）")
        if nq_items:
            lines.append(_SECTION_LABELS["nayin_image"])
            for it in nq_items:
                lines.append(f"- {it}")
            lines.append("")

    pr = a.get("pillar_relations") or []
    if pr:
        lines.append("**四柱干支关系**（机械关系，不批吉凶）："
                     + "、".join(t.get("text") for t in pr) + "。")
        lines += _dts_line("地支論", "地支关系所本")
        lines.append("")
    tg = a.get("tong_guan") or []
    if tg:
        lines.append(_SECTION_LABELS["tongguan"])
        for t in tg:
            lines.append(f"- {t.get('label')}。")
        ds_tg = _dts_block("通隔論", "所本")
        lines += ds_tg
        lines.append("")
    by = a.get("bing_yao") or {}
    if by.get("bing"):
        _bb = by["bing"]
        lines.append(_SECTION_LABELS["bingyao"])
        lines.append(f"- 病：{_bb.get('病')}（四柱最重五行{_bb.get('病之五行')}，"
                     f"原文「从重者论」）；药：{_bb.get('药')}"
                     f"（{'在局中' if _bb.get('药在局中') else '局中未见'}）。")
        for c in by.get("consumed_by_bing") or []:
            lines.append(f"- 十神层病：{c.get('病')}（{c.get('所病')}）"
                         f"——药{'在局中：' + '、'.join(c.get('所见之药') or []) if c.get('药在局中') else '局中未见'}。")
        # 「病药总纲」四字是渲染标签，与引文同属数据层（SKILL.md；
        # 真值源 data/verdicts.json#病药引文.label，与 pattern.py 的 thesis 同分支）
        lines.append(f"> {_VERDICTS['病药引文']['label']}：「{by.get('thesis')}」"
                     f"（{by.get('basis')}）。")
        lines.append("")
    ly = a.get("liu_yue") or []
    if ly:
        head = "、".join(f"{x.get('ganzhi')}({x.get('ten_god') or '—'})" for x in ly)
        base = str(liunian[0]["year"]) + " 年" if len(liunian) == 1 else "出生干支年"
        lines.append(f"**流月**（{base}，寅月起五虎遁）：{head}。")
        lines.append("")
    xy = a.get("xiao_yun") or []
    if xy and not single_year:
        head = "、".join(f"{x.get('age')}岁{x.get('ganzhi')}" for x in xy[:6])
        lines.append(f"**小运**（自生时起，机械对照；通行起法，流派有别）：{head}…")
        lines.append("")
    lines += list(_BOUNDARY_LINES)  # data/narrative_templates.json#narrate_shell（539 批外置）
    return "\n".join(lines) + "\n"


def main() -> int:
    force_utf8_stdio()
    ap = argparse.ArgumentParser(description="命·正文（narrate 段）")
    ap.add_argument("analyze_json", nargs="?")
    ap.add_argument("-o", "--out", type=Path, action=_OnceAction)
    args = ap.parse_args()

    if args.analyze_json:
        try:
            a = json.loads(Path(args.analyze_json).read_text(encoding="utf-8"))
        except FileNotFoundError:
            return _fail(f"输入文件不存在或读不到：{args.analyze_json}；请先跑 analyze 段产出该文件，或核对路径")
        except json.JSONDecodeError as exc:
            return _fail(f"输入 JSON 解析失败：{args.analyze_json}（{exc.msg}，行 {exc.lineno}）；"
                         "该文件可能不是 analyze 段产物")
        except OSError as exc:
            return _fail(f"读取输入失败：{args.analyze_json}：{exc.strerror or exc}；请核对文件权限与路径")
    else:
        from analyze import analyze as _analyze
        from chart import chart as _chart

        # 样例常量，非当前时刻（CLI 自测兜底，不回落到 now()）。
        a = _analyze(_chart(datetime_str="1990-05-20 10:30", gender="男"))

    if _status(a).get("boundary_fields") or "hour_unknown" in _limits(a):
        text = narrate(a)
    else:
        text = brief(a) + "\n\n" + narrate(a, details_only=True) + "\n\n" + _BOUNDARY_LINES[0] + "\n"
    try:
        if args.out:
            args.out.parent.mkdir(parents=True, exist_ok=True)
            args.out.write_text(text, encoding="utf-8")
        else:
            print(text)
    except OSError as exc:
        return _fail(f"写出失败：{args.out}：{exc.strerror or exc}；目标目录只读或不可写时，请改用 -o 指定可写路径")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
