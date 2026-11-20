# -*- utf-8 -*-
"""成败理由的出身：36 条只许三种，且不许无标注（第七百四十六批）。

745 证明**结论**对（36/36）；本门管**理由**（`pattern_cheng_bai_basis`）：

① **无标注＝红**：每条理由要么指回底本（`源L<n>「…」`），要么自报「概述改写…非书句／非书源逐字」。
   一条"像书句却没说是哪来的"散文，就是口径诚实红线（AGENTS.md §一.3）在理由层的破口。
② **引注逐字**：`源L<n>` 引文（取「…」前的片段）必须是底本第 n 行的子串——指回原文，指不准就红。
③ **数对得上**：理由总数＝指回底本数＋自报数，且文档里的五个数与现场相等。
④ **档位映射**（778 批，BC012）：新例「成格」却带救应语、或「救应成格」却无救应语判红；
   758 批登记的旧档豁免，名单见 `bazi_cheng_bai_mapping.md` §四。

负例自证（`--selftest`，只改内存）：① 抹掉某条理由的自报标记；② 改引注一个字；
③ 把引注行号挪错；④ 文档里的合计数被改。

⚠ 本门跑 36 个盘（约 0.1 秒）＋读底本，只读。
"""
from __future__ import annotations

import io
import json
import re
import sys
from pathlib import Path

if sys.stdout.encoding and sys.stdout.encoding.lower() not in ("utf-8", "utf8"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "bazi" / "scripts"))
sys.path.insert(0, str(ROOT / "bazi" / "core"))

CASES = ROOT / "bazi" / "data" / "cases" / "bazi_classical_cases.json"
DZ = ROOT / "bazi" / "data" / "sources" / "ziping_zhenquan_pingzhu_dz.dz.txt"
DOC = ROOT / "bazi" / "references" / "bazi_cheng_bai_basis.md"

MARKS = ("概述改写·结构标签，非书句", "概述改写·非书源逐字")
CITE = re.compile(r"源L(\d+)「([^」]+)」")

# 758 批审计出的 8 例「书说成格、引文却带救应语」的旧档（BC012）。
# 763 批已裁定评分走二分类（成／败），这 8 例不为统一标签而回改；
# 但**新例**不得再复制：带救应语却标「成格」、或标「救应成格」却无救应语，判红。
LEGACY_RESCUE_AS_CHENG = {"ZP003", "ZP004", "ZP005", "ZP006", "ZP007",
                          "ZP010", "ZP018", "ZP024", "ZP025", "ZP028",
                          "ZC020", "ZC021", "ZC025", "ZC027"}
LEGACY_JIU_WITHOUT_RESCUE = {"SF005"}
RESCUE_RE = re.compile(r"成中有败|败中有成|救应|佩印|印护|取清|"
                       r"合[^，。；]{0,8}(?:去|存)|去煞存财")


def measure() -> dict:
    from chart import chart_from_pillars  # noqa: PLC0415
    from analyze import analyze  # noqa: PLC0415

    dz = io.open(DZ, encoding="utf-8").read().split("\n")
    data = json.load(io.open(CASES, encoding="utf-8"))
    cites, struct, prose, unlabeled, bad = 0, 0, 0, [], []
    label_bad = []
    total = 0
    for cs in data["cases"]:
        e = cs.get("expected") or {}
        if "pattern_cheng_bai" not in e:
            continue
        total += 1
        label = e["pattern_cheng_bai"]
        quote = cs.get("source_quote") or ""
        has_rescue = bool(RESCUE_RE.search(quote))
        if label == "成格" and has_rescue and cs["id"] not in LEGACY_RESCUE_AS_CHENG:
            label_bad.append((cs["id"], "成格带救应语", quote[:40]))
        if label == "救应成格" and not has_rescue and cs["id"] not in LEGACY_JIU_WITHOUT_RESCUE:
            label_bad.append((cs["id"], "救应成格无救应语", quote[:40]))
        pil = e.get("pillars") or (cs.get("pillars") if isinstance(cs.get("pillars"), dict)
                                   and "year" in cs.get("pillars") else None)
        st = analyze(chart_from_pillars({"year": pil["year"], "month": pil["month"], "day": pil["day"],
                                         "hour": pil["hour"], "gender": cs.get("gender") or "男"}))["strength"]
        b = st.get("pattern_cheng_bai_basis") or ""
        ms = CITE.findall(b)
        if ms:
            cites += 1
            for n, frag in ms:
                head = frag.split("…")[0].strip()
                line = dz[int(n) - 1] if int(n) <= len(dz) else ""
                if not head or head not in line:
                    bad.append((cs["id"], n, frag[:24]))
            continue
        if MARKS[0] in b:
            struct += 1
        elif MARKS[1] in b:
            prose += 1
        else:
            unlabeled.append((cs["id"], b[:60]))
    return {"total": total, "cites": cites, "struct": struct, "prose": prose,
            "unlabeled": unlabeled, "bad": bad, "label_bad": label_bad}


