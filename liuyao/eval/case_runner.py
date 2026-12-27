# -*- coding: utf-8 -*-
"""案例运行器：把古籍案例还原成真实干支时刻，喂给引擎与思维链。

只作数据装配，不打分——打分唯一入口是 `eval/evaluate.py`。

为什么不再用"2024-06-01 + 甲X月"占位：
  案例通常只记"巳月戊戌日占求财"。旧管线把缺日期一律塞进 2024-06-01 10 时，
  并用 `"甲" + 月支` / `"甲" + 日支` 造干支串。旬空由日柱所在旬决定，
  而"甲X"几乎总不是真实日柱 → 旬空直接算错（例：丙辰日被写成甲辰日，
  旬空由子丑变成寅卯），应期日历日期也全落在假日期上。
  现在用内核反查满足该月令与该日柱的真实公历日期，四柱全部由历法算出。
"""
from __future__ import annotations

import json
import concurrent.futures
import multiprocessing
import re
import sys
import traceback
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
# 第五百零八批升格：classical_enhancements 族与 step1~5 迁到 <学科根>/engine/ 下
sys.path.insert(0, str(ROOT / "engine" / "classical"))
sys.path.insert(0, str(ROOT / "engine" / "pipeline"))
from kernel_path import kernel_dir  # noqa: E402  scripts/ 先上 path，eval/ 才能自定位

for _p in (str(ROOT / "scripts"), str(ROOT / "engine" / "pipeline"), str(kernel_dir(__file__))):
    if _p not in sys.path:
        sys.path.insert(0, _p)
from narrative_assembly import build_reasoning_chain  # noqa: E402  355 批 fact builder

from yishu_core import ganzhi_calendar as gc  # noqa: E402

from engine import build_hexagram_result  # noqa: E402
from thinking_chain import run_thinking_chain  # noqa: E402
from classical_enhancements import element_strength_in_month, use_god_tomb_tags  # noqa: E402
from effects import analyze_hexagram_body  # noqa: E402
from narrate_core import build_human_narrative, render_human_markdown  # noqa: E402

CASES = ROOT / "data" / "cases" / "classical_cases.json"
SPLITS = ROOT / "data" / "cases" / "case_splits.json"

# 爻序与卦表全部来自内核（不再有本地副本）：
#   BAGUA_LINES 自下而上，HEXAGRAM_TRIGRAMS 给出上下卦 —— 于是"某卦化出某卦"
#   的动爻位次由两者爻线逐位比较得出，不再靠一张镜像表凑。
from yishu_core.symbols import (  # noqa: E402
    BAGUA_LINES,
    HEXAGRAM_TRIGRAMS,
    SAN_HE_GROUPS,
    EARTHLY_BRANCHES,
    HEAVENLY_STEMS,
)

# 干支序列唯一真值源在 core；正则字符集由 core 常量拼出，而非再抄一份字符串。
# 必须先 "".join：这两个常量是 list，直接交给 %s 会插进 list 的 repr
# （"[['子', '丑', …]]"），字符类在第一个 ] 处提前闭合，整条正则从此永不匹配。
_STEM_CLASS = "".join(HEAVENLY_STEMS)
_BRANCH_CLASS = "".join(EARTHLY_BRANCHES)
_MONTH_RE = re.compile(r"([%s])月" % _BRANCH_CLASS)
_DAY_RE = re.compile(r"([%s])([%s])日" % (_STEM_CLASS, _BRANCH_CLASS))


def hex_lines(name: str) -> list[int] | None:
    """别卦的六爻线（自下而上，1 阳 0 阴）。"""
    tri = HEXAGRAM_TRIGRAMS.get(name)
    if not tri:
        return None
    upper, lower = tri
    return BAGUA_LINES[lower] + BAGUA_LINES[upper]


