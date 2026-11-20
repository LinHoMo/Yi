# -*- coding: utf-8 -*-
"""D2／D7 台账复算器：把「有书证、未录入」与「空占题」两笔账从案例库现算一遍。

为什么需要它（917 批）
--------------------
`references/liuyao_readout_alignment.md` 的 §一—§三 是第七百七十批当次实测的快照。
案例库在 770 之后继续扩样，快照里的「5 例 expected.verdict 没填」「38 例空 question」
已经不再是盘上事实：D2 五例现在都有 `expected.verdict`，并且正常进评分。文档若继续
按旧快照写，就会把「已完成」登记成「待授权」——正是 AGENTS.md §六.2／§六.3 要清的
假事实。

本器只做**现算与对照**，不改案例、不改评分：
  · D2：逐例打印 `expected.verdict`、`provenance.verdict_quote`、顶层 `verdict`；
  · D7：统计评分面内空占题（`question` 或 `input.question` 皆空）的案例数，
    以及其中仍带 `expected` 的条数；
  · 汇总：评分面案例数、零基准案例数（六字段全空的旧口径）。

    python dev_tools/audit_readout_alignment.py
    python dev_tools/audit_readout_alignment.py --json
    python dev_tools/audit_readout_alignment.py --selftest
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

DISC = Path(__file__).resolve().parents[1]
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

sys.path.insert(0, str(DISC / "eval"))
sys.path.insert(0, str(DISC / "scripts"))
sys.path.insert(0, str(DISC / "core"))

import case_runner  # noqa: E402

D2_IDS = ("ZDP003", "ZDP005", "ZDP016", "ZDP023", "ZDP025")
# D1 口径的「六字段」：applicable=0 的旧统计用这六项判空。
ZERO_FIELDS = ("verdict", "use_god", "use_god_branch", "use_god_position",
               "yingqi", "patterns")


def _question(case: dict) -> str:
    return str(case.get("question") or ((case.get("input") or {}).get("question")) or "").strip()


def _expected_nonempty(case: dict) -> bool:
    exp = case.get("expected") or {}
    return any(exp.get(k) for k in ZERO_FIELDS)


def audit(cases: list[dict], ids: list[str]) -> dict:
    by_id = {c.get("id"): c for c in cases}
    scored = [by_id[i] for i in ids if i in by_id]
    d2 = []
    for cid in D2_IDS:
        c = by_id.get(cid) or {}
        exp = c.get("expected") or {}
        prov = c.get("provenance") or {}
        d2.append({
            "id": cid,
            "in_scored": cid in set(ids),
            "expected_verdict": exp.get("verdict") or "",
            "top_verdict": c.get("verdict") or "",
            "verdict_quote": prov.get("verdict_quote") or "",
        })
    empty_q = [c for c in scored if not _question(c)]
    zero = [c for c in scored if not _expected_nonempty(c)]
    return {
        "scored_cases": len(scored),
        "d2": d2,
        "d2_ok": sum(1 for d in d2 if d["in_scored"] and d["expected_verdict"] and d["verdict_quote"]),
        "d7_empty_question": len(empty_q),
        "d7_empty_question_with_expected": sum(1 for c in empty_q if _expected_nonempty(c)),
        "zero_baseline": len(zero),
    }


def _fmt(rep: dict) -> str:
    lines = [f"评分面案例：{rep['scored_cases']}",
             f"D2 五例（有书证且已进评分）：{rep['d2_ok']}/5"]
    for d in rep["d2"]:
        lines.append(f"  {d['id']}: expected.verdict={d['expected_verdict'] or '—'}"
                     f" · quote={'有' if d['verdict_quote'] else '无'}"
                     f" · 顶层verdict={d['top_verdict'] or '—'}"
                     f" · 进评分={'是' if d['in_scored'] else '否'}")
    lines.append(f"D7 空占题：{rep['d7_empty_question']} 例，"
                 f"其中带 expected {rep['d7_empty_question_with_expected']} 例")
    lines.append(f"零基准（六字段全空）：{rep['zero_baseline']} 例")
    return "\n".join(lines)


def selftest() -> int:
    cases = [
        {"id": "ZDP003", "expected": {"verdict": "凶"}, "provenance": {"verdict_quote": "果绝于亥月"}},
        {"id": "ZDP005", "expected": {"verdict": "吉"}, "provenance": {"verdict_quote": "果于子年"}},
        {"id": "X1", "expected": {"verdict": "凶"}, "input": {"question": "占父病"}},
        {"id": "X2", "expected": {}},
    ]
    rep = audit(cases, ["ZDP003", "X1", "X2"])
    assert rep["d2_ok"] == 1, rep
    assert rep["d7_empty_question"] == 2, rep
    assert rep["d7_empty_question_with_expected"] == 1, rep
    assert rep["zero_baseline"] == 1, rep
    print("selftest: 4/4 ok")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="D2／D7 台账复算（只读）")
    ap.add_argument("--json", action="store_true", help="输出 JSON")
    ap.add_argument("--check", action="store_true", help="D2 五例不齐即非零退出")
    ap.add_argument("--selftest", action="store_true")
    args = ap.parse_args()
    if args.selftest:
        return selftest()
    cases = case_runner.load_cases()
    ids = case_runner.load_ids("all")
    rep = audit(cases, ids)
    print(json.dumps(rep, ensure_ascii=False, indent=2) if args.json else _fmt(rep))
    if args.check and rep["d2_ok"] != len(D2_IDS):
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
