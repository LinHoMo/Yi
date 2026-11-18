# -*- utf-8 -*-
"""兼格盘点：文档里的每个数都要能从现场复算出来（第七百四十四批）。

743 判定了「书要分列」，但「算出来的兼格对不对」此前没人量过。本门把
`bazi/references/bazi_jian_ge_inventory.md` §二 的六个数**当场复算**：

① 有柱例 214（tune 1／holdout 213）；
② 判出兼格的 50 例（全在 holdout）；
③ 兼格组合去重 24 种；④ 兼格多于一个的 1 例；
⑤ 有「格名」期望的例 0（pattern 维走 `pattern_cheng_bai`）；
⑥ 书证引文含「兼」的 3 例，且**没有一例**含「兼格」二字。

判据是**双向棘轮**：文档说多少、现场就得多少；现场变了（引擎或案例动了），
本门判红逼你回来改文档——写死的数字只能是"这一刻的真"，不能变成"去年的真"。

负例自证（`--selftest`，只改内存）：① 文档数字被改大；② 现场多一例兼格（改判据输入）；
③ 文档声称有格名期望；④ 组合去重数被抹平。

⚠ 本门会跑 214 个盘的 `analyze`（约 0.5 秒），只读，不写盘。
"""
from __future__ import annotations

import io
import json
import sys
from collections import Counter
from pathlib import Path

if sys.stdout.encoding and sys.stdout.encoding.lower() not in ("utf-8", "utf8"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "bazi" / "scripts"))
sys.path.insert(0, str(ROOT / "bazi" / "core"))

CASES = ROOT / "bazi" / "data" / "cases" / "bazi_classical_cases.json"
DOC = ROOT / "bazi" / "references" / "bazi_jian_ge_inventory.md"

EXPECT_KEYS = ("pillars", "ten_gods", "hidden_stems", "tiaohou", "pattern_cheng_bai",
               "cong_ge", "from_kind", "from_type", "shensha")


def measure() -> dict:
    from chart import chart_from_pillars  # noqa: PLC0415
    from analyze import analyze  # noqa: PLC0415

    data = json.load(io.open(CASES, encoding="utf-8"))
    with_pillars = {"tune": 0, "holdout": 0}
    jian = {"tune": 0, "holdout": 0}
    pairs: Counter[str] = Counter()
    multi = 0
    qi = 0
    qi_jian_ge = 0
    name_exp = 0
    for cs in data["cases"]:
        pil = (cs.get("expected") or {}).get("pillars")
        q = cs.get("source_quote") or ""
        if "兼" in q:
            qi += 1
            if "兼格" in q:
                qi_jian_ge += 1
        if not pil:
            continue
        with_pillars[cs["split"]] += 1
        if "pattern" in (cs.get("expected") or {}) or "格名" in (cs.get("expected") or {}):
            name_exp += 1
        st = analyze(chart_from_pillars({"year": pil["year"], "month": pil["month"],
                                         "day": pil["day"], "hour": pil["hour"],
                                         "gender": cs.get("gender") or "男"}))["strength"]
        jg = st.get("pattern_jian_ge") or {}
        if jg.get("兼格"):
            jian[cs["split"]] += 1
            pairs[f"{st.get('pattern')}＋{'+'.join(jg['兼格'])}"] += 1
            if len(jg["兼格"]) > 1:
                multi += 1
    return {
        "with_pillars": sum(with_pillars.values()), "tune": with_pillars["tune"],
        "holdout": with_pillars["holdout"], "jian": sum(jian.values()),
        "jian_holdout": jian["holdout"], "combos": len(pairs), "multi": multi,
        "name_exp": name_exp, "qi": qi, "qi_jian_ge": qi_jian_ge, "top": pairs.most_common(1),
    }


def judge(doc: str, m: dict) -> list[str]:
    fails = []
    want = {
        "有柱例": m["with_pillars"], "判出兼格": m["jian"], "组合去重": m["combos"],
        "多于一个": m["multi"], "格名期望": m["name_exp"], "引文含兼": m["qi"],
    }
    for label, val in want.items():
        if f"**{val}**" not in doc:
            fails.append(f"文档里找不到「{label}＝{val}」这个数（现场复算值）——数字漂移或没写")
    if m["jian_holdout"] != m["jian"]:
        fails.append(f"兼格不再全在 holdout（holdout {m['jian_holdout']}／合计 {m['jian']}）——文档口径要改")
    if m["qi_jian_ge"] != 0:
        fails.append(f"书证引文里出现了「兼格」{m['qi_jian_ge']} 例——第三节「没有一例」的结论要推翻重写")
    if m["name_exp"] != 0:
        fails.append(f"出现了格名期望 {m['name_exp']} 例——「格名不在评测面上」的结论要改")
    return fails


def main() -> int:
    doc = io.open(DOC, encoding="utf-8").read()
    m = measure()

    if "--selftest" in sys.argv:
        base = judge(doc, m)
        if base:
            print("✗ 正例未过：")
            for f in base:
                print("  ", f)
            return 1
        print(f"  正例：214 例复算＝文档六数；兼格 {m['jian']} 例全在 holdout；引文含「兼格」0 例")
        f1 = judge(doc.replace(f"**{m['jian']}**", f"**{m['jian'] + 1}**"), m)
        m2 = dict(m, jian_holdout=m["jian"] - 1)
        f2 = judge(doc, m2)
        f3 = judge(doc, dict(m, name_exp=3))
        f4 = judge(doc.replace(f"**{m['combos']}**", "**1**"), m)
        ok1 = any("数字漂移或没写" in x for x in f1)
        ok2 = any("不再全在 holdout" in x for x in f2)
        ok3 = any("格名期望" in x for x in f3)
        ok4 = any("数字漂移或没写" in x for x in f4)
        for label, v in (("①（文档数字改大）", ok1), ("②（兼格不全在 holdout）", ok2),
                          ("③（出现格名期望）", ok3), ("④（组合数被抹平）", ok4)):
            print(f"  负例{label}判红={v}")
        ok = all((ok1, ok2, ok3, ok4))
        print(f"[selftest] {'√ 四个负例都判红' if ok else '× 负例自证未过'}")
        return 0 if ok else 1

    fails = judge(doc, m)
    for f in fails:
        print("×", f)
    if fails:
        return 1
    print(f"√ 兼格盘点：{m['with_pillars']} 例有柱（tune {m['tune']}／holdout {m['holdout']}），"
          f"{m['jian']} 例判出兼格（组合 {m['combos']} 种、多于一个 {m['multi']} 例）；"
          f"格名期望 {m['name_exp']} 例、引文含「兼格」{m['qi_jian_ge']} 例——兼格不可评测已记账")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