def hex2yao(hx_name: str, changed_hx: str | None = None) -> list[int] | None:
    """本卦（可选变卦）→ 六爻值序列，自下而上。7 少阳 8 少阴 9 老阳 6 老阴。

    动爻位次 = 本卦与变卦逐位比较的差异位。P0 爻序修正前这里用一张上爻在前的
    镜像表，恒之鼎的上六动会被算成第四爻动。
    """
    base = hex_lines(hx_name)
    if base is None:
        return None
    moving: tuple[int, ...] = ()
    if changed_hx and changed_hx != hx_name:
        chg = hex_lines(changed_hx)
        if chg is None:
            return [7 if b else 8 for b in base]
        moving = tuple(i + 1 for i, (a, b) in enumerate(zip(base, chg)) if a != b)
        if not moving:
            return None          # 两卦名相同却声明有变，或卦表有误
    return [(9 if b else 6) if (i + 1) in moving else (7 if b else 8)
            for i, b in enumerate(base)]


def parse_ganzhi_hint(text: str) -> tuple[str | None, str | None]:
    """从"巳月戊戌日" / "庚辰日" 提取 (月支, 日柱)。"""
    text = text or ""
    month_branch = None
    m = _MONTH_RE.search(text)
    if m:
        month_branch = m.group(1)
    day_ganzhi = None
    d = _DAY_RE.search(text)
    if d:
        day_ganzhi = d.group(1) + d.group(2)
    return month_branch, day_ganzhi


def resolve_case_time(case: dict) -> dict:
    """把案例的干支提示还原成真实公历时刻。

    返回 {dt, source, notes, hour_assumed}；source ∈ {ganzhi_resolved, stated_date_verified,
    stated_date_conflicts_ganzhi, unresolved}。
    """
    inp = case.get("input") or {}
    notes: list[str] = []
    month_branch, day_ganzhi = parse_ganzhi_hint(inp.get("date", "") or case.get("question", ""))
    # 还原口径与引擎现行口径一致（--boundary instant）：只按交节「当天」允许换时点，
    # 其余日子 12:00 与整日同月令。旧 day 口径会把 2022-03-05（惊蛰交节日）算作卯月
    # 整日，与 2026-11-24 起的 instant 主口径分家；本函数改走 instant，月令歧义日
    # （交节日正午仍属旧月）由内核按交节后的安全时点解决。

    stated = None
    if all(case.get(k) for k in ("year", "month", "day")):
        stated = datetime(case["year"], case["month"], case["day"], case.get("hour") or 12, 0)

    if day_ganzhi:
        around = stated or datetime(2024, 6, 1, 12, 0)
        hits = gc.find_solar_date(day_ganzhi, month_branch, around=around, boundary="instant")
        if not hits and month_branch:
            notes.append(f"月令{month_branch}+日柱{day_ganzhi}无解，放宽月令约束")
            hits = gc.find_solar_date(day_ganzhi, None, around=around, boundary="instant")
        if hits:
            dt = hits[0]["dt"]
            if stated:
                g_stated = gc.ganzhi_of(stated)
                if g_stated.day_ganzhi != day_ganzhi:
                    notes.append(f"案例自带公历 {stated.date()} 之日柱为 {g_stated.day_ganzhi}，"
                                 f"与原载 {day_ganzhi} 不合，以原载干支为准")
            # 无显式时辰时保留 find_solar_date 选出的交节安全时刻（如立冬日的 20:00），
            # 不再一律压回 12:00——否则交节日正午月令仍是上月（ZS003/ZS011 旧错因）。
            hour = stated.hour if stated and case.get("hour") else dt.hour
            if not (stated and case.get("hour")) and dt.hour != 12:
                notes.append(f"交节日按时令取 {dt.hour:02d}:00（默认时点 12:00 月令不匹配）")
            return {"dt": dt.replace(hour=hour), "source": "ganzhi_resolved",
                    "notes": notes, "hour_assumed": not bool(case.get("hour")),
                    "alternatives": [h["date"] for h in hits[1:4]]}
        notes.append(f"无法由 {month_branch or '?'}月 {day_ganzhi} 还原日期")
        if stated:
            return {"dt": stated, "source": "unresolved_use_stated", "notes": notes,
                    "hour_assumed": not bool(case.get("hour")), "alternatives": []}
        raise ValueError(f"案例 {case.get('id')} 干支无法还原且无自带公历日期")

    if stated:  # 只有公历日期，没有干支提示
        return {"dt": stated, "source": "stated_date_verified", "notes": notes,
                "hour_assumed": not bool(case.get("hour")), "alternatives": []}
    raise ValueError(f"案例 {case.get('id')} 既无干支也无公历日期")