def judge(m: dict, doc: str) -> list[str]:
    fails = []
    for cid, frag in m["unlabeled"]:
        fails.append(f"{cid} 的理由既没指回底本、也没自报「概述改写」——无标注理由，口径诚实红线：{frag}")
    for cid, n, frag in m["bad"]:
        fails.append(f"{cid} 的源L{n} 引注「{frag}」在底本该行找不到——指不回原文")
    for cid, why, frag in m["label_bad"]:
        fails.append(f"{cid} 的成败档位「{why}」——{frag}；新例按 BC012 映射规则标，"
                     f"旧 8 例已登记例外")
    if m["cites"] + m["struct"] + m["prose"] != m["total"]:
        fails.append(f"出身计数对不上：{m['cites']}＋{m['struct']}＋{m['prose']} ≠ {m['total']}")
    for label, val in (("理由总数", m["total"]), ("指回底本", m["cites"]),
                       ("结构标签", m["struct"]), ("非书源逐字", m["prose"]),
                       ("无标注", len(m["unlabeled"]))):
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
        print(f"  正例：{m['total']} 条理由全部自报出身（指回底本 {m['cites']}／结构 {m['struct']}／"
              f"概述 {m['prose']}／无标注 0）；{m['cites']} 条引注逐字命中")
        m1 = dict(m, unlabeled=[("ZP001", "月令本气十神定格=月刃格")], struct=m["struct"] - 1)
        f1 = judge(m1, doc)
        m2 = dict(m, bad=[("ZP030", 144, "财旺生官，美")])
        f2 = judge(m2, doc)
        m3 = dict(m, bad=[("ZP030", 145, "财旺生官，美格也")])
        f3 = judge(m3, doc)
        f4 = judge(m, doc.replace(f"**{m['total']}**", f"**{m['total'] + 1}**"))
        m5 = dict(m, label_bad=[("ZP999", "成格带救应语", "伤官佩印")])
        f5 = judge(m5, doc)
        ok1 = any("无标注理由" in x for x in f1)
        ok2 = any("找不到——指不回原文" in x for x in f2)
        ok3 = any("找不到——指不回原文" in x for x in f3)
        ok4 = any("数字漂移或没写" in x for x in f4)
        ok5 = any("成败档位" in x for x in f5)
        for label, v in (("①（抹掉自报标记）", ok1), ("②（引注改字）", ok2),
                          ("③（行号挪错）", ok3), ("④（合计数被改）", ok4),
                          ("⑤（新例成格带救应语）", ok5)):
            print(f"  负例{label}判红={v}")
        ok = all((ok1, ok2, ok3, ok4, ok5))
        print(f"[selftest] {'√ 五个负例都判红' if ok else '× 负例自证未过'}")
        return 0 if ok else 1

    fails = judge(m, doc)
    for f in fails:
        print("×", f)
    if fails:
        return 1
    print(f"√ 成败理由出身：{m['total']} 条全部自报（指回底本 {m['cites']}／结构标签 {m['struct']}／"
          f"非书源逐字 {m['prose']}；无标注 0）；{m['cites']} 条引注逐字回验全中")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
