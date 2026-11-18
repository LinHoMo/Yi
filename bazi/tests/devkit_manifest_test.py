# -*- utf-8 -*-
"""devkit 分发一致性：清单登记、真源字节、两科产物三者对齐（第六百六十八批）。

背景：`devkit/` 是门禁内核的唯一真源，`sync_devkit.py` 把共享件分发到两科 `dev_tools/`（产物，手改即被
`[37]` 判红）。但「清单说的」与「盘上的」此前只由 `sync_devkit.py --check` 自己报——本批用**独立复算**
再核一遍，不读它的结论：

  1. **结构**：`files.shared` 必须恰等于「`devkit/shared/*.py` 实存」∪「`variants` 里各变体的 stem」
     （现状 8 ＋ 4 ＝ 12：变体也登记在分发表里，实现放 `shared/variants/`——这个语义本批写清）；
     `variants` 每个键必须在 `files.shared` 内、每个键都有一份原因（`variant_reasons`），
     且每个变体在两科各有一份 `<stem>.<科>.py`；`targets` 两科齐全。
  2. **字节**：逐件复算 sha256——`shared/<f>`（普通件）或 `shared/variants/<stem>.<科>.py`（变体件）
     必须与 `<科>/dev_tools/<f>` 完全相同；任一件不同即红（产物被手改／分发漏跑）。
  3. **门号**：`gate_ids` 的键必须是 `check_*.py` 且在分发表内，两科各有一个正整数号。
  4. 计数非零（共享件 ≥ 6、变体 ≥ 2、产物比对 ≥ 16 次），防「扫了 0 个文件」式假绿。

> 门号的「号 ↔ 文件」精确对拍不在此做：两科 `check.py` 风格不同（八字是 `run([...])` 单行、六爻有成片的
> 元组表），按启发式取号会误判（本批探针实测：按「最近出现的 `[N]`」取号，八字的 `# [28]` 段里混着
> 「旧 [21] 式」的散文，直接把 `check_layer_contract` 判成 21）。精确对拍留给 `sync_devkit.py` 自己的结构性
> 判据，本门只锁「键集合合法、号是正整数、号在该科存在」。

负例自证（--selftest，只改内存）：① 篡改一件产物哈希 → 点名字节不一致；② 从 `files.shared` 删掉一个变体
名 → 点名「变体 stem 不在分发表」；③ 给某变体多塞一个不存在的科 → 点名。
"""
from __future__ import annotations

import hashlib
import json
import re
import sys
from pathlib import Path

