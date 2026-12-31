# -*- coding: utf-8 -*-
"""八字科八字 · 古籍案例对齐评分（tune / holdout 分列出分，禁止混分）。

    python eval/evaluate.py --split tune
    python eval/evaluate.py --split holdout --verbose
    python eval/evaluate.py --split all --save
    python eval/evaluate.py --split external_holdout   # 外部独立集（永不调参，强弱 report-only）

（`scripts/` 下的兼容 shim 已于 521 批删除；请改用 `python bazi/eval/evaluate.py ...`，见 359 批。）

口径（务必连同分数一起阅读，SKILL.md 铁律三；方法学见 bazi/docs/EVAL-PLAN.md）：
  本脚本衡量的是**引擎输出与古籍案例要点的一致性**，不是现实世界预言命中率。

三条硬规则（方法论层面的自保，违反则分数没有意义）：
  1. **只评书上明写的量**。案例 `expected` 里不出现的键 = 该维度 N/A，
     **整项从分母剔除**（不是算错也不是算对）。
  2. **不评无客观标的的东西**：富贵层次、寿夭、六亲克应、具体吉凶年份一律不计分；
     这类内容可以原文抄进 `qualitative` 案例的 `notes`，但**不进分母**。
  3. **禁止用引擎输出反推 expected**。每例的 expected 都必须能指回 `book` + `location`
     的原文（`source_quote`）。不能指回的案例不入库。

维度与权重（单一真值源，总和 100；只计条目实际存在的维度）：
  四柱 24（每柱 6）/ 十神 16（每位 4）/ 藏干 8（每支 2）/ 调候 16（主 10 + 佐 6）/
  格局 12（名 8 + 成破救应 4）/ 从格 4 / 神煞 8 / 大运 12（顺逆 8 + 起运 4）

  权重刻意选成**能整除各自子项数**：否则"四柱对三柱"会算出 18.75 这种分量，
  取整后显示 72% 或 76%，与"四分之三"的直觉不符，也掩盖了真实误差。
  框架自检（一次性脚本）抓到过这个歧义。

调候与格局的关系（2026-10-09 订正，体例照 `SKILL.md` §二「判据分层」）：
  子平格局层为**体**（月令为本、透干通根，`pattern.py::strength_and_pattern` 主判），
  调候层为**用**（`ming_tables.TIAO_HOU` 查表结果作佐用与叙述素材）。
  ⚠ **本优先级只是口径声明：代码不做择优仲裁**。`pattern.py` 的 useful_gods 纯按
  strength 三分支取（见 `strength_and_pattern` 内 `if strength == "偏旺"` 那段），
  调候只把 `tiaohou_of()` 的查表结果原样透出——两层结论并列输出、互不覆盖，
  代码里既没有「格局压调候」也没有「调候压格局」的分支。
  2026-10 后新增的是**差异登记层** `yishu_core.conflict_resolution`（由 `analyze.py`
  调用）：它只把「调候主神/佐神的十神类 vs 格局喜忌类」的差别说清楚并标 label，
  **不替两层选优**——所以"未实现择优仲裁"这句仍然成立，读者不要把登记层当成裁决层。
  书源同样不支持排序：《穷通宝鉴》`data/sources/qiong_tong_bao_jian_dz.dz.txt:11` 作
  「过与不及，皆为乖道。故高者抑之使平，下者举之使崇，或益其不及，或损其太过。所以贵在
  折衷，归於中道，使无有余不足之累，即才官印食贵人驿马之微意也」——这是**抑高举下
  （＝调候侧）的总则**，并说格局诸神（才官印食）亦不出此折衷，**未给两层排先后**。
  此处旧写「二者冲突时格局优先，调候不凌驾格局——『贵在折衷』」，是挂着书源行号却与
  原文相反的措辞，已删。外部审计条目（编号 `OPT-qiong_tong_bao_jian_dz-03`；该编号未入库、无从回验，
  故此处只述其结论而不以之为据）的原建议写的恰是反方向的
  「以调候为体、格局为用」——该分歧留给裁决，本仓现按 §二 体例登记，改动前请先读这一段。

纳音取象格层（§二 判据分层的第二层）：**表已落地，但不参与评分**。
  `ming_tables.NAYIN_XIANGGE`（60/60 甲子齐，出处逐条对到
  `data/sources/wuxing_jingji_dz.dz.txt` 的行号）+ `nayin_xiangge_matched()`
  由 `analyze.py` 调用，只作**物性标签旁证**与报告并列显示；不计格、不参与
  `pattern` / `cong_ge` 判定——本评分器这两维仍只覆盖子平格局层。
  （2026-10-09 本段曾写「core 里既无 NAYIN_XIANGGE 也无 nayin_xiangge_matched()」，
  那是当时的实情；表现在在，故改述为「已落地、不评分」。表与
  `data/nayin_quxiang.json` 目前是两份记载，已由 `[14] 纳音双源同步` 机械守（`dev_tools/check.py`，第四批登记）。）
"""
from __future__ import annotations

import argparse
import concurrent.futures
import hashlib
import json
import multiprocessing
import os
import subprocess
import sys
import time
from pathlib import Path

