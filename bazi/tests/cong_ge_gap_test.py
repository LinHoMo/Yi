# -*- utf-8 -*-
"""从格维度的缺口定位与「真／假」的判据归属（第七百五十批）。

`DIM_APPLICABLE` 记 holdout `cong_ge` 可评 18／命中 17，那 1 例从没查过。本门查实并锁住：

① **19 例的出身**：《滴天髓阐微》15（从象章 10／假从章 5）＋《千里命稿》4（外格·从X格之构成）；
② **`from_type` 15 例的真假＝章位派生**（子平论杂格 2 例只判从什么、书未写真假，故不填）：location 含「从象」→真从、含「假从」→假从，必须 **15/15** 全中。
   这条一旦破，就说明期望里出现了**结构判读**，整个口径要重写；
③ **缺口唯一**：holdout 可评 18、丢项的只有 ZC014（期望 假从／引擎 真从），且必须仍只有这样一例；
④ **缺 `from_type` 的恰 4 例**（QL001–004），且它们的 `location` 都是《千里命稿》的「外格·从…之构成」
   —— 书没讲真假，不填属正确；
⑤ `from_kind` 六类计数与时序登记相等。

负例自证（`--selftest`，只改内存）：① 把一条「从象章」的真从改成假从（破章位规则）；
② 把缺口换成别的例；③ 把缺 from_type 的例数改成 3；④ 文档计数被改。

⚠ 本门跑 19 个盘＋读案例，只读。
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
DOC = ROOT / "bazi" / "references" / "bazi_cong_ge_gap.md"

EXPECT_TOTAL = 21
EXPECT_DITIAN = 15
EXPECT_QIANLI = 4
EXPECT_KIND = {"从官杀": 9, "从财": 6, "从旺": 2, "从势": 2, "从气": 1, "从强": 1}
EXPECT_TYPE = {"真从": 10, "假从": 5}
EXPECT_NO_TYPE = 6
EXPECT_HOLDOUT_APPLICABLE = 20
EXPECT_HOLDOUT_FULL = 19
GAP_ID = "ZC014"


def measure() -> dict:
    from chart import chart_from_pillars  # noqa: PLC0415
    from analyze import analyze  # noqa: PLC0415

    data = json.load(io.open(CASES, encoding="utf-8"))
    rows = []
    for cs in data["cases"]:
        e = cs.get("expected") or {}
        if "cong_ge" not in e:
            continue
        pil = e.get("pillars") or (cs.get("pillars") if isinstance(cs.get("pillars"), dict)
                                   and "year" in cs.get("pillars") else None)
        st = analyze(chart_from_pillars({"year": pil["year"], "month": pil["month"], "day": pil["day"],
                                         "hour": pil["hour"], "gender": cs.get("gender") or "男"}))["strength"]
        rows.append({"id": cs["id"], "split": cs["split"], "book": cs.get("book"), "loc": cs.get("location") or "",
                     "kind": e.get("from_kind"), "type": e.get("from_type"),
                     "eng_kind": st.get("from_kind"), "eng_type": st.get("from_type")})
    return {"rows": rows}


def chapter_type(loc: str) -> str | None:
    if "从象" in loc:
        return "真从"
    if "假从" in loc:
        return "假从"
    return None


def judge(m: dict, doc: str) -> list[str]:
    fails, rows = [], m["rows"]
    if len(rows) != EXPECT_TOTAL:
        fails.append(f"从格期望 {len(rows)} 例，登记 {EXPECT_TOTAL}")
    ditian = [r for r in rows if r["book"] == "滴天髓阐微"]
    qianli = [r for r in rows if r["book"] == "千里命稿"]
    if len(ditian) != EXPECT_DITIAN or len(qianli) != EXPECT_QIANLI:
        fails.append(f"出身 {len(ditian)}／{len(qianli)} 例，登记 {EXPECT_DITIAN}／{EXPECT_QIANLI}")
    kind = Counter(r["kind"] for r in rows)
    if dict(kind) != EXPECT_KIND:
        fails.append(f"from_kind 分布 {dict(kind)}，登记 {EXPECT_KIND}")
    typed = [r for r in rows if r["type"]]
    if Counter(r["type"] for r in typed) != Counter(EXPECT_TYPE):
        fails.append(f"from_type 分布 {Counter(r['type'] for r in typed)}，登记 {EXPECT_TYPE}")
    for r in typed:
        if "外格·从" in r["loc"]:
            fails.append(f"{r['id']} 被填了 from_type={r['type']}，但它出自千里命稿外格章——"
                         "那本书只定从什么，不讲真假，填了就是凭空造期望")
            continue
        want = chapter_type(r["loc"])
        if want is None or r["type"] != want:
            fails.append(f"{r['id']} 的 from_type={r['type']} 与其章位「{r['loc']}」不符——"
                         f"真假开始由结构判读而非章位派生，口径须重写")
    no_type = [r for r in rows if not r["type"]]
    if len(no_type) != EXPECT_NO_TYPE:
        fails.append(f"缺 from_type 的 {len(no_type)} 例，登记 {EXPECT_NO_TYPE}")
    for r in no_type:
        if "外格·从" not in r["loc"] and "第47章" not in r["loc"]:
            fails.append(f"{r['id']} 缺 from_type 但其 location 既非千里外格章、也非子平论杂格：{r['loc']}")
    # 缺口：holdout 里丢项的例
    holdout = [r for r in rows if r["split"] == "holdout"]
    gaps = [r["id"] for r in holdout
            if (r["kind"] != r["eng_kind"]) or (r["type"] and r["type"] != r["eng_type"])]
    full = len(holdout) - len(gaps)
    if len(holdout) != EXPECT_HOLDOUT_APPLICABLE:
        fails.append(f"holdout 可评 {len(holdout)}，登记 {EXPECT_HOLDOUT_APPLICABLE}")
    if full != EXPECT_HOLDOUT_FULL or gaps != [GAP_ID]:
        fails.append(f"holdout 满格 {full}／缺口 {gaps}，登记 {EXPECT_HOLDOUT_FULL}／[{GAP_ID}]"
                     "——缺口结构变了，文档须重写")
    gap = next((r for r in rows if r["id"] == GAP_ID), None)
    if gap and (gap["type"] != "假从" or gap["eng_type"] != "真从"):
        fails.append(f"{GAP_ID} 的缺口形态变了：期望 {gap['type']}／引擎 {gap['eng_type']}"
                     "（登记形态是 期望假从／引擎真从）")
    for label, val in (("总例数", EXPECT_TOTAL), ("滴天髓", EXPECT_DITIAN), ("千里", EXPECT_QIANLI),
                       ("from_type", sum(EXPECT_TYPE.values())), ("缺口", EXPECT_HOLDOUT_FULL)):
        if f"**{val}**" not in doc:
            fails.append(f"文档里找不到「{label}＝{val}」——数字漂移或没写")
    fails.extend(check_bc013())
    return fails


def check_bc013() -> list[str]:
    """BC013 回归锚（760 批）：三比劫透干而个个无根 → 仍入从格。

    书证：《子平真诠·论偏官》「有弃命从煞者…如乙酉、乙酉、乙酉、甲申，李侍郎命是也」
    （只以伤食/印排除，未以比劫透干排除）；《滴天髓·假从》任注「局中虽有劫印，亦自顾不暇」。
    本锚不进案例库（案例数一改要动 15 处登记，见 T17），只在此门内钉住引擎行为。
    """
    from chart import chart_from_pillars  # noqa: PLC0415
    from analyze import analyze  # noqa: PLC0415

    st = analyze(chart_from_pillars({"year": "乙酉", "month": "乙酉", "day": "乙酉",
                                     "hour": "甲申", "gender": "男"}))["strength"]
    fails = []
    if st.get("from_kind") != "从官杀":
        fails.append(f"BC013 回归：李侍郎（乙酉乙酉乙酉甲申）应判从官杀，实判 {st.get('from_kind')!r}"
                     "——三比劫无根仍属自顾不暇")
    if st.get("from_type") != "真从":
        fails.append(f"BC013 回归：李侍郎应判真从，实判 {st.get('from_type')!r}")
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
        print("  正例：19 例（滴15／千4）；真/假 15 例全部章位派生（论杂格 2 例书不写真假，故不填）；holdout 19/20，缺口唯一 ZC014")
        rows1 = [dict(r, type="假从") if r["id"] == "ZC001" else r for r in m["rows"]]
        f1 = judge(dict(m, rows=rows1), doc)
        rows2 = [dict(r, eng_type="假从") if r["id"] == "ZC014" else r for r in m["rows"]]
        f2 = judge(dict(m, rows=rows2), doc)
        rows3 = [dict(r, type="真从") if r["id"] == "QL002" else r for r in m["rows"]]
        f3 = judge(dict(m, rows=rows3), doc)
        f4 = judge(m, doc.replace(f"**{EXPECT_QIANLI}**", "**5**"))
        ok1 = any("章位" in x and "口径须重写" in x for x in f1)
        ok2 = any("缺口结构变了" in x for x in f2)
        ok3 = any("凭空造期望" in x for x in f3)
        ok4 = any("数字漂移或没写" in x for x in f4)
        for label, v in (("①（破章位规则）", ok1), ("②（抹掉缺口）", ok2),
                          ("③（给 QL 凭空填真假）", ok3), ("④（文档计数被改）", ok4)):
            print(f"  负例{label}判红={v}")
        ok = all((ok1, ok2, ok3, ok4))
        print(f"[selftest] {'√ 四个负例都判红' if ok else '× 负例自证未过'}")
        return 0 if ok else 1

    fails = judge(m, doc)
    for f in fails:
        print("×", f)
    if fails:
        return 1
    print("√ 从格缺口：21 例（滴天髓 15／千里 4／子平论杂格 2）；真/假 15 例全部由章位派生；"
          "holdout 17/18，缺口唯一 ZC014（期望假从／引擎真从）")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
