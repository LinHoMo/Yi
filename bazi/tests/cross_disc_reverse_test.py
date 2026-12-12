# -*- utf-8 -*-
"""跨科面的**反向**：六爻侧文件级候选全部裁定在册（第六百九十八批）。

684 批的跨科写门是 `ENFORCE = "bazi"`——只判"八字写六爻"，反向无门。697 批抓到反向第一处真写
（`liuyao/dev_tools/governance_map.py` 落 `bazi/docs/GOVERNANCE-MAP.json`）。本批把反向面做成**登记表**：

- 同行字面量口径（"这一行同时含另一科名与写调用"）**两向都是 0**——因为路径大多是变量拼的
  （689 批在别处踩过同一坑：86 行写操作里 81 行路径由变量拼），所以这条只能证明"没有最笨的那种写"；
- 真正可执行的口径是**文件级**：某文件里出现另一科的字面量、且该文件有写调用 → 它是"候选"，必须逐份裁定。
  六爻侧现存的候选逐份裁定，分四类：`无`（只是注释/正则/计数里提到）、`读`（读他科数据）、
  `执行`（跑他科脚本，684 批披露的三处之一）、`写`（往他科目录落文件，须 owner 裁决，现 1 处）。

判据：
  ① 候选集合与登记表**双向一致**（新冒出来的候选＝红；幽灵登记＝红）；
  ② 每条的裁定必须是四类之一；判为 `写` 的必须同时在 `governance_map_test.py` 的 `CROSS_WRITES` 里
     （两处登记不许各说各话）；
  ③ 同行写口径必须为 0（最笨的那种跨科写不许出现）；
  ④ 扫描面非零。

【跨科只读】本门会读 `liuyao/**/*.py` 的源码文本做静态裁定，不执行、不写其目录。

负例自证（`--selftest`，只改内存）：① 塞一个未登记候选；② 把某条判成 `写` 但不入 `CROSS_WRITES`；
③ 登记表里塞幽灵文件；④ 注入一条同行写。
"""
from __future__ import annotations

import sys as _sys
if hasattr(_sys.stdout, "reconfigure"):
    _sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if hasattr(_sys.stderr, "reconfigure"):
    _sys.stderr.reconfigure(encoding="utf-8", errors="replace")
import importlib.util
import re
import sys
from pathlib import Path

