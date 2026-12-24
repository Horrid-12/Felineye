#!/usr/bin/env python
"""Stage fresh test candidates without touching existing datasets or lockboxes.

Collects independently sourced candidates (new author, title and content hash
relative to breed-v1, breed-v2-test and all frozen snapshots) into a separate
staging root. Every candidate stays pending / unidentified / training-ineligible.
Human verification, specimen identification and training eligibility are
tracked as separate stages; nothing is reviewed, promoted, frozen or trained.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Dict, List

REPO = Path(__file__).resolve().parents[2]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from backend.app.services.breed_dataset import (  # noqa: E402
    CommonsClient, legacy_test_hashes, load_manifest,
)
from backend.app.services.breed_review import load_reviews, image_status  # noqa: E402
from backend.app.services.breed_training_audit import normalize_title  # noqa: E402
from backend.app.services.breed_v2_collection import (  # noqa: E402
    OpenverseClient, collect_v2_candidates, list_commons_candidates,
    list_openverse_candidates, order_diverse_candidates, authors_match,
)

DEFAULT_STAGING_ROOT = REPO / "backend/datasets/private-candidate-staging"
DEFAULT_BREEDS = ("manx", "tonkinese", "norwegian-forest-cat")


def _load_rows(path: Path) -> List[Dict[str, Any]]:
    return load_manifest(path) if path.exists() else []


def _exclusion_rows(staging_root: Path) -> List[Dict[str, Any]]:
    rows: List[Dict[str, Any]] = []
    datasets_root = REPO / "backend/datasets"
    candidates = [datasets_root / "breed-v1/manifest.jsonl", datasets_root / "breed-v2-test/manifest.jsonl"]
    candidates += sorted((datasets_root / "frozen").glob("*/manifest.jsonl"))
    for path in candidates:
        if path.resolve() == (staging_root / "manifest.jsonl").resolve():
            continue
        rows.extend(_load_rows(path))
    return rows


def _author_excluded(author: str, rows: List[Dict[str, Any]]) -> bool:
    return bool(author) and any(authors_match(author, str(r.get("author") or "")) for r in rows)


def _write_tracking(staging_root: Path) -> None:
    manifest = _load_rows(staging_root / "manifest.jsonl")
    reviews = load_reviews(staging_root / "reviews.jsonl") if (staging_root / "reviews.jsonl").exists() else []
    tracking = []
    for row in sorted(manifest, key=lambda r: (str(r.get("breed_id")), str(r.get("id")))):
        status = image_status(reviews, str(row.get("id"))) if reviews else str(row.get("review_status") or "pending")
        individual = row.get("individual_id")
        cattery = row.get("cattery_id")
        tracking.append({
            "candidate_id": row.get("id"),
            "breed_id": row.get("breed_id"),
            "source": row.get("source"),
            "author": row.get("author"),
            "title": row.get("title"),
            "license": row.get("license"),
            "description_url": row.get("description_url"),
            "file": row.get("file"),
            "breed_evidence": {
                "title": row.get("title"),
                "description": row.get("source_description") or "",
                "categories": row.get("categories") or [],
                "category_hint": row.get("category_hint"),
                "retrieval": row.get("retrieval"),
                "diversity_tags": row.get("diversity_tags") or {},
                "label_confidence": row.get("label_confidence") or "unverified",
            },
            "specimen": {
                "individual_id": individual,
                "cattery_id": cattery,
                "asset_type": row.get("asset_type"),
                "quality_flags": row.get("quality_flags") or [],
                "review_status": status,
            },
            "stages": {
                "collection": {
                    "status": "collected",
                    "collected_at": row.get("collected_at"),
                    "retrieval": row.get("retrieval"),
                    "sha256": row.get("sha256"),
                },
                "human_verification": {
                    "status": status,
                    "reviewers": row.get("reviewers") or [],
                },
                "specimen_identification": {
                    "status": "identified" if individual else "unidentified",
                    "individual_id": individual,
                    "cattery_id": cattery,
                },
                "training_eligibility": {
                    "status": "eligible" if row.get("training_eligible") else "ineligible",
                    "training_eligible": bool(row.get("training_eligible")),
                    "reason": row.get("exclusion_reason") or "staging_candidate",
                },
            },
        })
    out = staging_root / "tracking.jsonl"
    out.write_text("".join(json.dumps(item, ensure_ascii=True) + "\n" for item in tracking), encoding="utf-8")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--breeds", default=",".join(DEFAULT_BREEDS))
    parser.add_argument("--sources", default="commons", choices=["commons", "openverse", "all"])
    parser.add_argument("--target-root", type=Path, default=DEFAULT_STAGING_ROOT)
    parser.add_argument("--quota-per-breed", type=int, default=10)
    parser.add_argument("--max-new-per-author", type=int, default=1)
    parser.add_argument("--max-total-per-author", type=int, default=2)
    parser.add_argument("--commons-limit", type=int, default=500)
    parser.add_argument("--openverse-limit", type=int, default=200)
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args(argv)

    staging_root = args.target_root if args.target_root.is_absolute() else REPO / args.target_root
    exclusion_rows = _exclusion_rows(staging_root)
    breeds = [b.strip() for b in args.breeds.split(",") if b.strip()]
    print(f"exclusion_rows={len(exclusion_rows)} staging_root={staging_root}")
    commons_client = CommonsClient(min_interval=2.0, image_interval=0.6, retries=4) if args.sources in ("commons", "all") else None
    openverse_client = OpenverseClient(min_interval=2.0) if args.sources in ("openverse", "all") else None
    summary: Dict[str, Any] = {}
    for breed in breeds:
        candidates: List[Dict[str, Any]] = []
        openverse_urls = set()
        if commons_client is not None:
            candidates.extend(list_commons_candidates(
                commons_client, breed, limit=args.commons_limit, depth=5,
                max_categories=250, search_pages=1,
            ))
        if openverse_client is not None:
            ov = list_openverse_candidates(openverse_client, breed, limit=args.openverse_limit)
            openverse_urls.update(str(c.get("url") or "") for c in ov)
            candidates.extend(ov)
        deduped: List[Dict[str, Any]] = []
        seen = set()
        for cand in candidates:
            key = normalize_title(str(cand.get("title") or ""))
            if key in seen:
                continue
            seen.add(key)
            deduped.append(cand)
        ordered = order_diverse_candidates(deduped, breed)
        fresh = [
            c for c in ordered
            if not _author_excluded(str(c.get("author") or ""), exclusion_rows)
            and normalize_title(str(c.get("title") or "")) not in {
                normalize_title(str(r.get("title") or "")) for r in exclusion_rows
            }
        ]
        print(f"== {breed}: listed={len(deduped)} fresh_after_exclusions={len(fresh)}", flush=True)
        if args.dry_run:
            summary[breed] = {
                "listed": len(deduped), "fresh": len(fresh),
                "candidates": [
                    {"author": c.get("author"), "title": c.get("title"), "license": c.get("license"),
                     "source": c.get("source"), "description_url": c.get("description_url")}
                    for c in fresh
                ],
            }
            continue
        def download(url: str, destination: Path, _ov=openverse_urls) -> None:
            if url in _ov and openverse_client is not None:
                openverse_client.download(url, destination)
            elif commons_client is not None:
                commons_client.download(url, destination)
            elif openverse_client is not None:
                openverse_client.download(url, destination)
            else:
                raise RuntimeError("no downloader configured")

        counts = collect_v2_candidates(
            breed, fresh,
            downloader=download,
            target_root=staging_root,
            exclusion_rows=exclusion_rows,
            legacy_hashes=legacy_test_hashes(REPO),
            quota=args.quota_per_breed,
            mode="lockbox",
            max_new_per_author=args.max_new_per_author,
            max_total_per_author=args.max_total_per_author,
        )
        summary[breed] = counts
        print("   ", counts)
    if not args.dry_run:
        _write_tracking(staging_root)
        print(json.dumps(summary, indent=2))
    else:
        print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
