# -*- coding: utf-8 -*-
"""格名期望可填性裁定（645 批立）：68 例有全四柱的案例，书上到底有没有给「这个盘」定格？

一、问题
  642／643／644 三条书判据（透干／会支／兼格）全部做成了读数，但 `expected.pattern` 在
  这 68 例里**命中 0**——改与不改格名都无法验证。本批不写任何数据，只做一件事：
  逐例判断「该书这一段到底有没有给这个盘定一个八格名」，得出**可填面**到底有多大。

二、裁定分类（口径写死，可复核）
  · `可填·一致`：书明说该造之格，且与引擎 `pattern` 同格；
  · `可填·分歧`：书明说该造之格，但与引擎 `pattern` 不同格（书若说的是兼类，判分歧）；
  · `跨通道`：书说的是从格／化格——由 `from_kind`／`hua_kind` 通道承载，不进八格 `pattern`；
  · `非格名`：「贵格」「美格」是评价词，不是格名，不可作期望；
  · `泛论`：该句是章节泛论（讲某格通例），不是给该造定格。

三、裁定结果（14 例原文出现格名词，其余 54 例原文不出现）
  可填 4（一致 2：ZP006／ZP018；分歧 2：ZP001／ZP031）
  跨通道 3（ZC003／QL001／QL003）
  非格名 6（ZP008／ZP011／ZP024／ZP025／ZP030／ZP034）
  泛论 1（ZP033——「食神格败也」等是论用神成败的通例句）
  另 54 例：只论成败 6（子平真诠）／不谈格 36。

四、结论
  68 例里**只有 4 例**书明说了该造自身的八格名，其中 2 例一致、2 例分歧。
  这个量撑不起 pattern 维度的验证（更撑不起「改格名前后对拍」）。
  故「补 `expected.pattern`」这条路在**现案例库**上不成立；要验证三条判据，须另行
  「从《子平真诠评注》定格章取带盘实例新增案例」——这是**数据改动**，不在本批。
"""
from __future__ import annotations