DISC = Path(__file__).resolve().parents[1]
CORE = Path(__file__).resolve().parents[1] / "core"
for _p in (str(DISC / "scripts"), str(CORE)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from yishu_core.eval import run_eval, report  # noqa: E402
from yishu_core.runtime import force_utf8_stdio  # noqa: E402
from yishu_core.gate_kit import eval_report_dir  # noqa: E402

import analyze as analyze_mod  # noqa: E402
import chart as chart_mod  # noqa: E402
from lineage import rule_set_version  # noqa: E402

CASES_PATH = DISC / "data" / "cases" / "bazi_classical_cases.json"
EXTERNAL_PATH = DISC / "data" / "cases" / "bazi_external_cases.json"
OUT_DIR = DISC / "data" / "cache"   # 337 批 A3-2：评测生成物统一落 cache/，不再混进案例源目录


def _atomic_write_text(path: Path, text: str) -> None:
    """先写进程唯一临时文件再替换，避免并发读到半截 JSON 或互相覆盖。"""
    tmp = path.with_name(f"{path.name}.{os.getpid()}.tmp")
    tmp.write_text(text, encoding="utf-8")
    try:
        for attempt in range(40):
            try:
                os.replace(tmp, path)
                return
            except PermissionError:
                if attempt == 39:
                    raise
                time.sleep(0.1)
    finally:
        try:
            tmp.unlink(missing_ok=True)
        except OSError:
            pass

WEIGHTS = {
    "pillars": 24,      # 四柱，每柱 6
    "ten_gods": 16,     # 十神，每位 4
    "hidden_stems": 8,  # 藏干本气，每支 2
    "tiaohou": 16,      # 调候主神 10 + 佐神 6
    "pattern": 12,      # 格局名 8 + 成破救应 4
    "cong_ge": 4,       # 从格布尔
    "shensha": 8,       # 神煞集合
    "dayun": 12,        # 顺逆 8 + 起运 4
}
assert sum(WEIGHTS.values()) == 100, "维度权重之和必须是 100"

MODEL = "strict"

PILLAR_KEYS = ("year", "month", "day", "hour")


# ── 案例装载 ────────────────────────────────────────────────────────────────

def load_store() -> dict:
    if not CASES_PATH.is_file():
        return {"schema": "yi-bazi-cases/1", "splits": {"tune": [], "holdout": []},
                "cases": []}
    return json.loads(CASES_PATH.read_text(encoding="utf-8"))


def load_ids(split: str) -> list[str]:
    store = load_store()
    if split == "all":
        return [c["id"] for c in store.get("cases", [])]
    return list((store.get("splits") or {}).get(split) or [])


def load_cases() -> list[dict]:
    return list(load_store().get("cases", []))


def load_external_store() -> dict:
    """外部独立集（external_holdout，永不调参）。文件缺失 = 集未建，如实报 n=0。"""
    if not EXTERNAL_PATH.is_file():
        return {}
    return json.loads(EXTERNAL_PATH.read_text(encoding="utf-8"))


# ── 跑引擎 ──────────────────────────────────────────────────────────────────

def _pillars_to_datetime(pillars: dict) -> str | None:
    """案例若给了公历 `datetime` 就用它；只给四柱的案例无法反推公历，返回 None。"""
    return pillars.get("datetime")


def _run_one_bazi_case(item: tuple[str, dict | None, str, str | None]) -> tuple[str, dict]:
    """顶层 worker：单例 chart→analyze，供串行与 spawn 进程池共用。"""
    cid, case, gender_default, profile_id = item
    if case is None:
        return "missing_case", {"id": cid, "error": "案例不存在"}
    dt = _pillars_to_datetime(case.get("pillars") or {})
    gender = case.get("gender") or gender_default or "男"
    try:
        if dt:
            ch = chart_mod.chart(datetime_str=dt, gender=gender)
        else:
            gz = {k: (case.get("pillars") or {}).get(k) for k in PILLAR_KEYS}
            missing = [k for k, v in gz.items() if not v]
            if missing:
                msg = f"案例无公历 datetime 且四柱不全（缺 {'/'.join(missing)}）"
                return "missing_pillars", {
                    "id": cid,
                    "error": msg + "；无法起盘（不猜）",
                    "case": {
                        "id": cid,
                        "error": msg,
                        "expected_available": bool(case.get("expected")),
                    },
                }
            ch = chart_mod.chart_from_pillars(gz, gender=gender)
        an = dict(analyze_mod.analyze(ch, profile_id=profile_id))
        an["id"] = cid
        # 大运顺逆：analyze 未把它提到顶层，这里按同一内核口径补上（不新造判据）
        if not an.get("dayun_direction"):
            from yishu_core.ming_tables import dayun_direction
            year_stem = (ch.get("pillars") or {}).get("year", {}).get("stem") or ""
            if year_stem and gender:
                an["dayun_direction"] = dayun_direction(year_stem, gender)
        return "ok", an
    except Exception as exc:  # 引擎异常如实登记，不吞
        payload = {"id": cid, "error": f"{type(exc).__name__}: {exc}"}
        return "engine_error", {"error": payload, "case": dict(payload)}


def run_ids(ids: list[str], gender_default: str = "",
            cases_by_id: dict | None = None, *, profile_id: str | None = None) -> dict:
    """逐例跑 chart→analyze，收集引擎输出；多例时有界并行，结果顺序不变。

    案例给公历 datetime → chart（干支历换算）；只给四柱 → chart_from_pillars
    （直填，birth.datetime 置空、不猜公历；大运起运岁数按近似）。
    `cases_by_id` 供外部分片文件注入案例（缺省用主案例集）。
    """
    by_id = cases_by_id if cases_by_id is not None else {c["id"]: c for c in load_cases()}
    items = [(cid, by_id.get(cid), gender_default, profile_id) for cid in ids]
    if len(items) <= 1:
        results = [_run_one_bazi_case(item) for item in items]
    else:
        workers = min(4, len(items))
        ctx = multiprocessing.get_context("spawn")
        with concurrent.futures.ProcessPoolExecutor(
                max_workers=workers, mp_context=ctx) as pool:
            results = list(pool.map(_run_one_bazi_case, items, chunksize=1))

    out: dict = {"cases": [], "errors": []}
    for status, payload in results:
        if status == "missing_case":
            out["errors"].append(payload)
        elif status == "missing_pillars":
            out["errors"].append(payload["error"])
            out["cases"].append(payload["case"])
        elif status == "engine_error":
            out["errors"].append(payload["error"])
            out["cases"].append(payload["case"])
        else:
            out["cases"].append(payload)
    return out


# ── 打分 ────────────────────────────────────────────────────────────────────

def _na(value) -> bool:
    return value in (None, "", "?", [], {})


def _eng_pillars(eng: dict) -> dict:
    return {k: (eng.get("pillars") or {}).get(k, {}).get("ganzhi") for k in PILLAR_KEYS}


def _eng_ten_gods(eng: dict) -> dict:
    return {k: (eng.get("pillars") or {}).get(k, {}).get("ten_god") for k in PILLAR_KEYS}


def _set_ratio(offered, needed) -> tuple[float, str]:
    """集合命中比例（不给"多列即多中"的骑墙分）。"""
    needed = [str(x) for x in needed]
    if not needed:
        return 0.0, ""
    got = set(str(x) for x in offered)
    hit = len([x for x in needed if x in got])
    return hit / len(needed), f"{hit}/{len(needed)}"


def score_case(eng: dict, exp: dict, model: str) -> dict:
    """单例打分。返回 {dim: (earned, applicable_weight, note)}。

    **只处理 exp 里出现的维度**：没出现的键整个不进 dims —— 于是它既不进分子
    也不进分母（`yishu_core.eval.pct` 只对 dims 求和）。这是"只评书上明写的量"
    在代码层的落实。
    """
    dims: dict[str, tuple[int, int, str]] = {}

    # 1) 四柱（历法真值：错就是错）
    w = WEIGHTS["pillars"]
    x_p = exp.get("pillars")
    if not _na(x_p):
        want = {k: x_p.get(k) for k in PILLAR_KEYS if x_p.get(k)}
        got = _eng_pillars(eng)
        if want:
            hit = sum(1 for k, v in want.items() if got.get(k) == v)
            # 权重 24 能被 4 整除 → 每柱 6 分，"对三柱"恰好 18/24 = 75%，
            # 不出现 18.75 这种分量（否则取整会让读数在 72%~76% 之间抖）。
            earned = w * hit // len(want)
            dims["pillars"] = (earned, w,
                               f"{hit}/{len(want)} " + "/".join(
                                   f"{k}:{got.get(k)}" for k in want))

    # 2) 十神
    w = WEIGHTS["ten_gods"]
    x_g = exp.get("ten_gods")
    if not _na(x_g):
        want = {k: v for k, v in x_g.items() if v}
        got = _eng_ten_gods(eng)
        if want:
            hit = sum(1 for k, v in want.items() if got.get(k) == v)
            dims["ten_gods"] = (w * hit // len(want), w, f"{hit}/{len(want)}")

    # 3) 藏干（按支比对"本气是否命中"）
    w = WEIGHTS["hidden_stems"]
    x_h = exp.get("hidden_stems")
    if not _na(x_h):
        factors = eng.get("factors") or {}
        hit = tot = 0
        notes = []
        for pos, want_stems in x_h.items():
            if not want_stems:
                continue
            tot += 1
            got = list((factors.get(pos) or {}).get("hidden_stems") or [])
            main_ok = bool(got) and got[0] == want_stems[0]
            hit += 1 if main_ok else 0
            notes.append(f"{pos}{'√' if main_ok else '×'}")
        if tot:
            dims["hidden_stems"] = (w * hit // tot, w, f"{hit}/{tot} " + " ".join(notes))

    # 4) 调候（《穷通宝鉴》表对表：主神 10 分 + 佐神 6 分）
    w = WEIGHTS["tiaohou"]
    x_t = exp.get("tiaohou")
    if not _na(x_t):
        got = (eng.get("tiaohou") or {})
        main_ok = bool(got.get("main")) and got.get("main") == x_t.get("main")
        note = (f"引擎 {got.get('main') or '—'}/{got.get('assist') or '—'}"
                f" vs 书 {x_t.get('main')}/{x_t.get('assist') or '—'}")
        if x_t.get("assist"):
            assist_ok = bool(got.get("assist")) and got.get("assist") == x_t.get("assist")
            earned = (10 if main_ok else 0) + (6 if assist_ok else 0)
            dims["tiaohou"] = (min(earned, w), w, note)
        else:
            # 书只给主神：佐神「书上没写」= 不适用 → 适用权重只算主神 10，
            # 从分母剔除（规则1：没写的量既不进分子也不进分母），而不是拿 16
            # 当分母把没写的佐神记成扣分
            dims["tiaohou"] = (10 if main_ok else 0, 10, note)

    # 5) 格局（名 8 分 + 成破救应 4 分）
    # 适用权重 = 实际出现的子项权重之和：只记成败 → w=4；只记格名 → w=8；
    # 都记 → w=12。
    # ⚠ 行运成格变格缺口（第九十三批登记为可验收欠账；第一百零六批已备好回验材料，见下 ①）：
    # pattern.py::judge_pattern_cheng_bai() 仅论本命四柱成破，不参与大运/流年支行。
    # 书据《子平真诠评注》源L325 逐字「命之格局，成于八字，然配之以运，亦有成格变格之要权。其成格变格，较之喜忌祸福尤重。」
    # 书据二《穷通宝鉴》源L11 逐字「…即才官印食贵人驿马之微意也。行运亦如之，识其微意，则於命理之说，思过半矣。」
    #   ——同一条把本命层的「抑高举下／贵在折衷」通则**明确延伸到行运**，是运层判据可用的立据；
    #   但它只给方向（运亦须折衷），不给量级与优先序，故运层只能做**独立维度分列读数**，不得反写本命结论。
    #   （注：本段旧引的 `OPT-...-02`／`OPT-qiong_tong_bao_jian_dz-03` 系外部审计编号，本仓未入库，无从回验，
    #    故此处一律改引书源行号与本仓 CHANGELOG 批次；结论未变。）
    # —— 此行运触发层**已于 363 批以「分列读数」形态实现**：`dayun_cheng_bai`（`judge_dayun_cheng_bai`
    # 把 `dayun_ming_yindong` 已回验的结构标签命名为 成格引动/变格引动/填实引动/守局）。它仍是
    # **不参与对齐分**的单独读数层——下面这句「格局成败维度只反映本命静态结论」指的是 *评分维度*
    # （`pattern`/`pattern_cheng_bai` 仍只取本命），裁决层只作分列读数、不进 WEIGHTS、不覆写本命结论。
    # 为什么本仓不硬接（第九十三批取证＋第一百零三批复核）：
    # 堵点在**我们的结构化语料**，不在书——主评分语料实测 338 例（tune 60／holdout 278，
    # 2026-10-13 按 #39 清冗余后的实测更正；原注 670 例／138／532 系清出 342 例冗余**前**的口径），
    # 其中 `expected` 带行运字段的 **0 例**（整条案例文字里出现「运」者 19 例，均非结构化期望）；
    # 键频次实测：pillars·ten_gods·hidden_stems 各 214／tiaohou 113／pattern_cheng_bai 36／
    # cong_ge·from_kind·from_type 各 15（ten_gods／hidden_stems 由书载四柱机械派生回填，
    # AGENTS.md §三.4 定义式例外）；
    # **`dayun` 一维语料侧 0 例带期望**（`shensha` 自 169 批起 5 例书证回填，已非空转）
    # ⇒ 本维现为空转读数：加权分按 N/A 剔除，既不加也不减，
    # 读者不可把「八维已接」读成「八维已验」。
    # 但底本里"大运干支＋流年干支＋应验"同段的材料实测共 **119 处**：
    # 《滴天髓阐微》72（如源L421 逐字「初运壬子辛亥，暗冲巳午之火，荫庇有余」）、
    # 《神峰通考》15、《三命通会》14、《千里命稿》9（含起运折算例，如源L308
    #  逐字「必至己巳年正月十五日子时」、源L329 逐字「始行第一部乙丑运」）、
    # 《渊海子平》6、《五行精纪》2、《玉照定真》1。
    # ⇒ 缺的是"把原例转成可回验四柱＋运程的命例"这道工，不是书据；
    #   在结构化运程例存在之前接判据，等于把未验证的机制写进评分面。
    # 落地前置条件（按 SKILL.md 全门槛）：
    # ①【第一百零六批已做】可回验的行运命例已入库：`data/cases/bazi_dayun_cases.json` 12 例／20 段书判，
    #   由 `dev_tools/check_dayun_cases.py`（门禁 [18]）逐字回底本＋五虎遁＋运序连续＋**方向唯一**＋性别依书律复核；
    #   该集不参与对齐分（与 bazi_bing_yao_cases.json 同型），只作运层判据的见证与回验材料。
    # ②【第一百零八批已做·只标不判】`bazi_factors/dayun.py::dayun_ming_yindong` 落地五条运↔本命结构标签
    #   （补第三支／半合须含中神／运干引出本具之局／运支冲命支逐位／虚拱填实），各配一条逐字书例；
    #   门禁 `[18]` 引擎二层实测：12/12 例引擎排运与书列逐字一致、7 处书明言机制全部出标签，漏标即判红。
    #   该层**不参与格局成败判档**：`judge_pattern_cheng_bai()` 仍只论本命四柱，金标准指纹与两集分数均未动。
    #   ⇒ 本行上方「行运触发层未实现」的原话现应读作：**结构标签层已有，成格变格裁决层已于 363 批以分列读数形态落地**（`dayun_cheng_bai`，不进评分、不覆写本命结论）。
    # ③【第一百〇九／一百一十一批已做】分列本命/行运两维读数：`narrate.py`「行运引动」小节
    #   已并列岁层行；运层结论不得覆写本命结论，不得为对齐某例而加私有分支。
    # ④【第一百一十批已做】起运算术自检：《千里命稿》源L308／L329 两条**自足算例**（无需节气）
    #   已回验通过 2/2——干支序差＝书给岁数、运序合六十甲子连续、正月十五＋140/190 天投射＝六月初五／七月廿五；
    #   并断言 DAYS_PER_LUCK_YEAR==3（《神峰通考》源L2608 逐字「折除三日，为一岁」）。诚实划界：书之「再加 N 天」是
    #   交运日期，本仓 start_age 走「生日距节气日数÷3」，非同一量，未断言互等。
    # ⑤【第一百一十一／一百一十二／一百一十三／一百一十四批已做】岁支引动＋「X 星入墓」＋拱格两判据
    #   均已接：机制收拢为运岁**共用一处实现** `yindong_relations`，书据《神峰通考》源L2528「及岁支财神会局」＋
    #   《渊海子平》源L388「见庚子年」＋《千里命稿》源L1955「正官格，行墓运，即是官星入墓」；实测命中 13 处
    #   （含 DY009 己丑＝印星入墓）。拱格「又忌伤了日时」按书取得**两条明文判据**（《神峰通考》源L917「忌刑冲了日时拱位，
    #   又怕四柱中有伤日干七杀，皆拱不信禄贵」）落地为第八种机制（第一百一十三批），拱格落空裁为破拱
    #   （第一百一十四批，四处同证；异说源L1848 王郎中一造如实保留不抹平）。
    #   ⇒ 运层**结构标签层已齐**；**成格变格的裁决层已于 363 批落地**（分列读数，不参与对齐分）。
    #   书只给方向（「配之以运，亦有成格变格之要权」）不给量级与优先序，且主评分语料 `expected`
    #   带行运字段 0 例 ⇒ 接裁决＝把未验证机制写进评分面，不做；但「分列读数」形态（363 批）不进
    #   评分面，故不抵触——裁决层只把已回验的结构标签命名，不对齐分、不覆写本命结论。行运见证集现 12 例（含 成格变格 裁决期望）不参与对齐分。
    # ⑥【第三百六十五批：关账——「回填主评分语料行运键」实测判为**不可行**，非「尚未做」】
    #   三条证据（由门禁 [18]⑥ `corpus_gap_check` 现场重跑，非一次性断言）：
    #   · **无书证**：顺逆/起运/「N岁…行运」等决定性语汇扫 338 例全文 **0 命中**（广义「运」字
    #     仅 9 例，逐例登记语境：调候正文与吉凶断语，均无干支、无岁数）。
    #   · **起运对该类不可评**：52 例四柱-only 案例的 `start_age` **均为空值**——四柱无
    #     公历即无「距节气日数」，补到书证也拿不出可比对的引擎值。
    #   · **顺逆不能定义式回填**：顺逆是「年干阴阳×性别」唯一定义，按 §三.4 回填 338 例＝恒真、
    #     零信息。实测（临时副本，未落盘）：填 52 例后本维 holdout 0/0 → 51/51（100%）、tune 1/1，
    #     而均分 99.5／100.0 **一位未动**——恒真的 100% 维度可完全静默地长出来，与第一百六十八批
    #     「丢 214 例而均分不动」同型、方向相反；防它的是 [25] 的 0/0 锁（多一例即判红）。
    #   ⇒ **本维永久 N/A 是真实读数**，不进加权分；运层验证走见证集（[18] 二层 12/12 排运逐字一致）。
    #     书源侧命例级方向全库仅《滴天髓阐微》「此造运用逆行」1 处，另《千里命稿》4 个方向教学例
    #     （无日时柱）与 2 个起运算例（无四柱、年干支跨 60 年）皆不成可评命例。
    #   将来真收到带书证的案例，[18]⑥ 当场判红并要求回填。完整理据见 CONTRACT §六、EVAL-PLAN §五。
    name_na = _na(exp.get("pattern"))
    cb_na = _na(exp.get("pattern_cheng_bai"))
    if not (name_na and cb_na):
        w_app = (0 if name_na else 8) + (0 if cb_na else 4)
        strength = eng.get("strength") or {}
        earned, bits = 0, []
        if not name_na:
            ok = strength.get("pattern") == exp.get("pattern")
            earned += 8 if ok else 0
            bits.append(f"格{'√' if ok else '×'}")
        if not cb_na:
            got_cb = strength.get("pattern_cheng_bai")
            exp_cb = exp.get("pattern_cheng_bai")
            # BC012（763 批裁定）：书只判「成／败」两档；引擎的「救应成格」是成格子类，
            # 评分按二分类兼容，不把救应语强行升格为独立档。
            ok = got_cb is not None and (got_cb == exp_cb or
                                         (exp_cb == "成格" and got_cb == "救应成格"))
            earned += 4 if ok else 0
            bits.append(f"成败{'√' if ok else '×'}")
        dims["pattern"] = (min(earned, w_app), w_app, " ".join(bits))

    # 6) 从格（布尔 2 + 种类 1 + 真/假 1；书没写的子项从分母剔除）
    # 口径：可判级（《滴天髓》从象/假从章
    # 真从=绝无一毫生扶，假从=中有比劫暗生；kind 大类 从财/从官杀/从儿/
    # 从旺/从强/从势/从气）。判据缺口（三合化气/财生杀/透干印比无根边界）
    # 见 docs/CHANGELOG.md。
    w = WEIGHTS["cong_ge"]
    x_bool = exp.get("cong_ge")
    x_kind = exp.get("from_kind")
    x_type = exp.get("from_type")
    if not (_na(x_bool) and _na(x_kind) and _na(x_type)):
        strength = eng.get("strength") or {}
        w_app = 0
        earned = 0
        bits = []
        if not _na(x_bool):
            w_app += 2
            eng_cong = bool(strength.get("from_kind"))
            ok = eng_cong == bool(x_bool)
            earned += 2 if ok else 0
            bits.append(f"从{'√' if ok else '×'}")
        if not _na(x_kind):
            w_app += 1
            ok = (strength.get("from_kind") or "") == x_kind
            earned += 1 if ok else 0
            bits.append(f"类{'√' if ok else '×'}({strength.get('from_kind') or '—'})")
        if not _na(x_type):
            w_app += 1
            ok = (strength.get("from_type") or "") == x_type
            earned += 1 if ok else 0
            bits.append(f"真/假{'√' if ok else '×'}({strength.get('from_type') or '—'})")
        dims["cong_ge"] = (min(earned, w_app), w_app, " ".join(bits))

    # 7) 神煞（期望集合的命中比例；多出不算错——神煞流派差异大）
    # 书证现状（第一百六十九批实测）：以引擎神煞基名 19 项（机械抽自 core/yishu_core/
    # shensha.py 的 `_add(` 字面量／f-string／`"name":` 三类写法）扫主评分语料 338 例的
    # source_quote+note，命中 5 例：MT521「且见羊刃」＋ ZP006/ZP007/ZP031/MT550 书作异名
    # 「阳刃」（阳干之刃，与羊刃同义，expected 存引擎规范名）——5 例全部回填，其余 333 例
    # 书文 0 处提及神煞名、维持空档。变体名普查（咸池/贵人/天德/文曲…）0 命中，故
    # 「书无明写」这一句是**扫全后**的结论，不是名字没扫到。适用例数由
    # dev_tools/check_dim_lock.py [25] 双向锁死（多了也判红，防引擎反推自证）。
    w = WEIGHTS["shensha"]
    x_s = exp.get("shensha")
    if not _na(x_s):
        offered = [s.get("name") for s in (eng.get("shensha") or [])]
        ratio, note = _set_ratio(offered, x_s)
        dims["shensha"] = (int(w * ratio), w, note)

    # 8) 大运（顺逆一致 8 分；首运起运岁数误差 ≤1 岁再得 4 分）
    # 分母只算**书实际写了的子项**（同 tiaohou 只注主神那段写明的
    # 「规则1：没写的量既不进分子也不进分母」）——pattern 只注格名记 8/8 也照此办，
    # 唯本维旧口径固定拿 12 当分母：只注顺逆的例即使答对也只记 8/12＝66.7%，
    # 书没写的起运岁数被记成扣分（只注起运则 4/12＝33.3%）。分母改为
    # w_app = 实际出现的子项权重之和（顺逆 8 ＋ 起运 4）。**当前两集 0 例带
    # dayun 期望 ⇒ 本修不改任何读数（§四.7 读数不动属预期）**；它清的是
    # 「一旦接上只注顺逆的例就会被静默压分」这个潜伏缺陷（第一百六十九批）。
    # 365 批关账：这个 0 不是待办而是真实读数——书文侧无书证（决定性语汇 0/338）、
    # 四柱-only 例的引擎起运是占位常数（不可比）、顺逆是定义式（回填＝自证）。
    # 证据与判据见上方 ⑥ 段与门禁 [18] 第⑥段 `corpus_gap_check`；本维保持 N/A，
    # 650 批把「双端断链」取证到三处：① 行运语料根本不在评分装载里（只作 [18] 见证）；
    # ② 路径/形态不同（嵌套 expected.dayun.排法 vs 本函数读的顶层 dayun_direction）；
    # ③ 词汇不同（引擎 forward/backward vs 书「顺行/逆行」，而下面按 `==` 硬比）；
    # 且归一后顺逆 12/12 一致（定义式必然），接上＝自证；起运侧 0 例带岁数。见
    # `tests/dayun_dual_break_test.py` 与 `references/bazi_dayun_dual_break.md`。    w = WEIGHTS["dayun"]
    x_dir, x_age = exp.get("dayun_direction"), exp.get("dayun_start_age")
    if not _na(x_dir) or not _na(x_age):
        w_app = (8 if not _na(x_dir) else 0) + (4 if not _na(x_age) else 0)
        dayun = eng.get("dayun") or []
        earned, bits = 0, []
        if not _na(x_dir):
            got = eng.get("dayun_direction")
            ok = got is not None and got == x_dir
            earned += 8 if ok else 0
            bits.append(f"顺逆{'√' if ok else '×'}({got})")
        if not _na(x_age):
            if dayun and dayun[0].get("start_age") is not None:
                delta = abs(float(dayun[0]["start_age"]) - float(x_age))
                ok = delta <= 1.0
                earned += 4 if ok else 0
                bits.append(f"起运{'√' if ok else f'×Δ{delta:.1f}'}")
            else:
                bits.append("起运×缺")
        dims["dayun"] = (min(earned, w_app), w_app, " ".join(bits))

    return dims


# ── 报告与防骑墙 ────────────────────────────────────────────────────────────

# 各维度的随机期望基线（"多选一"维度的骑墙警戒线）。
# 只报命中率而不报基线 = 骑墙；这里把基线连同读数一起打出来。
RANDOM_BASELINE = {
    "pillars": 1.0 / 60,        # 单柱干支 60 甲子中取一
    "ten_gods": 1.0 / 10,       # 十神中取一
    "hidden_stems": 1.0 / 10,   # 天干十中取一
    "tiaohou": 1.0 / 10,        # 调候主神十干取一
    "pattern": 1.0 / 12,        # 正格十二名取一
    "cong_ge": 0.5,             # 布尔 2/4；种类 1/8、真/假 1/2 另计（见维度明细）
    "shensha": 1.0 / 16,       # 引擎 shensha_of_chart 可安出基名 16 项（全表 19 项，
                               # 另 3 项禄神/红艳/天喜只在择吉安星里出、本维不评；
                               # 第一百六十九批实测改，原注「约 30 项」系表规模的旧估）
    "dayun": 0.5,               # 顺逆布尔
}

MIN_N_FOR_PCT = 20          # 集合 n 低于此值不报"百分比式"结论
MIN_APPLICABLE_FOR_PCT = 5  # 单维度 applicable 低于此值只报命中数


def print_dim_detail(res: dict) -> None:
    """三列明细。**「命中」= 该例在该维度拿满该维度权重**（不是子项计数）。

    口径要统一：`yishu_core.eval` 的数就是"满分例数"，子项计数只在 note 里出现。
    两者混在一张表里会让人把"四柱对三柱"读成 0 命中（框架自检抓到过这个歧义）。
    """
    print("\n维度明细（满分例数 / 适用例数 / N/A 例数｜该维度的判据痕迹）：")
    notes = {}
    for row in (res.get("rows") or []):
        for k, v in (row.get("dims") or {}).items():
            if len(v) > 2 and v[2]:
                notes.setdefault(k, []).append(v[2])
    for k, v in (res.get("dims") or {}).items():
        base = RANDOM_BASELINE.get(k)
        base_s = f"  随机基线≈{base * 100:.1f}%" if base else ""
        if v["applicable"] == 0:
            rate = f"—（本集合无适用案例，n/a={v['na']}）"
        elif v["applicable"] < MIN_APPLICABLE_FOR_PCT:
            rate = f"满分 {v['full']}/{v['applicable']}（适用数 <{MIN_APPLICABLE_FOR_PCT}，不报百分比）"
        else:
            rate = f"{v['rate']}%{base_s}"
        print(f"  {k:<14s} {v['full']:>3d}/{v['applicable']:<3d}  n/a={v['na']:<3d} {rate}")
        for note in notes.get(k, [])[:3]:
            print(f"      · {note}")


# ── 强弱外部读数（report-only，照六爻应期日/月/年分列范式：只报数，不设新门槛） ──

# 书源衰旺类别 → 引擎三档的大类化（与 ZC 集 kind 大类化同范式）。
# 引擎粒度只有三档，映射只向"旺侧/衰侧"归并，不得倒推书源原词。
STRENGTH_BOOK_CATEGORY = {
    # 首批（衰旺章类别词）
    "太旺": "偏旺", "旺极": "偏旺", "衰": "偏弱", "太衰": "偏弱", "衰极": "偏弱",
    # 第二批（章外判语，2026-10-04h；纳入规则见案例文件 _provenance.batch2_rule）
    "旺矣": "偏旺", "衰弱": "偏弱", "虚弱": "偏弱", "虚弱极": "偏弱",
    # 第三批（中和带补白，2026-10-05h；纳入规则见案例文件 _provenance.batch3_rule）
    "中和纯粹": "中和", "中和之象": "中和", "中和之气": "中和",
    # 第四批（无极类词补遗，2026-10-05k；纳入规则见案例文件 _provenance.batch4_rule）
    "身弱": "偏弱", "身旺": "偏旺",
}


def strength_tally(engine_out: dict, base_by_id: dict, ids: list[str]) -> list[dict]:
    """逐例对齐强弱标签：expected.strength（由书源类别大类化而来） vs 引擎 强弱。"""
    by_e = {c.get("id"): c for c in engine_out.get("cases", [])}
    rows = []
    for cid in ids:
        b = base_by_id.get(cid)
        e = by_e.get(cid)
        if b is None or e is None:
            continue
        exp = b.get("expected") or {}
        want = exp.get("strength")
        if not want:
            continue
        got = (e.get("strength") or {}).get("strength") or ""
        rows.append({"id": cid, "want": want, "got": got, "hit": got == want,
                     "book_category": exp.get("strength_book_category") or ""})
    return rows


def print_strength_reading(rows: list[dict]) -> None:
    hit = sum(1 for r in rows if r["hit"])
    print(f"\n强弱对齐（external_holdout · report-only，不设门槛、非命中率）：{hit}/{len(rows)}")
    for r in rows:
        if not r["hit"]:
            print(f"  · {r['id']}: 书源「{r['book_category']}」→ 期望 {r['want']}"
                  f" vs 引擎 {r['got'] or '—'}")
    print("  口径：书源类别按大类化映射（逐批映射表与纳入规则以案例文件 _provenance 为唯一权威："
          "首批 太旺/旺极→偏旺、衰/太衰/衰极→偏弱；第二批 旺极/旺矣→偏旺、衰弱/虚弱/虚弱极→偏弱；第三批 中和纯粹/中和之象/中和之气→中和；第四批 身弱→偏弱、身旺→偏旺）。本集永不调参。")


def _engine_git_key(ids, profile_id: str | None = None) -> str:
    """引擎输出缓存的键：git 状态（HEAD＋工作树 diff＋status）＋ ids。

    任何被跟踪文件改动或新增未忽略文件都会让键变→缓存失效，**绝不返回陈旧分数**；
    只缓存 engine_out（打分 res 每次重算，避免 N/A 计数累加漂移）。只用 git 状态而非
    手工挑选输入文件，宁可能够多失效，也不冒漏输入导致陈旧的风险。
    """
    def _git(*a):
        try:
            return subprocess.run(["git", "-C", str(DISC.parent), *a], capture_output=True).stdout
        except Exception:  # noqa: BLE001
            return b""
    h = hashlib.sha256()
    h.update((profile_id or "default").encode())
    h.update(rule_set_version().encode())
    for module in sorted((DISC / "scripts").rglob("*.py")):
        h.update(module.relative_to(DISC).as_posix().encode())
        h.update(module.read_bytes())
    h.update(_git("rev-parse", "HEAD"))
    h.update(_git("diff", "--binary", "HEAD"))
    h.update(_git("status", "--porcelain"))
    h.update(("ids:" + "\n".join(map(str, ids))).encode())
    return h.hexdigest()


def main() -> int:
    global CASES_PATH
    force_utf8_stdio()
    ap = argparse.ArgumentParser(
        description="八字科八字古籍案例对齐评分（非现实预测命中率；方法学见 docs/EVAL-PLAN.md）")
    ap.add_argument("--profile", action=analyze_mod._OnceAction, help="独立评测指定口径")
    ap.add_argument("--split", choices=["tune", "holdout", "all", "external_holdout"],
                    default="all")
    ap.add_argument("--ids", nargs="*", help="指定案例 ID，优先于 --split")
    ap.add_argument("--cases", type=Path,
                    help="覆盖主案例集路径（自检夹具只走系统临时目录，不得指向 data/cases/）")
    ap.add_argument("--stage", choices=["run", "score", "all"], default="all")
    ap.add_argument("--engine-file", type=Path, help="已有的引擎输出（配合 --stage score）")
    ap.add_argument("--verbose", action="store_true")
    ap.add_argument("--save", action="store_true", help="写出 JSON 明细到 data/cache/")
    args = ap.parse_args()

    try:
        profile = analyze_mod.resolve_profile(args.profile)
    except analyze_mod.ProfileSelectionError as exc:
        ap.error(str(exc))
    suffix = "_" + profile["id"] if args.profile else ""
    if args.profile:
        print("评测口径：" + profile["id"])
    if args.cases:
        CASES_PATH = args.cases.resolve()

    external = args.split == "external_holdout"
    ext_store = load_external_store() if external else {}
    if args.ids:
        ids, label = args.ids, "custom"
    elif external:
        ids, label = list((ext_store.get("splits") or {}).get("external_holdout") or []), args.split
    else:
        ids, label = load_ids(args.split), args.split

    store = load_store()
    if not ids:
        print(f"=== 八字科 [{label}] 尚无案例（n=0）===")
        src = EXTERNAL_PATH if external else CASES_PATH
        print("  cases 文件：" + str(src.relative_to(DISC)))
        print("  这不是「无结果」，是「还没有尺子」。建集规范见 bazi/docs/EVAL-PLAN.md 第三节。")
        print("  口径提醒：只评书上明写的量；未记录的维度记 N/A 并从分母剔除。")
        n_cases = len(store.get("cases") or [])
        if n_cases:
            print(f"  注：cases 里已有 {n_cases} 条案例，但 splits 未把它们分配进来。")
        return 0

    if args.stage == "score" and args.engine_file:
        loaded = json.loads(Path(args.engine_file).read_text(encoding="utf-8"))
        engine_out = loaded.get("engine_output", loaded)
        for row in engine_out.get("cases", []):
            saved = (row.get("profile") or {}).get("id")
            if not row.get("error") and (saved or args.profile) and saved != profile["id"]:
                ap.error("指定评测口径与引擎记录不符或记录缺少口径")
        label = f"{label}(cached)"
    else:
        _cache_ok = (not args.cases) and (not args.ids)
        _cache_path = OUT_DIR / "engine_cache" / f"cache_{label}{suffix}.json"
        _ckey = _engine_git_key(ids, args.profile) if _cache_ok else None
        engine_out = None
        if _cache_ok and _cache_path.exists():
            try:
                _cc = json.loads(_cache_path.read_text(encoding="utf-8"))
                if _cc.get("key") == _ckey and list(_cc.get("ids") or []) == list(ids):
                    engine_out = _cc["engine_output"]
                    print(f"引擎缓存命中（{label}）：跳过 {len(ids)} 例 chart→analyze")
            except (OSError, ValueError, KeyError):
                engine_out = None
        if engine_out is None:
            print(f"运行 {len(ids)} 例（{label}）…")
            cases_by_id = {c["id"]: c for c in ext_store.get("cases", [])} if external else None
            engine_out = run_ids(ids, cases_by_id=cases_by_id, profile_id=args.profile)
            if _cache_ok:
                try:
                    _cache_path.parent.mkdir(parents=True, exist_ok=True)
                    _atomic_write_text(
                        _cache_path,
                        json.dumps({"key": _ckey, "ids": list(ids), "engine_output": engine_out},
                                   ensure_ascii=False))
                except OSError:
                    pass

    if external:
        base = {c["id"]: c for c in ext_store.get("cases", [])}
    else:
        base = {c["id"]: c for c in load_cases()}
    res = run_eval(engine_out, base, ids, WEIGHTS, score_case, MODEL, label, args.verbose)

    # N/A 计数：run_eval 只统计 score_case **返回过**的维度，于是"基准未记"
    # （维度整个没进 dims）与"该维度不存在"在表里长得一样。这里按"进入打分的行"
    # 逐例比对补记 N/A —— 三列（命中/适用/N/A）必须自解释，否则读者会把
    # "书上没写"误读成"引擎没算"。
    scored_rows = [r for r in res.get("rows", []) if "dims" in r]
    for row in scored_rows:
        for k in WEIGHTS:
            if k not in row["dims"]:
                res["dims"][k]["na"] += 1

    # 外部集专属报告（report-only，永不调参）：
    #  · 强弱读数照旧逐例对齐（如 30/45 这类数字不变）；
    #  · 已建 expected 的加权维度（如十神）走 print_dim_detail 逐维度报命中率，
    #    不报"被 N/A 稀释的整卷平均分"——N/A 多的维度自动标 n/a，不计入分母。
    if external:
        unrunnable0 = [c for c in engine_out.get("cases", []) if "error" in c]
        rows = strength_tally(engine_out, base, ids)
        if rows:
            print_strength_reading(rows)
        else:
            print("外部集案例无 strength expected（纳入规则见案例文件 _provenance）")
        if unrunnable0:
            print(f"不可跑 {len(unrunnable0)} 例（不计分，如实登记）：")
            for c in unrunnable0:
                print(f"  · {c.get('id')}: {c.get('error')}")
        # 逐维度明细（full/applicable/na + 命中率；N/A 标 n/a，不稀释、不计入分母）
        print_dim_detail(res)
        errored0 = [e["id"] for e in engine_out.get("errors", [])]
        if errored0:
            print(f"\n引擎报错 {len(errored0)} 例：{', '.join(errored0)}")
        return 1 if (errored0 or unrunnable0) else 0

    # 非 external：沿用原 early-return（全无 scored 维度时只报强弱，不报稀释均分）
    if scored_rows and all(r.get("applicable", 0) == 0 for r in scored_rows):
        rows = strength_tally(engine_out, base, ids)
        unrunnable0 = [c for c in engine_out.get("cases", []) if "error" in c]
        if unrunnable0:
            print(f"不可跑 {len(unrunnable0)} 例（不计分，如实登记）：")
            for c in unrunnable0:
                print(f"  · {c.get('id')}: {c.get('error')}")
        if rows:
            print_strength_reading(rows)
        else:
            print("外部集案例无 strength expected（纳入规则见案例文件 _provenance）")
        errored0 = [e["id"] for e in engine_out.get("errors", [])]
        if errored0:
            print(f"\n引擎报错 {len(errored0)} 例：{', '.join(errored0)}")
        return 1 if errored0 else 0

    report(res)

    # 不可跑的案例要**单独点名并说明原因**（典型：案例只给四柱没给公历）。
    # 放在"无可用结果"提前返回**之前**——否则最需要解释的那种情况（全部不可跑）
    # 恰好什么都不说。
    unrunnable = [c for c in engine_out.get("cases", []) if "error" in c]
    if unrunnable:
        print(f"\n不可跑 {len(unrunnable)} 例（不计分，如实登记）：")
        for c in unrunnable:
            print(f"  · {c.get('id')}: {c.get('error')}")

    if res["avg"] is None:
        print("无可用结果（案例未给公历 datetime，或全部引擎报错）")
        return 1

    print_dim_detail(res)

    if res["n"] < MIN_N_FOR_PCT:
        print(f"\n⚠ 集合 n={res['n']} < {MIN_N_FOR_PCT}：以上均分**不足以**支撑任何"
              f"「准确率式」结论，只作回归审计用。报分时请连 n 一起写。")
    print("提示：本分数衡量的是与古籍案例要点的一致性，不代表现实预测命中率；"
          "富贵层次/寿夭/六亲克应等无客观标的者一律不计分（EVAL-PLAN §2.2）。")

    errored = [e["id"] for e in engine_out.get("errors", [])]
    if errored:
        print(f"\n引擎报错 {len(errored)} 例：{', '.join(errored)}")

    if args.save:
        report_dir = eval_report_dir(OUT_DIR)
        report_dir.mkdir(parents=True, exist_ok=True)
        out = report_dir / f"eval_{label}{suffix}.json"
        _atomic_write_text(out, json.dumps({"results": res, "engine_output": engine_out},
                                           ensure_ascii=False, indent=2) + "\n")
        print("明细 →", out)
    return 1 if errored else 0


if __name__ == "__main__":
    raise SystemExit(main())
