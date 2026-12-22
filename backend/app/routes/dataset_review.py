"""Dataset Review API — authenticated review workspace.

Single source of truth stays ``services/breed_review.py``; React never
re-implements status logic. Reviewer identity comes from a server session
(login with an allow-listed handle); the per-request reviewer field is never
trusted. Image bytes are served by manifest id only — filesystem paths never
reach the browser. Concurrent writers are serialised by a module lock and
optimistic ``expected_reviews`` checks.
"""
from __future__ import annotations

import hashlib
import hmac
import json
import mimetypes
import threading
from pathlib import Path
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, File, Form, Header, HTTPException, Query, UploadFile
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from ..config import settings
from ..services.breeder_collection import (
    BREEDER_INTAKE_BREEDS, animals, collection_dashboard, consent_active, create_contributor,
    record_contribution, register_animal, revoke_consent,
)
from ..services.breed_review import (
    SPECIAL_CHECKS, append_review, image_status, load_reviews, review_progress,
    review_report,
)

router = APIRouter(prefix="/api/dataset-review", tags=["Dataset Review"])
_WRITE_LOCK = threading.Lock()


def _root() -> Path:
    return Path(settings.dataset_root)


def _manifest() -> List[Dict[str, Any]]:
    p = _root() / "manifest.jsonl"
    if not p.exists():
        return []
    return [json.loads(l) for l in p.read_text(encoding="utf-8").splitlines() if l.strip()]


def _reviews() -> List[Dict[str, Any]]:
    return load_reviews(_root() / "reviews.jsonl")


def _secret() -> str:
    """Live env first (config is read at import; a backend restart is fragile).
    Reads os.environ at request time so re-exported variables take effect."""
    import os
    return os.getenv("REVIEWER_SESSION_SECRET") or settings.reviewer_session_secret


def _names() -> List[str]:
    import os
    raw = os.getenv("REVIEWER_NAMES") or settings.reviewer_names
    return [r.strip() for r in raw.split(",") if r.strip()]


def _sign(reviewer: str) -> str:
    return hmac.new(_secret().encode(), reviewer.encode(), hashlib.sha256).hexdigest()


def verify_session(authorization: Optional[str] = Header(None)) -> str:
    """Return the reviewer handle for a valid Bearer session, else 401."""
    if not _secret():
        raise HTTPException(503, "Reviewer sessions are not configured.")
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(401, "Reviewer session required.")
    token = authorization[7:].strip()
    for name in _names():
        if hmac.compare_digest(_sign(name), token):
            return name
    raise HTTPException(401, "Invalid reviewer session.")


class LoginBody(BaseModel):
    reviewer: str


class ReviewBody(BaseModel):
    decision: str = Field(pattern="^(approved|rejected|ambiguous)$")
    reason: str = ""
    asset_type: Optional[str] = Field(default=None)
    expected_reviews: int = 0


class ContributorBody(BaseModel):
    display_name: str
    contact_reference: str
    consent_reference: str
    consent_scope: List[str]
    cattery_id: Optional[str] = None
    breeder_reference: Optional[str] = None


class AnimalBody(BaseModel):
    breed_id: str
    cattery_id: str
    identification_evidence: str
    animal_id: Optional[str] = None
    coat_pattern: Optional[str] = None
    coat_color: Optional[str] = None
    age_class: Optional[str] = None
    breeder_reference: Optional[str] = None
    breed_identification_status: str = "unverified"


class RevokeConsentBody(BaseModel):
    reason: str


@router.post("/login")
def login(body: LoginBody):
    if not _secret():
        raise HTTPException(503, "Reviewer sessions are not configured.")
    name = body.reviewer.strip()
    if name not in _names():
        raise HTTPException(403, "Reviewer not on allow-list.")
    return {"reviewer": name, "session": _sign(name)}


@router.get("/me")
def me(reviewer: str = Depends(verify_session)):
    return {"reviewer": reviewer}


@router.get("/stats")
def stats(reviewer: str = Depends(verify_session)):
    return review_report(_root(), reviewer)


@router.get("/gaps")
def gaps(
    target: Optional[int] = Query(None, ge=1, le=10000),
    breeds: Optional[str] = Query(None),
    reviewer: str = Depends(verify_session),
):
    """Round-2 collection gap per breed (eligible photos vs target).

    Read-only: it never collects, reviews or promotes anything.
    """
    from ..services.collection_gap import collection_gap
    selected = [b.strip() for b in breeds.split(",") if b.strip()] if breeds else None
    try:
        return collection_gap(_root(), target=target, breeds=selected)
    except ValueError as exc:
        raise HTTPException(400, str(exc))


