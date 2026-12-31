# -*- coding: utf-8 -*-
"""节气时刻表数据同步器（时间边界正确性批）。

发布包不含 ``kernel/``（``devkit/build_release.py`` 的 FORBIDDEN_ARC_PARTS），
且两科运行时不得跨科读对方目录；故时刻表在 ``kernel/data/solar_terms/`` 存单一
真源，本器逐字节分发到两科 ``data/solar_terms/`` 副本，供各自发布 zip 自包含。

    python kernel/sync_solar_terms.py --check     # 比对两科副本与真源逐字节一致
    python kernel/sync_solar_terms.py --write     # 由真源重写两科副本
    python kernel/sync_solar_terms.py --selftest # 临时副本正反例与真实副本检查

与 ``sync_kernel.py`` 同口径：副本是产物，手改副本会被本器判红；改表请改
``kernel/data/solar_terms/`` 后跑 ``--write``。本器在 ``kernel/`` 下，不属于任一科，
不是跨科写（AGENTS §二「零耦合」口径：运行时不跨科 import／写；构建器除外）。
"""
from __future__ import annotations

import argparse
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "kernel" / "data" / "solar_terms"
TARGETS = {
    "bazi": ROOT / "bazi" / "data" / "solar_terms",
    "liuyao": ROOT / "liuyao" / "data" / "solar_terms",
}

#: 随表分发的文件清单（表本体 + 来源/许可/说明）。
SYNC_FILES = (
    "solar_terms_table.json",
    "README.md",
    "ATTRIBUTION.md",
    "LICENSE-sxtwl.txt",
    "LICENSE-lunar-python.txt",
)


def _bytes(p: Path) -> bytes:
    return p.read_bytes().replace(b"\r\n", b"\n")


def _source_files() -> dict[str, bytes]:
    out: dict[str, bytes] = {}
    for name in SYNC_FILES:
        src = SOURCE / name
        if not src.is_file():
            raise SystemExit(f"× 真源缺文件：{src.relative_to(ROOT)}")
        out[name] = _bytes(src)
    return out


def drift(targets: dict[str, Path] | None = None) -> list[str]:
    """返回两科副本与真源的差异（空列表＝同源）。"""
    if targets is None:
        targets = TARGETS
    problems: list[str] = []
    source = _source_files()
    for disc, target in targets.items():
        for name, data in source.items():
            dst = target / name
            if not dst.is_file():
                problems.append(f"{disc}：副本缺 {name}")
                continue
            if _bytes(dst) != data:
                problems.append(f"{disc}：{name} 与真源不一致（副本被手改？）")
        # 发布器递归收集此目录，子目录内同名文件也不在清单中。
        for p in sorted(target.rglob("*")):
            rel = p.relative_to(target).as_posix()
            if p.is_file() and rel not in source:
                problems.append(f"{disc}：副本多出未登记文件 {rel}")
    return problems


def write_targets() -> list[str]:
    actions: list[str] = []
    source = _source_files()
    for disc, target in TARGETS.items():
        target.mkdir(parents=True, exist_ok=True)
        for name, data in source.items():
            dst = target / name
            if not dst.exists() or _bytes(dst) != data:
                dst.write_bytes(data)
                actions.append(f"写入 {dst.relative_to(ROOT)}")
    return actions


def selftest() -> int:
    fails: list[str] = []
    source = _source_files()
    with tempfile.TemporaryDirectory() as td:
        targets = {disc: Path(td) / disc for disc in TARGETS}
        for d in targets.values():
            d.mkdir()
            for name, data in source.items():
                (d / name).write_bytes(data)

        def expect_one(disc: str, rel: str, reason: str) -> None:
            found = drift(targets)
            if len(found) != 1 or not all(s in found[0] for s in (disc + "：", rel, reason)):
                fails.append(f"{disc} {rel} 应报「{reason}」，实际 {found}")

        clean = drift(targets)
        if clean:
            fails.append(f"干净副本误报 {clean}")
        name = "solar_terms_table.json"
        for disc, d in targets.items():
            table = d / name
            table.unlink()
            expect_one(disc, name, "副本缺")
            table.write_bytes(source[name] + b"!")
            expect_one(disc, name, "与真源不一致")
            table.write_bytes(source[name])
            for rel in ("_stray_probe.txt", f"_extra/{name}"):
                extra = d / rel
                extra.parent.mkdir(exist_ok=True)
                extra.write_bytes(b"probe")
                expect_one(disc, rel, "多出未登记文件")
                extra.unlink()
    if fails:
        for f in fails:
            print(f"  × selftest：{f}")
        return 1
    print("  √ selftest：两科缺件、改字节、顶层及子目录额外文件均判红；干净副本放行")
    problems = drift()
    if problems:
        for p in problems:
            print(f"  × {p}")
        return 1
    print("  √ 真盘同源：两科副本与 kernel/data/solar_terms 逐字节一致")
    return 0


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description="节气时刻表数据同步器")
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--write", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    args = ap.parse_args()
    if not (args.check or args.write or args.selftest):
        ap.print_help()
        return 2

    if args.selftest:
        return selftest()

    if args.write:
        for a in write_targets():
            print(f"  · {a}")
        print("  · 两科节气表副本已重生成（手改副本会被 --check 判红）")

    problems = drift()
    if problems:
        for p in problems:
            print(f"  × {p}")
        print("  → 修法：改 kernel/data/solar_terms/ 后跑 "
              "`python kernel/sync_solar_terms.py --write`；不要直接改两科副本")
        return 1
    total = len(SYNC_FILES)
    print(f"  √ 节气表同源：两科副本 {total} 个文件与 kernel 真源逐字节一致")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
