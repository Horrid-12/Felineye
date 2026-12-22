"""Breeder-consented collection records for the breed-v1 candidate pool.

This is an intake ledger, not an auth system and not a training exporter.
Contributor consent is explicit, append-only, and required before an uploaded
image can enter the existing review queue. Public availability is never used as
permission.
"""
from __future__ import annotations

import json
import os
import time
import uuid
from datetime import date
from pathlib import Path
from typing import Any, Dict, Iterable, List

from .breed_dataset import dhash64, hamming, sha256_bytes, validate_image_bytes
from .breed_evidence import evidence_summary
from .license_exclusions import is_license_excluded
from .breed_review import (
    image_status, load_asset_type_overrides, load_reviews, training_eligibility,
)
from .breed_v3 import (
    MIN_INDEPENDENT_TEST_GROUPS, TARGET_INDEPENDENT_TEST_GROUPS,
    independent_test_coverage, source_shift, specimen_diversity,
)

CONTRIBUTORS_LOG = "contributors.jsonl"
CONSENTS_LOG = "consents.jsonl"
ANIMALS_LOG = "animals.jsonl"
CONTRIBUTIONS_LOG = "contributions.jsonl"
REQUIRED_CONSENT_SCOPE = "machine_learning"
BREEDER_SOURCE = "breeder-consented"
# Manx and Tonkinese first: public sources are exhausted and the v2 lockbox
# has fewer than five independent groups for both.
BREEDER_INTAKE_BREEDS = (
    "manx", "tonkinese", "norwegian-forest-cat", "siamese", "siberian",
)
BREEDER_PRIORITY_BREEDS = ("manx", "tonkinese")
BREED_IDENTIFICATION_STATUSES = ("confirmed", "unverified", "ambiguous")
# A single animal should not flood the pool with a photo series.
DEFAULT_MAX_IMAGES_PER_INDIVIDUAL = 12
CONTRIBUTION_NEAR_DUPLICATE_THRESHOLD = 5


def _max_images_per_individual() -> int:
    raw = os.getenv(
        "BREEDER_MAX_IMAGES_PER_INDIVIDUAL", str(DEFAULT_MAX_IMAGES_PER_INDIVIDUAL)
    ).strip()
    try:
        return max(1, int(raw))
    except ValueError:
        return DEFAULT_MAX_IMAGES_PER_INDIVIDUAL


def _now() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def _read(path: Path) -> List[Dict[str, Any]]:
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def _append(path: Path, row: Dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(row, ensure_ascii=True) + "\n")


def _latest(rows: Iterable[Dict[str, Any]], key: str) -> Dict[str, Dict[str, Any]]:
    result: Dict[str, Dict[str, Any]] = {}
    for row in rows:
        if row.get(key):
            result[str(row[key])] = row
    return result


def _phash_int(value: Any) -> int | None:
    if isinstance(value, int):
        return value
    if isinstance(value, str) and len(value) == 16:
        try:
            return int(value, 16)
        except ValueError:
            return None
    return None


def contributors(root: Path) -> List[Dict[str, Any]]:
    records = _latest(_read(root / CONTRIBUTORS_LOG), "contributor_id")
    consents = _latest(_read(root / CONSENTS_LOG), "contributor_id")
    output = []
    for record in records.values():
        consent = consents.get(record["contributor_id"])
        scope = list(consent.get("scope", [])) if consent else []
        active = bool(consent and consent.get("status") == "active")
        output.append({
            **record,
            "consent_status": consent.get("status") if consent else "missing",
            "consent_date": consent.get("consent_date") if consent else None,
            "consent_reference": consent.get("consent_reference") if consent else None,
            "consent_scope": scope,
            "consent_active": active and REQUIRED_CONSENT_SCOPE in scope,
        })
    return sorted(output, key=lambda row: row["contributor_id"])


def contributor_map(root: Path) -> Dict[str, Dict[str, Any]]:
    return {row["contributor_id"]: row for row in contributors(root)}


def consent_active(root: Path, contributor_id: str | None) -> bool:
    if not contributor_id:
        return True
    return bool(contributor_map(root).get(contributor_id, {}).get("consent_active"))


