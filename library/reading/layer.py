"""按学科导出已审释义和定位。研究卡、案例及底本只在研究区读取。"""
from __future__ import annotations

import argparse
import json
import re
import sys
import tempfile
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

if __package__:
    from .merge import BOOKS, ROOT, merge, read_json
    from .review import digest
else:
    from merge import BOOKS, ROOT, merge, read_json
    from review import digest


def normalize(s: str) -> str:
    return re.sub(r"[\W_]+", "", s)


def public_summary(summary: str, original: str) -> bool:
    """只收独立释义。对照规范化后的整部底本，拦截照抄或加标点绕过。"""
    if not isinstance(summary, str) or not summary.strip():
        return False
    text = normalize(summary)
    if not text or text in original:
        return False
    return not any(text[i:i + 8] in original for i in range(len(text) - 7))


def eligible(card: dict, registry: dict, divergences: dict) -> bool:
    if (card.get("review") or {}).get("decision") != "accepted" or card.get("card_kind") not in ("concept", "quote", "rule"):
        return False
    for issue in card.get("divergence_ids", []):
        if divergences.get(issue) not in ("settled_by_engine", "settled_by_source"):
            return False
    if card["card_kind"] != "rule":
        return not card.get("rule_id")
    rule = card.get("rule") or {}
    target = registry.get(card.get("rule_id"))
    if not target:
        return False
    if target.get("rule_id") == "ming.tiaohou":
        lookup = rule.get("lookup") or {}
        cell = lookup.get("month_branch", "") + lookup.get("day_stem", "")
        if not cell or target.get("lookup_claims", {}).get(cell) != card["claim_id"]:
            return False
    elif target.get("claim_id") != card["claim_id"] or "lookup" in rule:
        return False
    if target.get("publication") == "research_only" or target.get("status") in (
            "open", "frozen_by_user", "registered_not_implemented"):
        return False
    return (all(isinstance(rule.get(k), str) and rule[k].strip() for k in ("judgment", "book"))
            and all(isinstance(rule.get(k), list) and rule[k]
                    and all(isinstance(text, str) and text.strip() for text in rule[k])
                    for k in ("conditions", "counter_examples")))


def index_for(subject: str, books: list[dict]) -> dict:
    directory = ROOT / subject / "data" / "rules"
    registry_dir = directory / "legacy" if subject == "liuyao" else directory
    catalog = read_json(registry_dir / "rule_registry.json")
    rows = catalog["rules"] + catalog.get("profile_rules", [])
    registry = {r["rule_id"]: r for r in rows}
    if len(registry) != len(rows):
        raise ValueError(f"{subject} 注册表存在重复 rule_id")
    issues = {r["id"]: r["status"] for r in read_json(directory / "divergences.json")["entries"]}
    entries = []
    review_lines = {}
    for book in books:
        source = book["source"]
        if subject != source["subject"] or book["progress"]["structure"] == "low":
            continue
        original = None
        for card in book["cards"]:
            if not eligible(card, registry, issues):
                continue
            if original is None:
                original = normalize((BOOKS / subject / source["edition"]).read_text(encoding="utf-8"))
            review = card["review"]
            # 复核者还会查异说、反例及前后文。单列参照行，不并入主张的直接出处。
            direct = {p["line"] for p in card["locations"]}
            extra = sorted({ev["line"] for ev in review["evidence"]} - direct)
            if extra:
                review_lines[card["claim_id"]] = extra
            lookup = (card.get("rule") or {}).get("lookup")
            if not public_summary(review["summary"], original):
                raise ValueError(f"{card['claim_id']} 释义须独立表述，禁止照录底本")
            entries.append({"claim_id": card["claim_id"], "rule_id": card.get("rule_id"),
                            **({"lookup": lookup} if lookup else {}),
                            "kind": card["card_kind"], "summary": review["summary"],
                            "book": source["book"], "edition": source["edition"],
                            "source_sha256": source["source_sha256"], "locations": card["locations"],
                            "review_status": review["review_status"], "review_sha256": digest(review)})
    index = {"schema": "yi-reviewed/1", "subject": subject, "entries": entries,
             "review_lines": review_lines}
    return {**index, "catalog_sha256": digest(index)}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--subject", required=True, choices=["bazi", "liuyao"])
    action = ap.add_mutually_exclusive_group()
    action.add_argument("--out", type=Path, help="分科 reviewed.json 输出路径")
    action.add_argument("--check", type=Path, help="核对已有索引内容")
    args = ap.parse_args()
    try:
        result = index_for(args.subject, merge(args.subject))
        data = (json.dumps(result, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
        if args.check:
            if args.check.read_bytes().replace(b"\r\n", b"\n") != data:
                raise ValueError(f"{args.check} 与当前审定记录不一致")
        elif args.out:
            target = args.out
            target.parent.mkdir(parents=True, exist_ok=True)
            if not target.is_file() or target.read_bytes() != data:
                with tempfile.TemporaryDirectory(dir=target.parent) as tmp:
                    candidate = Path(tmp) / target.name
                    candidate.write_bytes(data)
                    candidate.replace(target)
        else:
            print(data.decode("utf-8"), end="")
            return 0
        print(f"√ {args.subject} 审定索引 {len(result['entries'])} 条")
        return 0
    except (ValueError, OSError, KeyError) as exc:
        ap.error(str(exc))


if __name__ == "__main__":
    raise SystemExit(main())
