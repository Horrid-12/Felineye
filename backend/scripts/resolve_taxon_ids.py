#!/usr/bin/env python
"""Resolve catalog species to live iNaturalist and GBIF taxon identifiers.

The catalog stores one iNaturalist taxon id and one GBIF taxon key per species.
Those identifiers drift and were partly placeholders, so wild-felid collection
resolves them from the scientific name and records the result in a tracked
file instead of trusting hand-typed values.

Usage (repo root)::

    backend\\.venv\\Scripts\\python.exe backend\\scripts\\resolve_taxon_ids.py
    backend\\.venv\\Scripts\\python.exe backend\\scripts\\resolve_taxon_ids.py --check
"""
from __future__ import annotations

import argparse
import json
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any, Dict, Optional

REPO = Path(__file__).resolve().parents[2]
CATALOG = REPO / "backend/app/data/species_catalog.json"
OUTPUT = REPO / "backend/app/data/taxon_ids.json"
USER_AGENT = "Felineye/1.0 (+https://github.com/felineye; taxon resolver)"
INAT_TAXA = "https://api.inaturalist.org/v1/taxa"
GBIF_MATCH = "https://api.gbif.org/v1/species/match"


def _get_json(url: str, timeout: int = 30) -> Dict[str, Any]:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=timeout) as resp:  # noqa: S310
        return json.loads(resp.read().decode("utf-8"))


def _binomial(name: str) -> str:
    parts = name.split()
    return " ".join(parts[:2]).lower() if len(parts) >= 2 else name.lower()


def _epithet_matches(wanted: str, found: str) -> bool:
    """Accept gender/synonym spelling drift (colocolo/colocola, aurata/auratus)."""
    if wanted == found:
        return True
    return len(wanted) >= 5 and len(found) >= 5 and wanted[:4] == found[:4]


def _pick_species(scientific_name: str, taxa: list[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
    genus, _, epithet = _binomial(scientific_name).partition(" ")
    candidates = [
        taxon for taxon in taxa
        if str(taxon.get("rank") or "") == "species"
        and _binomial(str(taxon.get("name") or "")).split(" ")[0] == genus
    ]
    for taxon in candidates:
        found = _binomial(str(taxon.get("name") or "")).split(" ")
        if len(found) > 1 and _epithet_matches(epithet, found[1]):
            return taxon
    return None


def resolve_inaturalist(scientific_name: str) -> Dict[str, Any]:
    params = urllib.parse.urlencode({"q": scientific_name, "per_page": 20})
    taxon = _pick_species(scientific_name, _get_json(
        f"{INAT_TAXA}/autocomplete?{params}").get("results") or [])
    if taxon is None:
        params = urllib.parse.urlencode(
            {"q": scientific_name, "rank": "species", "per_page": 50})
        taxon = _pick_species(scientific_name, _get_json(
            f"{INAT_TAXA}?{params}").get("results") or [])
    if taxon is not None:
        return {"id": int(taxon["id"]), "name": taxon["name"], "rank": taxon.get("rank")}
    return {}


def resolve_gbif(scientific_name: str) -> Dict[str, Any]:
    params = urllib.parse.urlencode({"name": scientific_name})
    data = _get_json(f"{GBIF_MATCH}?{params}")
    usage = data.get("usageKey")
    name = str(data.get("scientificName") or "")
    genus, _, epithet = _binomial(scientific_name).partition(" ")
    found = _binomial(name).split(" ")
    if usage and len(found) > 1 and found[0] == genus \
            and _epithet_matches(epithet, found[1]):
        return {"key": int(usage), "name": name, "status": data.get("status")}
    return {}


def resolve_all(previous: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    catalog = json.loads(CATALOG.read_text(encoding="utf-8"))
    previous = previous or {}
    species: Dict[str, Any] = {}
    for item in catalog["species"]:
        slug = item["id"]
        name = item["scientific_name"]
        inat = resolve_inaturalist(name)
        time.sleep(1.0)
        gbif = resolve_gbif(name)
        time.sleep(0.3)
        species[slug] = {
            "scientific_name": name,
            "inaturalist_taxon_id": inat.get("id"),
            "inaturalist_name": inat.get("name"),
            "gbif_taxon_key": gbif.get("key"),
            "gbif_name": gbif.get("name"),
            "gbif_status": gbif.get("status"),
        }
        old = previous.get(slug) or {}
        marker = "" if (
            old.get("inaturalist_taxon_id") == species[slug]["inaturalist_taxon_id"]
            and old.get("gbif_taxon_key") == species[slug]["gbif_taxon_key"]) else "  (changed)"
        print(f"{slug:28} inat={species[slug]['inaturalist_taxon_id']!s:9} "
              f"gbif={species[slug]['gbif_taxon_key']!s:9} {marker}")
    missing = [slug for slug, row in species.items()
               if row["inaturalist_taxon_id"] is None or row["gbif_taxon_key"] is None]
    if missing:
        raise SystemExit(f"unresolved taxa: {missing}")
    return {
        "generated": time.strftime("%Y-%m-%d"),
        "source": {
            "inaturalist": INAT_TAXA,
            "gbif": GBIF_MATCH,
        },
        "note": "Resolved from scientific names; verified against the live taxa APIs.",
        "species": species,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true",
                        help="compare the tracked file with the live APIs; write nothing")
    args = parser.parse_args(argv)
    previous = json.loads(OUTPUT.read_text(encoding="utf-8")).get("species", {}) \
        if OUTPUT.exists() else {}
    payload = resolve_all(previous)
    if args.check:
        drift = [slug for slug, row in payload["species"].items()
                 if previous.get(slug, {}).get("inaturalist_taxon_id") != row["inaturalist_taxon_id"]
                 or previous.get(slug, {}).get("gbif_taxon_key") != row["gbif_taxon_key"]]
        print(f"drift={len(drift)} {drift}")
        return 1 if drift else 0
    OUTPUT.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"wrote {OUTPUT.relative_to(REPO)} ({len(payload['species'])} species)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
