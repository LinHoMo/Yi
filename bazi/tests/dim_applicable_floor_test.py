# -*- utf-8 -*-
"""维度的"尺子长度"也只准增（第七百三十七批）。

`[7]` 判维度用的是**绝对命中数** `DIM_HITS`（`full >= need`）。`applicable` 只被打印，从不比较。
两个后果：

- **尺子变短**：某维适用例数从 60 掉到 30，命中数照样够下限，但结论的底薄了一半；
- **尺子变长**：适用例数变多时 `rate` 被稀释（`cong_ge` 17/18 这种非满分维尤其明显），
  而 `full` 不动 → 门照绿。

737 处置：新增 `DIM_APPLICABLE`，逐维登记"这只尺子量了多少例"，在 `[7]` 里双向核——
变小即红（尺子变短），变大也红（要同批改登记并写 CHANGELOG）。734 的快照同步收进这一组。

本门核四件事：

1. `check.py` 有 `DIM_APPLICABLE`，且**键覆盖** `DIM_HITS` 的每个 split／每个维度
   （有下限却没登记尺子长度＝那条下限无底）；
2. 每维登记值 **≤** `BASELINE_N`（尺子不可能比案例集还长）；
3. `[7]` 里同时有"缩水"与"扩样"两个分支，文案分别点明"尺子变短"与"稀释"；
4. `[7]` 核对本次报告的适用例数。此处只用合成反例验证差异能被发现，不读手动报告。

负例自证（`--selftest`）：① 抽掉缩水分支；② `DIM_APPLICABLE` 少登记一个 holdout 维度；
③ 登记值超过 `BASELINE_N`；④ 实测与登记差 1（喂假缓存）。
"""
from __future__ import annotations

import ast
import io
import sys
from pathlib import Path

if sys.stdout.encoding and sys.stdout.encoding.lower() not in ("utf-8", "utf8"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parents[2]
CHECK = ROOT / "bazi" / "dev_tools" / "check.py"


def tables(src: str) -> dict:
    out = {}
    for node in ast.parse(src).body:
        if isinstance(node, ast.Assign) and len(node.targets) == 1:
            t = node.targets[0]
            if isinstance(t, ast.Name):
                try:
                    out[t.id] = ast.literal_eval(node.value)
                except (ValueError, SyntaxError):
                    pass
    return out


def judge(src: str, measured: dict | None) -> list[str]:
    fails = []
    tb = tables(src)
    hits, app, base_n = tb.get("DIM_HITS"), tb.get("DIM_APPLICABLE"), tb.get("BASELINE_N")
    if not app:
        fails.append("`check.py` 没有 `DIM_APPLICABLE`——尺子长度没登记")
        return fails
    if not hits or not base_n:
        fails.append("`DIM_HITS`／`BASELINE_N` 取不到")
        return fails
    for split, want in hits.items():
        for dim in want:
            if dim not in (app.get(split) or {}):
                fails.append(f"`DIM_APPLICABLE.{split}` 没登记 `{dim}`——该维有下限却没有登记尺子长度")
        for dim, v in (app.get(split) or {}).items():
            if dim not in want:
                fails.append(f"`DIM_APPLICABLE.{split}.{dim}` 有尺子长度、`DIM_HITS` 却没下限")
            if v > base_n.get(split, 0):
                fails.append(f"`DIM_APPLICABLE.{split}.{dim}`={v} 超过 `BASELINE_N` {base_n.get(split)}")
    seg = src[src.find("reg_app"): src.find("reg_app") + 900] if "reg_app" in src else ""
    if "reg_app" not in src:
        fails.append("`[7]` 没取登记的尺子长度（`reg_app`）——适用例数只在打印")
    if "applicable < reg_app" not in src or "applicable != reg_app" not in src:
        fails.append("`[7]` 没有比较分支（`applicable != reg_app` / `<`）——适用例数只在打印")
    if "尺子变短" not in seg:
        fails.append("`[7]` 没有缩水分支——尺子变短不判红")
    if "稀释" not in seg:
        fails.append("`[7]` 没有扩样分支——尺子变长不判红，`rate` 被稀释没人管")
    if measured:
        for split, dims in measured.items():
            for dim, v in dims.items():
                reg = (app.get(split) or {}).get(dim)
                if reg is not None and v != reg:
                    fails.append(f"实测 `{split}/{dim}` 适用 {v} ≠ 登记 {reg}")
    return fails


def main() -> int:
    src = io.open(CHECK, encoding="utf-8", errors="replace").read()
    fails = judge(src, None)

    if "--selftest" in sys.argv:
        if fails:
            print("✗ 正例未过：")
            for f in fails:
                print("  ", f)
            return 1
        print("  正例：逐维登记齐全，实测对拍由 [7] 核对当次报告")
        v1 = src.replace("                    if applicable < reg_app:", "                    if False:", 1)
        v1 = v1.replace("                if reg_app is not None and applicable != reg_app:", "                if False:", 1)
        tb = tables(src)
        v2s = dict(tb["DIM_APPLICABLE"])
        v2s["holdout"] = {k: v for k, v in v2s["holdout"].items() if k != "shensha"}
        v3s = dict(tb["DIM_APPLICABLE"])
        v3s["tune"] = dict(v3s["tune"], tiaohou=99)
        v4 = {"tune": {"tiaohou": 59}, "holdout": {"pillars": 212}}
        f1 = judge(v1, None)
        f2 = judge_patched(src, v2s)
        f3 = judge_patched(src, v3s)
        f4 = judge(src, v4)
        ok1 = any("没有比较分支" in x for x in f1)
        ok2 = any("没登记 `shensha`" in x for x in f2)
        ok3 = any("超过 `BASELINE_N`" in x for x in f3)
        ok4 = any("适用 59 ≠ 登记 60" in x for x in f4)
        for label, v in (("①（去掉缩水分支）", ok1), ("②（少登记一维）", ok2),
                          ("③（尺子比案例集长）", ok3), ("④（实测差 1）", ok4)):
            print(f"  负例{label}判红={v}")
        ok = all((ok1, ok2, ok3, ok4))
        print(f"[selftest] {'√ 四个负例都判红' if ok else '× 负例自证未过'}")
        return 0 if ok else 1

    for f in fails:
        print("×", f)
    if fails:
        return 1
    print("√ DIM_APPLICABLE 逐维覆盖 DIM_HITS，缩水与扩样双向判红由 [7] 核对当次报告")
    return 0


def judge_patched(src: str, app_table: dict) -> list[str]:
    """把内存里的 `DIM_APPLICABLE` 换成给定表，再跑同一套判据（不改盘上文件）。"""
    tb = tables(src)
    hits, base_n = tb["DIM_HITS"], tb["BASELINE_N"]
    fails = []
    for split, want in hits.items():
        for dim in want:
            if dim not in (app_table.get(split) or {}):
                fails.append(f"`DIM_APPLICABLE.{split}` 没登记 `{dim}`——该维有下限却没有登记尺子长度")
        for dim, v in (app_table.get(split) or {}).items():
            if dim not in want:
                fails.append(f"`DIM_APPLICABLE.{split}.{dim}` 有尺子长度、`DIM_HITS` 却没下限")
            if v > base_n.get(split, 0):
                fails.append(f"`DIM_APPLICABLE.{split}.{dim}`={v} 超过 `BASELINE_N` {base_n.get(split)}")
    return fails


if __name__ == "__main__":
    raise SystemExit(main())
