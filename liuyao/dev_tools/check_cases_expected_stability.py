"""案例取用基准稳定性门（[50]，第六百九十三批）。

为什么有这道门：
  692 批实测——`build_bushi_zhengzong_cases.py` 重建后，38 例变 37 例、36 处
  `expected.use_god`／`use_god_branch` 被清空。原因是该册的取用值是 628 批**按断语人工回填**的，
  而构建器的正则抽不到（断语常只写「以官鬼為用神」不写支）。也就是说：
  **这批 JSON 的 expected 是人工层，构建器只生成骨架**。重建＝静默丢数据，而 [12]/[46]/[49]
  都看不见（[49] 只判「有支时支在卦上」，值变空它只会少统计，不会红）。

判什么：
  某例的 `use_god` 或 `use_god_branch` 从**非空**变为**空** → 判红（唯一的静默丢失形态）。
  新增案例、以及有意的改值（含补空）→ 不判红，但列进明细，逼人看见。

冻结机制：`--freeze` 把当前值写成基线 `data/cases/expected_use_god_baseline.json`。
  凡补基准／改基准，同批跑一次 `--freeze` 并提交基线文件——基线本身就是要被 review 的产物。

边界：只管「丢失」，不管「对不对」（值对不对由 [14]／[46]／[49] 与书证门分头管）。
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

CASE_DIR = Path(__file__).resolve().parent.parent / "data" / "cases"
BASE = CASE_DIR / "expected_use_god_baseline.json"


def _snapshot(payloads: list[tuple[str, dict]]) -> dict[str, list[str]]:
    out: dict[str, list[str]] = {}
    for _src, data in payloads:
        for c in data.get("cases") or []:
            cid = c.get("id")
            if not cid:
                continue
            exp = c.get("expected") or {}
            out[cid] = [(exp.get("use_god") or "").strip(),
                        (exp.get("use_god_branch") or "").strip()]
    return out


def _load(paths: list[Path]) -> list[tuple[str, dict]]:
    payloads = []
    for p in paths:
        try:
            payloads.append((p.name, json.loads(p.read_text(encoding="utf-8"))))
        except Exception as e:
            payloads.append((p.name, {"cases": [], "_load_error": str(e)}))
    return payloads


def compare(now: dict[str, list[str]], base: dict[str, list[str]]):
    """返回 (判红, 提示)。判红只认「非空→空」。"""
    red, note = [], []
    for cid, (bcat, bbr) in base.items():
        if cid not in now:
            note.append(f"{cid} 已不在案例集（整例移除，须人工确认）")
            continue
        ncat, nbr = now[cid]
        if bcat and not ncat:
            red.append(f"{cid} use_god 由 {bcat!r} 变空")
        if bbr and not nbr:
            red.append(f"{cid} use_god_branch 由 {bbr!r} 变空")
        if ncat and bcat and ncat != bcat:
            note.append(f"{cid} use_god {bcat!r}→{ncat!r}")
        if nbr and bbr and nbr != bbr:
            note.append(f"{cid} use_god_branch {bbr!r}→{nbr!r}")
        if not bcat and ncat:
            note.append(f"{cid} use_god 空→{ncat!r}（补基准）")
    for cid in now:
        if cid not in base:
            note.append(f"{cid} 新增案例（基线未登记）")
    return red, note


def main(argv=None) -> int:
    for _s in (sys.stdout, sys.stderr):
        try:
            _s.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass
    ap = argparse.ArgumentParser(description="取用基准稳定性门（[50]）")
    ap.add_argument("--selftest", action="store_true", help="三类负例自证")
    ap.add_argument("--freeze", action="store_true", help="把当前值冻结为新基线")
    ap.add_argument("--baseline", default=str(BASE), help=argparse.SUPPRESS)
    args = ap.parse_args(argv)

    paths = sorted(CASE_DIR.glob("*_cases.json"))
    now = _snapshot(_load(paths))

    if args.selftest:
        base = {"A1": ["官鬼", "午"], "A2": ["妻财", "寅"], "A3": ["", ""]}
        red, note = compare({"A1": ["官鬼", ""], "A2": ["兄弟", "寅"], "A3": ["", ""]}, base)
        ok1 = len(red) == 1 and "变空" in red[0]
        ok2 = any("A2" in n for n in note)
        ok3 = any("A3" in n for n in note) is False  # 空→空 不该出提示
        red_ok, _ = compare({"A1": ["官鬼", "午"], "A2": ["妻财", "寅"], "A3": ["", ""],
                             "A4": ["子孙", "亥"]}, base)
        ok4 = red_ok == [] and any("A4" in n for n in compare(
            {"A1": ["官鬼", "午"], "A2": ["妻财", "寅"], "A3": ["", ""], "A4": ["子孙", "亥"]}, base)[1])
        print(f"  {'✓' if ok1 else '✗'} 非空→空 判红：{red[:1]}")
        print(f"  {'✓' if ok2 else '✗'} 改值 计入提示")
        print(f"  {'✓' if ok3 else '✗'} 空→空 不出提示")
        print(f"  {'✓' if ok4 else '✗'} 新增案例 不判红且计入提示")
        good = all((ok1, ok2, ok3, ok4))
        print(("✓ 负例自证 4/4" if good else "✗ 负例自证失败"))
        return 0 if good else 1

    if args.freeze:
        BASE.write_text(json.dumps(
            {"_meta": {"what": "expected.use_god/branch 的冻结基线（[50] 门用；补/改基准须同批 --freeze）",
                       "count": len(now)},
             "values": now}, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        print(f"✓ 已冻结 {len(now)} 例到 {BASE.name}")
        return 0

    bp = Path(args.baseline)
    if not bp.exists():
        print(f"✗ 基线不存在：{bp}（先跑 --freeze）")
        return 1
    base = json.loads(bp.read_text(encoding="utf-8")).get("values") or {}
    red, note = compare(now, base)
    print(f"比对 {len(now)} 例（基线 {len(base)} 例）：判红 {len(red)}、提示 {len(note)}")
    for r in red:
        print("  ✗ " + r)
    for n in note[:20]:
        print("  · " + n)
    if len(note) > 20:
        print(f"  · …其余 {len(note) - 20} 条同类")
    if red:
        print("✗ 基准被静默清空——多半是重建构建器把人工回填值盖掉了（见 692 批登记）")
        return 1
    print(f"✓ 无静默丢失（{len(now)}/{len(base)}）")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
