"""逐张复核凭证与生成侧数据的绑定。独立取证的实质由隔离会话或真人负责。"""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path


def digest(obj: object) -> str:
    raw = json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def blind_task(asset: dict, claim: dict) -> dict:
    """盲审出题只给待核主张、适用条件和反例，保留不能反推出锚点的摘要。"""
    content = {"claim": claim, "manifest": asset["reading_contract"]["source_manifest_sha256"],
               "author_id": claim.get("author_id", asset.get("author_id")), "subject": asset.get("subject")}
    task = {"claim_id": claim["claim_id"], "source_file": asset["source_file"],
            "source_sha256": asset["source_sha256"], "content_sha256": digest(content),
            "claim": claim["claim"], "statement_type": claim["statement_type"]}
    rule = claim.get("rule") or {}
    if rule:
        task["rule"] = {k: rule[k] for k in ("judgment", "conditions", "counter_examples") if k in rule}
    # 早期反例说明里有内嵌的章节、段号标识，复核时过滤。
    def strip_locator(text: str) -> str:
        return re.sub(r"[（(]?(?:B\d+#)?J\d+-C\d+(?:-P\d+)?[）)]?", "", text)

    task["claim"] = strip_locator(task["claim"])
    if rule:
        for k, v in task["rule"].items():
            task["rule"][k] = [strip_locator(x) for x in v] if isinstance(v, list) else strip_locator(v)
    return task


def reviewed_claims(asset: dict, parents: dict, directory: Path) -> tuple[dict, list[str]]:
    """核对评审侧车。原始凭证保存在研究区，交付索引只保留摘要与定位。"""
    path = directory / "reviews.json"
    records = json.loads(path.read_text(encoding="utf-8")) if path.is_file() else []
    if not isinstance(records, list):
        return {}, ["[复核] reviews.json 必须为逐条凭证数组"]
    claims = {c.get("claim_id"): c for c in asset.get("claims", [])}
    approved, problems = {}, []
    seen = set()
    by_line = {p["line"]: p for p in parents.values()}
    for record in records:
        if not isinstance(record, dict) or not isinstance(record.get("claim_id"), str):
            problems.append("[复核] 凭证缺 claim_id")
            continue
        cid = record["claim_id"]
        if cid not in claims or cid in seen:
            problems.append(f"[复核] {cid} 凭证重复或主张不存在")
            continue
        seen.add(cid)
        claim = claims[cid]
        author, reviewer = claim.get("author_id", asset.get("author_id")), record.get("reviewer_id")
        if (not isinstance(author, str) or not author.strip() or not isinstance(reviewer, str)
                or not reviewer.strip() or reviewer.strip() == author.strip()
                or record.get("review_status") not in ("independent_model", "external")
                or record.get("independent_retrieval") is not True):
            problems.append(f"[复核] {cid} 缺生成者、独立取证者或复核方式，或存在自评")
            continue
        if (record.get("source_sha256") != asset.get("source_sha256") or
                record.get("content_sha256") != blind_task(asset, claim)["content_sha256"]):
            problems.append(f"[复核] {cid} 内容或底本版本变动，须重新复核")
            continue
        if record.get("decision") in ("hold", "disputed"):
            continue
        if (record.get("decision") != "accepted" or not isinstance(record.get("summary"), str)
                or not record["summary"].strip()):
            problems.append(f"[复核] {cid} 缺有效结论或独立释义")
            continue
        if not isinstance(record.get("evidence"), list):
            problems.append(f"[复核] {cid} 证据须为逐条数组")
            continue
        found = set()
        for ev in record["evidence"]:
            if not isinstance(ev, dict) or type(ev.get("line")) is not int or ev["line"] < 1:
                problems.append(f"[复核] {cid} 物理行须为正整数")
                break
            parent = by_line.get(ev["line"])
            quote, warrant = ev.get("quote"), ev.get("warrant")
            if (not parent or not isinstance(quote, str) or not quote.strip()
                    or quote not in parent["text"] or not isinstance(warrant, str) or not warrant.strip()):
                problems.append(f"[复核] {cid} 缺逐字原文、行号或语义支持说明")
                break
            found.add(parent["anchor"])
        else:
            if not found or not set(claim["source_refs"]).issubset(found):
                problems.append(f"[复核] {cid} 独立证据未覆盖直接引文，请裁决或搁置")
            else:
                approved[cid] = record
    status = asset.get("reading_contract", {}).get("reader_status")
    if status in ("independent_model", "external"):
        if not claims or set(claims) != set(approved) or any(
                r["review_status"] != status for r in approved.values()):
            problems.append(f"[复核] reader_status={status} 缺全套对应的独立凭证")
    return approved, problems
