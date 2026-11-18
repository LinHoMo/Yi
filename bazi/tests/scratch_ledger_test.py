# -*- utf-8 -*-
"""`scratch/` 的读写台账：谁往这儿写、谁读、能不能删（第六百八十五批）。

`scratch/` 是 AGENTS §三 表里的一次性脚本收容所（`.gitignore` 第 10 行 `scratch/`，**无斜杠锚定**，
同时覆盖仓库根与两科内），整目录不入库。683／684 两批把 `data/cache` 与跨科读写钉成了断言，本批补
同一个"生成物目录"的邻居：`scratch/` 被**生产代码**（`scripts/`／`eval/`／`dev_tools/`／`core/`）当成
工作目录用——写冒烟夹具、写快照、读并集报告。这些不是"一次性脚本"，是常年跑的门内设施，所以需要台账：

  ① `.gitignore` 里必须有 `scratch/`（无斜杠锚定）——否则夹具快照会入库；
  ② 凡生产代码里构造 `scratch` 路径的模块，必须登记在本表的 `TOUCH`（附角色：写／读／规则），
     新器偷偷往 `scratch/` 落文件即判红；
  ③ 角色含"读"的模块，同文件必须有 `.exists(` 或 `is_file(` 兜底——`scratch/` 随时可删，
     读到不存在的文件不许抛栈（683 批在 `data/cache` 上抓的正是这一类）；
  ④ `scratch/` 下的脚本**不得被生产代码 import**（它们是手工跑的一次性件，不是模块）。

负例自证（`--selftest`，只改内存）：① 抹掉 `.gitignore` 的 `scratch/`；② 塞一个未登记却写 scratch 的假器；
③ 塞一个读了 scratch 却没有 `.exists` 的假器。
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

if sys.stdout.encoding and sys.stdout.encoding.lower() not in ("utf-8", "utf8"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parents[2]
DISC = ROOT / "bazi"
SCAN_DIRS = ("scripts", "scripts/bazi_factors", "eval", "dev_tools", "core/yishu_core")
PROD_PREFIX = "bazi/"

# 生产代码里构造 `scratch` 路径的模块 → 角色。新增写方必须在这儿登记并写清用途。
TOUCH = {
    "dev_tools/check.py": "写＋读：冒烟夹具 `scratch/chart.json`→`scratch/analyze.json`；读多盘并集 `scratch/corpus_reports.txt`（有 `.exists` 兜底）",
    "dev_tools/corpus_reports.py": "写：多盘并集报告 `scratch/corpus_reports.txt`（默认输出，可 `--out` 覆盖）",
    "dev_tools/corpus_wiring_report.py": "读：接线残差报告读并集 `scratch/corpus_reports.txt`（有 `.exists` 兜底）",
    "dev_tools/golden.py": "写：措辞快照 `scratch/golden_ming_before.json`（历史遗留名，内容为 analyze 文本快照）",
    "dev_tools/verdict_audit.py": "写＋读：逐盘裁决审计夹具 `scratch/verdict_audit_chart_*.json`／`*_analyze.json`（`mkdir(exist_ok=True)`）",
    "dev_tools/check_doc_refs.py": "规则词：`RUNTIME_DIRS`／`SKIP_ROOTS` 把 `scratch/` 当运行期目录豁免，不读写",
    "dev_tools/check_house_conventions.py": "规则词：C 判据「tracked 里出现 `<科>/scratch/` 即红」，不读写",
    "dev_tools/book_coverage.py": "规则词：`SKIP_PARTS` 跳过早被忽略的 `scratch/`，不读写",
}
READ_ROLES = {"写＋读", "读"}
SCRATCH_LIT = re.compile(r'"scratch"')


def scratch_stems() -> list[str]:
    d = DISC / "scratch"
    if not d.exists():
        return []
    return sorted(p.stem for p in d.glob("*.py"))


def modules() -> dict[str, str]:
    out = {}
    for d in SCAN_DIRS:
        for p in (DISC / d).glob("*.py"):
            t = p.read_text(encoding="utf-8")
            if SCRATCH_LIT.search(t):
                out[f"{PROD_PREFIX}{p.relative_to(DISC).as_posix()}"] = t
    return out


def check(gitignore: str, mods: dict[str, str], touch: dict[str, str]) -> tuple[list[str], dict]:
    fails: list[str] = []
    info = {"mods": len(mods), "readers": 0, "imports": 0, "stems": 0}
    if not re.search(r"^scratch/\s*$", gitignore, re.M):
        fails.append("`.gitignore` 里没有无锚定的 `scratch/`——一次性脚本与夹具快照会入库")
    if len(mods) < 3:
        fails.append(f"只扫到 {len(mods)} 个构造 scratch 路径的生产模块——扫描失效（0 结果 ≠ 通过）")
    stems = scratch_stems()
    info["stems"] = len(stems)
    for rel, src in sorted(mods.items()):
        short = rel[len(PROD_PREFIX):]
        if short not in touch:
            fails.append(f"`{rel}` 构造了 `scratch/` 路径却没登记在 `TOUCH`——写方须先登记用途")
            continue
        role = touch[short].split("：")[0]
        if role in READ_ROLES:
            info["readers"] += 1
            guarded = ".exists(" in src or "is_file(" in src
            makes_it = "mkdir(" in src or "write_text(" in src
            if not (guarded or makes_it):
                fails.append(f"`{rel}` 读 `scratch/` 既无 `.exists(`／`is_file(` 兜底，也无现场生成——目录随时可删")
    for rel, src in sorted(mods.items()):
        for stem in stems:
            if re.search(rf"^\s*(?:from|import)\s+{re.escape(stem)}\s*(?:$|import|\()", src, re.M):
                info["imports"] += 1
                fails.append(f"`{rel}` import 了 `scratch/{stem}.py`——一次性件不进生产依赖（应改登记进 dev_tools）")
    return fails, info


def selftest(gitignore, mods, touch) -> int:
    fails, info = check(gitignore, mods, touch)
    if fails:
        print("✗ 正例未过：")
        for f in fails:
            print("  ", f)
        return 1
    print(f"  正例：{info['mods']} 个生产模块构造 scratch 路径，其中读方 {info['readers']} 个均带兜底；scratch 脚本 {info['stems']} 个、被 import {info['imports']} 次")
    g1 = re.sub(r"^scratch/\s*$", "", gitignore, flags=re.M)
    f1, _ = check(g1, mods, touch)
    ok1 = any("无锚定的 `scratch/`" in x for x in f1)
    fake = dict(mods)
    fake["bazi/dev_tools/" + "假写方.py"] = 'P = ROOT / "scratch" / "x.json"\nP.write_text("1")\n'
    f2, _ = check(gitignore, fake, touch)
    ok2 = any("没登记在 `TOUCH`" in x for x in f2)
    fake2 = dict(mods)
    fake2["bazi/dev_tools/" + "假读方.py"] = ('P = ROOT / "scratch" / "y.json"\n'
                                           'print(P.read_text(encoding="utf-8"))\n')
    t2 = dict(touch)
    t2["dev_tools/" + "假读方.py"] = "读：只读夹具"
    f3, _ = check(gitignore, fake2, t2)
    ok3 = any("既无 `.exists(`" in x for x in f3)
    print(f"  负例①（抹掉 `.gitignore` 的 `scratch/`）判红={bool(f1)}，点名未忽略={ok1}")
    print(f"  负例②（未登记却写 scratch）判红={bool(f2)}，点名未登记={ok2}")
    print(f"  负例③（读 scratch 无兜底）判红={bool(f3)}，点名缺守卫={ok3}")
    ok = ok1 and ok2 and ok3
    print(f"[selftest] {'√ 三个负例都判红' if ok else '× 负例自证未过'}")
    return 0 if ok else 1


def main() -> int:
    gi = (ROOT / ".gitignore").read_text(encoding="utf-8")
    mods = modules()
    if "--selftest" in sys.argv:
        return selftest(gi, mods, TOUCH)
    fails, info = check(gi, mods, TOUCH)
    for f in fails:
        print("×", f)
    if fails:
        return 1
    print(f"√ scratch 台账：目录被无锚定 `scratch/` 忽略；{info['mods']} 个生产模块构造其路径且全部登记；"
          f"读方 {info['readers']} 个均带 `.exists`／`is_file` 兜底或现场生成；"
          f"scratch 脚本 {info['stems']} 个零入边")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
