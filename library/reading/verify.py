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
import json
import re
import sys
import tempfile
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ANCHOR_RE = re.compile(r"^(B\d{3,})#J(\d{2})-C(\d{3})-P(\d{4})$")
CLAIM_ID_RE = re.compile(r"^B\d{3,}-A\d{2,}$")
VALID_DISPOSITIONS = {"read_cited", "read_background", "read_excluded",
                      "empty", "not_read", "inherited_unverified"}


def load_prepared(prep_dir: Path) -> tuple[dict, dict[str, dict]]:
    """返回 (manifest, {anchor: parent})；manifest 附 _manifest_sha256（侧车）。"""
    manifest = json.loads((prep_dir / "manifest.json").read_text(encoding="utf-8"))
    sha_file = prep_dir / "manifest.sha256"
    if sha_file.is_file():
        manifest["_manifest_sha256"] = sha_file.read_text(encoding="utf-8").strip()
    parents: dict[str, dict] = {}
    with (prep_dir / "parents.jsonl").open(encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                p = json.loads(line)
                parents[p["anchor"]] = p
    return manifest, parents


def check_anchors(asset: dict, parents: dict[str, dict]) -> list[str]:
    problems: list[str] = []
    book_id = asset.get("book_id", "")
    for c in asset.get("claims", []):
        cid = c.get("claim_id", "")
        if not CLAIM_ID_RE.match(cid):
            problems.append(f"[锚点] claim_id 形态非法：{cid!r}")
        if not cid.startswith(book_id + "-"):
            problems.append(f"[锚点] claim_id 与 book_id 不符：{cid} vs {book_id}")
        refs = c.get("source_refs") or []
        if not refs:
            problems.append(f"[锚点] {cid} 无 source_refs")
        for ref in refs:
            m = ANCHOR_RE.match(ref)
            if not m:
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
            if not quote:
                problems.append(f"[逐字] {cid} evidence 引文为空（{a}）")
                continue
            if quote not in p["text"]:
                problems.append(
                    f"[逐字] {cid} 引文不是底本逐字子串（{a}）：{quote[:30]!r}")
            # 行号一致
            if ev.get("line") is not None and ev["line"] != p["line"]:
                problems.append(
                    f"[逐字] {cid} 行号不符：登记 {ev['line']} ≠ parents {p['line']}")
    return problems


def check_disposition(asset: dict, manifest: dict, prep_dir: Path) -> list[str]:
    problems: list[str] = []
    rc = asset.get("reading_contract") or {}
    scope = rc.get("scope")
    disp_rel = rc.get("chapter_disposition_file")
    if not disp_rel:
        problems.append("[处置] reading_contract 缺 chapter_disposition_file")
        return problems

    # 结构置信度（2026-12-14 新增）：定界器自报 low 时，处置账必须**显式**承认
    # 该底本有一部分没切对（至少一章 read_excluded 且理由里写明），否则就是
    # 「切歪了还装作用全章处置过」——本仓最忌讳的那类假绿。
    conf = manifest.get("structure_confidence")
    if conf == "low":
        notes = manifest.get("structure_notes") or []
        disp_text = ""
        try:
            disp_text = (prep_dir / disp_rel).read_text(encoding="utf-8")
        except OSError:
            pass
        if "read_excluded" not in disp_text:
            problems.append(
                "[处置] 定界结构置信度为 low，但处置账里没有 read_excluded 章——"
                "须显式排除未切对的章，不得按全章处置冒充完整")
        elif notes:
            # 判据：manifest 判为「吞掉过半正文」的那一章，其标题必须出现在处置账里。
            # 只认这一章（notes 点的就是它），不要求所有章标题都复述。
            chapters = manifest.get("chapters") or []
            worst = chapters[-1] if chapters else None
            if worst and worst["paragraph_count"] >= (
                    0.5 * (manifest.get("paragraph_count") or 0)):
                if worst["title"] not in disp_text:
                    problems.append(
                        f"[处置] 定界 low，但处置账未点名问题章"
                        f"「{worst['title']}」——读者看不着哪一章没切对，等于没登记")
    disp_path = prep_dir / disp_rel
    if not disp_path.is_file():
        # 相对结果目录解析（asset 所在目录）
        alt = prep_dir.parent / disp_rel
        if alt.is_file():
            disp_path = alt
        else:
            problems.append(f"[处置] 处置文件不存在：{disp_rel}")
            return problems
    disp = json.loads(disp_path.read_text(encoding="utf-8"))

    # manifest sha 对账
    if rc.get("source_manifest_sha256") != manifest.get("_manifest_sha256"):
        # manifest 自身无 sha 字段时跳过（由调用方注入）
        if manifest.get("_manifest_sha256"):
            problems.append("[处置] source_manifest_sha256 与 manifest 不符")

    manifest_chapters = {c["chapter_id"] for c in manifest["chapters"]}
    disp_chapters = {c["chapter_id"]: c for c in disp.get("chapters", [])}

    missing = manifest_chapters - set(disp_chapters)
    extra = set(disp_chapters) - manifest_chapters
    if missing:
        problems.append(f"[处置] 漏章 {len(missing)} 个：{sorted(missing)[:5]}")
    if extra:
        problems.append(f"[处置] 造章 {len(extra)} 个：{sorted(extra)[:5]}")

    claim_ids = {c["claim_id"] for c in asset.get("claims", [])}
    for cid, d in disp_chapters.items():
        st = d.get("status")
        if st not in VALID_DISPOSITIONS:
            problems.append(f"[处置] {cid} 状态非法：{st!r}")
            continue
        if st == "read_cited":
            cited = d.get("cited_by") or []
            if not cited:
                problems.append(f"[处置] {cid} read_cited 但 cited_by 为空")
            for a in cited:
                if a not in claim_ids:
                    problems.append(f"[处置] {cid} cited_by 指向不存在的 claim：{a}")
        elif st in ("not_read", "inherited_unverified", "read_background",
                    "read_excluded", "empty"):
            if not (d.get("reason") or "").strip():
                problems.append(f"[处置] {cid} 状态 {st} 但无 reason")

    if scope == "full":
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


def check_schema_skeleton(asset: dict) -> list[str]:
    """手写骨架校验：required/enum/pattern（零依赖）。"""
    problems: list[str] = []
    for key in ("schema", "book_id", "source_sha256", "reading_contract", "claims"):
        if key not in asset:
            problems.append(f"[schema] 缺必填键：{key}")
    if asset.get("schema") != "yi-reading/1":
        problems.append(f"[schema] schema 值非法：{asset.get('schema')!r}")
    if not re.match(r"^[0-9a-f]{64}$", str(asset.get("source_sha256", ""))):
        problems.append("[schema] source_sha256 非 64 位十六进制")
    rc = asset.get("reading_contract") or {}
    for key in ("scope", "reading_mode", "chapter_disposition_file",
                "source_manifest_sha256", "citation_coverage", "reader_status"):
        if key not in rc:
            problems.append(f"[schema] reading_contract 缺 {key}")
    if rc.get("scope") not in ("full", "thematic"):
        problems.append(f"[schema] scope 非法：{rc.get('scope')!r}")
    if rc.get("reading_mode") not in ("fresh", "incremental", "legacy"):
        problems.append(f"[schema] reading_mode 非法：{rc.get('reading_mode')!r}")
    if rc.get("reader_status") not in ("engineering", "independent_model", "external"):
        problems.append(f"[schema] reader_status 非法：{rc.get('reader_status')!r}")
    for c in asset.get("claims", []):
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
    return (check_schema_skeleton(asset)
            + check_anchors(asset, parents)
            + check_verbatim(asset, parents)
            + check_disposition(asset, manifest, prep_dir)
            + check_isolation(asset))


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
        manifest = {"chapters": [{"chapter_id": "J01-C001"}],
                    "_manifest_sha256": "a" * 64}
        (d / "disp.json").write_text(json.dumps({
            "chapters": [{"chapter_id": "J01-C001", "status": "read_cited",
                          "cited_by": ["B001-A01"]}]}), encoding="utf-8")

        good = {
            "schema": "yi-reading/1", "book_id": "B001",
            "source_sha256": "b" * 64,
            "reading_contract": {
                "scope": "thematic", "reading_mode": "fresh",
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

    if fails:
        print("× selftest 失败：")
        for f in fails:
            print(f"  - {f}")
        return 1
    print("√ selftest 通过：锚点/逐字/漏章/full未读/basis缺/裸案例卡 六类负例全部判红")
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
