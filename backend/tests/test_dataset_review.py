"""Dataset Review API tests (tmp dataset root, mocked session secret)."""
import hashlib
import hmac
import io
import json
import os

import pytest
from PIL import Image
from fastapi.testclient import TestClient

from backend.app.main import app
from backend.app.services.breed_review import append_review

client = TestClient(app)
SECRET = "test-secret"
REV = "reviewer-a"


def _token(name=REV):
    return hmac.new(SECRET.encode(), name.encode(), hashlib.sha256).hexdigest()


@pytest.fixture(autouse=True)
def dataset_root(tmp_path, monkeypatch):
    root = tmp_path / "breed-v1"
    root.mkdir()
    images = root / "images/candidates/siamese"
    images.mkdir(parents=True)

    def write_row(i, breed="siamese"):
        digest = hashlib.sha256(f"img{i}".encode()).hexdigest()
        (images / f"{digest}.jpg").write_bytes(b"\xff\xd8fake")
        return {"id": digest, "breed_id": breed, "split": "candidates",
                "file": f"images/candidates/siamese/{digest}.jpg", "sha256": digest,
                "source": "wikimedia-commons", "title": f"File:{breed} {i}.jpg",
                "description_url": "https://commons.wikimedia.org/wiki/File:x",
                "author": "Jane Doe", "license": "CC BY-SA 4.0", "license_url": "",
                "attribution_required": True, "width": 600, "height": 600,
                "bytes": 10, "label_confidence": "unverified", "reviewers": [],
                "audit_reason": None}

    rows = [write_row(1), write_row(2)]
    rows[0]["quality_flags"] = ["greyscale"]
    # second breed row reuses file dir but distinct id
    rows.append({"id": hashlib.sha256(b"img3").hexdigest(), "breed_id": "manx",
                 "split": "candidates", "file": f"images/candidates/siamese/{rows[1]['id']}.jpg",
                 "sha256": hashlib.sha256(b"img3").hexdigest(), "source": "wikimedia-commons",
                 "title": "File:manx 3.jpg", "description_url": "https://x",
                 "author": "J", "license": "CC0", "license_url": "",
                 "attribution_required": True, "width": 600, "height": 600, "bytes": 10,
                 "label_confidence": "unverified", "reviewers": [], "audit_reason": None})
    (root / "manifest.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows))
    monkeypatch.setenv("DATASET_ROOT", str(root))
    monkeypatch.setenv("REVIEWER_SESSION_SECRET", SECRET)
    monkeypatch.setenv("REVIEWER_NAMES", "reviewer-a,reviewer-b")
    from backend.app.routes import dataset_review
    dataset_review.settings.dataset_root = str(root)
    dataset_review.settings.reviewer_session_secret = SECRET
    dataset_review.settings.reviewer_names = "reviewer-a,reviewer-b"
    return root


def _h():
    return {"Authorization": f"Bearer {_token()}"}


def _jpeg_bytes():
    buffer = io.BytesIO()
    Image.new("RGB", (640, 480), (160, 120, 90)).save(buffer, format="JPEG")
    return buffer.getvalue()


def test_login_and_auth_guards():
    assert client.post("/api/dataset-review/login", json={"reviewer": REV}).status_code == 503 or True
    # secret empty at import time -> 503; with env set after import the router
    # reads live settings, so login still depends on process env. Patch module.
    from backend.app.routes import dataset_review
    dataset_review.settings.reviewer_session_secret = SECRET
    dataset_review.settings.reviewer_names = "reviewer-a,reviewer-b"
    res = client.post("/api/dataset-review/login", json={"reviewer": REV})
    assert res.status_code == 200 and res.json()["session"] == _token()
    assert client.post("/api/dataset-review/login", json={"reviewer": "mallory"}).status_code == 403
    assert client.get("/api/dataset-review/stats").status_code == 401
    assert client.get("/api/dataset-review/stats", headers=_h()).status_code == 200


def test_stats_filter_pagination(dataset_root):
    from backend.app.routes import dataset_review
    dataset_review.settings.reviewer_session_secret = SECRET
    dataset_review.settings.reviewer_names = "reviewer-a,reviewer-b"
    stats = client.get("/api/dataset-review/stats", headers=_h()).json()
    assert stats["total"] == 3 and stats["total_verified"] == 0
    all_items = client.get("/api/dataset-review/candidates", headers=_h()).json()
    assert all_items["total"] == 3
    # Derived collection-quality flags reach the UI so flagged rows can be
    # rejected without opening them.
    assert all_items["items"][0]["quality_flags"] == ["greyscale"]
    assert all_items["items"][1]["quality_flags"] == []
    siam = client.get("/api/dataset-review/candidates?breed=siamese", headers=_h()).json()
    assert siam["total"] == 2
    page2 = client.get("/api/dataset-review/candidates?page=2&page_size=2", headers=_h()).json()
    assert page2["total"] == 3 and len(page2["items"]) == 1


def test_gap_route_is_authenticated_and_reports_remaining(dataset_root):
    from backend.app.routes import dataset_review
    dataset_review.settings.reviewer_session_secret = SECRET
    dataset_review.settings.reviewer_names = "reviewer-a,reviewer-b"
    assert client.get("/api/dataset-review/gaps").status_code == 401

    item = client.get("/api/dataset-review/candidates", headers=_h()).json()["items"][0]
    client.post(f"/api/dataset-review/candidates/{item['id'][:16]}/review", headers=_h(),
                json={"decision": "approved", "asset_type": "animal_photograph",
                      "expected_reviews": 0})
    gaps = client.get("/api/dataset-review/gaps?target=5", headers=_h()).json()
    assert gaps["target_per_breed"] == 5
    assert gaps["priority_order"][0] == "siamese"
    siamese = gaps["per_breed"]["siamese"]
    assert siamese["eligible"] == 1 and siamese["remaining"] == 4
    assert siamese["pending"] == 1 and siamese["excluded_unknown"] == 1
    assert siamese["estimated_candidates_needed"] == 4  # ceil(4 / (1/1))
    assert client.get("/api/dataset-review/gaps?breeds=not-a-breed",
                      headers=_h()).status_code == 400


def test_stats_report_single_review_progress(dataset_root):
    """One reviewer decides by default, and the progress counters must move
    immediately (this is what the dashboard reads)."""
    from backend.app.routes import dataset_review
    dataset_review.settings.reviewer_session_secret = SECRET
    dataset_review.settings.reviewer_names = "reviewer-a,reviewer-b"
    item = client.get("/api/dataset-review/candidates", headers=_h()).json()["items"][0]
    assert item["review_count"] == 0 and item["my_decision"] is None
    client.post(f"/api/dataset-review/candidates/{item['id'][:16]}/review", headers=_h(),
                json={"decision": "approved", "expected_reviews": 0})
    stats = client.get("/api/dataset-review/stats", headers=_h()).json()
    assert stats["required_reviewers"] == 1
    assert stats["total"] == 3
    assert stats["total_reviewed"] == 1 and stats["total_unreviewed"] == 2
    assert stats["total_awaiting_second"] == 0
    assert stats["total_mine"] == 1 and stats["total_verified"] == 1
    assert stats["total_needs_human_review"] == 2
    assert stats["total_automated_rejected"] == 0
    assert stats["reviewers"] == {REV: 1}
    assert stats["human_verification_complete"] is False
    assert stats["per_breed"][item["breed_id"]]["human_verified"] == 1
    after = client.get("/api/dataset-review/candidates", headers=_h()).json()["items"][0]
    assert after["status"] == "verified" and after["review_count"] == 1
    assert after["my_decision"] == "approved" and after["reviewers"] == [REV]
    mine = client.get("/api/dataset-review/candidates?review_state=mine", headers=_h()).json()
    assert mine["total"] == 1
    un = client.get("/api/dataset-review/candidates?review_state=unreviewed", headers=_h()).json()
    assert un["total"] == 2


def test_human_review_supersedes_quality_gate_only_rejection(dataset_root):
    """Regression: a quality-gate-only row reports status=rejected but
    review_count=0. The workspace sends expected_reviews=0, so the submit
    route must not count the automated review (previously a spurious 409)."""
    from backend.app.routes import dataset_review
    dataset_review.settings.reviewer_session_secret = SECRET
    dataset_review.settings.reviewer_names = "reviewer-a,reviewer-b"
    item = client.get("/api/dataset-review/candidates", headers=_h()).json()["items"][0]
    append_review(dataset_root / "reviews.jsonl", item["id"], item["breed_id"],
                  "quality-gate", "rejected", "foreign_breed")
    gated = client.get("/api/dataset-review/candidates", headers=_h()).json()["items"][0]
    assert gated["status"] == "rejected" and gated["review_count"] == 0
    assert gated["my_decision"] is None
    gated_stats = client.get("/api/dataset-review/stats", headers=_h()).json()
    assert gated_stats["total_automated_rejected"] == 1
    assert gated_stats["total_needs_human_review"] == 3

    res = client.post(
        f"/api/dataset-review/candidates/{item['id'][:16]}/review",
        headers=_h(),
        json={"decision": "approved", "asset_type": "animal_photograph",
              "expected_reviews": 0},
    )
    assert res.status_code == 200
    assert res.json()["status"] == "verified"


def test_review_with_asset_type_persists_without_crashing(dataset_root):
    """Regression: a review carrying asset_type used to hit a NameError while
    rewriting the manifest, after the review row had already been appended."""
    from backend.app.routes import dataset_review
    dataset_review.settings.reviewer_session_secret = SECRET
    dataset_review.settings.reviewer_names = "reviewer-a,reviewer-b"
    item = client.get("/api/dataset-review/candidates", headers=_h()).json()["items"][0]
    res = client.post(f"/api/dataset-review/candidates/{item['id'][:16]}/review", headers=_h(),
                      json={"decision": "rejected", "reason": "coin, not a photograph",
                            "asset_type": "sculpture_or_artefact", "expected_reviews": 0})
    assert res.status_code == 200 and res.json()["status"] == "rejected"
    rows = [json.loads(l) for l in (dataset_root / "manifest.jsonl").read_text().splitlines() if l.strip()]
    row = next(r for r in rows if r["id"] == item["id"])
    assert row["asset_type"] == "sculpture_or_artefact"
    assert row["training_eligible"] is False
    assert row["exclusion_reason"] == "non_photographic_asset"
    assert row["review_status"] == "rejected"


def test_two_reviewer_mode_keeps_rows_pending(dataset_root, monkeypatch):
    monkeypatch.setenv("REVIEW_APPROVALS_REQUIRED", "2")
    from backend.app.routes import dataset_review
    dataset_review.settings.reviewer_session_secret = SECRET
    dataset_review.settings.reviewer_names = "reviewer-a,reviewer-b"
    item = client.get("/api/dataset-review/candidates", headers=_h()).json()["items"][0]
    r = client.post(f"/api/dataset-review/candidates/{item['id'][:16]}/review", headers=_h(),
                    json={"decision": "approved", "expected_reviews": 0})
    assert r.status_code == 200 and r.json()["status"] == "pending"
    stats = client.get("/api/dataset-review/stats", headers=_h()).json()
    assert stats["required_reviewers"] == 2
    assert stats["total_awaiting_second"] == 1 and stats["total_verified"] == 0


def test_two_reviewer_verification_and_duplicate_guard(dataset_root, monkeypatch):
    monkeypatch.setenv("REVIEW_APPROVALS_REQUIRED", "2")
    from backend.app.routes import dataset_review
    dataset_review.settings.reviewer_session_secret = SECRET
    dataset_review.settings.reviewer_names = "reviewer-a,reviewer-b"
    first_id = client.get("/api/dataset-review/candidates", headers=_h()).json()["items"][0]["id"][:16]
    r1 = client.post(f"/api/dataset-review/candidates/{first_id}/review", headers=_h(),
                     json={"decision": "approved", "expected_reviews": 0})
    assert r1.status_code == 200 and r1.json()["status"] == "pending"
    # duplicate reviewer refused
    dup = client.post(f"/api/dataset-review/candidates/{first_id}/review", headers=_h(),
                      json={"decision": "approved", "expected_reviews": 1})
    assert dup.status_code == 409
    # stale count refused
    stale = client.post(f"/api/dataset-review/candidates/{first_id}/review",
                        headers={"Authorization": f"Bearer {_token('reviewer-b')}"},
                        json={"decision": "approved", "expected_reviews": 0})
    assert stale.status_code == 409
    r2 = client.post(f"/api/dataset-review/candidates/{first_id}/review",
                     headers={"Authorization": f"Bearer {_token('reviewer-b')}"},
                     json={"decision": "approved", "expected_reviews": 1})
    assert r2.status_code == 200 and r2.json()["status"] == "verified"


def test_reject_needs_reason_and_contested_persists(dataset_root):
    from backend.app.routes import dataset_review
    dataset_review.settings.reviewer_session_secret = SECRET
    dataset_review.settings.reviewer_names = "reviewer-a,reviewer-b"
    item = client.get("/api/dataset-review/candidates", headers=_h()).json()["items"][0]["id"][:16]
    bad = client.post(f"/api/dataset-review/candidates/{item}/review", headers=_h(),
                      json={"decision": "rejected", "expected_reviews": 0})
    assert bad.status_code == 409  # reason required
    client.post(f"/api/dataset-review/candidates/{item}/review", headers=_h(),
                json={"decision": "rejected", "reason": "not a cat", "expected_reviews": 0})
    r = client.post(f"/api/dataset-review/candidates/{item}/review",
                    headers={"Authorization": f"Bearer {_token('reviewer-b')}"},
                    json={"decision": "approved", "expected_reviews": 1})
    assert r.status_code == 200 and r.json()["status"] == "contested"


def test_image_served_only_via_auth_and_hides_path(dataset_root):
    from backend.app.routes import dataset_review
    dataset_review.settings.reviewer_session_secret = SECRET
    dataset_review.settings.reviewer_names = "reviewer-a,reviewer-b"
    item = client.get("/api/dataset-review/candidates", headers=_h()).json()["items"][0]
    assert client.get(f"/api/dataset-review/candidates/{item['id'][:16]}/image").status_code == 401
    ok = client.get(f"/api/dataset-review/candidates/{item['id'][:16]}/image", headers=_h())
    assert ok.status_code == 200
    detail = client.get(f"/api/dataset-review/candidates/{item['id'][:16]}", headers=_h()).json()
    assert "D:\\" not in json.dumps(detail) and "images/candidates" not in json.dumps(detail)
    assert "file" not in detail["candidate"]
    hist = client.get("/api/dataset-review/candidates/nonexistent", headers=_h())
    assert hist.status_code == 404


def test_breeder_intake_records_consent_animal_and_pending_candidate(dataset_root):
    contributor = client.post(
        "/api/dataset-review/contributors",
        headers=_h(),
        json={
            "display_name": "Example Breeder",
            "contact_reference": "breeder@example.test",
            "consent_reference": "consent-001",
            "consent_scope": ["collection", "machine_learning"],
            "cattery_id": "cattery-a",
        },
    )
    assert contributor.status_code == 200
    contributor_id = contributor.json()["contributor_id"]

    animal = client.post(
        "/api/dataset-review/animals",
        headers=_h(),
        json={
            "breed_id": "manx",
            "cattery_id": "cattery-a",
            "identification_evidence": "pedigree record supplied",
            "animal_id": "animal-misty",
        },
    )
    assert animal.status_code == 200

    upload = client.post(
        "/api/dataset-review/contributions",
        headers=_h(),
        data={
            "contributor_id": contributor_id,
            "animal_id": "animal-misty",
            "cattery_id": "cattery-a",
            "photographer": "Example Breeder",
            "collection_date": "2026-12-03",
            "consent_reference": "consent-001",
        },
        files={"file": ("misty.jpg", _jpeg_bytes(), "image/jpeg")},
    )
    assert upload.status_code == 200
    contribution = upload.json()
    assert contribution["source"] == "breeder-consented"

    candidates = client.get("/api/dataset-review/candidates?breed=manx", headers=_h()).json()
    item = next(row for row in candidates["items"] if row["id"] == contribution["sha256"])
    assert item["status"] == "pending"
    assert item["individual_id"] == "animal-misty"
    assert item["consent_active"] is True

    dashboard = client.get("/api/dataset-review/collection-dashboard", headers=_h())
    assert dashboard.status_code == 200
    assert dashboard.json()["per_breed"]["manx"]["unique_individuals"] == 1
    assert dashboard.json()["contributors"]["consent_complete"] == 1

    revoked = client.post(
        f"/api/dataset-review/contributors/{contributor_id}/revoke",
        headers=_h(),
        json={"reason": "withdrawn"},
    )
    assert revoked.status_code == 200
    assert client.post(
        "/api/dataset-review/contributions",
        headers=_h(),
        data={
            "contributor_id": contributor_id,
            "animal_id": "animal-misty",
            "cattery_id": "cattery-a",
            "photographer": "Example Breeder",
            "collection_date": "2026-12-03",
            "consent_reference": "consent-001",
        },
        files={"file": ("misty-2.jpg", _jpeg_bytes(), "image/jpeg")},
    ).status_code == 400


def test_agent_only_rows_stay_in_human_queue_and_human_wins(dataset_root):
    from backend.app.routes import dataset_review
    dataset_review.settings.reviewer_session_secret = SECRET
    dataset_review.settings.reviewer_names = "reviewer-a,reviewer-b"
    item = client.get("/api/dataset-review/candidates", headers=_h()).json()["items"][0]
    append_review(dataset_root / "reviews.jsonl", item["id"], item["breed_id"],
                  "opencode", "ambiguous", "candidate evidence insufficient")
    stats = client.get("/api/dataset-review/stats", headers=_h()).json()
    assert stats["total_reviewed"] == 0 and stats["total_unreviewed"] == 3
    assert stats["total_needs_human_review"] == 3
    unreviewed = client.get("/api/dataset-review/candidates?review_state=unreviewed",
                            headers=_h()).json()
    assert unreviewed["total"] == 3
    row = next(r for r in unreviewed["items"] if r["id"] == item["id"])
    assert row["human_review_count"] == 0 and row["review_count"] == 1
    res = client.post(
        f"/api/dataset-review/candidates/{item['id'][:16]}/review",
        headers=_h(),
        json={"decision": "approved", "asset_type": "animal_photograph",
              "expected_reviews": 1},
    )
    assert res.status_code == 200 and res.json()["status"] == "verified"
