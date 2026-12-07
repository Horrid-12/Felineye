"""Breeder-consented intake tests (offline, temporary dataset only)."""
import io
import random

import pytest
from PIL import Image, ImageDraw

from backend.app.services.breed_review import append_review, sync_manifest
from backend.app.services.breed_dataset import append_manifest, load_manifest
from backend.app.services.breeder_collection import (
    collection_dashboard,
    create_contributor,
    record_contribution,
    register_animal,
    revoke_consent,
)


def _jpeg(seed: int = 0, quality: int = 90) -> bytes:
    rnd = random.Random(seed)
    image = Image.new("RGB", (640, 480), (160, 120, 90))
    draw = ImageDraw.Draw(image)
    for _ in range(30):
        x, y = rnd.randrange(640), rnd.randrange(480)
        draw.rectangle(
            [x, y, x + rnd.randrange(20, 180), y + rnd.randrange(20, 180)],
            fill=(rnd.randrange(256), rnd.randrange(256), rnd.randrange(256)),
        )
    buffer = io.BytesIO()
    image.save(buffer, format="JPEG", quality=quality)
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


def test_dashboard_reports_breeder_photographer_and_attribute_diversity(tmp_path):
    contributor = create_contributor(
        tmp_path,
        display_name="Example Cattery",
        breeder_reference="breeder-a",
        contact_reference="cattery@example.test",
        consent_reference="consent-2026-003",
        consent_scope=["machine_learning"],
        cattery_id="cattery-a",
        recorded_by="Howwid",
    )
    first = register_animal(
        tmp_path, breed_id="tonkinese", cattery_id="cattery-a",
        identification_evidence="pedigree", animal_id="animal-1",
        recorded_by="Howwid", coat_pattern="mink", age_class="adult",
    )
    second = register_animal(
        tmp_path, breed_id="tonkinese", cattery_id="cattery-a",
        identification_evidence="pedigree", animal_id="animal-2",
        recorded_by="Howwid", coat_pattern="solid", age_class="kitten",
    )
    for seed, animal, photographer in ((1, first, "Alice"), (2, second, "Bob")):
        record_contribution(
            tmp_path, data=_jpeg(seed), original_filename=f"cat-{seed}.jpg",
            photographer=photographer, contributor_id=contributor["contributor_id"],
            animal_id=animal["animal_id"], cattery_id="cattery-a",
            collection_date="2026-12-07", consent_reference="consent-2026-003",
            recorded_by="Howwid",
        )
    dashboard = collection_dashboard(tmp_path, {"tonkinese": 30})
    row = dashboard["per_breed"]["tonkinese"]
    assert row["priority"] == 2
    assert row["unique_individuals"] == 2
    assert row["unique_breeders"] == 1
    assert row["unique_photographers"] == 2
    assert row["coat_patterns"] == {"mink": 1, "solid": 1}
    assert row["age_classes"] == {"adult": 1, "kitten": 1}
    assert row["images_per_individual"] == {"animal-1": 1, "animal-2": 1}


def test_dashboard_reports_training_vs_independent_test_coverage(tmp_path):
    train_root = tmp_path / "train"
    test_root = tmp_path / "test"
    for index in range(2):
        image_id = f"{index + 1:064x}"
        append_manifest(test_root / "manifest.jsonl", {
            "id": image_id, "breed_id": "manx", "asset_type": "animal_photograph",
            "sha256": image_id, "phash": f"{index + 1:016x}",
            "split": "test_lockbox", "partition": "test",
            "lockbox_protocol": "breed-v2-test-lockbox-2026-12-07",
            "author": ("Alice" if index == 0 else "Bob") + " Author",
            "title": f"File:manx {index}.jpg",
            "file": f"images/{image_id}.jpg", "training_eligible": True,
        })
        append_review(
            test_root / "reviews.jsonl", image_id, "manx", "Howwid", "approved",
            asset_type="animal_photograph",
        )
    dashboard = collection_dashboard(train_root, {"manx": 30}, test_root=test_root)
    row = dashboard["per_breed"]["manx"]
    assert row["independent_test_images"] == 2
    assert row["independent_test_groups"] == 2
    assert row["independent_test_sufficient"] is False
    assert row["independent_test_remaining_to_minimum"] == 3
    assert row["independent_test_independent"] is True


