"""Tests for the breed training-readiness audit helpers."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from PIL import Image

from backend.app.services.breed_training_audit import (
    build_audit,
    build_image_groups,
    classification_metrics,
    freeze_dataset,
    grouped_folds,
    image_probe,
    normalize_title,
    phash_distance,
    score_histogram,
    split_feasibility,
    verify_freeze,
)


def _record(image_id: str, breed: str, *, phash: str = "0000000000000000", author: str = "A", title: str | None = None) -> dict:
    return {
        "id": image_id,
        "breed_id": breed,
        "sha256": image_id,
        "phash": phash,
        "file": f"images/candidates/{breed}/{image_id}.jpg",
        "title": title or f"File:{image_id}.jpg",
        "author": author,
        "source": "wikimedia-commons",
        "description_url": f"https://example.test/{image_id}",
        "license": "CC BY-SA 4.0",
        "license_url": "",
        "attribution_required": True,
        "width": 640,
        "height": 480,
        "bytes": 100,
        "label_confidence": "verified",
        "reviewers": ["reviewer"],
        "review_status": "verified",
        "asset_type": "animal_photograph",
        "training_eligible": True,
        "quality_flags": [],
    }


def test_phash_distance_and_title_normalisation():
    assert phash_distance("0000000000000000", "0000000000000000") == 0
    assert phash_distance("0000000000000000", "000000000000000f") == 4
    assert phash_distance("", "0000000000000000") == 64
    assert normalize_title("File:Gatto Siberiano cuccioli (cropped).JPG") == "gatto siberiano cuccioli"


def test_groups_exact_near_duplicate_and_author():
    rows = [
        _record("a", "manx", phash="0000000000000000", author="Alice"),
        _record("b", "manx", phash="0000000000003ff0", author="Alice"),  # near dup, same author
        _record("c", "manx", phash="ffffffffffffffff", author="Bob"),
        _record("d", "manx", phash="aaaaaaaaaaaaaaaa", author="Bob"),
    ]
    groups = build_image_groups(rows)
    sizes = sorted(group["size"] for group in groups)
    assert sizes == [1, 1, 2]
    assert any("near_duplicate" in group["relations"] for group in groups if group["size"] == 2)

    author_groups = build_image_groups(rows, group_by_author=True)
    assert sorted(group["size"] for group in author_groups) == [2, 2]


def test_groups_explicit_individual_and_cattery_ids():
    rows = [
        _record("a", "manx", phash="0000000000000000", author="Alice"),
        _record("b", "manx", phash="ffffffffffffffff", author="Bob"),
        _record("c", "siamese", phash="aaaaaaaaaaaaaaaa", author="Carol"),
        _record("d", "siamese", phash="5555555555555555", author="Dave"),
    ]
    rows[0]["individual_id"] = "cattery-x/misty"
    rows[1]["individual_id"] = "cattery-x/misty"
    rows[2]["cattery_id"] = "cattery-y"
    rows[3]["cattery_id"] = "cattery-y"

    groups = build_image_groups(rows)
    assert sorted(group["size"] for group in groups) == [2, 2]
    assert any("same_individual" in group["relations"] for group in groups)
    assert any("same_cattery" in group["relations"] for group in groups)


def test_split_feasibility_rejects_tiny_classes():
    import hashlib

    def phash(seed: str) -> str:
        return hashlib.md5(seed.encode()).hexdigest()[:16]

    rows = [
        _record(f"big-{i}", "siberian", phash=phash(f"big-{i}")) for i in range(12)
    ] + [
        _record(f"tiny-{i}", "siamese", phash=phash(f"tiny-{i}")) for i in range(4)
    ]
    groups = build_image_groups(rows)
    result = split_feasibility(rows, groups)
    assert result["feasible"] is False
    assert "siamese" in result["bottleneck_breeds"]
    assert result["per_breed"]["siberian"]["feasible"] is True
    assert result["alternative"]["additional_images_needed"]["siamese"] == 5


def test_classification_metrics_counts_abstention_as_error():
    result = classification_metrics(
        ["manx", "manx", "siamese", "siamese"],
        ["manx", None, "manx", None],
        ["manx", "siamese"],
    )
    assert result["accuracy"] == 0.25
    assert result["abstentions"] == 2
    assert result["per_label"]["manx"]["recall"] == 0.5
    assert result["confusion"]["siamese"]["__abstain__"] == 1

    with_other = classification_metrics(
        ["manx", "siamese"],
        ["bombay", "siamese"],
        ["manx", "siamese"],
    )
    assert with_other["confusion"]["manx"]["__other__"] == 1
    assert with_other["per_label"]["manx"]["predicted"] == 0


def test_score_histogram_buckets_are_fixed_width():
    histogram = score_histogram([0.0, 0.19, 0.99, 1.0], bins=10)
    assert histogram["bins"][0] == 1
    assert histogram["bins"][1] == 1
    assert histogram["bins"][9] == 2
    assert histogram["min"] == 0.0
    assert histogram["max"] == 1.0


def test_grouped_folds_are_disjoint_and_cover_every_group():
    import hashlib

    rows = [
        _record(f"{breed}-{i}", breed, phash=hashlib.md5(f"{breed}-{i}".encode()).hexdigest()[:16])
        for breed, count in (("manx", 7), ("siamese", 3), ("siberian", 9))
        for i in range(count)
    ]
    groups = build_image_groups(rows)
    folds = grouped_folds(groups, n_splits=5, seed=7)
    seen = [group["group_id"] for fold in folds for group in fold]
    assert len(seen) == len(groups)
    assert len(set(seen)) == len(groups)
    assert all(fold for fold in folds)


def test_build_audit_reports_without_mutating_records():
    rows = [
        _record("a", "manx", phash="0000000000000000"),
        _record("b", "siamese", phash="ffffffffffffffff"),
    ]
    probes = {
        row["id"]: {"width": 640, "height": 480, "bytes": 100, "greyscale_by_pixels": False, "aspect_ratio": 1.33}
        for row in rows
    }
    before = json.dumps(rows, sort_keys=True)
    audit = build_audit(rows, probes, groups=build_image_groups(rows))
    assert json.dumps(rows, sort_keys=True) == before
    assert audit["total_records"] == 2
    assert audit["class_imbalance"]["imbalance_ratio"] == 1.0
    assert audit["resolution"]["buckets"] == {"400_799": 2}
    assert audit["labels"]["single_reviewer_records"] == 2


def _make_source(tmp_path: Path) -> Path:
    source = tmp_path / "source"
    (source / "images" / "candidates" / "manx").mkdir(parents=True)
    image_path = source / "images" / "candidates" / "manx" / "img.jpg"
    Image.new("RGB", (32, 24), "orange").save(image_path, format="JPEG")
    import hashlib

    digest = hashlib.sha256(image_path.read_bytes()).hexdigest()
    row = {
        "id": digest,
        "breed_id": "manx",
        "file": "images/candidates/manx/img.jpg",
        "sha256": digest,
        "phash": "0000000000000000",
        "breed": "manx",
        "title": "File:img.jpg",
        "author": "A",
        "source": "wikimedia-commons",
        "description_url": "https://example.test",
        "license": "CC0",
        "license_url": "",
        "attribution_required": True,
        "width": 32,
        "height": 24,
        "bytes": image_path.stat().st_size,
        "label_confidence": "verified",
        "reviewers": ["reviewer"],
        "review_status": "verified",
        "asset_type": "animal_photograph",
        "training_eligible": True,
        "quality_flags": [],
    }
    (source / "manifest.jsonl").write_text(json.dumps(row) + "\n", encoding="utf-8")
    (source / "reviews.jsonl").write_text(
        json.dumps({"image_id": digest, "breed_id": "manx", "reviewer": "reviewer", "decision": "approved"}) + "\n",
        encoding="utf-8",
    )
    (source / "asset_types.jsonl").write_text(
        json.dumps({"image_id": digest, "breed_id": "manx", "asset_type": "animal_photograph"}) + "\n",
        encoding="utf-8",
    )
    return source


def test_freeze_copies_verifies_and_refuses_overwrite(tmp_path):
    source = _make_source(tmp_path)
    destination = tmp_path / "frozen"
    rows = [json.loads(line) for line in (source / "manifest.jsonl").read_text(encoding="utf-8").splitlines()]
    reviews = [json.loads(line) for line in (source / "reviews.jsonl").read_text(encoding="utf-8").splitlines()]
    assets = [json.loads(line) for line in (source / "asset_types.jsonl").read_text(encoding="utf-8").splitlines()]

    report = freeze_dataset(
        source,
        destination,
        version="test-freeze",
        eligible_rows=rows,
        reviews=reviews,
        asset_types=assets,
    )
    assert report["record_count"] == 1
    assert (destination / "checksums.sha256").exists()
    assert verify_freeze(destination)["ok"] is True

    with pytest.raises(FileExistsError):
        freeze_dataset(
            source,
            destination,
            version="test-freeze",
            eligible_rows=rows,
            reviews=reviews,
            asset_types=assets,
        )

    frozen_image = next((destination / "images").rglob("*.jpg"))
    frozen_image.write_bytes(b"tampered")
    verification = verify_freeze(destination)
    assert verification["ok"] is False
    assert verification["mismatches"]


def test_image_probe_marks_greyscale(tmp_path):
    path = tmp_path / "grey.png"
    Image.new("RGB", (20, 10), (100, 100, 100)).save(path)
    probe = image_probe(path)
    assert probe["greyscale_by_pixels"] is True
    assert probe["width"] == 20
    assert probe["height"] == 10
