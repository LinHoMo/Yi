# -*- coding: utf-8 -*-
"""阅读校验器（R2 批）：四门判据——锚点存在性 / 引文逐字 / 章节处置 / 案例隔离。

用法：
    python library/reading/verify.py --asset <asset.json> --prepared <pilot目录>
    python library/reading/verify.py --selftest

判据（与 CONTRACT-READING.md §一/§三 同源）：

  [锚点] 每条 claim.source_refs 与 evidence.anchor 必须能在 parents.jsonl 找到；
         claim_id 形态 Bxxx-Axx，锚点形态 Bxxx#Jxx-Cxx-Pxxxx。
  [逐字] 每条 evidence.quote 必须是所引段落 text 的逐字子串（不转简、不改字）。
  [处置] 章节处置文件必须覆盖 manifest 全部章节；read_cited 的 cited_by 必须
         能在 asset claims 找到；scope=full 不得有 not_read/inherited_unverified。
  [隔离] card_kind=case 的 claim 不得出现在交付面（asset 顶层 claims 允许，
         但本门只校验其 provenance 完整、不校验是否交付；交付隔离由两科门守）。

零依赖：手写 schema 校验（不引 jsonschema），只校验 required/enum/pattern 骨架。
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import tempfile
from collections import Counter
from pathlib import Path

if __package__:
    from .review import blind_task, reviewed_claims
else:
    from review import blind_task, reviewed_claims

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ANCHOR_RE = re.compile(r"^(B\d{3,})#J(\d{2})-C(\d{3})-P(\d{4})$")
CLAIM_ID_RE = re.compile(r"^B\d{3,}-A\d{2,}$")
VALID_DISPOSITIONS = {"read_cited", "read_background", "read_excluded",
                      "empty", "not_read", "inherited_unverified"}


def load_prepared(prep_dir: Path) -> tuple[dict, dict[str, dict]]:
    """返回 (manifest, {anchor: parent})；manifest 附 _manifest_sha256（侧车）。"""
    problems: list[str] = []
    manifest_bytes = (prep_dir / "manifest.json").read_bytes()
    manifest = json.loads(manifest_bytes.decode("utf-8"))
    actual_manifest_sha = hashlib.sha256(manifest_bytes).hexdigest()
    sha_file = prep_dir / "manifest.sha256"
    if sha_file.is_file():
        manifest["_manifest_sha256"] = sha_file.read_text(encoding="utf-8").strip()
        if manifest["_manifest_sha256"] != actual_manifest_sha:
            problems.append("[完整性] manifest 字节与 manifest.sha256 不符")
    else:
        problems.append("[完整性] 缺 manifest.sha256 侧车")
    parents_bytes = (prep_dir / "parents.jsonl").read_bytes()
    if manifest.get("parents_sha256") != hashlib.sha256(parents_bytes).hexdigest():
        problems.append("[完整性] parents.jsonl 字节与 manifest.parents_sha256 不符")
    parents: dict[str, dict] = {}
    for lineno, raw in enumerate(parents_bytes.decode("utf-8").splitlines(), 1):
        line = raw.strip()
        if not line:
            continue
        try:
            parent = json.loads(line)
            anchor = parent["anchor"]
        except (ValueError, KeyError, TypeError) as exc:
            problems.append(f"[完整性] parents.jsonl 第 {lineno} 行非法：{exc}")
            continue
        if anchor in parents:
            problems.append(f"[完整性] parents.jsonl 重复锚点：{anchor}")
            continue
        parents[anchor] = parent
    if len(parents) != manifest.get("paragraph_count"):
        problems.append("[完整性] parents.jsonl 锚点数与 manifest.paragraph_count 不符")
    # 2026-12-27 新增：逐章 paragraph_count 必须与 parents 实际归属一致、且各章之和等于总数。
    # 《断易天机》曾因类目行开新章漏清 para_idx 使 paragraph_count 逐章累加（末章 1383/1383
    # 的假低置信度），旧门只比总量、不查逐章，故未拦截；这条把逐章账钉死。
    by_ch = Counter(p.get("chapter_id") for p in parents.values())
    chapter_sum = 0
    for ch in manifest.get("chapters") or []:
        cid = ch.get("chapter_id")
        declared = ch.get("paragraph_count")
        actual = by_ch.get(cid, 0)
        chapter_sum += declared or 0
        if declared != actual:
            problems.append(
                f"[完整性] {cid} paragraph_count={declared!r} 与 parents 实际 {actual} 不符")
    if chapter_sum != manifest.get("paragraph_count"):
        problems.append(
            f"[完整性] 各章 paragraph_count 之和 {chapter_sum} ≠ manifest.paragraph_count "
            f"{manifest.get('paragraph_count')!r}")
    stray_chapters = sorted(set(by_ch) - {ch.get("chapter_id") for ch in manifest.get("chapters") or []})
    if stray_chapters:
        problems.append(f"[完整性] parents 含 manifest 未列章节：{stray_chapters[:5]}")
    manifest["_prepared_problems"] = problems
    return manifest, parents


def check_anchors(asset: dict, parents: dict[str, dict]) -> list[str]:
    problems: list[str] = []
    book_id = asset.get("book_id", "")
    seen = set()
    for c in asset.get("claims", []):
        cid = c.get("claim_id", "")
        if cid in seen:
            problems.append(f"[锚点] 重复 claim_id：{cid}")
        seen.add(cid)
        if not CLAIM_ID_RE.match(cid):
            problems.append(f"[锚点] claim_id 形态非法：{cid!r}")
        if not cid.startswith(book_id + "-"):
            problems.append(f"[锚点] claim_id 与 book_id 不符：{cid} vs {book_id}")
        refs = c.get("source_refs") or []
        if not refs:
            problems.append(f"[锚点] {cid} 无 source_refs")
        if not c.get("evidence"):
            problems.append(f"[锚点] {cid} 无 evidence")
        if set(refs) != {e.get("anchor") for e in c.get("evidence") or []}:
            problems.append(f"[锚点] {cid} source_refs 与直接引文不一致")
        if not set(c.get("basis_refs", [])).issubset(refs):
            problems.append(f"[锚点] {cid} basis_refs 缺少对应的直接引文")
        for ref in refs:
            m = ANCHOR_RE.match(ref)
            if not m or m[1] != book_id:
                problems.append(f"[锚点] {cid} 锚点形态非法：{ref!r}")
                continue
            if ref not in parents:
                problems.append(f"[锚点] {cid} 锚点不存在于 parents：{ref}")
        for ev in c.get("evidence") or []:
            a = ev.get("anchor", "")
            if a not in parents:
                problems.append(f"[锚点] {cid} evidence 锚点不存在：{a}")
    return problems


def check_verbatim(asset: dict, parents: dict[str, dict]) -> list[str]:
    problems: list[str] = []
    for c in asset.get("claims", []):
        cid = c.get("claim_id", "")
        for ev in c.get("evidence") or []:
            a = ev.get("anchor", "")
            quote = ev.get("quote", "")
            p = parents.get(a)
            if p is None:
                continue  # 已由锚点门报
            if not isinstance(quote, str) or not quote.strip():
                problems.append(f"[逐字] {cid} evidence 引文为空（{a}）")
                continue
            if quote not in p["text"]:
                problems.append(
                    f"[逐字] {cid} 引文不是底本逐字子串（{a}）：{quote[:30]!r}")
            # 行号一致
            if ev.get("line") is not None and (type(ev["line"]) is not int or ev["line"] != p["line"]):
                problems.append(
                    f"[逐字] {cid} 行号不符：登记 {ev['line']} ≠ parents {p['line']}")
    return problems


def check_disposition(asset: dict, manifest: dict, prep_dir: Path) -> list[str]:
    problems: list[str] = []
    rc = asset.get("reading_contract") or {}
    scope = rc.get("scope")
    disp_rel = rc.get("chapter_disposition_file")
    if not disp_rel or not (prep_dir / disp_rel).resolve().is_relative_to(prep_dir.resolve()):
        problems.append("[处置] 缺少有效的 chapter_disposition_file")
        return problems

    disp_path = prep_dir / disp_rel
    if not disp_path.is_file():
        return [f"[处置] 处置文件不存在：{disp_rel}"]
    disp = json.loads(disp_path.read_text(encoding="utf-8"))
    if disp.get("source_id") != asset.get("book_id"):
        problems.append("[处置] 处置账 source_id 与 book_id 不符")

    # manifest sha 对账
    if rc.get("source_manifest_sha256") != manifest.get("_manifest_sha256"):
        # manifest 自身无 sha 字段时跳过（由调用方注入）
        if manifest.get("_manifest_sha256"):
            problems.append("[处置] source_manifest_sha256 与 manifest 不符")

    chapter_sizes = {c["chapter_id"]: c.get("paragraph_count", 0) for c in manifest["chapters"]}
    manifest_chapters = set(chapter_sizes)
    if not any(chapter_sizes.values()) or len(chapter_sizes) != len(manifest["chapters"]):
        problems.append("[处置] 无有正文的章节或清单章号重复")
    disp_list = disp.get("chapters", [])
    disp_chapters = {c["chapter_id"]: c for c in disp_list}
    if len(disp_chapters) != len(disp_list):
        problems.append("[处置] 处置账含重复 chapter_id（不得用后写覆盖前写）")

    missing = manifest_chapters - set(disp_chapters)
    extra = set(disp_chapters) - manifest_chapters
    if missing:
        problems.append(f"[处置] 漏章 {len(missing)} 个：{sorted(missing)[:5]}")
    if extra:
        problems.append(f"[处置] 造章 {len(extra)} 个：{sorted(extra)[:5]}")

    targets = rc.get("target_chapters") or []
    if scope == "thematic" and not targets:
        problems.append("[处置] thematic 必须指定目标章节")
    for cid in targets:
        if disp_chapters.get(cid, {}).get("status") not in ("read_cited", "read_background", "read_excluded"):
            problems.append(f"[处置] 目标章节未读或不存在：{cid}")
    by_chapter = {}
    for claim in asset.get("claims", []):
        for ref in claim.get("source_refs", []):
            chapter = ref.partition("#")[2].partition("-P")[0]
            by_chapter.setdefault(chapter, set()).add(claim.get("claim_id"))
    for cid, d in disp_chapters.items():
        st = d.get("status")
        if st not in VALID_DISPOSITIONS:
            problems.append(f"[处置] {cid} 状态非法：{st!r}")
            continue
        cited = d.get("cited_by") or []
        if (set(cited) != by_chapter.get(cid, set()) or len(cited) != len(set(cited))
                or (st == "read_cited") != bool(cited)):
            problems.append(f"[处置] {cid} cited_by 与实际主张双向不符")
        if (st == "empty") != (chapter_sizes.get(cid) == 0):
            problems.append(f"[处置] {cid} empty 与正文数量不符")
        elif st in ("not_read", "inherited_unverified", "read_background",
                    "read_excluded", "empty"):
            if not (d.get("reason") or "").strip():
                problems.append(f"[处置] {cid} 状态 {st} 但无 reason")

    if scope == "full":
        if manifest.get("structure_confidence") == "low" or not rc.get("completeness_check", "").strip():
            problems.append("[处置] 全书通读须先完成结构、缺卷和底本完整性核查")
        for cid, d in disp_chapters.items():
            if d.get("status") in ("read_excluded", "read_background"):
                anchor = d.get("reading_anchor", "")
                if not anchor.startswith(f"{asset['book_id']}#{cid}-P") or not ANCHOR_RE.fullmatch(anchor) or not (
                        1 <= int(anchor[-4:]) <= chapter_sizes.get(cid, 0)):
                    problems.append(f"[处置] {cid} 全书通读须有逐章 reading_anchor")
        bad = [cid for cid, d in disp_chapters.items()
               if d.get("status") in ("not_read", "inherited_unverified")]
        if bad:
            problems.append(
                f"[处置] scope=full 不得有未读章节：{len(bad)} 个，如 {bad[:5]}")
    return problems


def check_isolation(asset: dict) -> list[str]:
    """案例卡必须带 provenance（book/source_refs），不得裸卡。"""
    problems: list[str] = []
    for c in asset.get("claims", []):
        if c.get("card_kind") == "case":
            if not c.get("source_refs"):
                problems.append(f"[隔离] 案例卡 {c.get('claim_id')} 无 source_refs（不得裸卡）")
            if not (c.get("evidence") or []):
                problems.append(f"[隔离] 案例卡 {c.get('claim_id')} 无 evidence")
    return problems


def check_citation_coverage(asset: dict, manifest: dict) -> list[str]:
    """2026-12-27 新增：citation_coverage 必须由 manifest 与 claims 机械复算，防陈旧计数。"""
    problems: list[str] = []
    cc = (asset.get("reading_contract") or {}).get("citation_coverage") or {}
    chapters = manifest.get("chapters") or []
    with_text = [c.get("chapter_id") for c in chapters if (c.get("paragraph_count") or 0) > 0]
    cited: set[str] = set()
    for cl in asset.get("claims") or []:
        for ref in cl.get("source_refs") or []:
            m = re.match(r"^B\d{3,}#(J\d{2}-C\d{3})-P\d{4}$", str(ref))
            if m:
                cited.add(m.group(1))
    want_uncited = [cid for cid in with_text if cid not in cited]
    want_ratio = round(len(cited) / len(with_text), 4) if with_text else 0.0
    if cc.get("chapters_with_text") != len(with_text):
        problems.append(
            f"[覆盖] citation_coverage.chapters_with_text={cc.get('chapters_with_text')!r} "
            f"≠ manifest 有正文章数 {len(with_text)}")
    if cc.get("chapters_cited") != len(cited):
        problems.append(
            f"[覆盖] citation_coverage.chapters_cited={cc.get('chapters_cited')!r} "
            f"≠ claims 实引章数 {len(cited)}")
    if cc.get("cited_ratio") != want_ratio:
        problems.append(
            f"[覆盖] citation_coverage.cited_ratio={cc.get('cited_ratio')!r} ≠ 复算 {want_ratio}")
    if cc.get("uncited_chapters") != want_uncited:
        problems.append(
            f"[覆盖] citation_coverage.uncited_chapters 与 manifest 有正文未引章清单不符"
            f"（登记 {len(cc.get('uncited_chapters') or [])} 项，应 {len(want_uncited)} 项）")
    return problems


def check_schema_skeleton(asset: dict) -> list[str]:
    """手写骨架校验：required/enum/pattern（零依赖）。"""
    problems: list[str] = []
    allowed_top = {"schema", "book_id", "source_file", "source_sha256",
                   "reading_contract", "claims", "notes", "author_id", "subject"}
    extra_top = sorted(set(asset) - allowed_top)
    if extra_top:
        problems.append(f"[schema] 未知顶层键：{extra_top}")
    for key in ("schema", "book_id", "source_sha256", "reading_contract", "claims"):
        if key not in asset:
            problems.append(f"[schema] 缺必填键：{key}")
    if asset.get("schema") != "yi-reading/1":
        problems.append(f"[schema] schema 值非法：{asset.get('schema')!r}")
    if not re.match(r"^[0-9a-f]{64}$", str(asset.get("source_sha256", ""))):
        problems.append("[schema] source_sha256 非 64 位十六进制")
    rc = asset.get("reading_contract") or {}
    allowed_rc = {"scope", "reading_mode", "target_chapters", "target_themes",
                  "chapter_disposition_file", "source_manifest_sha256",
                  "inherited_from", "citation_coverage", "reader_status", "completeness_check"}
    extra_rc = sorted(set(rc) - allowed_rc)
    if extra_rc:
        problems.append(f"[schema] reading_contract 未知键：{extra_rc}")
    for key in ("scope", "reading_mode", "chapter_disposition_file",
                "source_manifest_sha256", "citation_coverage", "reader_status"):
        if key not in rc:
            problems.append(f"[schema] reading_contract 缺 {key}")
    if rc.get("scope") not in ("full", "thematic"):
        problems.append(f"[schema] scope 非法：{rc.get('scope')!r}")
    if rc.get("reading_mode") not in ("fresh", "incremental", "legacy"):
        problems.append(f"[schema] reading_mode 非法：{rc.get('reading_mode')!r}")
    if rc.get("reading_mode") == "incremental" and not rc.get("inherited_from"):
        problems.append("[schema] incremental 缺 inherited_from")
    if rc.get("reader_status") not in ("engineering", "independent_model", "external"):
        problems.append(f"[schema] reader_status 非法：{rc.get('reader_status')!r}")
    for c in asset.get("claims", []):
        allowed_claim = {"claim_id", "author_id", "statement_type", "claim", "source_refs",
                         "basis_refs", "evidence", "concept", "card_kind", "rule", "rule_id", "divergence_ids"}
        if not c.get("claim", "").strip():
            problems.append(f"[schema] {c.get('claim_id')} 缺主张正文")
        if c.get("rule_id") and (not c.get("rule") or c.get("card_kind") != "rule"):
            problems.append(f"[schema] {c.get('claim_id')} 绑定 rule_id 时须为结构化规则卡")
        lookup = (c.get("rule") or {}).get("lookup")
        if c.get("rule_id") == "ming.tiaohou" or lookup is not None:
            if (c.get("rule_id") != "ming.tiaohou" or asset.get("subject") != "bazi"
                    or not isinstance(lookup, dict) or set(lookup) != {"month_branch", "day_stem", "main", "assist"}
                    or not all(isinstance(value, str) for value in lookup.values())
                    or not re.fullmatch("[子丑寅卯辰巳午未申酉戌亥]", lookup["month_branch"])
                    or not all(re.fullmatch("[甲乙丙丁戊己庚辛壬癸]", lookup[key]) for key in ("day_stem", "main"))
                    or not re.fullmatch("[甲乙丙丁戊己庚辛壬癸]?", lookup["assist"])):
                problems.append(f"[schema] {c.get('claim_id')} 调候单元格的月支、日干或主佐无效")
        extra_claim = sorted(set(c) - allowed_claim)
        if extra_claim:
            problems.append(f"[schema] {c.get('claim_id')} 未知 claim 键：{extra_claim}")
        for ev in c.get("evidence") or []:
            extra_ev = sorted(set(ev) - {"anchor", "quote", "line"})
            if extra_ev:
                problems.append(f"[schema] {c.get('claim_id')} 未知 evidence 键：{extra_ev}")
        if c.get("statement_type") not in ("原文主张", "综合归纳", "解读"):
            problems.append(f"[schema] statement_type 非法：{c.get('statement_type')!r}")
        if c.get("statement_type") in ("综合归纳", "解读") and not c.get("basis_refs"):
            problems.append(
                f"[schema] {c.get('claim_id')} 综合归纳/解读 缺 basis_refs")
        if c.get("card_kind") not in (None, "quote", "rule", "case", "concept"):
            problems.append(f"[schema] card_kind 非法：{c.get('card_kind')!r}")
    return problems


def audit(asset: dict, manifest: dict, parents: dict[str, dict],
          prep_dir: Path) -> list[str]:
    mismatches = [f"[完整性] {k} 与定界底本不符" for k in ("source_sha256", "book_id", "source_file")
                  if not asset.get(k) or asset.get(k) != manifest.get(k)]
    return (mismatches + check_schema_skeleton(asset)
            + list(manifest.get("_prepared_problems") or [])
            + check_anchors(asset, parents)
            + check_verbatim(asset, parents)
            + check_disposition(asset, manifest, prep_dir)
            + check_citation_coverage(asset, manifest)
            + check_isolation(asset) + reviewed_claims(asset, parents, prep_dir)[1])


def selftest() -> int:
    """内存负例自证：四门各造一个负例。"""
    fails: list[str] = []
    with tempfile.TemporaryDirectory() as td:
        d = Path(td)
        parents = {
            "B001#J01-C001-P0001": {"anchor": "B001#J01-C001-P0001", "line": 10,
                                    "chapter_id": "J01-C001",
                                    "text": "野鹤曰：卜易之道，乃伏羲、文王、周公、孔子四大圣人之心法也。"},
        }
        manifest = {"chapters": [{"chapter_id": "J01-C001", "paragraph_count": 1}],
                    "book_id": "B001", "source_sha256": "b" * 64, "source_file": "book.txt",
                    "paragraph_count": 1,
                    "_manifest_sha256": "a" * 64}
        (d / "disp.json").write_text(json.dumps({
            "source_id": "B001",
            "chapters": [{"chapter_id": "J01-C001", "status": "read_cited",
                          "cited_by": ["B001-A01"]}]}), encoding="utf-8")

        good = {
            "schema": "yi-reading/1", "book_id": "B001",
            "source_sha256": "b" * 64, "source_file": "book.txt", "author_id": "writer",
            "reading_contract": {
                "scope": "thematic", "reading_mode": "fresh",
                "target_chapters": ["J01-C001"],
                "chapter_disposition_file": "disp.json",
                "source_manifest_sha256": "a" * 64,
                "citation_coverage": {"chapters_with_text": 1, "chapters_cited": 1,
                                      "cited_ratio": 1.0, "uncited_chapters": []},
                "reader_status": "engineering"},
            "claims": [{
                "claim_id": "B001-A01", "statement_type": "原文主张",
                "claim": "卜易之道是四大圣人之心法",
                "source_refs": ["B001#J01-C001-P0001"],
                "evidence": [{"anchor": "B001#J01-C001-P0001", "line": 10,
                              "quote": "卜易之道，乃伏羲、文王、周公、孔子四大圣人之心法也"}]}],
        }
        if audit(good, manifest, parents, d):
            fails.append(f"正例误报：{audit(good, manifest, parents, d)}")

        # 专题未读、无证据、重复主张、伪造底本哈希和仅改身份五类回归。
        for name, change in [
            ("目标章节未读", lambda a: a["reading_contract"].update(chapter_disposition_file="unread.json")),
            ("无 evidence", lambda a: a["claims"][0].update(evidence=[])),
            ("重复 claim_id", lambda a: a["claims"].append(a["claims"][0])),
            ("source_sha256 与定界底本不符", lambda a: a.update(source_sha256="c" * 64)),
            ("缺全套对应的独立凭证", lambda a: a["reading_contract"].update(reader_status="independent_model")),
        ]:
            bad = json.loads(json.dumps(good))
            change(bad)
            (d / "unread.json").write_text(json.dumps({
                "source_id": "B001", "chapters": [
                    {"chapter_id": "J01-C001", "status": "not_read", "reason": "未读"}]}), encoding="utf-8")
            if not any(name in p for p in audit(bad, manifest, parents, d)):
                fails.append(f"{name} 未判红")

        task = blind_task(good, good["claims"][0])
        record = {k: task[k] for k in ("claim_id", "source_sha256", "content_sha256")}
        record.update(reviewer_id="reviewer", review_status="independent_model", decision="accepted",
                      independent_retrieval=True, summary="独立摘要",
                      evidence=[{"line": 10, "quote": "卜易之道", "warrant": "核对语境"}])
        reviewed = json.loads(json.dumps(good))
        reviewed["reading_contract"]["reader_status"] = "independent_model"
        with tempfile.TemporaryDirectory() as tmp:
            sidecar = Path(tmp) / "reviews.json"
            (Path(tmp) / "disp.json").write_bytes((d / "disp.json").read_bytes())
            for update, expected in [({}, ""), ({"reviewer_id": "writer"}, "存在自评"),
                                     ({"decision": "disputed"}, "缺全套"), ({"evidence": []}, "未覆盖"),
                                     ({"content_sha256": "0" * 64}, "须重新复核"),
                                     ({"summary": True}, "独立释义"), ({"evidence": {}}, "逐条数组"),
                                     ({"evidence": [None]}, "正整数"),
                                     ({"evidence": [record["evidence"][0] | {"line": 10.0}]}, "正整数")]:
                sidecar.write_text(json.dumps([dict(record, **update)]), encoding="utf-8")
                issues = audit(reviewed, manifest, parents, Path(tmp))
                if (not expected and issues) or (expected and not any(expected in s for s in issues)):
                    fails.append(f"复核凭证判定有误：{update} → {issues}")

        # 负例①：锚点不存在
        bad1 = json.loads(json.dumps(good))
        bad1["claims"][0]["source_refs"] = ["B001#J09-C999-P9999"]
        if not any("锚点不存在" in p for p in audit(bad1, manifest, parents, d)):
            fails.append("负例① 锚点不存在未判红")

        # 负例②：引文非逐字
        bad2 = json.loads(json.dumps(good))
        bad2["claims"][0]["evidence"][0]["quote"] = "卜易之道，乃伏羲、文王、周公、孔子四圣之心法"
        if not any("逐字" in p for p in audit(bad2, manifest, parents, d)):
            fails.append("负例② 引文非逐字未判红")

        # 负例③：漏章
        bad3 = json.loads(json.dumps(good))
        manifest2 = {"chapters": [{"chapter_id": "J01-C001"}, {"chapter_id": "J01-C002"}],
                     "_manifest_sha256": "a" * 64}
        if not any("漏章" in p for p in audit(bad3, manifest2, parents, d)):
            fails.append("负例③ 漏章未判红")

        # 负例④：full 有 not_read
        bad4 = json.loads(json.dumps(good))
        bad4["reading_contract"]["scope"] = "full"
        (d / "disp_full.json").write_text(json.dumps({
            "chapters": [{"chapter_id": "J01-C001", "status": "not_read",
                          "reason": "未读"}]}), encoding="utf-8")
        bad4["reading_contract"]["chapter_disposition_file"] = "disp_full.json"
        if not any("full 不得有未读" in p for p in audit(bad4, manifest, parents, d)):
            fails.append("负例④ scope=full 未读未判红")

        # 负例⑤：综合归纳缺 basis_refs
        bad5 = json.loads(json.dumps(good))
        bad5["claims"][0]["statement_type"] = "综合归纳"
        if not any("basis_refs" in p for p in audit(bad5, manifest, parents, d)):
            fails.append("负例⑤ 综合归纳缺 basis_refs 未判红")

        # 负例⑥：案例卡裸卡
        bad6 = json.loads(json.dumps(good))
        bad6["claims"][0]["card_kind"] = "case"
        bad6["claims"][0]["evidence"] = []
        if not any("案例卡" in p for p in audit(bad6, manifest, parents, d)):
            fails.append("负例⑥ 案例卡裸卡未判红")

        # 落盘完整性：相同计数不等于相同内容；侧车、父段摘要、重复锚点分别拦截。
        pdir = d / "prepared"
        pdir.mkdir()
        raw_parents = ("".join(json.dumps(v, ensure_ascii=False) + "\n" for v in parents.values())).encode("utf-8")
        pm = dict(manifest)
        pm.pop("_manifest_sha256", None)
        pm["paragraph_count"] = 1
        pm["parents_sha256"] = hashlib.sha256(raw_parents).hexdigest()
        mb = (json.dumps(pm, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
        (pdir / "parents.jsonl").write_bytes(raw_parents)
        (pdir / "manifest.json").write_bytes(mb)
        (pdir / "manifest.sha256").write_text(hashlib.sha256(mb).hexdigest() + "\n", encoding="utf-8")
        loaded, loaded_parents = load_prepared(pdir)
        if loaded.get("_prepared_problems") or loaded["_manifest_sha256"] != hashlib.sha256(mb).hexdigest():
            fails.append("完整性正例误报")
        changed = raw_parents.replace("野鹤曰".encode("utf-8"), "野鸡曰".encode("utf-8"))
        (pdir / "parents.jsonl").write_bytes(changed)
        if not any("parents.jsonl 字节" in p for p in load_prepared(pdir)[0].get("_prepared_problems", [])):
            fails.append("负例⑦ 父段同计数改字未判红")
        (pdir / "parents.jsonl").write_bytes(raw_parents + raw_parents)
        if not any("重复锚点" in p for p in load_prepared(pdir)[0].get("_prepared_problems", [])):
            fails.append("负例⑧ 重复父段锚点未判红")
        (pdir / "parents.jsonl").write_bytes(raw_parents)
        (pdir / "manifest.sha256").unlink()
        if not any("缺 manifest.sha256" in p for p in load_prepared(pdir)[0].get("_prepared_problems", [])):
            fails.append("负例⑨ 缺清单侧车未判红")
        # 负例⑪：逐章 paragraph_count 累加（旧《断易天机》bug）必须判红
        pm2 = dict(pm)
        pm2["chapters"] = [{"chapter_id": "J01-C001", "paragraph_count": 2}]
        pm2["paragraph_count"] = 1
        mb2 = (json.dumps(pm2, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
        (pdir / "manifest.json").write_bytes(mb2)
        (pdir / "manifest.sha256").write_text(hashlib.sha256(mb2).hexdigest() + "\n", encoding="utf-8")
        if not any("paragraph_count" in p for p in load_prepared(pdir)[0].get("_prepared_problems", [])):
            fails.append("负例⑪ 逐章段数累加未判红")
        # 恢复合法清单，供后续重复处置负例使用
        (pdir / "manifest.json").write_bytes(mb)
        (pdir / "manifest.sha256").write_text(hashlib.sha256(mb).hexdigest() + "\n", encoding="utf-8")
        (d / "disp.json").write_text(json.dumps({
            "chapters": [{"chapter_id": "J01-C001", "status": "read_cited", "cited_by": ["B001-A01"]},
                         {"chapter_id": "J01-C001", "status": "not_read", "reason": "重复覆盖"}]}), encoding="utf-8")
        if not any("重复 chapter_id" in p for p in audit(good, manifest, parents, d)):
            fails.append("负例⑩ 处置重复章节覆盖未判红")
        bad12 = json.loads(json.dumps(good))
        bad12["reading_contract"]["citation_coverage"]["chapters_with_text"] = 2
        if not any("citation_coverage.chapters_with_text" in p
                   for p in audit(bad12, manifest, parents, d)):
            fails.append("负例⑫ 覆盖计数陈旧未判红")
        bad13 = json.loads(json.dumps(good))
        bad13["claims"][0]["book_line"] = 10
        if not any("未知 claim 键" in p for p in audit(bad13, manifest, parents, d)):
            fails.append("负例⑬ schema 未知键未判红")

    if fails:
        print("× selftest 失败：")
        for f in fails:
            print(f"  - {f}")
        return 1
    print("√ selftest 通过：锚点、逐字、目标处置、重复主张、底本完整性、复核凭证及隔离负例全部判红")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="阅读校验器（四门）")
    ap.add_argument("--asset", help="阅读资产 asset.json")
    ap.add_argument("--prepared", help="定界产物目录（含 manifest.json/parents.jsonl）")
    ap.add_argument("--selftest", action="store_true", help="内存负例自证")
    args = ap.parse_args()

    if args.selftest:
        return selftest()
    if not args.asset or not args.prepared:
        print("× 需要 --asset 与 --prepared（或 --selftest）")
        return 2

    asset_path = Path(args.asset)
    prep_dir = Path(args.prepared)
    if not asset_path.is_file():
        print(f"× 资产不存在：{asset_path}")
        return 2
    if not (prep_dir / "manifest.json").is_file():
        print(f"× 定界产物缺失：{prep_dir}/manifest.json")
        return 2

    asset = json.loads(asset_path.read_text(encoding="utf-8"))
    manifest, parents = load_prepared(prep_dir)
    problems = audit(asset, manifest, parents, prep_dir)
    if problems:
        print(f"× 阅读校验 {len(problems)} 项失败：")
        for p in problems:
            print(f"  - {p}")
        return 1
    print(f"√ 阅读校验全绿：{len(asset.get('claims', []))} 条主张，"
          f"{len(parents)} 段锚点，{len(manifest['chapters'])} 章处置完整")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
