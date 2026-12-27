# -*- coding: utf-8 -*-
"""三级评测共享层（第八百零九批）：L0 结构否决 / L1 机械对齐 / L2 措辞卫生。

## 分层边界（AGENTS.md §一.3、§二）

- **L0 否决**：只查结构完整性——输出可解析、必填键齐、契约键白名单、无 NaN/None
  泄漏、profile 可解析。任一项不过，该案不进 L1，并记录否决原因码。L0 不评好坏。
- **L1 机械对齐**：复用两科既有 `eval/evaluate.py` 的古籍案例对齐分；本层不改计分
  口径、不改 expected、不改 split。共享层不实现任何给分逻辑。
- **L2 措辞卫生**：只查格式与禁用词（「一定／注定／准确率／命中率／必（须除外）」）
  与来源指针是否存在；不评好坏分、不进加权。

## 为何给分逻辑不两处漂移

L1 的判分函数仍是两科既有 evaluator 各自的 `score_case`／`evaluate()`；本模块只做
L0 闸门、L2 扫描、对拍与报告装配这些与学科无关的骨架。两科薄入口（`<科>/eval/
tiered_eval.py`）只负责：装载案例、跑引擎、提供 L0 规格（必填键／白名单／来源指针
路径）、把既有 evaluator 接进骨架。维度权重、N/A 口径、应期名次制等一律留在既有
evaluator 内，本层不复制第二份。

## 口径诚实（铁律三）

本层所有 L1 读数都是**古籍案例对齐分**（引擎输出与古籍案例要点的吻合度），衡量不了
现实世界命中率。报告必须随分数给出集合名、样本量 n、是否 holdout；禁用「准确率／
命中率／断事如神」一类表述。
"""
from __future__ import annotations

import json
import math
import re
from pathlib import Path
from typing import Any, Callable

# ── L0 否决原因码 ────────────────────────────────────────────────────────────
CODE_NOT_DICT = "not_dict"                # 输出不是可解析的 dict
CODE_ENGINE_ERROR = "engine_error"        # 引擎异常，案例带 error 键
CODE_MISSING_REQUIRED = "missing_required"  # 必填键缺失
CODE_WHITELIST = "whitelist_violation"    # 出现契约白名单外的顶层键
CODE_NAN_NONE = "nan_none_leak"           # 叶值出现 None 或 NaN
CODE_PROFILE = "profile_unparseable"      # profile 块存在但不可解析

# L2 禁用词（字面量；「必」单独按正则排除「必须」）
BANNED_LITERAL = ("一定", "注定", "准确率", "命中率")
# 否定前缀（不必/未必/非必/无必）与「必须」不算确定性断语；其余「必X」保留为
# 待人工复核的卫生标记（L2 只报告、不否决、不评分）。
_BI_RE = re.compile(r"(?<![不非未无])必(?!须)")

# 书证引用路径豁免：这些字段装的是逐字照录的书源原文（铁律：引文不得改字），
# 措辞卫生只约束引擎判词/正文，不约束引文本身。
L2_EXEMPT_SUFFIXES = (".basis", ".所本", ".evidence", ".source",
                      ".source_quote", ".classical_quotes", ".quotes")

# 句级 Hedge 标记：句子本身在做免责/限定（「不等于窗口内必应」），句中出现的
# 确定性词是被否定的对象，不算引擎断语违规。
L2_HEDGE_MARKERS = ("不等于", "不是", "并非", "不代表", "不说", "不能断定", "不敢断言")

DISCLAIMER = "古籍案例对齐分（引擎输出与古籍案例要点的吻合度），非现实命中率。"

HOLDOUT_SPLITS = {"holdout", "external_holdout"}


def is_holdout_split(split: str) -> bool:
    """只认可明确登记的保留集。六爻外部开发集沿用历史名称，曾参与调参。"""
    return split in HOLDOUT_SPLITS


# ── L0 结构否决 ──────────────────────────────────────────────────────────────

def _find_nan_none(value: Any, path: str,
                    nan_out: list[str], none_out: list[str]) -> None:
    """递归收集 NaN 与 None 叶值路径（空串、空列表、「?」占位不算泄漏）。

    None 在本仓是既定的 N/A 标记（见 evaluator `_na`）：可选槽位留 None 属合法
    空槽，故拆分两路——NaN（非法 JSON 数值）全域记泄漏；None 由调用方按是否落在
    必填键直接值再定否决。
    """
    if value is None:
        none_out.append(path or "<root>")
        return
    if isinstance(value, float) and math.isnan(value):
        nan_out.append(path or "<root>")
        return
    if isinstance(value, dict):
        for k, v in value.items():
            _find_nan_none(v, f"{path}.{k}" if path else str(k), nan_out, none_out)
    elif isinstance(value, (list, tuple)):
        for i, v in enumerate(value):
            _find_nan_none(v, f"{path}[{i}]", nan_out, none_out)


def _resolve_path(case: dict, dotted: str) -> Any:
    cur: Any = case
    for part in dotted.split("."):
        if not isinstance(cur, dict) or part not in cur:
            return None
        cur = cur[part]
    return cur


