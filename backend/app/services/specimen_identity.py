"""Specimen identity for breed-v1: evidence-backed individual IDs.

An ``individual_id`` is only assigned when the available evidence supports it:
a cat named in multiple Commons titles by the same author, a same-photo crop
pair, or a same-session series with a distinctive shared title. Anything
weaker (single named photo, same author alone, a household with several cats,
generic colour titles) stays explicitly unknown — ``individual_id=None`` is
reported, never silently treated as a distinct specimen.

Assignments are curated below with the evidence that justifies each one and
applied through an append-only ``specimen_assignments.jsonl`` audit log plus
``set_group_ids`` manifest updates. Re-running is idempotent: rows already
carrying the target IDs are skipped. No review decision, eligibility rule or
split is changed here; identity only feeds grouping/coverage reporting.
"""
from __future__ import annotations

import json
import time
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence

from .breed_dataset import load_manifest, set_group_ids
from .breed_training_audit import (
    MIN_TEST_GROUPS_PER_BREED,
    MIN_VAL_GROUPS_PER_BREED,
    build_image_groups,
    normalize_author,
)

ASSIGNMENTS_LOG = "specimen_assignments.jsonl"

# Curated rules. Matching is case-insensitive substring on author and on every
# title fragment; breed must also match. ``individual_id=None`` with a
# ``cattery_id`` means the source states the cattery but not the cat.
_RULES: List[Dict[str, Optional[str]]] = [
    # --- named multi-photo series (same cat named across titles) ---
    {"breed_id": "siberian", "author": "Nickolas Titkov", "title": "NEV Centavr Danvel",
     "individual_id": "siberian-centavr-danvel", "cattery_id": None,
     "evidence": "same registered name 'NEV Centavr Danvel' in 3 Commons titles, same author"},
    {"breed_id": "siberian", "author": "Nickolas Titkov", "title": "Эос из Одиссеи",
     "individual_id": "siberian-eos-iz-odissei", "cattery_id": None,
     "evidence": "same champion name 'Эос из Одиссеи' in 2 Commons titles, same author"},
    {"breed_id": "siberian", "author": "Murmur", "title": "Ermes",
     "individual_id": "siberian-ermes", "cattery_id": None,
     "evidence": "cat named Ermes in 2 Commons titles (original + cropped), same author"},
    {"breed_id": "siamese", "author": "Nickolas Titkov", "title": "SIA Alexy an Angel Sighs of Americano",
     "individual_id": "siamese-alexy-an-angel-sighs-of-americano", "cattery_id": None,
     "evidence": "same registered name in 8 Commons titles, same author"},
    {"breed_id": "tonkinese", "author": "Nickolas Titkov", "title": "TON Edelweiss Ashana Magical",
     "individual_id": "tonkinese-edelweiss-ashana-magical", "cattery_id": None,
     "evidence": "same registered name in 7 Commons titles, same author"},
    {"breed_id": "siamese", "author": "5chw4r7z", "title": "Sid",
     "individual_id": "siamese-sid", "cattery_id": None,
     "evidence": "cat named Sid in 5 Commons titles by the same author"},
    {"breed_id": "manx", "author": "De Insomniis", "title": "Linus the Manx",
     "individual_id": "manx-linus", "cattery_id": None,
     "evidence": "numbered series 'Linus the Manx 1-4', same author"},
    {"breed_id": "tonkinese", "author": "Barb Henry", "title": "Java",
     "individual_id": "tonkinese-java", "cattery_id": None,
     "evidence": "cat named Java in 'Java' and 'Java Alert' titles, same author"},
    {"breed_id": "siamese", "author": "Kamée", "title": "Taschina",
     "individual_id": "siamese-taschina", "cattery_id": None,
     "evidence": "cat named Taschina in original + cropped titles, same author"},
    {"breed_id": "tonkinese", "author": "Edenvane", "title": "Eoleet Arcadia",
     "individual_id": "tonkinese-eoleet-arcadia", "cattery_id": "edenvane",
     "evidence": "name 'Eoleet Arcadia' in 4 Commons titles; cattery stated in author/titles"},
    {"breed_id": "tonkinese", "author": "Van Zuylenhove", "title": "Talli",
     "individual_id": "tonkinese-talli", "cattery_id": "van-zuylenhove",
     "evidence": "cat named Talli in 2 titles; cattery van Zuylenhove stated in title"},
    {"breed_id": "siamese", "author": "sam.romilly", "title": "Salvador",
     "individual_id": "siamese-salvador", "cattery_id": None,
     "evidence": "cat named Salvador in 2 Commons titles, same author"},
    {"breed_id": "siamese", "author": "OldYorkGuy", "title": "Friendly cat, 2016 09 13",
     "individual_id": "siamese-friendly-cat-2016-09-13", "cattery_id": None,
     "evidence": "same-day sequential series a/b/d/e on 2016-09-13, same author"},
    {"breed_id": "manx", "author": "Joseph Mischyshyn", "title": "White Manx",
     "individual_id": "manx-ballaugh-white", "cattery_id": None,
     "evidence": "consecutive geograph IDs of the white Manx at Ballavolley Lodge, same author"},
    # --- same-photo / same-session pairs (identical normalized title+author) ---
    {"breed_id": "tonkinese", "author": "Barb Henry", "title": "Approval (129813794)",
     "individual_id": "tonkinese-approval-129813794", "cattery_id": None,
     "evidence": "original + cropped revision of one photograph (same title/author)"},
    {"breed_id": "siamese", "author": "Martin Bahmann", "title": "Siam Lilac Point",
     "individual_id": "siamese-siam-lilac-point-2007", "cattery_id": None,
     "evidence": "original + cropped revision of one photograph (same title/author)"},
    {"breed_id": "siamese", "author": "adelle roux", "title": "I am Siamese (424131646)",
     "individual_id": "siamese-i-am-siamese-424131646", "cattery_id": None,
     "evidence": "original + cropped revision of one photograph (same title/author)"},
    {"breed_id": "norwegian-forest-cat", "author": "Don Williams", "title": "BlackNorwegianForestCatWinter",
     "individual_id": "norwegian-forest-cat-black-winter", "cattery_id": None,
     "evidence": "original + cropped revision of one photograph (same title/author)"},
    # --- cattery stated by source, individual not stated ---
    {"breed_id": "tonkinese", "author": "Edenvane", "title": "",
     "individual_id": None, "cattery_id": "edenvane",
     "evidence": "cattery 'chatterie de l'Esprit d'Edenvane' stated in Commons titles/author"},
    {"breed_id": "tonkinese", "author": "Van Zuylenhove", "title": "",
     "individual_id": None, "cattery_id": "van-zuylenhove",
     "evidence": "cattery van Zuylenhove stated in Commons title/author"},
]