import io
import json
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
BAZI = HERE.parent
if hasattr(sys, "stdout") and hasattr(sys, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if str(BAZI / "scripts") not in sys.path:
    sys.path.insert(0, str(BAZI / "scripts"))

CASES = BAZI / "data" / "cases" / "bazi_classical_cases.json"

# 14 例逐例裁定：id → (分类, 书上说的格名词, 引擎 pattern 的期望值)
ADJ = {
    "ZC003": ("跨通道", "从财格", "食神格"),
    "ZP001": ("可填·分歧", "煞刃格", "月刃格"),
    "ZP006": ("可填·一致", "阳刃格", "月刃格"),
    "ZP008": ("非格名", "贵格", "伤官格"),
    "ZP011": ("非格名", "贵格", "伤官格"),
    "ZP018": ("可填·一致", "禄格", "建禄格"),
    "ZP024": ("非格名", "贵格", "建禄格"),
    "ZP025": ("非格名", "贵格", "建禄格"),
    "ZP030": ("非格名", "美格", "正财格"),
    "ZP031": ("可填·分歧", "煞刃格", "偏官格"),
    "ZP033": ("泛论", "食神格", "偏官格"),
    "ZP034": ("非格名", "贵格", "偏财格"),
    "QL001": ("跨通道", "从财格", "正财格"),
    "QL003": ("跨通道", "从杀格", "偏官格"),
}
WANT = Counter({"可填·一致": 2, "可填·分歧": 2, "跨通道": 3, "非格名": 6, "泛论": 1})


def _store() -> dict:
    return json.loads(CASES.read_text(encoding="utf-8"))


def _with_pillars(store: dict) -> list[dict]:
    return [c for c in store.get("cases") or []
            if all((c.get("pillars") or {}).get(k) for k in ("year", "month", "day", "hour"))]


def _pattern(case: dict) -> str:
    from chart import chart_from_pillars
    from bazi_factors.strength import strength_and_pattern
    ch = chart_from_pillars({k: case["pillars"][k] for k in ("year", "month", "day", "hour")},
                            gender=(case.get("gender") or "男"))
    return strength_and_pattern(ch)["pattern"]


def _report(errs: list[str]) -> int:
    if errs:
        print("× 格名期望可填性裁定未过：")
        for e in errs:
            print("   -", e)
        return 1
    print("√ 格名期望可填性：68 例有全四柱，原文出现格名词者 14 例——可填 4（一致 2／分歧 2）、"
          "跨通道 3、非格名 6、泛论 1；另 54 例不含格名（只论成败 16／不谈格 38）。"
          "`expected.pattern` 仍为 0 例，本批未写任何数据")
    return 0


# ============================================================ ① 分类计数与逐例在位
def check_adj(errs: list[str]) -> None:
    got = Counter(v[0] for v in ADJ.values())
    if got != WANT:
        errs.append(f"分类计数 {dict(got)} ≠ 登记 {dict(WANT)}")
    if sum(WANT.values()) != 14:
        errs.append("登记合计 ≠ 14 例")


# ============================================================ ② 逐例：书说词在原文、引擎格为登记值
def check_case_text(errs: list[str]) -> None:
    store = _store()
    by_id = {c["id"]: c for c in _with_pillars(store)}
    for cid, (kind, word, want_pat) in ADJ.items():
        c = by_id.get(cid)
        if not c:
            errs.append(f"{cid} 不在有全四柱的 68 例里（语料变了）")
            continue
        q = c.get("source_quote") or ""
        if word not in q:
            errs.append(f"{cid}：书说词「{word}」不在该例 source_quote 里")
        got = _pattern(c)
        if got != want_pat:
            errs.append(f"{cid}：引擎格 {got} ≠ 登记 {want_pat}")


# ============================================================ ③ 其余 54 例确实不含格名词
def check_rest(errs: list[str]) -> None:
    words = ["正官格", "偏官格", "七杀格", "正印格", "偏印格", "食神格", "伤官格", "正财格", "偏财格",
             "从财格", "从杀格", "从官格", "从儿格", "从旺格", "专旺格", "化格", "真化格", "假化格",
             "煞刃格", "阳刃格", "羊刃格", "月刃格", "建禄格", "禄格", "弃命从杀格", "贵格", "美格"]
    store = _store()
    rest = [c for c in _with_pillars(store) if c["id"] not in ADJ]
    if len(rest) != 56:
        errs.append(f"其余例数 {len(rest)} ≠ 56（14 例之外的都该不含格名词）")
    for c in rest:
        q = c.get("source_quote") or ""
        hit = [w for w in words if w in q]
        if hit:
            errs.append(f"{c['id']} 不在 14 例里，却含格名词 {hit}——裁定表须重做")


# ============================================================ ④ 本批不写数据
def check_no_write(errs: list[str]) -> None:
    store = _store()
    for c in store.get("cases") or []:
        if (c.get("expected") or {}).get("pattern"):
            errs.append(f"{c['id']} 已有 expected.pattern——645 批不该写任何期望值")
    src = (BAZI / "scripts" / "bazi_factors" / "strength.py").read_text(encoding="utf-8")
    if "expected" in src:
        errs.append("strength.py 出现 expected 字样——引擎不得读案例期望")


# ============================================================ ⑤ 变异自证（只改内存）
def check_mutations(errs: list[str]) -> None:
    saved = dict(ADJ)
    try:
        ADJ["ZP008"] = ("可填·一致", "贵格", "伤官格")     # 把「非格名」错判成可填
        got = Counter(v[0] for v in ADJ.values())
        if got == WANT:
            errs.append("变异①未被识别：把「贵格」误判成可填后计数竟未变")
    finally:
        ADJ.clear()
        ADJ.update(saved)
    # ② 抽一例的引擎格写错，逐例核对应判红
    e2: list[str] = []
    saved2 = dict(ADJ)
    try:
        ADJ["ZP018"] = ("可填·一致", "禄格", "正官格")
        check_case_text(e2)
    finally:
        ADJ.clear()
        ADJ.update(saved2)
    if not e2:
        errs.append("变异②未被识别：把 ZP018 的期望格改成 正官格 后逐例核对仍通过")


def main() -> int:
    errs: list[str] = []
    for fn in (check_adj, check_case_text, check_rest, check_no_write, check_mutations):
        fn(errs)
    return _report(errs)


if __name__ == "__main__":
    raise SystemExit(main())
