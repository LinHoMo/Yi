"""重建单本研究卡和全书进度。版本分开、争议并列，逐章重算。"""
from __future__ import annotations

import argparse
import json
import sys
import tempfile
from collections import Counter
from functools import lru_cache
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

if __package__:
    from . import prepare, verify
    from .review import digest, reviewed_claims
else:
    import prepare
    import verify
    from review import digest, reviewed_claims

READING = Path(__file__).resolve().parent
BOOKS = READING.parent / "books"
ROOT = BOOKS.parent.parent
sys.path.insert(0, str(ROOT / "devkit"))
from check_source_licenses import parse_registry


def read_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


@lru_cache(maxsize=1)
def source_licenses() -> list[dict]:
    records, errors = parse_registry((ROOT / "docs" / "SOURCE-LICENSES.md").read_text(encoding="utf-8"))
    if errors:
        raise ValueError("；".join(errors))
    return records


def provenance(asset: dict) -> dict:
    name = asset["source_file"]
    matches = [b for b in read_json(BOOKS / "registry.json")["books"]
               if b["kind"] == "base" and b["file"] == name and b["sha256"] == asset["source_sha256"]
               and b["subject"] == asset.get("subject", b["subject"])]
    if len(matches) != 1:
        raise ValueError(f"{name} 底本登记不唯一或摘要不符，请核对 subject 和底本版本")
    subject = matches[0]["subject"]
    versions = [r for r in read_json(BOOKS / subject / "edition_register.json")["works"]
                if name == r["base"] or name in r["references"]]
    licenses = [r for r in source_licenses() if r["disc"] == subject
                and r["source_file"] == f"data/sources/{name}"]
    if len(versions) != 1 or len(licenses) != 1:
        raise ValueError(f"{name} 版本链或许可登记缺失或重复")
    work = versions[0]
    return {"subject": subject, "book": work["work"], "edition": name,
            "source_sha256": matches[0]["sha256"], "chain": work["chain"],
            "license_status": licenses[0]["license_status"]}


def extract_cards(directory: Path) -> dict:
    """由原书重建段落，拒绝沿用未经核对的本地缓存。"""
    asset = read_json(directory / "asset.json")
    if asset["book_id"] != directory.name:
        raise ValueError(f"{directory.name} 资产书号不符")
    source = provenance(asset)
    src = BOOKS / source["subject"] / source["edition"]
    with tempfile.TemporaryDirectory(prefix="yi-reading-") as tmp:
        folder = Path(tmp)
        prepare.prepare(src, directory.name, folder)
        manifest, parents = verify.load_prepared(folder)
        if ((folder / "manifest.json").read_bytes() != (directory / "manifest.json").read_bytes()
                or manifest["_manifest_sha256"] != (directory / "manifest.sha256").read_text().strip()):
            raise ValueError(f"{directory.name} 实际底本重建清单与登记不一致")
    problems = verify.audit(asset, manifest, parents, directory)
    if problems:
        raise ValueError(f"{directory.name} " + "；".join(problems))
    reviews, _ = reviewed_claims(asset, parents, directory)
    chapters = {c["chapter_id"]: c for c in manifest["chapters"]}
    rc = asset["reading_contract"]
    dispositions = read_json(directory / rc["chapter_disposition_file"])["chapters"]
    count = Counter(c["status"] for c in dispositions)
    cards = []
    for claim in asset["claims"]:
        locations = []
        for ref in dict.fromkeys(claim["source_refs"]):
            anchor = parents[ref]
            chapter = chapters[anchor["chapter_id"]]
            locations.append({"anchor": ref, "chapter": chapter["title"], "line": anchor["line"]})
        cards.append({**claim, "version": digest(claim), "locations": locations,
                      "review": reviews.get(claim["claim_id"])})
    progress = {"scope": rc["scope"], "structure": manifest["structure_confidence"],
                "chapters": len(chapters), "dispositions": dict(count),
                "read": sum(count[s] for s in ("read_cited", "read_background", "read_excluded")),
                "full_read": rc["scope"] == "full", "claims": len(cards), "accepted": len(reviews),
                "structured_rules": sum(bool(c.get("rule")) for c in cards)}
    return {"book_id": directory.name, "source": source, "progress": progress, "cards": cards}


def merge(subject: str | None = None) -> list[dict]:
    """禁止同一 claim_id 覆盖。重复底本只按本版进度报告，防止专题数叠加。"""
    books = []
    seen = set()
    for directory in sorted((READING / "pilot").glob("B*")):
        if not directory.is_dir():
            continue
        book = extract_cards(directory)
        if subject and book["source"]["subject"] != subject:
            continue
        for card in book["cards"]:
            cid = card["claim_id"]
            if cid in seen:
                raise ValueError(f"重复 claim_id {cid}")
            seen.add(cid)
        books.append(book)
    if not books:
        raise ValueError("未找到可核查试点")
    return books


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--subject", choices=["liuyao", "bazi"])
    ap.add_argument("--cards", action="store_true", help="包含研究卡，限研究区")
    args = ap.parse_args()
    try:
        books = merge(args.subject)
        if not args.cards:
            for book in books:
                book.pop("cards")
        print(json.dumps(books, ensure_ascii=False, indent=2))
        return 0
    except (ValueError, OSError, KeyError) as exc:
        ap.error(str(exc))


if __name__ == "__main__":
    raise SystemExit(main())
