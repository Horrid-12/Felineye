"""Specimen identity: evidence rules, grouping, leakage, coverage (offline)."""
import hashlib
import json

import pytest

from backend.app.services.breed_dataset import load_manifest
from backend.app.services.breed_review import append_review, sync_manifest
from backend.app.services.breed_training_audit import build_image_groups, grouped_folds
from backend.app.services.collection_gap import collection_gap
from backend.app.services.specimen_identity import (
    apply_assignments,
    author_holdout_feasibility,
    plan_assignments,
    specimen_coverage,
    unknown_identity_rows,
)


def _row(i, breed="siamese", author="Nickolas Titkov", title="File:cat.jpg",
         individual_id=None, cattery_id=None, eligible=True,
         asset_type="animal_photograph"):
    digest = hashlib.sha256(f"{breed}-{i}".encode()).hexdigest()
    return {"id": digest, "breed_id": breed, "split": "candidates",
            "file": f"images/candidates/{breed}/{digest}.jpg", "sha256": digest,
            "phash": digest[:16], "source": "wikimedia-commons", "title": title,
            "description_url": "https://commons.wikimedia.org/wiki/File:x",
            "author": author, "license": "CC BY-SA 4.0", "license_url": "",
            "attribution_required": True, "width": 600, "height": 600, "bytes": 1000,
            "label_confidence": "verified", "reviewers": [], "audit_reason": None,
            "asset_type": asset_type, "training_eligible": eligible,
            "individual_id": individual_id, "cattery_id": cattery_id}