def load_cases() -> list[dict]:
    """主案例库 + 外部验证集（yingqi_cases.json 等）。

    外部集与 tune/holdout 分开登记在 case_splits.json，永不参与调参；
    评分时按 split 取子集，两集合分别出分（SKILL.md）。

    ⚠️ 跨文件重复 ID 直接报错，不像以前那样"先到先留、后到静默丢弃"：
    三个火珠林文件曾各自从 HZL001 起编号，于是 `--split huozhulin_qualitative`
    解析到的是 huozhulin_cases 的盘面（乾之大壮）而不是它自己的（遁之姤），
    报出来的分是拿 A 案盘面套 B 案基准的假基准（实测 n=2、13.1%）。
    """
    files = [CASES] + [p for p in sorted((ROOT / "data" / "cases").glob("*_cases.json"))
                       if p.name != CASES.name]
    cases: list[dict] = []
    by_id: dict[str, str] = {}
    dup: dict[str, list[str]] = {}
    for f in files:
        try:
            data = json.loads(f.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError) as e:
            raise SystemExit(f"案例文件读取失败 {f}: {e}")
        for c in (data.get("cases", []) if isinstance(data, dict) else data):
            cid = c.get("id")
            if not cid:
                continue
            if cid in by_id:
                dup.setdefault(cid, [by_id[cid]]).append(f.name)
                continue
            by_id[cid] = f.name
            cases.append(c)
    if dup:
        detail = "；".join(f"{k}（{'/'.join(v)}）" for k, v in sorted(dup.items()))
        raise SystemExit(
            f"案例 ID 跨文件重复：{detail}\n"
            "同一 ID 指向两份不同盘面时，评分会拿一份的盘面套另一份的基准。"
            "请给参考集/候选集换独立前缀（如 HZQ/HZC），不要靠加载顺序消歧。")
    return cases


def _excluded_ids() -> set[str]:
    """case_splits.json 中 excluded 清单的 id 集合。"""
    if SPLITS.exists():
        splits_data = json.loads(SPLITS.read_text(encoding="utf-8"))
        return {e["id"] for e in splits_data.get("excluded", []) if isinstance(e, dict) and "id" in e}
    return set()


def load_ids(split: str | None = None, only: list[str] | None = None) -> list[str]:
    excluded = _excluded_ids()
    all_ids = [c["id"] for c in load_cases() if c["id"] not in excluded]
    if only:
        return [i for i in only if i in all_ids]
    if split == "tune":
        if SPLITS.exists():
            ids = json.loads(SPLITS.read_text(encoding="utf-8")).get("tune") or []
            if ids:
                return [i for i in ids if i in all_ids]
        return [i for i in all_ids if i.startswith("ZS") and int(i[2:]) <= 20]
    if split == "yingqi_holdout":
        if SPLITS.exists():
            return [i for i in json.loads(SPLITS.read_text(encoding="utf-8")).get("yingqi_holdout", [])
                    if i in all_ids]
        return [i for i in all_ids if i.startswith("YQ")]
    if split == "wikisource_holdout":
        if SPLITS.exists():
            return [i for i in json.loads(SPLITS.read_text(encoding="utf-8")).get("wikisource_holdout", [])
                    if i in all_ids]
    if split in ("zengshan_dz_prose_holdout", "zengshan_dz_prose_direction"):
        if SPLITS.exists():
            return [i for i in json.loads(SPLITS.read_text(encoding="utf-8")).get(split, [])
                    if i in all_ids]
        return []
    if split == "wikisource_direction":
        if SPLITS.exists():
            return [i for i in json.loads(SPLITS.read_text(encoding="utf-8")).get("wikisource_direction", [])
                    if i in all_ids]
        return [i for i in all_ids if i.startswith("WS")]
    if split == "huozhulin_holdout":
        if SPLITS.exists():
            return [i for i in json.loads(SPLITS.read_text(encoding="utf-8")).get("huozhulin_holdout", [])
                    if i in all_ids]
        return [i for i in all_ids if i.startswith("HZL")]
    if split == "holdout":
        if SPLITS.exists():
            return [i for i in json.loads(SPLITS.read_text(encoding="utf-8")).get("holdout", [])
                    if i in all_ids]
        return [i for i in all_ids if i.startswith("HO")]
    if split == "all":
        return all_ids
    # 其余外部验证集：凡 case_splits.json 里登记的 ID 列表键（*_holdout / *_direction /
    # *_qualitative），一律按清单取子集 —— 新增书源只登记数据，不必再改本函数。
    if SPLITS.exists():
        entry = json.loads(SPLITS.read_text(encoding="utf-8")).get(split)
        if isinstance(entry, list):
            return [i for i in entry if isinstance(i, str) and i in all_ids]
    # 未知 split — 返回空集而非全量（防止误跑全库）
    return []


