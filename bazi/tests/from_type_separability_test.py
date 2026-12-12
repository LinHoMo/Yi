# -*- coding: utf-8 -*-
"""653 批：真假从的标签从哪来——ZC014 为什么修不了（只读裁定，不改判据）。

查清三件事：
  一、书**正文**对 ZC014 只说「格取从杀」，不说真从假从；「假从」这个标签来自**章位**——
      《滴天髓阐微》第十四章标题为「假从」（源L5121），该例排在这一章里（源L5175）。
  二、真假从因此是**章位标签**，不是四柱特征。反证很干净：ZC003（书真从）与 ZC014（书假从）
      的特征完全相同——都是「印透干、且被从神克」，任何只读四柱的判据对二者返回同一个值。
  三、现行引擎（368 批「透干印比还有没有气」）在 15 例上 **14/15**；
      四条候选通用判据最好也只有 12/15（错 3 例）。要修 ZC014，必须带崩 3～8 例。
      ⇒ **修不了**：不是代码没做，是这一维在书里就不是特征判据。
"""
import sys as _sys
if hasattr(_sys.stdout, "reconfigure"):
    _sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if hasattr(_sys.stderr, "reconfigure"):
    _sys.stderr.reconfigure(encoding="utf-8", errors="replace")
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "bazi" / "eval"))
sys.path.insert(0, str(ROOT / "bazi" / "scripts"))
sys.path.insert(0, str(ROOT / "bazi" / "core"))

import evaluate as E                                        # noqa: E402
from yishu_core.symbols import KE_CYCLE, STEM_ELEMENTS      # noqa: E402

