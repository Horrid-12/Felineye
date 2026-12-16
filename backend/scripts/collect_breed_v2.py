#!/usr/bin/env python
"""Collect Dataset v2 candidates (test lockbox or train pool).

Lockbox mode (default) writes pending ``partition=test`` rows into
``backend/datasets/breed-v2-test`` and excludes every author/hash already in
the breed-v1 training pool. Train mode writes ordinary pending candidates
into breed-v1 for the existing review queue. Nothing is verified, trained or
promoted here.

Usage (repo root)::

    backend\\.venv\\Scripts\\python.exe backend\\scripts\\collect_breed_v2.py --dry-run
    backend\\.venv\\Scripts\\python.exe backend\\scripts\\collect_breed_v2.py
    backend\\.venv\\Scripts\\python.exe backend\\scripts\\collect_breed_v2.py --mode train --per-breed 20
"""
from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from pathlib import Path
from typing import Any, Dict, List

REPO = Path(__file__).resolve().parents[2]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from backend.app.config import settings  # noqa: E402
from backend.app.services.breed_dataset import CommonsClient, legacy_test_hashes, load_manifest  # noqa: E402
from backend.app.services.breed_training_audit import normalize_title  # noqa: E402
from backend.app.services.breed_v2_collection import (  # noqa: E402
    STUDY_BREEDS, FlickrClient, OpenverseClient, author_key, collect_v2_candidates,
    independence_report, list_commons_candidates, list_flickr_candidates,
    list_openverse_candidates, order_diverse_candidates,
)

DEFAULT_TRAIN_ROOT = REPO / "backend/datasets/breed-v1"
DEFAULT_LOCKBOX_ROOT = REPO / "backend/datasets/breed-v2-test"