if sys.stdout.encoding and sys.stdout.encoding.lower() not in ("utf-8", "utf8"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parents[2]
KINDS = ("无", "读", "执行", "写")
WRITE = re.compile(r"write_text|write_bytes|write_stable|shutil\.copy|\.mkdir")
SAME_LINE_WRITE = re.compile(r"write_text|write_bytes|shutil\.copy|\.mkdir|open\([^)]*[\"'][wa]")

# 六爻侧 13 份候选的裁定（698 批逐份读过；kind 见上，note 写"凭什么是这一类"）
TRIAGE: dict[str, tuple[str, str]] = {
    "liuyao/eval/evaluate.py":
        ("无", "`bazi` 只出现在 536 行注释里（解释「两科共用 kernel 单科改会动 bazi 读数」）；本文件的写调用全是六爻自己的缓存，不构造 bazi 路径——741 批逐行读后裁定"),
    "liuyao/dev_tools/batchnum_audit.py":
        ("读", "`for d in (\"liuyao\",\"bazi\")` 遍历两科做批次号核对，产物落自身"),
    "liuyao/dev_tools/build_use_god_rules.py":
        ("无", "只在注释里提到扁平化后的学科根"),
    "liuyao/dev_tools/check_cli_encoding.py":
        ("无", "只在 docstring 里报两科入口计数"),
    "liuyao/dev_tools/check_doc_refs.py":
        ("读", "正则里含 `bazi|liuyao` 用于解析同仓兄弟学科路径"),
    "liuyao/dev_tools/check_layer_contract.py":
        ("读", "`DISC_BY_LABEL` 两科标签映射，读两科 JSON"),
    "liuyao/dev_tools/check_raise_regression.py":
        ("执行", "`--with-bazi` 会执行 bazi 的 check.py（684 批已披露未标注，属跨科执行非写）"),
    "liuyao/dev_tools/check_source_provenance.py":
        ("读", "`MIN_FILES` 等两科计数门限"),
    "liuyao/dev_tools/check_source_readings.py":
        ("无", "只在 docstring 里说明八字对等器的口径差异"),
    "liuyao/dev_tools/check_split_ledger.py":
        ("无", "只在注释里指八字 [22] 是对应面"),
    "liuyao/dev_tools/governance_map.py":
        ("写", "治理表是跨科汇总件，给两科各落一份 docs/GOVERNANCE-MAP.json（697 批登记）"),
    "liuyao/dev_tools/readout_ledger.py":
        ("读", "读两科数据与治理表做一致性断言，只写自己的账"),
    "liuyao/dev_tools/sweep_selftests.py":
        ("执行", "`SCAN_DIRS` 含 bazi/dev_tools，会跑八字侧自检脚本（684 批已披露）"),
    "liuyao/dev_tools/version_collate.py":
        ("无", "只在 docstring 里指八字的 cross_version_collate"),
    "liuyao/dev_tools/check_edition_register.py":
        ("无", "`bazi` 只出现在 MIN_WORKS 计数表（{\"bazi\": 18, \"liuyao\": 12}）里，"
               "写调用（--emit／--selftest 临时夹具）只落本科 data/sources/edition_register.json；817 批逐行读后裁定"),
}


def candidates() -> list[str]:
    """文件级候选：含 `bazi` 字面量且有写调用的六爻侧 .py（排除 scratch）。"""
    out: list[str] = []
    for p in sorted((ROOT / "liuyao").rglob("*.py")):
        if "scratch" in p.parts:
            continue
        src = p.read_text(encoding="utf-8", errors="replace")
        if "bazi" in src and WRITE.search(src):
            out.append(p.relative_to(ROOT).as_posix())
    return out


def same_line_writes() -> list[tuple[str, int]]:
    hits: list[tuple[str, int]] = []
    for p in sorted((ROOT / "liuyao").rglob("*.py")):
        if "scratch" in p.parts:
            continue
        for i, ln in enumerate(p.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
            if "bazi" in ln and SAME_LINE_WRITE.search(ln):
                hits.append((p.relative_to(ROOT).as_posix(), i))
    return hits


def cross_writes() -> set[str]:
    spec = importlib.util.spec_from_file_location(
        "bazi_governance_map_gate", ROOT / "bazi" / "tests" / "governance_map_test.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)  # 只读模块级常量，不跑 main()
    return set(mod.CROSS_WRITES)


def check(cand: list[str], triage: dict[str, tuple[str, str]], cw: set[str],
          same: list[tuple[str, int]]) -> tuple[list[str], dict]:
    fails: list[str] = []
    info = {"candidates": len(cand), "registered": len(triage), "same_line": len(same)}
    for c in cand:
        if c not in triage:
            fails.append(f"`{c}` 是新的跨科候选（含 bazi 字面量且有写调用），未裁定——"
                         f"逐份读后登记进 TRIAGE，别让它无声地多出来")
    for f, (kind, note) in triage.items():
        if not (ROOT / f).is_file():
            fails.append(f"登记里的 `{f}` 不在盘（幽灵登记）")
        if kind not in KINDS:
            fails.append(f"`{f}` 的裁定 `{kind}` 不在四类 {KINDS} 里")
        if kind == "写" and f not in cw:
            fails.append(f"`{f}` 判为跨科写，但没进 `governance_map_test.py` 的 `CROSS_WRITES`"
                         f"（两处登记各说各话）")
        if kind != "写" and f in cw:
            fails.append(f"`{f}` 在 `CROSS_WRITES` 里判为跨科写，本表却登记为 `{kind}`")
        if not note:
            fails.append(f"`{f}` 的裁定没写理由")
    for f, i in same:
        fails.append(f"`{f}:{i}` 同一行既有 bazi 又有写调用——最笨的那种跨科写")
    if not cand:
        fails.append("六爻侧候选为空——扫描面失效（0 结果 ≠ 通过）")
    return fails, info


def main() -> int:
    cand, same, cw = candidates(), same_line_writes(), cross_writes()
    if "--selftest" in sys.argv:
        fails, info = check(cand, TRIAGE, cw, same)
        if fails:
            print("✗ 正例未过：")
            for f in fails:
                print("  ", f)
            return 1
        kinds = {}
        for kind, _n in TRIAGE.values():
            kinds[kind] = kinds.get(kind, 0) + 1
        print(f"  正例：候选 {info['candidates']} 份＝登记 {info['registered']} 份；"
              f"裁定 {kinds}；同行写 {info['same_line']} 条")
        f1, _ = check(cand + ["liuyao/dev_tools/" + "new_writer.py"], TRIAGE, cw, same)
        ok1 = any("新的跨科候选" in x for x in f1)
        bad_triage = dict(TRIAGE)
        bad_triage["liuyao/dev_tools/readout_ledger.py"] = ("写", "错判")
        f2, _ = check(cand, bad_triage, cw, same)
        ok2 = any("各说各话" in x for x in f2)
        ghost = dict(TRIAGE)
        ghost["liuyao/dev_tools/" + "gone.py"] = ("读", "幽灵")
        f3, _ = check(cand, ghost, cw, same)
        ok3 = any("幽灵登记" in x for x in f3)
        f4, _ = check(cand, TRIAGE, cw, same + [("liuyao/dev_tools/" + "__no_such_writer" + ".py", 9)])
        ok4 = any("最笨的那种跨科写" in x for x in f4)
        print(f"  负例①（新候选未登记）判红={bool(f1)}，点名={ok1}")
        print(f"  负例②（判成写却不入 CROSS_WRITES）判红={bool(f2)}，点名={ok2}")
        print(f"  负例③（幽灵登记）判红={bool(f3)}，点名={ok3}")
        print(f"  负例④（同行写）判红={bool(f4)}，点名={ok4}")
        ok = ok1 and ok2 and ok3 and ok4
        print(f"[selftest] {'√ 四个负例都判红' if ok else '× 负例自证未过'}")
        return 0 if ok else 1
    fails, info = check(cand, TRIAGE, cw, same)
    for f in fails:
        print("×", f)
    if fails:
        return 1
    kinds: dict[str, int] = {}
    for kind, _note in TRIAGE.values():
        kinds[kind] = kinds.get(kind, 0) + 1
    dist = "／".join(f"{k} {kinds.get(k, 0)}" for k in KINDS if kinds.get(k))
    print(f"√ 反向跨科面：候选 {info['candidates']} 份全部裁定在册（{dist}）；"
          f"同行字面量写 {info['same_line']} 条")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
