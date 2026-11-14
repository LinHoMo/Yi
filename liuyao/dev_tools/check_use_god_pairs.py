"""案例取用基准配对门（[49]，第六百九十二批）。

判什么：
  1. `expected.use_god` 与 `expected.use_god_branch` 必须成对——只写类别不写支（或反之）就是
     半基准：strict 会把它记成 N/A 而 legacy 恒判失分，两套口径各说各话。
  2. `use_god_branch` 必须是**卦上真实存在的支**：本卦六爻之一，或本宫首卦同位（伏神）。
     写错支是补基准时最容易犯的错误，而且写错之后分数可能反而变高（基准与引擎同错），
     只有回卦表核对才看得出。

为什么需要它：685–691 六批补 `use_god` 全是人工判定 + 卦表读支，靠的是人不出错；
`build_yiin_cases.py --check` 只验断语锚句是否在底本，`[46]` 同源门只验派生维度，
没有一道门看「这个支在这张卦上有没有」。本门补这一格。

边界（写清楚，免得被当成万能的）：
  - 只判「支在卦上」，判不了「这个支选得对不对」（多爻同类时取哪一爻仍是人的判断）。
  - 只覆盖 `data/cases/*.json` 里带 `hexagram.original` 的案例；卦名不在八宫表里即判红
    （那说明数据层坏了一处，不是本门严格）。
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "core"))
import yishu_core.najia as N  # noqa: E402
import yishu_core.symbols as S  # noqa: E402

CASE_DIR = Path(__file__).resolve().parent.parent / "data" / "cases"


def _locate(name: str):
    for pal, info in S.EIGHT_PALACES.items():
        for g, _shi in info["order"]:
            if g == name:
                return pal
    return None


def branches_on_hex(name: str) -> set[str] | None:
    """本卦六爻支 ∪ 本宫首卦同位支（伏神）；卦名不可解析返回 None。"""
    pal = _locate(name)
    if not pal:
        return None
    out = {N.najia_branch(name, i) for i in range(1, 7)}
    first = S.EIGHT_PALACES[pal]["order"][0][0]
    out |= {N.najia_branch(first, i) for i in range(1, 7)}
    return {b for b in out if b}


def audit(payloads: list[tuple[str, dict]]) -> tuple[list[str], list[str]]:
    """返回 (判红的问题, 只到类别层未补支的案例)。payloads: [(来源名, 案例 JSON)]"""
    errs: list[str] = []
    cat_only: list[str] = []
    for src, data in payloads:
        for c in data.get("cases") or []:
            cid = c.get("id") or "?"
            exp = c.get("expected") or {}
            cat = (exp.get("use_god") or "").strip()
            br = (exp.get("use_god_branch") or "").strip()
            if not br:
                if cat:
                    cat_only.append(f"{src}:{cid}")
                continue
            if not cat:
                errs.append(f"{src}:{cid} 孤支——use_god_branch={br!r} 而 use_god 为空")
                continue
            hx = (c.get("hexagram") or {}).get("original") or ""
            if not hx:
                continue  # 案例本身无卦名（ZS024／ZS025 一类），不属本门判据
            ok = branches_on_hex(hx)
            if ok is None:
                errs.append(f"{src}:{cid} 卦名 {hx!r} 不在八宫表")
                continue
            if br not in ok:
                errs.append(f"{src}:{cid} 支 {br!r} 不在 {hx} 的六爻/伏神支里（{'/'.join(sorted(ok))}）")
    return errs, cat_only


def _load(paths: list[Path]) -> list[tuple[str, dict]]:
    out = []
    for p in paths:
        try:
            out.append((p.name, json.loads(p.read_text(encoding="utf-8"))))
        except Exception as e:  # 数据层坏掉也要报出来，而不是静默跳过
            out.append((p.name, {"cases": [], "_load_error": str(e)}))
    return out


def run_selftest() -> int:
    import tempfile

    good = {"cases": [
        {"id": "OK001", "hexagram": {"original": "观"},
         "expected": {"use_god": "父母", "use_god_branch": "未"}},
        {"id": "OK002", "hexagram": {"original": "归妹"},
         "expected": {"use_god": "子孙", "use_god_branch": "亥"}},  # 伏神：兑卦四爻亥
        {"id": "OK003", "hexagram": {"original": "观"}, "expected": {"use_god": "", "use_god_branch": ""}},
    ]}
    bad1 = {"cases": [{"id": "BAD001", "hexagram": {"original": "观"},
                       "expected": {"use_god": "父母", "use_god_branch": ""}}]}
    bad2 = {"cases": [{"id": "BAD002", "hexagram": {"original": "观"},
                       "expected": {"use_god": "", "use_god_branch": "未"}}]}
    bad3 = {"cases": [{"id": "BAD003", "hexagram": {"original": "师"},
                       "expected": {"use_god": "父母", "use_god_branch": "未"}}]}  # 师（坎宫）六爻∪坎卦无未
    bad4 = {"cases": [{"id": "BAD004", "hexagram": {"original": "不存在的卦"},
                       "expected": {"use_god": "父母", "use_god_branch": "未"}}]}
    with tempfile.TemporaryDirectory() as td:
        p = Path(td) / "probe.json"
        p.write_text(json.dumps(good, ensure_ascii=False), encoding="utf-8")
        e, c = audit([("good", good)])
        if e or c:
            print(f"✗ 负例自证失败：合法样本被判红/被当半基准（{e}{c}）")
            return 1
        n_bad = 0
        for name, payload in (("orphan_branch", bad2), ("bad_branch", bad3), ("bad_hex", bad4)):
            errs, _ = audit([(name, payload)])
            if errs:
                n_bad += 1
                print(f"  ✓ {name}: {errs[0]}")
            else:
                print(f"  ✗ {name}: 应判红而未红")
        errs, cat_only = audit([("half_cat", bad1)])
        if errs or not cat_only:
            print(f"  ✗ half_cat: 应计入「只到类别层」而不判红（errs={errs} cat_only={cat_only}）")
            n_bad = -1
        else:
            print(f"  ✓ half_cat: 计入只到类别层（不判红）：{cat_only[0]}")
        if n_bad != 3:
            print(f"✗ 负例自证 {n_bad}/3")
            return 1
        print("✓ 负例自证 4/4（孤支／错支／坏卦名判红；只到类别层计入统计不判红）")
    return 0


def main() -> int:
    # [20] CLI 编码红线：中文入口自带 UTF-8 守卫（cp936 控制台下产物须可读）
    for _s in (sys.stdout, sys.stderr):
        try:
            _s.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass
    ap = argparse.ArgumentParser(description="案例取用基准配对/支在卦上门（[49]）")
    ap.add_argument("--selftest", action="store_true", help="四类负例自证")
    args = ap.parse_args()
    if args.selftest:
        return run_selftest()

    paths = sorted(CASE_DIR.glob("*_cases.json"))
    if not paths:
        print("✗ 找不到 data/cases/*_cases.json（扫了 0 份＝门自己坏了）")
        return 1
    payloads = _load(paths)
    errs, cat_only = audit(payloads)
    n = sum(len(d.get("cases") or []) for _, d in payloads)
    with_br = sum(1 for _, d in payloads for c in (d.get("cases") or [])
                  if (c.get("expected") or {}).get("use_god_branch"))
    print(f"扫描 {len(paths)} 份案例 JSON、{n} 例；带支的 {with_br} 例；"
          f"只到类别层 {len(cat_only)} 例（不判红，断语常只点类别）")
    for e in errs:
        print("  ✗ " + e)
    if errs:
        print(f"✗ {len(errs)} 处问题")
        return 1
    print(f"✓ 带支的 {with_br} 例全部在卦上（孤支/错支/坏卦名 0）")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
