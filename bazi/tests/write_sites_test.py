# -*- utf-8 -*-
"""全仓写入点总表：谁往哪儿写，五类落点各归其位（第六百八十九批）。

683–688 六批把五类落点钉成了门：`data/cache/`（可重生）、`scratch/`（工作目录）、`docs/`（留存样例）、
运行期输出区（`outputs/`／`logs/`／`assets/`）、跨科读写。但它们都是**按目录**判的，没有一张
**按写方**的索引：到底哪些模块会写盘、写到哪个桶，此前没人列过。本批补这张表——它同时也是
后面"数据修正型"批次的落点地图。

判据（全部对着本文件的 `WRITERS` 表，表是**机械生成后钉死**的）：

  ① 写方集合双向一致：盘上有写操作却没登记 → 红（新器偷偷写盘没人知道）；登记了却没有写操作 → 红（幽灵行）；
  ② 每个文件**文件内**出现的桶字面量集合必须与登记一致——桶集合一变就红，逼人复核"这份文件从此也开始写
     留存区了？"；
  ③ 写 `docs`／`references`（两个**留存区**）的模块必须就在登记的那几个里——新出现的即红，防"随手往
     留存区写"；
  ④ 扫描面非零（写方数、写操作行数都要 > 0），防"扫了 0 个文件也算绿"。

登记的桶是**文件级字面量**（`"data"`／`"cases"`／`"collation"`／`"docs"`／`"logs"`／`"outputs"`／
`"references"`／`"scratch"`／`"sources"`／`"cache"`），不是"这份文件语义上写到哪儿"的判断——
语义归属仍靠人；表保证的是"变了必须有人看见"。

负例自证（`--selftest`，只改内存）：① 塞一个写 `data/` 的未登记假器；② 塞一条盘上不存在的登记行；
③ 给一个已登记文件偷偷加 `"docs"` 桶。
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

if sys.stdout.encoding and sys.stdout.encoding.lower() not in ("utf-8", "utf8"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parents[2]
DISC = ROOT / "bazi"
BUCKETS = ("cache", "cases", "collation", "data", "docs", "logs", "outputs",
           "references", "scratch", "sources")
WRITE_OP = re.compile(r"write_text\(|write_bytes\(|json\.dump\(|\.mkdir\(|"
                      r"open\([^)]*[\"']w|shutil\.copy|csv\.writer")
SPARED = ("docs", "references")   # 留存区：写方必须是已知的那几个

# 700 批：桶集合是"文件内出现过该字面量"，会收进**只读提及**。这类必须逐条写理由，
# 否则"豁免表"会变成绕过判据③的后门。
MENTION_READONLY = {
    ("bazi/dev_tools/check.py", "references"):
        "694 批 `[44]` 覆盖水位：只 `glob` 数 references 下有多少份 .md，不写",
}

# 机械生成（689 批）后钉死：rel → 该文件内出现的桶字面量。
WRITERS = {
    "bazi/core/yishu_core/golden_kit.py": (),
    "bazi/core/yishu_core/report/html.py": (),
    "bazi/dev_tools/book_coverage.py": ("cache", "cases", "data", "references", "scratch", "sources"),
    "bazi/dev_tools/build_bazili_cases.py": ("cases", "data", "sources"),
    "bazi/dev_tools/build_dts_cases.py": ("cases", "data", "sources"),
    "bazi/dev_tools/build_dts_corpus.py": ("data", "sources"),
    "bazi/dev_tools/build_dts_manual_candidates.py": ("cases", "data"),
    "bazi/dev_tools/build_siku_dz.py": ("data", "sources"),
    "bazi/dev_tools/build_t2s_table.py": ("data", "sources"),
    "bazi/dev_tools/build_tiaohou.py": ("data", "sources"),
    "bazi/dev_tools/build_tiaohou_cases.py": ("cases", "data"),
    "bazi/dev_tools/check.py": ("cache", "cases", "data", "logs", "references", "scratch", "sources"),
    "bazi/dev_tools/check_case_dupes.py": ("cases", "data"),
    "bazi/dev_tools/check_case_isolation.py": ("data",),
    "bazi/dev_tools/check_cli_encoding.py": (),
    "bazi/dev_tools/check_dayun_cases.py": ("cases", "data", "sources"),
    "bazi/dev_tools/check_determinism.py": (),
    "bazi/dev_tools/check_dim_lock.py": ("cases", "data"),
    "bazi/dev_tools/check_doc_refs.py": ("data", "docs", "references"),
    "bazi/dev_tools/check_house_conventions.py": (),
    "bazi/dev_tools/check_layer_contract.py": ("data",),
    "bazi/dev_tools/check_regex_lists.py": (),
    "bazi/dev_tools/check_source_provenance.py": ("data", "references", "sources"),
    "bazi/dev_tools/check_source_readings.py": ("data", "references", "sources"),
    "bazi/dev_tools/corpus_reports.py": ("cache", "data", "scratch"),
    "bazi/dev_tools/cross_version_collate.py": ("collation", "data", "sources"),
    "bazi/dev_tools/diff_siku_sanming.py": ("collation", "data", "sources"),
    "bazi/dev_tools/eval_selftest.py": ("cases", "data"),
    "bazi/dev_tools/feedback_store.py": ("logs",),
    "bazi/dev_tools/fetch_siku_sanming.py": ("data", "sources"),
    "bazi/dev_tools/mine_dts_candidates.py": ("cases", "data"),
    "bazi/dev_tools/mine_shenfeng_candidates.py": ("cases", "data", "sources"),
    "bazi/dev_tools/open_candidate_pools.py": ("cases", "data"),
    "bazi/dev_tools/regression.py": ("cases", "data"),
    "bazi/dev_tools/run_all_tests.py": (),
    "bazi/dev_tools/scan_siku_gaps.py": ("collation", "data", "sources"),
    "bazi/dev_tools/sync_tiaohou_engine.py": ("data",),
    "bazi/dev_tools/verdict_audit.py": ("data", "scratch"),
    "bazi/eval/evaluate.py": ("cache", "cases", "data"),
    "bazi/scripts/analyze.py": (),
    "bazi/scripts/chart.py": (),
    "bazi/scripts/narrate.py": ("data",),
    "bazi/scripts/render.py": (),
}


def scan() -> tuple[dict[str, tuple[str, ...]], int]:
    """返回（写方 → 文件内桶字面量，写操作行数）。"""
    out: dict[str, tuple[str, ...]] = {}
    ops = 0
    for p in sorted(DISC.rglob("*.py")):
        rel = p.relative_to(ROOT).as_posix()
        if "/scratch/" in rel or "tests/" in rel:
            continue
        t = p.read_text(encoding="utf-8")
        hits = sum(1 for line in t.splitlines() if WRITE_OP.search(line))
        if not hits:
            continue
        ops += hits
        out[rel] = tuple(k for k in BUCKETS if re.search(rf'"{k}"', t))
    return out, ops


def effective(rel: str, buckets: tuple[str, ...]) -> tuple[str, ...]:
    """剔掉登记在 `MENTION_READONLY` 里的"只读提及"桶。"""
    skip = {k for (r, k) in MENTION_READONLY if r == rel}
    return tuple(k for k in buckets if k not in skip)


def check(found: dict[str, tuple[str, ...]], ops: int,
          writers: dict[str, tuple[str, ...]]) -> tuple[list[str], dict]:
    fails: list[str] = []
    info = {"writers": len(found), "ops": ops,
            "spared": sorted({r for r, b in writers.items()
                              if set(effective(r, b)) & set(SPARED)})}
    if not found or ops <= 0:
        fails.append("没扫到任何写操作——扫描面失效（0 结果 ≠ 通过）")
    for rel in sorted(set(found) - set(writers)):
        fails.append(f"`{rel}` 有写操作却没登记在 `WRITERS`——新写方必须登记它写到哪个桶")
    for rel in sorted(set(writers) - set(found)):
        fails.append(f"`{rel}` 登记在 `WRITERS` 却在盘上没有写操作——幽灵行，删掉或改判据")
    for rel in sorted(set(found) & set(writers)):
        if effective(rel, found[rel]) != effective(rel, writers[rel]):
            fails.append(f"`{rel}` 的桶集合变了：登记 {writers[rel]} → 现在 {found[rel]}，须复核归属")
    spared_now = {r for r, b in found.items() if set(effective(r, b)) & set(SPARED)}
    spared_ok = {r for r, b in writers.items() if set(effective(r, b)) & set(SPARED)}
    for rel in sorted(spared_now - spared_ok):
        fails.append(f"`{rel}` 开始写留存区（docs／references）——留存区写方必须显式登记")
    # 豁免表本身也要审：每条必须对应"盘上真出现的桶"，且必须写理由——
    # 否则豁免表就是绕过判据③的后门（写一个根本不存在的桶进去，把真写方"抵"掉）。
    for (rel, bucket), why in sorted(MENTION_READONLY.items()):
        if rel not in found:
            fails.append(f"豁免表里的 `{rel}` 不在盘上的写方清单——幽灵豁免")
        elif bucket not in found[rel]:
            fails.append(f"豁免表给 `{rel}` 免了 `{bucket}` 桶，但该文件里根本没有这个字面量——幽灵豁免")
        if not why.strip():
            fails.append(f"豁免表条目 `{rel}`／`{bucket}` 没写理由")
    return fails, info


def selftest(found, ops, writers) -> int:
    fails, info = check(found, ops, writers)
    if fails:
        print("✗ 正例未过：")
        for f in fails:
            print("  ", f)
        return 1
    print(f"  正例：写方 {info['writers']} 个、写操作 {info['ops']} 行；写留存区的是 {info['spared']}")
    f1, _ = check(dict(found, **{"bazi/dev_tools/" + "假写方3.py": ("data",)}), ops, writers)
    ok1 = any("没登记在 `WRITERS`" in x for x in f1)
    f2, _ = check(found, ops, dict(writers, **{"bazi/dev_tools/" + "幽灵.py": ("data",)}))
    ok2 = any("幽灵行" in x for x in f2)
    key = next(r for r in writers if r.endswith("feedback_store.py"))
    f3, _ = check(dict(found, **{key: tuple(sorted(set(found[key]) | {"docs"}))}), ops, writers)
    ok3 = any("留存区" in x for x in f3)
    print(f"  负例①（未登记的新写方）判红={bool(f1)}，点名未登记={ok1}")
    print(f"  负例②（盘上不存在的登记行）判红={bool(f2)}，点名幽灵行={ok2}")
    # 负例④：豁免表里写一个盘上根本没出现的桶（幽灵豁免＝表在无限放宽）
    ghost = dict(MENTION_READONLY)
    ghost[("bazi/dev_tools/feedback_store.py", "docs")] = "负例"
    saved = dict(MENTION_READONLY)
    MENTION_READONLY.clear()
    MENTION_READONLY.update(ghost)
    f4, _ = check(found, ops, writers)
    MENTION_READONLY.clear()
    MENTION_READONLY.update(saved)
    ok4 = any("幽灵豁免" in x for x in f4)
    print(f"  负例③（已登记文件偷偷写 docs）判红={bool(f3)}，点名留存区={ok3}")
    print(f"  负例④（幽灵豁免）判红={bool(f4)}，点名幽灵豁免={ok4}")
    ok = ok1 and ok2 and ok3 and ok4
    print(f"[selftest] {'√ 四个负例都判红' if ok else '× 负例自证未过'}")
    return 0 if ok else 1


def main() -> int:
    found, ops = scan()
    if "--selftest" in sys.argv:
        return selftest(found, ops, WRITERS)
    fails, info = check(found, ops, WRITERS)
    for f in fails:
        print("×", f)
    if fails:
        return 1
    print(f"√ 写入点总表：{info['writers']} 个写方、{info['ops']} 行写操作，与 `WRITERS` 逐项相符；"
          f"写留存区的只有 {len(info['spared'])} 个（{', '.join(r.split('/')[-1] for r in info['spared'])}）")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
