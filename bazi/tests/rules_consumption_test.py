# -*- utf-8 -*-
"""data/rules 的消费台账：每张规则表都得有人读，且说清是谁在读（第六百七十一批）。

`bazi/data/rules/` 这个目录名下躺着七张 json。目录名会让人以为「每张都被引擎读」，实际不然：
有的被生产路径（`scripts/`／`dev_tools/`／`engine/`）读，有的**只在测试里读**——那它不是运行时规则表，
而是**契约夹具**。两者混在一个目录里、又不写清，后来人就会把「改了它会不会动报告」判断错。

本门判五条：
  1. **每张表至少有一个 .py 读它**（`scratch/` 的一次性探针不计——否则随手写的探针会把「无人读」永远遮住）；
  2. **生产消费者为零的表恰为登记的两件**（`TEST_ONLY_RULES`）——新增一件说明有一张表悄悄变成纯夹具，
     要么接线、要么改登记，不许默默漂移；
  3. 代码里出现的 `data/rules/<名>.json` 路径**全部在盘**（无幽灵规则路径）；
  4. 每张表都是合法 json、且是 dict 或 list（空文件／坏文件即红）；
  5. 计数非零（规则表 ≥ 5）。

负例自证（--selftest，只改内存）：① 抹掉某表的全部消费者 → 点名「无人读」；② 把一件生产消费表改成零消费
→ 点名「生产消费集体归零」；③ 代码里塞一个不存在的规则路径 → 点名幽灵。
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

if sys.stdout.encoding and sys.stdout.encoding.lower() not in ("utf-8", "utf8"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parents[2]
RULES = ROOT / "bazi" / "data" / "rules"
PATHPAT = re.compile(r"data/rules/([A-Za-z0-9_\-.]+\.json)")
# 只被测试读、生产路径不读的规则表（契约夹具）。新增一件即红：要么接线，要么在此登记并说明。
# 794 批：divergences.json 是异说注册面台账，生产 analyze 段只读 schools.json（profile 决策），
# divergences.json 由 tests/ 与 devkit 注册面门回验，本科生产路径零消费，登记为测试夹具。
TEST_ONLY_RULES = {"pattern_book_cases.json", "summary_projections.json", "divergences.json"}
NON_PROD_ROOTS = ("scratch/", "tests/", "core/", "data/", "references/", "docs/")


def scan() -> tuple[dict, dict, set, list[str]]:
    """返回 (每表消费者, 每表生产消费者, 幽灵路径, 坏表清单)。"""
    rules = sorted(p.name for p in RULES.glob("*.json"))
    consumers: dict[str, list[str]] = {n: [] for n in rules}
    prod: dict[str, list[str]] = {n: [] for n in rules}
    ghost: set[str] = set()
    broken: list[str] = []
    for p in sorted((ROOT / "bazi").rglob("*.py")):
        rel = str(p.relative_to(ROOT / "bazi")).replace("\\", "/")
        if "__pycache__" in rel or rel.startswith("scratch/"):
            continue
        try:
            text = p.read_text(encoding="utf-8")
        except Exception:
            continue
        if rel == "scripts/lineage.py":
            # 哈希过滤条件只比较路径名。保留其余代码供正常的生产读取检查。
            text = re.sub(r'^ +if rel in \("data/rules/[^"\n]+", "data/rules/[^"\n]+"\):$', '', text, flags=re.M)
        for name in rules:
            if name in text:
                consumers[name].append(rel)
                if not rel.startswith(NON_PROD_ROOTS):
                    prod[name].append(rel)
        for g in PATHPAT.findall(text):
            if g not in rules:
                ghost.add(g)
    for name in rules:
        try:
            d = json.loads((RULES / name).read_text(encoding="utf-8"))
            if not isinstance(d, (dict, list)) or not d:
                broken.append(f"{name}：顶层为空")
        except Exception as exc:  # noqa: BLE001
            broken.append(f"{name}：无法解析（{exc.__class__.__name__}）")
    return consumers, prod, ghost, broken


def check(consumers: dict, prod: dict, ghost: set, broken: list[str]) -> tuple[list[str], dict]:
    fails = []
    info = {"rules": len(consumers), "test_only": 0, "prod_links": sum(len(v) for v in prod.values())}
    if len(consumers) < 5:
        fails.append(f"只扫到 {len(consumers)} 张规则表——0 结果 ≠ 通过")
    for name, users in consumers.items():
        if not users:
            fails.append(f"{name}：没有任何 .py 读它（scratch 探针不计）——僵尸规则表")
        if not prod[name]:
            info["test_only"] += 1
    zero = {n for n in consumers if consumers[n] and not prod[n]}
    if zero != TEST_ONLY_RULES:
        extra = sorted(zero - TEST_ONLY_RULES)
        gone = sorted(TEST_ONLY_RULES - zero)
        fails.append(f"生产消费为零的表变了：多 {extra}／少 {gone}"
                     f"（登记例外 {sorted(TEST_ONLY_RULES)}；多出＝有表悄悄变成纯夹具）")
    for g in sorted(ghost):
        fails.append(f"代码里引用了盘上不存在的规则路径：data/rules/{g}")
    for b in broken:
        fails.append(f"规则表内容不可用：{b}")
    return fails, info


def selftest(consumers: dict, prod: dict, ghost: set, broken: list[str]) -> int:
    import copy

    fails, info = check(consumers, prod, ghost, broken)
    if fails:
        print("✗ 正例未过，先修在盘规则表")
        for f in fails:
            print("  ", f)
        return 1
    c1 = copy.deepcopy(consumers)
    victim = sorted(c1)[0]
    c1[victim] = []
    p1 = copy.deepcopy(prod)
    p1[victim] = []
    f1, _ = check(c1, p1, ghost, broken)
    ok1 = any("没有任何 .py 读它" in x for x in f1)
    p2 = copy.deepcopy(prod)
    victim2 = sorted(n for n in prod if prod[n] and n not in TEST_ONLY_RULES)[0]
    p2[victim2] = []
    f2, _ = check(consumers, p2, ghost, broken)
    ok2 = any("生产消费为零的表变了" in x for x in f2)
    f3, _ = check(consumers, prod, {"__no_such_rule.json"}, broken)
    ok3 = any("盘上不存在" in x for x in f3)
    print(f"  负例①（抹掉 `{victim}` 的消费者）判红={bool(f1)}，点名无人读={ok1}")
    print(f"  负例②（把 `{victim2}` 的生产消费清零）判红={bool(f2)}，点名生产归零={ok2}")
    print(f"  负例③（塞一个幽灵规则路径）判红={bool(f3)}，点名盘上不存在={ok3}")
    ok = ok1 and ok2 and ok3
    print(f"[selftest] {'√ 三个负例都判红：' if ok else '× 负例自证未过：'}"
          f"规则表 {info['rules']} 张、纯夹具 {info['test_only']} 张、生产引用 {info['prod_links']} 处")
    return 0 if ok else 1


def main() -> int:
    consumers, prod, ghost, broken = scan()
    if "--selftest" in sys.argv:
        return selftest(consumers, prod, ghost, broken)
    fails, info = check(consumers, prod, ghost, broken)
    for f in fails:
        print("×", f)
    if fails:
        return 1
    prods = sorted(n for n in consumers if prod[n])
    print(f"√ data/rules 消费台账：{info['rules']} 张表全部有人读（生产引用 {info['prod_links']} 处）；"
          f"纯夹具 {info['test_only']} 张 {sorted(TEST_ONLY_RULES)}；无幽灵路径")
    print(f"  生产消费：{prods}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
