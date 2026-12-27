"""从试点提取可复查的卡片，或仅将需要判定的主张发给独立复核者。"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

if __package__:
    from .review import blind_task
else:
    from review import blind_task

PILOT = Path(__file__).resolve().parent / "pilot"


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--book-id", required=True, help="试点 B 编号")
    ap.add_argument("--claim-id", action="append", help="限定主张，可重复")
    ap.add_argument("--blind", action="store_true", help="只输出独立复核题面")
    args = ap.parse_args()
    if not re.fullmatch(r"B\d{3,}", args.book_id):
        ap.error("书号格式错误")
    directory = PILOT / args.book_id
    try:
        if args.blind:
            asset = json.loads((directory / "asset.json").read_text(encoding="utf-8"))
            cards = [blind_task(asset, c) for c in asset["claims"] if c.get("card_kind") != "case"]
        else:
            if __package__:
                from .merge import extract_cards
            else:
                from merge import extract_cards
            cards = extract_cards(directory)["cards"]
        if args.claim_id:
            cards = [c for c in cards if c["claim_id"] in args.claim_id]
            if {c["claim_id"] for c in cards} != set(args.claim_id):
                ap.error("请求包含不存在或被隔离的主张")
        print(json.dumps(cards, ensure_ascii=False, indent=2))
        return 0
    except (OSError, KeyError, ValueError) as exc:
        ap.error(str(exc))


if __name__ == "__main__":
    raise SystemExit(main())
