# -*- utf-8 -*-
"""八字流派/异说注册面自检测试（第七百九十四批 · 原生 pytest，只读不写盘）。

判据（对应冻结规格 §3.2/§3.3 与门禁 §5.2 的八字侧子集）：

  ① JSON 可解析；schema/discipline 正确；`count` 与 entries 数一致；
  ② canonical ID 全局唯一、全部以 `bazi.` 开头、不含 `liuyao.`；
  ③ `aliases` 归一化（小写、去空格）后互不冲突、不等于任何 canonical ID 或别名，
     且每个 alias 能解析回唯一条目；
  ④ `kind` / `status` / `evidence_status` 合法；`unclassified` 仅当 `open` 且
     `needs_review=true`；verbatim 条目至少一条 evidence；no_verbatim_source 必有理由；
  ⑤ 书证回验：每条 `evidence.ref` 的 `#Lnn` 指向文件存在且该行含 `anchor`（真读文件）；
  ⑥ `affected_fields` 全部在真实 chart/analyze 顶层键内（实跑一例 fixture）；
  ⑦ `default_profile` 唯一且 `is_default` 恰一条；registered profile 的 decisions
     全部指向未实现分支；engine_default 的 decisions 与引擎现选一致；
  ⑧ 不得跨科引用；`schools` / `engine_choice.profile` 必须在册。

负例自证（内存注入纯函数校验器，≥5 条）：重复 ID / 悬空别名 / 非法 kind /
两条 is_default / 未登记差异 / 跨科引用 / 书证锚点失配——每条打印「判红=True」。
"""
from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

