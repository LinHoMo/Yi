# -*- utf-8 -*-
"""数据表与文档解释的双向对账：每份 data 表都得有人写清它是什么（第六百七十四批）。

`bazi/data/` 下的数据表（排除语料四类）是引擎与门的真值来源。它们有一个共同的静默风险：
**加了新表、没人写清它是什么**。此时唯一的解释就是代码本身，读代码的人只能从函数体反推字段语义。
本批把「表 ↔ 文档解释」对起来：

  1. 每份数据表至少在**一份非历史文档**里被提到——历史文档（CHANGELOG 与历史索引）**不算**解释：
     它们只是「某批提过这个名字」，不承担「这是什么」；
  2. 文档里写出的 `data/<…>.json` 路径全部在盘（无死路径）；
  3. 计数非零（数据表 ≥ 10）。

实测抓到一份：`data/golden/digest.json`（金标双指纹基线）**零文档解释**——而它正是 tune／holdout 100.0%
的比对基准。同批补 `references/bazi_golden_baseline.md` 写清它是什么、谁写谁读、漂移纪律。

负例自证（--selftest，只改内存）：① 把某表从文档提及里抹掉 → 点名「零文档解释」；② 往文档塞一个不存在的
`data/__no_such__table.json` → 点名「死路径」；③ 把文档集合清空 → 点名计数为零。
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

if sys.stdout.encoding and sys.stdout.encoding.lower() not in ("utf-8", "utf8"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parents[2]
DISC = ROOT / "bazi"
CORPUS_PREFIXES = ("data/cases/", "data/sources/", "data/collation/", "data/cache/")
# 随包第三方依赖解包件（tzdata wheel）：内部文件不由本科文档逐份解释，
# 归属/许可统一见 data/runtime_tz/ATTRIBUTION.md。
VENDOR_PREFIXES = ("data/runtime_tz/",)
HISTORY_DOCS = {"docs/CHANGELOG.md", "docs/CHANGELOG-HISTORY-INDEX.md"}
PATHPAT = re.compile(r"data/[A-Za-z0-9_\-/]+\.(?:json|md|txt)")


def data_tables() -> list[str]:
    out = []
    for p in sorted((DISC / "data").rglob("*")):
        if not p.is_file():
            continue
        rel = str(p.relative_to(DISC)).replace("\\", "/")
        if any(rel.startswith(c) for c in CORPUS_PREFIXES + VENDOR_PREFIXES):
            continue
        if p.suffix not in (".json", ".md", ".txt"):
            continue
        out.append(rel)
    return out


def docs() -> dict[str, str]:
    out = {}
    for p in sorted((DISC / "references").glob("*.md")):
        out[str(p.relative_to(DISC)).replace("\\", "/")] = p.read_text(encoding="utf-8")
    for name in ("README.md", "SKILL.md"):
        out[name] = (DISC / name).read_text(encoding="utf-8")
    for p in sorted((DISC / "docs").glob("*.md")):
        rel = str(p.relative_to(DISC)).replace("\\", "/")
        if rel in HISTORY_DOCS:
            continue
        out[rel] = p.read_text(encoding="utf-8")
    return out


def check(tables: list[str], doc_text: dict[str, str]) -> tuple[list[str], dict]:
    fails = []
    info = {"tables": len(tables), "docs": len(doc_text), "explained": 0}
    if len(tables) < 10:
        fails.append(f"只扫到 {len(tables)} 份数据表——0 结果 ≠ 通过")
    if len(doc_text) < 20:
        fails.append(f"非历史文档只读到 {len(doc_text)} 份——文档集合解析失败")
    for t in tables:
        base = t.split("/")[-1]
        hits = [d for d, text in doc_text.items() if base in text]
        if hits:
            info["explained"] += 1
        else:
            fails.append(f"{t}：没有任何非历史文档解释它是什么（只能从代码反推字段语义）")
    for d, text in doc_text.items():
        for ref in PATHPAT.findall(text):
            if ref in tables:
                continue
            if any(ref.startswith(c) for c in CORPUS_PREFIXES):
                continue      # 语料与生成物（collation 是校对派生产物，fresh checkout 上本就不在盘）
            if (DISC / ref).exists():
                continue
            fails.append(f"{d}：写到的 {ref} 不在盘（死路径）")
    return fails, info


def selftest(tables: list[str], doc_text: dict[str, str]) -> int:
    import copy

    fails, info = check(tables, doc_text)
    if fails:
        print("✗ 正例未过：")
        for f in fails:
            print("  ", f)
        return 1
    victim = tables[0]
    base = victim.split("/")[-1]
    d1 = {k: v.replace(base, "退隐表") for k, v in doc_text.items()}
    f1, _ = check(tables, d1)
    ok1 = any("没有任何非历史文档解释" in x for x in f1)
    d2 = copy.deepcopy(doc_text)
    first = sorted(d2)[0]
    d2[first] = d2[first] + "\n`data/__no_such__table.json`\n"
    f2, _ = check(tables, d2)
    ok2 = any("不在盘" in x for x in f2)
    f3, _ = check(tables, {})
    ok3 = any("文档集合解析失败" in x for x in f3)
    print(f"  正例：数据表 {info['tables']} 份、非历史文档 {info['docs']} 份、全部有解释 {info['explained']}")
    print(f"  负例①（抹掉 `{base}` 的全部提及）判红={bool(f1)}，点名零解释={ok1}")
    print(f"  负例②（塞一个不存在的 data 路径）判红={bool(f2)}，点名死路径={ok2}")
    print(f"  负例③（文档集合为空）判红={bool(f3)}，点名解析失败={ok3}")
    ok = ok1 and ok2 and ok3
    print(f"[selftest] {'√ 三个负例都判红' if ok else '× 负例自证未过'}")
    return 0 if ok else 1


def main() -> int:
    tables = data_tables()
    doc_text = docs()
    if "--selftest" in sys.argv:
        return selftest(tables, doc_text)
    fails, info = check(tables, doc_text)
    for f in fails:
        print("×", f)
    if fails:
        return 1
    print(f"√ data 表 ↔ 文档解释：{info['tables']} 份表全部有非历史文档解释 "
          f"（{info['docs']} 份文档参与对账，无死路径）")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
