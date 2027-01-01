# -*- coding: utf-8 -*-
"""一条命令跑完全部质量门：`python dev_tools/check.py [--only eval calendar]`

  python dev_tools/check.py            # 全部检查
  python dev_tools/check.py --fast     # 跳过耗时的两套案例评测
  python dev_tools/check.py --raise    # 把当前实测值写回基线（确认改进后才用）

  --only 逗号与空格等价（`--only eval,calendar` 同 `--only eval calendar`）；给的名字一个
  都对不上就报错、列出可用项并退出码 2——不会"零门执行却打印通过"。

门槛设计（见 SKILL.md）：
  · 历法自检、段落产出冒烟 —— 必须全绿，任何回退即失败
  · 思维链用例、古籍回归、tune/holdout 对齐分 —— **只准前进不准后退**：
    与 BASELINE 比较，低于基线即失败。基线是 2026-09-22 重建评分器后的实测值，
    不是"理想值"；M1/M2 修好后用 --raise 抬上去。916 批已按实跑把
    tune／holdout／tune_top1 抬到 97.9／93.6／64.7（C1 分母修正后的稳定值）。
"""
from __future__ import annotations
# eval/ 上 path（相对 __file__ 定位；禁止硬编码本机绝对路径）
import sys as _sys
from pathlib import Path as _P
_ed = str(_P(__file__).resolve().parents[1] / "eval")
if _ed not in _sys.path:
    _sys.path.insert(0, _ed)

import argparse
import concurrent.futures
import json
import re
import subprocess
import sys
import threading
from pathlib import Path

DISC = Path(__file__).resolve().parents[1]          # 学科根：liuyao
sys.path.insert(0, str(DISC / "scripts"))
from kernel_path import kernel_dir as _kernel_dir, repo_root as _repo_root  # noqa: E402
REPO = _repo_root(__file__)                          # 学科根：core 的父目录
ROOT = DISC                                          # 兼容旧变量名：脚本与数据以学科根为基准
sys.path.insert(0, str(_kernel_dir(__file__)))
from yishu_core.gate_kit import (  # noqa: E402
    eval_metrics as _kit_eval_metrics,
    measure as _kit_measure,
    run_step as _run_step,
)
from yishu_core.runtime import force_utf8_stdio  # noqa: E402

BASELINE_FILE = ROOT / "dev_tools" / "check_baseline.json"


def _project_header(text: str) -> dict:
    """零依赖最小 TOML 读取：只取 [project] 段内的 name/version/dynamic。

    pyproject 只被此检查用，不值得引入 tomllib/tomli 依赖（Python 3.10 兼容）。
    """
    section = None
    out: dict = {}
    for line in text.splitlines():
        stripped = line.strip()
        if stripped.startswith("["):
            section = stripped[1:stripped.rfind("]")].strip()
            continue
        if section != "project" or "=" not in stripped:
            continue
        key, _, raw = stripped.partition("=")
        key, raw = key.strip(), raw.strip()
        if key == "dynamic":
            m = re.search(r"\[([^\]]*)\]", raw)
            items = (m.group(1) if m else "").split(",")
            out[key] = [v.strip().strip('"').strip("'")
                        for v in items if v.strip()]
        elif key in ("name", "version"):
            out[key] = raw.strip('"').strip("'")
    return out

BASELINE = {
    "calendar": 16,        # 历法自检通过项数（共 16）
    "ordering": 23,        # 爻序断言通过项数（共 23）——P0 事故看门狗
    "smoke": 36,           # 有产出的分析段（361 批：s5_10 改为走 narrative_assembly 重建推理链、
                           # 恒真断言改成目标键/非空后 36/36，基线抬到全量；渲染面由 [25] 守）
    "classical_tables": 36,  # 997 批增临日解破与进退候实（`tests/classical_tables_test.py`）。
                             # 此前 580–582 三批把「书上有、代码无」的规则都做成了断言，却没有
                             # 任何门在跑——写进文档的保险从未兑现。例数由脚本汇总行给出，
                             # 这里只做地板；新增用例须同步抬基线（只准前进）。
                             # 587 批加四条：三墓判据（_is_real_tomb）、静旺逢值提首位、被合两支冲日（_he_chong_days）、空＋回头生墓日填实先行（_empty_fill_first）；589 批加一条：动而化合冲开合神（_huahe_break_day）；590 批加一条：出空标签只落「动空／化空」两条结构（_collect_pattern_tags）；591 批加一条：月建合世（_collect_pattern_tags）；592 批加一条：绝处逢生的结构判据（化绝＋日月动爻生，_collect_pattern_tags）；593 批加一条：卦之反吟按经卦相冲（_collect_pattern_tags）；598 批加一条：仇神发动而原神无救护（step4 效应分档）；599 批加一条：忌神动化绝＝无力之忌神（step4 效应分档）；600 批加一条：原神动化绝按日月生扶分档（step4 效应分档）；601 批加一条：仇神化进＝背书义（step4 效应分档）；603 批加一条：用神化绝按日月生扶分档（step4 效应分档）；605 批加一条：忌神与原神同动＝无力之忌神（step4 效应分档）；607 批加一条：忌神与仇神同动＝如斧戟之忌神（step4 效应分档）；613 批加一条：用神化退神「冲变出之支」应期（timing.huatui_chong_branch）；614 批审计两条（应期召回已满／功名类取用不唯一，均不改代码）
                             # （_promote_value_first）——后者是本批唯一的引擎能力改动。
    "chain_tests": 12,     # /12（361 批：case_07 与 reg_07 oracle 统一后 12/12，基线抬到全量）
    "regression": 19,      # /19（364 批抬到全量 19：reg_02 由红转绿，且是**引擎侧**修好的，                           # 不是改考卷——用神官鬼亥水动而逢日辰寅合，旧码在 step4 判
                           # 「用神被合绊」−0.2、在 step5 又按《卜筮正宗》「切近有力」判 +0.5，
                           # 同一条合两层反号，合绊净成加分，把该例从 −0.32 抬到 +0.18「平吉」。
                           # 按《增删卜易》源L738「动而逢合，合谓之合绊」把动用神那半改回合绊后
                           # 得 −0.32「凶」，与《黄金策》古典断凶一致。详见 [40] 合绊极性门。
                           # 362 批的 reg_09 校勘（改「方向不可评」）仍有效，不因抬基线而回滚。
                           # 再多退一例即拦）
                            # 历史沿革（旧计数注释，保留出处）：
                            # 2026-10-10 第十四批：7 例 fixture 的日期/爻数组与自身书证
                            # 对不上，校勘后 reg_13 由"假基准下的蒙对"变为真通过，11→12；
                            # 第十五批：补「近病＋卦逢六冲即愈」（源L17/L19/L21/L23）
                            # 并把 reg_01 的判词依源L539「果于丑日起床」改正，12→13；
                            # 第十七批：补「泄用之神」定价（用神生动爻，源L1662
                            # 「如世去生助他爻，泄尽自己之气也」——第五态此前落闲神恒计 0），
                            # reg_14 的动变断言依其数组实情改记 N/A，13→14）
    # 退化 2 例（旧表"隔一支配对"把寅→卯误判为"化合"零分）逐条解释：
    #   reg_05（占求财·妻财伏藏·寅→卯 子孙原神化进）：旧表判化合 net_event≈0 → 平吉2.71→PASS；
    #     新书源同五行对 → 化进神 → net_effect+3.5 → 大吉5.16→ 方向 band ≠ expected(mixed)→FAIL。
    #     书源据：《增删卜易》L1120/L1122「寅化卯进也」五源同证（见 commit 3bf717f）。
    #   reg_13（占子病·伏神得出·旺衰）：因进神表修正关联的 step3 旺衰评分从3.5→3.8,
    #     越过 medium 区间上限(0.5≤score<3.5)→ 旺衰断言 FAIL。方向、区间均 OK（dir=band=OK）。
    # 三条不动保护：① ADVANCE_PAIRS 五源同证是书源被动过，不可回退；② 不为让这 2 例回去而开
    #    case-specific 分支（违 SKILL.md）；③ 退化代价已计入：tune 97.2/holdout 90.2
    #    均稳超基线 93.9/85.7，wikisource_direction 24/38→28/38 净+4，是净正改进。
    # ── 2026-10-10 基线上抬 8→11 / 9→11（只准前进，非凑绿）──
    # 两处判据修正各自的实测效果（同一批用例、同一份金标准输入集）：
    #   ① step4 4.3c 去进退神重复计分（旧块加的是**不含角色**的 ±2~3.5，
    #      把 4.3a/b 已按角色定好号的 忌神化进 −1.0 反盖成正）→ reg_05 回绿，
    #      正是上面那条「net_effect+3.5 → 大吉5.16 → band≠mixed」的老账，
    #      同时净效应量级从 7.15/−6.79 回到 ±3 带内；
    #   ② 原神化退只在休囚时减力（《增删卜易》L541 旺相即能生用，
    #      L551 第三款作无力的原话是「元神**休囚**动化退神」）→ reg_03/case_03 回绿。
    # （第两百八十九批登记对齐）上批注曾记「仍红 6 例 reg_01/07/17/13/14/16/18」
    # ——该状态已过期：reg_07 于 162 批按书二分对齐改 expected（断言凶无书据）、
    # reg_01/17/18 属「逐字档不符但在可接受区间内」（信息项，不计失败），
    # 门 [4] 现为 19/19 全绿（280/281 批实测）。历史归因原文见 2026-10-10 批
    # CHANGELOG；fixture 卦名/角色定价类缺口后续批次的校勘记录同档可查。
    # 外部集历史记（2026-10-10）：wikisource_holdout 66.9→63.1 的 verdict/score
    # 打架形态，后被 280 批 step5 覆写链归因吸收，见两批 CHANGELOG。
    # ── 2026-11-20 916 批：C1（810 批分母剔除 applicable=0）已落地，G1 按实跑抬地板 ──
    # 抬前 93.9／85.7／58.8 是 2026-09-22 评分器重建时的实测值；810 批后 tune 97.9、
    # holdout 93.6、tune_top1 64.7 已稳定多批，旧地板允许 4.0／7.9／5.9 的无感回退。
    # 只抬地板、不改评分器；holdout_top1 本就等于实跑 50.0，不动。
    # 时间边界正确性批（2026-11-24）：默认口径由 day（交节日整日切换）改为 instant（交节
    # 瞬间分柱）。两套口径读数**新旧不可比**；下表 BASELINE 是现行 instant 口径实测值，
    # BASELINE_DAY_LEGACY 保留旧 day 口径历史读数仅作归档，不参与现行判分。
    "tune": 97.2,          # 古籍对齐分 strict，n=20，instant 口径实测（2026-11-24）
    "holdout": 93.6,       # 古籍对齐分 strict，n=12（未参与调参），instant 口径实测与旧值持平
    "tune_top1": 64.7,     # 主应期命中率 %（此列的对照应是**单支断言零模型**：均匀 1/12=8.3%；
                            # 基线注里的 ~38 是「全池覆盖零」，属 loose 的对照——第一百八十一批
                            # 更正类别配对，数字基线不动、行为零改动）
    "holdout_top1": 50.0,
}
# 旧 day 口径历史读数（整日切换，无古籍明文；与 instant 不可比，仅归档不判分）。
BASELINE_DAY_LEGACY = {"tune": 97.9, "holdout": 93.6, "tune_top1": 64.7, "holdout_top1": 50.0}
# 基准应支平均名次：越小越好，单独按上限把关
BASELINE_MAX = {"tune_rank": 2.0, "holdout_rank": 1.7}