def _write(root, rows, approve=True):
    root.mkdir(parents=True, exist_ok=True)
    (root / "manifest.jsonl").write_text(
        "".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
    if approve:
        reviews = root / "reviews.jsonl"
        for r in rows:
            append_review(reviews, r["id"], r["breed_id"], "reviewer-a",
                          "approved", "",
                          r.get("asset_type") if r.get("asset_type") != "unknown" else None)
        sync_manifest(root)


def test_plan_assigns_named_series_but_not_singletons_or_author_only(tmp_path):
    rows = [
        _row(1, title="File:SIA Alexy an Angel Sighs of Americano (111).jpg"),
        _row(2, title="File:SIA Alexy an Angel Sighs of Americano (222).jpg"),
        # Same author, unrelated generic titles: no identity evidence.
        _row(3, title="File:Siamese (cat).jpg"),
        # Named but single photo by another author: stays unknown by rule.
        _row(4, breed="manx", author="Elsewhere", title="File:Beatrice the Manx.jpg"),
    ]
    plan = plan_assignments(rows)
    planned = {p["image_id"]: p for p in plan["planned"]}
    assert planned[rows[0]["id"]]["individual_id"] == "siamese-alexy-an-angel-sighs-of-americano"
    assert planned[rows[1]["id"]]["individual_id"] == "siamese-alexy-an-angel-sighs-of-americano"
    assert rows[2]["id"] not in planned
    assert rows[3]["id"] not in planned
    assert plan["conflicts"] == []


def test_cattery_only_rule_sets_cattery_without_individual():
    rows = [_row(1, breed="tonkinese", author="Edenvane",
                  title="File:Chatons tonkinois blue mink (chatterie de l'Esprit d'Edenvane).JPG")]
    plan = plan_assignments(rows)
    item = plan["planned"][0]
    assert item["individual_id"] is None
    assert item["cattery_id"] == "edenvane"


def test_apply_is_auditable_and_idempotent(tmp_path):
    root = tmp_path / "breed-v1"
    rows = [
        _row(1, title="File:SIA Alexy an Angel Sighs of Americano (111).jpg"),
        _row(2, title="File:SIA Alexy an Angel Sighs of Americano (222).jpg"),
        _row(3, title="File:Unrelated generic cat.jpg"),
    ]
    _write(root, rows)

    dry = apply_assignments(root, "opencode", apply=False)
    assert dry["changed"] == 2 and dry["applied"] is False
    assert not (root / "specimen_assignments.jsonl").exists()
    assert all(r["individual_id"] is None for r in load_manifest(root / "manifest.jsonl"))

    applied = apply_assignments(root, "opencode", apply=True)
    assert applied["applied"] is True and applied["changed"] == 2
    synced = {r["id"]: r for r in load_manifest(root / "manifest.jsonl")}
    assert synced[rows[0]["id"]]["individual_id"] == "siamese-alexy-an-angel-sighs-of-americano"
    assert synced[rows[2]["id"]]["individual_id"] is None
    assert synced[rows[0]["id"]]["group_notes"]  # evidence recorded on the row
    log = [json.loads(l) for l in
           (root / "specimen_assignments.jsonl").read_text().splitlines() if l.strip()]
    assert len(log) == 2 and all(r["reviewer"] == "opencode" for r in log)
    assert all(r["evidence"] for r in log)

    again = apply_assignments(root, "opencode", apply=True)
    assert again["changed"] == 0
    log_after = (root / "specimen_assignments.jsonl").read_text().splitlines()
    assert len([l for l in log_after if l.strip()]) == 2


def test_coverage_and_unknown_reporting(tmp_path):
    root = tmp_path / "breed-v1"
    rows = [
        _row(1, title="File:SIA Alexy an Angel Sighs of Americano (111).jpg"),
        _row(2, title="File:SIA Alexy an Angel Sighs of Americano (222).jpg"),
        _row(3, title="File:Generic.jpg"),
        _row(4, breed="manx", author="Nobody", title="File:Manx.jpg",
             eligible=False, asset_type="unknown"),
    ]
    _write(root, rows)
    apply_assignments(root, "opencode", apply=True)
    synced = load_manifest(root / "manifest.jsonl")

    coverage = specimen_coverage(synced)
    siamese = coverage["per_breed"]["siamese"]
    assert siamese["eligible_images"] == 3
    assert siamese["identified_images"] == 2
    assert siamese["unknown_identity_images"] == 1
    assert siamese["unique_individuals"] == 1
    assert siamese["images_per_individual_max"] == 2
    assert siamese["identified_fraction"] == pytest.approx(2 / 3, abs=1e-4)
    # Non-eligible rows never inflate specimen counts.
    assert coverage["total_eligible"] == 3

    unknown = unknown_identity_rows(synced)
    assert [u["id"] for u in unknown] == [rows[2]["id"]]

    gaps = collection_gap(root, breeds=["siamese"])["per_breed"]["siamese"]
    assert gaps["eligible_specimens"] == 1
    assert gaps["identified_images"] == 2
    assert gaps["unknown_identity_images"] == 1


def test_same_individual_never_splits_across_folds():
    rows = [
        _row(1, individual_id="siamese-alexy"),
        _row(2, individual_id="siamese-alexy"),
        _row(3, individual_id="siamese-other"),
        _row(4, individual_id="siamese-other"),
        _row(5),
        _row(6),
    ]
    groups = build_image_groups(rows)
    group_of = {i: g["group_id"] for g in groups for i in g["ids"]}
    assert group_of[rows[0]["id"]] == group_of[rows[1]["id"]]
    assert group_of[rows[2]["id"]] == group_of[rows[3]["id"]]

    folds = grouped_folds(groups, n_splits=3, seed=7)
    fold_of = {}
    for index, fold in enumerate(folds):
        for group in fold:
            for image_id in group["ids"]:
                fold_of[image_id] = index
    assert fold_of[rows[0]["id"]] == fold_of[rows[1]["id"]]
    assert fold_of[rows[2]["id"]] == fold_of[rows[3]["id"]]


def test_author_holdout_reports_infeasible_below_minimum_groups():
    rows = [_row(i, author=f"authorsi{i}") for i in range(1, 4)]
    rows += [_row(i + 10, breed="manx", author=f"authormanx{i}") for i in range(1, 13)]
    result = author_holdout_feasibility(rows)
    assert result["feasible"] is False
    assert result["per_breed"]["siamese"]["feasible"] is False
    assert result["per_breed"]["siamese"]["additional_author_groups_needed"] > 0
    assert result["per_breed"]["manx"]["feasible"] is True
    assert result["per_breed"]["manx"]["additional_author_groups_needed"] == 0
