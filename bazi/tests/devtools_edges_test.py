# -*- utf-8 -*-
"""dev_tools 内部依赖台账：门与门之间必须互不相干（第六百七十三批）。

`bazi/dev_tools/` 有 59 个模块，绝大多数是**互不依赖的门**（由 `check.py` 统一调度）；少数是数据流水线上的
兄弟（mine → build → verify）。这两种耦合性质完全不同：

  - 门互相 import：单独跑一个门会把另一个门拉起来，改一处的后果看不见——**本仓不许**；
  - 流水线兄弟 import：挖候选 → 建案例 → 复核，这是同一条链上的顺序，属**允许且应有向**。

本门把整张图钉住：允许的边逐条登记（现行条数见 `KNOWN_EDGES`）（附所属流水线），多一条即红；`check_*` 之间**必须零边**；
整图必须无环（有环＝流水线方向错了）。

一处披露（只登记，不改）：`book_coverage.py`（台账脚本）反向 import 了门 `check_case_quotes.py` 的引文比对
helper——方向是「账台借门的内部函数」，门一旦改内部签名，账台会静默崩。要收敛得把该 helper 提出来做共用件，
属行为变更（且 `book_coverage` 在 CI 有独立步骤），留待拍板。

负例自证（--selftest，只改内存）：① 加一条「门 → 门」边 → 红；② 加一条未登记边 → 红；③ 造一个环 → 红。
"""
from __future__ import annotations

import ast
import sys
from pathlib import Path

