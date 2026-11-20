# -*- utf-8 -*-
"""层次边界门（第七百六十七批）：成格只判结构成立，命贫／富贵属另一维，不进对齐分。

BC015 的两例（《神峰通考》源L816 癸亥三连＋戊午「贫管货药」、源L1819 辛未／辛丑／庚戌／
庚辰「功名无成，终自鳏独」）都是**带盘、书明判贫／无成**，而引擎判**成格**（月刃格／正印格）。
767 批用户裁定 ①：承认「格成」与「命贫」可分离，引擎不改、两例不入评分集，另立边界文档
`references/bazi_cheng_bai_level_boundary.md`。

本门守的是这个裁定的四条**机器可判**后果：
① 任何案例的 `expected` 不得出现层次类键（level／fate_level／wealth／富贵／层次…）——
   一旦出现，说明有人把富贵贫贱塞进了对齐分；
② 神峰那两造**不得**以破格／评分例身份进入 `bazi_classical_cases.json`——它们的书判「贫」
   是层次判断，不是格局成败，入册等于把层次当结构；
③ 正向：评分集里必须已有真破格例（ZC028／ZC029 起），否则「破格」这一档仍是空话；
④ BC017（777 批裁定 A）：三命通会 SMT001「己丑／戊辰／壬辰／庚子」是壬骑龙背变体，
   只登记证据、不入评分——它的书判是「骑龙走冲，不成格」，引擎现判「偏官格·破格」；
   若只填 `pattern_cheng_bai=破格`，会因错误格名假命中（§三.4）。将来补了壬骑龙背识别，
   再同批撤销本条禁入断言。

负例自证（`--selftest`，只改内存）：塞一个 `expected.level` → 必须判红；把 SP1 盘塞进
评分集 → 必须判红；删光破格期望 → 必须判红；把 SMT001 盘以「偏官格·破格」塞进评分集 → 必须判红。
"""
from __future__ import annotations

import copy
import json
import sys
from pathlib import Path

if sys.stdout.encoding and sys.stdout.encoding.lower() not in ("utf-8", "utf8"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parents[2]
SCORED = ROOT / "bazi" / "data" / "cases" / "bazi_classical_cases.json"

FORBIDDEN = ("level", "fate_level", "wealth", "status", "grade", "class",
             "富贵", "层次", "贫富", "贵贱")
# 书判贫／无成、引擎成格的两造（BC015）——不得作为评分例
SP_CHARTS = (
    {"year": "癸亥", "month": "癸亥", "day": "癸亥", "hour": "戊午"},
    {"year": "辛未", "month": "辛丑", "day": "庚戌", "hour": "庚辰"},
)

# BC017：三命通会 SMT001「骑龙走冲，不成格」——壬骑龙背特殊格的变体。
# 777 批裁定 A：只登记证据，不入评分；若将来入册，必须先让引擎识别壬骑龙背格、
# 撤销本禁入断言，否则只填 `pattern_cheng_bai=破格` 会因「偏官格」错误格名假命中（§三.4）。
SMT001_CHART = {"year": "己丑", "month": "戊辰", "day": "壬辰", "hour": "庚子"}


def scan(store: dict) -> list[str]:
    errs: list[str] = []
    cases = store.get("cases") or []
    for c in cases:
        e = c.get("expected") or {}
        for k in e:
            if str(k).lower() in FORBIDDEN:
                errs.append(f"{c.get('id')}：expected 出现层次类键 `{k}`（富贵贫贱不进对齐分）")
        p = c.get("pillars") or e.get("pillars")
        if isinstance(p, dict) and p in SP_CHARTS:
            errs.append(f"{c.get('id')}：神峰「书判贫／引擎成格」两造不得作为评分例入册（BC015 裁定①）")
        if isinstance(p, dict) and p == SMT001_CHART:
            errs.append(f"{c.get('id')}：SMT001 是壬骑龙背变体，不得以「偏官格」等错误格名入分"
                        f"（BC017 裁定 A；先补格名识别再撤销本门）")
    n_po = sum(1 for c in cases
               if (c.get("expected") or {}).get("pattern_cheng_bai") == "破格")
    if n_po < 2:
        errs.append(f"评分集破格期望仅 {n_po} 例（下限 2：ZC028／ZC029）——破格档退化为空话")
    return errs


def main(selftest: bool = False) -> int:
    store = json.loads(SCORED.read_text(encoding="utf-8"))
    errs = scan(store)
    if errs:
        print("× 层次边界未过：")
        for e in errs:
            print("  × " + e)
        return 1
    n_po = sum(1 for c in store["cases"]
               if (c.get("expected") or {}).get("pattern_cheng_bai") == "破格")
    print(f"  √ 评分集 {len(store['cases'])} 例：无层次类 expected 键；神峰两造未入册；"
          f"SMT001 未入册（BC017 A）；破格期望 {n_po} 例（≥2）")

    if selftest:
        bad1 = copy.deepcopy(store)
        bad1["cases"][0].setdefault("expected", {})["level"] = "贫"
        assert any("层次类键" in x for x in scan(bad1)), "负例①（expected.level）未被抓"

        bad2 = copy.deepcopy(store)
        bad2["cases"].append({"id": "EVIL1", "expected": {"pattern_cheng_bai": "破格"},
                              "pillars": dict(SP_CHARTS[0])})
        assert any("EVIL1" in x for x in scan(bad2)), "负例②（神峰盘入评分集）未被抓"

        bad3 = copy.deepcopy(store)
        for c in bad3["cases"]:
            if (c.get("expected") or {}).get("pattern_cheng_bai") == "破格":
                c["expected"].pop("pattern_cheng_bai")
        assert any("破格期望" in x for x in scan(bad3)), "负例③（破格档清空）未被抓"

        bad4 = copy.deepcopy(store)
        bad4["cases"].append({"id": "SMT001", "expected": {"pattern_cheng_bai": "破格"},
                              "pillars": dict(SMT001_CHART)})
        assert any("SMT001" in x and "壬骑龙背" in x for x in scan(bad4)), \
            "负例④（SMT001 以错误格名入评分集）未被抓"
        print("  √ selftest：4 个负例（层次键／神峰盘入册／破格档清空／SMT001 入册）全部被抓")
    return 0


if __name__ == "__main__":
    raise SystemExit(main("--selftest" in sys.argv))
