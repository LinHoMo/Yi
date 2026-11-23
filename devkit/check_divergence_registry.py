# -*- coding: utf-8 -*-
"""流派/异说注册面跨科门（第七百九十六批）。

两科注册面真源：
  八字 `bazi/data/rules/{divergences.json, schools.json}`
  六爻 `liuyao/data/rules/{divergences.json, schools.json}` +
       `liuyao/data/rules/domain/adjudications.json`（27 条裁决，以 external_ref 被引用）

九条判据：

  1. **canonical ID 唯一**：两科 divergence `id` 全局唯一；schools profile `id` 全局唯一；
     divergence `id` 与六爻裁决 `id` 重叠时，必须以 `external_ref` 指向该裁决条目
     （复制条目才判红；引用允许）。
  2. **别名不冲突且可追溯**：`aliases` 不得撞任何 canonical id、不得重复；每条别名必须
     挂在一个在册 canonical 条目上（盘上别名是人读异名，归属其携带条目）。
  3. **书证可回验**：`evidence.ref` 形如 `<repo 相对文件>#L<行号>`；文件存在、行号存在、
     `anchor`（≤30 字）是该行逐字（去标点空白归一）子串；无逐字书证的条目必须显式
     `evidence_status=no_verbatim_source` 且带 `no_source_reason`。
  4. **kind 枚举合法**：`school_dispute|version_variance|source_corruption|wording_variance|
     unclassified`；`unclassified` 仅当 `status=open` 且 `needs_review=true`。
  5. **默认口径唯一且已实现**：`default_profile` 恰有 1 条对得上；该 profile
     `status=implemented`；不得存在两个 `is_default`。
  6. **profile 不静默混用**：divergence `engine_choice.profile`（若有）必须是已登记
     profile；schools decision 的 `divergence` 必须已登记；未实现（registered）profile
     的选择不得与默认/已实现 profile 在同一异说上的选择重合。
  7. **跨科误用**：八字文件不得出现 `liuyao.` 前缀 id 或 `liuyao/` 路径；六爻反之。
  8. **affected_fields 真实性**：声明字段必须在该科 `layer_contract.json` 对应段键白名单内
     （八字 analyze 段；六爻 analyze/render 段）。契约尚未登记的 `profile` 键记 pending，
     不判红（第七百九十七批契约扩面窗口）。
  9. **四方一致**：`references/<科>_school_profiles.md` 列出的 profile id 集合与
     `schools.json` 完全一致；`tests/divergence_registry_test.py` 存在且被根测试面登记
     （bridge 名单或原生 pytest 收集）。

用法：

    python devkit/check_divergence_registry.py            # 全量（默认）
    python devkit/check_divergence_registry.py --selftest # 内存负例自证（不写盘、不留夹具）
    python devkit/check_divergence_registry.py --help

退出码：全绿 0；任一判据失败 1；参数/用法错误 2。
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

KINDS = ("school_dispute", "version_variance", "source_corruption",
         "wording_variance", "unclassified")
EVIDENCE_STATUS_VERBATIM = "verbatim"
EVIDENCE_STATUS_NONE = "no_verbatim_source"

SUBJECTS = {
    "bazi": {
        "div": ROOT / "bazi" / "data" / "rules" / "divergences.json",
        "schools": ROOT / "bazi" / "data" / "rules" / "schools.json",
        "contract": ROOT / "bazi" / "data" / "rules" / "layer_contract.json",
        "adjudications": None,
        "refs_doc": ROOT / "bazi" / "references" / "bazi_school_profiles.md",
        "test": ROOT / "bazi" / "tests" / "divergence_registry_test.py",
        "prefix": "bazi.",
        "other_prefix": "liuyao.",
        "other_path": "liuyao/",
    },
    "liuyao": {
        "div": ROOT / "liuyao" / "data" / "rules" / "divergences.json",
        "schools": ROOT / "liuyao" / "data" / "rules" / "schools.json",
        "contract": ROOT / "liuyao" / "data" / "rules" / "domain" / "layer_contract.json",
        "adjudications": ROOT / "liuyao" / "data" / "rules" / "domain" / "adjudications.json",
        "refs_doc": ROOT / "liuyao" / "references" / "liuyao_school_profiles.md",
        "test": ROOT / "liuyao" / "tests" / "divergence_registry_test.py",
        "prefix": "liuyao.",
        "other_prefix": "bazi.",
        "other_path": "bazi/",
    },
}

# 契约扩面窗口内允许暂挂的字段名（第七百九十七批新增 profile 输出键）。
PENDING_FIELDS = {"profile"}

REF_RE = re.compile(r"^(?P<file>.+)#L(?P<line>\d+)$")
PROFILE_ID_RE = re.compile(r"(?:bazi|liuyao)\.profile\.[A-Za-z0-9_]+")
BRIDGE_TEST = ROOT / "bridge_test.py"


def _force_utf8_stdio() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if hasattr(sys.stderr, "reconfigure"):
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")


def _norm(text: str) -> str:
    """归一：只留字母数字并小写（去标点/空白），与各科既有书证回验口径一致。"""
    return "".join(ch for ch in (text or "") if ch.isalnum()).lower()


def _load_json(path: Path) -> tuple[dict | None, str | None]:
    try:
        return json.loads(path.read_text(encoding="utf-8")), None
    except OSError as exc:
        return None, f"读不动 {path.relative_to(ROOT).as_posix()}：{exc}"
    except json.JSONDecodeError as exc:
        return None, f"JSON 解析失败 {path.relative_to(ROOT).as_posix()}：{exc}"


# ---------------------------------------------------------------------------
# 纯判据函数（selftest 以内存对象注入）
# ---------------------------------------------------------------------------

def check_id_uniqueness(divs: dict[str, list[dict]], profiles: dict[str, list[dict]],
                        adjudications: dict[str, list[dict]] | None) -> list[str]:
    """判据 1：divergence/profile id 全局唯一；与裁决重叠必须 external_ref 指向。"""
    problems: list[str] = []
    seen_div: dict[str, str] = {}
    for subj, entries in divs.items():
        for e in entries:
            eid = e.get("id")
            if not eid:
                problems.append(f"[{subj}] 存在缺 id 的 divergence 条目")
                continue
            if eid in seen_div:
                problems.append(f"divergence id 重复：{eid}（{seen_div[eid]} 与 {subj}）")
            else:
                seen_div[eid] = subj
    seen_prof: dict[str, str] = {}
    for subj, entries in profiles.items():
        for p in entries:
            pid = p.get("id")
            if not pid:
                problems.append(f"[{subj}] 存在缺 id 的 profile 条目")
                continue
            if pid in seen_prof:
                problems.append(f"profile id 重复：{pid}（{seen_prof[pid]} 与 {subj}）")
            else:
                seen_prof[pid] = subj

    if adjudications is not None:
        adj_ids = {a.get("id") for a in adjudications if a.get("id")}
        for subj, entries in divs.items():
            for e in entries:
                eid = e.get("id")
                if eid not in adj_ids:
                    continue
                ref = (e.get("external_ref") or "")
                ref_file, _, anchor = ref.partition("#")
                adj_name = SUBJECTS[subj]["adjudications"].name if SUBJECTS[subj]["adjudications"] else ""
                if not ref or anchor != eid or not ref_file.endswith(adj_name):
                    problems.append(
                        f"[{subj}] {eid} 与裁决 id 重复却未以 external_ref 指向裁决条目"
                        f"（现 external_ref={ref!r}）；裁决应被引用而非复制")
    return problems


def check_aliases(entries: list[dict], canonical_ids: list[str], kind: str,
                  subj: str) -> list[str]:
    """判据 2：别名不撞 canonical、不重复，且挂在有 canonical id 的条目上。

    盘上实际结构：`aliases` 是条目附属的人读异名（派别名/异文简称），不是独立句柄；
    「可解析」= 别名能追溯到携带它的在册 canonical 条目（条目 id 在册），而不是别名
    本身等于某个 canonical id。
    """
    problems: list[str] = []
    canon_norm = {_norm(c): c for c in canonical_ids}
    canon_set = set(canonical_ids)
    seen_alias: dict[str, str] = {}
    for e in entries:
        eid = e.get("id")
        if not eid:
            problems.append(f"[{subj}] {kind} 存在缺 id 的条目，别名无可追溯的 canonical 归属")
            continue
        for alias in e.get("aliases") or []:
            na = _norm(alias)
            if na in canon_norm:
                problems.append(f"[{subj}] {kind} 别名 {alias!r} 撞 canonical id {canon_norm[na]}")
            if na in seen_alias:
                problems.append(f"[{subj}] 别名重复：{alias!r}（{seen_alias[na]} 与 {eid}）")
            else:
                seen_alias[na] = eid
            if eid not in canon_set:
                problems.append(f"[{subj}] {kind} 别名 {alias!r} 所属条目 {eid} 不在 canonical 注册面内")
    return problems


def check_evidence(entries: list[dict], subj: str, root: Path) -> tuple[list[str], list[str]]:
    """判据 3：书证文件/行号/anchor 逐字回验；无书证条目须显式声明。返回 (问题, pending)。"""
    problems: list[str] = []
    for e in entries:
        eid = e.get("id", "?")
        status = e.get("evidence_status")
        evidence = e.get("evidence") or []
        if status == EVIDENCE_STATUS_NONE:
            if not (e.get("no_source_reason") or "").strip():
                problems.append(f"[{subj}] {eid} 标记 no_verbatim_source 但缺 no_source_reason")
            continue
        if status != EVIDENCE_STATUS_VERBATIM:
            problems.append(f"[{subj}] {eid} evidence_status 非法：{status!r}")
        if not evidence:
            problems.append(f"[{subj}] {eid} 缺逐字书证（evidence 为空）")
            continue
        for ev in evidence:
            ref = ev.get("ref", "")
            anchor = ev.get("anchor", "")
            m = REF_RE.match(ref)
            if not m:
                problems.append(f"[{subj}] {eid} 书证 ref 格式非法：{ref!r}（应为 <repo 相对文件>#L<行号>）")
                continue
            rel_file, line_no = m.group("file"), int(m.group("line"))
            target = root / rel_file
            if not target.is_file():
                problems.append(f"[{subj}] {eid} 书证文件不存在：{rel_file}")
                continue
            lines = target.read_text(encoding="utf-8").splitlines()
            if line_no > len(lines) or line_no < 1:
                problems.append(f"[{subj}] {eid} 书证行号越界：{rel_file}#L{line_no}"
                                f"（共 {len(lines)} 行）")
                continue
            if len(anchor) > 30:
                problems.append(f"[{subj}] {eid} 书证 anchor 超 30 字：{len(anchor)} 字")
            if _norm(anchor) and _norm(anchor) not in _norm(lines[line_no - 1]):
                problems.append(f"[{subj}] {eid} 书证 anchor {anchor!r} 不在 {rel_file}#L{line_no} 该行")
    return problems, []


def check_kind(entries: list[dict], subj: str) -> list[str]:
    """判据 4：kind 枚举合法；unclassified 仅 open + needs_review。"""
    problems: list[str] = []
    for e in entries:
        eid = e.get("id", "?")
        kind = e.get("kind")
        if kind not in KINDS:
            problems.append(f"[{subj}] {eid} kind 非法：{kind!r}（应为 {list(KINDS)}）")
        elif kind == "unclassified":
            if e.get("status") != "open" or not e.get("needs_review"):
                problems.append(f"[{subj}] {eid} kind=unclassified 仅当 status=open 且 needs_review=true")
    return problems


def check_default_profile(schools: dict, subj: str) -> list[str]:
    """判据 5：默认口径唯一、对得上、已实现；不得双默认。"""
    problems: list[str] = []
    profiles = schools.get("profiles") or []
    by_id = {p.get("id"): p for p in profiles}
    defaults = [p.get("id") for p in profiles if p.get("is_default")]
    if len(defaults) > 1:
        problems.append(f"[{subj}] 存在两个 is_default profile：{defaults}")
    declared = schools.get("default_profile")
    if not declared:
        problems.append(f"[{subj}] schools.json 缺 default_profile")
    elif declared not in by_id:
        problems.append(f"[{subj}] default_profile={declared!r} 在 profiles 中对不上")
    else:
        prof = by_id[declared]
        if prof.get("status") != "implemented":
            problems.append(f"[{subj}] 默认 profile {declared} 未实现（status={prof.get('status')!r}）")
        if len(defaults) == 1 and defaults[0] != declared:
            problems.append(f"[{subj}] is_default={defaults[0]} 与 default_profile={declared} 不一致")
    return problems


def check_profile_mixing(divs: list[dict], schools: dict, subj: str) -> list[str]:
    """判据 6：profile/divergence 引用已登记；registered profile 不静默选已实现分支。"""
    problems: list[str] = []
    profiles = schools.get("profiles") or []
    prof_ids = {p.get("id") for p in profiles}
    div_ids = {e.get("id") for e in divs}
    by_id = {p.get("id"): p for p in profiles}

    for e in divs:
        eid = e.get("id", "?")
        choice = e.get("engine_choice") or {}
        pid = choice.get("profile")
        if pid and pid not in prof_ids:
            problems.append(f"[{subj}] {eid} engine_choice.profile={pid!r} 未在 schools.json 登记")

    decisions_by_div: dict[str, dict[str, str]] = {}
    for p in profiles:
        pid = p.get("id")
        for dec in p.get("decisions") or []:
            did = dec.get("divergence")
            if not did:
                problems.append(f"[{subj}] profile {pid} 存在缺 divergence 的 decision")
                continue
            if did not in div_ids:
                problems.append(f"[{subj}] profile {pid} decision 引用未登记 divergence：{did}")
                continue
            decisions_by_div.setdefault(did, {})[pid] = dec.get("choice")

    # registered（未实现）profile 在同一异说上的选择，不得与已实现 profile 重合。
    impl_profiles = {p.get("id") for p in profiles if p.get("status") == "implemented"}
    for did, mp in decisions_by_div.items():
        impl_choices = {mp[pid] for pid in impl_profiles if pid in mp}
        for pid, choice in mp.items():
            if pid not in impl_profiles and choice in impl_choices:
                problems.append(f"[{subj}] 未实现 profile {pid} 在 {did} 上选择了已实现分支 {choice!r}"
                                "（不得静默混用已实现口径）")
    return problems


def check_cross_subject(subj: str, raw_text: str) -> list[str]:
    """判据 7：跨科前缀 id / 路径误用。"""
    problems: list[str] = []
    cfg = SUBJECTS[subj]
    for token, label in ((cfg["other_prefix"], "跨科前缀 id"), (cfg["other_path"], "跨科路径")):
        if token in raw_text:
            problems.append(f"[{subj}] 注册面出现{label} {token!r}（跨科误用）")
    return problems


def check_affected_fields(divs: list[dict], contract: dict | None, subj: str) -> tuple[list[str], list[str]]:
    """判据 8：字段在契约白名单内；契约扩面窗口字段记 pending。返回 (问题, pending)。"""
    problems: list[str] = []
    pending: list[str] = []
    allowed: set[str] = set()
    if contract is not None:
        stages = contract.get("stages") or {}
        for stage_name in ("analyze", "render"):
            stage = stages.get(stage_name) or {}
            allowed.update(stage.get("allowed") or [])
    for e in divs:
        eid = e.get("id", "?")
        for field in e.get("affected_fields") or []:
            if field in allowed:
                continue
            if field in PENDING_FIELDS:
                pending.append(f"[{subj}] {eid} 字段 {field} 待契约扩面登记")
            else:
                problems.append(f"[{subj}] {eid} affected_fields 声明契约白名单外字段：{field!r}"
                                f"（analyze/render 允许：{sorted(allowed)}）")
    return problems, pending


def check_doc_test_consistency(subj: str, schools: dict) -> list[str]:
    """判据 9：文档 profile 集合 == schools 集合；测试存在且被根测试面登记。"""
    problems: list[str] = []
    cfg = SUBJECTS[subj]
    doc = cfg["refs_doc"]
    test = cfg["test"]
    expected = {p.get("id") for p in (schools.get("profiles") or [])}

    if not doc.is_file():
        problems.append(f"[{subj}] 缺流派文档：{doc.relative_to(ROOT).as_posix()}")
    else:
        text = doc.read_text(encoding="utf-8")
        listed = set(PROFILE_ID_RE.findall(text))
        if listed != expected:
            extra = sorted(listed - expected)
            missing = sorted(expected - listed)
            problems.append(f"[{subj}] 文档 profile 集合与 schools.json 不一致："
                            f"文档多出 {extra}，文档缺 {missing}")

    if not test.is_file():
        problems.append(f"[{subj}] 缺测试：{test.relative_to(ROOT).as_posix()}")
    else:
        text = test.read_text(encoding="utf-8")
        registered = False
        if BRIDGE_TEST.is_file():
            bridge = BRIDGE_TEST.read_text(encoding="utf-8")
            if test.name in bridge:
                registered = True
        if not registered and "def test_" in text:
            registered = True  # 原生 pytest，由科目子进程测试面收集
        if not registered:
            problems.append(f"[{subj}] {test.name} 未被根测试面登记（bridge 名单或原生收集均未命中）")
    return problems


# ---------------------------------------------------------------------------
# 真盘装载与主控
# ---------------------------------------------------------------------------

def load_subject(subj: str) -> tuple[dict, dict, dict | None, dict | None, str, list[str]]:
    cfg = SUBJECTS[subj]
    problems: list[str] = []
    div, err = _load_json(cfg["div"])
    if err:
        problems.append(err)
        div = {"entries": []}
    schools, err = _load_json(cfg["schools"])
    if err:
        problems.append(err)
        schools = {"profiles": []}
    contract: dict | None = None
    if cfg["contract"].is_file():
        contract, err = _load_json(cfg["contract"])
        if err:
            problems.append(err)
    adj: dict | None = None
    if cfg["adjudications"] is not None and cfg["adjudications"].is_file():
        adj, err = _load_json(cfg["adjudications"])
        if err:
            problems.append(err)
    raw_text = ""
    for f in (cfg["div"], cfg["schools"]):
        if f.is_file():
            raw_text += f.read_text(encoding="utf-8")
    return div, schools, adj, contract, raw_text, problems


def run_checks() -> tuple[list[str], list[str]]:
    problems: list[str] = []
    pending: list[str] = []
    divs_by_subj: dict[str, list[dict]] = {}
    profs_by_subj: dict[str, list[dict]] = {}
    adjs: dict[str, list[dict]] | None = None

    loaded: dict[str, tuple[dict, dict, dict | None, str]] = {}
    for subj in SUBJECTS:
        div, schools, adj, contract, raw_text, io_problems = load_subject(subj)
        problems.extend(io_problems)
        loaded[subj] = (div, schools, adj, raw_text)
        entries = div.get("entries") or []
        profiles = schools.get("profiles") or []
        divs_by_subj[subj] = entries
        profs_by_subj[subj] = profiles
        if subj == "liuyao" and adj is not None:
            adjs = adj.get("entries") or []

        # 结构自洽：count 与 entries 长度一致（镜像各科既有测试）。
        if div.get("count") is not None and div["count"] != len(entries):
            problems.append(f"[{subj}] divergences.count={div['count']} ≠ entries 长度 {len(entries)}")

        problems.extend(check_aliases(entries, [e.get("id") for e in entries], "divergence", subj))
        problems.extend(check_aliases(profiles, [p.get("id") for p in profiles], "profile", subj))
        ev_problems, _ = check_evidence(entries, subj, ROOT)
        problems.extend(ev_problems)
        problems.extend(check_kind(entries, subj))
        problems.extend(check_default_profile(schools, subj))
        problems.extend(check_profile_mixing(entries, schools, subj))
        problems.extend(check_cross_subject(subj, raw_text))
        f_problems, f_pending = check_affected_fields(entries, contract, subj)
        problems.extend(f_problems)
        pending.extend(f_pending)
        problems.extend(check_doc_test_consistency(subj, schools))

    problems.extend(check_id_uniqueness(divs_by_subj, profs_by_subj, adjs))
    return problems, pending


# ---------------------------------------------------------------------------
# selftest：内存负例自证（不写盘、不留夹具）
# ---------------------------------------------------------------------------

def _fabric() -> dict:
    return {
        "divs": {
            "bazi": [
                {"id": "bazi.a", "kind": "version_variance", "status": "settled",
                 "aliases": ["别名甲"], "affected_fields": ["strength"],
                 "evidence": [{"ref": "bazi/data/rules/divergences.json#L1", "anchor": "bazi"}],
                 "evidence_status": EVIDENCE_STATUS_VERBATIM,
                 "engine_choice": {"profile": "bazi.profile.p1", "implemented": True}},
            ],
            "liuyao": [
                {"id": "liuyao.x", "kind": "school_dispute", "status": "open",
                 "aliases": [], "affected_fields": ["conclusion"],
                 "evidence": [{"ref": "liuyao/data/rules/divergences.json#L1", "anchor": "liuyao"}],
                 "evidence_status": EVIDENCE_STATUS_VERBATIM},
            ],
        },
        "profiles": {
            "bazi": [{"id": "bazi.profile.p1", "status": "implemented", "is_default": True,
                      "decisions": [{"divergence": "bazi.a", "choice": "c1"}]}],
            "liuyao": [{"id": "liuyao.profile.q1", "status": "implemented", "is_default": True,
                        "decisions": []}],
        },
        "adjs": [{"id": "liuyao.x"}],
    }


def selftest() -> int:
    fails: list[str] = []
    fab = _fabric()

    # 负例①：重复 divergence id（跨科/同科）→ 判红。
    dup = {"bazi": [fab["divs"]["bazi"][0], dict(fab["divs"]["bazi"][0])],
           "liuyao": fab["divs"]["liuyao"]}
    p1 = check_id_uniqueness(dup, fab["profiles"], None)
    if not any("重复" in x for x in p1):
        fails.append("负例①：重复 divergence id 未被判红")
    else:
        print(f"负例①判红=True：{p1[0]}")

    # 负例②：悬空别名（所属条目缺 canonical id）+ 别名撞 canonical → 判红。
    dangling = [{"id": "", "aliases": ["悬空异名"]}]
    p2 = check_aliases(dangling, [], "divergence", "bazi")
    clash = [{"id": "bazi.c", "aliases": ["bazi.c"]}]
    p2b = check_aliases(clash, ["bazi.c"], "divergence", "bazi")
    if not any("缺 id" in x for x in p2) or not any("撞 canonical" in x for x in p2b):
        fails.append("负例②：悬空别名/别名撞 canonical 未被判红")
    else:
        print(f"负例②判红=True：{p2[0]}；{p2b[0]}")

    # 负例③：profile decision 引用未登记 divergence → 判红。
    bad_schools = {"profiles": [{"id": "bazi.profile.p1", "status": "implemented",
                                 "decisions": [{"divergence": "bazi.nonexistent", "choice": "c1"}]}]}
    p3 = check_profile_mixing(fab["divs"]["bazi"], bad_schools, "bazi")
    if not any("未登记 divergence" in x for x in p3):
        fails.append("负例③：引用不存在的 divergence 未被判红")
    else:
        print(f"负例③判红=True：{p3[0]}")

    # 负例④：双默认 profile → 判红。
    two_default = {"default_profile": "bazi.profile.p1",
                   "profiles": [{"id": "bazi.profile.p1", "is_default": True, "status": "implemented"},
                                {"id": "bazi.profile.p2", "is_default": True, "status": "registered"}]}
    p4 = check_default_profile(two_default, "bazi")
    if not any("两个 is_default" in x for x in p4):
        fails.append("负例④：双默认 profile 未被判红")
    else:
        print(f"负例④判红=True：{p4[0]}")

    # 负例⑤：跨科误用（八字文件出现 liuyao. 前缀）→ 判红。
    p5 = check_cross_subject("bazi", '{"id": "liuyao.some_id"}')
    if not any("跨科" in x for x in p5):
        fails.append("负例⑤：跨科前缀误用未被判红")
    else:
        print(f"负例⑤判红=True：{p5[0]}")

    # 负例⑥：书证 anchor 不在该行 → 判红。正例复用真盘一条已回验书证；负例换杜撰 anchor。
    probe_div, _ = _load_json(SUBJECTS["bazi"]["div"])
    real_ev = next((e["evidence"][0] for e in probe_div["entries"] if e.get("evidence")), None)
    ev_ok = [{"id": "bazi.ev_ok", "evidence_status": EVIDENCE_STATUS_VERBATIM,
              "evidence": [dict(real_ev)]}]
    p6ok, _ = check_evidence(ev_ok, "bazi", ROOT)
    bad_ev = dict(real_ev)
    bad_ev["anchor"] = "杜撰不存在于此行的词甲丙丁"
    ev_bad = [{"id": "bazi.ev_bad", "evidence_status": EVIDENCE_STATUS_VERBATIM,
               "evidence": [bad_ev]}]
    p6bad, _ = check_evidence(ev_bad, "bazi", ROOT)
    if p6ok or not any("anchor" in x for x in p6bad):
        fails.append("负例⑥：书证 anchor 回验判据失效（正例误伤或负例未判红）")
    else:
        print(f"负例⑥判红=True：{p6bad[0]}")

    # 负例⑦：kind 非法 → 判红；unclassified 非 open/needs_review → 判红。
    bad_kind = [{"id": "bazi.k1", "kind": "made_up_kind", "status": "open", "needs_review": False}]
    p7 = check_kind(bad_kind, "bazi")
    bad_unc = [{"id": "bazi.k2", "kind": "unclassified", "status": "settled", "needs_review": False}]
    p7b = check_kind(bad_unc, "bazi")
    if not any("kind 非法" in x for x in p7) or not any("unclassified" in x for x in p7b):
        fails.append("负例⑦：kind 非法/unclassified 条件未被判红")
    else:
        print(f"负例⑦判红=True：{p7[0]}；{p7b[0]}")

    # 负例⑧：affected_fields 契约白名单外字段 → 判红。
    contract = {"stages": {"analyze": {"allowed": ["strength", "conclusion"]}}}
    p8, pend8 = check_affected_fields(
        [{"id": "bazi.f1", "affected_fields": ["nonexistent_field"]}], contract, "bazi")
    if not any("白名单外" in x for x in p8):
        fails.append("负例⑧：白名单外 affected_field 未被判红")
    else:
        print(f"负例⑧判红=True：{p8[0]}")

    # 负例⑨：与裁决 id 重叠但无 external_ref → 判红。
    overlap = {"liuyao": [{"id": "liuyao.x", "external_ref": ""}]}
    p9 = check_id_uniqueness(overlap, fab["profiles"], fab["adjs"])
    if not any("external_ref" in x for x in p9):
        fails.append("负例⑨：裁决 id 重叠未引用未被判红")
    else:
        print(f"负例⑨判红=True：{p9[0]}")

    # 负例⑩：未实现 profile 静默选已实现分支 → 判红。
    mix_div = [{"id": "bazi.m1"}]
    mix_schools = {"profiles": [
        {"id": "bazi.profile.impl", "status": "implemented",
         "decisions": [{"divergence": "bazi.m1", "choice": "alpha"}]},
        {"id": "bazi.profile.reg", "status": "registered",
         "decisions": [{"divergence": "bazi.m1", "choice": "alpha"}]}],
    }
    p10 = check_profile_mixing(mix_div, mix_schools, "bazi")
    if not any("静默混用" in x for x in p10):
        fails.append("负例⑩：registered profile 混用已实现分支未被判红")
    else:
        print(f"负例⑩判红=True：{p10[0]}")

    if fails:
        for f in fails:
            print(f"× selftest：{f}")
        return 1

    problems, pending = run_checks()
    for p in pending:
        print("  PENDING " + p)
    if problems:
        for p in problems:
            print(f"× 真盘：{p}")
        return 1
    print("√ selftest：十条内存负例全部判红；真盘注册面四方一致")
    return 0


def main() -> int:
    _force_utf8_stdio()
    ap = argparse.ArgumentParser(description="流派/异说注册面跨科门")
    ap.add_argument("--selftest", action="store_true",
                    help="内存负例自证，不写盘、不留夹具")
    args = ap.parse_args()

    if args.selftest:
        return selftest()

    problems, pending = run_checks()
    for p in pending:
        print("  PENDING " + p)
    for p in problems:
        print("× " + p)
    if problems:
        print(f"× 注册面门未通过：{len(problems)} 条问题")
        return 1
    print("√ 注册面门全绿：ID 唯一、别名可解析、书证可回验、kind 合法、默认口径唯一、"
          "profile 不混用、无跨科误用、字段在契约白名单内、文档/测试四方一致")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