def l0_gate(case: Any, spec: dict) -> dict:
    """单例 L0 闸门。

    spec:
      required       必填顶层键列表
      allowed        顶层键白名单；None 表示该形状为评分投影、白名单不适用
      profile_key    profile 块键名（缺省 "profile"）；缺块只记观察、不否决
      source_pointer 来源指针 dotted 路径列表（供 L2 读数，不在此否决）
    返回 {"ok", "vetoes": [{code, detail}], "observations": [str]}。
    """
    vetoes: list[dict] = []
    observations: list[str] = []

    if not isinstance(case, dict):
        vetoes.append({"code": CODE_NOT_DICT,
                       "detail": f"引擎输出类型 {type(case).__name__}，不是 dict"})
        return {"ok": False, "vetoes": vetoes, "observations": observations}

    if "error" in case:
        vetoes.append({"code": CODE_ENGINE_ERROR,
                       "detail": str(case.get("error"))[:120]})

    required = spec.get("required") or []
    missing = [k for k in required if k not in case]
    if missing:
        vetoes.append({"code": CODE_MISSING_REQUIRED, "detail": f"缺键：{missing}"})

    allowed = spec.get("allowed")
    if allowed is not None:
        unknown = sorted(set(case.keys()) - set(allowed))
        if unknown:
            vetoes.append({"code": CODE_WHITELIST,
                           "detail": f"白名单外顶层键：{unknown}"})

    nan_paths: list[str] = []
    none_paths: list[str] = []
    _find_nan_none(case, "", nan_paths, none_paths)
    if nan_paths:
        vetoes.append({"code": CODE_NAN_NONE, "detail": f"NaN 叶值：{nan_paths[:5]}"})
    required_direct_none = [k for k in required if case.get(k) is None]
    if required_direct_none:
        vetoes.append({"code": CODE_NAN_NONE,
                       "detail": f"必填键直接值为 None：{required_direct_none}"})
    optional_none = [p for p in none_paths
                     if p not in required and not any(
                         p.startswith(f"{k}.") for k in required)]
    if optional_none:
        observations.append(f"none_in_optional_slot:{len(optional_none)}")

    profile_key = spec.get("profile_key", "profile")
    if profile_key in case:
        prof = case[profile_key]
        if not isinstance(prof, dict) or not isinstance(prof.get("id"), str) \
                or not prof.get("id").strip():
            vetoes.append({"code": CODE_PROFILE,
                           "detail": f"{profile_key} 块缺可解析的 id：{prof!r}"[:120]})
    else:
        observations.append(f"{profile_key}_absent")

    return {"ok": not vetoes, "vetoes": vetoes, "observations": observations}


def spec_from_contract(contract: dict, stage: str = "analyze",
                       extra_allowed: tuple[str, ...] = ()) -> dict:
    """从 layer_contract.json 装配 L0 规格；extra_allowed 登记评测注入的投影键。"""
    st = (contract.get("stages") or {}).get(stage) or {}
    allowed = list(st.get("allowed") or []) + list(extra_allowed)
    return {"required": list(st.get("required") or []), "allowed": allowed,
            "profile_key": "profile", "source_pointer": []}


# ── L2 措辞卫生 ──────────────────────────────────────────────────────────────

def _scan_strings(value: Any, path: str, out: list[tuple[str, str]]) -> list[tuple[str, str]]:
    if isinstance(value, str):
        out.append((path, value))
    elif isinstance(value, dict):
        for k, v in value.items():
            _scan_strings(v, f"{path}.{k}" if path else str(k), out)
    elif isinstance(value, (list, tuple)):
        for i, v in enumerate(value):
            _scan_strings(v, f"{path}[{i}]", out)
    return out


def _is_exempt_path(path: str) -> bool:
    """书证引用路径豁免（逐字引文不参与措辞卫生判定）。"""
    if any(path.endswith(s) for s in L2_EXEMPT_SUFFIXES):
        return True
    parts = [p for p in re.split(r"[.\[\]]+", path) if p]
    exempt_keys = {"basis", "所本", "evidence", "source", "source_quote",
                   "classical_quotes", "quotes", "question"}
    return any(p in exempt_keys or p.endswith("basis") for p in parts)