def _extra_element(branch: str) -> str:
    from yishu_core.symbols import BRANCH_ELEMENTS
    return BRANCH_ELEMENTS.get(branch, "")


def run_case(case: dict, full: bool = False, profile_id: str | None = None) -> dict:
    """单例：还原时刻 → 排盘 → 五步思维链 → 抽取评分所需字段。

    full=True 时另挂 `_full`（analyze 全量产物），供判定器影子对拍用；
    默认 False 保持评分器拿到的形状不变（多一个键会动指纹）。
    """
    cid = case["id"]
    q = case.get("question") or (case.get("input") or {}).get("question", "")
    inp = case.get("input") or {}
    hx = case.get("hexagram") or {}
    ho, hc = hx.get("original"), hx.get("changed")
    if not ho:
        raise ValueError("缺少卦名")
    yao = hex2yao(ho, hc)
    if yao is None:
        raise ValueError(f"无法解析卦象 {ho}->{hc}")

    resolved = resolve_case_time(case)
    dt = resolved["dt"]

    # 案例无书载时辰（hour_assumed，锚点按正午合成）→ 精度态 date：交节落在当日即
    # 标歧义；有明确时辰 → branch（分钟未知）。口径见 api_spec「交节边界与不确定度」。
    certainty = "date" if resolved.get("hour_assumed") else "branch"
    h = build_hexagram_result(yao, q, "manual", dt.year, dt.month, dt.day, dt.hour,
                              certainty=certainty)
    day_br = (h["divination_time"] or {}).get("day_stem_branch", "")[1:]
    from analyze import resolve_profile
    profile = resolve_profile(profile_id)
    tc = run_thinking_chain(h, profile_id=profile["id"])
    tc["profile"] = profile
    thinking = tc.get("thinking_chain", tc)
    human = build_human_narrative(tc)
    tc["human_narrative"] = human

    s2 = thinking.get("step2_use_god_identification") or {}
    s3 = thinking.get("step3_strength_analysis") or {}
    s5 = thinking.get("step5_synthesis") or {}
    rc_lines = thinking.get("reasoning_chain") or build_reasoning_chain(tc)
    timing = s5.get("timing") or {}
    sel = s2.get("selected_use_god") or {}

    # ── 附加维度（对表回归用）：六神临用 / 用神月令旺衰 / 用神墓库（日月墓） ──
    extra = {}
    upos = sel.get("position")
    if isinstance(upos, int):
        yao_at = next((y for y in h["original_hexagram"]["yao_lines"]
                       if y.get("position") == upos), None)
        if yao_at and yao_at.get("six_spirit"):
            extra["use_god_six_spirit"] = yao_at["six_spirit"]
    ug_branch = sel.get("earthly_branch") or ""
    ug_elem = _extra_element(ug_branch)
    month_sb = (h["divination_time"] or {}).get("month_stem_branch", "")
    if ug_elem and month_sb:
        month_br = month_sb[1]
        month_elem = _extra_element(month_br)
        if month_elem:
            extra["use_god_wangshuai"] = element_strength_in_month(ug_elem, month_elem)
        # 入墓：日墓/月墓/动墓/化墓，结构判据唯一实现在 classical_enhancements
        extra["use_god_muku"] = use_god_tomb_tags(
            h["original_hexagram"]["yao_lines"], ug_branch, sel.get("position"),
            day_br, month_br)["label"]

    # ── 卦身支（《卜筮正宗》安月卦身诀：世爻阴阳 + 世爻位 → 卦身支，analyze_hexagram_body 唯一实现）──
    body = analyze_hexagram_body(h)
    extra["gua_shen_branch"] = body.get("body_branch") or "?"

    # ── 三合局（纯纳甲事实）：本卦六爻支是否含完整三合组；用神支是否入局 ──
    hex_branches = {y.get("earthly_branch") for y in h["original_hexagram"]["yao_lines"]}
    full_combo = god_combo = ""
    for _elem, grp in SAN_HE_GROUPS.items():
        if set(grp) <= hex_branches:
            full_combo = "".join(grp)
            if ug_branch in grp:
                god_combo = "".join(grp)
            break
    extra["sanhe_full_combo"] = full_combo or "无"
    extra["use_god_in_sanhe"] = god_combo or "无"

    return {
        "id": cid,
        "question": q,
        "assembled_time": dt.strftime("%Y-%m-%d %H:%M"),
        "time_source": resolved["source"],
        "time_notes": resolved["notes"],
        "hour_assumed": resolved["hour_assumed"],
        "four_pillars": h["divination_time"],
        "hexagram": tc["original_hexagram"]["name"],
        "changed_hexagram": (tc.get("changed_hexagram") or {}).get("name", "?"),
        "use_god_category": s2.get("use_god_category", "?"),
        "use_god_branch": sel.get("earthly_branch", "?"),
        "use_god_element": s2.get("use_god_element", "?"),
        "use_god_position": sel.get("position", "?"),
        "strength_level": s3.get("strength_level", "?"),
        "final_score": s5.get("final_score", "?"),
        "verdict": s5.get("verdict", "?"),
        "special_pattern": (s5.get("special_pattern") or {}).get("pattern"),
        "yingqi": timing.get("summary_text", "?"),
        "yingqi_branches": timing.get("key_branches") or [],
        "yingqi_months": timing.get("yingqi_months") or [],
        "yingqi_years": timing.get("yingqi_years") or [],
        "yingqi_dates": s5.get("yingqi_dates") or timing.get("yingqi_dates") or [],
        "reasoning_chain": rc_lines,
        "pattern_tags": [ln for ln in rc_lines
                         if isinstance(ln, str) and ("[格局]" in ln or "[格局要点]" in ln)],
        "empty_branches": h.get("empty_branches", []),
        "extra": extra,
        "classical_quotes": thinking.get("step5_synthesis", {}).get("classical_quotes", []) or h.get("classical_quotes", []),
        "human_narrative": human,
        "human_markdown": render_human_markdown(human),
    } | ({"_full": tc} if full else {})