PATTERNS = {
    "chain_tests": r"Passed:\s*(\d+)/(\d+)",
    "classical_tables": r"Passed:\s*(\d+)/(\d+)",
    "regression": r"总通过:\s*(\d+)/(\d+)",
    "smoke": r"有产出:\s*(\d+)",
}


ENC_WITNESS: list[str] = []

# 817 批：步级超时查表（秒）。默认帽 60s（与八字同口径）；本表只覆盖实测需要放宽的步，
# 帽 = standalone 三次实测 max×1.6~2.0 向上取整，依据见 scratch/batch-entry-817.md。
# 817 安静机实测：六爻最慢步 cli_encoding max 12.85s、余量 4.67×，暂无步需要放宽。
STEP_TIMEOUTS: dict[str, int] = {
    # 第九百八十七批：文档活引用自测 standalone 约 33s，并发编排争用下曾超 60s 判假红；
    # 按 817 批同款口径放宽到 120s，不放宽任何门判据，只让结果不被超时误判。
    "dev_tools/check_doc_refs.py": 120,
    # 并行验收中曾超过默认 60 秒。全测包含若干批，每项独立限时 120 秒。
    "dev_tools/run_all_tests.py": 300,
    "tests/classical_tables_test.py": 120,
    # 第八百九十二批：GitHub `checks` 的 2 核 runner 上并发预跑把这三步撞穿 60s 帽
    # （3.12/3.13 判红、3.14 恰好过；那次 ly_fast 总耗时 104.5s，平时约 54s）。
    # 本机 16 核 standalone 实测 9.3s／12.7s／17.6s。仍按 817 批口径只放宽超时，
    # 不放宽任何门判据。
    "dev_tools/check_source_readings.py": 180,
    "dev_tools/check_regex_lists.py": 180,
    "dev_tools/build_extra_dimensions.py": 180,
}


def run(cmd: list[str], timeout: float = 60) -> tuple[int, str]:
    """本门口径：cwd=学科根、默认 60s 超时、argv 自带解释器（实现在内核 gate_kit）。

    817 批：补 `timeout=60` 默认帽（此前无超时，子进程挂住会一直等）；步帽由
    `STEP_TIMEOUTS` 查表覆盖；`TimeoutExpired` 在本包装器兜底——该步判红（rc=1）
    并点名门名，不把整条门崩成裸 traceback。捕获只在本包装器；`gate_kit.run_step`
    仍不捕（706 批登记触发线）。
    """
    _gate = next((a for a in cmd if str(a).endswith(".py")), None)
    if _gate in STEP_TIMEOUTS and timeout == 60:
        timeout = STEP_TIMEOUTS[_gate]
    try:
        _rc, _out = _run_step(cmd, cwd=ROOT, timeout=timeout)
    except subprocess.TimeoutExpired as _exc:
        _rc, _out = 1, (f"× 步超时（TimeoutExpired）：`{_gate or ' '.join(cmd)}` "
                        f"超过 {timeout}s 未返回；{type(_exc).__name__}: {_exc}")
    try:
        import importlib.util as _iu
        _path = str(ROOT / "dev_tools" / "check_cli_encoding.py")
        _sp = _iu.spec_from_file_location("enc_witness", _path)
        if _sp is None or _sp.loader is None:
            raise RuntimeError("载不进门：『" + _path + "』")
        _mod = _iu.module_from_spec(_sp)
        _sp.loader.exec_module(_mod)
        witness = _mod.witness
    except Exception as _e:
        ENC_WITNESS.append("编码证人自身没跑成：" + type(_e).__name__ + ": " + str(_e)[:90])
    if witness is not None:
        _nm = next((a for a in cmd if str(a).endswith(".py")), str(cmd[-1]))
        _w = witness(_nm, _out or "")
        if _w:
            ENC_WITNESS.append(_w)
    return _rc, _out


def measure(name: str, out: str) -> float | None:
    return _kit_measure(name, out, PATTERNS)


def eval_metrics(split: str) -> dict:
    """跑一个集合，返回 {avg, top1, rank}（新鲜度守卫与落盘点在内核 gate_kit）。"""
    return _kit_eval_metrics(split, model_key="strict", cwd=ROOT,
                             eval_file=ROOT / "data" / "cache" / f"eval_{split}.json")


# 本地门户产物，gitignore 的构建物。新克隆里没有 → 版本门跳过并说明，
# 而不是 FileNotFoundError 把整个门判红。
PORTAL_ARTIFACTS = ("assets/portal_data.json", "index.html")

# ── chart 段纯净门（缺陷 A 回归看门狗，2026-10-09）──────────────────────────
# CONTRACT §一：chart 段禁一切吉凶措辞。chart JSON 允许出现的「吉/凶/宜/忌」
# 只有卦辞爻辞引文（排盘素材，SKILL.md 内核卦辞爻辞），字段名白名单外
# 任何字符串含判语字即红。负例自证：内存植一条明知违规的探针串，扫描器必须
# 抓到它——抓不到说明门是死的（§四.8），全绿不算通过。
CHART_VERDICT_WORDS = ("大凶", "凶", "吉", "宜", "忌")
CHART_QUOTED_FIELDS = {"judgment", "line_text"}   # 卦辞/爻辞引文字段（唯一豁免）


def _scan_chart_verdict_strings(node, path=""):
    """返回 JSON 中越界的断语级字符串 (path, text) 列表。

    豁免：字段名为 judgment/line_text 的卦辞爻辞**引文**（排盘素材，SKILL.md）。
    其余任何字符串含 大凶/凶/吉/宜/忌 即视为 chart 段泄露吉凶断语。
    """
    hits = []
    if isinstance(node, dict):
        for k, v in node.items():
            sub = f"{path}.{k}"
            if isinstance(v, (dict, list)):
                hits.extend(_scan_chart_verdict_strings(v, sub))
            elif isinstance(v, str):
                if k not in CHART_QUOTED_FIELDS and any(w in v for w in CHART_VERDICT_WORDS):
                    hits.append((sub, v))
    elif isinstance(node, list):
        for i, v in enumerate(node):
            hits.extend(_scan_chart_verdict_strings(v, f"{path}[{i}]"))
    return hits


def chart_purity_problems() -> list[str]:
    """跑一次固定输入 chart 段，验输出无断语级文本 + 扫描器负例自证。"""
    problems: list[str] = []
    # 负例自证（§四.8）：先证明扫描器能抓到植入了违规串的盘——抓不到就是死门。
    probe = {"original_hexagram": {"judgment": "亨，利涉大川",        # 豁免：卦辞引文
                                   "yao_lines": [{"line_text": "潜龙勿用"}],
                                   "leak": "三爻回头克（大凶）"},       # 植入违规
             "advanced_analysis": {"advance_retreat": {"summary": "凶象显著"}}}
    probe_hits = _scan_chart_verdict_strings(probe)
    if not probe_hits:
        problems.append("chart 纯净门负例自证失败：植入的探针违规串没被抓到，门是死的")
        return problems
    if any(p.endswith(".judgment") or ".line_text" in p for p, _ in probe_hits):
        problems.append("chart 纯净门负例自证失败：把豁免字段（卦辞/爻辞）误判为违规")
        return problems

    import json as _json
    cmd = [sys.executable, str(DISC / "scripts" / "chart.py"),
           "--mode", "manual", "--yao", "7,8,9,7,6,8", "--question", "占病"]
    rc, out = run(cmd)
    # run() 的 cwd 是学科根；chart.py 用绝对路径可跑
    if rc != 0:
        problems.append(f"chart 纯净门：chart.py 运行失败（退出码 {rc}）")
        return problems
    try:
        start = out.index("{")
        data = _json.loads(out[start:])
    except ValueError:
        problems.append("chart 纯净门：chart.py 输出不是可解析 JSON")
        return problems
    hits = _scan_chart_verdict_strings(data)
    for p, txt in hits:
        problems.append(f"chart 段含断语级文本：{p} = {txt[:60]!r}")
    # 同轮顺带校验：enhance_reading 不在 chart 段跑（换产地到 analyze 段的结构性证明）
    if "advanced_analysis" in data:
        problems.append("chart 段输出仍含 advanced_analysis——断语级增强段应在 analyze 段产出（缺陷 A）")
    return problems


# ── 铜钱起卦有效性门（2026-10-25）─────────────────────────────────────────────
# 抓到的缺陷：`scripts/chart.py` 的 coin 分支写成
#   `yao_values = [coin_toss(rng) for _ in range(6)]`
# 而 `coin_toss()` 本就摇满六爻、返回 6 个爻值 —— 外面再套一层循环，得到的是
# **6 个子列表**。下游 `val in (7, 9)` / `val in (6, 9)` 对 list 恒为 False，
# 于是六爻恒阴、恒成「坤」、永无动爻：起卦功能整个失效，但退出码 0、JSON 完整、
# 金标准指纹不动（金标准走 manual 数组），冒烟测试也只验段落有无产出——
# 全部既有门都看不见。唯一能抓它的是"同一提问连摇多次必须摇出不同的卦"。
COIN_GATE_SEEDS = (1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12)
COIN_GATE_MIN_DISTINCT = 8       # 12 次里至少 8 种卦（64 卦均匀期望≈11.4）
COIN_GATE_MIN_MOVING = 1         # 总动爻数必须 > 0（合法爻值下几乎不可能恰好全静）