def create_contributor(
    root: Path,
    *,
    display_name: str,
    contact_reference: str,
    consent_reference: str,
    consent_scope: List[str],
    cattery_id: str | None,
    recorded_by: str,
    breeder_reference: str | None = None,
) -> Dict[str, Any]:
    display_name = display_name.strip()
    contact_reference = contact_reference.strip()
    consent_reference = consent_reference.strip()
    scope = sorted({item.strip().lower() for item in consent_scope if item.strip()})
    if not display_name or not contact_reference or not consent_reference:
        raise ValueError("display_name, contact_reference and consent_reference are required")
    if REQUIRED_CONSENT_SCOPE not in scope:
        raise ValueError("explicit machine_learning consent is required")
    contributor_id = f"contrib-{uuid.uuid4().hex[:12]}"
    stamp = _now()
    _append(root / CONTRIBUTORS_LOG, {
        "contributor_id": contributor_id,
        "display_name": display_name,
        "breeder_reference": (breeder_reference or display_name).strip(),
        "contact_reference": contact_reference,
        "cattery_id": cattery_id.strip() if cattery_id else None,
        "created_at": stamp,
        "recorded_by": recorded_by,
    })
    _append(root / CONSENTS_LOG, {
        "contributor_id": contributor_id,
        "status": "active",
        "consent_date": stamp[:10],
        "consent_reference": consent_reference,
        "scope": scope,
        "recorded_at": stamp,
        "recorded_by": recorded_by,
    })
    return contributor_map(root)[contributor_id]


def revoke_consent(root: Path, contributor_id: str, reason: str, recorded_by: str) -> Dict[str, Any]:
    if contributor_id not in contributor_map(root):
        raise ValueError("unknown contributor")
    if not reason.strip():
        raise ValueError("revocation reason is required")
    _append(root / CONSENTS_LOG, {
        "contributor_id": contributor_id,
        "status": "revoked",
        "revoked_at": _now(),
        "reason": reason.strip(),
        "recorded_by": recorded_by,
    })
    return contributor_map(root)[contributor_id]


def register_animal(
    root: Path,
    *,
    breed_id: str,
    cattery_id: str,
    identification_evidence: str,
    animal_id: str | None,
    recorded_by: str,
    coat_pattern: str | None = None,
    coat_color: str | None = None,
    age_class: str | None = None,
    breeder_reference: str | None = None,
    breed_identification_status: str = "unverified",
) -> Dict[str, Any]:
    cattery_id = cattery_id.strip()
    evidence = identification_evidence.strip()
    if not cattery_id or not evidence:
        raise ValueError("cattery_id and identification_evidence are required")
    status = (breed_identification_status or "unverified").strip().lower()
    if status not in BREED_IDENTIFICATION_STATUSES:
        raise ValueError(
            f"breed_identification_status must be one of {BREED_IDENTIFICATION_STATUSES}")
    animal_id = (animal_id or f"animal-{uuid.uuid4().hex[:12]}").strip()
    existing = _latest(_read(root / ANIMALS_LOG), "animal_id")
    if animal_id in existing:
        raise ValueError("animal_id already exists; reuse it for another photograph")
    row = {
        "animal_id": animal_id,
        "breed_id": breed_id,
        "cattery_id": cattery_id,
        "identification_evidence": evidence,
        "breed_identification_status": status,
        "breeder_reference": (
            breeder_reference.strip() if breeder_reference and breeder_reference.strip()
            else None
        ),
        "coat_pattern": coat_pattern.strip() if coat_pattern and coat_pattern.strip() else None,
        "coat_color": coat_color.strip() if coat_color and coat_color.strip() else None,
        "age_class": age_class.strip() if age_class and age_class.strip() else None,
        "created_at": _now(),
        "recorded_by": recorded_by,
    }
    _append(root / ANIMALS_LOG, row)
    return row


def animals(root: Path) -> List[Dict[str, Any]]:
    return sorted(_latest(_read(root / ANIMALS_LOG), "animal_id").values(),
                  key=lambda row: row["animal_id"])


def _find_animal(root: Path, animal_id: str) -> Dict[str, Any]:
    animal = _latest(_read(root / ANIMALS_LOG), "animal_id").get(animal_id)
    if not animal:
        raise ValueError("unknown animal_id")
    return animal


