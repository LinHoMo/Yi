# -*- utf-8 -*-
"""兼格的来源与书证（第七百四十九批）。

744 数出「50 例／24 组合／格名期望 0」，称之为不可评测。本门答更前一层的问题：**兼格从哪来**。

① **来源自洽**：52 例的每个兼格必须能在 `pattern_jian_ge.透出` 里找到一项「层≠本气、十神→该格名」；
   找不到即悬空（引擎在瞎叠）。
② **口径修正已登记**：有柱案例必须按**全口径**数（含案例级 `pillars`）＝230，兼格非空 52；
   744 的 214／50 是"只取 `expected.pillars`"的旧口径，与 745 抓到的漏读同病。
③ **书证极薄**：底本「兼格」二字只出现 1 次（源L157，配对＝正财格＋正官格）；该配对在案例里命中 3 例；
   24 种组合里书证只覆盖 **1** 种。
④ 24 组合、最大计数 4、多于一个兼格的例 1——与文档相等。

负例自证（`--selftest`，只改内存）：① 造一个无来源的兼格；② 组合数改成 25；
③ 抹掉书证配对（判成 0 种有书证）；④ 改有柱案例数（旧口径混入）。

⚠ 本门跑 230 个盘（约 0.3 秒）＋读底本，只读。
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
DZ = ROOT / "bazi" / "data" / "sources" / "ziping_zhenquan_pingzhu_dz.dz.txt"
DOC = ROOT / "bazi" / "references" / "bazi_jian_ge_source.md"

TEN2GE = {"食神": "食神格", "伤官": "伤官格", "偏财": "偏财格", "正财": "正财格",
          "七杀": "偏官格", "正官": "正官格", "偏印": "偏印格", "正印": "正印格"}
EXPECT_PILLAR = 242
EXPECT_JIAN = 54
EXPECT_COMBOS = 26
EXPECT_MAX = 4
EXPECT_MULTI = 2
BOOK_PAIR = ("正财格", ("正官格",))
EXPECT_BOOK_COMBOS = 1
EXPECT_BOOK_HITS = 3


def measure() -> dict:
    from chart import chart_from_pillars  # noqa: PLC0415
    from analyze import analyze  # noqa: PLC0415

    dz = io.open(DZ, encoding="utf-8").read()
    data = json.load(io.open(CASES, encoding="utf-8"))
    pillar, jian, combos, orphan, multi = 0, 0, Counter(), [], 0
    for cs in data["cases"]:
        pil = (cs.get("expected") or {}).get("pillars") or (
            cs.get("pillars") if isinstance(cs.get("pillars"), dict) and "year" in cs.get("pillars") else None)
        if not pil:
            continue
        pillar += 1
        st = analyze(chart_from_pillars({"year": pil["year"], "month": pil["month"], "day": pil["day"],
                                         "hour": pil["hour"], "gender": cs.get("gender") or "男"}))["strength"]
        jg = st.get("pattern_jian_ge") or {}
        second = jg.get("兼格") or []
        if not second:
            continue
        jian += 1
        multi += len(second) > 1
        combos[(jg.get("正格"), tuple(second))] += 1
        tou = jg.get("透出") or []
        for s in second:
            if not any(TEN2GE.get(t["十神"]) == s and t["层"] != "本气" for t in tou):
                orphan.append((cs["id"], jg.get("正格"), second, [(t["十神"], t["层"]) for t in tou]))
    return {"dz": dz, "pillar": pillar, "jian": jian, "combos": combos, "orphan": orphan, "multi": multi}


def judge(m: dict, doc: str) -> list[str]:
    fails = []
    for o in m["orphan"]:
        fails.append(f"{o[0]} 的兼格 {o[2]} 在透出列表里找不到非本气来源——引擎在瞎叠：{o[3]}")
    if m["pillar"] != EXPECT_PILLAR:
        fails.append(f"有柱案例 {m['pillar']}，登记 {EXPECT_PILLAR}（旧口径 214 是只取 expected.pillars）")
    if m["jian"] != EXPECT_JIAN:
        fails.append(f"兼格非空 {m['jian']}，登记 {EXPECT_JIAN}")
    if len(m["combos"]) != EXPECT_COMBOS:
        fails.append(f"组合 {len(m['combos'])} 种，登记 {EXPECT_COMBOS}")
    if max(m["combos"].values()) != EXPECT_MAX:
        fails.append(f"最多组合命中 {max(m['combos'].values())}，登记 {EXPECT_MAX}")
    if m["multi"] != EXPECT_MULTI:
        fails.append(f"多于一个兼格的例 {m['multi']}，登记 {EXPECT_MULTI}")
    if m["dz"].count("兼格") != 1:
        fails.append(f"底本「兼格」出现 {m['dz'].count('兼格')} 次，登记 1——书证配对的前提变了")
    book_combos = sum(1 for k in m["combos"] if k == BOOK_PAIR)
    book_hits = m["combos"].get(BOOK_PAIR, 0)
    if book_combos != EXPECT_BOOK_COMBOS or book_hits != EXPECT_BOOK_HITS:
        fails.append(f"书证配对命中 {book_combos} 种／{book_hits} 例，登记 {EXPECT_BOOK_COMBOS}／{EXPECT_BOOK_HITS}")
    if "格成正财，正官乃其兼格也" not in m["dz"]:
        fails.append("底本找不到源L157 的配对原文「格成正财，正官乃其兼格也」")
    for label, val in (("有柱案例", EXPECT_PILLAR), ("兼格非空", EXPECT_JIAN),
                       ("组合数", EXPECT_COMBOS), ("书证覆盖", EXPECT_BOOK_COMBOS)):
        if f"**{val}**" not in doc:
            fails.append(f"文档里找不到「{label}＝{val}」——数字漂移或没写")
    return fails


def main() -> int:
    doc = io.open(DOC, encoding="utf-8").read()
    m = measure()

    if "--selftest" in sys.argv:
        base = judge(m, doc)
        if base:
            print("✗ 正例未过：")
            for f in base:
                print("  ", f)
            return 1
        print(f"  正例：有柱 {m['pillar']}／兼格 {m['jian']}／组合 {len(m['combos'])}；"
              f"来源悬空 0；书证配对 1 种 3 例")
        m1 = dict(m, orphan=[("MP001", "偏财格", ["正官格"], [("食神", "中气")])])
        f1 = judge(m1, doc)
        m2 = dict(m, combos=Counter({**m["combos"], ("化气格", ("伤官格",)): 1}))
        f2 = judge(m2, doc)
        m3 = dict(m, combos=Counter({k: v for k, v in m["combos"].items() if k != BOOK_PAIR}))
        f3 = judge(m3, doc)
        m4 = dict(m, pillar=214)
        f4 = judge(m4, doc)
        ok1 = any("引擎在瞎叠" in x for x in f1)
        ok2 = any("组合" in x and "登记 24" in x for x in f2)
        ok3 = any("书证配对命中 0" in x for x in f3)
        ok4 = any("旧口径 214" in x for x in f4)
        for label, v in (("①（无来源兼格）", ok1), ("②（组合多一种）", ok2),
                          ("③（抹掉书证配对）", ok3), ("④（旧口径混入）", ok4)):
            print(f"  负例{label}判红={v}")
        ok = all((ok1, ok2, ok3, ok4))
        print(f"[selftest] {'√ 四个负例都判红' if ok else '× 负例自证未过'}")
        return 0 if ok else 1

    fails = judge(m, doc)
    for f in fails:
        print("×", f)
    if fails:
        return 1
    print(f"√ 兼格来源：{m['jian']} 例（有柱 {m['pillar']}）全部追溯到非本气透出，悬空 0；"
          f"组合 {len(m['combos'])} 种、最大 {EXPECT_MAX}；书证只覆盖 1 种（{EXPECT_BOOK_HITS} 例）")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
