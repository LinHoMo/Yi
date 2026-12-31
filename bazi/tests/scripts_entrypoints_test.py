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
  4. 除登记壳外，每个模块须有生产侧覆盖。以外部生产导入或 CLI 路径为起点，
     沿同层脚本的真实导入追踪，脚本自引、孤立循环和测试专用引用不能自证覆盖；
  5. 计数非零（模块 ≥ 5、来自 scripts/ 外的生产 import 边 ≥ 20 条）。

负例自证（--selftest，内存和临时目录）：① 清空壳登记；② 塞不存在的模块名；
③ 抹掉 `render` 的生产路径串；④ 切断真实入口，只留自引、孤立循环和测试引用。
"""
from __future__ import annotations

import ast
import os
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

if sys.stdout.encoding and sys.stdout.encoding.lower() not in ("utf-8", "utf8"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parents[2]
DISC = ROOT / "bazi"
# 零 import 壳：拆包 re-export 壳（pattern，客户端已为 0）。
NO_IMPORT_SHELLS = {"pattern"}
PACKAGE_MARKERS = {"__init__"}


def _imports(text: str, sibling: bool) -> set[str]:
    try:
        tree = ast.parse(text)
    except SyntaxError:
        return set()
    names = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            names.update(a.name for a in node.names)
        elif isinstance(node, ast.ImportFrom):
            if node.level and not (sibling and node.level == 1):
                continue
            if node.module in ("scripts", "bazi.scripts", None):
                names.update(a.name for a in node.names)
            else:
                names.add(node.module)
    return {n.removeprefix("bazi.scripts.") if n.startswith("bazi.scripts.")
            else n.removeprefix("scripts.") for n in names}


def collect(disc: Path = DISC):
    scripts = disc / "scripts"
    mods = {p.stem for p in scripts.glob("*.py")}
    data = {m: {"prod_imp": set(), "test_imp": set(), "prod_ref": set(), "test_ref": set()} for m in mods}
    siblings = {}
    for folder, dirs, files in os.walk(disc):
        base = Path(folder)
        dirs[:] = [d for d in dirs if d not in ("scratch", "__pycache__")
                   and base / d != disc / "data" / "cases"]
        if base == scripts:
            # 本台账只覆盖 scripts/ 下的扁平模块。脚本内路径字面量不作外部调用证据。
            dirs.clear()
        for name in files:
            if not name.endswith(".py"):
                continue
            path = base / name
            text = path.read_text(encoding="utf-8")
            imports = _imports(text, base == scripts) & mods
            if base == scripts:
                siblings[path.stem] = imports - {path.stem}
                continue
            rel = path.relative_to(disc).as_posix()
            side = "test" if rel.startswith("tests/") else "prod"
            for m in imports:
                data[m][f"{side}_imp"].add(rel)
            for m in mods:
                if f"scripts/{m}.py" in text:
                    data[m][f"{side}_ref"].add(rel)

    reachable = {m for m, d in data.items() if d["prod_imp"] or d["prod_ref"]}
    pending = list(reachable)
    while pending:
        source = pending.pop()
        for target in siblings.get(source, ()):
            data[target]["prod_imp"].add(f"scripts/{source}.py")
            if target not in reachable:
                reachable.add(target)
                pending.append(target)
    return data, mods


def check(data: dict, on_disk: set[str]) -> tuple[list[str], dict]:
    fails = []
    external = sum(not path.startswith("scripts/") for d in data.values() for path in d["prod_imp"])
    info = {"modules": len(data), "prod_imp_edges": external}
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
        if not (d["prod_imp"] or d["prod_ref"]) and m not in NO_IMPORT_SHELLS:
            fails.append(f"scripts/{m}.py 的生产侧覆盖为空——它只活在测试里（要降级请先登记）")
    shells = {m for m, d in data.items() if not (d["prod_imp"] or d["test_imp"])} - PACKAGE_MARKERS
    if shells != NO_IMPORT_SHELLS:
        extra = sorted(shells - NO_IMPORT_SHELLS)
        gone = sorted(NO_IMPORT_SHELLS - shells)
        fails.append(f"零 import 的壳模块变了：多 {extra}／少 {gone}（登记 {sorted(NO_IMPORT_SHELLS)}）")
    return fails, info


def _sibling_probe() -> bool:
    """只在临时目录测试两跳导入、断链、自引和无外部调用的循环。"""
    with TemporaryDirectory(prefix="yi-entrypoints-") as td:
        root = Path(td)
        scripts = root / "scripts"
        for d in (scripts, root / "tests", root / "scratch"):
            d.mkdir()
        for name in ("launch", "first", "second", "third", *NO_IMPORT_SHELLS):
            (scripts / f"{name}.py").touch()
        for i in range(5):
            (root / f"caller{i}.py").write_text("import launch, first, second, third\n", encoding="utf-8")
        entry = scripts / "launch.py"
        entry.write_text("from _helper import value as alias\n", encoding="utf-8")
        (scripts / "_helper.py").write_text("from scripts import leaf\nvalue = 1\n", encoding="utf-8")
        (scripts / "leaf.py").write_text("import _helper\n", encoding="utf-8")
        (root / "tests" / "test_only.py").write_text("import _helper\n", encoding="utf-8")
        (root / "scratch" / "probe.py").write_text("import leaf\n", encoding="utf-8")
        launch_ref = entry.relative_to(root).as_posix()
        leaf_ref = (scripts / "leaf.py").relative_to(root).as_posix()
        helper_ref = (scripts / "_helper.py").relative_to(root).as_posix()
        data, disk = collect(root)
        errors, info = check(data, disk)
        if (errors or info["prod_imp_edges"] != 20
                or data["_helper"]["prod_imp"] != {launch_ref, leaf_ref}
                or data["leaf"]["prod_imp"] != {helper_ref}):
            return False
        # 删去真实入口，只留脚本里的注释和路径文字。断开的循环不能充当生产调用。
        entry.write_text(f"# from _helper import value\npath = {leaf_ref!r}\n", encoding="utf-8")
        (scripts / "solo.py").write_text("import solo\n", encoding="utf-8")
        broken, disk = collect(root)
        errors, _ = check(broken, disk)
        return (all(not broken[m]["prod_imp"] and not broken[m]["prod_ref"]
                    for m in ("_helper", "leaf", "solo"))
                and all(any(f"scripts/{m}.py 的生产侧覆盖为空" in e for e in errors)
                        for m in ("_helper", "leaf", "solo")))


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
    original_shells = NO_IMPORT_SHELLS.copy()
    try:
        NO_IMPORT_SHELLS.clear()
        f1, _ = check(data, on_disk)
    finally:
        NO_IMPORT_SHELLS.update(original_shells)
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
    ok4 = _sibling_probe()
    print(f"  负例①（清空壳登记）判红={bool(f1)}，点名零 import={ok1}")
    print(f"  负例②（塞不存在的模块）判红={bool(f2)}，点名不在盘={ok2}")
    print(f"  负例③（抹掉 render 的路径串入边）判红={bool(f3)}，点名只在测试={ok3}")
    print(f"  临时目录④（两跳同层导入和断链、自引、孤立环）验证通过={ok4}")
    ok = ok1 and ok2 and ok3 and ok4
    print(f"[selftest] {'√ 四组正反例通过' if ok else '× 负例自证未过'}")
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
        if m in PACKAGE_MARKERS or m in NO_IMPORT_SHELLS:
            continue
        prod = len(d["prod_imp"] | d["prod_ref"])
        test = len(d["test_imp"] | d["test_ref"])
        print(f"  {m:<9} 生产入边 {prod:<2}｜测试入边 {test:<2}")
    shell = sorted(NO_IMPORT_SHELLS)
    print(f"√ scripts 入边台账：{info['modules']} 个模块、外部生产 import 边 {info['prod_imp_edges']} 条；"
          f"登记零 import 壳 {', '.join(s + '.py' for s in shell)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
