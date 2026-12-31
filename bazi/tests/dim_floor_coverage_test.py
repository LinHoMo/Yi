# -*- utf-8 -*-
"""有适用例的维度，不许"只在旁边看"（第七百三十三批）。

旧版 `[7]` 对有适用例却未登记的维度只打印提示。现由 `[7]` 当场核对本次评测报告。

733 实测（`data/cache/eval_tune.json`）：

| split | 维度 | 满分/适用 | 734 前有没有下限 |
|---|---|---|---|
| tune | `tiaohou` | 60/60 | 有 |
| tune | `ten_gods`／`hidden_stems`／`cong_ge` | 1/1 | 有 |
| tune | **`pillars`** | **1/1** | **没有**（← 本批补上） |
| tune | `pattern`／`shensha`／`dayun` | 0/0 | 不适用，不设 |
| holdout | 7 维 | — | 都有 |

处置：给 `DIM_HITS["tune"]` 补 `"pillars": 1`（等于实测值，§四.2 只准前进）。
`dayun` 属于八字 `evaluate.py` 的 `WEIGHTS`。没有适用例时不设下限。

判据：
1. `DIM_HITS` 的键必须是 `evaluate.py` 权重表里出现过的维度名；
2. 每个 split 里 `applicable > 0` 的维度都必须在 `DIM_HITS` 有下限；
3. `FULL_CASES` 的值不得大于同 split 的 `BASELINE_N`（满分例数不可能多于案例数）；
4. 直接向 `[7]` 注入合成报告验证正反例，不依赖手动评测明细是否存在。

负例自证使用内存及临时目录，覆盖缺登记、野名、满分例数超过分母、零适用维度仍有下限，
以及均分和逐例分不在有效范围等情况。
"""
from __future__ import annotations

from contextlib import redirect_stdout
import importlib.util
import io
import json
import re
import sys
from tempfile import TemporaryDirectory
from pathlib import Path