def run_ids(ids: list[str], verbose: bool = True, profile_id: str | None = None) -> dict:
    """跑一批案例，返回可直接交给 evaluate.py 打分的结果结构。"""
    from functools import partial
    from analyze import resolve_profile
    selected = resolve_profile(profile_id)["id"]
    worker = partial(_run_one_liuyao_case, profile_id=selected)
    by_id = {c["id"]: c for c in load_cases()}
    results, errors = [], []
    cases = [by_id[cid] for cid in ids]
    if len(cases) <= 1:
        outcomes = [worker(case) for case in cases]
    else:
        workers = min(4, len(cases))
        ctx = multiprocessing.get_context("spawn")
        with concurrent.futures.ProcessPoolExecutor(
                max_workers=workers, mp_context=ctx) as pool:
            outcomes = list(pool.map(worker, cases, chunksize=1))
    for cid, ok, payload, tb in outcomes:
        if ok:
            results.append(payload)
            if verbose:
                print(f"{cid}: {payload['hexagram']}({payload['assembled_time']}) "
                      f"use={payload['use_god_category']}@{payload['use_god_branch']} "
                      f"verdict={payload['verdict']} 旬空={payload['empty_branches']}")
        else:
            exc = payload
            if verbose:
                print(f"{cid}: ERROR {exc}")
                print("\n".join(tb.strip().splitlines()[-5:]))
            errors.append({"id": cid, "error": str(exc)[:300]})
            results.append({"id": cid, "error": str(exc)[:200]})
    return {"split": "custom", "ids": ids, "total": len(ids),
            "cases": results, "errors": errors, "profile_id": selected}


def _run_one_liuyao_case(case: dict, profile_id=None) -> tuple[str, bool, object, str]:
    """顶层 worker：单例案例装配，供串行与 spawn 进程池共用。"""
    cid = case.get("id", "")
    try:
        return cid, True, run_case(case, profile_id=profile_id), ""
    except Exception as exc:
        return cid, False, str(exc), traceback.format_exc()
