"""Breed evidence tiers, readiness report, proposed freeze manifest (offline)."""
import hashlib
import json
from collections import Counter

from backend.app.services.breed_dataset import load_manifest
from backend.app.services.breed_review import append_review, sync_manifest
from backend.app.services.breed_evidence import (
    build_readiness_report,
    classify_evidence,
    evidence_summary,
    propose_splits,
    proposed_freeze_manifest,
    render_markdown,
    title_mentions_breed,
)


def _row(i, breed="siamese", author="Jane Doe", title="File:Siamese cat.jpg",
         source="wikimedia-commons", individual_id=None, cattery_id=None):
    digest = hashlib.sha256(f"{breed}-{i}".encode()).hexdigest()
    return {"id": digest, "breed_id": breed, "split": "candidates",
            "file": f"images/candidates/{breed}/{digest}.jpg", "sha256": digest,
            "phash": digest[:16], "source": source, "title": title,
            "description_url": "https://commons.wikimedia.org/wiki/File:x",
            "author": author, "license": "CC BY-SA 4.0", "license_url": "",
            "attribution_required": True, "width": 600, "height": 600, "bytes": 1000,
            "label_confidence": "verified", "reviewers": [], "audit_reason": None,
            "asset_type": "animal_photograph", "training_eligible": True,
            "individual_id": individual_id, "cattery_id": cattery_id}


def test_evidence_tiers_are_ordered_and_honest():
    breeder = classify_evidence(_row(1, source="breeder-consented"))
    assert breeder["tier"] == "breeder_attested" and breeder["bucket"] == "breeder_pedigree"

    cattery = classify_evidence(_row(2, cattery_id="edenvane"))
    assert cattery["tier"] == "cattery_documented" and not cattery["insufficient"]

    named = classify_evidence(_row(3, individual_id="siamese-sid"))
    assert named["tier"] == "named_specimen_documented" and not named["insufficient"]

    institutional = classify_evidence(
        _row(4, author="FOTO:Fortepan", title="File:Cat Fortepan 3741.jpg"))
    assert institutional["tier"] == "institutional_documented"

    weak = classify_evidence(_row(5))
    assert weak["tier"] == "category_only" and weak["insufficient"] is True
    assert "insufficient_independent_evidence" in weak["flags"]


def test_title_mention_flag_is_report_only():
    assert title_mentions_breed(_row(1, breed="manx", title="File:Cymric cat.jpg")) is True
    assert title_mentions_breed(_row(2, breed="norwegian-forest-cat",
                                     title="File:Alltaf til í að leika.jpg")) is False
    assert title_mentions_breed(_row(3, breed="tonkinese",
                                     title="File:Tonkanees poes Talli.jpg")) is True


def _manx_rows(count, prefix="authormanx"):
    return [_row(i + 100, breed="manx", author=f"{prefix}{i}",
                 title=f"File:Manx cat {i}.jpg") for i in range(count)]


def test_proposed_splits_never_separate_individual():
    rows = _manx_rows(12)
    rows[0]["individual_id"] = rows[1]["individual_id"] = "manx-linus"
    rows[0]["author"] = rows[1]["author"] = "authormanx0"
    rows[2]["sha256"] = rows[3]["sha256"] = rows[0]["sha256"]  # exact-hash group
    result = propose_splits(rows)
    assignment = result["assignments"]
    assert len(assignment) == len(rows)
    assert assignment[rows[0]["id"]] == assignment[rows[1]["id"]]
    assert assignment[rows[2]["id"]] == assignment[rows[3]["id"]] == assignment[rows[0]["id"]]
    assert result["per_breed"]["manx"]["feasible"] is True
    counts = result["per_breed"]["manx"]["images_by_split"]
    assert counts["test"] > 0 and counts["val"] > 0 and counts["train"] > 0


def test_proposed_splits_insufficient_groups_all_train_flagged():
    rows = _manx_rows(3)
    result = propose_splits(rows)
    assert result["per_breed"]["manx"]["feasible"] is False
    assert set(result["assignments"].values()) == {"train"}


def _dataset(root, rows):
    root.mkdir(parents=True, exist_ok=True)
    (root / "manifest.jsonl").write_text(
        "".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
    reviews = root / "reviews.jsonl"
    for r in rows:
        append_review(reviews, r["id"], r["breed_id"], "reviewer-a",
                      "approved", "", "animal_photograph")
    sync_manifest(root)
    # Stored files must exist (and decode) for probes.
    import io
    from PIL import Image
    buffer = io.BytesIO()
    Image.new("RGB", (8, 8), (120, 90, 60)).save(buffer, format="JPEG")
    for r in rows:
        path = root / r["file"]
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(buffer.getvalue())
    return root


def test_readiness_report_and_proposal_are_complete_and_idempotent(tmp_path):
    rows = _manx_rows(12)
    rows[0]["individual_id"] = rows[1]["individual_id"] = "manx-linus"
    rows[0]["author"] = rows[1]["author"] = "authormanx0"
    rows[2]["cattery_id"] = "some-cattery"
    root = _dataset(tmp_path / "breed-v1", rows)

    report = build_readiness_report(root)
    assert report["sync"]["status_mismatches"] == 0
    assert report["sync"]["missing_files"] == 0
    assert report["verdict"] == "READY_FOR_APPROVAL_WITH_WARNINGS"
    assert report["blockers"] == []
    assert report["evidence"]["per_breed"]["manx"]["tiers"]["named_specimen_documented"] == 2
    assert report["evidence"]["per_breed"]["manx"]["tiers"]["cattery_documented"] == 1

    proposal = proposed_freeze_manifest(root)
    assert proposal["status"] == "PROPOSED_NOT_FROZEN"
    assert len(proposal["records"]) == 12
    sample = proposal["records"][0]
    for field in ("sha256", "file", "breed_id", "evidence", "review_status", "reviews",
                  "asset_type", "individual_id", "cattery_id", "author", "source",
                  "license", "consent_active", "group_id", "proposed_split"):
        assert field in sample
    assert {r["proposed_split"] for r in proposal["records"]} <= {"train", "val", "test"}
    splits_by_individual = {}
    for record in proposal["records"]:
        if record["individual_id"]:
            splits_by_individual.setdefault(record["individual_id"], set()).add(
                record["proposed_split"])
    assert all(len(s) == 1 for s in splits_by_individual.values())

    again = proposed_freeze_manifest(root)
    assert again["records"] == proposal["records"]
    assert again["source_hashes"] == proposal["source_hashes"]

    markdown = render_markdown(report)
    assert "READY_FOR_APPROVAL_WITH_WARNINGS" in markdown
    assert "category-only" in markdown
    assert Counter(r["proposed_split"] for r in proposal["records"])


def test_evidence_summary_counts_weak_authors():
    rows = _manx_rows(3)
    rows[0]["author"] = "authormanx0"
    for r in rows:
        r["training_eligible"] = True
    summary = evidence_summary(rows)
    manx = summary["per_breed"]["manx"]
    assert manx["insufficient_evidence_images"] == 3
    assert manx["weak_top_authors"][0] == ("authormanx0", 1)
