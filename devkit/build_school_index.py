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
import ast
import hashlib
import json
import re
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
# 两科 rule_trace 的同盘比较字段，限定每组可用于举证的断言。
COMPARISON_FIELDS = {
    "强弱": {"日主强弱"}, "格局": {"取格", "格局成败"}, "喜用": {"扶抑喜用", "格局用神", "调候主神"},
    "岁运": {"首运", "交运时间", "所问流年"},
    **{name: {name} for name in MODULES["liuyao"]},
}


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


def _test_file(subject: str, ref: str, suffix: str) -> Path:
    """凭据与测试限定在本科 tests，仅读取文件，不按登记内容执行程序。"""
    if not isinstance(ref, str) or not re.fullmatch(rf"{subject}/tests/[\w/-]+{re.escape(suffix)}", ref):
        raise ValueError(f"验收路径须为本科 tests 下的 {suffix} 文件：{ref}")
    path = (ROOT / ref).resolve()
    if not path.is_relative_to(ROOT / subject / "tests") or not path.is_file():
        raise ValueError(f"验收文件缺失或越界：{ref}")
    return path


def _probe(subject: str, ref: str) -> tuple[ast.FunctionDef, str]:
    path, _, name = ref.partition("::")
    source = _test_file(subject, path, "_test.py").read_bytes()
    functions = [node for node in ast.parse(source).body if isinstance(node, ast.FunctionDef)
                 and node.name == name and name.startswith("test_")]
    if len(functions) != 1 or not any(isinstance(node, ast.Assert) for node in ast.walk(functions[0])):
        raise ValueError(f"缺少可收集且含断言的同盘测试：{ref}")
    return functions[0], hashlib.sha256(source).hexdigest()


def _holdout_ids(subject: str, pid: str, scores: dict) -> set[str]:
    """用 evaluate --save 的 strict 投影复算，不读取案例原文或合并两集。"""
    evaluator = ROOT / subject / "eval/evaluate.py"
    if (scores["subject"] != subject or scores["profile"] != pid
            or scores["evaluator_sha256"] != hashlib.sha256(evaluator.read_bytes()).hexdigest()):
        raise ValueError(f"{pid} 分集记录的学科、口径或评测器版本不符")
    samples = {}
    for split in ("tune", "holdout"):
        result = scores[split]
        rows = result["rows"]
        if (result["label"] != split or result["model"] != "strict" or not isinstance(rows, list)
                or not rows or type(result["n"]) is not int or result["n"] != len(rows)):
            raise ValueError(f"{pid} {split} 分集或样本数不符")
        samples[split] = {r["id"].strip() for r in rows if isinstance(r["id"], str) and r["id"].strip()}
        values = [r["pct"] for r in rows]
        if (len(samples[split]) != len(rows) or type(result["avg"]) not in (float, int)
                or any(type(v) not in (float, int) or not 0 <= v <= 100 for v in values)
                or round(sum(values) / len(rows), 1) != result["avg"]):
            raise ValueError(f"{pid} {split} 样本编号或逐例均分不符")
    if samples["tune"] & samples["holdout"]:
        raise ValueError(f"{pid} 调参与独立评测样本重叠")
    return samples["holdout"]


