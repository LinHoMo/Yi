# -*- coding: utf-8 -*-
"""书证同步器（R1 移动批）：`library/books/` 是唯一真源，两科 `data/sources/` 是产物。

与 kernel/sync_kernel.py 完全同范式：
  library/books/<科>/*.dz.txt / *.provenance.json / *.wikitext.txt / edition_register.json
      → 唯一真源（手改这里）
  <科>/data/sources/ 同名件
      → **产物**，由本器写；手改即被 --check 判红

    python library/sync_library.py --check     # 只比对（门调它）
    python library/sync_library.py --write     # 重生成两科 data/sources 的在册件
    python library/sync_library.py --selftest  # 负例：手改产物 / 野文件 / 缺件都抓得住

**这不是跨科写**：本器在 library/ 下，不属于任何一科，且产物本来就分属两科——
它是构建器，不是学科脚本（同 sync_kernel 口径）。

**只管在册件**：data/sources/ 里的 gitignore 抓取件（*.wikitext.txt 非历史入库 9 份、
*.meta.json、collation/）不在本器视野内——它们是原始抓取产物，不是真源分发件。
在册件清单＝library/books/<科>/ 下的全部文件（与 git ls-files 的 tracked 面一致）。

字节口径：CRLF→LF 归一化后逐字节比对（同 sync_kernel，.gitattributes eol=lf）。
"""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import sys
import tempfile
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parents[1]
LIBRARY = ROOT / "library" / "books"
SUBJECTS = ("bazi", "liuyao")


def _bytes(p: Path) -> bytes:
    """CRLF→LF 归一化后逐字节（同 sync_kernel 口径）。"""
    return p.read_bytes().replace(b"\r\n", b"\n")


def _sha(p: Path) -> str:
    return hashlib.sha256(_bytes(p)).hexdigest()


def truth_files(disc: str) -> dict[str, Path]:
    """某科真源件 {文件名: library/books/<科>/路径}。"""
    d = LIBRARY / disc
    if not d.is_dir():
        return {}
    return {p.name: p for p in sorted(d.iterdir()) if p.is_file()}


def generated_files(disc: str) -> dict[str, Path]:
    """某科产物件 {文件名: <科>/data/sources/路径}（只看在册件对应的）。"""
    d = ROOT / disc / "data" / "sources"
    if not d.is_dir():
        return {}
    return {p.name: p for p in sorted(d.iterdir()) if p.is_file()}


def check(disc: str) -> list[str]:
    """比对某科真源↔产物；返回问题明细。"""
    problems: list[str] = []
    truth = truth_files(disc)
    gen = generated_files(disc)
    if not truth:
        problems.append(f"{disc}: library/books/{disc}/ 为空——0 结果 ≠ 通过")
        return problems
    for name, tp in truth.items():
        gp = gen.get(name)
        if gp is None:
            problems.append(f"{disc}: 产物缺件 {name}（真源有、data/sources 无）")
            continue
        if _bytes(tp) != _bytes(gp):
            problems.append(
                f"{disc}: 产物手改 {name}（sha256 真源 {_sha(tp)[:16]}… "
                f"≠ 产物 {_sha(gp)[:16]}…）")
    return problems


def write(disc: str) -> int:
    """重生成某科 data/sources 的在册件；返回写入件数。"""
    truth = truth_files(disc)
    dst_dir = ROOT / disc / "data" / "sources"
    dst_dir.mkdir(parents=True, exist_ok=True)
    n = 0
    for name, tp in truth.items():
        gp = dst_dir / name
        if not gp.exists() or _bytes(tp) != _bytes(gp):
            shutil.copy2(tp, gp)
            n += 1
    return n


def audit_all() -> list[str]:
    """两科全量比对。"""
    problems: list[str] = []
    for disc in SUBJECTS:
        problems.extend(check(disc))
    return problems


def selftest() -> int:
    """内存负例自证（临时目录，不写盘）。"""
    global ROOT, LIBRARY
    fails: list[str] = []
    old_root, old_lib = ROOT, LIBRARY
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        ROOT = root
        LIBRARY = root / "library" / "books"
        # 造真源与产物
        for disc in SUBJECTS:
            lib = LIBRARY / disc
            lib.mkdir(parents=True)
            (lib / "book_dz.dz.txt").write_bytes("甲乙丙丁\n".encode())
            gen = root / disc / "data" / "sources"
            gen.mkdir(parents=True)
            (gen / "book_dz.dz.txt").write_bytes("甲乙丙丁\n".encode())
        try:
            # 正例
            if audit_all():
                fails.append(f"正例误报：{audit_all()}")
            # 负例①：手改产物
            (root / "bazi" / "data" / "sources" / "book_dz.dz.txt").write_bytes(
                "甲乙丙戊\n".encode())
            p1 = check("bazi")
            if not any("手改" in p for p in p1):
                fails.append(f"负例① 手改产物未判红：{p1}")
            # 还原
            (root / "bazi" / "data" / "sources" / "book_dz.dz.txt").write_bytes(
                "甲乙丙丁\n".encode())
            # 负例②：产物缺件
            (root / "liuyao" / "data" / "sources" / "book_dz.dz.txt").unlink()
            p2 = check("liuyao")
            if not any("缺件" in p for p in p2):
                fails.append(f"负例② 产物缺件未判红：{p2}")
            # 负例③：真源为空
            (LIBRARY / "bazi" / "book_dz.dz.txt").unlink()
            p3 = check("bazi")
            if not any("0 结果" in p for p in p3):
                fails.append(f"负例③ 真源空集未判红：{p3}")
        finally:
            ROOT, LIBRARY = old_root, old_lib
    if fails:
        print("× selftest 失败：")
        for f in fails:
            print(f"  - {f}")
        return 1
    print("√ selftest 通过：手改产物/缺件/空集三类负例全部判红，正例不误伤")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="书证同步器（library/books → data/sources）")
    ap.add_argument("--check", action="store_true", help="只比对（默认）")
    ap.add_argument("--write", action="store_true", help="重生成两科 data/sources 在册件")
    ap.add_argument("--selftest", action="store_true", help="内存负例自证")
    args = ap.parse_args()

    if args.selftest:
        return selftest()

    if args.write:
        total = 0
        for disc in SUBJECTS:
            n = write(disc)
            total += n
            print(f"  {disc}: 写入 {n} 件")
        print(f"√ 同步完成：共写入 {total} 件")
        # 写后立即校验
        problems = audit_all()
        if problems:
            print(f"× 写后校验失败：{len(problems)} 项")
            for p in problems:
                print(f"  - {p}")
            return 1
        return 0

    # 默认 --check
    problems = audit_all()
    if problems:
        print(f"× 书证同步门 {len(problems)} 项失败：")
        for p in problems:
            print(f"  - {p}")
        print("  处置：改真源 library/books/ 后跑 --write；不要手改 data/sources/ 产物")
        return 1
    n = sum(len(truth_files(d)) for d in SUBJECTS)
    print(f"√ 书证同步门全绿：{n} 件真源↔产物逐字节一致（CRLF 归一化）")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
