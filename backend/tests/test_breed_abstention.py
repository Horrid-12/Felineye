"""Offline tests for breed abstention calibration (validation-only selection)."""
from backend.app.services.breed_abstention import (
    apply_thresholds,
    calibrate_abstention,
    evaluate_with_calibration,
    threshold_metrics,
)


def _record(image_id, truth, scores):
    return {"id": image_id, "breed_id": truth, "scores": scores}


def test_global_selection_reaches_precision_target_on_validation():
    labels = ["manx", "siamese"]
    records = [
        _record("a", "manx", {"manx": 0.95, "siamese": 0.05}),
        _record("b", "manx", {"manx": 0.60, "siamese": 0.40}),
        _record("c", "siamese", {"siamese": 0.90, "manx": 0.10}),
        _record("d", "siamese", {"manx": 0.55, "siamese": 0.45}),
        _record("e", "manx", {"siamese": 0.70, "manx": 0.30}),
    ]
    calibration = calibrate_abstention(records, labels, min_precision=1.0)
    assert calibration["global"]["precision_target_met"] is True
    assert calibration["global"]["metrics"]["asserted_precision"] == 1.0
    rows = threshold_metrics(
        records, labels,
        confidence=calibration["global"]["confidence"],
        margin=calibration["global"]["margin"],
    )
    assert rows["asserted_precision"] == 1.0


def test_per_breed_thresholds_fall_back_without_support():
    labels = ["manx", "siamese"]
    records = [
        _record("a", "manx", {"manx": 0.95, "siamese": 0.05}),
        _record("b", "siamese", {"siamese": 0.90, "manx": 0.10}),
    ]
    calibration = calibrate_abstention(
        records, labels, min_precision=1.0, min_asserted_per_breed=3)
    # One candidate per breed cannot meet min_asserted_per_breed=3.
    assert calibration["per_breed"]["manx"]["source"] == "global_fallback"
    assert calibration["per_breed"]["siamese"]["source"] == "global_fallback"


def test_generic_top_class_is_vetoed_for_shipped_scores():
    record = {
        "id": "x", "breed_id": "siamese",
        "scores": [
            {"label": "domestic cat", "breed_id": None, "kind": "generic", "score": 0.9},
            {"label": "Siamese", "breed_id": "siamese", "kind": "breed", "score": 0.85},
            {"label": "Tonkinese", "breed_id": "tonkinese", "kind": "breed", "score": 0.10},
        ],
    }
    assert apply_thresholds(
        record, confidence=0.5, margin=0.1, veto_non_breed_top=True) is None
    assert apply_thresholds(
        record, confidence=0.5, margin=0.1, veto_non_breed_top=False) == "siamese"


def test_evaluate_applies_validation_choices_unchanged():
    labels = ["manx", "siamese"]
    validation = [
        _record("a", "manx", {"manx": 0.95, "siamese": 0.05}),
        _record("b", "siamese", {"siamese": 0.90, "manx": 0.10}),
    ]
    calibration = calibrate_abstention(validation, labels, min_precision=1.0)
    test = [_record("t", "manx", {"manx": 0.99, "siamese": 0.01})]
    metrics = evaluate_with_calibration(test, labels, calibration)
    assert metrics["coverage"] == 1.0
    assert metrics["asserted_correct"] == 1
