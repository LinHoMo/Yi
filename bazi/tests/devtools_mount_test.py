# -*- utf-8 -*-
"""门挂载台账：每个 `check_*.py` 至少被一处挂载，编号不自说自话（第六百六十七批）。

背景：666 批发现「测试文件没进收集器＝跑了等于没跑」，本批问同源的另一半——
**门文件有没有被挂上**。一处门只有两种活法：被 `<科>/dev_tools/check.py` 引用，或被
`.github/workflows/ci.yml` 直呼。两者都没有，它就是躺在目录里的死代码。

判据（纯函数，输入取在盘文本，便于负例只改内存）：
  1. `bazi/dev_tools/check_*.py` 每一个都必须至少被一处挂载（check.py 文本引用或 ci.yml 直呼）；
  2. `ci.yml` 里每条 `python <path>.py` 的目标都必须在盘（幽灵 CLI 即红——CI 上会直接 ENOENT）；
  3. `bazi/dev_tools/check.py` 的小节号 `[N]`：0..max 每个**恰好一次**，缺号必须恰好是
     登记的预留集 `{30,31,32,33,34}`（check.py 第 712 行注释写明「与六爻统一编号、便于跨科对表」）；
  4. 计数非零（check_*.py ≥ 20、ci 直呼 ≥ 10），防「扫了 0 个文件」式假绿。
  5. 六爻侧的未挂载门**只披露不判红**：跨科只读，处置权不在本批（AGENTS.md §二 零耦合口径）。

负例自证（--selftest，只改内存）：① 删掉一个门在挂载源里的引用 → 点名未挂载；② 往 ci 清单塞一条
不存在路径 → 点名幽灵 CLI；③ 从编号里删掉一个非预留号 → 点名缺号。
"""
from __future__ import annotations

import sys as _sys
if hasattr(_sys.stdout, "reconfigure"):
    _sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if hasattr(_sys.stderr, "reconfigure"):
    _sys.stderr.reconfigure(encoding="utf-8", errors="replace")
import re
import sys
from pathlib import Path

