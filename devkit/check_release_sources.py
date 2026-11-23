# -*- coding: utf-8 -*-
"""发布包受保护书源与本机路径扫描门（L2 发布面 · P1）。

背景：`docs/SOURCE-LICENSES.md` 登记 40 份书证转录本（unknown 29 份殆知阁志愿
转录本、declared 11 份维基文库 CC BY-SA 转录本）。两类原文都不随公开包分发：
unknown 在上游授权核定前不得对外分发；declared 原文同样不附进包（包内只留机械表
与回验指针，核对原文回 L1 真源或上游页面）。

判据（扫描对象：`dist/` 两个技能包 zip；zip 缺失时回退解压目录）：

  1. **受保护书源三信号**，任一命中即判红并点名：
     - 文件名：包内 arc basename 命中登记 `source_file` / provenance 文件名；
     - 哈希：包内件 sha256 命中登记原文（在盘字节哈希，或 provenance `sha256` 回退）；
     - 片段：包内文本归一化正文含登记原文前 40 字片段。
  2. **包内卫生面**：arc 路径段不得出现工程型目录（scratch/workspace/dist/logs/
     tests/dev_tools/eval/docs/devkit/kernel/cache）；文本不得含本机家目录、
     AppData、盘符绝对路径。

清单来源：`docs/SOURCE-LICENSES.md` 的 ```source-licenses-json 机读块（与
`devkit/check_source_licenses.py` 同一登记面）；规则实现复用 `build_release.py`
的纯函数，构建期与门禁期同一套判据。

用法：

    python devkit/check_release_sources.py             # 扫 dist 包，命中 rc=1
    python devkit/check_release_sources.py --selftest # 内存负例自证（不写盘、不留夹具）
    python devkit/check_release_sources.py --help

退出码：全绿 0；任一命中 1；参数/用法错误 2。
"""
from __future__ import annotations

import argparse
import json
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "devkit"))

import build_release as br  # noqa: E402

DIST = ROOT / "dist"
SUBJECTS = ("bazi", "liuyao")


def _force_utf8_stdio() -> None:
    """中文 CLI 编码守卫（AGENTS §四.9）：cp936 控制台下交出可读 UTF-8。"""
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if hasattr(sys.stderr, "reconfigure"):
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")


def package_records(dist_dir: Path) -> tuple[list[dict], list[str]]:
    """装载包内记录（zip 优先；zip 缺失回退解压目录）。返回 (records, 备注)。"""
    records: list[dict] = []
    notes: list[str] = []
    for disc in SUBJECTS:
        zip_path = dist_dir / f"{disc}-skill.zip"
        if zip_path.is_file():
            with zipfile.ZipFile(zip_path) as zf:
                for name in zf.namelist():
                    if name.endswith("/"):
                        continue
                    records.append({
                        "path": name.split("/", 1)[-1],
                        "arc": name,
                        "data": zf.read(name),
                    })
            continue
        pkg_dir = dist_dir / f"{disc}-skill"
        if pkg_dir.is_dir():
            for p in sorted(pkg_dir.rglob("*")):
                if p.is_file():
                    records.append({
                        "path": p.relative_to(pkg_dir).as_posix(),
                        "arc": f"{disc}-skill/{p.relative_to(pkg_dir).as_posix()}",
                        "data": p.read_bytes(),
                    })
        else:
            notes.append(f"{disc}：zip 与解压目录均不存在，跳过")
    return records, notes


def scan_dist(dist_dir: Path) -> tuple[list[str], dict[str, object]]:
    """扫发布面；返回 (问题明细, 统计)。"""
    registry_records, reg_problems = br.load_license_registry()
    problems: list[str] = list(reg_problems)
    protected, prot_problems = br.build_protected_sources(registry_records)
    problems.extend(prot_problems)

    records, notes = package_records(dist_dir)
    if not records:
        problems.append("扫描面为空：dist 包内 0 个文件——0 结果 ≠ 通过，先确认构建是否完成")

    problems.extend(br.scan_protected_sources(records, protected))
    problems.extend(br.scan_package_hygiene(records))

    stats: dict[str, object] = {
        "package_files": len(records),
        "protected": len(protected),
        "unknown": sum(p["status"] == "unknown" for p in protected),
        "declared": sum(p["status"] == "declared" for p in protected),
        "notes": notes,
    }
    return problems, stats


# ---------------------------------------------------------------------------
# selftest：内存负例自证（不写盘、不留夹具）
# ---------------------------------------------------------------------------

