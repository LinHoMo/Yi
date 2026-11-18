# -*- utf-8 -*-
"""有适用例的维度，不许"只在旁边看"（第七百三十三批）。

`[7]` 判维度的写法是 `for dim in sorted(set(want) | seen)`：`want` 是 `DIM_HITS[split]`，
`seen` 是缓存里 `applicable` 非零的维度。于是出现一个静默区：**`seen` 里有、`want` 里没有**的
维度只打印「本次未设下限；扩样后请把实测命中数登记进 DIM_HITS」——它回落多少都不判红。

733 实测（`data/cache/eval_tune.json`）：

| split | 维度 | 满分/适用 | 734 前有没有下限 |
|---|---|---|---|
| tune | `tiaohou` | 60/60 | 有 |
| tune | `ten_gods`／`hidden_stems`／`cong_ge` | 1/1 | 有 |
| tune | **`pillars`** | **1/1** | **没有**（← 本批补上） |
| tune | `pattern`／`shensha`／`dayun` | 0/0 | 不适用，不设 |
| holdout | 7 维 | — | 都有 |

处置：给 `DIM_HITS["tune"]` 补 `"pillars": 1`（等于实测值，§四.2 只准前进）。
另外 `dayun` 是 `evaluate.py` 权重表里没有的第 8 个维度名，两科都 0/0——本门只记它存在，不设下限。

判据：
1. `DIM_HITS` 的键必须是 `evaluate.py` 权重表里出现过的维度名（不许凭空设下限、也不许把
   `dayun` 这种未入权重的名字混进来）；
2. 缓存可用时，**每个 split 里 `applicable > 0` 的维度都必须在 `DIM_HITS` 有下限**——这条正是
   733 抓到的缺口，补完后应无遗漏；
3. `FULL_CASES` 的值不得大于同 split 的 `BASELINE_N`（满分例数不可能多于案例数）；
4. 缓存不可用（干净克隆）时降级为只跑第 1、3 条，并在输出里写明"缓存不在盘，第 2 条未跑"。

负例自证（`--selftest`，只改内存）：① 删掉 tune 的 `pillars` 下限；② `DIM_HITS` 出现野名；
③ `FULL_CASES` 超过 `BASELINE_N`；④ 缓存被换成 `applicable=0` 的维度却仍有下限（幽灵下限）。

注意：`dayun` **不是**野名——它在 `evaluate.py` 的 `WEIGHTS` 里（权重 12，行 89），两科只是暂无适用例。
第一版负例②拿 `dayun` 当野名，判不红正是判据在说真话。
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
CHECK = ROOT / "bazi" / "dev_tools" / "check.py"
EVAL = ROOT / "bazi" / "eval" / "evaluate.py"
CACHE = ROOT / "bazi" / "data" / "cache"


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


def read_cache() -> dict[str, dict] | None:
    out = {}
    for split in ("tune", "holdout"):
        p = CACHE / f"eval_{split}.json"
        if not p.is_file():
            return None
        d = json.loads(io.open(p, encoding="utf-8").read())
        out[split] = (d.get("results") or {}).get("dims") or {}
    return out


def main() -> int:
    ck = io.open(CHECK, encoding="utf-8", errors="replace").read()
    ev = io.open(EVAL, encoding="utf-8", errors="replace").read()
    cache = read_cache()

    if "--selftest" in sys.argv:
        base = judge(ck, ev, cache)
        if base:
            print("✗ 正例未过：")
            for f in base:
                print("  ", f)
            return 1
        print(f"  正例：DIM_HITS={literals(ck, 'DIM_HITS = {')}｜FULL_CASES={literals(ck, 'FULL_CASES = {')}"
              f"｜缓存{'在' if cache else '不在'}")
        v1 = ck.replace(', "pillars": 1},', "},", 1)
        v2 = ck.replace('"cong_ge": 1, "pillars": 1}', '"cong_ge": 1, "pillars": 1, "zz_dim": 9}', 1)
        v3 = ck.replace('FULL_CASES = {\n    "tune": 61,', 'FULL_CASES = {\n    "tune": 99,', 1)
        fake = {"tune": {"zz_dim": {"applicable": 1, "full": 0}},
                "holdout": {"pillars": {"applicable": 0, "full": 0}}}
        f1, f2, f3, f4 = judge(v1, ev, cache), judge(v2, ev, cache), judge(v3, ev, cache), judge(ck, ev, fake)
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

    fails = judge(ck, ev, cache)
    for f in fails:
        print("×", f)
    if fails:
        return 1
    note = "" if cache else "（缓存不在盘，第 2 条未跑：干净克隆态只核维度名与满分例数）"
    print(f"√ 维度下限无静默区：有适用例的维度都有下限，下限都是权重表里的真名，"
          f"满分例数不超过案例数{note}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
