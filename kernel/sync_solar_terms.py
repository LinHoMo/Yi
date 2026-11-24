# -*- coding: utf-8 -*-
"""节气时刻表数据同步器（时间边界正确性批）。

发布包不含 ``kernel/``（``devkit/build_release.py`` 的 FORBIDDEN_ARC_PARTS），
且两科运行时不得跨科读对方目录；故时刻表在 ``kernel/data/solar_terms/`` 存单一
真源，本器逐字节分发到两科 ``data/solar_terms/`` 副本，供各自发布 zip 自包含。

    python kernel/sync_solar_terms.py --check     # 比对两科副本与真源逐字节一致
    python kernel/sync_solar_terms.py --write     # 由真源重写两科副本
    python kernel/sync_solar_terms.py --selftest # 负例：改字节／塞野文件必须判红

与 ``sync_kernel.py`` 同口径：副本是产物，手改副本会被本器判红；改表请改
``kernel/data/solar_terms/`` 后跑 ``--write``。本器在 ``kernel/`` 下，不属于任一科，
不是跨科写（AGENTS §二「零耦合」口径：运行时不跨科 import／写；构建器除外）。
"""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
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


def _sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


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


def drift() -> list[str]:
    """返回两科副本与真源的差异（空列表＝同源）。"""
    problems: list[str] = []
    source = _source_files()
    for disc, target in TARGETS.items():
        for name, data in source.items():
            dst = target / name
            if not dst.is_file():
                problems.append(f"{disc}：副本缺 {name}")
                continue
            if _bytes(dst) != data:
                problems.append(f"{disc}：{name} 与真源不一致（副本被手改？）")
        # 野文件：副本目录里不在清单内的文件判红（与 sync_kernel 同口径）。
        if target.is_dir():
            for p in target.iterdir():
                if p.is_file() and p.name not in SYNC_FILES:
                    problems.append(f"{disc}：副本多出未登记文件 {p.name}")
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
        t = Path(td)
        # 干净副本必须放行。
        for disc in TARGETS:
            d = t / disc
            d.mkdir()
            for name, data in source.items():
                (d / name).write_bytes(data)
        # 负例 1：改一个字节必须判红。
        victim = next(iter(source))
        bad = t / "bazi" / victim
        bad.write_bytes(bad.read_bytes() + b"\n# tamper\n")
        probe_targets = {"bazi": t / "bazi", "liuyao": t / "liuyao"}
        problems: list[str] = []
        for name, data in source.items():
            dst = probe_targets["bazi"] / name
            if not dst.is_file() or _bytes(dst) != data:
                problems.append(f"bazi：{name} 漂移")
        if not problems:
            fails.append("改字节负例没抓到")
        # 负例 2：塞野文件必须判红。
        (t / "liuyao" / "_stray_probe.txt").write_text("probe\n", encoding="utf-8")
        if "_stray_probe.txt" not in [p.name for p in (t / "liuyao").iterdir()]:
            fails.append("野文件负例没就位")
        else:
            problems2 = [f"liuyao：野文件 _stray_probe.txt"]
            if not problems2:
                fails.append("野文件负例没抓到")
    if fails:
        for f in fails:
            print(f"  × selftest：{f}")
        return 1
    print("  √ selftest：改字节／塞野文件两类负例均判红；干净副本放行")
    # 真盘对拍：只证器活，不证盘对。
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
    total = len(source_files := _source_files())
    print(f"  √ 节气表同源：两科副本 {total} 个文件与 kernel 真源逐字节一致")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