@router.get("/collection-dashboard")
def collection_dashboard_view(reviewer: str = Depends(verify_session)):
    return collection_dashboard(
        _root(),
        {breed: 30 for breed in BREEDER_INTAKE_BREEDS},
        test_root=Path(settings.breed_test_root),
    )


@router.get("/contributors")
def contributor_list(reviewer: str = Depends(verify_session)):
    from ..services.breeder_collection import contributors
    return {"items": contributors(_root())}


@router.post("/contributors")
def contributor_create(body: ContributorBody, reviewer: str = Depends(verify_session)):
    try:
        return create_contributor(
            _root(),
            display_name=body.display_name,
            contact_reference=body.contact_reference,
            consent_reference=body.consent_reference,
            consent_scope=body.consent_scope,
            cattery_id=body.cattery_id,
            recorded_by=reviewer,
            breeder_reference=body.breeder_reference,
        )
    except ValueError as exc:
        raise HTTPException(400, str(exc))


@router.post("/contributors/{contributor_id}/revoke")
def contributor_revoke(
    contributor_id: str,
    body: RevokeConsentBody,
    reviewer: str = Depends(verify_session),
):
    try:
        result = revoke_consent(_root(), contributor_id, body.reason, reviewer)
        from ..services.breed_review import sync_manifest
        sync_manifest(_root())
        return result
    except ValueError as exc:
        raise HTTPException(400, str(exc))


@router.get("/animals")
def animal_list(reviewer: str = Depends(verify_session)):
    return {"items": animals(_root())}


@router.post("/animals")
def animal_create(body: AnimalBody, reviewer: str = Depends(verify_session)):
    if body.breed_id not in BREEDER_INTAKE_BREEDS:
        raise HTTPException(
            400,
            "breeder intake is limited to Manx, Tonkinese, Norwegian Forest Cat, "
            "Siamese and Siberian",
        )
    try:
        return register_animal(
            _root(),
            breed_id=body.breed_id,
            cattery_id=body.cattery_id,
            identification_evidence=body.identification_evidence,
            animal_id=body.animal_id,
            recorded_by=reviewer,
            coat_pattern=body.coat_pattern,
            coat_color=body.coat_color,
            age_class=body.age_class,
            breeder_reference=body.breeder_reference,
            breed_identification_status=body.breed_identification_status,
        )
    except ValueError as exc:
        raise HTTPException(400, str(exc))


@router.post("/contributions")
async def contribution_create(
    file: UploadFile = File(...),
    contributor_id: str = Form(...),
    animal_id: str = Form(...),
    cattery_id: str = Form(...),
    photographer: str = Form(...),
    collection_date: str = Form(...),
    consent_reference: str = Form(...),
    reviewer: str = Depends(verify_session),
    pose: Optional[str] = Form(None),
    lighting: Optional[str] = Form(None),
    coat_pattern: Optional[str] = Form(None),
    coat_color: Optional[str] = Form(None),
    age_class: Optional[str] = Form(None),
):
    data = await file.read()
    if len(data) > settings.max_image_size_mb * 1024 * 1024:
        raise HTTPException(413, "image exceeds configured size limit")
    try:
        return record_contribution(
            _root(),
            data=data,
            original_filename=file.filename or "",
            photographer=photographer,
            contributor_id=contributor_id,
            animal_id=animal_id,
            cattery_id=cattery_id,
            collection_date=collection_date,
            consent_reference=consent_reference,
            recorded_by=reviewer,
            pose=pose,
            lighting=lighting,
            coat_pattern=coat_pattern,
            coat_color=coat_color,
            age_class=age_class,
        )
    except ValueError as exc:
        raise HTTPException(400, str(exc))


