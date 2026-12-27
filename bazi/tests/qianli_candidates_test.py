# -*- coding: utf-8 -*-
"""《千里命稿》候选池（第八百五十九批）：新底本证据面的独立回归锁。

只读验证，不写盘、不出分、不反推 expected：
  ① 池文件存在、schema 正确、开卷双态合法（未开卷 null，或已开卷一次且留痕自洽）、
     候选 74 案／excluded 29 项；
  ② 提取器与复验器各自的 selftest 全过（负例有牙）；
  ③ 复验器 verify() 全绿（逐字引文、四柱复算、标签复算、日期可由内核历法反算、零重叠）；
  ④ 独立于复验器的第二路复核：103 个可提取面 = 74 入池 + 29 阻塞，逐条对回底本行；
  ⑤ 阻塞原因分类计数锁定：与在册案例同四柱 26、四柱不可重建 2、池内四柱重复 1；
  ⑥ 候选案内无 expected／score／rate／用神映射，verdict 全 null；enroll_status 与
     open_result 双态一致（无留痕全未开卷 / 有留痕全已开卷一次）；
  ⑦ 新池未反推任何既有评分读数：既有 dts/shenfeng 候选池文件与本测试不写其内容。
"""
from __future__ import annotations

import hashlib
import json
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
DISC = HERE.parent
DEV = DISC / "dev_tools"
for _p in (str(DEV), str(DISC / "scripts"), str(DISC / "core")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

import mine_qianli_candidates as Q_  # noqa: E402
import verify_qianli_candidates as V_  # noqa: E402


def check_pool_shape(errs: list[str]) -> None:
    pool = V_.load_pool()
    if pool.get("schema") != "yi-case-pool/2":
        errs.append(f"schema 非 yi-case-pool/2：{pool.get('schema')!r}")
    res = pool.get("open_result")
    if res is not None:
        if not isinstance(res, dict) or res.get("open_count") != 1:
            errs.append("open_result 非 null 但不是合法开卷留痕（open_count 必须为 1）")
        elif res.get("aggregate") is not None:
            errs.append("aggregate 非 null：可判 n<30 按冻结口径不得出率值")
    cases = pool.get("cases") or []
    excluded = pool.get("excluded") or []
    if len(cases) != 74:
        errs.append(f"候选应为 74 案，实为 {len(cases)}")
    if len(excluded) != 29:
        errs.append(f"excluded 应为 29 项，实为 {len(excluded)}")
    if pool.get("source", {}).get("sha256") != hashlib.sha256(Q_.SRC.read_bytes()).hexdigest():
        errs.append("底本 sha256 与池内登记不一致")
    if pool.get("source", {}).get("file") != "data/sources/qianli_minggao_dz.dz.txt":
        errs.append("source.file 不是《千里命稿》底本")


def check_no_engine_answers(errs: list[str]) -> None:
    pool = V_.load_pool()
    opened = pool.get("open_result") is not None
    want_status = "已开卷一次·逐例红绿·无率值" if opened else "未开卷·不入册·不出分"
    for case in pool.get("cases") or []:
        cid = case.get("id")
        if "expected" in case:
            errs.append(f"{cid} 出现 expected（禁止）")
        if case.get("verdict") is not None:
            errs.append(f"{cid} verdict 非 null（禁止）")
        if case.get("enroll_status") != want_status:
            errs.append(f"{cid} enroll_status 与 open_result 双态不一致（应为 {want_status}）")
        for key in ("score", "rate", "accuracy", "hit_rate", "用神", "吉凶方向"):
            if key in case:
                errs.append(f"{cid} 出现禁键 {key}")


def check_independent(errs: list[str]) -> None:
    """不调用 verify() 的第二路复核：直接对回底本字节与内核历法。"""
    from datetime import datetime
    from yishu_core.ganzhi_calendar import ganzhi_of

    pool = V_.load_pool()
    lines = Q_.SRC.read_text(encoding="utf-8").splitlines()
    parsed = {b["head_line"]: b for b in Q_.parse_cases()}
    if len(parsed) != 103:
        errs.append(f"可提取面应为 103 条「行首四柱＋紧随断语」，实为 {len(parsed)}")

    case_lines = {c["source_line"] for c in pool.get("cases") or []}
    excl_lines = [e.get("source_line") for e in pool.get("excluded") or []]
    if case_lines & set(excl_lines):
        errs.append("入池行与排除行有重叠（同一命例既收又弃）")
    if case_lines | set(excl_lines) != set(parsed):
        errs.append("入池＋阻塞未覆盖全部可提取面（有命例被悄悄丢掉）")

    for case in pool.get("cases") or []:
        cid = case["id"]
        block = parsed.get(case["source_line"])
        if block is None:
            errs.append(f"{cid} 行号不对应可解析命例行")
            continue
        if case["speech_line"] != block["speech_line"]:
            errs.append(f"{cid} speech_line 与底本复算不符")
        if case["speech_line"] != case["source_line"] + 1:
            errs.append(f"{cid} 断语行不是四柱行的下一行")
        if case["source_quote"] != lines[block["speech_line"] - 1].strip():
            errs.append(f"{cid} 引文不是断语行原文")
        got = [case["pillars"][k] for k in ("year", "month", "day", "hour")]
        if got != block["pillars"]:
            errs.append(f"{cid} 四柱与行首解析不符")
        dt = datetime.strptime(case["real_datetime"], "%Y-%m-%d %H:%M")
        m = ganzhi_of(dt, boundary="day")
        back = [m.year_ganzhi, m.month_ganzhi, m.day_ganzhi, m.hour_ganzhi]
        if back != got:
            errs.append(f"{cid} real_datetime 反算四柱不符")

    counts = Counter(e.get("reason") for e in pool.get("excluded") or [])
    for needle, n in (("与在册案例同四柱", 26),
                      ("找不出真实时刻", 2),
                      ("本池内四柱重复", 1)):
        got = sum(v for k, v in counts.items() if needle in k)
        if got != n:
            errs.append(f"阻塞原因「{needle}」应 {n} 条，实为 {got}")


def check_selftests(errs: list[str]) -> None:
    if Q_.selftest() != 0:
        errs.append("提取器 selftest 未过")
    if V_.selftest() != 0:
        errs.append("复验器 selftest 未过")


def check_verify(errs: list[str]) -> None:
    probs = V_.verify()
    if probs:
        errs.append("复验器判红：" + "；".join(probs[:5]))


def run_checks() -> list[str]:
    errs: list[str] = []
    for fn in (check_pool_shape, check_no_engine_answers, check_independent,
               check_selftests, check_verify):
        fn(errs)
    return errs


def test_qianli_candidates() -> None:
    """pytest 入口：新底本证据面独立回归锁（只读）。"""
    errs = run_checks()
    assert not errs, "《千里命稿》候选池回归锁未过：\n" + "\n".join(errs)


def main() -> int:
    errs = run_checks()
    if errs:
        print("× 《千里命稿》候选池回归锁未过：")
        for e in errs:
            print("   -", e)
        return 1
    pool = V_.load_pool()
    opened = pool.get("open_result") is not None
    state = ("已开卷一次（可判 25／不适用 49，aggregate=null，只报逐例红绿）"
             if opened else "未开卷（open_result=null、不出分）")
    print(f"√ 《千里命稿》候选池回归锁：{len(pool['cases'])} 案入池、"
          f"{len(pool['excluded'])} 项阻塞（在册重 26／不可重建 2／池内重复 1）、"
          f"103 条可提取面全覆盖；{state}、verdict 全 null、无 expected；"
          "复验器 + 双 selftest 全绿")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
