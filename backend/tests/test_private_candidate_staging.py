"""Tests for separate staging and four-stage candidate tracking."""
from __future__ import annotations

import json

from backend.scripts.stage_private_candidates import _write_tracking


def test_tracking_keeps_stages_separate(tmp_path):
    rows = [
        {
            "id": "manx-1",
            "breed_id": "manx",
            "source": "wikimedia-commons",
            "author": "New Author",
            "title": "File:Manx example.jpg",
            "license": "CC BY-SA 4.0",
            "description_url": "https://commons.wikimedia.org/wiki/File:Manx_example.jpg",
            "file": "images/candidates/manx/manx-1.jpg",
            "collected_at": "2026-12-24T10:00:00Z",
            "retrieval": "category",
            "sha256": "a" * 64,
            "review_status": "pending",
            "training_eligible": False,
            "individual_id": None,
            "cattery_id": None,
            "source_description": "Black tabby Norwegian Forest Cat indoors",
            "categories": ["Black tabby Norwegian Forest Cats"],
            "category_hint": "Norwegian Forest cats",
            "retrieval": "search:Norwegian Forest cat",
            "diversity_tags": {"coat_pattern": ["tabby"], "age": ["kitten"]},
            "label_confidence": "unverified",
        },
        {
            "id": "manx-2",
            "breed_id": "manx",
            "source": "wikimedia-commons",
            "author": "New Author",
            "title": "File:Manx example 2.jpg",
            "license": "CC BY-SA 4.0",
            "description_url": "https://commons.wikimedia.org/wiki/File:Manx_example_2.jpg",
            "file": "images/candidates/manx/manx-2.jpg",
            "collected_at": "2026-12-24T10:01:00Z",
            "retrieval": "category",
            "sha256": "b" * 64,
            "review_status": "verified",
            "training_eligible": False,
            "individual_id": None,
            "cattery_id": None,
        },
    ]
    (tmp_path / "manifest.jsonl").write_text(
        "".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8"
    )

    _write_tracking(tmp_path)

    tracked = [
        json.loads(line)
        for line in (tmp_path / "tracking.jsonl").read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    first = next(item for item in tracked if item["candidate_id"] == "manx-1")
    assert first["stages"]["collection"]["status"] == "collected"
    assert first["stages"]["human_verification"]["status"] == "pending"
    assert first["breed_evidence"]["categories"] == ["Black tabby Norwegian Forest Cats"]
    assert first["breed_evidence"]["description"] == "Black tabby Norwegian Forest Cat indoors"
    assert first["specimen"]["individual_id"] is None
    assert first["stages"]["specimen_identification"]["status"] == "unidentified"
    assert first["stages"]["training_eligibility"]["status"] == "ineligible"

    second = next(item for item in tracked if item["candidate_id"] == "manx-2")
    assert second["stages"]["human_verification"]["status"] == "verified"
    assert second["stages"]["specimen_identification"]["status"] == "unidentified"
    assert second["stages"]["training_eligibility"]["status"] == "ineligible"