def _verify_implementation(subject: str, pid: str, proof: dict, rule: dict) -> set[str]:
    """静态核对实现位置和同盘断言，测试实际执行由分科 pytest 负责。"""
    rid, module = rule["rule_id"], proof["module"]
    match = re.fullmatch(r"((?:scripts|engine|rules|core)/[\w/]+\.py):(\w+)", rule["impl"])
    if not match:
        raise ValueError(f"{rid} 缺少可核对的实现文件与函数")
    path = (ROOT / subject / match[1]).resolve()
    if not path.is_relative_to(ROOT / subject) or not path.is_file():
        raise ValueError(f"{rid} 实现文件缺失或越界")
    source = path.read_bytes()
    if (proof["impl"] != rule["impl"] or proof["impl_sha256"] != hashlib.sha256(source).hexdigest()
            or not any(isinstance(f, ast.FunctionDef) and f.name == match[2] for f in ast.parse(source).body)):
        raise ValueError(f"{rid} 实现函数或版本不符")
    test, digest = _probe(subject, proof["test"])
    compare = "compare_profile" if subject == "bazi" else "compare_profile_id"
    calls = [node.value for node in test.body if isinstance(node, ast.Assign) and isinstance(node.value, ast.Call)
             and isinstance(node.value.func, ast.Name) and node.value.func.id == "analyze"]
    if digest != proof["test_sha256"] or not any(
            kw.arg == compare and isinstance(kw.value, ast.Constant) and kw.value.value == pid
            for call in calls for kw in call.keywords):
        raise ValueError(f"{rid} 测试已改或未显式对照本口径")
    if not any(isinstance(node, ast.Subscript) and isinstance(node.slice, ast.Constant)
               and node.slice.value == "profile_comparison" for node in ast.walk(test)):
        raise ValueError(f"{rid} 测试未核对同盘输出")
    checks = [node.test for node in test.body if isinstance(node, ast.Assert)
              and isinstance(node.test, ast.Compare)]
    outcomes = set()
    bound = False
    for check in checks:
        values = {node.value for node in ast.walk(check) if isinstance(node, ast.Constant)}
        op, right = check.ops[0], check.comparators[0]
        if {rid, "rule_id", "rule_trace"} <= values and isinstance(op, (ast.Eq, ast.In)):
            bound = True
        if not values.intersection(COMPARISON_FIELDS[module]):
            continue
        # 八字核对 steps 的状态，六爻核对该组是否出现在 differences 的 stage 集合。
        if (subject == "bazi" and isinstance(check.left, ast.Subscript) and isinstance(op, ast.Eq)
                and "status" in values and isinstance(right, ast.Constant)):
            outcomes.add(right.value)
        if (subject == "liuyao" and {"stage", "differences"} <= values and isinstance(check.left, ast.Constant)
                and check.left.value == module and isinstance(op, (ast.In, ast.NotIn))):
            outcomes.add("不同" if isinstance(op, ast.In) else "相同")
    if not bound:
        raise ValueError(f"{rid} 同盘测试缺实际执行规则断言")
    return outcomes