def l2_hygiene(case: dict, spec: dict) -> dict:
    """单例 L2 扫描：禁用词命中 + 来源指针观察。不产出好坏分。"""
    violations: list[dict] = []
    if isinstance(case, dict):
        question = case.get("question")
        echoes = spec.get("question_echoes") or {}
        strings = [(p, t) for p, t in _scan_strings(case, "", [])
                   if not _is_exempt_path(p)]
        for path, text in strings:
            # 分句前仅遮蔽指定位置逐字引用的原题，保留同句其余断语供检查。
            if echoes and isinstance(question, str) and question and question in text:
                key = re.sub(r"\[\d+\]", "[]", path)
                for template in echoes.get(key, ()):
                    pattern = "^" + re.escape(template.format(question))
                    text = re.sub(pattern, template.format("…"), text, count=1, flags=re.MULTILINE)
            for sent in re.split(r"(?<=[。！？\n；;])", text):
                if any(mk in sent for mk in L2_HEDGE_MARKERS):
                    continue
                for token in BANNED_LITERAL:
                    if token in sent:
                        violations.append({"path": path, "token": token,
                                           "snippet": sent.strip()[:30]})
                for m in _BI_RE.finditer(sent):
                    violations.append({"path": path, "token": "必",
                                       "snippet": sent.strip()[max(0, m.start()-6):m.start()+8]})
    pointers = spec.get("source_pointer") or []
    present = [p for p in pointers if _resolve_path(case, p) not in (None, "", [], {})]
    return {
        "violations": violations,
        "source_pointer": {"present": bool(present), "paths": present,
                           "expected": pointers},
    }


# ── L1 对拍 ──────────────────────────────────────────────────────────────────

def _row_map(rows: list[dict]) -> dict[str, dict]:
    return {r["id"]: r for r in rows if isinstance(r, dict) and "id" in r}


def cross_check(existing_rows: list[dict], tiered_rows: list[dict],
                pass_ids: list[str]) -> dict:
    """同一集合上，既有 evaluator 与 tiered L1 逐例对拍 pct。

    只比对进入 L0 通过集的案例；pct 不一致即口径漂移，必须解释或回退。
    """
    ex = _row_map(existing_rows)
    td = _row_map(tiered_rows)
    rows_out, mismatches = [], []
    for cid in pass_ids:
        e, t = ex.get(cid), td.get(cid)
        if e is None or t is None:
            mismatches.append({"id": cid, "issue": "对拍缺行",
                               "existing": None if e is None else e.get("pct"),
                               "tiered": None if t is None else t.get("pct")})
            continue
        match = e.get("pct") == t.get("pct")
        rows_out.append({"id": cid, "existing_pct": e.get("pct"),
                         "tiered_pct": t.get("pct"), "match": match})
        if not match:
            mismatches.append({"id": cid, "existing_pct": e.get("pct"),
                               "tiered_pct": t.get("pct")})
    return {"compared": len(rows_out), "mismatches": mismatches, "rows": rows_out}


# ── 报告装配与落盘 ───────────────────────────────────────────────────────────

def assemble_report(*, subject: str, split: str, generated_command: str,
                    l0_results: list[dict], l1_existing: dict | None,
                    l1_tiered: dict | None, l2_results: list[dict],
                    cross: dict, notes: list[str] | None = None) -> dict:
    """装配三级评测报告；n 与否决分布由 L0 结果现算，不抄快照。"""
    n_total = len(l0_results)
    vetoed = [r for r in l0_results if not r["ok"]]
    pass_ids = [r["id"] for r in l0_results if r["ok"]]
    veto_dist: dict[str, int] = {}
    for r in vetoed:
        for v in r["vetoes"]:
            veto_dist[v["code"]] = veto_dist.get(v["code"], 0) + 1

    l2_violations = sum(len(r["l2"]["violations"]) for r in l2_results)
    l2_pointer_missing = sum(
        1 for r in l2_results if not r["l2"]["source_pointer"]["present"])

    def _l1_view(res: dict | None) -> dict | None:
        if not res:
            return None
        return {"label": res.get("label"), "model": res.get("model"),
                "avg": res.get("avg"), "n": res.get("n"),
                "min": res.get("min"), "max": res.get("max"),
                "dims": res.get("dims")}

    return {
        "meta": {
            "subject": subject,
            "set": split,
            "is_holdout": is_holdout_split(split),
            "generated_command": generated_command,
            "disclaimer": DISCLAIMER,
            "notes": notes or [],
        },
        "counts": {
            "n_total": n_total,
            "n_l0_veto": len(vetoed),
            "n_l1": len(pass_ids),
            "l0_veto_reason_distribution": veto_dist,
        },
        "l0": {
            "vetoed": [{"id": r["id"], "vetoes": r["vetoes"],
                        "observations": r["observations"]} for r in vetoed],
            "observations": {r["id"]: r["observations"] for r in l0_results
                             if r["observations"]},
        },
        "l1": {
            "existing_evaluator": _l1_view(l1_existing),
            "tiered": _l1_view(l1_tiered),
            "note": "L1 复用既有古籍案例对齐分；不改计分口径、expected 与 split。",
        },
        "l2": {
            "violation_count": l2_violations,
            "cases_missing_source_pointer": l2_pointer_missing,
            "cases": [{"id": r["id"], "violations": r["l2"]["violations"],
                       "source_pointer": r["l2"]["source_pointer"]}
                      for r in l2_results],
            "note": "L2 只查禁用词与来源指针，不评好坏分。",
        },
        "cross_check": cross,
    }


def write_report(report: dict, out_path: Path | str) -> Path:
    """落盘评测产物（data/cache/，整目录 gitignore）。"""
    p = Path(out_path)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n",
                 encoding="utf-8")
    return p
