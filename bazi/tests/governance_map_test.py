# -*- utf-8 -*-
"""治理表（`docs/GOVERNANCE-MAP.json`）与现场对账 ＋ 跨科写的反向（六爻→八字）（第六百九十七批）。

`GOVERNANCE-MAP.json` 是 `docs/` 里唯一的机器件，也是"哪些 dev_tools 挂在哪一档"的唯一真源。
它由**六爻侧**的 `governance_map.py` 生成——这正是本批的新发现：684 批的跨科写门
（`ENFORCE = "bazi"`）只扫"八字写六爻"这一向，**反向这一向从来没被扫过**，而
`governance_map.py` 的第 290 行 `dst = ROOT / disc / "docs" / "GOVERNANCE-MAP.json"`
就是一处真实的**跨科写**（写得还很"隐蔽"：路径由 `disc` 变量拼，按行字面量扫不到）。

【跨科只读】本门读 `liuyao/dev_tools/governance_map.py` 的源码文本与 `liuyao/docs/GOVERNANCE-MAP.json`
做核对，不执行、不写它们所在的目录。

判据五条：

  ① 表里的行与 `dev_tools/*.py` **双向一致**（幽灵行／漏行即红）；
  ② 每行 `run_by_check_py` 与 `dev_tools/check.py` 里是否真引用 `dev_tools/<名>` **逐条相等**；
  ③ `unclassified`／`curated_but_missing` 必须为空（有件没人分类、表里有而盘上无）；
  ④ `blocking_not_referenced` 必须为空（"假闸门"）；`referenced_not_blocking` 是**软清单**——
     每条都得真的"被引用且 tier 非 blocking"，且条数等于登记值（现 4），变动即红；
  ⑤ **跨科写反查**：凡 `liuyao/**/*.py` 里出现写 `<科>/docs/GOVERNANCE-MAP.json` 的落点，
     该文件必须在 `CROSS_WRITES` 登记（现仅 `liuyao/dev_tools/governance_map.py`）。

负例自证（`--selftest`，只改内存）：① 注入幽灵行；② 翻一行的 `run_by_check_py`；
③ 注入未登记的反向写方；④ 软清单条数改小。
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

if sys.stdout.encoding and sys.stdout.encoding.lower() not in ("utf-8", "utf8"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parents[2]
DISC = ROOT / "bazi"
MAP = DISC / "docs" / "GOVERNANCE-MAP.json"
CHECK = DISC / "dev_tools" / "check.py"
DEVTOOLS = DISC / "dev_tools"

# 软清单的登记条数（"被 required 清单提及但未被 check 执行"是合法形态：保全引用⇏执行）。
KNOWN_SOFT = 4  # 769 批：六爻新增 run_all_tests 为 blocking，软清单仍 4
# 跨科写白名单：治理表是**跨科汇总件**，由六爻侧的 `governance_map.py` 给两科各落一份。
# 这与 AGENTS §二「某一科脚本不得往另一科目录写文件」按字面冲突——本批只登记、不处置（改 AGENTS 是 owner 的事）。
CROSS_WRITES = {
    "liuyao/dev_tools/governance_map.py": "治理表是跨科汇总件：扫两科 dev_tools 后各落一份 docs/GOVERNANCE-MAP.json",
}


def map_rows() -> dict:
    return json.loads(MAP.read_text(encoding="utf-8"))


def check_doc() -> str:
    return CHECK.read_text(encoding="utf-8")


def reverse_writers(registry: dict) -> list[tuple[str, str]]:
    """找"写"治理表的行，不是"提"治理表的行。

    只认路径字面量会把**读方**也抓进来（`readout_ledger.py` 就是读两科的治理表做一致性断言，
    697 批自咬过一次）。故：路径字面量之后 4 行内必须出现写调用才算是写方——路径由变量拼
    （如 `dst = ROOT / disc / "docs" / ...` 再 `write_stable(dst, ...)`）也能抓到。
    """
    pat = re.compile(r'["\']docs["\']\s*/\s*["\']GOVERNANCE-MAP\.json["\']')
    sink = re.compile(r'\b(write_stable|write_text|write_bytes|open)\s*\(')
    hits: list[tuple[str, str]] = []
    for p in sorted((ROOT / "liuyao").rglob("*.py")):
        if "scratch" in p.parts:
            continue
        lines = p.read_text(encoding="utf-8", errors="replace").splitlines()
        for i, ln in enumerate(lines):
            if not pat.search(ln):
                continue
            window = lines[i:i + 4]
            if any(sink.search(w) for w in window if "json.loads" not in w):
                hits.append((p.relative_to(ROOT).as_posix(), ln.strip()))
    return hits


def check(m: dict, ck: str, disk: set[str], writers: list[tuple[str, str]],
          known_soft: int) -> tuple[list[str], dict]:
    fails: list[str] = []
    rows = m.get("rows", [])
    names = {r["script"] for r in rows}
    info = {"rows": len(rows), "disk": len(disk), "writers": len(writers)}
    ghost = names - disk
    missing = disk - names
    for g in sorted(ghost):
        fails.append(f"治理表里有 `{g}`，但盘上没有这个脚本（幽灵行）")
    for s in sorted(missing):
        fails.append(f"`{s}` 在盘上，但治理表里没有这一行（漏登记）")
    for r in rows:
        ref = ("dev_tools/" + r["script"]) in ck
        if bool(r["run_by_check_py"]) != ref:
            fails.append(f"`{r['script']}`：表里 run_by_check_py={r['run_by_check_py']}，"
                         f"而 `dev_tools/check.py` {'有' if ref else '没有'}引用 `dev_tools/{r['script']}`")
    for key in ("unclassified", "curated_but_missing"):
        if m.get(key):
            fails.append(f"`{key}` 非空：{m[key][:3]}")
    bnl = (m.get("tier_link_violations") or {}).get("blocking_not_referenced") or []
    if bnl:
        fails.append(f"`blocking_not_referenced` 非空：{bnl[:3]}（假闸门）")
    lnb = (m.get("tier_link_violations") or {}).get("referenced_not_blocking") or []
    for s in lnb:
        row = next((r for r in rows if r["script"] == s), None)
        if row is None or not row["run_by_check_py"] or row["tier"] == "blocking":
            fails.append(f"软清单条目 `{s}` 自相矛盾（要么未被引用，要么 tier 已是 blocking）")
    if len(lnb) != known_soft:
        fails.append(f"软清单 {len(lnb)} 条 ≠ 登记 {known_soft}"
                     f"（条数变动须同批改登记值——这是软清单唯一能防它悄悄膨胀的办法）")
    for w, line in writers:
        if w not in CROSS_WRITES:
            fails.append(f"`{w}` 在写 `<科>/docs/GOVERNANCE-MAP.json`，但没登记为跨科写"
                         f"（AGENTS §二 禁止跨科写；新增写方须先裁决，见 references/bazi_governance_map.md）")
    if not writers:
        fails.append("没扫到任何治理表写方——扫描面失效（0 结果 ≠ 通过）")
    if not rows:
        fails.append("治理表 rows 为空")
    return fails, info


def main() -> int:
    m, ck = map_rows(), check_doc()
    disk = {p.name for p in DEVTOOLS.glob("*.py")}
    writers = reverse_writers(CROSS_WRITES)
    if "--selftest" in sys.argv:
        fails, info = check(m, ck, disk, writers, KNOWN_SOFT)
        if fails:
            print("✗ 正例未过：")
            for f in fails:
                print("  ", f)
            return 1
        print(f"  正例：表 {info['rows']} 行＝盘 {info['disk']} 个脚本；引用标记逐条相等；"
              f"软清单 {KNOWN_SOFT} 条；反向写方 {info['writers']} 处（已登记）")
        g1 = dict(m, rows=m["rows"] + [dict(m["rows"][0], script="__no_such_gate.py")])
        f1, _ = check(g1, ck, disk, writers, KNOWN_SOFT)
        ok1 = any("幽灵行" in x for x in f1)
        r0 = dict(m["rows"][0], run_by_check_py=not m["rows"][0]["run_by_check_py"])
        g2 = dict(m, rows=[r0] + m["rows"][1:])
        f2, _ = check(g2, ck, disk, writers, KNOWN_SOFT)
        ok2 = any("run_by_check_py=" in x for x in f2)
        f3, _ = check(m, ck, disk, writers + [("liuyao/dev_tools/" + "new_writer.py", "x")], KNOWN_SOFT)
        ok3 = any("没登记为跨科写" in x for x in f3)
        f4, _ = check(m, ck, disk, writers, KNOWN_SOFT + 1)
        ok4 = any("≠ 登记" in x for x in f4)
        print(f"  负例①（幽灵行）判红={bool(f1)}，点名={ok1}")
        print(f"  负例②（翻 run_by_check_py）判红={bool(f2)}，点名={ok2}")
        print(f"  负例③（未登记的反向写方）判红={bool(f3)}，点名={ok3}")
        print(f"  负例④（软清单登记值改动）判红={bool(f4)}，点名={ok4}")
        ok = ok1 and ok2 and ok3 and ok4
        print(f"[selftest] {'√ 四个负例都判红' if ok else '× 负例自证未过'}")
        return 0 if ok else 1
    fails, info = check(m, ck, disk, writers, KNOWN_SOFT)
    for f in fails:
        print("×", f)
    if fails:
        return 1
    print(f"√ 治理表：{info['rows']} 行＝盘 {info['disk']} 个脚本，引用标记逐条相等；软清单 {KNOWN_SOFT} 条；"
          f"跨科写反向 {info['writers']} 处已登记（六爻侧写八字 `docs/`，见 references/bazi_governance_map.md）")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