def _coin_cast_problems(casts: list[dict]) -> list[str]:
    """判一组已排好的盘是否像"真摇出来的"。抽出来便于负例自证复用。"""
    problems: list[str] = []
    names: list[str] = []
    moving_total = 0
    for i, r in enumerate(casts):
        h = (r or {}).get("original_hexagram") or {}
        lines = h.get("yao_lines") or []
        if len(lines) != 6:
            problems.append(f"第 {i + 1} 次起卦爻数不是 6（实为 {len(lines)}）")
            continue
        bad = [l for l in lines if not isinstance(l.get("earthly_branch"), str)]
        if bad:
            problems.append(f"第 {i + 1} 次起卦有 {len(bad)} 爻的爻位数据不是标量"
                            "（疑似爻值被嵌套成 list，下游 `val in (6,9)` 恒假）")
            continue
        names.append(str(h.get("name")))
        moving_total += sum(1 for l in lines if l.get("is_moving"))
    if names:
        if len(set(names)) < COIN_GATE_MIN_DISTINCT:
            problems.append(
                f"{len(names)} 次铜钱起卦只摇出 {len(set(names))} 种卦"
                f"（{sorted(set(names))}），低于门槛 {COIN_GATE_MIN_DISTINCT}"
                "——起卦未真正随机/爻值未被正确消费")
        if moving_total < COIN_GATE_MIN_MOVING:
            problems.append(f"{len(names)} 次起卦总动爻为 {moving_total}，几乎不可能"
                            "——动爻判定失效（老阳/老阴被当静爻）")
    return problems


def coin_cast_problems() -> list[str]:
    """跑多次固定种子的铜钱起卦，验「能摇出不同的卦、且有动爻」；负例自证不可省。"""
    from chart import chart as _chart

    problems: list[str] = []

    # 负例自证（§四.8）：把本门要抓的那个缺陷**按原写法**重演一遍，判据必须报红。
    # 用真随机器摇出真爻值，再套回旧的嵌套写法交给同一个排盘器——得到的就是当年
    # 那批"坤/全静"盘。抓不到它，说明本门是死的，全绿不算通过。
    from engine import build_hexagram_result, coin_toss
    import random as _random
    _rng = _random.Random(20261025)
    _nested = [coin_toss(_rng) for _ in range(6)]
    try:
        _broken = build_hexagram_result(_nested, "负例", "coin", 2026, 10, 25, 11)
    except ValueError:
        # P4（2026-11-24）：引擎边界已直接拒绝嵌套/域外爻值；旧写法不再能构造出坏盘。
        _broken = None
    if _broken is not None and not _coin_cast_problems([_broken]):
        problems.append("铜钱起卦门负例自证失败：把 `[coin_toss() for _ in range(6)]` 这"
                        "个已知缺陷写法重现后没被抓到，门是死的")
        return problems
    # 检测器对 dict 级坏盘仍须可抓：人造一条爻位数据非标量的坏盘自证。
    _synth_broken = {"original_hexagram": {"yao_lines": [
        {"earthly_branch": [8, 7, 8]} for _ in range(6)]}}
    if not _coin_cast_problems([_synth_broken]):
        problems.append("铜钱起卦门负例自证失败：非标量爻位数据未被检测器抓到，门是死的")
        return problems

    casts = []
    for seed in COIN_GATE_SEEDS:
        try:
            casts.append(_chart("coin", "起卦有效性门", datetime_str="2026-10-25 11:36",
                                seed=seed))
        except Exception as exc:  # noqa: BLE001
            problems.append(f"seed={seed} 的铜钱起卦抛异常：{type(exc).__name__}: {exc}")
    problems.extend(_coin_cast_problems(casts))
    return problems


def time_mode_problems() -> list[str]:
    """时间起卦门（361 批）：mode=time 必须确定性，且不得再落到铜钱随机分支。

    为什么需要它：`chart.py` 曾只有 coin/number/manual 分支，`mode="time"` 被 coin
    兜底接走——同一时刻连摇两次得不同卦（实测「小畜」/「谦」），退出码 0、JSON 完整、
    盘面仍标 time，既有门一条都没红。判据三条：①同参两次必须同盘；②与登记的时间算法
    爻值一致（走 manual 同爻值对拍，避免只验"两次一样"把恒阴恒坤也判成过）；
    ③time 不接受 seed（它本就不是随机起卦）。
    """
    from chart import chart as _chart

    problems: list[str] = []
    dt = "2024-01-01 12:00"
    try:
        a = _chart("time", "时间起卦门", datetime_str=dt)
        b = _chart("time", "时间起卦门", datetime_str=dt)
    except Exception as exc:  # noqa: BLE001
        return [f"time 起卦抛异常：{type(exc).__name__}: {exc}"]
    ha, hb = (a.get("original_hexagram") or {}), (b.get("original_hexagram") or {})
    if ha != hb:
        problems.append(
            f"同一时刻 {dt} 两次 time 起卦不同：{ha.get('name')} vs {hb.get('name')}"
            "——mode=time 未走确定性算法（疑似落回 coin 随机分支）")
    # 登记的时间算法爻值（engine_chart.time_based_hexagram(2024,1,1,12)）：与 manual
    # 同爻值对拍；更改时间算法须同批更新本向量并说明理由，不得静默刷新。
    yao = "6,7,7,8,7,8"
    try:
        m = _chart("manual", "时间起卦门", datetime_str=dt, yao=yao)
    except Exception as exc:  # noqa: BLE001
        problems.append(f"manual 对拍失败：{type(exc).__name__}: {exc}")
        return problems
    hm = m.get("original_hexagram") or {}
    if hm.get("name") != ha.get("name"):
        problems.append(f"time 起卦 {ha.get('name')} 与登记时间算法爻值 {yao} 的卦 {hm.get('name')} 不一致")
    try:
        _chart("time", "时间起卦门", datetime_str=dt, seed=42)
    except ValueError:
        pass
    except Exception as exc:  # noqa: BLE001
        problems.append(f"time 模式带 seed 的报错类型异常：{type(exc).__name__}: {exc}")
    else:
        problems.append("time 模式接受 --seed 且未报错：确定性起卦不该带随机种子")
    return problems


def version_report() -> list[str]:
    """返回不一致项。版本唯一真值源是 yishu_core.__version__。"""
    import yishu_core

    problems = [f"版本号不合语义：{yishu_core.__version__}"] if not re.match(
        r"^\d+\.\d+\.\d+$", yishu_core.__version__) else []
    # 扁平化后仓库根不再有 pyproject（各学科自包含、内核唯一发版）；
    # 仅当该文件存在时才核对包名/version 口径，缺失则跳过（不崩溃）。
    pyproject = REPO / "pyproject.toml"
    if pyproject.exists():
        proj = _project_header(pyproject.read_bytes().decode("utf-8"))
        if proj.get("name") != "yishu-core":
            problems.append(f"仓库根 pyproject 包名是 {proj.get('name')}，应为 yishu-core")
        if "version" in proj:
            problems.append(f"pyproject [project] 里又写了字面 version={proj['version']}，"
                            f"应改走 dynamic 从 yishu_core 取")
        if "version" not in proj.get("dynamic", []):
            problems.append("pyproject [project].dynamic 未包含 version")
    if (DISC / "pyproject.toml").exists():
        problems.append("学科根不该再有一份 pyproject（内核唯一发版）")

    for rel in PORTAL_ARTIFACTS:
        p = ROOT / rel
        if not p.exists():
            continue
        text = p.read_text(encoding="utf-8")
        m = re.search(r'"version"\s*:\s*"([^"]+)"', text)
        if not m:
            problems.append(f"{rel} 找不到 version 字段")
        elif m.group(1) != yishu_core.__version__:
            problems.append(f"{rel} 版本是 {m.group(1)}，应为 {yishu_core.__version__}"
                            f"（跑 python eval/build_portal_assets.py 重建）")
    return problems