if sys.stdout.encoding and sys.stdout.encoding.lower() not in ("utf-8", "utf8"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parents[2]
DEVT = ROOT / "bazi" / "dev_tools"

# 登记的允许边（source, target）→ 所属流水线
KNOWN_EDGES: dict[tuple[str, str], str] = {
    ("mine_dts_candidates", "build_dts_cases"): "滴天髓候选：挖 → 建",
    ("mine_shenfeng_candidates", "mine_dts_candidates"): "神峰候选：挖 → 滴天髓候选池",
    ("build_dts_manual_candidates", "mine_dts_candidates"): "手工候选：建 → 复用挖掘器",
    ("verify_dts_candidates", "build_dts_cases"): "滴天髓候选：复核 → 建",
    ("verify_dts_candidates", "mine_dts_candidates"): "滴天髓候选：复核 → 挖",
    ("verify_dts_manual_candidates", "build_dts_manual_candidates"): "手工候选：复核 → 建",
    ("verify_dts_manual_candidates", "mine_dts_candidates"): "手工候选：复核 → 挖",
    ("verify_shenfeng_candidates", "mine_dts_candidates"): "神峰候选：复核 → 挖",
    ("verify_shenfeng_candidates", "mine_shenfeng_candidates"): "神峰候选：复核 → 神峰挖掘器",
    ("mine_qianli_candidates", "mine_dts_candidates"): "千里命稿候选：挖 → 复用真实时刻重建与在册去重",
    ("verify_qianli_candidates", "mine_dts_candidates"): "千里命稿候选：复核 → 在册去重",
    ("verify_qianli_candidates", "mine_qianli_candidates"): "千里命稿候选：复核 → 底本解析与固定词表真源",
    ("verify_qianli_candidates", "open_candidate_pools"): "千里命稿候选：复核 → 复用开卷留痕规范化与冻结口径",
    ("check_case_dupes", "build_tiaohou_cases"): "调候案例：去重门 → 建（借建器取案例集）",
    ("eval_unique_keys", "build_tiaohou_cases"): "调候案例：唯一键审计 → 建",
    ("diff_tiaohou_vs_head", "sync_tiaohou_engine"): "调候同步：逐格对拍 → 同步器",
    ("book_coverage", "check_case_quotes"): "书证账台 ← 引文门 helper（反向借用，已披露）",
    ("check_expected_transcription", "expected_tx_core"): "誊抄静态门：变体 → 共用骨架（devkit 单一真源分发产物）",
    ("check_edition_register", "collate_editions"): "版本择优台账门 → 共享对勘内核（817 批；devkit 单一真源分发产物）",
    ("cross_version_collate", "collate_editions"): "跨版本对勘报表 → 同一共享内核（817 批；报表与门同源，防两套尺子）",
    ("diff_siku_sanming", "collate_editions"): "三命通会章节级 diff → 同一共享内核（817 批改尺；正向分类不再自带第二把尺）",
}


def collect():
    mods = sorted(p.stem for p in DEVT.glob("*.py"))
    edges: set[tuple[str, str]] = set()

    def hit(modname: str | None):
        if not modname:
            return None
        parts = modname.split(".")
        if parts[0] == "dev_tools" and len(parts) > 1 and parts[1] in mods:
            return parts[1]
        return parts[0] if parts[0] in mods else None

    for p in sorted(DEVT.glob("*.py")):
        try:
            tree = ast.parse(p.read_text(encoding="utf-8"))
        except SyntaxError:
            continue
        for node in ast.walk(tree):
            names: list[str | None] = []
            if isinstance(node, ast.Import):
                names = [a.name for a in node.names]
            elif isinstance(node, ast.ImportFrom):
                names = [node.module]
            for nm in names:
                h = hit(nm)
                if h and h != p.stem:
                    edges.add((p.stem, h))
    return set(mods), edges


def find_cycles(edges: set[tuple[str, str]], mods: set[str]) -> list[list[str]]:
    graph: dict[str, set[str]] = {m: set() for m in mods}
    for a, b in edges:
        graph.setdefault(a, set()).add(b)
    cycles = []
    state: dict[str, int] = {}

    def dfs(node: str, path: list[str]):
        state[node] = 1
        for nxt in sorted(graph.get(node, ())):
            if state.get(nxt) == 1:
                cycles.append(path[path.index(nxt):] + [nxt])
            elif state.get(nxt, 0) == 0:
                dfs(nxt, path + [nxt])
        state[node] = 2

    for m in sorted(mods):
        if state.get(m, 0) == 0:
            dfs(m, [m])
    return cycles


def check(mods: set[str], edges: set[tuple[str, str]]) -> tuple[list[str], dict]:
    fails = []
    info = {"modules": len(mods), "edges": len(edges)}
    if len(mods) < 40:
        fails.append(f"dev_tools 只扫到 {len(mods)} 个模块——0 结果 ≠ 通过")
    gate_gate = sorted(e for e in edges if e[0].startswith("check_") and e[1].startswith("check_"))
    if gate_gate:
        fails.append(f"门与门之间互相 import（单独跑一个门会拉起另一个）：{gate_gate}")
    extra = sorted(edges - set(KNOWN_EDGES))
    gone = sorted(set(KNOWN_EDGES) - edges)
    if extra:
        fails.append(f"新增未登记的依赖边：{extra}（多一条耦合就要先登记它的流水线归属）")
    if gone:
        fails.append(f"登记的依赖边消失了：{gone}（顺手改登记，别留假事实）")
    for a, b in sorted(edges):
        for who in (a, b):
            if who not in mods:
                fails.append(f"依赖边 {a} → {b} 的端点 {who}.py 不在盘")
    cyc = find_cycles(edges, mods)
    if cyc:
        fails.append(f"依赖成环（流水线方向错了）：{cyc}")
    return fails, info


def selftest(mods: set[str], edges: set[tuple[str, str]]) -> int:
    fails, info = check(mods, edges)
    if fails:
        print("✗ 正例未过：")
        for f in fails:
            print("  ", f)
        return 1
    gates = sorted(m for m in mods if m.startswith("check_"))
    f1, _ = check(mods, edges | {(gates[0], gates[1])})
    ok1 = any("门与门之间互相 import" in x for x in f1)
    f2, _ = check(mods, edges | {(gates[0], "sync_tiaohou_engine")})
    ok2 = any("新增未登记的依赖边" in x for x in f2)
    f3, _ = check(mods, edges | {("build_tiaohou_cases", "check_case_dupes")})
    ok3 = any("新增未登记的依赖边" in x for x in f3) and any("成环" in x for x in f3)
    print(f"  正例：模块 {info['modules']} 个、允许边 {info['edges']} 条（check_* 之间 0 条）")
    print(f"  负例①（加一条门→门边）判红={bool(f1)}，点名门互相 import={ok1}")
    print(f"  负例②（加一条未登记边）判红={bool(f2)}，点名未登记={ok2}")
    print(f"  负例③（造一条反向边成环）判红={bool(f3)}，点名成环={ok3}")
    ok = ok1 and ok2 and ok3
    print(f"[selftest] {'√ 三个负例都判红' if ok else '× 负例自证未过'}")
    return 0 if ok else 1


def main() -> int:
    mods, edges = collect()
    if "--selftest" in sys.argv:
        return selftest(mods, edges)
    fails, info = check(mods, edges)
    for f in fails:
        print("×", f)
    if fails:
        return 1
    print(f"√ dev_tools 依赖台账：{info['modules']} 个模块、{info['edges']} 条允许边（全部登记）、"
          f"check_* 之间 0 条、无环")
    for (a, b), why in sorted(KNOWN_EDGES.items()):
        print(f"  {a} → {b}（{why}）")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
