"""Offline tests for Dataset v3 protection, diversity and calibration helpers."""
import pytest

from backend.app.services.breed_v3 import (
    assert_rows_not_test,
    calibration_diagnostics,
    confidence_table,
    dataset_v3_report,
    expected_calibration_error,
    independent_test_coverage,
    is_test_protected,
    source_shift,
    specimen_diversity,
    split_overlaps,
)


def _row(i, breed="manx", author=None, **extra):
    return {
        "id": f"{i:064x}",
        "breed_id": breed,
        "author": author or f"Author {i}",
        "title": f"File:{breed} {i}.jpg",
        "sha256": f"{i:064x}",
        "phash": f"{i:016x}",
        **extra,
    }


def test_lockbox_rows_are_protected_from_training():
    for row in (
        {"id": "a", "partition": "test"},
        {"id": "b", "split": "test_lockbox"},
        {"id": "c", "lockbox_protocol": "breed-v2-test-lockbox-2026-12-07"},
    ):
        assert is_test_protected(row)
    assert not is_test_protected({"id": "d", "partition": "train"})
    with pytest.raises(ValueError, match="independent-test"):
        assert_rows_not_test([_row(1), {**_row(2), "partition": "test"}])


def test_split_overlaps_detects_author_variant_and_near_duplicate():
    train = [_row(1, author="Dr Stephen Dann", phash="0000000000000000")]
    test = [_row(2, author="Stephen Dann", phash="0000000000000003")]
    report = split_overlaps(train, test)
    assert report["clean"] is False
    assert report["overlaps"]["author"] == ["stephen"]
    assert report["overlaps"]["near_duplicate"][0]["distance"] == 2


def test_independent_test_coverage_flags_breeds_below_group_floor():
    train = [_row(i, breed="manx") for i in range(1, 4)]
    test = [
        _row(10, breed="manx", author="Alice Manx"),
        _row(11, breed="manx", author="Bob Manx"),
        *[_row(20 + i, breed="tonkinese", author=f"{name} Tonk") for i, name in
          enumerate(("Carol", "Dave", "Erin", "Frank", "Grace"))],
    ]
    coverage = independent_test_coverage(
        train, test, breeds=("manx", "tonkinese"), min_groups=5, target_groups=10)
    assert coverage["per_breed"]["manx"]["sufficient"] is False
    assert coverage["per_breed"]["manx"]["remaining_to_minimum"] == 3
    assert coverage["per_breed"]["tonkinese"]["sufficient"] is True
    assert coverage["per_breed"]["tonkinese"]["status"] == "provisional"
    assert coverage["breeds_below_minimum"] == ["manx"]


def test_confidence_table_and_ece_expose_overconfidence():
    records = [
        {"breed_id": "manx", "scores": {"manx": 0.95, "siamese": 0.05}},
        {"breed_id": "manx", "scores": {"manx": 0.90, "siamese": 0.10}},
        {"breed_id": "siamese", "scores": {"manx": 0.85, "siamese": 0.15}},
    ]
    table = confidence_table(records)
    high = [row for row in table if row["low"] >= 0.8][0]
    assert high["n"] == 3 and high["correct"] == 2
    assert high["accuracy"] < high["mean_confidence"]
    assert expected_calibration_error(records) > 0


def test_source_shift_detects_disjoint_source_mix():
    validation = [_row(i, source="wikimedia-commons") for i in range(1, 4)]
    test = [_row(i, source="openverse", provider="flickr") for i in range(4, 7)]
    report = source_shift(validation, test)
    assert report["source_js_divergence"] == 1.0
    assert report["test"]["sources"] == {"flickr": 3}


def test_calibration_diagnostics_never_marks_test_as_selected():
    labels = ["manx", "tonkinese"]
    validation = [
        {"breed_id": "manx", "scores": {"manx": 0.8, "tonkinese": 0.2}},
        {"breed_id": "tonkinese", "scores": {"manx": 0.6, "tonkinese": 0.4}},
    ]
    test = [{"breed_id": "manx", "scores": {"manx": 0.55, "tonkinese": 0.45}}]
    report = calibration_diagnostics(validation, test, labels)
    assert report["test_used_for_selection"] is False
    assert report["validation"]["n"] == 2 and report["test"]["n"] == 1
    assert report["test"]["per_breed"]["tonkinese"]["n"] == 0
    assert report["confidence_ks"] >= 0


def test_specimen_diversity_counts_individuals_not_images():
    rows = [
        _row(1, individual_id="cat-a", cattery_id="cattery-a",
             breeder_reference="breeder-a", photographer="Alice",
             coat_pattern="mink", age_class="adult"),
        _row(2, individual_id="cat-a", cattery_id="cattery-a",
             breeder_reference="breeder-a", photographer="Bob",
             coat_pattern="mink", age_class="adult"),
        _row(3, individual_id="cat-b", cattery_id="cattery-b",
             breeder_reference="breeder-b", photographer="Alice",
             coat_pattern="solid", age_class="kitten"),
    ]
    report = specimen_diversity(rows)
    assert report["unique_individuals"] == 2
    assert report["images_per_individual"] == {"cat-a": 2, "cat-b": 1}
    assert report["images_per_individual_max"] == 2
    assert report["unique_breeders"] == 2
    assert report["unique_photographers"] == 2
    assert report["coat_patterns"] == {"mink": 2, "solid": 1}
    assert report["age_classes"] == {"adult": 2, "kitten": 1}


def test_dataset_report_carries_targets_and_coverage():
    train = [_row(i, breed="manx") for i in range(1, 3)]
    test = [_row(10, breed="manx", author="New Manx Author")]
    report = dataset_v3_report(train, [], test, breeds=("manx",), breeder_target=30)
    row = report["per_breed"]["manx"]
    assert row["test_coverage"]["sufficient"] is False
    assert row["test_coverage"]["remaining_to_target"] == 9
    assert row["breeder_images"] == 0
    assert row["breeder_remaining"] == 30
    assert report["test_used_for_selection"] is False
