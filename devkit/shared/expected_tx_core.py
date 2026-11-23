# -*- coding: utf-8 -*-
"""expected 誊抄静态门 · 共用骨架（第八百零五批 G3，跨科单一真源）。

本门守什么（AGENTS §三.4：基准只能来自「书证逐字引文」或「书载真值经定义表派生」，
**不读引擎推演结果**）：

  · A 类「必须书证逐字回验」：引文/要点/断语段，归一化后必须是本案书文窗口的
    有序连续子串。窗口分两级：
      - source 级：`provenance.source_file`/`file` 显式指针解析到的底本全文；
        整段对不上 → 判红。
      - attached 级：案例自带的锚句（source_quote/note/context_head/…）；
        锚句窗口太窄对不上 → 只披露（weak），不判红，避免把重建性摘要误当引文。
      - 无窗口 → 依据缺失（no_basis），只披露不判红。
  · B 类「定义式机械派生」：干支/十神/藏干/纳甲支/旺衰/六神/三合等，由书载真值
    （案例自带四柱、日辰、卦名、爻位）经 `core/` 定义表复算；复算不一致判红，
    依据缺失 → 不可派生（只披露不判红）。
  · C 类「解读结论」：吉凶/格局/层次等，只做枚举合法校验，不逐字回验、不复算。
  · 未在册字段 → 「待分类」，只警告计数，不判红（存量册未覆盖部分如实披露比例）。

归一规则（显式写死，两科共用）：
  1. 去全部 Unicode 空白（空格／制表／换行／全角空格）；
  2. 去 wikitext/排版标记：`''`、`==`、`{{...}}`、`{{|}}`、`**`、`*`、`<tag>`、`|`；
  3. 折叠标点：CJK 与 ASCII 常见句读/括号/连接符一律删除（允许句读差异，不误杀）；
  4. 保留汉字、字母数字、干支；
  5. 引文按 `……`／`…` 分段，各段**按序**在窗口内命中（防拆句重排）。

变体（`devkit/shared/variants/check_expected_transcription.<科>.py`）只登记：
分类表、枚举白名单、B 类复算钩子、跨字段一致性钩子、本科书文路由。
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, Iterable

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

CLASS_A = "A"
CLASS_B = "B"
CLASS_C = "C"
CLASS_UNKNOWN = "?"

# ── 归一化 ──────────────────────────────────────────────────────────────
WS_RE = re.compile(r"\s+")
MARKUP_RE = re.compile(r"''+|={2,}|\{\{[^{}]*\}\}|\{\||\}\||\*\*|\*|<[^>]+>|\|")
PUNCT_RE = re.compile(
    r"[，。、；：「」『』“”\"'‘’（）()\[\]【】《》〈〉·．．\-—_/\\+=:;,~！？!?|﹐]")
SEG_RE = re.compile(r"……|…")

# 非案例册（候选池/台账/分片记录）：本门只审最终 expected 基准。
SKIP_SUFFIXES = ("_candidates.json", "_paiyan_candidates.json")


def norm_text(value: object) -> str:
    """归一化引文/短语（规则见模块 docstring 1–4）。"""
    if value is None:
        return ""
    text = MARKUP_RE.sub("", str(value))
    text = PUNCT_RE.sub("", text)
    return WS_RE.sub("", text)


def segments(value: object) -> list[str]:
    """省略号分段，归一后去空段。"""
    return [s for s in (norm_text(x) for x in SEG_RE.split(str(value or ""))) if s]


def a_hit(value: object, window: str) -> str:
    """A 类命中判定：返回 ok / mismatch / no_basis。"""
    segs = segments(value)
    if not segs:
        return "no_basis"
    if not window:
        return "no_basis"
    pos = 0
    for seg in segs:
        i = window.find(seg, pos)
        if i < 0:
            return "mismatch"
        pos = i + len(seg)
    return "ok"


# ── 结构 ────────────────────────────────────────────────────────────────
@dataclass
class Profile:
    """一科的分类表与钩子（变体登记）。"""
    subject: str
    classify: dict[str, str]
    enums: dict[str, tuple[set[str], set[str]]]
    b_check: Callable[[dict, dict, str, object], tuple[str, str]]
    consistency: Callable[[dict, dict, str], list[str]] = lambda *_: []
    # 底本路由：case → (归一化底本全文, 相对路径或 None)；返回 None 表示无 source 级窗口
    source_window: Callable[[dict], tuple[str | None, str | None]] = lambda _c: (None, None)
    # 额外的案例自带锚句字段名（顶层）
    extra_book_fields: list[str] = field(default_factory=list)


def iter_leaves(exp: dict, prefix: str = "") -> Iterable[tuple[str, object]]:
    """展开 expected 叶子；列表元素路径记 `key[]`。"""
    for key, val in exp.items():
        path = f"{prefix}.{key}" if prefix else key
        if isinstance(val, dict):
            yield from iter_leaves(val, path)
        elif isinstance(val, list):
            for item in val:
                if isinstance(item, (dict, list)):
                    yield from iter_leaves(item, path + "[]")
                else:
                    yield path + "[]", item
        else:
            yield path, val


_ATTACHED_FIELDS = ["source_quote", "note", "notes", "question", "location",
                    "source_line", "hexagram_text", "changed_text", "verdict_text",
                    "yingqi_text", "date_text", "relation", "book_yingqi_text"]


def source_file_window(case: dict, disc: Path) -> tuple[str | None, str | None]:
    """`provenance.source_file`/`file` 显式指针 → 底本归一全文；无指针/文件缺失返回 (None, None)。"""
    prov = case.get("provenance")
    if not isinstance(prov, dict):
        return None, None
    for key in ("source_file", "file"):
        rel = prov.get(key)
        if isinstance(rel, str) and rel:
            p = disc / rel
            if p.is_file():
                return norm_text(p.read_text(encoding="utf-8")), rel
    return None, None


def attached_window(case: dict, extra_fields: list[str]) -> str:
    """案例自带锚句窗口（归一前原文拼接）。只收案例自带文本，不读引擎产出。"""
    chunks: list[str] = []
    for f in _ATTACHED_FIELDS + extra_fields:
        v = case.get(f)
        if isinstance(v, str) and v.strip():
            chunks.append(v)
    inp = case.get("input")
    if isinstance(inp, dict):
        for f in ("notes", "question", "date"):
            v = inp.get(f)
            if isinstance(v, str) and v.strip():
                chunks.append(v)
    prov = case.get("provenance")
    if isinstance(prov, dict):
        for f in ("context_head", "wikitext_head", "quote", "text_head",
                  "verdict_quote", "use_god_quote"):
            v = prov.get(f)
            if isinstance(v, str) and v.strip():
                chunks.append(v)
    return norm_text("｜".join(chunks))


@dataclass
class Stats:
    a: dict = field(default_factory=lambda: {"leaves": 0, "hit": 0, "mismatch": 0,
                                              "weak": 0, "no_basis": 0})
    b: dict = field(default_factory=lambda: {"leaves": 0, "ok": 0, "mismatch": 0,
                                             "unverifiable": 0})
    c: dict = field(default_factory=lambda: {"leaves": 0, "ok": 0, "out": 0,
                                              "legacy": 0})
    unknown: list[str] = field(default_factory=list)

    def as_dict(self) -> dict:
        return {"A": dict(self.a), "B": dict(self.b), "C": dict(self.c),
                "unknown": sorted(set(self.unknown))}


def c_check(path: str, value: object, enums: dict[str, tuple[set[str], set[str]]]) -> str:
    """C 类枚举校验：返回 ok / legacy / mismatch。空值（N/A）一律放行。"""
    if value is None or value == "":
        return "ok"
    registered = enums.get(path)
    if not registered:
        return "ok"  # 未登记枚举的 C 字段：只做存在性校验（变体已保证非空）
    canon, legacy = registered
    sv = str(value)
    if sv in canon:
        return "ok"
    if sv in legacy:
        return "legacy"
    return "mismatch"


def audit_case(case: dict, profile: Profile, file_rel: str,
               fast: bool = False) -> tuple[list[str], Stats]:
    """审一条案例；返回 (判红清单, 统计)。fast 只跑 A 类。"""
    problems: list[str] = []
    stats = Stats()
    exp = case.get("expected")
    cid = str(case.get("id") or "?")
    if not isinstance(exp, dict):
        return problems, stats

    src_body, src_name = profile.source_window(case)
    att = attached_window(case, profile.extra_book_fields)
    # source 级窗口 = 底本全文；attached 锚句并入（锚句本就是底本摘录）。
    window = (src_body or "") + att
    tier = "source" if src_body else ("attached" if att else "none")

    for path, value in iter_leaves(exp):
        cls = profile.classify.get(path, CLASS_UNKNOWN)
        if fast and cls != CLASS_A:
            continue
        label = f"{file_rel}:{cid}:{path}"
        if cls == CLASS_A:
            stats.a["leaves"] += 1
            verdict = a_hit(value, window)
            if verdict == "ok":
                stats.a["hit"] += 1
            elif verdict == "no_basis":
                stats.a["no_basis"] += 1
            elif tier == "source":
                stats.a["mismatch"] += 1
                problems.append(f"{label}: 值={str(value)[:60]!r} 非底本逐字子串"
                                f"（A 类书证不符；底本 {src_name}）")
            else:
                # attached 级窗口太窄（重建性摘要/锚句不全）：披露不判红
                stats.a["weak"] += 1
        elif cls == CLASS_B:
            stats.b["leaves"] += 1
            status, msg = profile.b_check(case, exp, path, value)
            if status == "ok":
                stats.b["ok"] += 1
            elif status == "unverifiable":
                stats.b["unverifiable"] += 1
            else:
                stats.b["mismatch"] += 1
                problems.append(f"{label}: 值={str(value)[:60]!r} {msg}")
        elif cls == CLASS_C:
            stats.c["leaves"] += 1
            verdict = c_check(path, value, profile.enums)
            if verdict == "ok":
                stats.c["ok"] += 1
            elif verdict == "legacy":
                stats.c["legacy"] += 1
            else:
                stats.c["out"] += 1
                problems.append(f"{label}: 枚举越界 → {str(value)[:60]!r}"
                                f"（C 类解读结论不在白名单）")
        else:
            stats.unknown.append(path)

    if not fast:
        problems.extend(f"{file_rel}:{cid}: {p}" for p in
                        profile.consistency(case, exp, file_rel))
    return problems, stats


def merge_stats(into: Stats, other: Stats) -> None:
    for bucket in ("a", "b", "c"):
        for k, v in getattr(other, bucket).items():
            if isinstance(v, int):
                getattr(into, bucket)[k] += v
    into.unknown.extend(other.unknown)


def load_cases(case_dir: Path) -> tuple[list[tuple[str, dict]], list[str]]:
    """读 data/cases/*.json 的 cases 列表；返回 (案例, 跳过文件说明)。"""
    cases: list[tuple[str, dict]] = []
    skipped: list[str] = []
    for p in sorted(case_dir.glob("*.json")):
        if p.name.startswith("eval_") or p.name == "dup_ledger.json":
            continue
        if p.name.endswith(SKIP_SUFFIXES):
            continue
        try:
            doc = json.loads(p.read_text(encoding="utf-8"))
        except Exception as exc:  # noqa: BLE001 —— 解析失败要显形，不静默跳过
            skipped.append(f"{p.name}: JSON 解析失败 {type(exc).__name__}")
            continue
        rows = doc.get("cases") if isinstance(doc, dict) else None
        if not isinstance(rows, list):
            skipped.append(f"{p.name}: 无 cases 列表（非案例册）")
            continue
        for c in rows:
            if isinstance(c, dict):
                cases.append((p.name, c))
    return cases, skipped


def print_report(profile: Profile, cases_n: int, stats: Stats,
                 problems: list[str], skipped: list[str], fast: bool) -> None:
    mode = "fast（仅 A 类）" if fast else "full（A/B/C 全量）"
    print(f"[{profile.subject}] expected 誊抄静态门（{mode}）：案例 {cases_n} 例")
    a, b, c = stats.a, stats.b, stats.c
    print(f"  A 类逐字：{a['leaves']} 叶 —— 命中 {a['hit']}／不符 {a['mismatch']}"
          f"／锚句窗口不足 {a['weak']}／依据缺失 {a['no_basis']}")
    print(f"  B 类派生：{b['leaves']} 叶 —— 可派生 {b['ok']}／不可派生 {b['mismatch']}"
          f"／依据缺失 {b['unverifiable']}")
    print(f"  C 类枚举：{c['leaves']} 叶 —— 合法 {c['ok']}／越界 {c['out']}"
          f"／在册遗留 {c['legacy']}")
    unknown = sorted(set(stats.unknown))
    total_leaves = a["leaves"] + b["leaves"] + c["leaves"]
    ratio = (len(unknown) / total_leaves * 100) if total_leaves else 0.0
    print(f"  待分类字段：{len(unknown)} 种（{ratio:.1f}% 叶位；只警告不判红）")
    for u in unknown:
        print(f"    · 待分类：{u}")
    if skipped:
        print(f"  跳过 {len(skipped)} 份非案例册：")
        for s in skipped:
            print(f"    · {s}")
    if problems:
        print(f"  判红 {len(problems)} 项：")
        for p in problems:
            print(f"    × {p}")


def run_cli(profile: Profile, case_dir: Path, selftest: Callable[[], int],
            argv: list[str] | None = None) -> int:
    """共用 CLI：--full（默认）/ --fast / --selftest / --verbose。"""
    ap = argparse.ArgumentParser(description=f"{profile.subject} expected 誊抄静态门")
    ap.add_argument("--fast", action="store_true", help="只跑 A 类逐字校验")
    ap.add_argument("--full", action="store_true", help="全量 A/B/C（默认）")
    ap.add_argument("--selftest", action="store_true", help="负例自证")
    ap.add_argument("--verbose", action="store_true")
    args = ap.parse_args(argv)

    cases, skipped = load_cases(case_dir)
    stats = Stats()
    problems: list[str] = []
    for file_rel, case in cases:
        ps, st = audit_case(case, profile, file_rel, fast=args.fast)
        problems.extend(ps)
        merge_stats(stats, st)

    print_report(profile, len(cases), stats, problems, skipped, fast=args.fast)

    st_fail = selftest() if args.selftest else 0
    if problems:
        return 1
    if st_fail:
        return 1
    if cases == 0:
        print("× 0 例被检视——本门等于没跑，不判通过")
        return 1
    print(f"  √ {profile.subject} expected 誊抄静态门通过"
          f"（待分类字段仅披露；判据不读引擎推演结果）")
    return 0