def record_contribution(
    root: Path,
    *,
    data: bytes,
    original_filename: str,
    photographer: str,
    contributor_id: str,
    animal_id: str,
    cattery_id: str,
    collection_date: str,
    consent_reference: str,
    recorded_by: str,
    pose: str | None = None,
    lighting: str | None = None,
    coat_pattern: str | None = None,
    coat_color: str | None = None,
    age_class: str | None = None,
) -> Dict[str, Any]:
    contributor = contributor_map(root).get(contributor_id)
    if not contributor or not contributor["consent_active"]:
        raise ValueError("contributor consent is missing or revoked")
    if consent_reference.strip() != contributor.get("consent_reference"):
        raise ValueError("consent_reference does not match active consent")
    animal = _find_animal(root, animal_id)
    if animal["cattery_id"] != cattery_id or not cattery_id.strip():
        raise ValueError("cattery_id must match the registered animal")
    if animal["breed_id"] not in BREEDER_INTAKE_BREEDS:
        raise ValueError(
            "breeder intake is limited to Manx, Tonkinese, Norwegian Forest Cat, "
            "Siamese and Siberian")
    breed_status = str(animal.get("breed_identification_status") or "unverified")
    if breed_status == "ambiguous":
        raise ValueError(
            "breed identification is ambiguous; resolve it before contributing")
    if not original_filename.strip() or not photographer.strip() or not consent_reference.strip():
        raise ValueError("filename, photographer and consent reference are required")
    try:
        date.fromisoformat(collection_date.strip())
    except ValueError as exc:
        raise ValueError("collection_date must be YYYY-MM-DD") from exc
    try:
        image, width, height, image_format = validate_image_bytes(data)
    except ValueError as exc:
        raise ValueError(str(exc)) from exc
    phash = format(dhash64(image), "016x")
    del image
    original_sha256 = sha256_bytes(data)
    existing = _read(root / CONTRIBUTIONS_LOG)
    manifest = _read(root / "manifest.jsonl")
    if any(row.get("original_sha256") == original_sha256 or row.get("sha256") == original_sha256
           for row in [*existing, *manifest]):
        raise ValueError("duplicate original image hash")
    for row in [*existing, *manifest]:
        known = _phash_int(row.get("phash"))
        if known is not None and hamming(int(phash, 16), known) <= CONTRIBUTION_NEAR_DUPLICATE_THRESHOLD:
            raise ValueError(
                "near-duplicate image already recorded; submit a different photograph "
                "or individual")
    series_rows = manifest or existing
    per_individual = sum(
        1 for row in series_rows if str(row.get("individual_id") or "") == animal_id)
    if per_individual >= _max_images_per_individual():
        raise ValueError(
            f"image cap reached for {animal_id} "
            f"({_max_images_per_individual()} photographs); register a different individual")
    breeder_reference = (
        animal.get("breeder_reference")
        or contributor.get("breeder_reference")
        or contributor.get("display_name")
    )
    extension = "jpg" if image_format == "jpeg" else "png"
    relative = f"images/contributed/{animal['breed_id']}/{original_sha256}.{extension}"
    destination = root / relative
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_bytes(data)
    stamp = _now()
    contribution_id = f"contrib-image-{uuid.uuid4().hex[:12]}"
    row = {
        "contribution_id": contribution_id,
        "contributor_id": contributor_id,
        "animal_id": animal_id,
        "individual_id": animal_id,
        "cattery_id": cattery_id,
        "breed_id": animal["breed_id"],
        "breeder_reference": breeder_reference,
        "breed_identification_status": breed_status,
        "original_filename": original_filename.strip(),
        "original_sha256": original_sha256,
        "sha256": original_sha256,
        "phash": phash,
        "photographer": photographer.strip(),
        "contributor": contributor_id,
        "source": BREEDER_SOURCE,
        "collection_date": collection_date.strip(),
        "license_or_consent": consent_reference.strip(),
        "consent_reference": consent_reference.strip(),
        "pose": pose.strip() if pose and pose.strip() else None,
        "lighting": lighting.strip() if lighting and lighting.strip() else None,
        "coat_pattern": (coat_pattern or animal.get("coat_pattern") or "").strip() or None,
        "coat_color": (coat_color or animal.get("coat_color") or "").strip() or None,
        "age_class": (age_class or animal.get("age_class") or "").strip() or None,
        "width": width,
        "height": height,
        "format": image_format,
        "bytes": len(data),
        "file": relative,
        "collected_at": stamp,
        "recorded_by": recorded_by,
    }
    _append(root / CONTRIBUTIONS_LOG, row)
    from .breed_dataset import append_manifest
    append_manifest(root / "manifest.jsonl", {
        "id": original_sha256,
        "breed_id": animal["breed_id"],
        "split": "candidates",
        "file": relative,
        "sha256": original_sha256,
        "phash": phash,
        "source": BREEDER_SOURCE,
        "title": original_filename.strip(),
        "description_url": None,
        "author": photographer.strip(),
        "license": consent_reference.strip(),
        "license_or_consent": consent_reference.strip(),
        "attribution_required": False,
        "width": width,
        "height": height,
        "format": image_format,
        "bytes": len(data),
        "label_confidence": "unverified",
        "reviewers": [],
        "review_status": "pending",
        "quality_flags": [],
        "asset_type": "unknown",
        "training_eligible": False,
        "exclusion_reason": "not_yet_verified",
        "audit_reason": None,
        "collected_at": stamp[:10],
        "category_hint": animal["breed_id"],
        "retrieval": "breeder-consented",
        "individual_id": animal_id,
        "cattery_id": cattery_id,
        "breeder_reference": breeder_reference,
        "breed_identification_status": breed_status,
        "contributor_id": contributor_id,
        "consent_reference": consent_reference.strip(),
        "original_filename": original_filename.strip(),
        "original_sha256": original_sha256,
        "photographer": photographer.strip(),
        "collection_date": collection_date.strip(),
        "pose": pose.strip() if pose and pose.strip() else None,
        "lighting": lighting.strip() if lighting and lighting.strip() else None,
        "coat_pattern": (coat_pattern or animal.get("coat_pattern") or "").strip() or None,
        "coat_color": (coat_color or animal.get("coat_color") or "").strip() or None,
        "age_class": (age_class or animal.get("age_class") or "").strip() or None,
    })
    return row