if sys.stdout.encoding and sys.stdout.encoding.lower() not in ("utf-8", "utf8"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parents[2]
CHECK = ROOT / "bazi" / "dev_tools" / "check.py"
EVAL = ROOT / "bazi" / "eval" / "evaluate.py"


def literals(src: str, head: str) -> dict:
    i = src.find(head)
    j = src.find("\n}", i)
    body = src[i: j]
    out = {}
    for m in re.finditer(r'"([a-z_]+)":\s*(\d+|{.*?})\s*(?:,|\n)', body, re.S):
        key, val = m.group(1), m.group(2)
        if val.startswith("{"):
            inner = {}
            for m2 in re.finditer(r'"([a-z_]+)":\s*(\d+)', val):
                inner[m2.group(1)] = int(m2.group(2))
            out[key] = inner
        else:
            out[key] = int(val)
    return out


def weights_of(src: str) -> set[str]:
    i = src.find("WEIGHTS")
    block = src[i: src.find("\n}", i)]
    return set(re.findall(r'"([a-z_]+)":\s*\d+', block))


def judge(ck: str, eval_src: str, dims_by_split: dict[str, dict] | None) -> list[str]:
    fails = []
    dim_hits = literals(ck, "DIM_HITS = {")
    full_cases = literals(ck, "FULL_CASES = {")
    base_n = {k: int(v) for k, v in re.findall(r'"(tune|holdout)":\s*(\d+)',
                                               ck[ck.find("BASELINE_N = {"): ck.find("}", ck.find("BASELINE_N = {"))])}
    univ = weights_of(eval_src)
    if not univ:
        fails.append("取不到 `evaluate.py` 的权重维度表——无从判断维度名是否合法")
    for split, dims in (dim_hits or {}).items():
        for dim in dims:
            if dim not in univ:
                fails.append(f"`DIM_HITS[\"{split}\"]` 里的 `{dim}` 不是权重表里的维度名（野名下限）")
    for split, need in (full_cases or {}).items():
        if split in base_n and need > base_n[split]:
            fails.append(f"`FULL_CASES[\"{split}\"]`={need} 大于 `BASELINE_N`={base_n[split]}"
                         f"——满分例数不可能多于案例数")
    if dims_by_split:
        for split, dims in dims_by_split.items():
            want = dim_hits.get(split) or {}
            for dim, cell in sorted(dims.items()):
                if int(cell.get("applicable") or 0) > 0 and dim not in want:
                    fails.append(f"{split}/{dim} 有适用例（{cell.get('applicable')}）却没有下限"
                                 f"——回落多少都不判红")
                if dim in want and int(cell.get("applicable") or 0) == 0:
                    fails.append(f"{split}/{dim} 下限在，但适用例为 0——幽灵下限")
    return fails


def exercise_gate() -> list[str]:
    """在隔离模块里调用实际 [7]，避免共享报告掩盖新维度或兜底缺失。"""
    spec = importlib.util.spec_from_file_location("fixture_check", CHECK)
    gate = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(gate)
    splits = ("tune", "holdout")
    gate.BASELINE_N = gate.FULL_CASES = dict.fromkeys(splits, 3)
    gate.DIM_HITS = {s: {"x": 1} for s in splits}
    gate.DIM_APPLICABLE = {s: {"x": 2} for s in splits}
    good = {"x": {"full": 1, "applicable": 2}, "na": {"full": 0, "applicable": 0}}
    fails = []
    with TemporaryDirectory() as td, redirect_stdout(io.StringIO()):
        gate.DISC = Path(td)
        gate.CASES_FILE = gate.DISC / "fixture.json"
        gate.CASES_FILE.write_text(json.dumps({"splits": {s: [1, 2, 3] for s in splits}}), encoding="utf-8")
        def probe(expected, *, dims=good, nrows=3, avg=100, pct=100, floor=100):
            gate.eval_metrics = lambda *a, **kw: dict(n=3, avg=avg, dims=dims, rows=[{"pct": pct}] * nrows)
            errors = []
            gate._alignment_floor(dict.fromkeys(splits, floor), errors, {})
            if expected is None:
                fails.extend(errors)
            elif len(errors) != len(splits) or not all(expected in error for error in errors):
                fails.append(f"[7] 合成负例未按预期拒收 {expected}，实际 {errors}")

        for dims, nrows, expected in (
            (good, 3, None), (dict(good, extra={"full": 1, "applicable": 1}), 3, "DIM_HITS"),
            ({"na": good["na"]}, 3, "缺少维度"), (None, 3, "缺少维度"),
            ({"x": {"full": 1, "applicable": 1}}, 3, "尺子变短"),
            ({"x": {"full": 1, "applicable": 3}}, 3, "稀释"),
            (good, 0, "缺少逐例明细"),
        ):
            probe(expected, dims=dims, nrows=nrows)
        for invalid in (120, -1, float("inf"), float("-inf"), float("nan"), True, "100", None):
            probe("均分 avg", avg=invalid)
            probe("逐例 pct", pct=invalid)
        gate.FULL_CASES = dict.fromkeys(splits, 0)
        probe(None, avg=0, pct=0, floor=0)
        gate.DIM_HITS = {s: {"x": 0} for s in splits}
        gate.DIM_APPLICABLE = {s: {"x": 0} for s in splits}
        probe("幽灵下限", dims={"x": {"full": 0, "applicable": 0}})
    return fails


def main() -> int:
    ck = io.open(CHECK, encoding="utf-8", errors="replace").read()
    ev = io.open(EVAL, encoding="utf-8", errors="replace").read()
    fails = judge(ck, ev, None) + exercise_gate()

    if "--selftest" in sys.argv:
        if fails:
            print("✗ 正例未过：")
            for f in fails:
                print("  ", f)
            return 1
        print(f"  正例：DIM_HITS={literals(ck, 'DIM_HITS = {')}｜FULL_CASES={literals(ck, 'FULL_CASES = {')}"
              "｜已核 [7] 合成报告")
        v1 = ck.replace(', "pillars": 1},', "},", 1)
        v2 = ck.replace('"cong_ge": 1, "pillars": 1}', '"cong_ge": 1, "pillars": 1, "zz_dim": 9}', 1)
        v3 = ck.replace('FULL_CASES = {\n    "tune": 61,', 'FULL_CASES = {\n    "tune": 99,', 1)
        fake = {"tune": {"zz_dim": {"applicable": 1, "full": 0}},
                "holdout": {"pillars": {"applicable": 0, "full": 0}}}
        sample = {"tune": {"pillars": {"applicable": 1}}}
        f1, f2, f3, f4 = judge(v1, ev, sample), judge(v2, ev, None), judge(v3, ev, None), judge(ck, ev, fake)
        ok1 = any("pillars" in x and "没有下限" in x for x in f1)
        ok2 = any("野名" in x for x in f2)
        ok3 = any("大于 `BASELINE_N`" in x for x in f3)
        ok4 = any("幽灵下限" in x for x in f4)
        for label, v in (("①（删 tune pillars）", ok1), ("②（野名下限）", ok2),
                          ("③（满分例数超 n）", ok3), ("④（幽灵下限）", ok4)):
            print(f"  负例{label}判红={v}")
        ok = all((ok1, ok2, ok3, ok4))
        print(f"[selftest] {'√ 四个负例都判红' if ok else '× 负例自证未过'}")
        return 0 if ok else 1

    for f in fails:
        print("×", f)
    if fails:
        return 1
    print("√ 维度登记与 [7] 合成报告正反例通过，实际适用例数由 [7] 核对当次报告")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