def selftest() -> int:
    fails: list[str] = []

    # 正例前提：登记表在册 40 份，真实打包清单（bazi 收集件）0 命中。
    registry_records, reg_problems = br.load_license_registry()
    if reg_problems:
        fails.append(f"正例前提失效：登记表读不动：{reg_problems[:1]}")
    protected, prot_problems = br.build_protected_sources(registry_records)
    if prot_problems:
        fails.append(f"正例前提失效：{prot_problems[:1]}")
    if len(protected) != 40:
        fails.append(f"正例前提失效：受保护书源登记 {len(protected)} 份（应为 40）")

    base_records = br.collect_subject("bazi")
    if not base_records:
        fails.append("正例前提失效：bazi 打包清单为空（路径解析错了？）")
    else:
        if br.scan_protected_sources(base_records, protected):
            fails.append("正例假阳性：真实打包清单命中受保护书源信号")
        if br.scan_package_hygiene(base_records):
            fails.append("正例假阳性：真实打包清单命中包内卫生面")

    victim = next((p for p in protected if p["sha256"]), None)

    # 负例①：在册书源文件名混入 → 文件名信号判红并点名。
    if victim is not None:
        inj = base_records + [{
            "path": f"bazi/data/sources/{victim['basename']}",
            "arc": f"bazi-skill/data/sources/{victim['basename']}",
            "data": b"probe",
        }]
        p1 = br.scan_protected_sources(inj, protected)
        if not any("文件名" in x and victim["source_file"] in x for x in p1):
            fails.append("负例①：受保护书源文件名混入未被判红")
        else:
            print(f"负例①判红=True：{p1[0]}")

        # 负例②：与在册原文逐字节相同的件混入 → 哈希信号判红。
        victim_disk = ROOT / victim["disc"] / victim["source_file"]
        inj = base_records + [{
            "path": "bazi/data/rules/probe.json",
            "arc": "bazi-skill/data/rules/probe.json",
            "data": victim_disk.read_bytes(),
        }]
        p2 = br.scan_protected_sources(inj, protected)
        if not any("哈希" in x for x in p2):
            fails.append("负例②：受保护书源原文哈希混入未被判红")
        else:
            print(f"负例②判红=True：{p2[0]}")

    # 负例③：文本包裹在册原文片段 → 片段信号判红。
    frag_victim = next((p for p in protected if p["fragment"]), None)
    if frag_victim is not None:
        inj = base_records + [{
            "path": "bazi/references/probe.md",
            "arc": "bazi-skill/references/probe.md",
            "data": ("前缀" + frag_victim["fragment"] + "后缀").encode("utf-8"),
        }]
        p3 = br.scan_protected_sources(inj, protected)
        if not any("片段" in x for x in p3):
            fails.append("负例③：受保护书源正文片段混入未被判红")
        else:
            print(f"负例③判红=True：{p3[0]}")

    # 负例④：工程目录段条目 + 本机家目录/AppData 文本 → 卫生面判红。
    inj = base_records + [
        {"path": "bazi/scratch/probe.txt", "arc": "bazi-skill/scratch/probe.txt",
         "data": b"probe"},
        {"path": "bazi/references/probe.md", "arc": "bazi-skill/references/probe.md",
         "data": r"见 C:\Users\probe\AppData\Local\probe".encode("utf-8")},
    ]
    p4 = br.scan_package_hygiene(inj)
    if len(p4) < 2:
        fails.append(f"负例④：工程目录段/本机路径混入未全被判红：{p4}")
    else:
        print(f"负例④判红=True：工程目录段与本机路径被拦截：{p4[0]}；{p4[1]}")

    if fails:
        for f in fails:
            print(f"× selftest：{f}")
        return 1

    # 负例之后再跑一次真盘：只证「器是活的」不证「盘是对的」。
    real_problems, stats = scan_dist(DIST)
    if real_problems:
        for p in real_problems:
            print(f"× 真盘：{p}")
        return 1
    print(f"√ selftest：四条内存负例（文件名／哈希／片段／工程目录段与本机路径）全部判红；"
          f"真盘发布面全绿（包内 {stats['package_files']} 件，受保护 {stats['protected']}："
          f"unknown {stats['unknown']} / declared {stats['declared']}）")
    return 0


def main() -> int:
    _force_utf8_stdio()
    ap = argparse.ArgumentParser(description="发布包受保护书源与本机路径扫描门（L2）")
    ap.add_argument("--selftest", action="store_true",
                    help="内存负例自证，不写盘、不留夹具")
    ap.add_argument("--dist", default=str(DIST),
                    help="待扫发布面目录（默认 dist/；负例自证可指向临时副本）")
    args = ap.parse_args()

    if args.selftest:
        return selftest()

    problems, stats = scan_dist(Path(args.dist))
    print(f"扫描面：{Path(args.dist).as_posix()} 包内 {stats['package_files']} 件；"
          f"受保护书源 {stats['protected']} 份"
          f"（unknown {stats['unknown']} / declared {stats['declared']}）")
    for note in stats["notes"]:
        print(f"  NOTE {note}")
    if problems:
        for p in problems:
            print(f"× {p}")
        print(f"× 发布包书源/卫生扫描未通过：{len(problems)} 条问题")
        return 1
    print("√ 发布包扫描全绿：无 unknown/declared 转录本原文混入；无工程型目录段；"
          "包内文本无本机家目录/AppData/盘符绝对路径")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