if sys.stdout.encoding and sys.stdout.encoding.lower() not in ("utf-8", "utf8"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parents[2]
RULES = ROOT / "bazi" / "data" / "rules"
DIV_PATH = RULES / "divergences.json"
SCH_PATH = RULES / "schools.json"

VALID_KINDS = {
    "school_dispute", "version_variance", "source_corruption",
    "wording_variance", "unclassified",
}
VALID_STATUSES = {
    "settled_by_source", "settled_by_engine", "frozen_by_user",
    "open", "registered_not_implemented",
}
VALID_EVIDENCE = {"verbatim", "no_verbatim_source"}
DISCIPLINE = "bazi"
PREFIX = "bazi."

def _load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def _norm_alias(alias: str) -> str:
    return re.sub(r"\s+", "", str(alias)).lower()


def _parse_ref(ref: str) -> tuple[str, int | None]:
    if "#L" not in ref:
        return ref, None
    rel, line = ref.rsplit("#L", 1)
    return rel, int(line) if line.isdigit() else None


_FIXTURE_CODE = r"""
import json, sys
from pathlib import Path
root = Path(r"%ROOT%")
sys.path.insert(0, str(root / "bazi" / "scripts"))
sys.path.insert(0, str(root / "bazi" / "core"))
from chart import chart_from_pillars
from analyze import analyze
chart = chart_from_pillars({"year": "壬寅", "month": "丁未", "day": "丙寅", "hour": "壬辰"})
result = analyze(chart)
print(json.dumps(sorted(set(chart.keys()) | set(result.keys())), ensure_ascii=False))
"""


def real_top_level_keys() -> set[str]:
    """子进程实跑一例 fixture，取 chart/analyze 顶层键并集（只读，不写盘）。

    两科 `yishu_core`／`chart`／`analyze` 同名，单进程先绑先赢会污染
    （见 subject_pytest_test.py 说明）；这里照仓库隔离范式起独立子进程取键。
    """
    code = _FIXTURE_CODE.replace("%ROOT%", str(ROOT))
    proc = subprocess.run(
        [sys.executable, "-c", code],
        cwd=str(ROOT), capture_output=True, text=True,
        encoding="utf-8", errors="replace",
    )
    assert proc.returncode == 0, f"fixture 子进程失败：{proc.stderr[-800:]}"
    keys = set(json.loads(proc.stdout.strip().splitlines()[-1]))
    assert keys, "fixture 未产出任何顶层键——扫描面失效"
    return keys


def validate_div(
    div: dict,
    schools: dict,
    valid_fields: set[str],
    alias_index: dict[str, str] | None = None,
) -> list[str]:
    """纯函数校验器：返回失败明细列表；空列表即通过。

    `alias_index` 为可选的外部别名→条目索引（供负例注入悬空别名）；
    正式盘内别名一律由条目自身的 `aliases` 归一化解析。
    """
    fails: list[str] = []
    entries = div.get("entries") or []

    if div.get("schema") != "yi-divergences/1":
        fails.append(f"schema 非法：{div.get('schema')!r}")
    if div.get("discipline") != DISCIPLINE:
        fails.append(f"discipline 应为 {DISCIPLINE}：{div.get('discipline')!r}")
    if div.get("count") != len(entries):
        fails.append(f"count={div.get('count')} 与 entries 数 {len(entries)} 不一致")

    ids: list[str] = []
    alias_map: dict[str, str] = {}
    profile_ids = {p["id"] for p in schools.get("profiles", [])}

    for e in entries:
        eid = e.get("id", "")
        ids.append(eid)

        if not eid.startswith(PREFIX):
            fails.append(f"{eid!r} 未以 {PREFIX} 开头")
        if "liuyao." in eid:
            fails.append(f"{eid!r} 跨科引用 liuyao")

        if e.get("kind") not in VALID_KINDS:
            fails.append(f"{eid} kind 非法：{e.get('kind')!r}")
        if e.get("status") not in VALID_STATUSES:
            fails.append(f"{eid} status 非法：{e.get('status')!r}")
        if e.get("evidence_status") not in VALID_EVIDENCE:
            fails.append(f"{eid} evidence_status 非法：{e.get('evidence_status')!r}")
        if e.get("kind") == "unclassified":
            if e.get("status") != "open" or not e.get("needs_review"):
                fails.append(f"{eid} unclassified 仅允许 open+needs_review=true")

        if e.get("evidence_status") == "verbatim":
            if not e.get("evidence"):
                fails.append(f"{eid} verbatim 但 evidence 为空")
        if e.get("evidence_status") == "no_verbatim_source":
            if not e.get("no_source_reason"):
                fails.append(f"{eid} no_verbatim_source 缺 no_source_reason")

        for ev in e.get("evidence") or []:
            rel, line = _parse_ref(ev.get("ref", ""))
            if "liuyao/" in rel:
                fails.append(f"{eid} 书证跨科引用 liuyao")
            if line is None:
                fails.append(f"{eid} 书证 ref 缺 #Lnn：{ev.get('ref')!r}")
                continue
            fpath = ROOT / rel
            if not fpath.exists():
                fails.append(f"{eid} 书证文件不存在：{rel}")
                continue
            lines = fpath.read_text(encoding="utf-8").splitlines()
            if line > len(lines):
                fails.append(f"{eid} 书证行号越界：{rel}#L{line}")
                continue
            if ev.get("anchor", "") not in lines[line - 1]:
                fails.append(f"{eid} 锚点 {ev.get('anchor')!r} 不在 {rel}#L{line}")

        for field in e.get("affected_fields") or []:
            if field not in valid_fields:
                fails.append(f"{eid} affected_field {field!r} 不在真实顶层键内")

        choice = e.get("engine_choice") or {}
        if choice.get("profile") and choice["profile"] not in profile_ids:
            fails.append(f"{eid} engine_choice.profile 未在册：{choice.get('profile')!r}")
        for s in e.get("schools") or []:
            if s not in profile_ids:
                fails.append(f"{eid} schools 未在册：{s!r}")

        for alias in e.get("aliases") or []:
            na = _norm_alias(alias)
            if na in alias_map:
                fails.append(f"alias {alias!r} 与 {alias_map[na]!r} 归一化后冲突")
            alias_map[na] = eid

    # ID 唯一
    seen: dict[str, int] = {}
    for eid in ids:
        seen[eid] = seen.get(eid, 0) + 1
    for eid, n in seen.items():
        if n > 1:
            fails.append(f"canonical ID 重复：{eid!r} ×{n}")

    # alias 不得等于 canonical id；alias 必须能解析回条目
    id_set = set(ids)
    for na, eid in alias_map.items():
        if na in {_norm_alias(i) for i in id_set}:
            fails.append(f"alias {na!r} 与 canonical ID 冲突")
        if eid not in id_set:
            fails.append(f"alias {na!r} 悬空：指向不存在的条目 {eid!r}")

    for na, eid in (alias_index or {}).items():
        if eid not in id_set:
            fails.append(f"alias {na!r} 悬空：指向不存在的条目 {eid!r}")

    return fails


def validate_schools(div: dict, schools: dict) -> list[str]:
    fails: list[str] = []
    entries = {e["id"]: e for e in div.get("entries") or []}
    profiles = schools.get("profiles", [])
    profile_ids = {p["id"] for p in profiles}

    if schools.get("schema") != "yi-school-profiles/1":
        fails.append(f"schools schema 非法：{schools.get('schema')!r}")
    if schools.get("discipline") != DISCIPLINE:
        fails.append(f"schools discipline 应为 {DISCIPLINE}")

    defaults = [p["id"] for p in profiles if p.get("is_default")]
    if len(defaults) != 1:
        fails.append(f"is_default 恰一条，实为 {defaults}")
    if schools.get("default_profile") not in profile_ids:
        fails.append(f"default_profile 未在册：{schools.get('default_profile')!r}")
    elif defaults and schools["default_profile"] != defaults[0]:
        fails.append("default_profile 与 is_default 条目不一致")

    for p in profiles:
        if p.get("status") not in {"implemented", "registered"}:
            fails.append(f"{p['id']} profile status 非法：{p.get('status')!r}")
        if p.get("is_default") and p.get("status") != "implemented":
            fails.append(f"{p['id']} 默认口径必须 implemented")
        for d in p.get("decisions") or []:
            did = d.get("divergence")
            if did not in entries:
                fails.append(f"{p['id']} decision 指向未登记分歧：{did!r}")
                continue
            ent = entries[did]
            engine_choice = (ent.get("engine_choice") or {}).get("choice")
            if p["status"] == "registered":
                if d.get("choice") == engine_choice:
                    fails.append(f"{p['id']} registered 口径不得指向已实现分支：{did}")
            elif p.get("is_default"):
                if d.get("choice") != engine_choice:
                    fails.append(f"{p['id']} 默认口径 decision {did} 与引擎现选不一致")
            elif d.get("choice") not in ent.get("choices", []) or p["id"] not in ent.get("schools", []):
                fails.append(f"{p['id']} 备选实现 {did} 的选项或流派归属未登记")
    return fails


# ---- 正例 ----

def test_registry_files_parse_and_count():
    div = _load(DIV_PATH)
    schools = _load(SCH_PATH)
    assert div["entries"], "divergences 条目为 0——扫描面失效"
    assert schools["profiles"], "profiles 条目为 0——扫描面失效"
    assert div["count"] == len(div["entries"])


def test_canonical_ids_unique_and_prefixed():
    div = _load(DIV_PATH)
    ids = [e["id"] for e in div["entries"]]
    assert len(ids) == len(set(ids)), "canonical ID 有重复"
    assert all(i.startswith("bazi.") for i in ids)
    assert not any("liuyao." in i for i in ids)


def test_aliases_normalized_unique_resolvable():
    div = _load(DIV_PATH)
    ids = {e["id"] for e in div["entries"]}
    alias_map: dict[str, str] = {}
    for e in div["entries"]:
        for alias in e.get("aliases") or []:
            na = _norm_alias(alias)
            assert na not in alias_map, f"alias 归一化冲突：{alias}"
            assert na not in {_norm_alias(i) for i in ids}, f"alias 撞 canonical ID：{alias}"
            alias_map[na] = e["id"]
    assert alias_map, "一条 alias 都没有——归一化校验面失效"
    assert set(alias_map.values()) <= ids


def test_kind_status_evidence_legal():
    div = _load(DIV_PATH)
    for e in div["entries"]:
        assert e["kind"] in VALID_KINDS, e["id"]
        assert e["status"] in VALID_STATUSES, e["id"]
        assert e["evidence_status"] in VALID_EVIDENCE, e["id"]
        if e["kind"] == "unclassified":
            assert e["status"] == "open" and e.get("needs_review"), e["id"]
        if e["evidence_status"] == "verbatim":
            assert e.get("evidence"), e["id"]
        if e["evidence_status"] == "no_verbatim_source":
            assert e.get("no_source_reason"), e["id"]


def test_evidence_refs_resolve_to_anchor():
    div = _load(DIV_PATH)
    schools = _load(SCH_PATH)
    fields = real_top_level_keys()
    fails = validate_div(div, schools, fields)
    assert not fails, "\n".join(fails)


def test_affected_fields_in_real_output():
    div = _load(DIV_PATH)
    fields = real_top_level_keys()
    for e in div["entries"]:
        for field in e.get("affected_fields") or []:
            assert field in fields, f"{e['id']} 的 {field!r} 不在顶层键 {sorted(fields)}"


def test_schools_default_and_registered_decisions():
    div = _load(DIV_PATH)
    schools = _load(SCH_PATH)
    fails = validate_schools(div, schools)
    assert not fails, "\n".join(fails)
    defaults = [p for p in schools["profiles"] if p.get("is_default")]
    assert len(defaults) == 1
    assert defaults[0]["status"] == "implemented"


def test_no_cross_discipline_references():
    div = _load(DIV_PATH)
    for e in div["entries"]:
        assert "liuyao" not in e["id"]
        for ev in e.get("evidence") or []:
            assert "liuyao/" not in ev["ref"]
        for s in e.get("schools") or []:
            assert s.startswith("bazi.")


# ---- 负例自证（纯函数校验器，内存注入，不写盘） ----

def _base_case():
    div = _load(DIV_PATH)
    schools = _load(SCH_PATH)
    fields = real_top_level_keys()
    return div, schools, fields


def _red(case_name: str, fails: list[str]) -> bool:
    red = bool(fails)
    print(f"  负例「{case_name}」判红={red}，明细 {len(fails)} 条")
    return red


def test_negative_cases_validator_catches():
    div, schools, fields = _base_case()

    # ① 重复 ID
    d1 = json.loads(json.dumps(div))
    d1["entries"][1]["id"] = d1["entries"][0]["id"]
    f1 = validate_div(d1, schools, fields)
    assert _red("重复 ID", f1)
    assert any("重复" in x for x in f1)

    # ② 悬空别名（外部别名索引指向不存在的条目）
    d2 = json.loads(json.dumps(div))
    f2 = validate_div(d2, schools, fields, alias_index={"ghost_alias_xyz": "bazi.nonexistent.entry"})
    assert _red("悬空别名", f2)
    assert any("悬空" in x for x in f2)

    # ③ 非法 kind
    d3 = json.loads(json.dumps(div))
    d3["entries"][0]["kind"] = "magic_school"
    f3 = validate_div(d3, schools, fields)
    assert _red("非法 kind", f3)
    assert any("kind 非法" in x for x in f3)

    # ④ 两条 is_default
    s4 = json.loads(json.dumps(schools))
    s4["profiles"][1]["is_default"] = True
    f4 = validate_schools(div, s4)
    assert _red("两条 is_default", f4)
    assert any("is_default" for x in f4)

    # ⑦ 未登记差异：profile decision 指向不存在的 divergence
    s7 = json.loads(json.dumps(schools))
    s7["profiles"][0]["decisions"].append(
        {"divergence": "bazi.ghost.nonexistent", "choice": "ghost_choice"})
    f7 = validate_schools(div, s7)
    assert _red("未登记差异", f7)
    assert any("未登记分歧" in x for x in f7)

    # ⑤ 跨科引用
    d5 = json.loads(json.dumps(div))
    d5["entries"][0]["id"] = "liuyao." + d5["entries"][0]["id"]
    f5 = validate_div(d5, schools, fields)
    assert _red("跨科引用", f5)
    assert any("跨科" in x or "liuyao" in x for x in f5)

    # ⑥ 书证锚点失配（附加负例）
    d6 = json.loads(json.dumps(div))
    d6["entries"][0]["evidence"][0]["anchor"] = "不存在的锚点串"
    f6 = validate_div(d6, schools, fields)
    assert _red("书证锚点失配", f6)
    assert any("锚点" in x for x in f6)
