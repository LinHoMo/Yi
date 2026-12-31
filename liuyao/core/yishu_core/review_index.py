"""核对随包释义索引。摘要检测交付后内容漂移，原书和独立复核由构建时另验。"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import re


def catalog_digest(payload: dict) -> str:
    """与 library/reading/review.py 的稳定 JSON 口径一致，校验时不含摘要自身。"""
    raw = json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def load_rules(path: Path, subject: str) -> dict[str, list[dict]]:
    try:
        index = json.loads(path.read_text(encoding="utf-8"))
        if (not isinstance(index, dict) or index.get("schema") != "yi-reviewed/1"
                or index.get("subject") != subject or not isinstance(index.get("entries"), list)
                or index.pop("catalog_sha256", None) != catalog_digest(index)):
            return {}
    except (OSError, ValueError, RecursionError):
        return {}
    by_rule = {}
    seen = set()
    for card in index["entries"]:
        if not isinstance(card, dict) or card.get("kind") != "rule":
            continue
        if card.get("review_status") not in ("external", "independent_model"):
            continue
        if not all(isinstance(card.get(k), str) and card[k].strip()
                   for k in ("rule_id", "claim_id", "summary", "book", "edition")):
            continue
        if not all(isinstance(card.get(k), str) and re.fullmatch("[0-9a-f]{64}", card[k])
                   for k in ("source_sha256", "review_sha256")):
            continue
        refs = card.get("locations")
        if not isinstance(refs, list) or not refs or not all(
                isinstance(loc, dict) and type(loc.get("line")) is int and loc["line"] > 0
                and all(isinstance(loc.get(k), str) and loc[k].strip() for k in ("anchor", "chapter"))
                for loc in refs):
            continue
        if card["claim_id"] in seen:
            return {}
        seen.add(card["claim_id"])
        by_rule.setdefault(card["rule_id"], []).append(card)
    return by_rule