def _matches(row: Dict[str, Any], rule: Dict[str, Optional[str]]) -> bool:
    if row.get("breed_id") != rule["breed_id"]:
        return False
    if (rule["author"] or "").lower() not in (row.get("author") or "").lower():
        return False
    title = rule["title"] or ""
    return not title or title.lower() in (row.get("title") or "").lower()


def plan_assignments(rows: Sequence[Dict[str, Any]]) -> Dict[str, Any]:
    """Dry-run: which rows would change, and any conflicting rules."""
    planned: List[Dict[str, Any]] = []
    conflicts: List[str] = []
    for row in rows:
        hits = [rule for rule in _RULES if _matches(row, rule)]
        individuals = {h["individual_id"] for h in hits if h["individual_id"]}
        if len(individuals) > 1:
            conflicts.append(row["id"])
            continue
        if not hits:
            continue
        individual = next(iter(individuals), None)
        cattery = next((h["cattery_id"] for h in hits if h["cattery_id"]), None)
        evidence = "; ".join(sorted({h["evidence"] or "" for h in hits}))
        changed = (
            individual is not None and row.get("individual_id") != individual
        ) or (
            cattery is not None and row.get("cattery_id") != cattery
        )
        planned.append({
            "image_id": row["id"],
            "breed_id": row.get("breed_id"),
            "previous_individual_id": row.get("individual_id"),
            "previous_cattery_id": row.get("cattery_id"),
            "individual_id": individual or row.get("individual_id"),
            "cattery_id": cattery or row.get("cattery_id"),
            "evidence": evidence,
            "changed": changed,
        })
    return {"planned": planned, "conflicts": conflicts}


