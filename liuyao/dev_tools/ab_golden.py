#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""金标准 A/B 探针：按 `dev_tools/golden.py` 同一口径导出 288 个合成盘逐行指纹，供开关前后比对。

用法（同一次改动跑两遍，第二遍带开关档）：

    python dev_tools/ab_golden.py --out %TEMP%\\g_on.json
    set YI_X=0 & python dev_tools/ab_golden.py --out %TEMP%\\g_off.json
    python dev_tools/ab_golden.py --diff %TEMP%\\g_off.json %TEMP%\\g_on.json

**为什么要有这个工具（第六四〇批教训）**：全库 A/B 探针（逐例 strict 分）只覆盖
`data/cases` 的案例集；金标准 288 例是「卦名×动爻×时辰×问法」的**合成扫盘**，两批盘
互不重叠。只看案例集时「297 例零变化」并不等于无副作用——第六四〇批的忌神旺相档就是
这样在主集零变化、金标准多例漂移、并让 reg_02 判红后才被发现的。
判据：改评分档位后，**先跑本工具与 `tests/regression_test.py`，再看分数**。
"""
import argparse
import io
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if sys.stdout.encoding and sys.stdout.encoding.lower() not in ("utf-8", "utf8"):
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass


def _rows() -> dict:
    sys.path.insert(0, ROOT)
    sys.path.insert(0, os.path.join(ROOT, "dev_tools"))
    cwd = os.getcwd()
    os.chdir(ROOT)
    try:
        import importlib
        golden = importlib.import_module("golden")
        rows = golden.fingerprint()
    finally:
        os.chdir(cwd)
    return {
        r["case"]: {k: v for k, v in r.items() if k != "case"}
        for r in rows
    }


def main() -> int:
    ap = argparse.ArgumentParser(description="金标准 288 例逐行指纹导出/比对")
    ap.add_argument("--out", help="导出路径（JSON）")
    ap.add_argument("--diff", nargs=2, metavar=("OFF", "ON"),
                    help="比对两个导出文件，报差异行与差异字段")
    ap.add_argument("--quiet", action="store_true", help="只输出行数")
    a = ap.parse_args()

    if a.diff:
        off = json.load(io.open(a.diff[0], encoding="utf-8"))
        on = json.load(io.open(a.diff[1], encoding="utf-8"))
        diff = []
        for k, va in off.items():
            vb = on.get(k)
            if vb == va:
                continue
            if isinstance(va, str) or isinstance(vb, str):
                # 兼容「整行存成 JSON 字符串」的导出档（早期手工探针格式）
                try:
                    va, vb = json.loads(va), json.loads(vb)
                except Exception:
                    diff.append((k, ["<whole-row>"]))
                    continue
            keys = sorted(x for x in va if va.get(x) != (vb or {}).get(x))
            diff.append((k, keys))
        print(f"共 {len(off)} 行；差异 {len(diff)} 行")
        for k, keys in diff:
            print(f"  {k} → {','.join(keys)}")
        return 0

    rows = _rows()
    if a.out:
        with io.open(a.out, "w", encoding="utf-8") as f:
            json.dump(rows, f, ensure_ascii=False)
    print(f"dumped {len(rows)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
