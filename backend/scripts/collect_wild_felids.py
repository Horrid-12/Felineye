#!/usr/bin/env python
"""Collect wild Felidae media from biodiversity sources into a staging dataset.

iNaturalist and GBIF are the primary sources; Smithsonian Open Access and
Vanderbilt Bioimages are supplementary. Breed datasets stay domestic-only.
This script feeds the species/atlas side with licensed observation media
instead of relying on a single image host.

Usage (repo root)::

    backend\\.venv\\Scripts\\python.exe backend\\scripts\\collect_wild_felids.py --dry-run
    backend\\.venv\\Scripts\\python.exe backend\\scripts\\collect_wild_felids.py --species otocolobus-manul,panthera-uncia --limit-per-species 30
    backend\\.venv\\Scripts\\python.exe backend\\scripts\\collect_wild_felids.py --sources gbif,smithsonian --dry-run
    backend\\.venv\\Scripts\\python.exe backend\\scripts\\collect_wild_felids.py --sources bioimages --dry-run

Nothing is trained, labelled verified or promoted here.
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
from backend.app.services.wild_felid_collection import (  # noqa: E402
    JsonHttpClient, collect_wild_felid_media, list_bioimages_candidates,
    list_gbif_candidates, list_inaturalist_candidates, list_smithsonian_candidates,
    source_mix,
)

CATALOG = REPO / "backend/app/data/species_catalog.json"
TAXON_IDS = REPO / "backend/app/data/taxon_ids.json"
DEFAULT_STAGING = REPO / "backend/datasets/wild-felid-staging"


def _species_index() -> Dict[str, Dict[str, Any]]:
    catalog = json.loads(CATALOG.read_text(encoding="utf-8"))
    taxa = json.loads(TAXON_IDS.read_text(encoding="utf-8"))["species"]
    index: Dict[str, Dict[str, Any]] = {}
    for item in catalog["species"]:
        if not item.get("is_wild"):
            continue
        resolved = taxa.get(item["id"]) or {}
        index[item["id"]] = {
            "scientific_name": item["scientific_name"],
            "inaturalist_taxon_id": resolved.get("inaturalist_taxon_id"),
            "gbif_taxon_key": resolved.get("gbif_taxon_key"),
        }
    return index


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--species", default="all", help="comma list of slugs or 'all'")
    parser.add_argument("--sources", default="inat,gbif",
                        help="comma list of inat,gbif,smithsonian,bioimages or 'all'")
    parser.add_argument("--limit-per-species", type=int, default=100,
                        help="maximum candidates gathered per source per species")
    parser.add_argument("--inat-page-size", type=int, default=200,
                        help="iNaturalist observations per page (max 200)")
    parser.add_argument("--gbif-page-size", type=int, default=300,
                        help="GBIF occurrences per page (max 300)")
    parser.add_argument("--max-pages-per-source", type=int, default=None,
                        help="optional page cap per source per species")
    parser.add_argument("--smithsonian-api-key", default=settings.smithsonian_api_key,
                        help="Smithsonian Open Access key (DEMO_KEY fallback)")
    parser.add_argument("--max-per-author", type=int, default=3)
    parser.add_argument("--staging-root", type=Path, default=DEFAULT_STAGING)
    parser.add_argument("--min-interval", type=float, default=1.0)
    parser.add_argument("--dry-run", action="store_true", help="list candidates only")
    args = parser.parse_args(argv)

    index = _species_index()
    slugs = sorted(index) if args.species == "all" else [
        s.strip() for s in args.species.split(",") if s.strip()]
    unknown = [s for s in slugs if s not in index]
    if unknown:
        print(f"[FAIL] unknown wild species: {unknown}")
        return 2
    allowed_sources = {"inat", "gbif", "smithsonian", "bioimages"}
    if args.sources.strip().lower() == "all":
        sources = set(allowed_sources)
    else:
        sources = {s.strip() for s in args.sources.split(",") if s.strip()}
    if not sources or not sources <= allowed_sources:
        print(f"[FAIL] sources must be inat,gbif,smithsonian,bioimages; got {sorted(sources)}")
        return 2

    client = JsonHttpClient(min_interval=args.min_interval)
    summary: Dict[str, Any] = {}
    for slug in slugs:
        entry = index[slug]
        candidates: List[Dict[str, Any]] = []
        if "inat" in sources and entry["inaturalist_taxon_id"]:
            try:
                candidates.extend(list_inaturalist_candidates(
                    client, slug, entry["scientific_name"],
                    int(entry["inaturalist_taxon_id"]),
                    limit=args.limit_per_species,
                    per_page=args.inat_page_size,
                    max_pages=args.max_pages_per_source))
            except Exception as exc:  # noqa: BLE001 - supplementary source must not abort run
                print(f"[warn] inat failed for {slug}: {exc}")
        if "gbif" in sources and entry["gbif_taxon_key"]:
            try:
                candidates.extend(list_gbif_candidates(
                    client, slug, entry["scientific_name"],
                    int(entry["gbif_taxon_key"]),
                    limit=args.limit_per_species,
                    page_size=args.gbif_page_size,
                    max_pages=args.max_pages_per_source))
            except Exception as exc:  # noqa: BLE001
                print(f"[warn] gbif failed for {slug}: {exc}")
        if "smithsonian" in sources:
            try:
                candidates.extend(list_smithsonian_candidates(
                    client, slug, entry["scientific_name"],
                    limit=args.limit_per_species,
                    page_size=min(100, max(1, args.limit_per_species)),
                    max_pages=args.max_pages_per_source,
                    api_key=args.smithsonian_api_key or "DEMO_KEY"))
            except Exception as exc:  # noqa: BLE001
                print(f"[warn] smithsonian failed for {slug}: {exc}")
        if "bioimages" in sources:
            try:
                candidates.extend(list_bioimages_candidates(
                    client, slug, entry["scientific_name"],
                    limit=args.limit_per_species))
            except Exception as exc:  # noqa: BLE001
                print(f"[warn] bioimages failed for {slug}: {exc}")
        by_source = Counter(str(c.get("source")) for c in candidates)
        print(f"== {slug}: listed={len(candidates)} {dict(by_source)}")
        if args.dry_run:
            summary[slug] = {
                "listed": len(candidates),
                "sources": dict(by_source),
                "distinct_authors": len({str(c.get("author")) for c in candidates}),
                "top_authors": Counter(str(c.get("author")) for c in candidates).most_common(5),
                "sample": [
                    {"author": c.get("author"), "source": c.get("source"),
                     "license": c.get("license"), "url": c.get("description_url")}
                    for c in candidates[:5]
                ],
            }
            continue
        counts = collect_wild_felid_media(
            slug, entry["scientific_name"], candidates,
            downloader=client.download, staging_root=args.staging_root,
            quota=args.limit_per_species,
            max_new_per_author=args.max_per_author,
        )
        print("   ", counts)
        summary[slug] = counts

    if not args.dry_run:
        manifest = args.staging_root / "manifest.jsonl"
        rows = [json.loads(line) for line in manifest.read_text(encoding="utf-8").splitlines()
                if line.strip()] if manifest.exists() else []
        summary["_staging"] = {
            "root": str(args.staging_root.resolve().relative_to(REPO)),
            "rows": len(rows),
            "sources": dict(Counter(str(r.get("source")) for r in rows)),
            "per_species": source_mix(rows),
        }
    print(json.dumps(summary, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