def _verify_modules(subject: str, pid: str, item: dict, book: dict) -> bool:
    """同一主干的 verified 各维指向同一份 JSON。未集齐证据继续研究，错证判红。

    sources 绑定已审卡及底本行，coverage 绑定本口径实现和同盘测试，differences
    另核差异字段。validation 的 holdout_ids 回指候选共用的 scores 分集记录。
    复核凭证重建、共用规则全量审查与测试执行分别由阅读、发行和分科 CI 负责。
    """
    verified = item.get("verified", {})
    if not isinstance(verified, dict):
        raise ValueError(f"{pid} 验收登记须为逐维映射")
    if not verified:
        return False
    modules = MODULES[subject]
    for key, by_module in verified.items():
        if key not in WEIGHTS or not isinstance(by_module, dict) or set(by_module) - set(modules):
            raise ValueError(f"{pid} 评分维度或主干名无效：{key}")
    directory = ROOT / subject / "data/rules"
    index = _load_json(directory / "reviewed.json")
    if index["subject"] != subject or index["schema"] != "yi-reviewed/1":
        raise ValueError(f"{pid} 已审索引学科或版本不符")
    entries = [c for c in index["entries"] if c["kind"] == "rule"]
    # 逐月日的部分审定只覆盖单元格，不能用其中一张代替整个主干的验收凭据。
    cards = {c["rule_id"]: c for c in entries if "lookup" not in c}
    registry = _load_json((directory / "legacy" if subject == "liuyao" else directory) / "rule_registry.json")
    rows = registry["rules"] + registry.get("profile_rules", [])
    rules = {r["rule_id"]: r for r in rows}
    whole = [c for c in entries if "lookup" not in c]
    if len(cards) != len(whole) or len(rules) != len(rows) or len({c["claim_id"] for c in entries}) != len(entries):
        raise ValueError(f"{pid} 主干规则或审定绑定重复")
    seen_cells = set()
    for card in entries:
        if "lookup" not in card:
            continue
        rid = card["rule_id"]
        cell = card["lookup"]["month_branch"] + card["lookup"]["day_stem"]
        if (rid != "ming.tiaohou" or rid in cards or (rid, cell) in seen_cells
                or rules[rid].get("lookup_claims", {}).get(cell) != card["claim_id"]):
            raise ValueError(f"{pid} 逐格依据重复或错绑 {rid} {cell}")
        seen_cells.add((rid, cell))
    used = set()
    has_agreement = False
    holdout = set()
    if verified.get("validation"):
        holdout = _holdout_ids(subject, pid, _load_json(_test_file(subject, item["scores"], ".json")))
    for module, lines in zip(modules, item["lines"], strict=True):
        refs = {key: group[module] for key, group in verified.items() if module in group}
        if not refs:
            continue
        if "sources" not in refs or len(set(refs.values())) != 1:
            raise ValueError(f"{pid} {module} 的验收须绑定同一份主干书证")
        proof = _load_json(_test_file(subject, refs["sources"], ".json"))
        rid = proof["rule_id"]
        if rid not in cards or rid not in rules:
            raise ValueError(f"{pid} {module} 缺整条规则的审定绑定 {rid}")
        card, rule = cards[rid], rules[rid]
        if (proof["subject"] != subject or proof["profile"] != pid or proof["module"] != module
                or rule.get("profile") != pid or rid in used
                or rule.get("publication") == "research_only"
                or rule.get("status") in ("open", "frozen_by_user", "registered_not_implemented")
                or not (rule.get("claim_id") == card["claim_id"] == proof["claim_id"])
                or card["review_status"] not in ("external", "independent_model")
                or not re.fullmatch(r"[0-9a-f]{64}", card["review_sha256"])
                or proof["review_sha256"] != card["review_sha256"]
                or card["edition"] != book["file"] or card["source_sha256"] != book["sha256"]
                or not set(lines).intersection(loc["line"] for loc in card["locations"])):
            raise ValueError(f"{pid} {module} {rid} 未绑定本组已审书证及规则")
        used.add(rid)
        if "coverage" in refs:
            outcomes = _verify_implementation(subject, pid, proof, rule)
            expected = "不同" if "differences" in refs else "相同"
            if expected not in outcomes:
                raise ValueError(f"{rid} 测试缺 {module} 应{expected}的同盘断言")
            has_agreement |= "相同" in outcomes
        elif "differences" in refs or "validation" in refs:
            raise ValueError(f"{pid} {module} 缺执行覆盖")
        if "validation" in refs:
            ids = proof["holdout_ids"]
            if not isinstance(ids, list) or not ids or not set(ids) <= holdout:
                raise ValueError(f"{pid} {module} 缺独立分集样本")
    return (all(len(verified.get(key, {})) == len(modules) for key in ("sources", "coverage", "validation"))
            and bool(verified.get("differences")) and has_agreement)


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
        blocked = [i for i in sorted(issues) if statuses[i] not in ("settled_by_source", "settled_by_engine")]
        gap = item["gap"] + "".join(f" {STATUS_LABEL[statuses[i]]} `{i}`" for i in blocked)
        detail = item["difference"]
        if item.get("probe"):
            _probe(subj, item["probe"])
            path, name = item["probe"].split("::")
            detail += f" `{path}` 的 `{name}`"
        try:
            verified = _verify_modules(subj, pid, item, book)
        except (KeyError, AttributeError, TypeError, SyntaxError, OSError) as exc:
            raise ValueError(f"{pid} 无效的主干验收凭据：{exc}") from exc
        complete = verified and profile["status"] == "implemented" and profile.get("maturity") == "complete"
        rows.append(dict(item, id=pid, blocked=blocked, complete=complete))
        cells = [f"`{pid}` `{book['truth_path']}`", *locations, detail, gap]
        result.append("| " + " | ".join(map(_cell, cells)) + " |")
    ranked = rank_candidates(rows)
    if rankings_only:
        return ranked
    result.extend(["", "每组须核对已审书证、执行规则、同盘测试和独立样本。候选须有应一致及实质差异的实例，"
                   "调参集与保留集分列核分。冻结、未决或实现缺口会阻断排名。"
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


def _test_module_proofs() -> list[str]:
    """只在临时目录组装验收夹具。使用既有审定索引，不生成复核记录。"""
    import tempfile
    from unittest.mock import patch

    fails = []
    pid = "bazi.profile.qianli_minggao"
    item = _load_json(RESEARCH)["bazi"][pid]
    book = next(row for row in _load_json(ROOT / "library/books/registry.json")["books"]
                if row["subject"] == "bazi" and row["file"] == item["edition"])
    index = _load_json(ROOT / "bazi/data/rules/reviewed.json")
    cards = {row["rule_id"]: row for row in index["entries"] if row["kind"] == "rule"}
    modules = MODULES["bazi"]
    rules = ("qianli.strength", "qianli.pattern", "qianli.use", "qianli.start")
    refs = {key: f"bazi/tests/{key}.json" for key in modules}
    item["verified"] = {key: refs.copy() for key in WEIGHTS}
    item["verified"]["differences"] = {key: refs[key] for key in ("格局", "岁运")}
    item["scores"] = "bazi/tests/scores.json"
    test = f'''from chart import chart
from analyze import analyze

def test_compare():
    source = chart("用神与2027年流年", datetime_str="1985-12-13 04:30", gender="男")
    out = analyze(source, compare_profile="{pid}")
    peer = out["profile_comparison"]
    steps = {{row["step"]: row for row in peer["steps"]}}
    assert steps["日主强弱"]["status"] == "相同"
    assert steps["格局成败"]["status"] == "不同"
    assert steps["扶抑喜用"]["status"] == "相同"
    assert steps["交运时间"]["status"] == "不同"
'''
    for rid in rules:
        test += f'    assert "{rid}" in [row["rule_id"] for row in peer["rule_trace"]]\n'
    impl = "bazi/scripts/bazi_factors/qianli.py"
    evaluator = "bazi/eval/evaluate.py"
    scores = {"subject": "bazi", "profile": pid,
              "evaluator_sha256": hashlib.sha256((ROOT / evaluator).read_bytes()).hexdigest()}
    for split in ("tune", "holdout"):
        scores[split] = dict(label=split, model="strict", n=1, avg=50, rows=[dict(id=split, pct=50)])
    with tempfile.TemporaryDirectory() as td:
        temp = Path(td).resolve()
        for rel in (impl, evaluator, "bazi/data/rules/rule_registry.json", "bazi/data/rules/reviewed.json"):
            (temp / rel).parent.mkdir(parents=True, exist_ok=True)
            (temp / rel).write_bytes((ROOT / rel).read_bytes())
        (temp / "bazi/tests").mkdir()
        (temp / item["scores"]).write_text(json.dumps(scores), encoding="utf-8")
        (temp / "bazi/tests/check_test.py").write_bytes(test.encode())
        registered = _load_json(temp / "bazi/data/rules/rule_registry.json")["profile_rules"]
        pointers = {r["rule_id"]: r["impl"] for r in registered}
        impl_sha = hashlib.sha256((temp / impl).read_bytes()).hexdigest()
        for module, rid in zip(modules, rules, strict=True):
            card = cards[rid]
            record = dict(subject="bazi", profile=pid, module=module, rule_id=rid, claim_id=card["claim_id"],
                          review_sha256=card["review_sha256"], impl=pointers[rid], impl_sha256=impl_sha,
                          test="bazi/tests/check_test.py::test_compare",
                          test_sha256=hashlib.sha256(test.encode()).hexdigest(), holdout_ids=["holdout"])
            (temp / refs[module]).write_text(json.dumps(record), encoding="utf-8")
        with patch.object(sys.modules[__name__], "ROOT", temp):
            if not _verify_modules("bazi", pid, item, book):
                fails.append("主干齐备凭据误拒")
            placeholders = dict.fromkeys(modules, "README.md")
            for change in (dict(sources=placeholders, coverage=placeholders, validation={}, differences={}),
                           dict(validation={}), dict(differences={}), dict(differences=refs)):
                bad = dict(item, verified=dict(item["verified"], **change))
                try:
                    if _verify_modules("bazi", pid, bad, book):
                        fails.append(f"主干缺件或占位误放行 {change}")
                except ValueError:
                    pass
            victim = temp / refs["岁运"]
            record = _load_json(victim)
            for key, value in (("profile", "other"), ("module", "强弱"), ("claim_id", "__missing"),
                               ("rule_id", "ming.tiaohou"),
                               ("impl", "scripts/bazi_factors/qianli.py:missing"),
                               ("review_sha256", "0" * 64), ("impl_sha256", "0" * 64),
                               ("test_sha256", "0" * 64), ("holdout_ids", ["tune"])):
                victim.write_text(json.dumps(dict(record, **{key: value})), encoding="utf-8")
                try:
                    _verify_modules("bazi", pid, item, book)
                except ValueError:
                    continue
                fails.append(f"主干错绑误放行 {key}")
            for change in ({"avg": 100}, {"n": 0}, {"rows": scores["tune"]["rows"]}):
                try:
                    _holdout_ids("bazi", pid, dict(scores, holdout=dict(scores["holdout"], **change)))
                except ValueError:
                    continue
                fails.append(f"错误分集记录误放行 {change}")
    return fails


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
    fails.extend(_test_module_proofs())
    if fails:
        for f in fails:
            print(f"× selftest：{f}")
        return 1
    print("√ 逐组实证、版本漂移、同盘断言、分集复算与索引自检通过")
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