def test_ambiguous_breed_identification_blocks_contribution(tmp_path):
    contributor = create_contributor(
        tmp_path, display_name="Example", contact_reference="x@example.test",
        consent_reference="consent-2026-004", consent_scope=["machine_learning"],
        cattery_id="cattery-a", recorded_by="Howwid",
    )
    animal = register_animal(
        tmp_path, breed_id="manx", cattery_id="cattery-a",
        identification_evidence="unclear tail photo", animal_id="animal-ambiguous",
        recorded_by="Howwid", breed_identification_status="ambiguous",
    )
    with pytest.raises(ValueError, match="ambiguous"):
        record_contribution(
            tmp_path, data=_jpeg(3), original_filename="ambiguous.jpg",
            photographer="Example", contributor_id=contributor["contributor_id"],
            animal_id=animal["animal_id"], cattery_id="cattery-a",
            collection_date="2026-12-07", consent_reference="consent-2026-004",
            recorded_by="Howwid",
        )


def test_ambiguous_breed_stays_ineligible_even_after_photo_approval(tmp_path):
    image_id = "a" * 64
    append_manifest(tmp_path / "manifest.jsonl", {
        "id": image_id, "breed_id": "manx", "asset_type": "animal_photograph",
        "breed_identification_status": "ambiguous", "sha256": image_id,
        "split": "candidates", "file": "images/x.jpg", "training_eligible": False,
    })
    append_review(
        tmp_path / "reviews.jsonl", image_id, "manx", "Howwid", "approved",
        asset_type="animal_photograph",
    )
    sync_manifest(tmp_path)
    row = load_manifest(tmp_path / "manifest.jsonl")[0]
    assert row["review_status"] == "verified"
    assert row["training_eligible"] is False
    assert row["exclusion_reason"] == "ambiguous_breed_identification"


def test_series_cap_limits_repeated_photos_of_one_individual(tmp_path, monkeypatch):
    monkeypatch.setenv("BREEDER_MAX_IMAGES_PER_INDIVIDUAL", "1")
    contributor = create_contributor(
        tmp_path, display_name="Example", contact_reference="x@example.test",
        consent_reference="consent-2026-005", consent_scope=["machine_learning"],
        cattery_id="cattery-a", recorded_by="Howwid",
    )
    animal = register_animal(
        tmp_path, breed_id="siamese", cattery_id="cattery-a",
        identification_evidence="pedigree", animal_id="animal-series",
        recorded_by="Howwid",
    )
    record_contribution(
        tmp_path, data=_jpeg(4), original_filename="one.jpg", photographer="Example",
        contributor_id=contributor["contributor_id"], animal_id=animal["animal_id"],
        cattery_id="cattery-a", collection_date="2026-12-07",
        consent_reference="consent-2026-005", recorded_by="Howwid",
    )
    with pytest.raises(ValueError, match="image cap"):
        record_contribution(
            tmp_path, data=_jpeg(5), original_filename="two.jpg", photographer="Example",
            contributor_id=contributor["contributor_id"], animal_id=animal["animal_id"],
            cattery_id="cattery-a", collection_date="2026-12-07",
            consent_reference="consent-2026-005", recorded_by="Howwid",
        )


def test_near_duplicate_upload_is_rejected_even_with_new_hash(tmp_path):
    contributor = create_contributor(
        tmp_path, display_name="Example", contact_reference="x@example.test",
        consent_reference="consent-2026-006", consent_scope=["machine_learning"],
        cattery_id="cattery-a", recorded_by="Howwid",
    )
    animal = register_animal(
        tmp_path, breed_id="norwegian-forest-cat", cattery_id="cattery-a",
        identification_evidence="pedigree", animal_id="animal-dup",
        recorded_by="Howwid",
    )
    record_contribution(
        tmp_path, data=_jpeg(6, quality=90), original_filename="one.jpg",
        photographer="Example", contributor_id=contributor["contributor_id"],
        animal_id=animal["animal_id"], cattery_id="cattery-a",
        collection_date="2026-12-07", consent_reference="consent-2026-006",
        recorded_by="Howwid",
    )
    with pytest.raises(ValueError, match="near-duplicate"):
        record_contribution(
            tmp_path, data=_jpeg(6, quality=70), original_filename="one-again.jpg",
            photographer="Example", contributor_id=contributor["contributor_id"],
            animal_id=animal["animal_id"], cattery_id="cattery-a",
            collection_date="2026-12-07", consent_reference="consent-2026-006",
            recorded_by="Howwid",
        )
