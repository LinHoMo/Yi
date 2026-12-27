# -*- coding: utf-8 -*-
"""第七百九十五批：六爻流派/异说注册面只读单测。

覆盖 `data/rules/divergences.json` 与 `data/rules/schools.json`：
  · canonical ID 唯一、科前缀正确、不跨科引用；
  · external_ref 与真源条目对齐（27 条裁决 + OC001–OC008）；
  · kind/status 合法；evidence 锚点真读底本行回验；
  · affected_fields 取自真实 chart/analyze 顶层键；
  · default profile 唯一且 implemented；registered profile 的 decisions 指向未实现分支；
  · adjudications.json 除新增 kind/kind_note 外语义不变（git HEAD 快照 deep-equal）；
  · 内存负例 ≥5 条全判红并打印证据。

本测试只读数据与真源文件，不改引擎、不改案例、不改评分口径。
"""
from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

# 控制台编码守卫（GBK/cp936 下中文产物不退化为乱码字节）。
try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

DISC = Path(__file__).resolve().parents[1]          # liuyao/
ROOT = DISC.parent                                   # 仓库根 Yi/

RULES = DISC / "data" / "rules"
DIV_PATH = RULES / "divergences.json"
SCHOOLS_PATH = RULES / "schools.json"
ADJ_PATH = RULES / "domain" / "adjudications.json"
OC_PATH = RULES / "open_conflict.json"

VALID_KINDS = {
    "school_dispute",
    "version_variance",
    "source_corruption",
    "wording_variance",
    "unclassified",
}
VALID_STATUSES = {
    "settled_by_source",
    "settled_by_engine",
    "frozen_by_user",
    "open",
    "registered_not_implemented",
}

# 真实 chart/analyze 顶层键（2026-11-20 探针实跑取值）：
#   cd liuyao && python scripts/chart.py --mode time --datetime "2026-11-20 10:00"
#       --question "占出行是否顺利" -o scratch/registry_probe_chart.json
#   python scripts/analyze.py scratch/registry_probe_chart.json -o scratch/registry_probe_analyze.json
# 取两 JSON 顶层键并集；affected_fields 必须是其子集。
REAL_FIELDS = {
    "advanced_analysis",
    "analysis_hints",
    "bing_yao",
    "changed_hexagram",
    "chart_summary",
    "conclusion",
    "divination_time",
    "empty_branches",
    "method",
    "original_hexagram",
    "question",
    "shensha_panel",
    "thinking_chain",
    "trigram_interpretation",
    "xiang",
    "profile",
    # 808 批：工程元数据三键（analyze 层）
    "warnings",
    "rule_set_version",
    "lineage",
}

_PUNCT = "，。、「」：；！？﹕﹖（）()\t 　﹐﹐·—…《》〈〉\"'“”‘’"


def _norm(x: str) -> str:
    return re.sub(rf"[{re.escape(_PUNCT)}]", "", x or "")


def _load(path: Path) -> dict:
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


# Windows 下 git 可能不在 PATH：先 `shutil.which` 找 PATH，再回退默认安装位置；
# 两路都失败返回 None，用例据此 skip——不得裸调 "git"（git 缺失时会 WinError 2）。
GIT_FALLBACK = r"C:\Program Files\Git\cmd\git.exe"


def _git_exe() -> str | None:
    found = shutil.which("git")
    if found:
        return found
    if Path(GIT_FALLBACK).exists():
        return GIT_FALLBACK
    return None


def _resolve_ref(ref: str) -> Path | None:
    """把 `路径/#L行号` 形态的 ref 解析为仓库内文件路径。"""
    path_part = ref.split("#", 1)[0]
    if not path_part:
        return None
    cand = ROOT / path_part
    return cand if cand.exists() else None


def _ref_line(ref: str) -> str | None:
    m = re.search(r"#L(\d+)$", ref)
    if not m:
        return None
    fp = _resolve_ref(ref)
    if fp is None:
        return None
    lines = fp.read_text(encoding="utf-8").splitlines()
    n = int(m.group(1))
    if n < 1 or n > len(lines):
        return None
    return lines[n - 1]


def _evidence_ok(ev: dict) -> tuple[bool, str]:
    if not ev.get("ref") or not ev.get("anchor"):
        return False, "evidence 缺 ref/anchor"
    line = _ref_line(ev["ref"])
    if line is None:
        return False, f"ref 不可达或行号越界：{ev['ref']}"
    if _norm(ev["anchor"]) not in _norm(line):
        return False, f"锚点不在该行：{ev['ref']} | {ev['anchor']}"
    return True, ""