def report_parity_problems() -> list[str]:
    """「算出来了但看不到」看门狗：analyze 产出的每一节都必须在 HTML 报告里出现。

    起因（2026-10-10 实测）：`section_advice`（趋避建议）在文本报告与 narrate 都有，
    HTML 却整节没有——`assets/report.css` 里 `.advice-list` 自定义好却无人引用即旁证。
    金标准指纹与对齐分都看不见这类回归（它们只量机械值与判词，不量"某一节有没有出口"）。

    本门自带**负例自证**：把真实产物里的那一节人为摘掉后，检查必须报错——
    否则「门通过」与「门什么都没查」在报告里长得一样。
    """
    sp = str(DISC / "scripts")
    if sp not in sys.path:
        sys.path.insert(0, sp)
    from kernel_path import ensure_kernel_on_path as _ks
    _ks(Path(sp) / "render.py")

    problems: list[str] = []
    from datetime import datetime

    from engine import build_hexagram_result
    from analyze import analyze as _analyze
    from render import render_html
    from yishu_core.report.html import escape

    dt = datetime(2024, 3, 5, 10, 30)
    h = build_hexagram_result([9, 8, 7, 8, 7, 7], "占父病", "manual",
                              dt.year, dt.month, dt.day, dt.hour)
    a = dict(_analyze(h))
    html = render_html(a)

    # 1) 逐节断言：凡 analyze 层有内容的主节，HTML 必须有对应节标题
    con = a.get("conclusion") or {}
    expect = []
    if a.get("section_advice"):
        expect.append(("趋避建议", "section_advice"))
    if con.get("应期"):
        expect.append(("应期", "conclusion.应期"))
    if con.get("所本"):
        expect.append(("判据所本", "conclusion.所本"))
    if not expect:
        problems.append("取到的样例没有任何可选节可断言（section_advice/应期/所本 全空）"
                        "——本门等于没跑，请换一例")
    for title, src in expect:
        if title not in html:
            problems.append(f"HTML 报告缺「{title}」节，而 {src} 有 "
                            f"{len(a.get('section_advice') or con.get('应期') or [''])} 项内容")

    # 1b) 方位层可见性探针（原门只盯上面三节，advanced_analysis 的子节掉出 HTML 查不到）
    h_fw = build_hexagram_result([9, 8, 7, 8, 7, 7], "占通乡避乱", "manual",
                                 dt.year, dt.month, dt.day, dt.hour)
    a_fw = dict(_analyze(h_fw))
    fw = (a_fw.get("advanced_analysis") or {}).get("fangwei") or {}
    if not fw.get("applicable"):
        problems.append("方位探针失效：「占通乡避乱」未触发 fangwei（语域关键词或取爻口径变了）"
                        "——本项等于没跑，请修探针而不是删门")
    else:
        html_fw = render_html(a_fw)
        if "方位参考" not in html_fw:
            problems.append(f"HTML 缺「方位参考」节，而 advanced_analysis.fangwei 有 "
                            f"{len(fw.get('candidates') or [])} 条候选、吉方 {fw.get('ji_fang')}")
        doctored_fw = html_fw.replace("方位参考", "已删节", 1)
        if "方位参考" in doctored_fw or "已删节" not in doctored_fw:
            problems.append("方位负例失效：摘掉一处后 HTML 仍含该节标题，探针无从证明本门有牙")

    # 2) 内容级断言：建议条目逐条出现在 HTML 里，不是只要有个标题
    for t in (a.get("section_advice") or []):
        if escape(str(t)) not in html:
            problems.append(f"趋避建议条目未进 HTML：{str(t)[:24]}")

    # 3) 负例自证：人为摘掉趋避节，检查必须抓到（否则本门是空跑）
    if "趋避建议" in html:
        doctored = html.replace("趋避建议", "已删节", 1)
        if "趋避建议" in doctored:
            problems.append("负例探针失效：摘掉一处后 HTML 仍含该节标题，"
                            "说明本节出现多次，探针无法证明本门有牙")
        if "趋避建议" in doctored or "已删节" not in doctored:
            problems.append("负例样本构造失败，本门未验证")
    else:
        problems.append("负例探针无法执行：正样本本身就不含趋避建议（见上）")

    # 4) 崩溃不得伪装成产物
    if "Traceback" in html:
        problems.append("HTML 里泄漏了 Python traceback")
    return problems


def feedback_selftest() -> list[str]:
    """六爻反馈闭环假例自检（架构评审 A2）——此前本通道「有实现、无测试、无数据」。

    只跑**纯假例**，且落盘目标改成临时目录（不碰 `data/feedback/`，那是真实用户
    回填数据的落点，铁律二）。断言：应期抽取、strict/loose 判定（口径取自内核
    `yishu_core.yingqi`）、读数汇总，以及审计报告确实带口径句。
    """
    import shutil
    import tempfile

    sys.path.insert(0, str(DISC / "dev_tools"))
    from feedback_store import FeedbackStore, _extract_yingqi_dates  # noqa: E402
    import feedback_report  # noqa: E402

    problems: list[str] = []
    tmp = Path(tempfile.mkdtemp(prefix="fb_selftest_"))
    try:
        store = FeedbackStore("liuyao")
        store.dir = tmp
        analyze = {"conclusion": {"应期": ["2026-10-05（冲空填实）", "2026-10-17（出旬）"]}}
        dates = _extract_yingqi_dates(analyze)
        if dates != ["2026-10-05", "2026-10-17"]:
            problems.append(f"应期抽取结果 {dates} ≠ 期望的两条 YYYY-MM-DD 候选")
        store.save({"analyze_json": analyze, "actual_date": "2026-10-06"})   # ±1 天 → 严格命中
        store.save({"analyze_json": analyze, "actual_date": "2026-11-20"})   # 远距 → 双否
        recs = {r["actual_date"]: r for r in store.load_all()}
        if len(recs) != 2:
            problems.append(f"落盘记录数 {len(recs)} ≠ 2")
        near = recs.get("2026-10-06") or {}
        if not (near.get("hit_strict") and near.get("hit_loose")):
            problems.append(f"±1 天应记严格命中，实为 strict={near.get('hit_strict')}"
                            f" loose={near.get('hit_loose')}")
        far = recs.get("2026-11-20") or {}
        if far.get("hit_strict") or far.get("hit_loose"):
            problems.append(f"远距日期不得记命中，实为 strict={far.get('hit_strict')}"
                            f" loose={far.get('hit_loose')}")
        st = store.stats()
        if (st["strict_hits"], st["loose_hits"], st["with_actual_outcome"]) != (1, 1, 2):
            problems.append(f"汇总读数 {st} ≠ （严格 1、宽松 1、可评 2）")
        if "口径" not in feedback_report.summary(store):
            problems.append("审计报告未附口径句（WINDOW_CALIBER 未接线）")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    return problems


