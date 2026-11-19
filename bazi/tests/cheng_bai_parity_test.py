# -*- utf-8 -*-
"""格之成败：36 例书证逐例对读，且必须证明不是退化满格（第七百四十五批）。

744 批查明格名没有案例期望；格名体系里**唯一有书证**的一面是成败（36 例）。
这一面以前只报 36/36，没人逐例对读——而 100% 既可能是"真对上"，也可能是
"引擎一律判成格"蒙出来的。本门把两件事分开验：

① **逐例对读**：36 例书证 vs 引擎档位，必须 36 一致、0 冲突（不一致逐例点名）；
② **非退化**：引擎输出必须覆盖**至少两档**、且「破格」不得为 0（否则 36/36 是安全输出的假满分）；
③ **分母不虚**：有期望的例数＝可评例数（无柱例必须为 0，否则 36/36 背后有漏评）。

负例自证（`--selftest`，只改内存）：① 造一例冲突；② 把引擎输出压成单一档（退化）；
③ 造一个无柱例（分母虚）；④ 文档里的档位数被改。

⚠ 本门跑 36 个盘（约 0.1 秒），只读。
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
DOC = ROOT / "bazi" / "references" / "bazi_cheng_bai_parity.md"


def pillar_of(cs: dict):
    e = cs.get("expected") or {}
    p = e.get("pillars")
    if p:
        return p, "expected"
    p = cs.get("pillars")
    if isinstance(p, dict) and {"year", "month", "day", "hour"} <= set(p):
        return p, "case"
    return None, "none"


def measure() -> dict:
    from chart import chart_from_pillars  # noqa: PLC0415
    from analyze import analyze  # noqa: PLC0415

    data = json.load(io.open(CASES, encoding="utf-8"))
    same, diffs, na = 0, [], 0
    src_exp = src_case = 0
    exp_c: Counter[str] = Counter()
    got_c: Counter[str] = Counter()
    for cs in data["cases"]:
        e = cs.get("expected") or {}
        if "pattern_cheng_bai" not in e:
            continue
        pil, where = pillar_of(cs)
        if not pil:
            na += 1
            continue
        if where == "expected":
            src_exp += 1
        else:
            src_case += 1
        st = analyze(chart_from_pillars({"year": pil["year"], "month": pil["month"],
                                         "day": pil["day"], "hour": pil["hour"],
                                         "gender": cs.get("gender") or "男"}))["strength"]
        exp, got = e["pattern_cheng_bai"], st.get("pattern_cheng_bai")
        exp_c[exp] += 1
        got_c[got] += 1
        # BC012：评分二分类——「救应成格」是「成格」子类，算一致
        if exp == got or (exp == "成格" and got == "救应成格"):
            same += 1
        else:
            diffs.append((cs["id"], exp, got))
    return {"total": same + len(diffs) + na, "same": same, "diffs": diffs, "na": na,
            "src_exp": src_exp, "src_case": src_case, "exp": dict(exp_c), "got": dict(got_c)}


def judge(m: dict, doc: str) -> list[str]:
    fails = []
    for cid, exp, got in m["diffs"]:
        fails.append(f"{cid}：书证「{exp}」／引擎「{got}」——冲突必须逐例解释或修判据")
    if m["na"]:
        fails.append(f"有 {m['na']} 例有成败期望却无四柱——分母虚，36/36 背后在漏评")
    if len(m["got"]) < 2:
        fails.append(f"引擎只输出一档 {list(m['got'])}——100% 是安全输出的假满分，本门不认")
    if m["got"].get("破格", 0) == 0:
        fails.append("引擎一例破格都没判——档位退化，满格失去意义")
    for label, val in (("有期望例数", m["total"]), ("四柱取 expected", m["src_exp"]),
                       ("四柱取案例级", m["src_case"]), ("一致", m["same"]),
                       ("成格", m["exp"].get("成格", 0)), ("救应成格", m["exp"].get("救应成格", 0)),
                       ("破格", m["exp"].get("破格", 0))):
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
        print(f"  正例：{m['total']} 例逐例对读 {m['same']} 一致／{len(m['diffs'])} 冲突；"
              f"引擎覆盖 {len(m['got'])} 档（破格 {m['got'].get('破格', 0)} 例）——非退化")
        m1 = dict(m, diffs=[("MP001", "成格", "破格")])
        f1 = judge(m1, doc)
        m2 = dict(m, got={"成格": m["total"]})
        f2 = judge(m2, doc)
        m3 = dict(m, na=1, total=m["total"] + 1)
        f3 = judge(m3, doc)
        f4 = judge(m, doc.replace(f"**{m['exp'].get('破格', 0)}**", "**9**"))
        ok1 = any("冲突必须逐例解释" in x for x in f1)
        ok2 = any("假满分" in x for x in f2)
        ok3 = any("分母虚" in x for x in f3)
        ok4 = any("数字漂移或没写" in x for x in f4)
        for label, v in (("①（造一例冲突）", ok1), ("②（压成单一档）", ok2),
                          ("③（无柱例＝分母虚）", ok3), ("④（档位数被改）", ok4)):
            print(f"  负例{label}判红={v}")
        ok = all((ok1, ok2, ok3, ok4))
        print(f"[selftest] {'√ 四个负例都判红' if ok else '× 负例自证未过'}")
        return 0 if ok else 1

    fails = judge(m, doc)
    for f in fails:
        print("×", f)
    if fails:
        return 1
    g = m["got"]
    print(f"√ 格之成败：{m['total']} 例书证逐例对读，{m['same']} 一致／{len(m['diffs'])} 冲突；"
          f"三档齐（成格 {g.get('成格', 0)}／救应成格 {g.get('救应成格', 0)}／破格 {g.get('破格', 0)}）"
          f"——不是退化满格")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