# ---------------------------------------------------------------------------
# 通用校验器：正向测试与内存负例共用，返回错误信息列表（空＝通过）。
# ---------------------------------------------------------------------------

def validate(div: dict, schools: dict, adj: dict, oc: dict) -> list[str]:
    errors: list[str] = []
    entries = div.get("entries", [])
    profiles = schools.get("profiles", [])

    ids: list[str] = []
    alias_map: dict[str, str] = {}
    adj_ids = {e["id"] for e in adj["entries"]}
    oc_ids = {c["id"] for c in oc["conflicts"]}
    profile_ids = {p["id"] for p in profiles}

    for e in entries:
        eid = e.get("id", "<missing-id>")
        ids.append(eid)

        # ID 体例：科前缀、不跨科。
        if not eid.startswith("liuyao."):
            errors.append(f"{eid}: ID 未以 liuyao. 开头")
        if "bazi." in eid:
            errors.append(f"{eid}: 跨科引用 bazi.")

        # kind/status 合法；unclassified 仅在 open + needs_review 时允许。
        if e.get("kind") not in VALID_KINDS:
            errors.append(f"{eid}: 非法 kind={e.get('kind')!r}")
        if e.get("status") not in VALID_STATUSES:
            errors.append(f"{eid}: 非法 status={e.get('status')!r}")
        if e.get("kind") == "unclassified" and not (
            e.get("status") == "open" and e.get("needs_review") is True
        ):
            errors.append(f"{eid}: unclassified 必须 status=open 且 needs_review=true")

        # external_ref 对齐真源。
        ext = e.get("external_ref", "")
        if "adjudications.json#" in ext:
            frag = ext.split("#", 1)[1]
            if frag != eid:
                errors.append(f"{eid}: external_ref 片段 {frag} 与 id 不一致")
            if eid not in adj_ids:
                errors.append(f"{eid}: external_ref 指向不存在的裁决条目")
        elif "open_conflict.json#" in ext:
            frag = ext.split("#", 1)[1]
            if frag not in oc_ids:
                errors.append(f"{eid}: external_ref 指向不存在的 OC 条目 {frag}")
            if not re.match(r"^liuyao\.oc\d{3}_", eid):
                errors.append(f"{eid}: OC 条目 id 体例不符：{eid}")
        elif "liuyao_open_conflicts_for_decision.md#" in ext:
            pass  # OC008 仅散文篇登记
        else:
            errors.append(f"{eid}: external_ref 未指向已登记真源：{ext}")

        # 跨科引用扫描。
        if "bazi/" in ext or "bazi." in ext:
            errors.append(f"{eid}: external_ref 跨科引用 bazi")

        # affected_fields 真实存在。
        for fld in e.get("affected_fields", []):
            if fld not in REAL_FIELDS:
                errors.append(f"{eid}: affected_field {fld!r} 不在真实顶层键集合")

        # schools / engine_choice.profile 必须存在。
        for sid in e.get("schools", []):
            if sid not in profile_ids:
                errors.append(f"{eid}: schools 指向未登记 profile {sid}")
        ec = e.get("engine_choice", {})
        if ec.get("profile") and ec["profile"] not in profile_ids:
            errors.append(f"{eid}: engine_choice.profile 未登记 {ec['profile']}")

        # evidence 回验。
        if e.get("evidence_status") == "no_verbatim_source":
            if not e.get("no_source_reason"):
                errors.append(f"{eid}: no_verbatim_source 缺 no_source_reason")
        else:
            evs = e.get("evidence", [])
            if not evs:
                errors.append(f"{eid}: verbatim 条目缺 evidence")
            for ev in evs:
                ok, msg = _evidence_ok(ev)
                if not ok:
                    errors.append(f"{eid}: {msg}")

        # alias 归一化登记。
        for alias in e.get("aliases", []):
            norm_alias = re.sub(r"\s+", "", alias).lower()
            if norm_alias in alias_map:
                errors.append(f"{eid}: alias 重复 {alias}（与 {alias_map[norm_alias]} 冲突）")
            if norm_alias == eid:
                errors.append(f"{eid}: alias 不得等于 canonical id")
            alias_map[norm_alias] = eid

    # ID 唯一。
    dup = {x for x in ids if ids.count(x) > 1}
    for x in sorted(dup):
        errors.append(f"重复 canonical id：{x}")

    # alias 不得与任何 canonical id 冲突。
    id_set = set(ids)
    for alias, owner in alias_map.items():
        if alias in id_set:
            errors.append(f"alias {alias} 与 canonical id 冲突（owner={owner}）")

    # profile 校验。
    default_profiles = [p for p in profiles if p.get("is_default")]
    if len(default_profiles) != 1:
        errors.append(f"default profile 不唯一：{len(default_profiles)} 条 is_default=true")
    else:
        dp = default_profiles[0]
        if dp.get("status") != "implemented":
            errors.append(f"default profile {dp['id']} 必须 status=implemented")
        if schools.get("default_profile") != dp["id"]:
            errors.append("default_profile 字段与 is_default 条目不一致")

    div_by_id = {e["id"]: e for e in entries}
    for p in profiles:
        pid = p.get("id", "<missing>")
        if not pid.startswith("liuyao.profile."):
            errors.append(f"{pid}: profile id 体例不符")
        if p.get("status") not in {"implemented", "registered"}:
            errors.append(f"{pid}: 非法 profile status={p.get('status')!r}")
        for ev in p.get("evidence", []):
            ok, msg = _evidence_ok(ev)
            if not ok:
                errors.append(f"{pid}: {msg}")
        for dec in p.get("decisions", []):
            did = dec.get("divergence")
            if did not in div_by_id:
                errors.append(f"{pid}: decision 指向未登记分歧 {did}")
                continue
            div_entry = div_by_id[did]
            # registered profile：所选分支必须与引擎已实现分支不同。
            if p.get("status") == "registered":
                ec = div_entry.get("engine_choice", {})
                if ec.get("implemented") and dec.get("choice") == ec.get("choice"):
                    errors.append(f"{pid}: registered 选择了已实现分支 {did}={dec.get('choice')}")

    return errors