def apply_assignments(dataset_root: Path, reviewer: str,
                      apply: bool = False) -> Dict[str, Any]:
    """Record planned assignments. Dry-run unless ``apply`` is true.

    Writes append-only ``specimen_assignments.jsonl`` rows for changed rows
    only, then updates the manifest via ``set_group_ids`` (which also appends
    the evidence to ``group_notes``). Idempotent: already-assigned rows are
    skipped, so a re-run writes nothing.
    """
    reviewer = (reviewer or "").strip()
    if not reviewer:
        raise ValueError("reviewer must be non-empty")
    rows = load_manifest(dataset_root / "manifest.jsonl")
    plan = plan_assignments(rows)
    if plan["conflicts"]:
        raise ValueError(f"conflicting identity rules for {plan['conflicts'][:5]}")
    changed = [p for p in plan["planned"] if p["changed"]]
    if apply and changed:
        stamp = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
        log_path = dataset_root / ASSIGNMENTS_LOG
        with log_path.open("a", encoding="utf-8") as handle:
            for item in changed:
                handle.write(json.dumps({
                    "image_id": item["image_id"],
                    "breed_id": item["breed_id"],
                    "previous_individual_id": item["previous_individual_id"],
                    "previous_cattery_id": item["previous_cattery_id"],
                    "individual_id": item["individual_id"],
                    "cattery_id": item["cattery_id"],
                    "evidence": item["evidence"],
                    "reviewer": reviewer,
                    "timestamp": stamp,
                }, ensure_ascii=True) + "\n")
        for item in changed:
            set_group_ids(
                dataset_root, item["image_id"],
                individual_id=item["individual_id"],
                cattery_id=item["cattery_id"],
                note=item["evidence"],
            )
    return {"matched": len(plan["planned"]), "changed": len(changed),
            "applied": bool(apply and changed), "reviewer": reviewer,
            "items": changed}


def specimen_coverage(rows: Sequence[Dict[str, Any]]) -> Dict[str, Any]:
    """Per-breed specimen coverage over training-eligible rows.

    Uses the manifest ``training_eligible`` flag (kept in sync by
    ``sync_manifest``); callers with unsynced rows should sync first.
    """
    eligible = [r for r in rows if r.get("training_eligible")]
    per_breed: Dict[str, Any] = {}
    for breed in sorted({r.get("breed_id", "") for r in eligible}):
        breed_rows = [r for r in eligible if r.get("breed_id") == breed]
        per_individual = Counter(
            r["individual_id"] for r in breed_rows if r.get("individual_id")
        )
        identified = sum(per_individual.values())
        per_breed[breed] = {
            "breed_id": breed,
            "eligible_images": len(breed_rows),
            "identified_images": identified,
            "unknown_identity_images": len(breed_rows) - identified,
            "unique_individuals": len(per_individual),
            "unique_catteries": len({r["cattery_id"] for r in breed_rows if r.get("cattery_id")}),
            "images_per_individual_max": max(per_individual.values(), default=0),
            "multi_image_specimens": sum(1 for n in per_individual.values() if n > 1),
            "identified_fraction": round(identified / len(breed_rows), 4) if breed_rows else 0.0,
        }
    total_identified = sum(v["identified_images"] for v in per_breed.values())
    return {
        "per_breed": per_breed,
        "total_eligible": len(eligible),
        "total_identified_images": total_identified,
        "total_unknown_identity_images": len(eligible) - total_identified,
        "total_unique_individuals": sum(v["unique_individuals"] for v in per_breed.values()),
    }


def unknown_identity_rows(rows: Sequence[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Eligible rows with no individual identity, for explicit reporting."""
    return [
        {"id": r["id"], "breed_id": r.get("breed_id"), "title": r.get("title"),
         "author": r.get("author"), "cattery_id": r.get("cattery_id")}
        for r in rows
        if r.get("training_eligible") and not r.get("individual_id")
    ]


def author_holdout_feasibility(rows: Sequence[Dict[str, Any]]) -> Dict[str, Any]:
    """Can an author-held-out split be formed honestly per breed?

    Groups are authors (via ``build_image_groups(group_by_author=True)``);
    a breed needs at least test + val + 1 training author groups. Breeds
    below that are reported infeasible instead of being split by image.
    """
    eligible = [r for r in rows if r.get("training_eligible")]
    needed = MIN_TEST_GROUPS_PER_BREED + MIN_VAL_GROUPS_PER_BREED + 1
    groups = build_image_groups(eligible, group_by_author=True) if eligible else []
    per_breed: Dict[str, Any] = {}
    feasible = True
    for breed in sorted({r.get("breed_id", "") for r in eligible}):
        breed_rows = [r for r in eligible if r.get("breed_id") == breed]
        authors = {normalize_author(r.get("author", "")) for r in breed_rows} - {""}
        breed_groups = [g for g in groups if breed in g["breed_ids"] and not g["mixed_breed"]]
        ok = len(breed_groups) >= needed
        feasible = feasible and ok
        per_breed[breed] = {
            "breed_id": breed,
            "eligible_images": len(breed_rows),
            "distinct_authors": len(authors),
            "author_groups": len(breed_groups),
            "required_author_groups": needed,
            "feasible": ok,
            "additional_author_groups_needed": max(0, needed - len(breed_groups)),
        }
    return {"feasible": feasible, "per_breed": per_breed,
            "rules": {"min_test_groups_per_breed": MIN_TEST_GROUPS_PER_BREED,
                      "min_val_groups_per_breed": MIN_VAL_GROUPS_PER_BREED,
                      "min_train_groups_per_breed": 1}}