if sys.stdout.encoding and sys.stdout.encoding.lower() not in ("utf-8", "utf8"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parents[2]
MANIFEST = ROOT / "devkit" / "MANIFEST.json"
SHARED = ROOT / "devkit" / "shared"
VARIANTS = SHARED / "variants"
DEPTS = ("bazi", "liuyao")


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def load():
    man = json.loads(MANIFEST.read_text(encoding="utf-8"))
    shared_files = sorted(p.name for p in SHARED.glob("*.py"))
    var_files = sorted(p.name for p in VARIANTS.glob("*.py")) if VARIANTS.is_dir() else []
    artifacts = {}
    for dept in DEPTS:
        d = ROOT / dept / "dev_tools"
        artifacts[dept] = {p.name: sha(p) for p in sorted(d.glob("*.py"))}
    sources = {p.name: sha(p) for p in sorted(SHARED.glob("*.py"))}
    vsrc = {}
    for p in sorted(VARIANTS.glob("*.py")):
        stem, _, dept = p.name[: -len(".py")].rpartition(".")
        vsrc[(stem + ".py", dept)] = sha(p)
    return man, shared_files, var_files, sources, vsrc, artifacts


def check(man, shared_files, var_files, sources, vsrc, artifacts) -> tuple[list[str], dict]:
    fails = []
    info = {"shared": len(shared_files), "variants": len(var_files), "compared": 0}
    if len(shared_files) < 6:
        fails.append(f"devkit/shared 只扫到 {len(shared_files)} 个 .py——0 结果 ≠ 通过")
    if len(var_files) < 2:
        fails.append(f"devkit/shared/variants 只扫到 {len(var_files)} 个 .py——0 结果 ≠ 通过")
    files_shared = set(man["files"]["shared"])
    variants = man["variants"]
    reasons = man["variant_reasons"]
    stems = {f for f in files_shared if f in variants}
    # 1 结构
    expect = set(shared_files) | {f for f in variants}
    if files_shared != expect:
        fails.append(f"files.shared 与实存不符：清单多 {sorted(files_shared - expect)}／少 "
                     f"{sorted(expect - files_shared)}")
    for f in variants:
        if f not in files_shared:
            fails.append(f"变体「{f}」没登记进 files.shared（分发表漏项）")
        if not reasons.get(f, "").strip():
            fails.append(f"变体「{f}」没有登记原因（variant_reasons 空）")
        for dept in variants[f]:
            if dept not in DEPTS:
                fails.append(f"变体「{f}」登记了不存在的科：{dept}")
            elif f not in artifacts[dept]:
                fails.append(f"变体「{f}」登记给 {dept}，但 {dept}/dev_tools 里没有这个产物")
    for dept in DEPTS:
        if man["targets"].get(dept) != f"{dept}/dev_tools":
            fails.append(f"targets.{dept} 应为 {dept}/dev_tools，实为 {man['targets'].get(dept)}")
    # 2 字节：普通件走 shared/，变体件走 variants/<stem>.<科>.py
    for f in sorted(files_shared):
        for dept in DEPTS:
            if f in artifacts.get(dept, {}):
                if f in variants:
                    src = vsrc.get((f, dept))
                    if src is None:
                        fails.append(f"{dept}/{f}：是变体件，但 shared/variants 里没有 {f[: -3]}.{dept}.py")
                        continue
                else:
                    src = sources.get(f)
                    if src is None:
                        fails.append(f"{dept}/{f}：普通件，但 devkit/shared 里没有 {f}")
                        continue
                info["compared"] += 1
                if src != artifacts[dept][f]:
                    fails.append(f"{dept}/{f}：产物与真源字节不同（手改或分发漏跑）")
            else:
                fails.append(f"{dept}/dev_tools 缺登记件：{f}")
    if info["compared"] < 16:
        fails.append(f"只比对到 {info['compared']} 组产物/真源——0 结果 ≠ 通过")
    # 3 门号
    for f, v in man["gate_ids"].items():
        if not re.fullmatch(r"check_[a-z0-9_]+\.py", f):
            fails.append(f"gate_ids 键不是 check_*.py：{f}")
        if f not in files_shared:
            fails.append(f"gate_ids 的「{f}」不在分发表 files.shared 里")
        for dept in DEPTS:
            n = v.get(dept)
            if not isinstance(n, int) or n < 1:
                fails.append(f"gate_ids[{f}][{dept}] 应为正整数号，实为 {n!r}")
    return fails, info


def selftest(man, shared_files, var_files, sources, vsrc, artifacts) -> int:
    import copy

    fails, info = check(man, shared_files, var_files, sources, vsrc, artifacts)
    if fails:
        print("✗ 正例未过，先修在盘分发")
        for f in fails:
            print("  ", f)
        return 1
    a1 = copy.deepcopy(artifacts)
    victim = sorted(man["files"]["shared"])[0]
    a1["bazi"][victim] = "0" * 64
    f1, _ = check(man, shared_files, var_files, sources, vsrc, a1)
    ok1 = any("字节不同" in x for x in f1)
    m2 = copy.deepcopy(man)
    m2["files"]["shared"].pop(0)
    f2, _ = check(m2, shared_files, var_files, sources, vsrc, artifacts)
    ok2 = any("files.shared 与实存不符" in x for x in f2)
    m3 = copy.deepcopy(man)
    first_var = sorted(m3["variants"])[0]
    m3["variants"][first_var] = list(m3["variants"][first_var]) + ["no_such_dept"]
    m3["files"]["shared"] = list(m3["files"]["shared"]) + ["__no_such__shared.py"]
    f3, _ = check(m3, shared_files, var_files, sources, vsrc, artifacts)
    ok3 = any("不存在的科" in x for x in f3)
    print(f"  负例①（篡改 {victim} 的产物哈希）判红={bool(f1)}，点名字节不同={ok1}")
    print(f"  负例②（从 files.shared 删一项）判红={bool(f2)}，点名清单与实存不符={ok2}")
    print(f"  负例③（变体登记一个不存在的科）判红={bool(f3)}，点名不存在的科={ok3}")
    ok = ok1 and ok2 and ok3
    print(f"[selftest] {'√ 三个负例都判红：' if ok else '× 负例自证未过：'}"
          f"共享 {info['shared']}＋变体 {info['variants']}、比对 {info['compared']} 组")
    return 0 if ok else 1


def main() -> int:
    man, shared_files, var_files, sources, vsrc, artifacts = load()
    if "--selftest" in sys.argv:
        return selftest(man, shared_files, var_files, sources, vsrc, artifacts)
    fails, info = check(man, shared_files, var_files, sources, vsrc, artifacts)
    for f in fails:
        print("×", f)
    if fails:
        return 1
    print(f"√ devkit 分发一致：分发表 {len(man['files']['shared'])} 件 ＝ 实存 {info['shared']} ＋ 变体 "
          f"{info['variants']}；两科各 {len(man['files']['shared'])} 件产物与真源 sha256 全同"
          f"（共 {info['compared']} 组比对）；{len(man['gate_ids'])} 个共享门号登记合法")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