# ---------------------------------------------------------------------------
# 正向测试
# ---------------------------------------------------------------------------

def _load_all() -> tuple[dict, dict, dict, dict]:
    return _load(DIV_PATH), _load(SCHOOLS_PATH), _load(ADJ_PATH), _load(OC_PATH)


def test_registry_validator_clean():
    div, schools, adj, oc = _load_all()
    errors = validate(div, schools, adj, oc)
    assert not errors, "注册面校验失败：\n" + "\n".join(errors)


def test_registration_count_alignment():
    div, schools, adj, oc = _load_all()
    adj_ids = {e["id"] for e in adj["entries"]}
    oc_ids = {c["id"] for c in oc["conflicts"]}
    div_entries = div["entries"]

    adj_backed = [e for e in div_entries if "adjudications.json#" in e["external_ref"]]
    oc_backed = [e for e in div_entries if "open_conflict.json#" in e["external_ref"]]
    prose_only = [e for e in div_entries if "liuyao_open_conflicts_for_decision.md#" in e["external_ref"]]

    assert len(adj_backed) == len(adj_ids) == 27
    assert {e["external_ref"].split("#", 1)[1] for e in adj_backed} == adj_ids
    assert len(oc_backed) == len(oc_ids) == 7
    assert {e["external_ref"].split("#", 1)[1] for e in oc_backed} == oc_ids
    assert len(prose_only) == 1 and prose_only[0]["id"] == "liuyao.oc008_cross_dup_shadow"
    assert div["count"] == len(div_entries) == 35


def test_default_profile_unique_and_implemented():
    _, schools, _, _ = _load_all()
    defaults = [p for p in schools["profiles"] if p["is_default"]]
    assert len(defaults) == 1
    dp = defaults[0]
    assert dp["status"] == "implemented"
    assert schools["default_profile"] == dp["id"]
    registered = [p for p in schools["profiles"] if p["status"] == "registered"]
    assert {p["id"] for p in registered} == {
        "liuyao.profile.huozhulin", "liuyao.profile.huangjince", "liuyao.profile.yiyin"}
    assert {p["id"] for p in schools["profiles"] if p["status"] == "implemented"} == {
        dp["id"], "liuyao.profile.yimao"}


