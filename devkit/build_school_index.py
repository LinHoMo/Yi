# -*- coding: utf-8 -*-
"""流派 / 异说分类索引生成器（第七百九十六批）。

从两科注册面真源机械生成仓库根 `docs/` 下两份索引：

  - `docs/SCHOOL-INDEX.bazi.md`
  - `docs/SCHOOL-INDEX.liuyao.md`

分组层级：共享层定义（kind/status 口径）→ 流派层 profile → 异说清单（按 kind 分组）
→ 未决清单。逐条给：id、kind、status、书证 ref（行号 + anchor）、受影响输出字段、
是否已实现、所属 profile。

纪律：
  - 从 `divergences.json` / `schools.json` 和研究区 `school_research.json` 生成，
    不手写断语；生成内容不得含案例库路径（`data/cases/`）或断语字面量。
  - 两次生成必须字节级一致（无时间戳、无随机序）。

用法：

    python devkit/build_school_index.py             # 重新生成两份索引
    python devkit/build_school_index.py --check     # 逐字节比对，不一致 rc≠0 并报首个差异行
    python devkit/build_school_index.py --selftest  # 内存负例自证（篡改索引必须判红）
    python devkit/build_school_index.py --help

退出码：一致/生成成功 0；比对不一致或自检失败 1；参数错误 2。
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DOCS_DIR = ROOT / "docs"

SUBJECTS = {
    "bazi": {
        "div": ROOT / "bazi" / "data" / "rules" / "divergences.json",
        "schools": ROOT / "bazi" / "data" / "rules" / "schools.json",
        "out": DOCS_DIR / "SCHOOL-INDEX.bazi.md",
        "label": "八字（bazi）",
    },
    "liuyao": {
        "div": ROOT / "liuyao" / "data" / "rules" / "divergences.json",
        "schools": ROOT / "liuyao" / "data" / "rules" / "schools.json",
        "out": DOCS_DIR / "SCHOOL-INDEX.liuyao.md",
        "label": "六爻纳甲（liuyao）",
    },
}

KINDS_ORDER = ("school_dispute", "version_variance", "source_corruption",
               "wording_variance", "unclassified")
KINDS_LABEL = {
    "school_dispute": "流派之争",
    "version_variance": "版本异文",
    "source_corruption": "底本讹脱",
    "wording_variance": "措辞口径",
    "unclassified": "未分类待裁",
}
STATUS_LABEL = {
    "settled": "已落地",
    "settled_by_engine": "引擎已落地",
    "settled_by_source": "书证已裁",
    "frozen_by_user": "用户冻结",
    "open": "未决",
}
CASE_PATH_MARK = "data/cases/"
RESEARCH = ROOT / "devkit" / "school_research.json"
MODULES = {"bazi": ("强弱", "格局", "喜用", "岁运"),
           "liuyao": ("取用", "旺衰", "动变", "应期")}
WEIGHTS = {"sources": 35, "coverage": 30, "differences": 20, "validation": 15}


def _force_utf8_stdio() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if hasattr(sys.stderr, "reconfigure"):
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")


def _load_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def _cell(text: object) -> str:
    """表格单元格转义：竖线/换行压成单行。"""
    return str(text if text is not None else "—").replace("|", "/").replace("\n", " ").strip()


def _evidence_cell(entry: dict) -> str:
    """书证单元格：首条非案例库书证；无逐字书证显式标注。"""
    if entry.get("evidence_status") == "no_verbatim_source":
        reason = (entry.get("no_source_reason") or "").strip()
        return _cell(f"—（无逐字书证：{reason}）" if reason else "—（无逐字书证）")
    for ev in entry.get("evidence") or []:
        ref = ev.get("ref", "")
        if CASE_PATH_MARK in ref:
            continue  # 案例库路径不进索引
        anchor = ev.get("anchor", "")
        return _cell(f"{ref}（{anchor}）" if anchor else ref)
    return "—"


def _implemented_cell(entry: dict) -> str:
    choice = entry.get("engine_choice") or {}
    if "implemented" not in choice:
        return "—"
    return "是" if choice["implemented"] else "否"


def _profile_cell(entry: dict) -> str:
    choice = entry.get("engine_choice") or {}
    return _cell(choice.get("profile") or "—")


def rank_candidates(rows: list[dict]) -> list[tuple[str, float]]:
    """只排合格候选。各维按有相应证据的主干组数占四组的比例计分。"""
    ranked = []
    for row in rows:
        evidence = row.get("verified", {})
        if row["blocked"] or row["gap"] or not row["complete"]:
            continue
        if any(len(evidence.get(key, [])) != 4 for key in ("sources", "coverage")):
            continue
        score = sum(weight * len(evidence.get(key, [])) / 4 for key, weight in WEIGHTS.items())
        ranked.append((row["id"], score))
    return sorted(ranked, key=lambda pair: (-pair[1], pair[0]))


def research_matrix(subj: str, profiles: list[dict], entries: list[dict], *,
                    rankings_only: bool = False) -> list[str] | list[tuple[str, float]]:
    research = _load_json(RESEARCH)[subj]
    candidates = {p["id"]: p for p in profiles if not p.get("is_default")}
    if candidates.keys() != research.keys():
        raise ValueError(f"{subj} 候选与研究登记不一致：{sorted(candidates.keys() ^ research.keys())}")
    sources = _load_json(ROOT / "library/books/registry.json")["books"]
    books = {s["file"]: s for s in sources if s["subject"] == subj and s["kind"] == "base"}
    statuses = {e["id"]: e["status"] for e in entries}
    modules = MODULES[subj]
    result = ["### 第二口径候选研究", "",
              "研究线索按底本物理行标记，包含专占、注解或例示。各组须另核适用条件与例外。",
              "", "| 候选与底本 | " + " | ".join(modules) + " | 差异与验证 | 缺口 |",
              "|---|---|---|---|---|---|---|"]
    rows = []
    for pid, profile in candidates.items():
        item = research[pid]
        book = books[item["edition"]]
        source = (ROOT / book["truth_path"]).read_bytes()
        if hashlib.sha256(source).hexdigest() != book["sha256"]:
            raise ValueError(f"{pid} 登记底本摘要不符")
        text = source.decode("utf-8").splitlines()
        locations = []
        for module, numbers in zip(modules, item["lines"], strict=True):
            if not numbers or any(n < 1 or n > len(text) or not text[n-1].strip() for n in numbers):
                raise ValueError(f"{pid} 的{module}定位无正文：{numbers}")
            locations.append("、".join(map(str, numbers)))
        issues = {d["divergence"] for d in profile["decisions"]} | set(item.get("dependencies", []))
        blocked = [i for i in sorted(issues) if statuses[i] in ("open", "frozen_by_user")]
        gap = item["gap"] + "".join(f" {STATUS_LABEL[statuses[i]]} `{i}`" for i in blocked)
        detail = item["difference"]
        if item.get("probe"):
            path, name = item["probe"].split("::")
            if f"def {name}(" not in (ROOT / path).read_text(encoding="utf-8"):
                raise ValueError(f"{pid} 缺同盘测试 {name}")
            detail += f" `{path}` 的 `{name}`"
        verified = item.get("verified", {})
        for key, by_module in verified.items():
            if key not in WEIGHTS or not isinstance(by_module, dict) or set(by_module) - set(modules):
                raise ValueError(f"{pid} 评分维度或主干名无效：{key}")
            for ref in by_module.values():
                if not ref or not (ROOT / ref).is_file():
                    raise ValueError(f"{pid} 缺少验收凭据 {ref}")
        complete = profile["status"] == "implemented" and profile.get("maturity") == "complete"
        rows.append(dict(item, id=pid, blocked=blocked, complete=complete))
        cells = [f"`{pid}` `{book['truth_path']}`", *locations, detail, gap]
        result.append("| " + " | ".join(map(_cell, cells)) + " |")
    ranked = rank_candidates(rows)
    if rankings_only:
        return ranked
    result.extend(["", "书证、主干任一缺组，存在冻结、未决或实现缺口的候选暂缓排名。"
                   "直接书证 35 分、主干覆盖 30 分、实质差异 20 分、可执行与独立验证 15 分。"
                   "每项按有验收凭据的组数除以四计分，同分按口径编号升序排列。", "",
                   "正式候选排序：" + ("、".join(f"`{pid}` {score:g} 分" for pid, score in ranked)
                                      or "尚无符合条件的第二口径。"), ""])
    return result


def render_index(subj: str, div: dict, schools: dict) -> str:
    cfg = SUBJECTS[subj]
    entries = sorted(div.get("entries") or [], key=lambda e: e.get("id", ""))
    profiles = sorted(schools.get("profiles") or [], key=lambda p: p.get("id", ""))
    default_id = schools.get("default_profile", "—")

    kind_counts = {k: 0 for k in KINDS_ORDER}
    implemented = 0
    open_entries: list[dict] = []
    for e in entries:
        kind = e.get("kind")
        if kind in kind_counts:
            kind_counts[kind] += 1
        if (e.get("engine_choice") or {}).get("implemented"):
            implemented += 1
        if e.get("status") == "open":
            open_entries.append(e)

    impl_profiles = sum(1 for p in profiles if p.get("status") == "implemented")
    reg_profiles = len(profiles) - impl_profiles

    lines: list[str] = []
    lines.append(f"# {cfg['label']} 流派 / 异说分类索引")
    lines.append("")
    lines.append("> 本文件由 `devkit/build_school_index.py` 机械生成，勿手改；真源为 "
                 f"`{cfg['div'].relative_to(ROOT).as_posix()}` 与 "
                 f"`{cfg['schools'].relative_to(ROOT).as_posix()}`。候选线索见 `devkit/school_research.json`。")
    lines.append("> 索引只登记结构口径与书证位置；古籍案例对齐分不等于现实预测命中率，"
                 "医疗、法律、投资与重大决策以专业意见为准。")
    lines.append("")

    # 顶部：默认口径与计数
    lines.append("## 默认口径与计数")
    lines.append("")
    lines.append(f"- 默认 profile：`{_cell(default_id)}`")
    lines.append(f"- 注册 profile：{len(profiles)}（已实现 {impl_profiles} / 登记待办 {reg_profiles}）")
    lines.append(f"- 异说条目：{len(entries)}（engine 已实现 {implemented} / open 未决 {len(open_entries)}）")
    lines.append("- 按 kind 计数：" + "，".join(
        f"{KINDS_LABEL[k]} `{k}` {kind_counts[k]}" for k in KINDS_ORDER))
    lines.append("")

    # 共享层定义：kind / status 口径
    lines.append("## 一、共享层定义")
    lines.append("")
    lines.append("| kind | 含义 |")
    lines.append("|---|---|")
    for k in KINDS_ORDER:
        lines.append(f"| `{k}` | {KINDS_LABEL[k]} |")
    lines.append("")
    lines.append("- status：`settled_by_engine` 引擎已落地、`settled_by_source` 书证已裁、"
                 "`frozen_by_user` 用户冻结、`open` 未决（待书证/实现补齐）。")
    lines.append("- profile `status`：`implemented` 已进引擎；`registered` 仅登记备选，未实现。")
    lines.append("")

    # 流派层 profile
    lines.append("## 二、流派层 profile")
    lines.append("")
    lines.append("| profile | 名称 | 状态 | 默认 | 决策数 | 覆盖范围 |")
    lines.append("|---|---|---|---|---|---|")
    for p in profiles:
        scope = "、".join(p.get("scope") or [])
        lines.append("| {id} | {name} | {status} | {default} | {decisions} | {scope} |".format(
            id=_cell(p.get("id")), name=_cell(p.get("name")),
            status=_cell(p.get("status")) + ("（专题研究）" if p.get("maturity") == "research" else ""),
            default="是" if p.get("is_default") else "否",
            decisions=len(p.get("decisions") or []), scope=_cell(scope)))
    lines.append("")

    lines.extend(research_matrix(subj, profiles, entries))

    # 异说清单：按 kind 分组
    lines.append("## 三、异说清单（按 kind 分组）")
    lines.append("")
    for kind in KINDS_ORDER:
        group = [e for e in entries if e.get("kind") == kind]
        lines.append(f"### {KINDS_LABEL[kind]} `{kind}`（{len(group)}）")
        lines.append("")
        if not group:
            lines.append("（无）")
            lines.append("")
            continue
        lines.append("| id | status | 书证 | 受影响字段 | 已实现 | profile |")
        lines.append("|---|---|---|---|---|---|")
        for e in group:
            fields = "、".join(e.get("affected_fields") or [])
            lines.append("| {id} | {status} | {ev} | {fields} | {impl} | {profile} |".format(
                id=_cell(e.get("id")), status=_cell(STATUS_LABEL.get(e.get("status"), e.get("status"))),
                ev=_evidence_cell(e), fields=_cell(fields),
                impl=_implemented_cell(e), profile=_profile_cell(e)))
        lines.append("")

    # 未决清单
    lines.append("## 四、未决清单（status=open）")
    lines.append("")
    if not open_entries:
        lines.append("（无）")
    else:
        lines.append("| id | kind | 书证 | 受影响字段 | profile |")
        lines.append("|---|---|---|---|---|")
        for e in open_entries:
            fields = "、".join(e.get("affected_fields") or [])
            lines.append("| {id} | {kind} | {ev} | {fields} | {profile} |".format(
                id=_cell(e.get("id")), kind=_cell(e.get("kind")),
                ev=_evidence_cell(e), fields=_cell(fields), profile=_profile_cell(e)))
    lines.append("")
    return "\n".join(lines)


def render_all() -> dict[str, str]:
    out: dict[str, str] = {}
    for subj, cfg in SUBJECTS.items():
        div = _load_json(cfg["div"])
        schools = _load_json(cfg["schools"])
        out[subj] = render_index(subj, div, schools)
    return out


def diff_lines(old: str, new: str) -> tuple[int, str | None]:
    """返回首个差异行号（1 起）与该行内容；完全一致返回 (0, None)。"""
    old_lines = old.splitlines()
    new_lines = new.splitlines()
    for i, (a, b) in enumerate(zip(old_lines, new_lines), 1):
        if a != b:
            return i, f"旧：{a}\n新：{b}"
    if len(old_lines) != len(new_lines):
        i = min(len(old_lines), len(new_lines)) + 1
        return i, f"行数不一致：旧 {len(old_lines)} 行 / 新 {len(new_lines)} 行"
    return 0, None


def check() -> int:
    rendered = render_all()
    problems: list[str] = []
    for subj, cfg in SUBJECTS.items():
        path = cfg["out"]
        if not path.is_file():
            problems.append(f"缺索引文件：{path.relative_to(ROOT).as_posix()}（先运行生成器）")
            continue
        old = path.read_text(encoding="utf-8")
        if old != rendered[subj]:
            ln, detail = diff_lines(old, rendered[subj])
            problems.append(f"{path.relative_to(ROOT).as_posix()} 与真源不一致：首个差异行 {ln}\n{detail}")
    if problems:
        for p in problems:
            print("× " + p)
        return 1
    print("√ 两份索引与注册面真源逐字节一致")
    return 0


def generate() -> int:
    rendered = render_all()
    DOCS_DIR.mkdir(parents=True, exist_ok=True)
    for subj, cfg in SUBJECTS.items():
        cfg["out"].write_text(rendered[subj], encoding="utf-8", newline="\n")
        print(f"√ 生成 {cfg['out'].relative_to(ROOT).as_posix()}（{len(rendered[subj].splitlines())} 行）")
    return 0


def selftest() -> int:
    fails: list[str] = []
    rendered = render_all()

    # 负例①：两次内存生成必须字节一致（确定性）。
    again = render_all()
    for subj in SUBJECTS:
        if rendered[subj] != again[subj]:
            fails.append(f"负例①：{subj} 两次生成字节不一致")
    if not fails:
        print("负例①判红=False（正例）：两次内存生成字节一致")

    # 负例②：篡改一行后 --check 比对必须判红并定位首个差异行。
    tampered = rendered["bazi"].splitlines()
    tampered[5] = tampered[5] + "（篡改）"
    tampered_text = "\n".join(tampered)
    ln, detail = diff_lines(rendered["bazi"], tampered_text)
    if ln == 0 or "篡改" not in (detail or ""):
        fails.append("负例②：篡改索引后比对未判红或未定位差异行")
    else:
        print(f"负例②判红=True：篡改后首个差异行 {ln} 被定位")

    # 负例③：生成内容不得含案例库路径。
    for subj, text in rendered.items():
        if CASE_PATH_MARK in text:
            fails.append(f"负例③：{subj} 索引混入案例库路径 {CASE_PATH_MARK}")
    if not any("负例③" in f for f in fails):
        print("负例③判红=False（正例）：索引无案例库路径")

    proof = {key: dict.fromkeys(MODULES["bazi"], "fixture") for key in WEIGHTS}
    candidate = dict(id="B", complete=True, gap="", blocked=[], verified=proof)
    reduced = dict(proof, differences={}, validation={"格局": "fixture"})
    probes = [candidate, dict(candidate, id="A"), dict(candidate, id="C", verified=reduced),
              dict(candidate, id="frozen", blocked=["frozen"]), dict(candidate, id="partial", complete=False),
              dict(candidate, id="no_source", verified=dict(proof, sources={})),
              dict(candidate, id="no_module", verified=dict(proof, coverage={}))]
    if rank_candidates(probes) != [("A", 100), ("B", 100), ("C", 68.75)]:
        fails.append("候选资格筛选、加权或同分排序错误")
    else:
        print("√ 缺书证、主干不全及冻结均排除，加权和同分排序通过")
    if fails:
        for f in fails:
            print(f"× selftest：{f}")
        return 1
    print("√ selftest：篡改索引判红、两次生成字节一致、无案例库路径")
    return 0


def main() -> int:
    _force_utf8_stdio()
    ap = argparse.ArgumentParser(description="流派/异说分类索引生成器")
    ap.add_argument("--check", action="store_true", help="逐字节比对索引与真源，不一致 rc≠0")
    ap.add_argument("--selftest", action="store_true", help="内存负例自证")
    args = ap.parse_args()

    if args.selftest:
        return selftest()
    if args.check:
        return check()
    return generate()


if __name__ == "__main__":
    raise SystemExit(main())
