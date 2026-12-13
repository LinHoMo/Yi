# -*- utf-8 -*-
"""scripts/ 模块的入边台账：每个模块都得有人「真的用」（第六百七十二批）。

`bazi/scripts/` 是扁平模块层（chart → analyze → narrate → render 四段＋factors 包＋两个辅助）。改名前后的
残件、拆包后的 re-export 壳、只剩测试在扫的模块，都会让「这个文件还在不在流水线里」变得只能靠记忆回答。
本批按**入边**记账，判据区分三种「用」：

  - **import 入边**：`import <名>`／`from <名> import …`／`from scripts.<名> import …`（AST 取）；
  - **路径串入边**：生产文件里出现 `scripts/<名>.py`（在册入口、调用方直呼 CLI）；
  - `scratch/` 的一次性探针**一律不计**（否则探针会把「没人用」永远遮住，同 671 的口径）。

判五条：
  1. 每个模块（`__init__` 除外）**至少有一条 import 入边**（生产或测试）；
  2. 例外只有登记过的 re-export 壳 `NO_IMPORT_SHELLS`（当前 `{pattern}`：拆包壳，`import pattern` 的客户端
     已为 0，只剩测试把它当文件名扫——留或删属拍板事项）；
  3. 例外集合**必须恰等于**登记值（多出一个即红：又有模块悄悄变成无客户端壳）；
  4. 每个模块的**生产侧覆盖**（import 或路径串）不得为空——否则它只活在测试里，须先登记再降级；
     登记过的 `SIBLING_HELPERS` 除外：这类辅助库的生产消费方是同层 `scripts/` 兄弟模块，
     本门扫描跳过 `scripts/` 自身，门外不可见（不是测试专用壳）；
  5. 计数非零（模块 ≥ 5、生产 import 边 ≥ 20 条）。

负例自证（--selftest，只改内存）：① 清空壳登记 → 点名零 import；② 塞不存在的模块名 → 点名不在盘；
③ 抹掉 `render` 的生产路径串 → 点名「只在测试里活」。
"""
from __future__ import annotations

import ast
import sys
from pathlib import Path