def test_adjudications_semantic_unchanged_after_patch():
    """去掉 kind/kind_note 后，与 git HEAD 快照 deep-equal。

    快照口径：第七百九十五批开始时 `git diff --stat HEAD --
    liuyao/data/rules/domain/adjudications.json` 为空，盘上副本即 HEAD 版本；
    若后续 HEAD 被推进，本断言以 git HEAD 快照为准（真源条目不得被本轮改动）。
    """
    adj_current = _load(ADJ_PATH)
    exe = _git_exe()
    if exe is None:
        pytest.skip("找不到 git（PATH 与 C:\\Program Files\\Git\\cmd\\git.exe 都失败），HEAD 快照比对跳过")
    head = subprocess.run(
        [exe, "show", f"HEAD:{ADJ_PATH.relative_to(ROOT).as_posix()}"],
        cwd=ROOT, capture_output=True, check=True, encoding="utf-8",
    )
    adj_head = json.loads(head.stdout)

    def strip_new_fields(data: dict) -> dict:
        for e in data["entries"]:
            e.pop("kind", None)
            e.pop("kind_note", None)
        return data

    assert strip_new_fields(json.loads(json.dumps(adj_current))) == strip_new_fields(
        json.loads(json.dumps(adj_head))
    )
    # 27 条全部补了 kind；仅 unclassified 条目带 kind_note。
    for e in adj_current["entries"]:
        assert "kind" in e, f"{e['id']} 缺 kind"
    notes = [e["id"] for e in adj_current["entries"] if "kind_note" in e]
    assert notes == ["liuyao.six_break_evidence"]


# ---------------------------------------------------------------------------
# 内存负例：每条必须被校验器判红并打印证据。
# ---------------------------------------------------------------------------

def _deep_copy(obj):
    return json.loads(json.dumps(obj))


def _make_base():
    div, schools, adj, oc = _load_all()
    return _deep_copy(div), _deep_copy(schools), adj, oc


def test_negative_duplicate_id():
    div, schools, adj, oc = _make_base()
    div["entries"][1]["id"] = div["entries"][0]["id"]  # 制造重复 id
    errors = validate(div, schools, adj, oc)
    assert any("重复 canonical id" in e for e in errors), errors
    print("负例证据：", [e for e in errors if "重复" in e])


def test_negative_dangling_alias():
    div, schools, adj, oc = _make_base()
    # 别名归一化后撞另一 canonical id（悬空/冲突别名），必须判红。
    other_id = div["entries"][1]["id"]
    div["entries"][0]["aliases"] = [other_id]
    errors = validate(div, schools, adj, oc)
    assert any("alias" in e for e in errors), errors
    print("负例证据：", [e for e in errors if "alias" in e])


def test_negative_illegal_kind():
    div, schools, adj, oc = _make_base()
    div["entries"][0]["kind"] = "astrology_school"
    errors = validate(div, schools, adj, oc)
    assert any("非法 kind" in e for e in errors), errors
    print("负例证据：", [e for e in errors if "非法 kind" in e])


def test_negative_default_conflict():
    div, schools, adj, oc = _make_base()
    schools["profiles"][1]["is_default"] = True  # 两条默认
    errors = validate(div, schools, adj, oc)
    assert any("default profile 不唯一" in e for e in errors), errors
    print("负例证据：", [e for e in errors if "default" in e])


def test_negative_cross_discipline():
    div, schools, adj, oc = _make_base()
    div["entries"][0]["external_ref"] = "bazi/data/rules/domain/adjudications.json#x"
    div["entries"][0]["id"] = "bazi.cross_ref"
    errors = validate(div, schools, adj, oc)
    assert any("跨科" in e or "bazi." in e for e in errors), errors
    print("负例证据：", [e for e in errors if "跨科" in e or "bazi." in e])


def test_negative_evidence_anchor_missing():
    div, schools, adj, oc = _make_base()
    div["entries"][0]["evidence"][0]["anchor"] = "不存在的片段甲乙丙"
    errors = validate(div, schools, adj, oc)
    assert any("锚点不在该行" in e for e in errors), errors
    print("负例证据：", [e for e in errors if "锚点" in e])


def test_negative_registered_takes_implemented_branch():
    div, schools, adj, oc = _make_base()
    # 找一条 engine 已实现的分歧，让 registered profile 选同一个 choice。
    target = next(e for e in div["entries"] if e["engine_choice"].get("implemented"))
    reg = next(p for p in schools["profiles"] if p["status"] == "registered")
    reg["decisions"] = [{"divergence": target["id"], "choice": target["engine_choice"]["choice"]}]
    errors = validate(div, schools, adj, oc)
    assert any("registered 选择了已实现分支" in e for e in errors), errors
    print("负例证据：", [e for e in errors if "已实现分支" in e])
