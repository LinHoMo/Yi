# -*- coding: utf-8 -*-
"""《千里命稿》命例候选池同源复验（第八百五十九批，只读）。

与 565/566 批《滴天髓》《神峰通考》候选池复验器同型，逐条对拍（只读，不写任何文件）：
  ① 底本 sha256 与池内登记一致；
  ② 每条 `source_quote` 是所指断语行（四柱行的下一行）的**逐字子串**，且该行非空、非四柱行；
  ③ 登记四柱与行首正则复算结果一致（登记非手抄）；行号在底本范围内；
  ④ `labels`／`pattern_suffix`／`gender` 三项标签可由固定规则复算，且不越出固定词表；
  ⑤ `real_datetime` 可由内核历法反算回登记四柱（日期不可重建即红）；
  ⑥ 整池**无 expected／吉凶方向／用神**，`verdict` 一律 null；`open_result` 双态：
    未开卷须 null 且候选案全为未开卷态，已开卷须为合法留痕（open_count==1／冻结指标／
    n<30 无率值／result_sha 与逐例记录复算一致／候选案全为已开卷态），
    不得在候选案里回填任何分数字段；
  ⑦ 预注册三要素齐备；`excluded` 每项带理由；
  ⑧ 与在册案例、《滴天髓》候选池、《神峰通考》候选池零同四柱；池内四柱与断语均不重复；
  ⑨ 条数固定（漏案或并案即红）。

    python dev_tools/verify_qianli_candidates.py
    python dev_tools/verify_qianli_candidates.py --verify
    python dev_tools/verify_qianli_candidates.py --selftest
"""
from __future__ import annotations

import argparse
import copy
import hashlib
import json
import sys
from datetime import datetime
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

