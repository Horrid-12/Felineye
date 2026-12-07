"""Breeder-consented collection records for the breed-v1 candidate pool.

This is an intake ledger, not an auth system and not a training exporter.
Contributor consent is explicit, append-only, and required before an uploaded
image can enter the existing review queue. Public availability is never used as
permission.
"""
from __future__ import annotations

import json
import time
import uuid
from datetime import date
from pathlib import Path
from typing import Any, Dict, Iterable, List

from .breed_dataset import sha256_bytes, validate_image_bytes
from .breed_review import image_status, load_reviews, training_eligibility

CONTRIBUTORS_LOG = "contributors.jsonl"
CONSENTS_LOG = "consents.jsonl"
ANIMALS_LOG = "animals.jsonl"
CONTRIBUTIONS_LOG = "contributions.jsonl"
REQUIRED_CONSENT_SCOPE = "machine_learning"
BREEDER_SOURCE = "breeder-consented"
BREEDER_INTAKE_BREEDS = (
    "manx", "norwegian-forest-cat", "siamese", "siberian", "tonkinese",
)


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
) -> Dict[str, Any]:
    cattery_id = cattery_id.strip()
    evidence = identification_evidence.strip()
    if not cattery_id or not evidence:
        raise ValueError("cattery_id and identification_evidence are required")
    animal_id = (animal_id or f"animal-{uuid.uuid4().hex[:12]}").strip()
    existing = _latest(_read(root / ANIMALS_LOG), "animal_id")
    if animal_id in existing:
        raise ValueError("animal_id already exists; reuse it for another photograph")
    row = {
        "animal_id": animal_id,
        "breed_id": breed_id,
        "cattery_id": cattery_id,
        "identification_evidence": evidence,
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
            "breeder intake is limited to Manx, Norwegian Forest Cat, "
            "Siamese, Siberian and Tonkinese")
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
    del image
    original_sha256 = sha256_bytes(data)
    existing = _read(root / CONTRIBUTIONS_LOG)
    manifest = _read(root / "manifest.jsonl")
    if any(row.get("original_sha256") == original_sha256 or row.get("sha256") == original_sha256
           for row in [*existing, *manifest]):
        raise ValueError("duplicate original image hash")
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
        "original_filename": original_filename.strip(),
        "original_sha256": original_sha256,
        "sha256": original_sha256,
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


def collection_dashboard(root: Path, target_by_breed: Dict[str, int]) -> Dict[str, Any]:
    rows = _read(root / "manifest.jsonl")
    reviews = load_reviews(root / "reviews.jsonl")
    contributors_list = contributors(root)
    active_contributors = {
        row["contributor_id"] for row in contributors_list if row["consent_active"]
    }
    by_breed: Dict[str, Dict[str, Any]] = {}
    for breed, target in target_by_breed.items():
        breed_rows = [row for row in rows if row.get("breed_id") == breed]
        eligible_rows = []
        for row in breed_rows:
            active = not row.get("contributor_id") or row["contributor_id"] in active_contributors
            asset = row.get("asset_type", "unknown")
            status = image_status(reviews, row["id"])
            eligible, _ = training_eligibility(asset, status, active)
            if eligible:
                eligible_rows.append(row)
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
        by_breed[breed] = {
            "breed_id": breed,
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
            "images_per_specimen_max": max(per_specimen.values(), default=0),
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
        "per_breed": by_breed,
    }