def _dedupe(candidates: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    seen = set()
    out = []
    for candidate in candidates:
        title_key = normalize_title(str(candidate.get("title") or ""))
        url_key = str(candidate.get("url") or "")
        keys = {title_key, url_key} - {""}
        if keys & seen:
            continue
        seen.update(keys)
        out.append(candidate)
    return out


def _load_rows(root: Path) -> List[Dict[str, Any]]:
    path = root / "manifest.jsonl"
    return load_manifest(path) if path.exists() else []


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mode", choices=["lockbox", "train"], default="lockbox")
    parser.add_argument("--breeds", default=",".join(STUDY_BREEDS),
                        help="comma list or 'all' study breeds")
    parser.add_argument("--sources", default="all", choices=["all", "commons", "openverse", "flickr"])
    parser.add_argument("--openverse-providers", default="",
                        help="comma list of Openverse upstream sources (e.g. flickr)")
    parser.add_argument("--target-root", type=Path, default=None)
    parser.add_argument("--train-root", type=Path, default=DEFAULT_TRAIN_ROOT)
    parser.add_argument("--lockbox-root", type=Path, default=DEFAULT_LOCKBOX_ROOT)
    parser.add_argument("--quota-per-breed", type=int, default=12,
                        help="lockbox: total test images per breed including existing rows")
    parser.add_argument("--per-breed", type=int, default=25,
                        help="train: new candidates per breed this run")
    parser.add_argument("--max-per-author", type=int, default=2)
    parser.add_argument("--max-total-per-author", type=int, default=None,
                        help="default: lockbox=max-per-author, train=3")
    parser.add_argument("--commons-limit", type=int, default=500)
    parser.add_argument("--openverse-limit", type=int, default=200)
    parser.add_argument("--depth", type=int, default=5)
    parser.add_argument("--max-categories", type=int, default=250)
    parser.add_argument("--min-interval", type=float, default=1.2)
    parser.add_argument("--image-interval", type=float, default=0.6)
    parser.add_argument("--dry-run", action="store_true", help="list candidates only; download nothing")
    args = parser.parse_args(argv)

    breeds = list(STUDY_BREEDS) if args.breeds == "all" else \
        [b.strip() for b in args.breeds.split(",") if b.strip()]
    unknown = [b for b in breeds if b not in STUDY_BREEDS]
    if unknown:
        print(f"[FAIL] unknown study breeds: {unknown}")
        return 2
    target_root = args.target_root or (
        DEFAULT_LOCKBOX_ROOT if args.mode == "lockbox" else DEFAULT_TRAIN_ROOT)
    train_rows = _load_rows(args.train_root)
    lockbox_rows = _load_rows(args.lockbox_root)
    exclusion_rows = train_rows if args.mode == "lockbox" else lockbox_rows
    legacy = legacy_test_hashes(REPO)
    commons_client = CommonsClient(min_interval=args.min_interval,
                                   image_interval=args.image_interval) \
        if args.sources in ("all", "commons") else None
    openverse_client = OpenverseClient(min_interval=2.0) \
        if args.sources in ("all", "openverse") else None
    flickr_client = None
    if args.sources in ("all", "flickr"):
        if settings.flickr_api_key:
            flickr_client = FlickrClient(settings.flickr_api_key,
                                         min_interval=args.min_interval)
        else:
            print("[warn] FLICKR_API_KEY not set; Flickr discovery skipped")
    openverse_providers = [s.strip() for s in args.openverse_providers.split(",") if s.strip()]
    max_total = args.max_total_per_author
    if max_total is None:
        max_total = args.max_per_author if args.mode == "lockbox" else 3

    summary: Dict[str, Any] = {}
    for breed in breeds:
        candidates: List[Dict[str, Any]] = []
        if commons_client is not None:
            candidates.extend(list_commons_candidates(
                commons_client, breed, limit=args.commons_limit,
                depth=args.depth, max_categories=args.max_categories,
            ))
        openverse_urls = set()
        flickr_urls = set()
        if openverse_client is not None:
            ov = list_openverse_candidates(
                openverse_client, breed, limit=args.openverse_limit,
                sources=openverse_providers or None)
            openverse_urls = {str(c.get("url")) for c in ov}
            candidates.extend(ov)
        if flickr_client is not None:
            fl = list_flickr_candidates(flickr_client, breed, limit=args.openverse_limit)
            flickr_urls = {str(c.get("url")) for c in fl}
            candidates.extend(fl)
        candidates = _dedupe(candidates)
        print(f"== {breed}: listed={len(candidates)} "
              f"commons_requests={commons_client.requests if commons_client else 0} "
              f"openverse_requests={openverse_client.requests if openverse_client else 0} "
              f"flickr_requests={flickr_client.requests if flickr_client else 0}")
        if args.dry_run:
            ordered = order_diverse_candidates(candidates, breed)
            from backend.app.services.breed_v2_collection import author_matches_any
            fresh = [c for c in ordered if not author_matches_any(str(c.get("author") or ""), exclusion_rows)]
            summary[breed] = {
                "listed": len(candidates),
                "author_fresh_after_exclusion": len(fresh),
                "distinct_fresh_authors": len({author_key(str(c.get("author") or "")) for c in fresh}),
                "top_fresh_authors": Counter(str(c.get("author") or "") for c in fresh).most_common(10),
                "sample": [
                    {"author": c.get("author"), "title": c.get("title"),
                     "source": c.get("source"), "tags": c.get("diversity_tags")}
                    for c in fresh[:10]
                ],
            }
            continue

        def download(url: str, destination: Path, _ov=openverse_urls, _fl=flickr_urls) -> None:
            if url in _ov and openverse_client is not None:
                openverse_client.download(url, destination)
            elif url in _fl and flickr_client is not None:
                flickr_client.download(url, destination)
            elif commons_client is not None:
                commons_client.download(url, destination)
            elif openverse_client is not None:
                openverse_client.download(url, destination)
            elif flickr_client is not None:
                flickr_client.download(url, destination)
            else:  # pragma: no cover - guarded by --sources
                raise RuntimeError("no downloader configured")

        quota = args.quota_per_breed if args.mode == "lockbox" else args.per_breed
        counts = collect_v2_candidates(
            breed, candidates,
            downloader=download,
            target_root=target_root,
            exclusion_rows=exclusion_rows,
            legacy_hashes=legacy,
            quota=quota,
            mode=args.mode,
            max_new_per_author=args.max_per_author,
            max_total_per_author=max_total,
        )
        summary[breed] = counts
        print("   ", counts)

    if args.mode == "lockbox" and not args.dry_run:
        report = independence_report(_load_rows(target_root), train_rows)
        print("independence:", json.dumps(report, indent=2))
        summary["_independence"] = report
    print(json.dumps(summary, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