def main() -> int:
    force_utf8_stdio()
    ap = argparse.ArgumentParser(description="六爻质量门")
    ap.add_argument("--only", nargs="*", help="限定检查项（逗号与空格分隔等价；对不上即报错退出 2）")
    ap.add_argument("--fast", action="store_true", help="跳过案例评测（tune/holdout）")
    ap.add_argument("--raise", dest="raise_baseline", action="store_true",
                    help="以本次实测覆盖基线（仅在确认改进后使用）")
    args = ap.parse_args()

    baseline = dict(BASELINE)
    if BASELINE_FILE.exists():
        baseline.update(json.loads(BASELINE_FILE.read_text(encoding="utf-8")))

    measured: dict[str, float] = {}
    failures: list[str] = []

    def gate(name: str, value: float | None, *, minimum: float = 0.0, maximum: float | None = None,
             label: str, raw: str = ""):
        if value is None:
            failures.append(f"{label}: 未能从输出取到指标")
            print(f"  × {label:<34s} 取数失败")
            return
        ok = value >= minimum - 1e-9 if maximum is None else value <= maximum + 1e-9
        measured[name] = value
        mark = "√" if ok else "×"
        ref = f"基线 ≥{minimum:g}" if maximum is None else f"基线 ≤{maximum:g}"
        print(f"  {mark} {label:<34s} {value:g} ({ref})")
        if not ok:
            failures.append(f"{label} {value:g} 劣于基线")
            print(raw[-1500:])

    # 选择器（--only）语义：逗号与空格等价；「选了名字却一个都没匹配上」必须显式失败。
    # 历史坑：本文件 docstring 旧示例写 --only eval,calendar（逗号），而实现按空格切——整串
    # 被当成一个陌生名字，所有门被跳过却打印"全部通过"、退出码 0（假绿）。
    # 可用名字的唯一真值源 = 下面各门的调用点（want() 就地登记），不另维护清单。
    only: set[str] | None = None
    if args.only is not None:
        only = {tok.strip() for chunk in args.only for tok in chunk.split(",")}
        only = {tok for tok in only if tok}
    seen_gates: list[str] = []

    def want(name: str) -> bool:
        """段落守卫：登记可用名字（唯一真值源），并返回该段本次是否执行。"""
        if name not in seen_gates:
            seen_gates.append(name)
        return only is None or name in only

    def _gate_version():
        if want("version"):
            import yishu_core
            print(f"\n[0] 版本一致性（唯一真值源 yishu_core.__version__ = {yishu_core.__version__}）")
            for rel in PORTAL_ARTIFACTS:
                if not (ROOT / rel).exists():
                    print(f"  · {rel} 不存在（本地门户未构建）→ 跳过该版本门")
            vproblems = version_report()
            for v in vproblems:
                print(f"  × {v}")
            if not vproblems:
                print(f"  √ 全项目统一 v{yishu_core.__version__}，无第二处版本号")
            failures.extend(vproblems)


    def _gate_calendar():
        if want("calendar"):
            print("\n[1] 干支历内核自检")
            rc, out = run([sys.executable, str(REPO / "core" / "yishu_core" / "calendar_check.py")])
            passed = re.search(r"自检：(\d+) 项通过，(\d+) 项失败", out)
            if passed:
                gate("calendar", float(passed.group(1)), minimum=baseline["calendar"],
                     label="自检通过项", raw=out)
            if rc != 0:
                failures.append("历法自检退出码非 0")


    def _gate_ordering():
        if want("ordering"):
            print("\n[7] 爻序断言（自下而上唯一约定，P0 看门狗）")
            rc, out = run([sys.executable, "dev_tools/hexagram_check.py"])
            m = re.search(r"(\d+) 项通过，(\d+) 项失败", out)
            if m:
                gate("ordering", float(m.group(1)), minimum=baseline["ordering"],
                     label="爻序断言通过数", raw=out)
            if rc != 0:
                failures.append("爻序断言未通过")


    def _gate_golden():
        if want("golden"):
            # 金标准指纹：64 卦 × 3 爻型 × 时间的排盘＋思维链＋分析层逐字段快照。
            # 基线是 data/golden/digest.json（入库），所以换机器也拦得住行为漂移——
            # 以前它只活在 gitignore 的 scratch/ 里，等于只有我这台机器有看门狗。
            print("\n[8] 金标准指纹（行为漂移看门狗）")
            rc, out = run([sys.executable, "dev_tools/golden.py"])

            def _shape(s):
                return (re.search(r"用例 (\d+) 条", s),
                        re.search(r"机械 ([0-9a-f]{16})", s),
                        re.search(r"措辞 ([0-9a-f]{16})", s))
            n, d, w = _shape(out)
            # 形状判据的自证：正例必须三件齐，负例（argparse 用法错误那种空跑）必须不被认作通过。
            _good = "用例 288 条｜机械 f7eb04494ea54a3b｜措辞 7200af9a70d2df8f｜异常 0 条"
            _bad = "usage: golden.py [-h] [{capture,verify}] [reason]"
            if not all(_shape(_good)) or any(x for x in _shape(_bad)):
                print("  × [selftest] 形状判据失效（正例没认全／用法错误被当成通过）")
                failures.append("金标准形状判据自证不过——本节的一切结论都不可信")
            cnt = f"{n.group(1)} 例指纹" if n else "指纹（用例数未知）"
            if rc == 0 and not (n and d and w):
                # 壳退 0 却没交出可比对的形状（用例子集为 0、被改坏、或被别的报错吃掉）——
                # 这正是"空跑长得像测量"的那一类，绝不当作通过。
                print("  × 壳退出码 0 但输出形状不完整（用例／机械／措辞 三件不齐）＝不能当作通过")
                for line in out.splitlines()[:6]:
                    if line.strip():
                        print("    " + line.strip())
                failures.append("金标准壳输出形状不完整（rc=0 但缺 机械/措辞 指纹行）")
            elif rc == 0:
                print(f"  √ {cnt} 机械 {d.group(1)}／措辞 {w.group(1)} 与基线一致")
            else:
                # 失败分支过去整段被 `if "指纹" in out` 挡掉——golden 壳的报红文案里没有"指纹"二字，
                # 于是本节在最需要说话的时候一声不出（只剩汇总行）。漂移摘要必须在这里逐行落地。
                print(f"  × {cnt} "
                      f"{('机械 ' + d.group(1) + ' 现在 ') if d else ''}"
                      f"{'措辞 ' + w.group(1) + ' ' if w else ''}行为已漂移，改的是不是你要改的？")
                for line in out.splitlines():
                    s = line.strip()
                    if s:
                        print("    " + s)
            if rc != 0:
                failures.append("金标准指纹与基线不一致")



    def _gate_feedback():
        if want("feedback"):
            # 反馈闭环假例自检（架构评审 A2）：此前本通道「有实现、无测试、无数据」，
            # 任一处改坏（应期抽取、口径、读数、口径句接线）都不会有任何门发现。
            print("\n[9] 反馈闭环假例自检（落盘走临时目录，铁律二）")
            fproblems = feedback_selftest()
            for f in fproblems:
                print(f"  × {f}")
            if not fproblems:
                print("  √ 应期抽取 / 严格·宽松判定 / 读数汇总 / 口径句接线 全部通过（口径取自内核）")
            failures.extend(fproblems)
            # 第八十六批：反馈链的**两个命令行入口**此前没有任何门跑过，实测 `feedback_report.py
            # --summary` 在 cp936 控制台以 UnicodeEncodeError 崩溃（一个警示符号就退出 1）——
            # 假例自检走的是库内函数，替不了"消费者照着 README 敲的那条命令"。
            # 文档写过的命令必须按字面跑，这是本仓登记过的同一类失守（声明复核轮）。
            for cmd in (["dev_tools/feedback_report.py", "--summary"],
                        ["dev_tools/outcome.py", "list"]):
                rc, out = run([sys.executable] + cmd)
                tag = f"{cmd[0]} {' '.join(cmd[1:])}"
                if rc != 0:
                    tail = (out or "").strip().splitlines()
                    failures.append(f"反馈链命令 `python {tag}` 退出码 {rc}"
                                    + (f"：{tail[-1][:90]}" if tail else "（无输出）"))
                else:
                    print(f"  √ 反馈链命令 `python {tag}` 在当前控制台可跑（rc=0）")


    def _gate_coherence():
        if want("coherence"):
            # 判词与自家分数同档（覆写链抬判词却不抬分数，曾产出「平吉 @ −5.33」15 例）
            print("\n[10] 判词↔分数同档（覆写抬档必须把分数也带进档）")
            rc, out = run([sys.executable, "dev_tools/check_verdict_coherence.py", "--selftest"])
            for line in out.splitlines():
                if line.strip():
                    print("  " + line.strip())
            if rc != 0:
                failures.append("存在判词比自家得分更乐观的输出（读数自相矛盾）")


    def _gate_smoke():
        if want("smoke"):
            print("\n[2] 分析段落产出冒烟（只验有无产出）")
            rc, out = run([sys.executable, "tests/smoke_test.py"])
            gate("smoke", measure("smoke", out), minimum=baseline["smoke"],
                 label="段落有产出数", raw=out)

            # 编码不变式（第一百二十八批）：下列 CLI 实测曾在 GBK/cp936 控制台写出 **GBK 字节**
            # （narrate 首字节 0xbe、render 0xc1f9、event_logger 0xcac2、thinking_chain 0xc1f9、classical_analysis 0xa1be），
            # 而 rc 都是 0、分数与金标准指纹**全看不见**——只有"产物能否按 UTF-8 读出中文"这条行为断言拦得住退化。
            # 夹具自足（第一百七十六批）：本门此前把夹具写死在未入库的 scratch/analyze.json——第175批清理
            # gitignored 生成物后，干净工作树上实跑判红两处（rc=1，真因是**文件不存在**，不是编码），
            # 而第175批登记误归因为「既有环境问题（控制台代码页相关）」。实跑反证：按四段契约现做
            # chart→analyze 后同两条入口 rc=0、全绿。现依 §一 铁律二（自检夹具只走临时目录）由门内
            # tempfile 现做夹具——全新 clone 即可复现；构建失败即判红，**不得静默跳过**。
            import subprocess as _sp
            import tempfile as _tf

            def _utf8_with_cjk(argv):
                r = _sp.run([sys.executable] + argv, capture_output=True, cwd=str(ROOT))
                b = r.stdout or b""
                try:
                    u = b.decode("utf-8")
                except UnicodeDecodeError:
                    return False, r.returncode
                return any("\u4e00" <= ch <= "\u9fff" for ch in u[:400]), r.returncode

            _enc_bad = []
            with _tf.TemporaryDirectory(prefix="yi_enc_fixture_") as _td:
                _fx_chart = str(Path(_td) / "chart.json")
                _fx_analyze = str(Path(_td) / "analyze.json")
                for _fx_argv in (["scripts/chart.py", "--mode", "time", "--datetime",
                                  "2026-09-18 14:30", "-o", _fx_chart],
                                 ["scripts/analyze.py", _fx_chart, "-o", _fx_analyze]):
                    _fx_rc, _fx_out = run([sys.executable] + _fx_argv)
                    if _fx_rc != 0:
                        _enc_bad.append("临时夹具构建失败（%s rc=%s，本门拒绝在缺夹具时冒充绿）"
                                        % (_fx_argv[1], _fx_rc))
                for _nm, _argv in (("scripts/narrate.py", ["scripts/narrate.py", _fx_analyze]),
                                   ("scripts/render.py", ["scripts/render.py", _fx_analyze]),
                                   ("scripts/thinking_chain.py", ["scripts/thinking_chain.py"]),
                                   ("scripts/classical_analysis.py", ["scripts/classical_analysis.py"]),
                                   ("scripts/event_logger.py", ["scripts/event_logger.py", "list", "--limit", "1"])):
                    _ok, _rc = _utf8_with_cjk(_argv)
                    if _rc != 0 or not _ok:
                        _enc_bad.append(f"{_nm}（rc={_rc}，UTF-8 可解且含中文={_ok}）")
            # 判据自身的负例：GBK 字节必须被判不可解，否则这条不变式是摆设。
            try:
                "六爻纳甲".encode("gbk").decode("utf-8")
                _enc_bad.append("负例失效：GBK 字节竟能被 UTF-8 解码——判据不可信")
            except UnicodeDecodeError:
                pass
            for _e in _enc_bad:
                print(f"  × CLI 编码退化：{_e}")
            if _enc_bad:
                failures.append(f"CLI 编码退化（{len(_enc_bad)} 处：产物须为可读 UTF-8 中文）")
            else:
                print("  √ 编码不变式：5 个中文 CLI 的 stdout 均可按 UTF-8 读出中文（负例已确判不可解）")


    def _gate_chart_purity():
        if want("chart_purity"):
            # 缺陷 A 回归看门狗（2026-10-09）：chart 段禁吉凶断语 + 扫描器负例自证。
            print("\n[21] chart 段纯净（无断语级文本；负例先自证）")
            cp = chart_purity_problems()
            for c in cp:
                print(f"  × {c}")
            if not cp:
                print("  √ chart JSON 仅卦辞/爻辞引文含吉凶字；无 advanced_analysis；负例探针可被抓到")
            failures.extend(cp)


    def _gate_coin():
        if want("coin"):
            # 起卦有效性（2026-10-25）：coin 分支的嵌套 bug 让六爻恒阴、恒成坤、永无动爻，
            # 退出码 0、JSON 完整、指纹不动——只有"连摇多次得不同卦"能抓。
            print("\n[22] 铜钱起卦有效性（12 次固定种子须摇出多卦且有动爻；负例先自证）")
            coinp = coin_cast_problems()
            for c in coinp:
                print(f"  × {c}")
            if not coinp:
                print(f"  √ {len(COIN_GATE_SEEDS)} 次起卦卦名分散、动爻存在；"
                      "嵌套爻值负例可被抓到")
            failures.extend(coinp)


    def _gate_time_mode():
        if want("time_mode"):
            # 时间起卦确定性（361 批）：mode=time 曾缺分支落到 coin 兜底，同参两次不同卦
            # 而退出码 0、JSON 完整、盘面仍标 time——只有"同参两次必须同盘 + 与登记爻值对拍"能抓。
            print("\n[23] 时间起卦确定性（同参两次同盘、与登记爻值一致、seed 须报错）")
            tp = time_mode_problems()
            for t in tp:
                print(f"  × {t}")
            if not tp:
                print("  √ 同一时刻两次 time 起卦同盘；与登记时间算法爻值一致；time 拒收 seed")
            failures.extend(tp)


    def _gate_style():
        if want("style"):
            # 报告外观：用到的类名必须有定义。评分与金标准指纹看不见"内容对、外观散架"这一类回归。
            # （两套 CSS 合并时就散过一次：排盘报告的 .container/.cell-* 等 29 个类没了定义。）
            print("\n[24] 报告样式层覆盖（类名必须有定义）")
            rc, out = run([sys.executable, "dev_tools/style_check.py"])
            for line in out.splitlines():
                if line.strip():
                    print("  " + line.strip())
            if rc != 0:
                failures.append("报告里有类名没定义（样式层缺规则）")


    def _gate_report_parity():
        if want("report_parity"):
            # 「算出来了但看不到」：HTML 是主交付面，某一节整节缺失时指纹与对齐分都不报警
            # （趋避建议就这么丢过一次：CSS 里 .advice-list 定义好了，无人引用）。
            print("\n[25] 报告面一致性（analyze 产出的节必须在 HTML 出现；负例先自证）")
            rp = report_parity_problems()
            for r in rp:
                print(f"  × {r}")
            if not rp:
                print("  √ 趋避建议/应期/判据所本 逐节逐条进入 HTML；负例探针可被抓到；无 traceback 泄漏")
            failures.extend(rp)


    def _gate_classical_tables():
        if want("classical_tables"):
            # 582 批挂闸：`tests/classical_tables_test.py` 此前只有函数、没有入口，也不在任何门里，
            # 580–582 三批的「书上有、代码无」断言因此从不执行。挂闸前先做负例自证：
            # 插入一条必失败用例 → 汇总行 Passed: 16/17、失败明细点名、rc=1；撤掉后回 16/16、rc=0。
            rc, out = run([sys.executable, "tests/classical_tables_test.py"])
            _m = measure("classical_tables", out)
            _mc = re.search(PATTERNS["classical_tables"], out)
            print(f"\n[47] 古籍歌诀与结构对账（{_mc.group(2) if _mc else '?'} 例；"
                  f"六亲/八宫/六神/落空/伪墓/两现取舍/相抵例不可判/三墓判据/静旺逢值）")
            gate("classical_tables", _m, minimum=baseline["classical_tables"],
                 label="对账用例通过数", raw=out)
            # 只比「通过数 ≥ 地板」会漏掉失败例：17 例过 16 仍算「不低于基线」（负例自证实测到此洞）。
            # 本门要求**全过**，并把失败明细点名——这是它存在的理由（防断言悄悄变红）。
            if _mc and int(_mc.group(1)) < int(_mc.group(2)):
                failures.append(f"古籍对账用例有失败（{_mc.group(1)}/{_mc.group(2)}）")
            if rc != 0 and _m is None:
                failures.append(f"古籍对账未产出汇总（rc={rc}）：{out[-500:]}")


    def _gate_chain_tests():
        if want("chain_tests"):
            rc, out = run([sys.executable, "tests/thinking_chain_tests.py"])
            _m = measure("chain_tests", out)
            _mc = re.search(PATTERNS["chain_tests"], out)
            print(f"\n[3] 思维链用例（{_mc.group(2) if _mc else '?'} 例，逐维度断言）")   # 例数不硬编，同上
            gate("chain_tests", _m, minimum=baseline["chain_tests"],
                 label="用例通过数", raw=out)
            # 用例脚本「有失败」时本就 exit 1，那是报告不是崩溃；只有连汇总行都没
            # 解析出来 yet rc!=0，才是脚本挂了却被数数当成通过（旧实现完全不看 rc）。
            if rc != 0 and _m is None:
                failures.append(f"思维链用例脚本崩溃（rc={rc} 且汇总行未产出）")


    def _gate_regression():
        if want("regression"):
            rc, out = run([sys.executable, "tests/regression_test.py"])
            _m = measure("regression", out)
            _mt = re.search(PATTERNS["regression"], out)
            # 例数由汇总行取，绝不硬编：旧标题写死「18 例」，而实际 19 例、reg_07 独败，
            # 于是「18 例 / 通过 18」在门面上读起来像全通过——把唯一的诚实失败例抹平了。
            print(f"\n[4] 古籍回归（{_mt.group(2) if _mt else '?'} 例，用神/方向/区间三维）")
            gate("regression", _m, minimum=baseline["regression"],
                 label="回归通过数", raw=out)
            _bad = re.search(r"方向不一致\(不可接受\):\s*(\[[^\]]*\])", out)
            if _bad and _bad.group(1) not in ("[]", ""):
                # 364 批：本注原先写死「reg_07 系仿古自设前提」——reg_07 早已转绿，
                # 注文却留着，等于给新出现的红灯预先发免责声明。改成不点名的通用指引。
                print(f"  注：不可接受项 {_bad.group(1)}（逐例校勘记录见 regression_test 注释；"
                      f"判红须先分清「基准无书据」与「引擎侧缺口」，不得只改考卷凑过）")
            if rc != 0 and _m is None:
                failures.append(f"古籍回归脚本崩溃（rc={rc} 且汇总行未产出）")

        # [45] 六神旺衰试点单测（第两百二十批挂闸；原 [4.6]，[36] 留空为文档索引门迁出墓碑故不回填）：此器曾因拆分事故 import 即炸、
        # 无门跑两周无人知；孤儿引用全库扫描（156 文件唯此一域）修复后从此入闸——
        # 它不产 X/Y 汇总行，走硬 rc 判定（6 项断言全过才 0）。

    def _gate_six_god():
        if want("six_god"):
            rc, out = run([sys.executable, "tests/six_god_wang_shuai_test.py"])
            print("\n[45] 六神旺衰试点单测（硬 rc 判定，220 批挂闸；原 [4.6]）")
            for line in out.splitlines()[-3:]:
                print("  " + line.strip())
            if rc != 0:
                failures.append(f"六神旺衰单测未过（rc={rc}）")


    def _gate_eval():
        if want("eval") and args.fast:
            # 263 批：跳过即显形（对齐八字 [7] 的「不假装通过」）——静默跳过会让
            # --fast 的输出长得像全绿，分数下限失效无人知。
            print("\n[5] 古籍案例对齐分 —— × 本次带 --fast：未跑，tune/holdout 分数下限不生效"
                  "（合入前必须重跑不带 --fast 的本门）")
        if want("eval") and not args.fast:
            print("\n[5] 古籍案例对齐分与应期判别力（tune 参与调参／holdout 未参与调参；均非现实预测命中率）")
            for split in ("tune", "holdout"):
                m = eval_metrics(split)
                if m.get("error"):
                    failures.append(f"{split} 评测未跑成")
                    print(f"  × {split} 评测失败：{m['error'][:300]}")
                    continue
                n = m.get("n")
                suffix = f"（n={n}）" if n is not None else ""
                gate(split, m.get("avg"), minimum=baseline[split], label=f"{split} 对齐分 %{suffix}")
                gate(f"{split}_top1", m.get("top1"), minimum=baseline.get(f"{split}_top1", 0.0),
                     label=f"{split} 主应期命中 %{suffix}")
                if m.get("rank") is not None:
                    gate(f"{split}_rank", m.get("rank"), maximum=BASELINE_MAX.get(f"{split}_rank", 99),
                         label=f"{split} 应支平均名次")

        if want("yingqi_external") or want("eval"):
            # 外部集：181–309 批曾被用来做 ±0.1 取舍，故**不再是未调参集**。
            # 315 批起每集切出 test 半封存（data/rules/test_seal.json，门 [34] 只给红绿）。
            print("\n[6] 外部集（开发集：已参与调参；test 半自 2026-10-29 封存，见 [34]）")
            _ext_notes = {
                "yingqi_holdout": "转写本，过六道自洽门",
                "wikisource_holdout": "维基文库原本，过纳甲/卦变/世应三方校验",
                "wikisource_direction": "同书有吉凶无验期（应期 N/A，只评方向）",
                # 「含時级」原为不实：evaluate._expected_unit() 把 時/时 一律
                # 归到**日池**近似判定，引擎与评分都没有时辰档（2026-10-10 核）。
                "huozhulin_holdout": "火珠林原本（验期只写到时辰，评测按日池近似）",
                "suigui_holdout": "增删卜易·随鬼入墓章真例（动墓/化墓结构）",
                "zengshan_dz_holdout": "增删卜易 dz 底本直抽（八道门＋同案去重，应期语料通道）",
                "bushi_zhengzong_holdout": "卜筮正宗 dz 表格段直抽（408 批建、409 通用确认句、"
                                           "410 相对期、412 用神、413 吉凶结果句、414 多单位自答、"
                                           "417 用神「为用」简写；八道门＋同案去重）",
                "yiin_holdout": "易隐 dz 底本直抽（九道门：纳甲/阴阳/动爻三重自洽；56 条完整盘面，"
                                "其中 11 条实录应期参与评分，5 条书判预期只作参考；"
                                "423 批补「果在日期后」式）",
            }
            # 过去这里是一张**写死的清单**：注册表里新增（或留空）一个外部集，本段一个字都不会提。
            # 实测漏报的形状：`case_splits.json` 登记着 `bushi_zhengzong_holdout`，但列表为空，
            # 既不在本段的循环里、也不在 `too_weak`（那里只记了 5 个别来源）——**空着且无人说为什么空**。
            # 改为按注册表驱动：凡 `*_holdout` / `*_direction` 一律过一遍，空集也要出声。
            try:
                import json as _json
                _reg = _json.loads((ROOT / "data/cases/case_splits.json").read_text(encoding="utf-8"))
                _ext_splits = sorted([k for k, v in _reg.items()
                                      if isinstance(v, list)
                                      and (k.endswith("_holdout") or k.endswith("_direction"))])
            except Exception as _exc:  # 读不到注册表就退回旧清单，但要把原因打出来
                print(f"  ! 读 case_splits.json 失败（退回写死清单）：{type(_exc).__name__}: {_exc}")
                _ext_splits = sorted(_ext_notes)
            for split in _ext_splits:
                note = _ext_notes.get(split, "（登记于 case_splits.json，无备注）")
                ext = eval_metrics(split)
                if ext.get("error"):
                    # evaluate 对空集也走"退出码 1"这条错误路径 ⇒ 旧写法把**注册表里的空集**
                    # 报成"未跑成"，读起来像坏了。本段下面本来就有 `n_case == 0` 的准确说法，
                    # 只是永远进不去；这里先分清"空集"与"真跑挂"，两种都要出声但话要说对。
                    try:
                        import case_runner
                        _n_reg = len(case_runner.load_ids(split))
                    except Exception:
                        _n_reg = -1
                    if _n_reg == 0:
                        print(f"  ! {split}：注册表内 **0 例**（空集／候选未毕业）——"
                              f"不是故障，也没有可解读的读数（成因见 case_splits.json 与采集侧 block_reason）")
                    else:
                        print(f"  ! {split} 未跑成：{ext['error'][:200]}")
                elif ext.get("avg") is None:
                    # 分两种：真没案例，还是有案例但基准没有任何可评维度。
                    # 后一种报"为空"会误导——读起来像语料没建，其实是基准缺字段。
                    try:
                        import case_runner                      # scripts/ 已在 sys.path 上
                        n_case = len(case_runner.load_ids(split))
                    except Exception as exc:
                        n_case = -1
                        print(f"  ! {split}：案例数取不到（{type(exc).__name__}: {exc}）"
                              f"——本行读数不可信，不能当作「集内无案例」")
                    if n_case > 0:
                        print(f"  ! {split}：{n_case} 例在集，但基准无可评维度（全部 N/A，分母为 0）"
                              f"——见 [16] 案例基准自洽与 docs/CASE-LIBRARY-AUDIT.md")
                    elif n_case == 0:
                        print(f"  ! {split} 集内无案例（见 docs/CASE-LIBRARY-AUDIT.md）")
                else:
                    top1 = "—" if ext.get("top1") is None else f"{ext['top1']}%"
                    rank = "—" if ext.get("rank") is None else ext["rank"]
                    print(f"  · {split}（{note}）对齐分 {ext['avg']}% (n={ext.get('n') or 0})，"
                          f"主应期命中 {top1}，应支平均名次 {rank}")
            print(f"    {len(_ext_splits)} 个登记集合分别报告。wikisource_holdout 及其方向子集属于历史调参开发数据。"
                  "别拿它当成绩，也别为过它写私有规则（扩样路线见 docs/CASE-LIBRARY-AUDIT.md「改走原本」一节与 references/source_ledger.md）")

        # [11]-[17] 引用完整性 / 书源指针 / 案例库隔离 / 引文逐字回验 / 应期信息量 / 基准与 fixture 自洽。
        # 这几道门前不存在：本轮清出来的活断链（HANDOFF、tools/*、tests/test_ming_*）
        # 全部是靠人读出来的，而不是被门拦的——写进散文的门等于没跑，故一律接进本门。

    def _gate___register__():
        _items = (
            ("doc_refs", "[11] 文档活引用可达性（指向不存在文件的指针）", "dev_tools/check_doc_refs.py"),
            ("rule_registry", "[12] 规则登记面（verified 指针回验＋千金赋统计块/五态词表/registry 列表/逐联书源回指＋大运起例行锚（本科无此册跳过）＋裁决引文（本科同名文件结构不同，跳过）＋裁决内联书证（本科无此册，跳过）＋六神取象（本科无册，跳过）＋纳音取象（本科无册，跳过）＋注册表散文内联书证（本科由 [14] 覆盖，跳过）＋注册表书目 provenance（本科无此册，跳过）＋core/scripts/dev_tools/eval 代码书证（本科副本引八字专有底本，暂不挂）＋用神词典注记＋引文库 quote_kind＋六亲持世括注＋文王持世行锚＋叙述层引文（六神空亡/持世/一卦一事/家宅取象出处）＋裁决文案文件+L 行锚＋火珠林财官伏藏行锚＋易林补遗门类映射行锚（含内联）＋裸 locator 行锚＋分占域判据引文库章界/行内逐字＋用神关系表与构建器同源（rule_count/条目/引文/偏移）＋叙述层自由文本（歌源摘要/口径散文）内联引用＋问题题类注记书源（源L行号/引文）＋裁决散文裸行号（本科无此册，跳过）＋代码注释《书名》源L（本科副本属跨科，不挂）＋用神词典族注「…」底本逐字＋注册表「语料行」声明（本科无此形态，跳过）＋用神词典 _meta 声明数（族/键/description）＋书目异名归一（命理探原→命理探源）；447/457/462/465–495 批扩）", "dev_tools/check_rule_registry.py"),
            ("case_isolation", "[13] 案例库隔离（解读路径不得触达 data/cases）", "dev_tools/check_case_isolation.py"),
            ("source_readings", "[14] 书证引文逐字回验（《书名》源L行号+引文，含代码注释）", "dev_tools/check_source_readings.py"),
            ("yingqi_info", "[15] 应期候选池信息量（铺量涨分必须被拦住）", "dev_tools/check_yingqi_information.py"),
            ("case_selfconsistency", "[16] 案例基准自洽（日辰/应期须出自该例自引书文；YIIN 断语逐字；卦变自洽；应期词表）", "dev_tools/check_case_selfconsistency.py"),
            ("fixture_invariants", "[17] 回归 fixture 不变量（声明的干支/卦名须算得出来）", "dev_tools/check_fixture_invariants.py"),
            ("fangwei", "[18] 方位层回验（避乱取方／延医取方须还出书自断）", "dev_tools/check_fangwei.py"),
            ("split_ledger", "[19] 分片台账复核（排除理由须能被字面重跑：无卦名／同源／别源 0 锚点）", "dev_tools/check_split_ledger.py"),
            ("cli_encoding", "[20] CLI 编码红线（cp936 下 argparse 中文入口的产物须为可读 UTF-8）", "dev_tools/check_cli_encoding.py"),
            ("yingqi_scoring", "[26] 应期评分口径（无语支基准：答进日窗满分／答不进 N/A，双向都要有牙）", "dev_tools/check_yingqi_scoring.py"),
            ("bing_yao", "[27] 日辰并爻唯一性守卫（成并+0.5／同支≥2位退0且理由引源L125「不能成并」）", "dev_tools/check_bing_yao.py"),
            ("prospective", "[28] 前瞻封存判卷（事件定义/窗口先于结果冻结；哈希链拒绝事后改写；删失/旧口径/小样本显形——现实效度通道，与古籍对齐分永不同源）", "dev_tools/prospective.py"),
            ("regex_lists", "[29] 正则字符类 list 展平审计（AGENTS §二 硬规矩核对版：10-13 静默全盲案首次有全库机器版）", "dev_tools/check_regex_lists.py"),
            ("verdict_external", "[30] 结构层断语外置审计（§一.1 核对版：判语字面量零回潮＋0 文件守卫＋verdict_texts/scripts_labels 目录无非空值；452 批扩）", "dev_tools/check_verdict_external.py"),
            ("house_conventions", "[31] §三 house 规矩核对版（A 版本号文件名/B 绝对路径/C scratch/D 产物；tracked 口径，负例含注入）", "dev_tools/check_house_conventions.py"),
            ("layer_contract", "[32] 分层契约（四段输出键白名单／禁边表；判据换 schema，不再靠措辞黑名单）", "dev_tools/check_layer_contract.py"),
            ("judgment_table", "[33] 判定表（A3：9 格／书证逐字／覆写表随码动；proposed 不得当 accepted 用）", "dev_tools/check_judgment_table.py"),
            ("test_sentinel", "[34] 考卷哨兵（只给红绿：跌破封存阈值即红；要分数须 --open 并预注册）", "dev_tools/check_test_sentinel.py"),
            ("kernel_sync", "[35] 内核同源（kernel/ 唯一真源；两科 core 是产物，手改/野文件即红）", "../kernel/sync_kernel.py"),
            ("devkit_sync", "[37] 门禁同源（devkit/ 唯一真源；两科共享门是产物，手改/野文件/第二份拷贝即红）", "../devkit/sync_devkit.py"),
            ("expected_coverage", "[38] expected 书证覆盖生存线（案例构建器重生成不得静默清空书证/机械派生字段；344 批建，419 批扩到 dz／bushi，425 批补 yiin，426 批补齐 8 个案例文件）", "dev_tools/check_expected_coverage.py"),
            ("xiang", "[39] 象层门（象目须带出处／类别随题类联动／象层禁倒灌评分；362 批补的能力线）", "dev_tools/check_xiang.py"),
            ("bond_polarity", "[40] 合绊极性门（同一条合在 step4／step5 不得反号；动用神逢合＝合绊不得加分，源L738 动静两式；364 批补）", "dev_tools/check_bond_polarity.py"),
            ("prose_readings", "[41] prose 吉凶书证门（非空吉凶须本案断语段逐字书证；册↔案例↔分片三方同源；421 批跨案引文事故的常驻线；422 批新增）", "dev_tools/check_prose_readings.py"),
            ("source_provenance", "[42] 底本完整性（provenance 基础统计＋扩展统计＋元数据＋双口径行数须与在盘底本逐项相等；台账表同源；433 批新增，442–445 批扩）", "dev_tools/check_source_provenance.py"),
            ("case_source_hashes", "[43] 案例层源哈希（案例 JSON 登记的源文件/元哈希/每例哈希须与在盘底本一致；438 批新增）", "dev_tools/check_case_source_hashes.py"),
            ("ontology", "[44] 图谱本体门（每节点须有 parents／非 L0 须沿父链走到 yi.l0.* 根／parents 引用须真实存在／engine_impl 三种形态全可达／人读产物与图谱逐字同源；511 批登记、512 批接线、524 批扩面）", "dev_tools/check_ontology.py"),
            ("rule_sources", "[48] 压档规则书源指针可解析（每条 cap 规则须有 book＋`<文件>:<行号>` 且文件在库、行号在界、该行非空；681 批新增）", "dev_tools/check_rule_sources.py"),
            ("use_god_pairs", "[49] 取用支须在卦上（带支的案例：支须属本卦六爻或本宫首卦同位〔伏神〕；孤支即判红；只到类别层不判红但计数；692 批新增）", "dev_tools/check_use_god_pairs.py"),
            ("cases_expected_stability", "[50] 取用基准不得静默变空（use_god／use_god_branch 由非空变空即红；新增与改值只提示；--freeze 冻结基线；693 批新增）", "dev_tools/check_cases_expected_stability.py"),
            ("expected_transcription", "[52] expected 誊抄静态门（A 逐字回验／B 书载真值＋纳甲等定义表复算／C 枚举合法；未在册字段披露不判红；805 批新增）", "dev_tools/check_expected_transcription.py"),
            ("warnings_lineage", "[53] warnings 码表 + 版本血缘门（code 唯一／severity 枚举／元数据三键齐备／版本哈希可复现／chart 不扩面；808 批新增）", "dev_tools/check_warnings_lineage.py"),
            ("certainty_language", "[54] 生成叙述绝对化措辞门（只扫断语/模板 JSON 生成叙述字段；引文字段名白名单跳过，在册 B 词条登记豁免；Phase D 集成批接快档）", "dev_tools/check_certainty_language.py"),
        )
        _todo = [(k, t, s) for (k, t, s) in _items if want(k)]

        def _one(_k, _title, _script):
            print(f"\n{_title}")
            rc, out = run([sys.executable, _script, "--selftest"])
            for line in out.splitlines():
                if line.strip():
                    print("  " + line.strip())
            if rc != 0:
                failures.append(f"{_title} 未通过")

        if _todo:
            _w = min(len(_todo), 8)
            with concurrent.futures.ThreadPoolExecutor(max_workers=_w) as _p:
                list(_p.map(lambda a: _one(*a), _todo))

    def _gate_edition_register():
        if want("edition_register"):
            print("\n[55] 版本择优台账门（每份底本登记版本／择优理由／转录链；双链覆盖率现场重算；943 批新增）")
            for flags in (("--selftest",), ("--recompute",)):
                rc, out = run([sys.executable, "dev_tools/check_edition_register.py", *flags])
                for line in out.splitlines():
                    if line.strip():
                        print("  " + line.strip())
                if rc != 0:
                    failures.append(f"[55] 版本择优台账门未过（登记／择优理由／风险字段缺失，"
                                    f"或覆盖率与现场重算不符；{flags[0]}）")

        # 464 批：两份规则数据构建器自带「引文逐字命中原文」复验，此前从未接线。
        # 声明见各自 docstring：「引文逐字对不上原文就不出表」——不跑等于没声明。
        # 472 批：裁决表构建器同病——`build_adjudications.py --verify` 自称「27 项书证
        # 全部可回指原书行」，此前只列在 governance_map 的 nightly，全门从不执行。

    def _gate_rule_registry():
        if want("rule_registry"):
            for script, label, flags in (
                    ("dev_tools/build_question_use_gods.py", "问题词典", ("--check",)),
                    ("dev_tools/build_use_god_rules.py", "用神法则表", ("--check",)),
                    ("dev_tools/build_adjudications.py", "裁决表", ("--verify", "--selftest", "--reconcile"))):
                for flag in flags:
                    print(f"\n[12] 规则数据引文复验（{label} {flag}）")
                    rc, out = run([sys.executable, script, flag])
                    for line in out.splitlines():
                        if line.strip():
                            print("  " + line.strip())
                    if rc != 0:
                        failures.append(f"[12] 规则数据引文复验（{label} {flag}）未通过")

        # 第五百一十九批：六爻 6 个案例/维度构建器此前只落盘、从不挂同源复验——与 [12] 同病
        # （[12] 已于 464/472 批接了 3 个规则表构建器）。本批补「落盘集 ↔ 源文/引擎」同步门：
        # 每个构建器自带 --check（读已生成 JSON，回验书证仍逐字命中源文、派生维度仍与当前
        # 引擎一致；不写盘，任一处失效即非 0）。不同源必有挂线同步门，不靠自觉。编号取 [46]
        # （519 批取的是当时的下一个空闲号；582 批新增「古籍对账用例门」占 [47] 后，
        # 下一空闲号为 [48]——本例只作沿革记录，新增门请以文件里实际出现的最大编号为准）。

    def _gate_build_sync():
        if want("build_sync"):
            for script, label in (
                    ("dev_tools/build_zengshan_dz_cases.py", "增删dz案例集"),
                    ("dev_tools/build_bushi_zhengzong_cases.py", "卜筮正宗案例集"),
                    ("dev_tools/build_yiin_cases.py", "易隐案例集"),
                    ("dev_tools/build_yilin_buyi_cases.py", "易林補遺案例集"),
                    ("dev_tools/build_bushi_quanshu_cases.py", "卜筮全书案例集"),
                    ("dev_tools/build_yingqi_set.py", "应期案例集"),
                    ("dev_tools/build_usegod_position.py", "用神爻位"),
                    ("dev_tools/build_extra_dimensions.py", "派生维度")):
                print(f"\n[46] 构建器同源复验（{label}）")
                rc, out = run([sys.executable, script, "--check"])
                for line in out.splitlines():
                    if line.strip():
                        print("  " + line.strip())
                if rc != 0:
                    failures.append(f"[46] 构建器同源复验（{label}）未通过")

        # 第七百六十九批：与八字 [46] 同构。此前只有 smoke_test／classical_tables_test
        # 被点名，其余 6 个 *_test.py 与 thinking_chain_tests.py 从不进任何门——768 批在
        # 八字侧实测过这条缝（24 个静默变红而全门仍绿）。本门并发跑全部测试，任一红即判红。

    def _gate_test_surface():
        if want("test_surface"):
            print("\n[51] 六爻测试文件全量运行")
            rc, out = run([sys.executable, "dev_tools/run_all_tests.py", "--selftest"])
            for line in out.splitlines():
                if line.strip():
                    print("  " + line.strip())
            if rc != 0:
                failures.append("[51] 全测面未过（有测试变红，见上）")



    # 各独立门封装为无参闭包，按 seen_gates 注册顺序并发执行；
    # 每门本质是独立子进程，线程池并发（GIL 在 I/O 等待时释放）。
    # failures / measured / print 在 CPython 下原子/线程安全；闭包内直接操作共享对象。
    # 每个 gate 保留原始 if want(...) 守卫行，语义与串行版逐字一致。
    _GATE_FUNCS = {
        "version": _gate_version,
        "calendar": _gate_calendar,
        "ordering": _gate_ordering,
        "golden": _gate_golden,
        "feedback": _gate_feedback,
        "coherence": _gate_coherence,
        "smoke": _gate_smoke,
        "chart_purity": _gate_chart_purity,
        "coin": _gate_coin,
        "time_mode": _gate_time_mode,
        "style": _gate_style,
        "report_parity": _gate_report_parity,
        "classical_tables": _gate_classical_tables,
        "chain_tests": _gate_chain_tests,
        "regression": _gate_regression,
        "six_god": _gate_six_god,
        "eval": _gate_eval,
        "__register__": _gate___register__,
        "edition_register": _gate_edition_register,
        "rule_registry": _gate_rule_registry,
        "build_sync": _gate_build_sync,
        "test_surface": _gate_test_surface,
    }
    _GATE_DISPATCH_ORDER = [
        ("version", "version"),
        ("calendar", "calendar"),
        ("ordering", "ordering"),
        ("golden", "golden"),
        ("feedback", "feedback"),
        ("coherence", "coherence"),
        ("smoke", "smoke"),
        ("chart_purity", "chart_purity"),
        ("coin", "coin"),
        ("time_mode", "time_mode"),
        ("style", "style"),
        ("report_parity", "report_parity"),
        ("classical_tables", "classical_tables"),
        ("chain_tests", "chain_tests"),
        ("regression", "regression"),
        ("six_god", "six_god"),
        ("eval", "eval"),
        ("yingqi_external", "eval"),
        ("edition_register", "edition_register"),
        ("rule_registry", "rule_registry"),
        ("build_sync", "build_sync"),
        ("test_surface", "test_surface"),
    ]

    pending = []
    for _disp_name, _real_name in _GATE_DISPATCH_ORDER:
        if want(_disp_name):
            pending.append(_real_name)
    seen_real = set()
    pending_unique = []
    for _r in pending:
        if _r not in seen_real:
            seen_real.add(_r)
            pending_unique.append(_r)
    # 注册组永远参与执行（内部按 want(key) 自过滤并登记 seen_gates，空选即为空跑）
    if "__register__" not in pending_unique:
        pending_unique.append("__register__")

    # 写盘门（会改 data/sources、data/rules 内容）必须串行先跑，
    # 否则与并发读门（如 [53] 两次哈希 data/sources 的确定性检查）产生 TOCTOU 竞态。
    _SERIAL_WRITERS = {"edition_register"}
    for _sw in [n for n in pending_unique if n in _SERIAL_WRITERS]:
        try:
            _GATE_FUNCS[_sw]()
        except Exception as _exc:
            failures.append(f"gate {_sw} 抛异常：{type(_exc).__name__}: {_exc}")
    pending_unique = [n for n in pending_unique if n not in _SERIAL_WRITERS]

    _max_workers = min(len(pending_unique), 8) if pending_unique else 1
    with concurrent.futures.ThreadPoolExecutor(max_workers=_max_workers) as _pool:
        _futures = {}
        for _name in pending_unique:
            _futures[_pool.submit(_GATE_FUNCS[_name])] = _name
        for _fut in concurrent.futures.as_completed(_futures):
            _nm = _futures[_fut]
            try:
                _fut.result()
            except Exception as _exc:
                failures.append(f"gate {_nm} 抛异常：{type(_exc).__name__}: {_exc}")

    print("\n" + "=" * 62)
    if failures:
        print("质量门未通过：")
        for f in failures:
            print(f"  · {f}")

    # 选择器自证：选了名字却没一个对上——"假绿"里最凶的一种（旧行为在此打印"全部通过"
    # 并退出 0）。一律显式失败并列出可用项；用法错误统一退出码 2。
    matched = [] if only is None else [n for n in seen_gates if n in only]
    unknown = [] if only is None else sorted(n for n in only if n not in seen_gates)
    if only is not None and (not matched or unknown):
        if not only:
            why = "`--only` 展开后为空，至少要给一个检查项"
        elif not matched:
            why = f"{sorted(only)} 里没有一个能对上的检查项"
        else:
            why = f"不认识这些检查项 {unknown}"
        print(f"\n--only 用法错误：{why}")
        if not matched:
            print("  （上面的 √ 不代表任何检查真的跑过——别把它当通过。）")
        print("  可用检查项（取自各门调用点；逗号与空格分隔等价）：")
        for i in range(0, len(seen_gates), 4):
            print("    " + "".join(f"{c:<18}" for c in seen_gates[i:i + 4]).rstrip())
        return 2

    if failures:
        return 1

    if args.raise_baseline:
        # 241 批修：合并基＝盘上已生效基线（含历史 --raise），非代码字面默认——
        # 旧形在 --only/--fast 部分跑时把未参与本轮的键静默打回默认（抬过的地板暗降）。
        new = dict(baseline)
        new.update({k: v for k, v in measured.items()})
        BASELINE_FILE.write_text(json.dumps(new, ensure_ascii=False, indent=2) + "\n",
                                 encoding="utf-8")
        print(f"基线已抬升 → {BASELINE_FILE}")
        print(json.dumps(new, ensure_ascii=False))
        return 0

    if args.fast:
        print("注意：本次为 --fast，[5] 对齐分下限未生效；此结论不代表合入门槛。")
    print("质量门全部通过（或不低于基线）。")
    print("分数含义：与古籍案例要点的一致性，不代表现实预测命中率。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