def _active_contributor_ids(root: Path) -> set[str]:
    return {
        row["contributor_id"] for row in contributors(root) if row["consent_active"]
    }


def eligible_manifest_rows(
    dataset_root: Path, active: set[str] | None = None,
) -> List[Dict[str, Any]]:
    """Rows that pass the live eligibility rule in one dataset root."""
    rows = _read(dataset_root / "manifest.jsonl")
    reviews = load_reviews(dataset_root / "reviews.jsonl")
    overrides = load_asset_type_overrides(dataset_root / "asset_types.jsonl")
    reviewed_asset = {
        review["image_id"]: review["asset_type"]
        for review in reviews
        if review.get("asset_type") and review.get("image_id")
    }
    active = active if active is not None else _active_contributor_ids(dataset_root)
    # A frozen snapshot keeps the eligibility verdict but not the consent
    # ledgers; trust its recorded consent flag instead of re-deriving "missing".
    frozen = (dataset_root / "dataset_version.json").exists()
    eligible = []
    for row in rows:
        contributor_id = row.get("contributor_id")
        if not contributor_id:
            consented = True
        elif frozen:
            consented = bool(row.get("consent_active", True))
        else:
            consented = contributor_id in active
        asset = (
            overrides.get(row["id"])
            or reviewed_asset.get(row["id"])
            or row.get("asset_type")
            or "unknown"
        )
        status = image_status(reviews, row["id"])
        allowed, _ = training_eligibility(
            asset, status, consented, license_excluded=is_license_excluded(row))
        if allowed:
            eligible.append(row)
    return eligible