if sys.stdout.encoding and sys.stdout.encoding.lower() not in ("utf-8", "utf8"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parents[2]
DISC = ROOT / "bazi"
SCRIPTS = DISC / "scripts"
# 零 import 壳：拆包 re-export 壳（pattern，客户端已为 0）。
# 全局审计批次：lineage 原按壳登记（门外看不到 scripts/ 内的消费边）；本批新增
# tests/lineage_coverage_test.py 直接 import lineage，它已有测试入边，不再是零 import 壳，
# 改按 SIBLING_HELPERS 登记（生产消费方是同层 scripts/analyze.py，本门扫描跳过 scripts/ 自身）。
NO_IMPORT_SHELLS = {"pattern"}
# 789 批：scripts 内兄弟模块共用的辅助库。生产消费方是同层 scripts 模块（chart／analyze import 它），
# 本门扫描跳过 scripts/ 自身，门外看不到这条生产边；它有测试入边，不是零 import 壳。
SIBLING_HELPERS = {"input_normalize", "time_tz", "lineage"}
PACKAGE_MARKERS = {"__init__"}


def collect():
    mods = sorted(p.stem for p in SCRIPTS.glob("*.py"))
    data = {m: {"prod_imp": set(), "test_imp": set(), "prod_ref": set(), "test_ref": set()} for m in mods}

    def side(rel: str):
        if rel.startswith("scratch/"):
            return None
        return "test" if rel.startswith("tests/") else "prod"

    def hit(modname: str | None):
        if not modname:
            return None
        parts = modname.split(".")
        if parts[0] == "scripts" and len(parts) > 1 and parts[1] in data:
            return parts[1]
        return modname if parts[0] in data else None

    for p in sorted(DISC.rglob("*.py")):
        rel = str(p.relative_to(DISC)).replace("\\", "/")
        if "__pycache__" in rel or rel.startswith("scripts/"):
            continue
        s = side(rel)
        if s is None:
            continue
        text = p.read_text(encoding="utf-8")
        try:
            tree = ast.parse(text)
        except SyntaxError:
            tree = None
        if tree is not None:
            for node in ast.walk(tree):
                names: list[str | None] = []
                if isinstance(node, ast.Import):
                    names = [a.name for a in node.names]
                elif isinstance(node, ast.ImportFrom):
                    names = [node.module]
                for nm in names:
                    h = hit(nm)
                    if h:
                        data[h][f"{s}_imp"].add(rel)
        for m in mods:
            if f"scripts/{m}.py" in text:
                data[m][f"{s}_ref"].add(rel)
    return data, set(mods)


def check(data: dict, on_disk: set[str]) -> tuple[list[str], dict]:
    fails = []
    info = {"modules": len(data), "prod_imp_edges": sum(len(v["prod_imp"]) for v in data.values())}
    if len(data) < 5:
        fails.append(f"scripts 只扫到 {len(data)} 个模块——0 结果 ≠ 通过")
    if info["prod_imp_edges"] < 20:
        fails.append(f"生产 import 边只有 {info['prod_imp_edges']} 条——解析多半失效了")
    for m in sorted(on_disk - set(data)):
        fails.append(f"模块 {m}.py 在盘但没进台账（收集阶段漏了）")
    for m in sorted(set(data) - on_disk):
        fails.append(f"台账里登记了 scripts/{m}.py，但盘上没有")
    for m, d in sorted(data.items()):
        if m in PACKAGE_MARKERS:
            continue
        if not (d["prod_imp"] or d["test_imp"]) and m not in NO_IMPORT_SHELLS:
            fails.append(f"scripts/{m}.py 没有任何 import 入边（被别的文件当文件名扫到 ≠ 被调用）")
        if not (d["prod_imp"] or d["prod_ref"]) and m not in NO_IMPORT_SHELLS \
                and m not in SIBLING_HELPERS:
            fails.append(f"scripts/{m}.py 的生产侧覆盖为空——它只活在测试里（要降级请先登记）")
    shells = {m for m, d in data.items() if not (d["prod_imp"] or d["test_imp"])} - PACKAGE_MARKERS
    if shells != NO_IMPORT_SHELLS:
        extra = sorted(shells - NO_IMPORT_SHELLS)
        gone = sorted(NO_IMPORT_SHELLS - shells)
        fails.append(f"零 import 的壳模块变了：多 {extra}／少 {gone}（登记 {sorted(NO_IMPORT_SHELLS)}）")
    return fails, info


def selftest(data: dict, on_disk: set[str]) -> int:
    import copy

    fails, info = check(data, on_disk)
    if fails:
        print("✗ 正例未过：")
        for f in fails:
            print("  ", f)
        return 1
    print(f"  正例：模块 {info['modules']} 个、生产 import 边 {info['prod_imp_edges']} 条、"
          f"零 import 壳 {sorted(NO_IMPORT_SHELLS)}")
    # 负例①：清空壳登记
    globals()["NO_IMPORT_SHELLS"] = set()
    f1, _ = check(data, on_disk)
    globals()["NO_IMPORT_SHELLS"] = {"pattern"}
    ok1 = any("没有任何 import 入边" in x for x in f1)
    # 负例②：塞一个不存在的模块
    d2 = copy.deepcopy(data)
    d2["__no_such__mod"] = {"prod_imp": set(), "test_imp": set(), "prod_ref": set(), "test_ref": set()}
    f2, _ = check(d2, on_disk)
    ok2 = any("盘上没有" in x for x in f2)
    # 负例③：抹掉 render 的生产路径串
    d3 = copy.deepcopy(data)
    d3["render"]["prod_ref"] = set()
    f3, _ = check(d3, on_disk)
    ok3 = any("只活在测试里" in x for x in f3)
    print(f"  负例①（清空壳登记）判红={bool(f1)}，点名零 import={ok1}")
    print(f"  负例②（塞不存在的模块）判红={bool(f2)}，点名不在盘={ok2}")
    print(f"  负例③（抹掉 render 的路径串入边）判红={bool(f3)}，点名只在测试={ok3}")
    ok = ok1 and ok2 and ok3
    print(f"[selftest] {'√ 三个负例都判红' if ok else '× 负例自证未过'}")
    return 0 if ok else 1


def main() -> int:
    data, on_disk = collect()
    if "--selftest" in sys.argv:
        return selftest(data, on_disk)
    fails, info = check(data, on_disk)
    for f in fails:
        print("×", f)
    if fails:
        return 1
    for m, d in sorted(data.items()):
        if m in PACKAGE_MARKERS or m in NO_IMPORT_SHELLS or m in SIBLING_HELPERS:
            continue
        prod = len(d["prod_imp"] | d["prod_ref"])
        test = len(d["test_imp"] | d["test_ref"])
        print(f"  {m:<9} 生产入边 {prod:<2}｜测试入边 {test:<2}")
    shell = sorted(NO_IMPORT_SHELLS)
    helper = sorted(SIBLING_HELPERS)
    print(f"√ scripts 入边台账：{info['modules']} 个模块、生产 import 边 {info['prod_imp_edges']} 条；"
          f"登记零 import 壳 {', '.join(s + '.py' for s in shell)}；"
          f"兄弟辅助库 {', '.join(h + '.py' for h in helper)}（生产消费方为同层 scripts 模块）")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
