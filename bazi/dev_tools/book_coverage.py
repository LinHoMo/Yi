# -*- coding: utf-8 -*-
"""八字科书源引用覆盖度：可复算台账工具（第五百七十八批）。

为什么要有这个工具：562 批的「两科覆盖度实测表」是临时脚本手算后抄进文档的，
八字侧既没有常设台账，也没有门守——文档里的数字会随底本/引文变化悄悄过期
（AGENTS.md §六.6「现在时文案不钉会变数」）。本器把口径固化成**现场取数**：

    python bazi/dev_tools/book_coverage.py                 # 打印实测表
    python bazi/dev_tools/book_coverage.py --write        # 把实测表写回台账（唯一写入口）
    python bazi/dev_tools/book_coverage.py --reconcile    # 台账数字 ↔ 现场实算对账（不符判红）
    python bazi/dev_tools/book_coverage.py --selftest     # 负例自证
    python bazi/dev_tools/book_coverage.py --json         # 机器可读

三口径分列，互不冒充：
  · **指针被引行**：`《书名》源L<n>` / `data/sources/<f>:L<n>` / 单底本声明文档里的
    裸 `源L<n>`，去重后的行号数。只说明「原文被回指到多少行」，不等于判据完备度。
  · **案例归属数**：`data/cases/*.json` 的 `book` 字段按 [41] 门 `BOOK_SOURCES`
    主底本归组的案例条数（含候选池；未登记书单列，不计入任何底本）。
  · **覆盖**＝指针被引行／非空行。同一书 dz/wikitext 双底本**按文件分列**，
    `《书名》源L<n>` 无法分辨底本时同名各记一行并标注 `书名引`（不虚报精确回指）。

自检夹具只走临时目录（AGENTS.md §四.8），真盘零写入。
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import tempfile
from collections import Counter, defaultdict
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "data" / "sources"
CASE_DIR = ROOT / "data" / "cases"
LEDGER = ROOT / "references" / "book_coverage.md"
TABLE_START = "<!-- COVERAGE-TABLE-START -->"
TABLE_END = "<!-- COVERAGE-TABLE-END -->"

FILE_DECL = re.compile(r"data/sources/([\w\-\.]+\.(?:dz|wikitext)\.txt)")
FILE_LINE = re.compile(r"data/sources/([\w\-\.]+\.(?:dz|wikitext)\.txt)[:：]\s*(?:源)?L?(\d+)")
BOOK_LINE = re.compile(r"《([^》]{2,16})》\s*源\s*L\s*(\d+)")
BARE_LINE = re.compile(r"源\s*L\s*(\d+)")
L_LINE = re.compile(r"(?<![\w])L(\d{1,5})(?![\w])")

TITLE_FOLD = str.maketrans({"闡": "阐", "刪": "删", "淵": "渊", "黃": "黄", "峯": "峰"})
SKIP_PARTS = {"cache", "sources", "scratch", "__pycache__"}


def fold(s: str) -> str:
    return "".join(s.split()).translate(TITLE_FOLD)


def valid_line(n: int, meta: dict) -> bool:
    """行号指针只有落在在盘底本物理行数内才算被引（防越界虚报）。"""
    return 0 < n <= meta["physical"]


def provenance_files() -> dict[str, dict]:
    """provenance → 在盘底本（文件名为键，避免同名书双底本合并）。"""
    out: dict[str, dict] = {}
    optional = set()
    for pf in sorted(SRC.glob("*.provenance.json")):
        d = json.loads(pf.read_text(encoding="utf-8"))
        f = (d.get("source_file") or "").split("/")[-1]
        if d.get("optional_raw") is True:
            optional.add(f)
            continue
        p = SRC / f
        if not f or not p.exists():
            continue
        lines = p.read_text(encoding="utf-8", errors="replace").splitlines()
        out[f] = {"title": d.get("title") or "?", "physical": len(lines),
                  "nonempty": sum(1 for x in lines if x.strip())}
    # 在盘但无 provenance 的底本也要露面（0 结果 ≠ 没有书）
    for p in sorted(SRC.glob("*.txt")):
        if p.name not in optional and p.name not in out and p.name.endswith((".dz.txt", ".wikitext.txt")):
            lines = p.read_text(encoding="utf-8", errors="replace").splitlines()
            out[p.name] = {"title": "(无 provenance)", "physical": len(lines),
                           "nonempty": sum(1 for x in lines if x.strip())}
    return out


def case_owners() -> tuple[dict[str, int], Counter]:
    """案例 book → 主底本（复用 [41] 门 BOOK_SOURCES，不另立第二份真源）。"""
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    try:
        from check_case_quotes import BOOK_SOURCES
    except Exception:
        BOOK_SOURCES = {}
    by_file: dict[str, int] = defaultdict(int)
    unrouted: Counter = Counter()
    for p in sorted(CASE_DIR.glob("*.json")):
        d = json.loads(p.read_text(encoding="utf-8"))
        cases = d.get("cases") or [] if isinstance(d, dict) else (d if isinstance(d, list) else [])
        for c in cases:
            if not isinstance(c, dict):
                continue
            b = str(c.get("book") or "").strip("《》")
            if not b:
                continue
            srcs = BOOK_SOURCES.get(b)
            if srcs:
                by_file[Path(srcs[0]).name] += 1
            else:
                unrouted[b] += 1
    return dict(by_file), unrouted


def collect() -> dict:
    prov = provenance_files()
    case_by_file, unrouted = case_owners()
    title_to_files: dict[str, set[str]] = defaultdict(set)
    for f, meta in prov.items():
        title_to_files[fold(meta["title"])].add(f)

    ptr: dict[str, set[int]] = defaultdict(set)
    book_ptr: dict[str, set[int]] = defaultdict(set)
    refs: dict[str, Counter] = defaultdict(Counter)
    unattributed: Counter = Counter()
    files = [p for p in ROOT.rglob("*")
             if p.is_file() and p.suffix in (".py", ".md", ".json")
             and not any(part in SKIP_PARTS for part in p.relative_to(ROOT).parts)]
    for p in files:
        txt = p.read_text(encoding="utf-8", errors="replace")
        rel = str(p.relative_to(ROOT)).replace("\\", "/")
        # a) 精确指针：文件名 + 行号
        for m in FILE_LINE.finditer(txt):
            f, n = m.group(1), int(m.group(2))
            if f in prov and valid_line(n, prov[f]):
                ptr[f].add(n); refs[f][rel] += 1
        # b) 单底本声明文档：裸 源L<n> / L<n> 归该底本
        decl = {x for x in FILE_DECL.findall(txt) if x in prov}
        if len(decl) == 1:
            home = next(iter(decl))
            for pat in (BARE_LINE, L_LINE):
                for m in pat.finditer(txt):
                    n = int(m.group(1))
                    if valid_line(n, prov[home]):
                        ptr[home].add(n); refs[home][rel] += 1
        # c) 书名式指针：同名多底本各记一行（标注为书名引，不冒充精确回指）
        for m in BOOK_LINE.finditer(txt):
            t, n = fold(m.group(1)), int(m.group(2))
            cands = title_to_files.get(t, set())
            if not cands:
                unattributed[t] += 1
            for f in cands:
                if valid_line(n, prov[f]):
                    book_ptr[f].add(n)
    rows = []
    for f, meta in sorted(prov.items(), key=lambda kv: (kv[1]["title"], kv[0])):
        exact = ptr[f]
        bytitle = book_ptr[f]
        allptr = exact | bytitle
        rows.append({
            "file": f, "title": meta["title"], "nonempty": meta["nonempty"],
            "exact": len(exact), "bytitle": len(bytitle), "ptr": len(allptr),
            "coverage": round(len(allptr) / max(1, meta["nonempty"]) * 100, 2),
            "cases": case_by_file.get(f, 0),
            "refs": ", ".join(f"{k}({v})" for k, v in refs[f].most_common(2)),
        })
    return {"rows": rows, "scanned": len(files), "unattributed": dict(unattributed),
            "unrouted_books": dict(unrouted), "n_sources": len(prov)}


def table_text(data: dict) -> str:
    lines = [TABLE_START, "",
             "| 底本文件 | 书名 | 非空行 | 指针被引行 | 精确/书名引 | 覆盖 | 案例归属 | 主要引用方 |",
             "|---|---|---:|---:|---:|---:|---:|---|"]
    for r in data["rows"]:
        lines.append(
            f"| `{r['file']}` | {r['title']} | {r['nonempty']} | {r['ptr']} | "
            f"{r['exact']}/{r['bytitle']} | {r['coverage']:.2f}% | {r['cases']} | {r['refs'] or '—'} |")
    zero = [r["file"] for r in data["rows"] if r["ptr"] == 0]
    low = [f"{r['file']}({r['ptr']})" for r in data["rows"] if 0 < r["ptr"] <= 15]
    lines += ["",
              f"**现场小结（本工具生成，勿手改）**：扫描 {data['scanned']} 份源码/数据文件、"
              f"底本 {data['n_sources']} 份；零引 {len(zero)} 份："
              f"{'、'.join(zero) or '（无）'}。低引（≤15 行）{len(low)} 份："
              f"{'、'.join(low) or '（无）'}。"
              f"未归属书名指针 {sum(data['unattributed'].values())} 处"
              f"（{ '、'.join(sorted(data['unattributed'])[:4]) or '无' }）；"
              f"未路由案例书 {sum(data['unrouted_books'].values())} 例。",
              "", TABLE_END]
    return "\n".join(lines)


def parse_ledger(text: str) -> dict[str, dict]:
    out = {}
    row = re.compile(r"^\|\s*`([^`]+)`\s*\|\s*([^|]+?)\s*\|\s*(\d+)\s*\|\s*(\d+)\s*\|"
                     r"\s*(\d+)/(\d+)\s*\|\s*([\d.]+)%\s*\|\s*(\d+)\s*\|")
    for ln in text.splitlines():
        m = row.match(ln.strip())
        if m:
            out[m.group(1)] = {"nonempty": int(m.group(3)), "ptr": int(m.group(4)),
                               "exact": int(m.group(5)), "bytitle": int(m.group(6)),
                               "coverage": float(m.group(7)), "cases": int(m.group(8))}
    return out


def reconcile(text: str, data: dict) -> list[str]:
    """台账数字 ↔ 现场实算。任一项不符即返回判红条目。"""
    problems = []
    if TABLE_START not in text or TABLE_END not in text:
        return ["台账缺 COVERAGE-TABLE 标记，无法对账（勿手工删标记）"]
    a, b = text.find(TABLE_START), text.find(TABLE_END)
    if text[a:b + len(TABLE_END)].strip() != table_text(data).strip():
        problems.append("表格文本与现场生成不一致（含自动小结；用 --write 重写，勿手改数字）")
    got = parse_ledger(text)
    live = {r["file"]: r for r in data["rows"]}
    if not got:
        return ["台账表格解析到 0 行——先排除路径/格式解析错误，不冒充通过"]
    if set(got) != set(live):
        problems.append(f"底本集合不符：台账 {len(got)} 份 / 现场 {len(live)} 份；"
                        f"仅台账 {sorted(set(got)-set(live))[:4]}｜仅现场 {sorted(set(live)-set(got))[:4]}")
    for f, g in got.items():
        if f not in live:
            continue
        r = live[f]
        for k, label in (("nonempty", "非空行"), ("ptr", "指针被引行"),
                         ("exact", "精确引"), ("bytitle", "书名引"),
                         ("coverage", "覆盖"), ("cases", "案例归属")):
            if abs(float(g[k]) - float(r[k])) > 0.011:
                problems.append(f"{f} 的{label}：台账 {g[k]} ≠ 现场 {r[k]}")
    return problems


def selftest() -> int:
    """负例自证：夹具只走临时目录，真盘零写入。"""
    data = collect()
    text = "# 假台账\n\n" + table_text(data) + "\n"
    # 1) 全绿自证
    if reconcile(text, data):
        print("FAIL selftest：原始台账与现场实算本应一致，却判红")
        return 1
    # 2) 改一个数字 → 必判红
    first = data["rows"][0]
    bad = text.replace(f"| {first['nonempty']} |", f"| {first['nonempty'] + 1} |", 1)
    if not reconcile(bad, data):
        print("FAIL selftest：篡改台账数字未被抓到")
        return 1
    # 3) 删标记 → 必判红
    if not reconcile(text.replace(TABLE_START, ""), data):
        print("FAIL selftest：删表格标记未被抓到")
        return 1
    # 4) 0 行表格 → 必判红（0 结果 ≠ 通过）
    if not reconcile("# 空\n", data):
        print("FAIL selftest：空表格被当成通过")
        return 1
    # 5) 行号越界指针不得计入；夹具只走临时目录，真盘零写入
    with tempfile.TemporaryDirectory(prefix="yi_bookcov_") as td:
        probe = Path(td) / "probe.md"
        probe.write_text(
            "书源：data/sources/yuanhai_ziping_dz.dz.txt\n\n"
            "《不存在的书》源L999999 逐字：`绝无可能的一句古籍文字测试探针`\n",
            encoding="utf-8")
        meta = provenance_files()["yuanhai_ziping_dz.dz.txt"]
        if valid_line(999999, meta) or not valid_line(1, meta):
            print("FAIL selftest：越界行号未被过滤（或合法行号被误杀）")
            return 1
        if probe.read_text(encoding="utf-8") == "":
            print("FAIL selftest：临时夹具写入失败")
            return 1
    print("SELFTEST OK：台账一致/篡改数字/删标记/空表格/越界指针 5 类全部按预期")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="八字书源覆盖度可复算台账")
    ap.add_argument("--write", action="store_true", help="把现场实测表写回台账（唯一写入口）")
    ap.add_argument("--reconcile", action="store_true", help="台账数字 ↔ 现场实算对账")
    ap.add_argument("--selftest", action="store_true", help="负例自证")
    ap.add_argument("--json", action="store_true", help="输出机器可读 JSON")
    args = ap.parse_args()
    if args.selftest:
        return selftest()
    data = collect()
    if args.json:
        print(json.dumps(data, ensure_ascii=False, indent=1))
        return 0
    if args.write:
        if not LEDGER.exists():
            print(f"FAIL：台账不存在 {LEDGER}")
            return 1
        s = LEDGER.read_text(encoding="utf-8")
        a, b = s.find(TABLE_START), s.find(TABLE_END)
        if a < 0 or b < 0:
            print("FAIL：台账缺表格标记，先补标记再 --write")
            return 1
        LEDGER.write_text(s[:a] + table_text(data) + s[b + len(TABLE_END):],
                          encoding="utf-8")
        print(f"√ 台账已按现场实测重写：{LEDGER.relative_to(ROOT)}（{len(data['rows'])} 份底本）")
        return 0
    if args.reconcile:
        if not LEDGER.exists():
            print(f"FAIL：台账不存在 {LEDGER}")
            return 1
        problems = reconcile(LEDGER.read_text(encoding="utf-8"), data)
        for p in problems:
            print("  ×", p)
        if problems:
            print(f"FAIL：台账与现场实算有 {len(problems)} 项不符（用 --write 重写，勿手改数字）")
            return 1
        print(f"√ 台账 ↔ 现场实算逐格相符：{len(data['rows'])} 份底本、"
              f"扫描 {data['scanned']} 份源码/数据文件")
        return 0
    print(f"扫描 {data['scanned']} 份源码/数据文件｜底本 {data['n_sources']} 份"
          f"｜未归属书名指针 {sum(data['unattributed'].values())} 处"
          f"｜未路由案例书 {sum(data['unrouted_books'].values())} 例")
    print(table_text(data))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
