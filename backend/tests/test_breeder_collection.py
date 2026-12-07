"""Breeder-consented intake tests (offline, temporary dataset only)."""
import io

import pytest
from PIL import Image

from backend.app.services.breed_review import append_review, sync_manifest
from backend.app.services.breeder_collection import (
    collection_dashboard,
    create_contributor,
    record_contribution,
    register_animal,
    revoke_consent,
)


def _jpeg() -> bytes:
    buffer = io.BytesIO()
    Image.new("RGB", (640, 480), (160, 120, 90)).save(buffer, format="JPEG")
    return buffer.getvalue()


def test_consent_is_required_and_revocation_blocks_new_uploads(tmp_path):
    contributor = create_contributor(
        tmp_path,
        display_name="Example Breeder",
        contact_reference="breeder@example.test",
        consent_reference="consent-2026-001",
        consent_scope=["collection", "machine_learning"],
        cattery_id="cattery-a",
        recorded_by="Howwid",
    )
    animal = register_animal(
        tmp_path,
        breed_id="manx",
        cattery_id="cattery-a",
        identification_evidence="pedigree record supplied by contributor",
        animal_id="animal-misty",
        recorded_by="Howwid",
    )
    contribution = record_contribution(
        tmp_path,
        data=_jpeg(),
        original_filename="misty-front.jpg",
        photographer="Example Breeder",
        contributor_id=contributor["contributor_id"],
        animal_id=animal["animal_id"],
        cattery_id="cattery-a",
        collection_date="2026-12-03",
        consent_reference="consent-2026-001",
        recorded_by="Howwid",
    )
    assert contribution["original_sha256"] == contribution["sha256"]
    assert contribution["individual_id"] == "animal-misty"
    assert contribution["source"] == "breeder-consented"

    append_review(
        tmp_path / "reviews.jsonl",
        contribution["sha256"],
        "manx",
        "Howwid",
        "approved",
        asset_type="animal_photograph",
    )
    sync_manifest(tmp_path)
    dashboard = collection_dashboard(tmp_path, {"manx": 30, "siamese": 30})
    assert dashboard["per_breed"]["manx"]["eligible_images"] == 1
    assert dashboard["per_breed"]["manx"]["unique_individuals"] == 1
    assert dashboard["per_breed"]["manx"]["unique_catteries"] == 1

    revoked = revoke_consent(tmp_path, contributor["contributor_id"], "withdrawn", "Howwid")
    assert revoked["consent_status"] == "revoked"
    with pytest.raises(ValueError, match="consent"):
        record_contribution(
            tmp_path,
            data=_jpeg(),
            original_filename="misty-side.jpg",
            photographer="Example Breeder",
            contributor_id=contributor["contributor_id"],
            animal_id=animal["animal_id"],
            cattery_id="cattery-a",
            collection_date="2026-12-03",
            consent_reference="consent-2026-001",
            recorded_by="Howwid",
        )
    revoked_dashboard = collection_dashboard(tmp_path, {"manx": 30, "siamese": 30})
    assert revoked_dashboard["per_breed"]["manx"]["eligible_images"] == 0


def test_same_animal_id_is_reused_not_duplicated(tmp_path):
    register_animal(
        tmp_path,
        breed_id="siamese",
        cattery_id="cattery-a",
        identification_evidence="contributor identity statement",
        animal_id="animal-sia-1",
        recorded_by="Howwid",
    )
    with pytest.raises(ValueError, match="already exists"):
        register_animal(
            tmp_path,
            breed_id="siamese",
            cattery_id="cattery-a",
            identification_evidence="another photo of same cat",
            animal_id="animal-sia-1",
            recorded_by="Howwid",
        )


def test_nfo_intake_records_coat_age_pose_and_lighting(tmp_path):
    contributor = create_contributor(
        tmp_path,
        display_name="Example Cattery",
        contact_reference="cattery@example.test",
        consent_reference="consent-2026-002",
        consent_scope=["machine_learning"],
        cattery_id="cattery-nfo",
        recorded_by="Howwid",
    )
    animal = register_animal(
        tmp_path,
        breed_id="norwegian-forest-cat",
        cattery_id="cattery-nfo",
        identification_evidence="pedigree record supplied by contributor",
        animal_id="animal-nfo-1",
        recorded_by="Howwid",
        coat_pattern="mink",
        coat_color="blue",
        age_class="adult",
    )
    contribution = record_contribution(
        tmp_path,
        data=_jpeg(),
        original_filename="nfo-profile.jpg",
        photographer="Example Cattery",
        contributor_id=contributor["contributor_id"],
        animal_id=animal["animal_id"],
        cattery_id="cattery-nfo",
        collection_date="2026-12-07",
        consent_reference="consent-2026-002",
        recorded_by="Howwid",
        pose="profile",
        lighting="outdoor daylight",
    )
    assert contribution["breed_id"] == "norwegian-forest-cat"
    assert contribution["coat_pattern"] == "mink"
    assert contribution["coat_color"] == "blue"
    assert contribution["age_class"] == "adult"
    assert contribution["pose"] == "profile"
    assert contribution["lighting"] == "outdoor daylight"


def test_tonkinese_is_supported_by_breeder_intake(tmp_path):
    animal = register_animal(
        tmp_path,
        breed_id="tonkinese",
        cattery_id="cattery-tonk",
        identification_evidence="pedigree record supplied by contributor",
        animal_id="animal-tonk-1",
        recorded_by="Howwid",
    )
    assert animal["breed_id"] == "tonkinese"
