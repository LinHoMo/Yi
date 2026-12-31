# -*- utf-8 -*-
"""两科 core／dev_tools 里的生成物，追得到真源吗（第七百二十六批）。

`bazi/core/yishu_core/` 与 `bazi/dev_tools/` 里的共享门都是**生成物**，数量登记见 KNOWN_N：
`kernel/sync_kernel.py` 与 `devkit/sync_devkit.py` 从 `kernel/`／`devkit/shared/` 分发过来。
`[35]`／`[37]` 会按字节比对，手改必红——但红的是"字节不一致"，**不会告诉你该去哪改**。

725 批把这句话写进了 `bazi_cases.json` 自己身上。这一批把同一件事做到 31 份生成物上：
每份都能报出它的真源路径，并且盘上两处**字节一致**。门直接把"该改哪"点出来，而不是只喊"不一致"。

真源清单不写死：从 `kernel/MANIFEST.json` 与 `devkit/MANIFEST.json` 现算——manifest 是真源，
本门只按它核对产物。部分 devkit 真源在 `variants/<名>.bazi.py`（两科逻辑不同的在册分叉），
不在 `shared/<名>`，所以查找顺序是"shared 优先、variants 兜底"。

负例自证（`--selftest`，只改内存）：① 真源缺失；② 字节不一致；③ 条目数变了没登记；④ 扫描面清空。
"""
from __future__ import annotations

import hashlib
import io
import json
import sys
from pathlib import Path

if sys.stdout.encoding and sys.stdout.encoding.lower() not in ("utf-8", "utf8"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parents[2]
CORE = ROOT / "bazi" / "core" / "yishu_core"
DEV = ROOT / "bazi" / "dev_tools"

# 726 实测（按产物去重）：core 16 份（11 common ＋1 bazi_only ＋4 在册变体）、
# dev_tools 14 份（10 份 shared 直发 ＋4 份真源在 variants 的在册分叉；
# 805 批 shared 增 expected_tx_core／check_expected_transcription 两件誊抄静态门骨架与变体；
# 817 批再增 collate_editions／check_edition_register 两件版本对勘件）
# 873 批将两科既有 check_warnings_lineage 校验纳入共享分发。
# 共享内核新增 review_index.py，跟随 kernel/MANIFEST.json 分发。
KNOWN_N = {"core": 17, "dev_tools": 17}


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def mapping() -> tuple[list[tuple[str, Path, Path]], list[str]]:
    """返回 [(类, 真源, 产物)]；真源按 manifest 现算。"""
    notes: list[str] = []
    k = json.loads(io.open(ROOT / "kernel" / "MANIFEST.json", encoding="utf-8").read())
    d = json.loads(io.open(ROOT / "devkit" / "MANIFEST.json", encoding="utf-8").read())
    common = ROOT / "kernel" / "yishu_core" / "common"
    var = ROOT / "kernel" / "yishu_core" / "variants"
    rows: list[tuple[str, Path, Path]] = []
    for name in k["files"]["common"]:
        rows.append(("core", common / name, CORE / name))
    for name in k["files"].get("bazi_only") or []:
        rows.append(("core", common / name, CORE / name))
    for name in k.get("variants") or []:
        base = name[:-3]
        rows.append(("core", var / f"{base}.bazi.py", CORE / f"{base}.py"))
    sh = ROOT / "devkit" / "shared"
    dvar = sh / "variants"
    for name in d["files"]["shared"]:
        src = sh / name
        if not src.is_file():
            alt = dvar / (name[:-3] + ".bazi.py")
            if alt.is_file():
                src = alt
                notes.append(f"`{name}` 的真源是在册变体 `devkit/shared/variants/{alt.name}`")
        rows.append(("dev_tools", src, DEV / name))
    for name in d.get("variants") or []:
        base = name[:-3]
        src = dvar / f"{base}.bazi.py"
        dst = DEV / f"{base}.py"
        if not any(dst == r[2] for r in rows):
            rows.append(("dev_tools", src, dst))
    return rows, notes


def judge(rows: list, known_n=None) -> list[str]:
    known_n = KNOWN_N if known_n is None else known_n
    fails = []
    seen: set[Path] = set()
    for kind, src, dst in rows:
        if dst in seen:
            continue
        seen.add(dst)
        if not src.is_file():
            fails.append(f"`{dst.relative_to(ROOT).as_posix()}` 的真源不在盘：{src.relative_to(ROOT).as_posix()}"
                         f"——生成物无主，改了也不知道改哪里")
            continue
        if not dst.is_file():
            fails.append(f"`{dst.relative_to(ROOT).as_posix()}` 产物不在盘（真源在 "
                         f"{src.relative_to(ROOT).as_posix()}）——同步没过")
            continue
        if sha(src) != sha(dst):
            fails.append(f"`{dst.relative_to(ROOT).as_posix()}` 与真源 "
                         f"{src.relative_to(ROOT).as_posix()} 字节不一致——改真源，别改产物")
    n = {kind: sum(1 for k, _, d in rows if k == kind and d in seen) for kind in known_n}
    for kind, want in sorted(known_n.items()):
        got = n.get(kind, 0)
        if got != want:
            fails.append(f"{kind} 侧生成物数 {got} ≠ 登记 {want}——新增/消失都要同批登记")
    if not seen:
        fails.append("扫描面为空——0 结果 ≠ 通过")
    return fails


def main() -> int:
    rows, notes = mapping()

    if "--selftest" in sys.argv:
        base = judge(rows)
        if base:
            print("✗ 正例未过：")
            for f in base:
                print("  ", f)
            return 1
        print(f"  正例：{len(rows)} 条映射｜core {KNOWN_N['core']}｜dev_tools {KNOWN_N['dev_tools']}（按产物去重）")
        # 注意：注入的产物路径必须**没在清单里出现过**——否则会被 `seen` 去重掉，负例等于没测。
        missing = rows + [("core", ROOT / "kernel" / "no_such_src.py", CORE / "__no_such_out.py")]
        f1 = judge(missing)
        drift = rows[:1] + [(rows[0][0], rows[0][1], rows[1][2])]
        f2 = judge(drift)
        f3 = judge(rows, known_n={**KNOWN_N, "core": 99})
        f4 = judge([])
        ok1 = any("真源不在盘" in x for x in f1)
        ok2 = any("字节不一致" in x for x in f2)
        ok3 = any("≠ 登记" in x for x in f3)
        ok4 = any("扫描面为空" in x for x in f4)
        for label, v in (("①（真源缺失）", ok1), ("②（字节不一致）", ok2),
                          ("③（条目数变了）", ok3), ("④（扫描面清空）", ok4)):
            print(f"  负例{label}判红={v}")
        ok = all((ok1, ok2, ok3, ok4))
        print(f"[selftest] {'√ 四个负例都判红' if ok else '× 负例自证未过'}")
        return 0 if ok else 1

    fails = judge(rows)
    for f in fails:
        print("×", f)
    if fails:
        return 1
    for n in notes:
        print("  · " + n)
    print(f"√ 生成物追得到真源：{len(rows)} 条映射（core {KNOWN_N['core']}／"
          f"dev_tools {KNOWN_N['dev_tools']}，按产物去重），逐条字节一致")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
