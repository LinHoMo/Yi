# -*- coding: utf-8 -*-
"""跨版本对勘报表（第八百一十七批重写）：底本 ↔ 参照本的两向覆盖率，书目数据源是版本择优台账。

**499 批那套「dz 每 40 字取窗、到 wiki 里逐字 find」的尺子本批下线**，三处硬伤都是实测出来的：

  ① 维基的 `{{*|原注}}`／`{{annotate|任氏曰}}` 被当模板整段丢弃——注文在维基里占正文很大比重，
     《滴天髓阐微》因此虚报 54.0%，修归一化后正向 99.3%／反向 100.0%；
  ② `{| … |}` 表格被当模板吞掉**其后正文**，表越多丢越多；
  ③ 定步长窗口对篇幅敏感：参照本插入一章标题，后面所有窗口整体错位，命中率塌成噪声。

现行尺子是共享内核 `dev_tools/collate_editions.py`（k=20 gram 单向覆盖＋分歧段可定位＋
zhconv 折简且护住「乾」）。本书目**不在本文件硬编码**：底本、参照本、判定一律读
`data/sources/edition_register.json`（版本择优的唯一真源），本器只做「读数与报表」。

    python dev_tools/cross_version_collate.py              # 跑台账里全部双链作品
    python dev_tools/cross_version_collate.py --dry-run    # 只打印不落 json
    python dev_tools/cross_version_collate.py --reconcile  # CAPABILITY ③ ↔ 台账 collation 对账
    python dev_tools/cross_version_collate.py --selftest

口径诚实（AGENTS §一.3）：覆盖率只回答「两条转录链能否互相印证」，**不是**版本优劣分，
更**不是**预测准确率；判定标签只做分诊，结论必须连同两个方向的百分比一起读。
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

DISC = Path(__file__).resolve().parents[1]
HERE = Path(__file__).resolve().parent
REGISTER = DISC / "data" / "sources" / "edition_register.json"
T2S_PATH = HERE / "t2s_table.json"
OUT = DISC / "data" / "collation" / "cross_version_summary.json"

sys.path.insert(0, str(HERE))
from collate_editions import collate  # noqa: E402  共享内核（devkit/shared 分发件）


def load_pairs() -> list[tuple[str, Path, Path]]:
    """从版本择优台账取双链/参照不足的作品：[(书名, 底本路径, 参照本路径)]。

    台账是唯一真源——499 批的 BOOKS 硬编码表已删，新增一部书只需登记台账。
    """
    reg = json.loads(REGISTER.read_text(encoding="utf-8"))
    out = []
    for w in reg.get("works") or []:
        refs = w.get("references") or []
        if w.get("chain") not in ("dual", "fragment") or not refs:
            continue
        base = DISC / "data" / "sources" / w["base"]
        ref = DISC / "data" / "sources" / refs[0]
        out.append((w["work"], base, ref))
    return out


def _t2s() -> dict | None:
    return json.loads(T2S_PATH.read_text(encoding="utf-8")) if T2S_PATH.exists() else None


def measure(pairs, t2s) -> dict:
    results = {}
    for name, base, ref in pairs:
        if not base.exists() or not ref.exists():
            results[name] = {"error": f"缺文件 base={base.exists()} ref={ref.exists()}"}
            continue
        results[name] = collate(base, ref, t2s)
    return results


def main() -> int:
    ap = argparse.ArgumentParser(description="跨版本对勘报表（读数取自版本择优台账）")
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--reconcile", action="store_true",
                    help="只读对账：CAPABILITY ③ 的双向覆盖率 ↔ 台账 collation")
    ap.add_argument("--dry-run", action="store_true", help="只打印不写 json")
    args = ap.parse_args()

    if args.reconcile:
        return reconcile()
    if args.selftest:
        return _selftest()

    pairs = load_pairs()
    if not pairs:
        print("× 台账里没有双链作品（0 结果先怀疑路径解析，别当成通过）")
        return 1
    results = measure(pairs, _t2s())
    print(f"{'书':<12}{'正向':>7}{'反向':>7}{'重叠':>7}{'分歧段':>7}  判定")
    for name, r in results.items():
        if "error" in r:
            print(f"{name:<12}{r['error']}")
            continue
        print(f"{name:<12}{r['base_coverage'] * 100:>6.1f}%{r['ref_coverage'] * 100:>6.1f}%"
              f"{r['char_overlap'] * 100:>6.1f}%{r['gap_count']:>7}  {r['verdict']}")

    payload = {"_meta": "817 批跨版本对勘（k-gram 双向覆盖率），读数与 edition_register 同源；"
                        "覆盖率不是版本优劣分、不是预测准确率",
               "k": 20, "books": results}
    if not args.dry_run:
        OUT.parent.mkdir(parents=True, exist_ok=True)
        OUT.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"\n√ 已写 {OUT.relative_to(DISC)}")
    return 0


def _mismatch(claimed: dict, actual: dict, known: set[str] | None = None,
              tol: float = 0.15) -> list[str]:
    """CAPABILITY ③ 声称的 (正向, 反向) 与台账实测逐项比；差 >tol 个百分点即算分家。

    `known` ＝两科台账登记过的全部书名（**跨科只读**：本器只读六爻台账的书名清单，
    不读它的读数、不写其目录）。有它才能区分「六爻的书写在 ③ 里属正常」与「书名写错了」。
    """
    fails = []
    for name, reg_pair in actual.items():
        if name not in claimed:
            fails.append(f"{name}：台账有、CAPABILITY ③ 未登记（对外文本漏了一部双链书）")
            continue
        for idx, axis in ((0, "正向"), (1, "反向")):
            cv, rv = claimed[name][idx], reg_pair[idx] * 100
            if cv is None or abs(cv - rv) > tol:
                fails.append(f"{name} {axis}：CAPABILITY 声称 {cv}% vs 台账 {rv:.1f}%")
    for name in claimed:
        if name not in actual and (known is None or name not in known):
            fails.append(f"{name}：CAPABILITY ③ 提到它，两科台账都查无此作品（书名写错？）")
    return fails


def _cap_pairs() -> dict[str, tuple[float | None, float | None]]:
    """从 CAPABILITY ③ 抓「书名 AA.A%／BB.B%」形态的双向覆盖率。"""
    cap = (DISC.parent / "CAPABILITY.md").read_text(encoding="utf-8")
    m = re.search(r"③(.*?)(?:\n④|$)", cap, re.S)
    block = m.group(1) if m else ""
    out = {}
    for mm in re.finditer(r"([^\s、，。：；;,（）()|]+?)\s*([\d.]+)%\s*[／/]\s*([\d.]+)%", block):
        out[mm.group(1).strip("·-—")] = (float(mm.group(2)), float(mm.group(3)))
    return out


def _known_works() -> set[str]:
    """两科台账登记过的书名集合。跨科**只读**：只取 `works[].work` 名字，不读六爻读数。"""
    names = set()
    for sub in ("bazi", "liuyao"):
        p = DISC.parent / sub / "data" / "sources" / "edition_register.json"
        if p.exists():
            names |= {w["work"] for w in json.loads(p.read_text(encoding="utf-8"))["works"]}
    return names


def reconcile() -> int:
    """只读对账：CAPABILITY ③ 的声明 ↔ 台账里登记的双向覆盖率（不重算全书，快）。"""
    reg = json.loads(REGISTER.read_text(encoding="utf-8"))
    actual = {w["work"]: (w["collation"]["base_coverage"], w["collation"]["ref_coverage"])
              for w in reg["works"]
              if w.get("chain") in ("dual", "fragment") and w.get("collation")}
    if not actual:
        print("× 台账里没有可对账的双链 collation（0 结果先怀疑字段解析）")
        return 1
    fails = _mismatch(_cap_pairs(), actual, _known_works())
    if fails:
        print("× 跨版本覆盖率「声明↔台账」对账失败：" + "；".join(fails))
        return 1
    print(f"√ 跨版本覆盖率声明↔台账一致（{len(actual)} 部双链："
          + "、".join(f"{k} {v[0] * 100:.1f}%/{v[1] * 100:.1f}%" for k, v in actual.items()) + "）")
    return 0


def _selftest() -> int:
    fails = []

    def chk(cond: bool, msg: str) -> None:
        if not cond:
            fails.append(msg)

    # 1 台账可读、双链非空（0 结果 ≠ 通过）
    pairs = load_pairs()
    chk(len(pairs) >= 4, f"台账双链作品只有 {len(pairs)} 部，书目解析可能失效")
    # 2 每个双链作品都能实算，且两向覆盖率在 0~1
    results = measure(pairs, _t2s())
    for name, r in results.items():
        chk("error" not in r, f"{name} 无法实算：{r.get('error')}")
        if "error" not in r:
            chk(0.0 <= r["base_coverage"] <= 1.0 and 0.0 <= r["ref_coverage"] <= 1.0,
                f"{name} 覆盖率越界")
            chk(bool(r["verdict"]), f"{name} 无判定")
    # 3 旧尺子的真 bug 必须仍然不复现：annotate 注文要留在正文里
    from collate_editions import normalize
    normed, _ = normalize("正文{{annotate|任氏曰：注解在此}}尾")
    chk("注解在此" in normed, "注释模板又被整段丢弃（499 批旧 bug 回归）")
    normed, _ = normalize("表前\n{| class=\"wikitable\"\n|甲子\n|}\n表后正文")
    chk("表后正文" in normed, "`{|` 表格又吞掉了表后正文（499 批旧 bug 回归）")
    # 4 对账器有牙：声称值取真值、把实测侧挪 0.5，必须报分家
    real = {w["work"]: (w["collation"]["base_coverage"], w["collation"]["ref_coverage"])
            for w in json.loads(REGISTER.read_text(encoding="utf-8"))["works"] if w.get("collation")}
    claimed = {k: (v[0] * 100, v[1] * 100) for k, v in real.items()}
    tampered = {k: (v[0] + 0.5 if v[0] < 0.45 else v[0] - 0.5, v[1]) for k, v in real.items()}
    chk(bool(_mismatch(claimed, tampered)), "对账器无牙：把覆盖率挪 50 个百分点仍报一致")
    # 5 声称与实测完全同值时必须报一致（防「永远判红」的假有牙）
    chk(not _mismatch(claimed, real), "对账器恒红：同值也报分家")
    # 6 台账漏登一部也必须报（不只比数值）
    chk(bool(_mismatch({}, real)), "对账器无牙：CAPABILITY 一部都没写却报一致")

    if fails:
        print("× cross_version_collate selftest：" + "；".join(fails))
        return 1
    print(f"√ cross_version_collate selftest：6 项（台账可读/实算可跑/注文不丢/表格不吞/对账有牙/不恒红）全过；"
          f"双链 {len(pairs)} 部")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