HERE = Path(__file__).resolve().parent
DISC = HERE.parent
for _p in (str(DISC / "scripts"), str(DISC / "core"), str(HERE)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import mine_dts_candidates as M_  # noqa: E402  在册去重
import mine_qianli_candidates as Q_  # noqa: E402  底本解析与固定词表唯一真源
import open_candidate_pools as O_  # noqa: E402  开卷留痕的规范化与冻结口径

from yishu_core.ganzhi_calendar import ganzhi_of  # noqa: E402  日期不可重建核验

POOL = DISC / "data" / "cases" / "qianli_candidates.json"
EXPECTED_N = 74
ID_PREFIX = Q_.ID_PREFIX
FORBIDDEN_KEYS = {"expected", "score", "rate", "accuracy", "hit_rate", "用神", "吉凶方向"}
FOUR = ("year", "month", "day", "hour")


def load_pool() -> dict:
    return json.loads(POOL.read_text(encoding="utf-8"))


def _walk_keys(obj) -> set[str]:
    keys: set[str] = set()
    if isinstance(obj, dict):
        for k, v in obj.items():
            keys.add(str(k))
            keys |= _walk_keys(v)
    elif isinstance(obj, list):
        for v in obj:
            keys |= _walk_keys(v)
    return keys


def verify(pool: dict | None = None) -> list[str]:
    pool = pool if pool is not None else load_pool()
    problems: list[str] = []

    if pool.get("source", {}).get("sha256") != hashlib.sha256(Q_.SRC.read_bytes()).hexdigest():
        problems.append("底本 sha256 与池内登记不一致（底本被改动或登记抄错）")

    lines = Q_.SRC.read_text(encoding="utf-8").splitlines()
    parsed = {b["head_line"]: b for b in Q_.parse_cases()}

    cases = pool.get("cases") or []
    if len(cases) != EXPECTED_N:
        problems.append(f"候选应为 {EXPECTED_N} 条，实为 {len(cases)}（漏案或并案）")

    # 全局禁键：开卷前**候选案**不得出现 expected／分数等任何引擎侧答案
    # （只扫 cases 列表：policy／preregistration 里的 "expected" 是**声明**键，不是映射）
    bad_keys = sorted(_walk_keys(cases) & FORBIDDEN_KEYS)
    if bad_keys:
        problems.append(f"候选案内出现禁键：{bad_keys}（未开卷不得有 expected／分数／用神映射）")
    res = pool.get("open_result")
    if res is not None:
        if res.get("open_count") != 1:
            problems.append("open_result.open_count 不是 1（开卷只许一次）")
        if res.get("metric_frozen") != O_.METRIC_FROZEN:
            if not res.get("metric_frozen"):
                problems.append("open_result 缺冻结主指标（metric_frozen）")
            else:
                problems.append("open_result 冻结主指标被改写（开卷后不得改指标）")
        if res.get("aggregate") is not None:
            problems.append("aggregate 非 null（可判 n<30，按冻结口径不得出率值）")
        if not res.get("result_sha"):
            problems.append("open_result 缺判卷痕迹指纹（result_sha）")
        recorded = res.get("cases") or []
        if [r.get("id") for r in recorded] != [c.get("id") for c in cases]:
            problems.append("open_result 逐例 ID/顺序与候选池不符")
        if res.get("result_sha") and res.get("result_sha") != O_.result_sha(recorded):
            problems.append("open_result 判卷痕迹被改写（result_sha 与逐例记录复算不符）")
        for r in recorded:
            val = r.get("result")
            if val not in ("命中", "未命中") and not str(val or "").startswith("不适用"):
                problems.append(f"open_result {r.get('id')} result 非法：{val}")

    ids: set[str] = set()
    seen_keys: set[tuple] = set()
    seen_speech: set[str] = set()
    for case in cases:
        cid = case.get("id", "?")
        if not str(cid).startswith(ID_PREFIX):
            problems.append(f"候选 ID 前缀不对：{cid}")
        if cid in ids:
            problems.append(f"候选 ID 重复：{cid}")
        ids.add(cid)

        head_line = case.get("source_line")
        speech_line = case.get("speech_line")
        quote = case.get("source_quote") or ""

        if not isinstance(head_line, int) or not (1 <= head_line <= len(lines)):
            problems.append(f"{cid} 行号越界（四柱行）：{head_line}")
        if not isinstance(speech_line, int) or not (1 <= speech_line <= len(lines)):
            problems.append(f"{cid} 行号越界（断语行）：{speech_line}")

        if isinstance(head_line, int) and 1 <= head_line <= len(lines):
            if isinstance(speech_line, int) and speech_line != head_line + 1:
                problems.append(f"{cid} 断语行非四柱行的下一行：L{head_line}→L{speech_line}")
            block = parsed.get(head_line)
            if block is None:
                problems.append(f"{cid} 该行不可解析为「行首四柱＋紧随断语」命例行（底本变动？）")
            else:
                pillars = case.get("pillars") or {}
                got = [pillars.get(k) for k in FOUR]
                if any(not isinstance(v, str) or not v for v in got):
                    problems.append(f"{cid} 四柱缺失或不完整：{got}")
                elif got != list(block["pillars"]):
                    problems.append(f"{cid} 四柱与底本行不符：登记 {got} ≠ 底本 {list(block['pillars'])}")
                if speech_line == block["speech_line"]:
                    if quote not in lines[speech_line - 1]:
                        problems.append(f"{cid} 引文不是源L{speech_line} 的逐字子串（改字／串行）")
                    if quote != block["speech"]:
                        problems.append(f"{cid} 引文不是该行全文（截短或拼改）")
                if case.get("labels") != Q_.labels_of(block["speech"]):
                    problems.append(f"{cid} labels 与固定词表机械抽取结果不符")
                if case.get("pattern_suffix") != Q_.pattern_of(block["speech"]):
                    problems.append(f"{cid} pattern_suffix 与固定格名词表机械抽取结果不符")
                if case.get("gender") != Q_.gender_of(block["speech"]):
                    problems.append(f"{cid} gender 与机械抽取结果不符")

        # 规则越界：标签必须落在固定词表／格名词表内
        labels = case.get("labels")
        if not isinstance(labels, list) or any(w not in Q_.LABELS for w in labels):
            problems.append(f"{cid} labels 越出固定词表（规则越界）：{labels}")
        pat = case.get("pattern_suffix")
        if pat not in ("", *Q_.PATTERN_NAMES):
            problems.append(f"{cid} pattern_suffix 越出固定格名词表（规则越界）：{pat}")

        if "expected" in case:
            problems.append(f"{cid} 写了 expected（未开卷不得有映射，反推即红）")
        if case.get("verdict") is not None:
            problems.append(f"{cid} verdict 非 null（未开卷不得判吉凶）")
        if case.get("enroll_status") not in ("未开卷·不入册·不出分", O_.STATUS_OPEN):
            problems.append(f"{cid} enroll_status 非法：{case.get('enroll_status')}")
        elif res is None and case.get("enroll_status") != "未开卷·不入册·不出分":
            problems.append(f"{cid} 无开卷留痕却标已开卷（enroll_status 与 open_result 不一致）")
        elif res is not None and case.get("enroll_status") != O_.STATUS_OPEN:
            problems.append(f"{cid} 已开卷留痕却仍标未开卷（enroll_status 与 open_result 不一致）")
        if not case.get("block"):
            problems.append(f"{cid} 缺入册阻断说明")

        # 四柱可重建：登记四柱需齐，且真实时刻经内核历法反算回同一四柱
        pillars = case.get("pillars") or {}
        got = [pillars.get(k) for k in FOUR]
        if all(isinstance(v, str) and len(v) == 2 for v in got):
            key = tuple(got)
            if key in seen_keys:
                problems.append(f"{cid} 本池内四柱重复：{key}")
            seen_keys.add(key)
            norm = "".join(quote.split())
            if norm in seen_speech:
                problems.append(f"{cid} 本池内断语逐字重复")
            seen_speech.add(norm)

            dt_text = case.get("real_datetime")
            if not dt_text:
                problems.append(f"{cid} 日期不可重建：real_datetime 为空")
            else:
                try:
                    dt = datetime.strptime(str(dt_text), "%Y-%m-%d %H:%M")
                except ValueError:
                    problems.append(f"{cid} 日期不可重建：real_datetime 格式非法 {dt_text!r}")
                else:
                    m = ganzhi_of(dt, boundary="day")
                    back = (m.year_ganzhi, m.month_ganzhi, m.day_ganzhi, m.hour_ganzhi)
                    if back != key:
                        problems.append(f"{cid} 日期不可重建：{dt_text} 反算 {back} ≠ 登记 {key}")
        else:
            problems.append(f"{cid} 四柱缺失或不完整（无法核日期）：{got}")

    pre = pool.get("preregistration") or {}
    for key in ("判卷规则", "禁止", "开卷条件"):
        if not pre.get(key):
            problems.append(f"预注册缺「{key}」")

    for item in pool.get("excluded") or []:
        if not item.get("reason"):
            problems.append(f"excluded L{item.get('source_line', '?')} 缺排除理由（不能悄悄丢案）")

    # 与在册案例、既有候选池零同四柱
    enrolled = M_.enrolled_pillars()
    other = Q_._other_pool_pillars()
    for case in cases:
        p = case.get("pillars") or {}
        key = tuple(p.get(k) for k in FOUR)
        if key in enrolled:
            problems.append(f"{case.get('id')} 与在册案例同四柱：{key}（未按口径剔除）")
        if key in other:
            problems.append(f"{case.get('id')} 与既有《滴天髓》／《神峰通考》候选池同四柱：{key}")

    return problems


def selftest() -> int:
    """负例自证（至少 8 类）：全部在内存副本上改，真盘零写入。"""
    pool = load_pool()
    probes: list[tuple[str, bool]] = []

    def red(name: str, mutate, needle: str) -> None:
        bad = copy.deepcopy(pool)
        mutate(bad)
        probs = verify(bad)
        probes.append((f"{name}（须报「{needle}」）", any(needle in x for x in probs)))

    def green(name: str) -> None:
        probes.append((name, not verify(copy.deepcopy(pool))))

    green("健康副本放行（只读）")

    unopened = copy.deepcopy(pool)
    unopened["open_result"] = None
    for c in unopened.get("cases") or []:
        c["enroll_status"] = "未开卷·不入册·不出分"
    probes.append(("未开卷副本（open_result=null＋全未开卷态）放行",
                   not verify(unopened)))

    # 1 手改引文
    red("手改引文（尾拼一字）",
        lambda p: p["cases"][0].__setitem__("source_quote", p["cases"][0]["source_quote"] + "。"),
        "引文")
    # 2 行号越界
    red("行号越界（断语行超出底本）",
        lambda p: p["cases"][0].__setitem__("speech_line", 10 ** 9),
        "行号越界")
    # 3 四柱缺失
    red("四柱缺失（删日柱）",
        lambda p: p["cases"][0]["pillars"].pop("day", None),
        "四柱缺失")
    # 4 日期不可重建（两种：空值与反算不符）
    red("日期不可重建（real_datetime 为空）",
        lambda p: p["cases"][0].__setitem__("real_datetime", None),
        "日期不可重建")
    red("日期不可重建（时刻反算不回登记四柱）",
        lambda p: p["cases"][0].__setitem__("real_datetime", "1900-01-01 00:30"),
        "日期不可重建")
    # 5 已册案例重复
    enrolled_key = next(iter(sorted(M_.enrolled_index().keys())))
    def _dup_enrolled(p):
        for k, v in zip(FOUR, enrolled_key):
            p["cases"][0]["pillars"][k] = v
    red("与在册案例同四柱", _dup_enrolled, "与在册案例同四柱")
    # 6 verdict 非空
    red("verdict 非空", lambda p: p["cases"][0].__setitem__("verdict", "吉"), "verdict 非 null")
    # 7 expected 出现
    red("写了 expected",
        lambda p: p["cases"][0].__setitem__("expected", {"verdict": "吉"}),
        "expected")
    # 8 规则越界（标签越出固定词表）
    red("标签越出固定词表（规则越界）",
        lambda p: p["cases"][0].__setitem__("labels", ["假格局"]),
        "规则越界")
    red("格局后缀越出固定格名词表（规则越界）",
        lambda p: p["cases"][0].__setitem__("pattern_suffix", "假格"),
        "规则越界")
    # 9 开卷状态双态：结构非法的留痕必抓，合法留痕必须放行
    red("未开卷池的 open_result 结构非法",
        lambda p: p.__setitem__("open_result", {"open_count": 2}),
        "open_count")
    red("开卷留痕的逐例行被改写",
        lambda p: p["open_result"]["cases"][0].__setitem__(
            "result", "命中" if p["open_result"]["cases"][0].get("result") != "命中" else "未命中"),
        "result_sha")
    red("开卷留痕的冻结指标被改写",
        lambda p: p["open_result"].__setitem__("metric_frozen", "换个指标"),
        "冻结主指标被改写")
    red("开卷留痕与候选案状态不一致",
        lambda p: p["cases"][0].__setitem__("enroll_status", "未开卷·不入册·不出分"),
        "enroll_status 与 open_result 不一致")
    # 10 漏案
    red("候选漏案", lambda p: p["cases"].pop(), "漏案或并案")
    # 11 底本哈希错
    red("底本哈希错",
        lambda p: p["source"].__setitem__("sha256", "0" * 64),
        "sha256")
    # 12 池内四柱重复
    red("池内四柱重复",
        lambda p: p["cases"][1].__setitem__("pillars", copy.deepcopy(p["cases"][0]["pillars"])),
        "本池内四柱重复")
    # 13 excluded 无理由
    red("excluded 缺理由",
        lambda p: p["excluded"][0].pop("reason", None),
        "缺排除理由")
    # 14 入册状态既不允许野值，也不允许合法开卷态被塞回未开卷时缺留痕
    red("入册状态非法值",
        lambda p: p["cases"][0].__setitem__("enroll_status", "野状态"),
        "enroll_status 非法")
    # 15 与既有候选池同四柱
    other_key = next(iter(sorted(Q_._other_pool_pillars())))
    def _dup_other(p):
        for k, v in zip(FOUR, other_key):
            p["cases"][0]["pillars"][k] = v
    red("与既有候选池同四柱", _dup_other, "既有《滴天髓》")

    bad = [name for name, ok in probes if not ok]
    for name, ok in probes:
        print(f"  {'√' if ok else '×'} {name}")
    if bad:
        print(f"selftest 失败 {len(bad)} 项：{'; '.join(bad)}")
        return 1
    print(f"selftest：{len(probes)} 类负例全部抓到（全程内存，真盘零写入）")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="《千里命稿》候选池复验（只读）")
    ap.add_argument("--verify", action="store_true", help="逐条复验（默认）")
    ap.add_argument("--selftest", action="store_true", help="负例自证（内存，不写盘）")
    args = ap.parse_args()
    if args.selftest:
        return selftest()
    problems = verify()
    if problems:
        for p in problems:
            print("  × " + p)
        print("[qianli-candidates] 复验判红：候选池与底本/纪律不合")
        return 1
    pool = load_pool()
    print(f"  √ 千里命稿候选池复验全绿：{len(pool.get('cases') or [])} 案引文逐字、四柱可复算、"
          f"标签不越固定词表、日期可由内核历法反算、无 expected／verdict、"
          f"{'未开卷（open_result=null）' if pool.get('open_result') is None else '已开卷且留痕自洽'}、"
          f"与在册及既有候选池零同四柱；excluded {len(pool.get('excluded') or [])} 项均带理由")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
