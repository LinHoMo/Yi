# -*- coding: utf-8 -*-
"""书证转录本许可登记门（第八百零一批 · P1-G13）。

背景：审计 §9.2 实测 39 份 provenance 里 37 份无显式 license 字段，维基文库转录未标
CC BY-SA 版本，殆知阁转录本上游授权状态未登记。本门把「书证转录本授权状态」从散文
注记变成机器可对拍的登记表：`docs/SOURCE-LICENSES.md` 的 `source-licenses-json`
代码块是唯一登记面，在盘 provenance 集合是对照面。

判据（纯函数 `audit`，内存可测；不读案例/expected/评分口径）：

  1. **一源一行**：两科 `data/sources/*.provenance.json` 的每份 provenance，在登记表
     有且仅有一行（按 provenance 相对路径配对）；多一行（登记了盘上不存在的源）或缺一行
     都判红；同一 provenance 在表内重复登记判红。
  2. **declared 齐备**：`license_status=declared` 的行必须有非空 `license` 与 `url`
     （许可证标识 + 条款链接）。
  3. **unknown 带说明**：`license_status=unknown` 的行必须有非空 `note`，写明缺什么
     材料才能判定；`license` 留空。
  4. **同源字段**：登记表行的 `source_file` 必须与对应 provenance 的 `source_file`
     一致（防两张表抄串）。
  5. **状态枚举**：`license_status` 只允许 `declared` / `unknown`；其余取值判红。

口径纪律：`unknown` 属正常登记状态（上游授权条款未核到），**不得**为了让门变绿把
未核到的源填成 `declared`；门只校验登记面自洽，不替上游许可证表态。

用法：

    python devkit/check_source_licenses.py
    python devkit/check_source_licenses.py --selftest

退出码：全绿 0；任一判据失败 1；参数/用法错误 2。
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import tempfile
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parents[1]
REGISTRY = ROOT / "docs" / "SOURCE-LICENSES.md"
SUBJECTS = ("bazi", "liuyao")
VALID_STATUS = {"declared", "unknown"}
BLOCK_RE = re.compile(
    r"```source-licenses-json\s*\n(.*?)```", re.S)


# ---------------------------------------------------------------------------
# 对照面：在盘 provenance 集合
# ---------------------------------------------------------------------------

def scan_provenance(root: Path) -> dict[str, dict]:
    """扫描两科 provenance；返回 {provenance_rel: {disc, source_file}}。"""
    out: dict[str, dict] = {}
    for disc in SUBJECTS:
        prov_dir = root / disc / "data" / "sources"
        if not prov_dir.is_dir():
            continue
        for pv in sorted(prov_dir.glob("*.provenance.json")):
            rel = pv.relative_to(root).as_posix()
            try:
                data = json.loads(pv.read_text(encoding="utf-8"))
            except json.JSONDecodeError as exc:
                out[rel] = {"disc": disc, "source_file": None, "parse_error": str(exc)}
                continue
            out[rel] = {"disc": disc, "source_file": data.get("source_file") or None}
    return out


# ---------------------------------------------------------------------------
# 登记面：解析 docs/SOURCE-LICENSES.md 的 JSON 块
# ---------------------------------------------------------------------------

def parse_registry(md_text: str) -> tuple[list[dict], list[str]]:
    """解析 JSON 代码块；返回 (records, 解析问题)。"""
    problems: list[str] = []
    m = BLOCK_RE.search(md_text)
    if not m:
        return [], ["docs/SOURCE-LICENSES.md 找不到 ```source-licenses-json 代码块"]
    try:
        payload = json.loads(m.group(1))
    except json.JSONDecodeError as exc:
        return [], [f"登记 JSON 块解析失败：{exc}"]
    records = payload.get("records")
    if not isinstance(records, list):
        return [], ["登记 JSON 块缺 `records` 数组"]
    return records, problems


def audit(sources: dict[str, dict], records: list[dict]) -> list[str]:
    """纯函数：对照面 ↔ 登记面对拍；返回问题明细。"""
    problems: list[str] = []

    if not sources:
        problems.append("扫描到 0 份 provenance——0 结果 ≠ 通过，先确认路径没挪动")

    by_prov: dict[str, dict] = {}
    seen_dupes: set[str] = set()
    for rec in records:
        prov = str(rec.get("provenance") or "").strip()
        if not prov:
            problems.append("登记表有缺 `provenance` 字段的行")
            continue
        if prov in by_prov:
            if prov not in seen_dupes:
                problems.append(f"登记表重复登记：{prov}（一源一行，出现多次）")
                seen_dupes.add(prov)
            continue
        by_prov[prov] = rec

    # 1. 盘上每份 provenance 必须在表内恰好一行。
    for prov, meta in sorted(sources.items()):
        if meta.get("parse_error"):
            problems.append(f"{prov}：provenance JSON 解析失败（{meta['parse_error']}）")
            continue
        if prov not in by_prov:
            problems.append(f"漏登记：{prov} 在登记表无对应行")
            continue
        rec = by_prov[prov]
        # 4. source_file 同源一致。
        reg_sf = str(rec.get("source_file") or "").strip()
        if reg_sf != (meta["source_file"] or ""):
            problems.append(f"{prov}：登记表 source_file={reg_sf!r} 与 provenance "
                            f"source_file={meta['source_file']!r} 不一致")

    # 2. 表内不得有盘上不存在的源（多登记行）。
    for prov in sorted(by_prov):
        if prov not in sources:
            problems.append(f"多登记：登记表行 {prov} 在盘上无对应 provenance")

    # 5. 状态枚举 + 2/3. 字段齐备性。
    for prov, rec in sorted(by_prov.items()):
        status = str(rec.get("license_status") or "").strip()
        if status not in VALID_STATUS:
            problems.append(f"{prov}：license_status={status!r} 非法（应为 declared/unknown）")
            continue
        if status == "declared":
            if not str(rec.get("license") or "").strip():
                problems.append(f"{prov}：declared 行缺 `license`（许可证标识必填）")
            if not str(rec.get("url") or "").strip():
                problems.append(f"{prov}：declared 行缺 `url`（许可证条款链接必填）")
        else:
            if str(rec.get("license") or "").strip():
                problems.append(f"{prov}：unknown 行不应填 `license`（留空，待上游核定）")
            if not str(rec.get("note") or "").strip():
                problems.append(f"{prov}：unknown 行缺 `note`（须写明缺什么材料才能判定）")
    return problems


# ---------------------------------------------------------------------------
# selftest：内存负例自证（不写盘、不留夹具）
# ---------------------------------------------------------------------------

def _mem_sources() -> dict[str, dict]:
    return {
        "bazi/data/sources/a.provenance.json":
            {"disc": "bazi", "source_file": "data/sources/a.txt"},
        "liuyao/data/sources/b.provenance.json":
            {"disc": "liuyao", "source_file": "data/sources/b.txt"},
    }


def _rec(prov: str, sf: str, status: str, **over) -> dict:
    base = {
        "source_file": sf,
        "provenance": prov,
        "disc": prov.split("/", 1)[0],
        "upstream_work": "《夹具》",
        "repo_path": "",
        "url": "",
        "license_status": status,
        "license": "",
        "note": "",
    }
    base.update(over)
    return base


def selftest() -> int:
    fails: list[str] = []
    sources = _mem_sources()

    # 正例：两行齐备，declared/unknown 字段齐全 → 不判红。
    good = [
        _rec("bazi/data/sources/a.provenance.json", "data/sources/a.txt", "declared",
             license="CC BY-SA 4.0", url="https://creativecommons.org/licenses/by-sa/4.0/deed.zh",
             note="站点页头标注。"),
        _rec("liuyao/data/sources/b.provenance.json", "data/sources/b.txt", "unknown",
             note="上游无 LICENSE；需上游授权条款或公有领域整理声明。"),
    ]
    base = audit(sources, good)
    if base:
        fails.append(f"正例失效：合规登记被报红 {base[:2]}")
    else:
        print("正例判绿=True：两行齐备（declared 有 license+url；unknown 有 note）")

    cases = [
        ("负例①：漏登记源（provenance 无行）", "漏登记",
         [good[1]]),
        ("负例②：declared 缺 license", "缺 `license`",
         [good[0].copy() | {"license": ""}, good[1]]),
        ("负例③：declared 缺 url", "缺 `url`",
         [good[0].copy() | {"url": ""}, good[1]]),
        ("负例④：unknown 缺 note", "缺 `note`",
         [good[0], good[1].copy() | {"note": ""}]),
        ("负例⑤：重复行（同一 provenance 登记两次）", "重复登记",
         [good[0], good[1], good[1].copy()]),
        ("负例⑥：多登记行（表内有源，盘上无 provenance）", "多登记",
         [good[0], good[1],
          _rec("bazi/data/sources/nope.provenance.json", "data/sources/nope.txt",
               "unknown", note="x")]),
        ("负例⑦：source_file 与 provenance 抄串", "不一致",
         [good[0].copy() | {"source_file": "data/sources/wrong.txt"}, good[1]]),
        ("负例⑧：非法 license_status", "license_status",
         [good[0].copy() | {"license_status": "MIT"}, good[1]]),
    ]
    for label, expect, records in cases:
        problems = audit(sources, records)
        ok = any(expect in p for p in problems)
        if not ok:
            fails.append(f"{label}：未报出「{expect}」：{problems[:2]}")
        print(f"  {'√' if ok else '×'} {label}" + ("" if ok else f"（{problems[:1]}）"))

    # 0 结果兜底：扫描面清空必须判红。
    empty = audit({}, good)
    if not any("0 份 provenance" in p for p in empty):
        fails.append("负例⑨：0 份 provenance 未被判红")
    else:
        print("  √ 负例⑨判红=True：扫描面 0 份被拦截")

    if fails:
        for f in fails:
            print(f"× selftest：{f}")
        return 1
    print("√ selftest：九条内存负例全部判红；正例合规登记不被误报")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="书证转录本许可登记门（P1-G13）")
    ap.add_argument("--selftest", action="store_true",
                    help="内存负例自证，不写盘、不留夹具")
    args = ap.parse_args()

    sources = scan_provenance(ROOT)
    if not REGISTRY.is_file():
        print(f"× 登记文件不存在：{REGISTRY.relative_to(ROOT).as_posix()}")
        return 1
    records, parse_problems = parse_registry(REGISTRY.read_text(encoding="utf-8"))
    problems = list(parse_problems)
    problems.extend(audit(sources, records))

    n_decl = sum(1 for r in records if r.get("license_status") == "declared")
    n_unk = sum(1 for r in records if r.get("license_status") == "unknown")

    if problems:
        print(f"\n失败 {len(problems)} 项：")
        for p in problems:
            print(f"  × {p}")
        return 1

    print(f"√ 书证许可登记：{len(sources)} 份 provenance 一源一行；"
          f"declared {n_decl} / unknown {n_unk}；字段齐备性与同源字段相符")

    if args.selftest:
        return selftest()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
