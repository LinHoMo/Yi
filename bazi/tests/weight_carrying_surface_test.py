# -*- coding: utf-8 -*-
"""652 批：`WEIGHTS` 的 100.0% 到底由什么撑着——例内权重、承载面与四舍五入（只读审计）。

三件事本批查清：
  一、`WEIGHTS` 是**例内权重**，不是跨例份额。
      `pct(dims)` = Σearned / Σapplicable（applicable＝该例**实际有期望**的子项权重之和），
      `aggregate().avg` = **各例百分比的无权平均** ⇒ 每例话语权相同，与它带几维无关。
      一个只考神煞（8 分）且全对的例计 100%，与一个八维齐全（100 分）全对的例**等价**；
      反过来说，「shensha 权重 8」并不意味着神煞在总分上占 8%。

  二、`n=61` 不是 61 个样本，是「61 例里每维几个例」：
      tune 的 pillars / ten_gods / hidden_stems / cong_ge **各只有 1 例**，
      tiaohou 60 例，pattern / shensha / dayun **0 例**
      ⇒ tune 的 100.0% 实际上是「调候一维的均分」；§四.2 那条 tune 回归门槛几乎只对调候生效。
      真正的承载面在 holdout：213 / 213 / 213 / 51 / 36 / 18 / 5 / 0。

  三、holdout 的 100.0% 是**四舍五入**：唯一非满分例 ZC014 得 98.08%（`cong_ge` 3/4，真/假判成真从），
      279 例平均 99.9931 → 显示 100.0，基线 ≥100 照样通过。
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "bazi" / "eval"))
sys.path.insert(0, str(ROOT / "bazi" / "scripts"))
sys.path.insert(0, str(ROOT / "bazi" / "core"))

import evaluate as E                                    # noqa: E402
from yishu_core.eval import aggregate, pct              # noqa: E402

if hasattr(sys, "stdout") and hasattr(sys, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

STORE = ROOT / "bazi" / "data" / "cases" / "bazi_classical_cases.json"

WANT_WEIGHTS = {"pillars": 24, "ten_gods": 16, "hidden_stems": 8, "tiaohou": 16,
                "pattern": 12, "cong_ge": 4, "shensha": 8, "dayun": 12}
KEYMAP = {"pillars": ["pillars"], "ten_gods": ["ten_gods"], "hidden_stems": ["hidden_stems"],
          "tiaohou": ["tiaohou"], "pattern": ["pattern", "pattern_cheng_bai"],
          "cong_ge": ["cong_ge", "from_kind"], "shensha": ["shensha"],
          "dayun": ["dayun", "dayun_direction"]}
WANT_TUNE = {"pillars": 1, "ten_gods": 1, "hidden_stems": 1, "tiaohou": 60,
             "pattern": 0, "cong_ge": 1, "shensha": 0, "dayun": 0}
WANT_HOLD = {"pillars": 213, "ten_gods": 213, "hidden_stems": 213, "tiaohou": 51,
             "pattern": 36, "cong_ge": 18, "shensha": 5, "dayun": 0}


def main() -> int:
    errs: list[str] = []

    # ---------------------------------------------- ① 权重表本身
    if E.WEIGHTS != WANT_WEIGHTS:
        errs.append(f"WEIGHTS 变了：{E.WEIGHTS}")
    if sum(E.WEIGHTS.values()) != 100:
        errs.append("权重合计不再等于 100")

    # ---------------------------------------------- ② 例内归一的语义（合成维度，不跑引擎）
    cases = [
        ("只考神煞且全对", {"shensha": (8, 8, "√")}, 100.0, 8),
        ("八维齐全全对", {k: (v, v, "√") for k, v in WANT_WEIGHTS.items()}, 100.0, 100),
        ("只考神煞对一半", {"shensha": (4, 8, "×")}, 50.0, 8),
        ("分母 52 的例错一格", {"pillars": (24, 24, ""), "ten_gods": (16, 16, ""),
                            "hidden_stems": (8, 8, ""), "cong_ge": (3, 4, "")},
         51 * 100.0 / 52, 52),
    ]
    for label, dims, want_p, want_app in cases:
        got_p, got_app = pct(dims)
        if got_app != want_app or abs(got_p - want_p) > 1e-6:
            errs.append(f"{label}：pct={got_p:.2f}/{got_app} ≠ {want_p}/{want_app}")

    # 跨例是**无权平均**：一例 100%（分母 8）与一例 50%（分母 100）→ 75%，不是按分母加权
    rows = [{"pct": 100.0, "dims": {"shensha": (8, 8, "")}},
            {"pct": 50.0, "dims": {k: (v, v, "") for k, v in WANT_WEIGHTS.items()}}]
    agg = aggregate(rows, {}, "probe", "strict")
    if agg["avg"] != 75.0:
        errs.append(f"aggregate 不是各例无权平均：avg={agg['avg']}，应 75.0")

    # ---------------------------------------------- ③ 每 split 的承载面（静态复算，不跑引擎）
    store = json.loads(STORE.read_text(encoding="utf-8"))
    by_id = {c["id"]: c for c in store["cases"]}
    splits = store.get("splits") or {}
    for sp, want in (("tune", WANT_TUNE), ("holdout", WANT_HOLD)):
        ids = splits.get(sp) or []
        got = {}
        for dim, keys in KEYMAP.items():
            got[dim] = sum(
                1 for cid in ids
                if any((by_id[cid].get("expected") or {}).get(k) not in (None, [], {}, "")
                       for k in keys)
            )
        if got != want:
            errs.append(f"{sp} 承载面变了：{got} ≠ {want}")

    # ---------------------------------------------- ④ 唯一非满分例（只跑 cong_ge 那 18 例）
    cong_ids = [cid for cid in (splits.get("holdout") or [])
                if (by_id[cid].get("expected") or {}).get("cong_ge") not in (None, [], {}, "")]
    if len(cong_ids) != 18:
        errs.append(f"holdout 带 cong_ge 的例数 {len(cong_ids)} ≠ 18")
    out = E.run_ids(cong_ids, gender_default="男")
    eng = {c["id"]: c for c in out["cases"]}
    bad, best = [], None
    for cid in cong_ids:
        e = eng.get(cid) or {}
        if e.get("error"):
            errs.append(f"{cid} 起盘失败：{e['error'][:60]}")
            continue
        dims = E.score_case(e, by_id[cid].get("expected") or {}, "strict")
        p, app = pct(dims)
        if p < 99.999:
            bad.append((cid, round(p, 2), app))
    if [b[0] for b in bad] != ["ZC014"]:
        errs.append(f"holdout 非满分例集合变了：{bad} ≠ [ZC014]")
    elif abs(bad[0][1] - 98.08) > 0.01 or bad[0][2] != 52:
        errs.append(f"ZC014 读数变了：{bad}")

    # ---------------------------------------------- ⑤ 变异两条
    # ① 权重数值不影响例内百分比：把神煞权重改成 1 分，只考神煞的例仍是 100%
    real = E.WEIGHTS["shensha"]
    try:
        E.WEIGHTS["shensha"] = 1
        p1, a1 = pct({"shensha": (1, 1, "")})
        if p1 != 100.0 or a1 != 1:
            errs.append(f"变异①未被识别：权重改 1 后 pct={p1}/{a1}，仍应 100.0/1")
    finally:
        E.WEIGHTS["shensha"] = real
    # ② 把 ZC014 的 from_type 期望改「真从」（书判假从→改成真从），该例应转满分 —— 证明这条锁在真数据上
    e14 = eng.get("ZC014") or {}
    exp14 = dict(by_id["ZC014"].get("expected") or {})
    if "from_type" not in exp14:
        errs.append("变异②：ZC014 的 expected 里没有 from_type，锁不住真假判项")
    elif e14.get("error"):
        errs.append(f"变异②：ZC014 起盘失败 {e14['error'][:60]}")
    else:
        tuned = dict(exp14, **{"from_type": "真从"})
        dims2 = E.score_case(e14, tuned, "strict")
        p2, _ = pct(dims2)
        if p2 < 99.999:
            errs.append(f"变异②未被识别：把 ZC014 期望改成真从后仍 {p2:.2f}%，应满分")

    if errs:
        print("× WEIGHTS 承载面审计：")
        for e in errs:
            print(f"   - {e}")
        return 1

    print("√ WEIGHTS 是例内权重（pct=earned/applicable，avg 为各例无权平均）："
          "只考神煞 8 分全对＝100%，与八维齐全全对等价、且与权重数值无关；"
          "承载面 tune 1/1/1/60/0/1/0/0（四维各一例、调候 60、格局神煞行运 0）"
          " vs holdout 213/213/213/51/36/18/5/0；"
          "holdout 唯一非满分例 ZC014 98.08%（cong_ge 3/4 真假判真），279 例均 99.9931 → 显示 100.0")
    return 0


if __name__ == "__main__":
    sys.exit(main())
