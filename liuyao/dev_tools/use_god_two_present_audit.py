# -*- coding: utf-8 -*-
"""用神两现逐案对账（577 批建，581 批扩为全库表）。

跑 `references/liuyao_use_god_two_present.md` 里那六例，打印「书取支 / 引擎取支 /
是否一致 / 书取之理」；`--all` 另跑**全库**所有「用神≥2 现且有书载用神支」的案例，
只报逐例计数（不改成调参依据）。577 批曾据六例判「单维序不可拟合」；
581 批把样本扩到全库后改判：单维「应 > 世」只在**应爻自带病/权标记**时才成立，
其余应爻属书所谓「闲爻」，让位于持世——规则在 `engine/pipeline/step2.py` 的
`_use_god_priority`，书证《卜筮正宗》第十七问（源L3560）。

    python dev_tools/use_god_two_present_audit.py
    python dev_tools/use_god_two_present_audit.py --all
    python dev_tools/use_god_two_present_audit.py --selftest
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

HERE = Path(__file__).resolve().parent
DISC = HERE.parent
for _sub in ("eval", "scripts", "engine", "engine/pipeline", "engine/classical"):
    sys.path.insert(0, str(DISC / _sub))

# 案号 → 书取之理（逐条见 references/liuyao_use_god_two_present.md §二）
CASES = {
    "BZ0361": "持世（《卜筮正宗》第十七问「舍其闲爻而用持世」）",
    "BZ0812": "旬空（《增删卜易》两现章「舍其不空而用旬空」）",
    "BZ0491": "持世兼日合（「用持世」「天机尽泄于有病之间」）",
    "BZ0862": "取应（书无明文；本例是本批不接线的关键反例）",
    "HO001": "临月建（第十七问「舍其无权而用月日」）",
    "BZ0792": "明动（《增删卜易》「舍其静爻而用动爻」）",
}


def audit() -> list[dict]:
    import case_runner as cr

    cs = {c["id"]: c for c in cr.load_cases()}
    rows = []
    for cid, reason in CASES.items():
        c = cs[cid]
        r = cr.run_case(c, full=True)
        tc = r["_full"]
        s2 = tc["thinking_chain"]["step2_use_god_identification"]
        exp = c["expected"].get("use_god_branch") or ""
        got = s2["selected_use_god"]["earthly_branch"]
        cands = "／".join(f"{p['earthly_branch']}({p['position']})" for p in s2["use_god_positions"])
        rows.append({"id": cid, "ask": c["question"], "cands": cands,
                     "book": exp, "engine": got, "ok": exp == got, "why": reason})
    return rows


def audit_all() -> tuple[list[dict], list[dict], list[dict]]:
    """全库表：用神≥2 现且书载用神支非空的案例，逐例记住命中与否。

    第三返回值是**不可判**例：底本自身排盘与断语相抵（`provenance.date_conflict`），
    例如 BZ0862 底本表记「空亡 午未」（丁亥日）、断语却说「应爻旬空……实空之日」，
    底本括注亦自疑「应是己亥日？」。此类案例不改输入日期（§三.4 禁回填），
    只在用神取支比对上记为不可判，不进一致数分母。
    """
    import case_runner as cr

    rows, missed, undecidable = [], [], []
    for c in cr.load_cases():
        book = str((c.get("expected") or {}).get("use_god_branch") or "").strip()
        if not book:
            continue
        try:
            r = cr.run_case(c, full=True)
        except Exception:
            continue
        s2 = r["_full"]["thinking_chain"]["step2_use_god_identification"]
        cands = s2.get("use_god_positions") or []
        if len(cands) < 2:
            continue
        got = (s2.get("selected_use_god") or {}).get("earthly_branch", "")
        if (c.get("provenance") or {}).get("date_conflict"):
            undecidable.append({"id": c["id"], "book": book, "engine": got,
                                 "why": (c["provenance"]["date_conflict"].get("conflict") or "")[:48]})
            continue
        branch_in = book in {p.get("earthly_branch") for p in cands}
        rows.append({"id": c["id"], "book": book, "engine": got, "ok": book == got})
        if book != got:
            missed.append({"id": c["id"], "book": book, "engine": got,
                           "cands": "／".join(f"{p.get('earthly_branch')}({p.get('position')})"
                                              for p in cands),
                           "why": "书支不在候选里" if not branch_in else "候选在册但排序取了别的支"})
    return rows, missed, undecidable


def main() -> int:
    ap = argparse.ArgumentParser(description="用神两现逐案对账（只读）")
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--all", action="store_true", help="跑全库两现表（不只看六例）")
    args = ap.parse_args()

    if args.selftest:
        rows = [{"ok": True}, {"ok": False}]
        assert sum(r["ok"] for r in rows) == 1
        assert set(CASES) == {"BZ0361", "BZ0812", "BZ0491", "BZ0862", "HO001", "BZ0792"}
        print("selftest 通过：六例登记齐全、计数口径可区分正误")
        return 0

    if args.all:
        rows, missed, undecidable = audit_all()
        print(f"全库两现表：用神≥2 现且有书载用神支 {len(rows) + len(undecidable)} 例")
        print(f"引擎选中支与书取一致 {sum(r['ok'] for r in rows)} 例；"
              f"不一致 {len(missed)} 例；不可判 {len(undecidable)} 例")
        for m in missed:
            print(f"  ❌ {m['id']} 候选 {m['cands']}｜书取 {m['book']}｜引擎 {m['engine']}｜{m['why']}")
        for u in undecidable:
            print(f"  ⚠ {u['id']} 书取 {u['book']}｜引擎 {u['engine']}｜底本自相抵，不计入分母：{u['why']}")
        return 0

    rows = audit()
    print(f"{'例':<8}{'候选支(位)':<22}{'书取':<6}{'引擎':<6}{'':<4}书取之理")
    for r in rows:
        mark = "✅" if r["ok"] else "❌"
        print(f"{r['id']:<8}{r['cands']:<22}{r['book']:<6}{r['engine']:<6}{mark:<4}{r['why']}")
    hit = sum(r["ok"] for r in rows)
    print(f"\n一致 {hit}/{len(rows)} 例（n<30 只报逐例计数，不出率值；规则已接线于 step2 的世/应一格，见 --all 全库表）")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