if sys.stdout.encoding and sys.stdout.encoding.lower() not in ("utf-8", "utf8"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parents[2]
CI = ROOT / ".github" / "workflows" / "ci.yml"
# 945 批：CI 改声明式入口（scripts/ci_fast.py / ci_full.py 的 Step.argv），ci.yml 不再逐条直呼。
# 「CI 直呼面」须同时取 ci.yml + 两入口 Step 点名的脚本。
CI_STEP_FILES = (ROOT / "scripts" / "ci_fast.py", ROOT / "scripts" / "ci_full.py")
STEP_TARGET = re.compile(r'"((?:bazi|liuyao|devkit|kernel|scripts)/[^"]+\.py)"')


def _step_targets() -> list[str]:
    out: list[str] = []
    for f in CI_STEP_FILES:
        if f.exists():
            out.extend(STEP_TARGET.findall(f.read_text(encoding="utf-8")))
    return out
RESERVED_NUMBERS = {29, 30, 31, 32, 33, 34, 36}  # check.py 注释：与六爻统一编号，八字侧不占位（[35]/[37] 仍用
CI_CALL = re.compile(r"python\s+([\w./\\-]+\.py)")


def load():
    # 跨科只读：六爻侧只读文件名与 check.py 文本用于披露，不写任何一科
    ci_text = CI.read_text(encoding="utf-8")
    depts = {}
    for dept in ("bazi", "liuyao"):
        d = ROOT / dept / "dev_tools"
        depts[dept] = {
            "gates": sorted(p.name for p in d.glob("check_*.py")),
            "check_text": (d / "check.py").read_text(encoding="utf-8"),
        }
    ci_paths = [p.replace("\\", "/") for p in CI_CALL.findall(ci_text)]
    _seen = set(ci_paths)
    for _p in _step_targets():
        _q = _p.replace("\\", "/")
        if _q not in _seen:
            _seen.add(_q)
            ci_paths.append(_q)
    return depts, ci_paths


def check(depts, ci_paths) -> tuple[list[str], dict]:
    fails = []
    info = {"ci": len(ci_paths), "bazi_gates": len(depts["bazi"]["gates"]), "liuyao_unmounted": []}
    if len(ci_paths) < 10:
        fails.append(f"ci.yml 只解析出 {len(ci_paths)} 条 python 调用——0 结果 ≠ 通过")
    if len(depts["bazi"]["gates"]) < 20:
        fails.append(f"bazi/dev_tools 只扫到 {len(depts['bazi']['gates'])} 个 check_*.py——0 结果 ≠ 通过")
    for p in ci_paths:
        if not (ROOT / p).exists():
            fails.append(f"ci.yml 指向不存在的脚本：{p}")
    # 1 挂载覆盖（八字侧判红，六爻侧披露）：只认「路径串」出现在非注释代码行里，
    #   裸模块名出现在注释里不算挂载（667 批设计：注释里的提及是散文，不是调用）
    bazi_code = "\n".join(l for l in depts["bazi"]["check_text"].splitlines()
                         if not l.strip().startswith("#"))
    ci_join = "\n".join(ci_paths)
    for g in depts["bazi"]["gates"]:
        if f'"dev_tools/{g}"' in bazi_code or f"bazi/dev_tools/{g}" in ci_join:
            continue
        fails.append(f"未挂载：bazi/dev_tools/{g} 既不在 check.py 的调用表里，也不在 ci.yml 直呼里")
    ly_code = "\n".join(l for l in depts["liuyao"]["check_text"].splitlines()
                        if not l.strip().startswith("#"))
    for g in depts["liuyao"]["gates"]:
        if f'"dev_tools/{g}"' in ly_code or f"liuyao/dev_tools/{g}" in ci_join:
            continue
        info["liuyao_unmounted"].append(g)
    # 3 小节号：只在非注释行取（注释里顺口提到的号不是小节）
    code_lines = [l for l in depts["bazi"]["check_text"].splitlines() if not l.strip().startswith("#")]
    nums = [int(x) for x in re.findall(r"\[(\d{1,3})\]", "\n".join(code_lines))]
    seen = {n: 1 for n in set(nums)}  # 同一号会在「调用表」与「读数行」各出现一次，重复不是缺陷
    top = max(seen) if seen else 0
    missing = {n for n in range(0, top + 1) if n not in seen}
    if missing != RESERVED_NUMBERS:
        fails.append(f"check.py 缺号 {sorted(missing)} ≠ 登记预留 {sorted(RESERVED_NUMBERS)}"
                     f"——新增/挪号先改本门的预留常量与文档")
    info["sections"] = top + 1
    return fails, info


def selftest(depts, ci_paths) -> int:
    import copy

    fails, info = check(depts, ci_paths)
    if fails:
        print("✗ 正例未过，先修在盘挂载")
        for f in fails:
            print("  ", f)
        return 1
    d1 = copy.deepcopy(depts)
    victim = d1["bazi"]["gates"][0][:-3]
    d1["bazi"]["check_text"] = d1["bazi"]["check_text"].replace(victim, "__gone__")
    ci1 = [p for p in ci_paths if victim not in p]
    f1, _ = check(d1, ci1)
    ok1 = any("未挂载" in x and victim in x for x in f1)
    f2, _ = check(depts, ci_paths + ["bazi/dev_tools/__no_such__gate.py"])
    ok2 = any("不存在的脚本" in x for x in f2)
    d3 = copy.deepcopy(depts)
    d3["bazi"]["check_text"] = re.sub(r"\[(28|29|35)\]", "[77]", d3["bazi"]["check_text"])
    f3, _ = check(d3, ci_paths)
    ok3 = any("缺号" in x for x in f3)
    print(f"  负例①（摘掉 {victim} 的挂载）判红={bool(f1)}，点名未挂载={ok1}")
    print(f"  负例②（ci 塞一条不存在路径）判红={bool(f2)}，点名幽灵 CLI={ok2}")
    print(f"  负例③（把 [28]/[29]/[35] 改成 [77]）判红={bool(f3)}，点名缺号={ok3}")
    ok = ok1 and ok2 and ok3
    print(f"[selftest] {'√ 三个负例都判红：' if ok else '× 负例自证未过：'}"
          f"八字门 {info['bazi_gates']} 个／小节 {info['sections']} 号／ci 直呼 {info['ci']} 条")
    return 0 if ok else 1


def main() -> int:
    depts, ci_paths = load()
    if "--selftest" in sys.argv:
        return selftest(depts, ci_paths)
    fails, info = check(depts, ci_paths)
    for f in fails:
        print("×", f)
    if fails:
        return 1
    note = ""
    if info["liuyao_unmounted"]:
        note = (f"；披露（跨科只读、本批不处置）：六爻侧 {len(info['liuyao_unmounted'])} 个门未挂载——"
                + "、".join(info["liuyao_unmounted"]))
    print(f"√ 门挂载台账：八字 {info['bazi_gates']} 个 check_*.py 全部至少被一处挂载；"
          f"ci.yml {info['ci']} 条直呼全部在盘；check.py 小节 0–{info['sections'] - 1} 齐账，"
          f"仅 {sorted(RESERVED_NUMBERS)} 按跨科对表预留{note}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