if hasattr(sys, "stdout") and hasattr(sys, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

STORE = ROOT / "bazi" / "data" / "cases" / "bazi_classical_cases.json"
DZ = ROOT / "bazi" / "data" / "sources" / "ditian_sui_chanwei_dz.dz.txt"

YINBI = {"正印", "偏印", "比肩", "劫财"}
CONG = {"正官", "偏官", "七杀", "正财", "偏财", "食神", "伤官"}
KE_OF = {v: k for k, v in KE_CYCLE.items()}      # 被克者 → 克者（五行）

WANT_IDS = 15
WANT_MISMATCH = {"ZC014"}
WANT_RULE_ERRS = {"R1": 8, "R2": 4, "R3": 3, "R4": 5}


def features(pil: dict) -> dict:
    stems = {k: (pil.get(k) or {}).get("stem") or "" for k in ("year", "month", "day", "hour")}
    gods = {k: (pil.get(k) or {}).get("ten_god") or "" for k in ("year", "month", "day", "hour")}
    yinbi = [stems[k] for k in ("year", "month", "hour") if gods[k] in YINBI]
    cong = [stems[k] for k in ("year", "month", "hour") if gods[k] in CONG]
    yinbi_ke = [s for s in yinbi
                if any(KE_OF.get(STEM_ELEMENTS.get(s), "") == STEM_ELEMENTS.get(d, "") for d in cong)]
    day_ke = [d for d in cong
              if KE_OF.get(STEM_ELEMENTS.get(stems["day"]), "") == STEM_ELEMENTS.get(d, "")]
    return {"yinbi": yinbi, "cong": cong, "yinbi_ke": yinbi_ke, "day_ke": day_ke}


RULES = {
    "R1": ("印比透干即假", lambda f: "假从" if f["yinbi"] else "真从"),
    "R2": ("印比透干且被从神克", lambda f: "假从" if (f["yinbi"] and f["yinbi_ke"]) else "真从"),
    "R3": ("印比透干且日主被从神克", lambda f: "假从" if (f["yinbi"] and f["day_ke"]) else "真从"),
    "R4": ("印比透干且从神透≥2", lambda f: "假从" if (f["yinbi"] and len(f["cong"]) >= 2) else "真从"),
}


def main() -> int:
    errs: list[str] = []
    store = json.loads(STORE.read_text(encoding="utf-8"))
    cases = [c for c in store["cases"] if (c.get("expected") or {}).get("from_type")]
    if len(cases) != WANT_IDS:
        errs.append(f"带 from_type 期望的例数 {len(cases)} ≠ {WANT_IDS}")
    by_id = {c["id"]: c for c in cases}
    out = E.run_ids([c["id"] for c in cases], gender_default="男")
    eng = {c["id"]: c for c in out["cases"]}

    # ---------------------------------------------- ① 现行引擎 14/15，唯一分歧是 ZC014
    mismatch = set()
    for cid, c in by_id.items():
        e = eng.get(cid) or {}
        if e.get("error"):
            errs.append(f"{cid} 起盘失败：{e['error'][:60]}")
            continue
        got = (e.get("strength") or {}).get("from_type")
        if got != c["expected"]["from_type"]:
            mismatch.add(cid)
    if mismatch != WANT_MISMATCH:
        errs.append(f"真假从分歧集变了：{sorted(mismatch)} ≠ {sorted(WANT_MISMATCH)}")

    # ---------------------------------------------- ② 四条候选判据全部劣于现行
    rule_errs = {}
    for key, (label, fn) in RULES.items():
        bad = []
        for cid, c in by_id.items():
            e = eng.get(cid) or {}
            if e.get("error"):
                continue
            f = features(e.get("pillars") or {})
            if fn(f) != c["expected"]["from_type"]:
                bad.append(cid)
        rule_errs[key] = len(bad)
        if len(bad) != WANT_RULE_ERRS[key]:
            errs.append(f"{key}（{label}）错例数 {len(bad)} ≠ 锁 {WANT_RULE_ERRS[key]}：{bad}")
        if "ZC014" not in bad and fn(features(eng["ZC014"].get("pillars") or {})) != "假从":
            errs.append(f"{key} 连 ZC014 都修不动——本批结论的对照项变了")
    best_rule = min(rule_errs.values())
    if best_rule <= 1:
        errs.append(f"出现不劣于现行的候选判据（错 {best_rule} 例）——需重新评估是否可落地")

    # ---------------------------------------------- ③ 章位证据：正文不说真假，章节标题说
    lines = DZ.read_text(encoding="utf-8").splitlines()
    if "十四、假从" not in lines[5120]:
        errs.append("源L5121 不再是「十四、假从」标题——底本或行号变了")
    zc_line = lines[5174]
    if not zc_line.startswith("辛金生于孟春，天干丙丁庚辛阴阳相克"):
        errs.append("源L5175 不再是 ZC014 那条正文——底本或行号变了")
    if "假从" in zc_line:
        errs.append("ZC014 正文里出现了「假从」二字：那本章位推定就不成立，须重查")
    if "格取从杀" not in zc_line:
        errs.append("ZC014 正文不再写「格取从杀」")

    # ---------------------------------------------- ④ 变异两条
    # ① 把 ZC014 的期望改「真从」（内存副本），全体一致数须 14→15
    z = by_id["ZC014"]
    tuned = dict(z["expected"], **{"from_type": "真从"})
    m2 = set()
    for cid, c in by_id.items():
        e = eng.get(cid) or {}
        if e.get("error"):
            continue
        exp = tuned if cid == "ZC014" else c["expected"]
        if (e.get("strength") or {}).get("from_type") != exp["from_type"]:
            m2.add(cid)
    if m2:
        errs.append(f"变异①未被识别：改掉 ZC014 期望后仍有分歧 {sorted(m2)}")
    # ② 把 R2 改成恒「假从」，错例数必须变多（证明规则评估器真在算）
    always_fake = len([cid for cid, c in by_id.items() if c["expected"]["from_type"] != "假从"
                       and not (eng.get(cid) or {}).get("error")])
    if always_fake <= WANT_RULE_ERRS["R2"]:
        errs.append(f"变异②不成立：恒假从应错 {always_fake} 例，未多于 R2 的 {WANT_RULE_ERRS['R2']}")

    if errs:
        print("× 真假从可分性：")
        for e in errs:
            print(f"   - {e}")
        return 1

    print("√ 真假从是章位标签（源L5121「十四、假从」章内排入 ZC014，源L5175 正文只说「格取从杀」，全句无「假从」）；"
          f"现行引擎 {WANT_IDS - len(mismatch)}/{WANT_IDS}（唯一分歧 ZC014）；"
          f"四条候选通用判据错例 {rule_errs}（最好 {best_rule} 例错，仍劣于现行的 1 例）⇒ 修 ZC014 必带崩 3～8 例，本批裁定：不修")
    return 0


if __name__ == "__main__":
    sys.exit(main())
