"""Permanent licence exclusions: registry matching and eligibility override."""
from __future__ import annotations

import json
from pathlib import Path

from backend.app.services.breed_review import (
    EXCLUSION_REASON_LICENSE,
    sync_manifest,
    training_eligibility,
)
from backend.app.services.license_exclusions import (
    is_license_excluded,
    license_exclusion_for,
    load_license_exclusions,
)

REPO = Path(__file__).resolve().parents[2]
FROZEN_TEST_ROOT = REPO / "backend/datasets/frozen/breed-v2-test-freeze-2026-12-07"


def test_registry_covers_all_five_audited_rows_and_frozen_shugo():
    entries = load_license_exclusions()["entries"]
    assert len(entries) == 5
    by_external = {e["external_id"][:8]: e for e in entries}
    assert set(by_external) == {
        "aeb9f966", "c42ea40b", "7a930575", "73998b12", "be59680a",
    }
    frozen = [json.loads(line) for line in
              (FROZEN_TEST_ROOT / "manifest.jsonl").read_text(encoding="utf-8").splitlines()
              if line.strip()]
    shugo = [row for row in frozen if row.get("author") == "Andy Atzert"]
    assert len(shugo) == 1
    assert is_license_excluded(shugo[0])


def test_matching_by_sha_external_id_and_id():
    entry = load_license_exclusions()["entries"][0]
    assert is_license_excluded({"sha256": entry["sha256"]})
    assert is_license_excluded({"external_id": entry["external_id"]})
    assert is_license_excluded({"id": entry["sha256"]})
    assert license_exclusion_for({"sha256": "0" * 64}) is None
    assert not is_license_excluded({"title": entry["title"]})


def test_training_eligibility_licence_exclusion_overrides_verified():
    ok, reason = training_eligibility(
        "animal_photograph", "verified", license_excluded=True)
    assert ok is False
    assert reason == EXCLUSION_REASON_LICENSE


def test_sync_manifest_keeps_human_status_but_blocks_excluded_row(tmp_path):
    entry = load_license_exclusions()["entries"][4]
    row = {
        "id": entry["sha256"], "sha256": entry["sha256"],
        "external_id": entry["external_id"], "breed_id": entry["breed_id"],
        "asset_type": "animal_photograph", "consent_active": True,
    }
    (tmp_path / "manifest.jsonl").write_text(json.dumps(row) + "\n", encoding="utf-8")
    review = {
        "image_id": entry["sha256"], "breed_id": entry["breed_id"],
        "reviewer": "Howwid", "decision": "approved", "reason": "",
        "asset_type": None, "timestamp": "2026-12-19T00:00:00Z",
    }
    (tmp_path / "reviews.jsonl").write_text(json.dumps(review) + "\n", encoding="utf-8")

    sync_manifest(tmp_path)
    updated = json.loads((tmp_path / "manifest.jsonl").read_text(encoding="utf-8"))
    assert updated["review_status"] == "verified"
    assert updated["training_eligible"] is False
    assert updated["exclusion_reason"] == EXCLUSION_REASON_LICENSE


def test_freeze_refuses_excluded_row(tmp_path, monkeypatch):
    from backend.scripts import freeze_breed_dataset as freeze_script

    entry = load_license_exclusions()["entries"][0]
    row = {
        "id": entry["sha256"], "sha256": entry["sha256"],
        "external_id": entry["external_id"], "breed_id": entry["breed_id"],
        "asset_type": "animal_photograph", "consent_active": True,
        "review_status": "verified", "training_eligible": True,
    }
    source = tmp_path / "source"
    source.mkdir()
    (source / "manifest.jsonl").write_text(json.dumps(row) + "\n", encoding="utf-8")
    (source / "reviews.jsonl").write_text("", encoding="utf-8")
    captured = {}

    def fake_freeze_dataset(source_root, destination_root, **kwargs):
        captured["eligible"] = kwargs["eligible_rows"]
        return {"version": kwargs["version"], "record_count": 0, "by_breed": {}}

    monkeypatch.setattr(freeze_script, "freeze_dataset", fake_freeze_dataset)
    report = freeze_script.freeze(source, tmp_path / "dest", "test-freeze")
    assert captured["eligible"] == []
    assert report["excluded_count"] == 1