@router.get("/candidates")
def candidates(
    breed: Optional[str] = Query(None),
    status: Optional[str] = Query(None),
    review_state: Optional[str] = Query(None),
    source: Optional[str] = Query(None),
    search: Optional[str] = Query(None),
    page: int = Query(1, ge=1),
    page_size: int = Query(16, ge=1, le=100),
    reviewer: str = Depends(verify_session),
):
    rows = _manifest()
    reviews = _reviews()
    items = []
    for r in rows:
        st = image_status(reviews, r["id"])
        prog = review_progress(reviews, r["id"], reviewer)
        if breed and r["breed_id"] != breed:
            continue
        if status and st != status:
            continue
        # Progress filters are deliberately separate from `status`: a single
        # review never resolves an image, so "reviewed" != "verified".
        if review_state == "unreviewed" and prog["human_review_count"]:
            continue
        if review_state == "awaiting_second" and not (prog["human_review_count"] >= 1 and st == "pending"):
            continue
        if review_state == "mine" and not prog["my_decision"]:
            continue
        if review_state == "not_mine" and prog["my_decision"]:
            continue
        if source and r.get("source") != source:
            continue
        if search and search.lower() not in (r.get("title", "") + " " + r.get("author", "")).lower():
            continue
        from ..services.breed_review import training_eligibility
        from ..services.license_exclusions import is_license_excluded
        active_consent = consent_active(_root(), r.get("contributor_id"))
        eligible, exclusion = training_eligibility(
            r.get("asset_type", "unknown"),
            st,
            active_consent,
            license_excluded=is_license_excluded(r),
        )
        items.append({
            "id": r["id"], "breed_id": r["breed_id"], "status": st,
            "title": r.get("title"), "author": r.get("author"),
            "license": r.get("license"), "source": r.get("source"),
            "width": r.get("width"), "height": r.get("height"),
            "bytes": r.get("bytes"), "sha256": r.get("sha256"),
            "asset_type": r.get("asset_type", "unknown"),
            "training_eligible": eligible, "exclusion_reason": exclusion,
            "quality_flags": r.get("quality_flags", []),
            "individual_id": r.get("individual_id"),
            "cattery_id": r.get("cattery_id"),
            "contributor_id": r.get("contributor_id"),
            "photographer": r.get("photographer", r.get("author")),
            "consent_active": active_consent,
            "review_count": prog["review_count"],
            "human_review_count": prog["human_review_count"],
            "reviewers": prog["reviewers"],
            "my_decision": prog["my_decision"],
            "special_check": SPECIAL_CHECKS.get(r["breed_id"], ""),
            "image_url": f"/api/dataset-review/candidates/{r['id'][:16]}/image",
        })
    total = len(items)
    start = (page - 1) * page_size
    return {"total": total, "page": page, "page_size": page_size,
            "items": items[start:start + page_size]}


def _find(image_ref: str) -> Dict[str, Any]:
    for r in _manifest():
        if r["id"] == image_ref or r["id"].startswith(image_ref):
            return r
    raise HTTPException(404, "Candidate not found.")


@router.get("/candidates/{image_ref}")
def candidate_detail(image_ref: str, reviewer: str = Depends(verify_session)):
    row = _find(image_ref)
    reviews = [r for r in _reviews() if r["image_id"] == row["id"]]
    public = {k: v for k, v in row.items() if k != "file"}
    return {"candidate": public, "status": image_status(reviews, row["id"]),
            "progress": review_progress(reviews, row["id"], reviewer),
            "reviews": reviews,
            "image_url": f"/api/dataset-review/candidates/{row['id'][:16]}/image"}


@router.get("/candidates/{image_ref}/image")
def candidate_image(image_ref: str, reviewer: str = Depends(verify_session)):
    row = _find(image_ref)
    path = (_root() / row["file"]).resolve()
    # Containment check: never serve outside the dataset root.
    if _root().resolve() not in path.parents:
        raise HTTPException(404, "Candidate image missing.")
    if not path.exists():
        raise HTTPException(404, "Candidate image missing or corrupted.")
    media_type = mimetypes.guess_type(str(path))[0] or "application/octet-stream"
    return FileResponse(path, media_type=media_type,
                        headers={"Cache-Control": "private, no-store"})


@router.post("/candidates/{image_ref}/review")
def submit_review(image_ref: str, body: ReviewBody, reviewer: str = Depends(verify_session)):
    row = _find(image_ref)
    with _WRITE_LOCK:
        # expected_reviews is the human review_count (review_progress excludes
        # the automated quality-gate), so count the same way or a
        # quality-gate-only row can never be submitted (spurious 409).
        current_count = review_progress(_reviews(), row["id"], reviewer)["review_count"]
        if current_count != body.expected_reviews:
            raise HTTPException(409, "Candidate changed since fetch; reload before deciding.")
        try:
            saved = append_review(_root() / "reviews.jsonl", row["id"], row["breed_id"],
                                  reviewer, body.decision, body.reason, body.asset_type)
        except ValueError as exc:
            raise HTTPException(409, str(exc))
        # sync_manifest also applies a reviewer-set asset_type (it reads it from
        # reviews.jsonl), so this remains the single place that rewrites the row.
        from ..services.breed_review import sync_manifest
        sync_manifest(_root())
        status = image_status(_reviews(), row["id"])
    return {"review": saved, "status": status}