def collection_dashboard(
    root: Path,
    target_by_breed: Dict[str, int],
    test_root: Path | None = None,
) -> Dict[str, Any]:
    rows = _read(root / "manifest.jsonl")
    contributors_list = contributors(root)
    active_contributors = {
        row["contributor_id"] for row in contributors_list if row["consent_active"]
    }
    training_eligible = eligible_manifest_rows(root, active_contributors)
    test_eligible: List[Dict[str, Any]] = []
    if test_root is not None and (test_root / "manifest.jsonl").exists():
        test_eligible = eligible_manifest_rows(test_root)
    test_coverage = (
        independent_test_coverage(training_eligible, test_eligible)
        if test_root is not None else None
    )
    evidence = evidence_summary(training_eligible)
    validation_eligible = [
        row for row in training_eligible if row.get("partition") == "val"
    ]
    source_shift_report = (
        source_shift(validation_eligible, test_eligible) if test_eligible else None
    )
    by_breed: Dict[str, Dict[str, Any]] = {}
    training_eligible_ids = {row["id"] for row in training_eligible}
    for breed, target in target_by_breed.items():
        breed_rows = [row for row in rows if row.get("breed_id") == breed]
        eligible_rows = [row for row in breed_rows if row["id"] in training_eligible_ids]
        tracked_rows = [
            row for row in breed_rows
            if not row.get("contributor_id") or row["contributor_id"] in active_contributors
        ]
        animals_set = {row.get("individual_id") for row in tracked_rows if row.get("individual_id")}
        catteries_set = {row.get("cattery_id") for row in tracked_rows if row.get("cattery_id")}
        from collections import Counter
        per_specimen = Counter(
            row["individual_id"] for row in eligible_rows if row.get("individual_id")
        )
        identified_images = sum(per_specimen.values())
        diversity = specimen_diversity(tracked_rows)
        coverage = (test_coverage or {}).get("per_breed", {}).get(breed)
        evidence_row = (evidence.get("per_breed") or {}).get(breed, {})
        shift_row = (source_shift_report or {}).get("per_breed", {}).get(breed, {})
        test_sources: Dict[str, int] = {}
        for row in test_eligible:
            if row.get("breed_id") == breed:
                key = str(row.get("provider") or row.get("source") or "unknown")
                test_sources[key] = test_sources.get(key, 0) + 1
        by_breed[breed] = {
            "breed_id": breed,
            "priority": (
                BREEDER_PRIORITY_BREEDS.index(breed) + 1
                if breed in BREEDER_PRIORITY_BREEDS else None
            ),
            "target": target,
            "eligible_images": len(eligible_rows),
            "remaining": max(0, target - len(eligible_rows)),
            "unique_individuals": len(animals_set),
            "unique_catteries": len(catteries_set),
            # Specimen coverage over eligible images: identified vs explicitly
            # unknown identity, plus the largest same-specimen series.
            "identified_images": identified_images,
            "unknown_identity_images": len(eligible_rows) - identified_images,
            "eligible_specimens": len(per_specimen),
            "unique_specimens": len(per_specimen),
            "images_per_specimen_max": max(per_specimen.values(), default=0),
            # Breeder-side diversity (all consented rows, not just eligible ones).
            "unique_breeders": diversity["unique_breeders"],
            "unique_photographers": diversity["unique_photographers"],
            "unique_authors": diversity["unique_authors"],
            "coat_patterns": diversity["coat_patterns"],
            "coat_colors": diversity["coat_colors"],
            "age_classes": diversity["age_classes"],
            "images_per_individual": diversity["images_per_individual"],
            "images_per_individual_max": diversity["images_per_individual_max"],
            "individuals_with_multiple_images": diversity["individuals_with_multiple_images"],
            # Training-pool vs independent-test coverage.
            "training_images": (coverage or {}).get("training_images", 0),
            "training_author_groups": (coverage or {}).get("training_author_groups", 0),
            "independent_test_images": (coverage or {}).get("test_images", 0),
            "independent_test_groups": (coverage or {}).get("test_author_groups", 0),
            "independent_test_specimens": (coverage or {}).get("test_specimen_groups", 0),
            "independent_test_sufficient": (coverage or {}).get("sufficient"),
            "independent_test_status": (coverage or {}).get("status"),
            "independent_test_remaining_to_minimum": (
                (coverage or {}).get("remaining_to_minimum", 0)),
            "independent_test_remaining_to_target": (
                (coverage or {}).get("remaining_to_target", 0)),
            "independent_test_independent": (coverage or {}).get("independent"),
            # Explicit specimen targets: 5 is the measurement floor, 10 the goal.
            "specimen_target_minimum": MIN_INDEPENDENT_TEST_GROUPS,
            "specimen_target_goal": TARGET_INDEPENDENT_TEST_GROUPS,
            "remaining_specimens_to_minimum": (
                (coverage or {}).get("remaining_to_minimum", 0)),
            "remaining_specimens_to_target": (
                (coverage or {}).get("remaining_to_target", 0)),
            # Breed-label evidence tiers (never upgraded by this report).
            "evidence_tiers": evidence_row.get("tiers", {}),
            "insufficient_evidence_images": evidence_row.get("insufficient_evidence_images", 0),
            "title_does_not_name_breed": evidence_row.get("title_does_not_name_breed", 0),
            "weak_top_authors": evidence_row.get("weak_top_authors", []),
            # Source mix of the independent test rows for this breed.
            "test_sources": dict(sorted(test_sources.items())),
            "test_source_js_divergence": shift_row.get("source_js_divergence"),
        }
    consent_complete = sum(1 for row in contributors_list if row["consent_active"])
    return {
        "generated": _now(),
        "contributors": {
            "total": len(contributors_list),
            "consent_complete": consent_complete,
            "active": consent_complete,
            "revoked": sum(1 for row in contributors_list if row["consent_status"] == "revoked"),
        },
        "breeder_targets": {
            "per_breed": target_by_breed,
            "priority": list(BREEDER_PRIORITY_BREEDS),
        },
        "dataset": specimen_diversity(training_eligible),
        "evidence": evidence,
        "test_coverage": test_coverage,
        "validation_test_source_shift": source_shift_report,
        "specimen_targets": {
            "minimum": MIN_INDEPENDENT_TEST_GROUPS,
            "goal": TARGET_INDEPENDENT_TEST_GROUPS,
        },
        "per_breed": by_breed,
    }
