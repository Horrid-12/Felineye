"""Breed-label evidence audit and Dataset v1 readiness reporting.

Classifies each eligible row's label evidence into auditable tiers without
changing any label or decision:

- ``breeder_attested`` — breeder-consented intake (consent-gated source);
- ``cattery_documented`` — a cattery is stated by the source (assigned
  ``cattery_id`` or an explicit cattery marker in author/title);
- ``named_specimen_documented`` — an evidence-backed ``individual_id`` links
  the photo to a named specimen series;
- ``institutional_documented`` — an institutional/archival/documented
  source account (museum, library, Fortepan/BEIC, geograph, university…);
- ``category_only`` — Commons category membership plus visual human review
  only. This is the weak tier: reported as insufficient independent evidence,
  never silently upgraded.

Also builds the consolidated readiness report and a *proposed* (not frozen)
Dataset v1 manifest with group-atomic split assignments. Nothing here
freezes, trains, or mutates the source dataset.
"""
from __future__ import annotations

import hashlib
import json
import random
import time
from collections import Counter
from pathlib import Path
from typing import Any, Dict, List

from .breed_dataset import load_manifest
from .breed_review import image_status, load_reviews, training_eligibility
from .license_exclusions import is_license_excluded
from .breed_training_audit import (
    MIN_TEST_GROUPS_PER_BREED,
    MIN_VAL_GROUPS_PER_BREED,
    build_audit,
    build_image_groups,
    image_probe,
    split_feasibility,
)
from .specimen_identity import ASSIGNMENTS_LOG, author_holdout_feasibility, specimen_coverage

PROPOSED_FREEZE_VERSION = "breed-v1-proposed"
PROPOSED_MANIFEST_NAME = "proposed-v1-freeze-manifest.json"
SPLIT_SEED = 20261206

_INSTITUTIONAL_MARKERS = (
    "fortepan", "beic", "museo", "museum", "library", "university",
    "college", "kenyon", "geograph", "archive", "wikimedia commons",
    "national geograph",
)
_BREED_TITLE_KEYWORDS: Dict[str, tuple] = {
    "siamese": ("siamese", "siam", "seal point", "blue point", "lilac point",
                "chocolate point", "lynx point"),
    "manx": ("manx", "cymric"),
    "tonkinese": ("tonkinese", "tonk", "tonkanees", "tonkin"),
    "norwegian-forest-cat": ("norwegian", "skogkatt", "norvegi", "norwegische"),
    "siberian": ("siberian", "sibir", "siberien", "neva masquerade"),
}


def title_mentions_breed(row: Dict[str, Any]) -> bool:
    title = (row.get("title") or "").lower()
    keywords = _BREED_TITLE_KEYWORDS.get(row.get("breed_id", ""), ())
    return any(k in title for k in keywords)


def classify_evidence(row: Dict[str, Any]) -> Dict[str, Any]:
    """Evidence tier for one row's breed label. Read-only classification."""
    reasons: List[str] = []
    author = (row.get("author") or "")
    title = (row.get("title") or "")
    blob = f"{author} {title}".lower()
    if row.get("source") == "breeder-consented":
        tier, bucket = "breeder_attested", "breeder_pedigree"
        reasons.append("breeder-consented intake with recorded consent")
    elif row.get("cattery_id") or "cattery" in blob or "chatterie" in blob:
        tier, bucket = "cattery_documented", "breeder_pedigree"
        reasons.append("cattery stated by source (id, author or title)")
    elif row.get("individual_id"):
        tier, bucket = "named_specimen_documented", "institutional_documented"
        reasons.append("named specimen series with evidence-backed individual_id")
    elif any(marker in blob for marker in _INSTITUTIONAL_MARKERS):
        tier, bucket = "institutional_documented", "institutional_documented"
        reasons.append("institutional/archival/documented source account")
    else:
        tier, bucket = "category_only", "weak"
        reasons.append("Commons category membership + visual human review only")
    if row.get("individual_id") and tier not in ("breeder_attested", "cattery_documented"):
        reasons.append("individual identity recorded")
    flags: List[str] = []
    if bucket == "weak":
        flags.append("insufficient_independent_evidence")
    if not title_mentions_breed(row):
        flags.append("title_does_not_name_breed")
    return {"tier": tier, "bucket": bucket, "reasons": reasons, "flags": flags,
            "insufficient": bucket == "weak"}


def evidence_summary(rows: List[Dict[str, Any]]) -> Dict[str, Any]:
    eligible = [r for r in rows if r.get("training_eligible")]
    per_breed: Dict[str, Any] = {}
    for breed in sorted({r.get("breed_id", "") for r in eligible}):
        breed_rows = [r for r in eligible if r.get("breed_id") == breed]
        tiers = Counter(classify_evidence(r)["tier"] for r in breed_rows)
        weak = sum(1 for r in breed_rows if classify_evidence(r)["insufficient"])
        weak_authors = Counter(
            r.get("author", "") for r in breed_rows if classify_evidence(r)["insufficient"])
        per_breed[breed] = {
            "breed_id": breed,
            "eligible_images": len(breed_rows),
            "tiers": dict(sorted(tiers.items())),
            "insufficient_evidence_images": weak,
            "title_does_not_name_breed": sum(
                1 for r in breed_rows if not title_mentions_breed(r)),
            "weak_top_authors": weak_authors.most_common(5),
        }
    total_tiers = Counter(
        classify_evidence(r)["tier"] for r in eligible)
    return {"per_breed": per_breed, "tiers_total": dict(sorted(total_tiers.items())),
            "total_eligible": len(eligible)}


def propose_splits(rows: List[Dict[str, Any]], seed: int = SPLIT_SEED) -> Dict[str, Any]:
    """Group-atomic proposed train/val/test per breed.

    Groups come from ``build_image_groups`` (individual + cattery + exact /
    near-duplicate hash + same title/author), so no identified individual or
    same-photo group can straddle splits. Author-held-out is reported
    separately by ``author_holdout_feasibility``: enforcing author atomicity
    in this primary split would leave thin breeds (Tonkinese: 11 author
    groups) with almost no training images. A breed with fewer than
    test+val+1 groups is assigned all-train and flagged — groups are never
    manufactured and images are never split to fill a quota.
    """
    eligible = [r for r in rows if r.get("training_eligible")]
    groups = build_image_groups(eligible) if eligible else []
    needed = MIN_TEST_GROUPS_PER_BREED + MIN_VAL_GROUPS_PER_BREED + 1
    assignment: Dict[str, str] = {}
    per_breed: Dict[str, Any] = {}
    for breed in sorted({r.get("breed_id", "") for r in eligible}):
        breed_groups = [g for g in groups if breed in g["breed_ids"] and not g["mixed_breed"]]
        ordered = sorted(breed_groups, key=lambda g: g["group_id"])
        random.Random(f"{seed}:{breed}").shuffle(ordered)
        counts = Counter()
        if len(ordered) >= needed:
            plan = (["test"] * MIN_TEST_GROUPS_PER_BREED
                    + ["val"] * MIN_VAL_GROUPS_PER_BREED
                    + ["train"] * (len(ordered)
                                   - MIN_TEST_GROUPS_PER_BREED
                                   - MIN_VAL_GROUPS_PER_BREED))
            feasible = True
        else:
            plan = ["train"] * len(ordered)
            feasible = False
        for group, split in zip(ordered, plan):
            for image_id in group["ids"]:
                assignment[image_id] = split
                counts[split] += 1
        per_breed[breed] = {
            "breed_id": breed,
            "author_groups": len(ordered),
            "required_groups": needed,
            "feasible": feasible,
            "images_by_split": dict(counts),
        }
    return {"assignments": assignment, "per_breed": per_breed, "seed": seed,
            "atomic_unit": "image group (individual + cattery + hash/title union)"}


def _file_sha256(path: Path) -> str | None:
    if not path.exists():
        return None
    return hashlib.sha256(path.read_bytes()).hexdigest()


def build_readiness_report(dataset_root: Path) -> Dict[str, Any]:
    rows = load_manifest(dataset_root / "manifest.jsonl")
    reviews = load_reviews(dataset_root / "reviews.jsonl")
    eligible = [r for r in rows if r.get("training_eligible")]

    sync_mismatches = [
        r["id"] for r in rows
        if image_status(reviews, r["id"]) != r.get("review_status")
    ]
    eligibility_mismatches = []
    for r in rows:
        ok, _ = training_eligibility(r.get("asset_type", "unknown"),
                                     image_status(reviews, r["id"]),
                                     r.get("consent_active", True),
                                     license_excluded=is_license_excluded(r))
        if ok != bool(r.get("training_eligible")):
            eligibility_mismatches.append(r["id"])
    missing_files = [r["id"] for r in rows
                     if not r.get("file") or not (dataset_root / r["file"]).exists()]

    def _safe_probe(row: Dict[str, Any]) -> Dict[str, Any]:
        try:
            return image_probe(dataset_root / row["file"])
        except Exception:  # unreadable bytes: audit records it as missing
            return {}

    probes = {r["id"]: _safe_probe(r)
              for r in eligible if r.get("file") and (dataset_root / r["file"]).exists()}
    image_groups = build_image_groups(eligible)
    audit = build_audit(eligible, probes, groups=image_groups)
    feasibility = split_feasibility(eligible, image_groups)
    author_feasibility = author_holdout_feasibility(rows)
    coverage = specimen_coverage(rows)
    evidence = evidence_summary(rows)
    splits = propose_splits(rows)

    def _pct(part: int, total: int) -> float:
        return round(part / total, 4) if total else 0.0

    provenance = {
        "eligible_with_license": sum(1 for r in eligible if r.get("license")),
        "eligible_with_author": sum(1 for r in eligible if r.get("author")),
        "eligible_with_description_url": sum(1 for r in eligible if r.get("description_url")),
        "eligible_with_source": sum(1 for r in eligible if r.get("source")),
        "eligible_breeder_consented": sum(
            1 for r in eligible if r.get("source") == "breeder-consented"),
        "sources": dict(Counter(r.get("source", "") for r in eligible)),
        "licenses": dict(Counter(r.get("license", "") or "(blank)" for r in eligible)),
    }
    provenance["completeness"] = {
        k: _pct(provenance[k], len(eligible))
        for k in ("eligible_with_license", "eligible_with_author",
                  "eligible_with_description_url", "eligible_with_source")
    }
    authors_by_breed = {}
    for breed in sorted({r.get("breed_id", "") for r in eligible}):
        breed_rows = [r for r in eligible if r.get("breed_id") == breed]
        authors_by_breed[breed] = {
            "distinct_authors": len({r.get("author", "") for r in breed_rows if r.get("author")}),
            "top_authors": Counter(r.get("author", "") for r in breed_rows).most_common(5),
            "catteries": dict(Counter(r["cattery_id"] for r in breed_rows if r.get("cattery_id"))),
        }

    blockers: List[str] = []
    warnings: List[str] = []
    if sync_mismatches:
        blockers.append(f"manifest/review sync mismatches: {len(sync_mismatches)}")
    if eligibility_mismatches:
        blockers.append(f"eligibility flag mismatches: {len(eligibility_mismatches)}")
    if missing_files:
        blockers.append(f"missing image files: {len(missing_files)}")
    if not feasibility["feasible"]:
        blockers.append(f"group-disjoint split infeasible: {feasibility['bottleneck_breeds']}")
    for breed, info in splits["per_breed"].items():
        if not info["feasible"]:
            blockers.append(f"{breed}: only {info['author_groups']} author groups "
                            f"(need {info['required_groups']}) for author-held-out split")
    for breed, info in evidence["per_breed"].items():
        weak_share = _pct(info["insufficient_evidence_images"], info["eligible_images"])
        if weak_share > 0.5:
            warnings.append(f"{breed}: {info['insufficient_evidence_images']}/"
                            f"{info['eligible_images']} eligible labels are category-only "
                            f"evidence ({weak_share:.0%})")
    unknown_share = _pct(coverage["total_unknown_identity_images"], coverage["total_eligible"])
    if unknown_share > 0.5:
        warnings.append(f"{coverage['total_unknown_identity_images']}/"
                        f"{coverage['total_eligible']} eligible images have unknown "
                        f"individual identity ({unknown_share:.0%})")
    if provenance["eligible_breeder_consented"] == 0:
        warnings.append("no breeder-attested rows yet; all eligible labels rest on "
                        "Commons cattery/institutional/named or category evidence")
    for breed, info in coverage["per_breed"].items():
        if info["eligible_images"] < 30:
            warnings.append(f"{breed}: {info['eligible_images']} eligible images "
                            f"(below the 30/breed collection target)")

    verdict = "READY_FOR_APPROVAL_WITH_WARNINGS" if not blockers else "NOT_READY"
    return {
        "generated": time.strftime("%Y-%m-%d"),
        "verdict": verdict,
        "blockers": blockers,
        "warnings": warnings,
        "sync": {"status_mismatches": len(sync_mismatches),
                 "eligibility_mismatches": len(eligibility_mismatches),
                 "missing_files": len(missing_files),
                 "total_rows": len(rows)},
        "evidence": evidence,
        "specimen_coverage": coverage,
        "authors_by_breed": authors_by_breed,
        "provenance": provenance,
        "audit": {k: audit[k] for k in ("total_records", "class_imbalance", "duplicates",
                                         "resolution", "quality", "provenance")
                  if k in audit},
        "image_groups": {"total": len(image_groups),
                         "multi_image": sum(1 for g in image_groups if g["size"] > 1),
                         "largest": max((g["size"] for g in image_groups), default=0)},
        "split_feasibility": {k: feasibility[k] for k in
                              ("feasible", "per_breed", "bottleneck_breeds")},
        "author_holdout": author_feasibility,
        "proposed_splits": {k: splits[k] for k in ("per_breed", "seed", "atomic_unit")},
        "source_hashes": {
            "manifest.jsonl": _file_sha256(dataset_root / "manifest.jsonl"),
            "reviews.jsonl": _file_sha256(dataset_root / "reviews.jsonl"),
            "asset_types.jsonl": _file_sha256(dataset_root / "asset_types.jsonl"),
            ASSIGNMENTS_LOG: _file_sha256(dataset_root / ASSIGNMENTS_LOG),
        },
    }


def proposed_freeze_manifest(dataset_root: Path) -> Dict[str, Any]:
    """Proposed Dataset v1 manifest. NOT a freeze: no snapshot is created."""
    rows = load_manifest(dataset_root / "manifest.jsonl")
    reviews = load_reviews(dataset_root / "reviews.jsonl")
    report = build_readiness_report(dataset_root)
    splits = propose_splits(rows)
    image_groups = build_image_groups(
        [r for r in rows if r.get("training_eligible")])
    group_of = {image_id: g["group_id"] for g in image_groups for image_id in g["ids"]}
    reviews_by_id: Dict[str, List[Dict[str, Any]]] = {}
    for review in reviews:
        reviews_by_id.setdefault(review.get("image_id", ""), []).append(review)

    records = []
    for row in sorted((r for r in rows if r.get("training_eligible")),
                      key=lambda r: (r.get("breed_id", ""), r["id"])):
        evidence = classify_evidence(row)
        decisions = [
            {"reviewer": rv.get("reviewer"), "decision": rv.get("decision"),
             "asset_type": rv.get("asset_type"), "timestamp": rv.get("timestamp")}
            for rv in reviews_by_id.get(row["id"], [])
        ]
        records.append({
            "id": row["id"],
            "sha256": row.get("sha256"),
            "file": row.get("file"),
            "breed_id": row.get("breed_id"),
            "evidence": evidence,
            "review_status": row.get("review_status"),
            "reviews": decisions,
            "asset_type": row.get("asset_type"),
            "individual_id": row.get("individual_id"),
            "cattery_id": row.get("cattery_id"),
            "author": row.get("author"),
            "photographer": row.get("photographer", row.get("author")),
            "source": row.get("source"),
            "title": row.get("title"),
            "license": row.get("license"),
            "license_url": row.get("license_url"),
            "description_url": row.get("description_url"),
            "contributor_id": row.get("contributor_id"),
            "consent_reference": row.get("consent_reference"),
            "consent_active": row.get("consent_active", True),
            "group_id": group_of.get(row["id"]),
            "proposed_split": splits["assignments"].get(row["id"], "train"),
        })
    return {
        "status": "PROPOSED_NOT_FROZEN",
        "version": PROPOSED_FREEZE_VERSION,
        "generated": report["generated"],
        "note": "Proposal only. No immutable snapshot exists; training requires "
                "explicit approval after review of blockers/warnings.",
        "source_hashes": report["source_hashes"],
        "verdict": report["verdict"],
        "blockers": report["blockers"],
        "warnings": report["warnings"],
        "summary": {
            "eligible_images": len(records),
            "per_breed": report["evidence"]["per_breed"],
            "specimen_coverage": report["specimen_coverage"],
            "proposed_splits": report["proposed_splits"],
        },
        "records": records,
    }


def _short_author(name: Any) -> str:
    text = " ".join(str(name or "").split())
    return text[:45] + "…" if len(text) > 45 else text


def render_markdown(report: Dict[str, Any]) -> str:
    """Human-readable Dataset Readiness Audit from a readiness report dict."""
    lines: List[str] = []
    total = report["audit"].get("total_records", "")
    lines.append(f"# Dataset Readiness Audit — {total}-record proposal "
                 "(manifest `breed-v1-proposed`)")
    lines.append("")
    lines.append(f"**Generated:** {report['generated']} · **Verdict:** `{report['verdict']}`")
    lines.append("")
    lines.append(f"This is a proposal audit for the {total}-record eligible pool only. "
                 "No immutable snapshot has been created from this proposal (the "
                 "earlier 222-image `breed-v1-freeze-2026-12-06` and v2 freezes remain "
                 "separate snapshots), and no training has been started; approval is "
                 "required before freezing.")
    lines.append("")
    lines.append("## Blockers")
    lines.append("")
    if report["blockers"]:
        lines += [f"- {b}" for b in report["blockers"]]
    else:
        lines.append("- None. All mechanical checks pass (sync, files, groups).")
    lines.append("")
    lines.append("## Warnings")
    lines.append("")
    lines += [f"- {w}" for w in report["warnings"]] or ["- None."]
    lines.append("")
    lines.append("## Integrity checks")
    lines.append("")
    sync = report["sync"]
    lines.append(f"- Manifest rows: {sync['total_rows']}; review-status mismatches: "
                 f"{sync['status_mismatches']}; eligibility mismatches: "
                 f"{sync['eligibility_mismatches']}; missing image files: {sync['missing_files']}.")
    prov = report["provenance"]
    lines.append(f"- Provenance completeness over eligible images: "
                 f"license {prov['completeness']['eligible_with_license']:.0%}, "
                 f"author {prov['completeness']['eligible_with_author']:.0%}, "
                 f"description URL {prov['completeness']['eligible_with_description_url']:.0%}; "
                 f"breeder-consented rows: {prov['eligible_breeder_consented']}.")
    dup = report["audit"].get("duplicates", {})
    lines.append(f"- Exact duplicate rows: {dup.get('exact_duplicate_rows', '?')}; "
                 f"near-duplicate/same-title groups: {dup.get('group_count', '?')} "
                 f"atomic image groups for {report['audit'].get('total_records', '?')} eligible images "
                 f"({report['image_groups']['multi_image']} multi-image groups, "
                 f"largest {report['image_groups']['largest']}).")
    lines.append(f"- Resolution buckets: {report['audit'].get('resolution', {}).get('buckets', {})}.")
    lines.append(f"- Greyscale-by-pixels: {report['audit'].get('quality', {}).get('greyscale_by_pixels', '?')}; "
                 f"collector quality flags: {report['audit'].get('quality', {}).get('collector_flags', '?')}.")
    lines.append("")
    lines.append("## Breed evidence quality (eligible images)")
    lines.append("")
    lines.append("| Breed | Eligible | Breeder-attested | Cattery | Named specimen | Institutional | Category-only (insufficient) | Title does not name breed |")
    lines.append("| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |")
    for breed, info in report["evidence"]["per_breed"].items():
        tiers = info["tiers"]
        lines.append(
            f"| {breed} | {info['eligible_images']} | {tiers.get('breeder_attested', 0)} "
            f"| {tiers.get('cattery_documented', 0)} | {tiers.get('named_specimen_documented', 0)} "
            f"| {tiers.get('institutional_documented', 0)} | {info['insufficient_evidence_images']} "
            f"| {info['title_does_not_name_breed']} |")
    lines.append("")
    lines.append("Priority breeds (Manx, Tonkinese, Norwegian Forest Cat) — weakest "
                 "evidence concentrates in category-only rows. Largest category-only "
                 "authors per breed:")
    lines.append("")
    for breed in ("manx", "tonkinese", "norwegian-forest-cat"):
        info = report["evidence"]["per_breed"].get(breed)
        if info:
            top = ", ".join(f"{_short_author(a)} ×{n}" for a, n in info.get("weak_top_authors", []))
            lines.append(f"- **{breed}** ({info['insufficient_evidence_images']} insufficient): {top or '—'}")
    lines.append("")
    lines.append("Labels are never changed by this audit; `category_only` means the "
                 "only evidence is Commons category membership plus the existing "
                 "visual human approval.")
    lines.append("")
    lines.append("## Specimen coverage")
    lines.append("")
    lines.append("| Breed | Eligible | Identified images | Unique specimens | Unknown identity | Max images/specimen | Catteries |")
    lines.append("| --- | ---: | ---: | ---: | ---: | ---: | ---: |")
    for breed, cov in report["specimen_coverage"]["per_breed"].items():
        lines.append(
            f"| {breed} | {cov['eligible_images']} | {cov['identified_images']} "
            f"| {cov['unique_individuals']} | {cov['unknown_identity_images']} "
            f"| {cov['images_per_individual_max']} | {cov['unique_catteries']} |")
    lines.append("")
    lines.append("Photographer/author distribution (top authors among eligible):")
    lines.append("")
    for breed, info in report["authors_by_breed"].items():
        top = ", ".join(f"{_short_author(a)} ×{n}" for a, n in info["top_authors"])
        lines.append(f"- **{breed}** ({info['distinct_authors']} authors): {top}")
    lines.append("")
    lines.append("## Split readiness")
    lines.append("")
    lines.append("Image-group feasibility (groups union individual/cattery/hash/title): "
                 f"feasible={report['split_feasibility']['feasible']}.")
    lines.append("")
    lines.append("| Breed | Image groups | Author groups | Author-held-out feasible | Proposed train/val/test images |")
    lines.append("| --- | ---: | ---: | --- | --- |")
    for breed in sorted(report["split_feasibility"]["per_breed"]):
        feas = report["split_feasibility"]["per_breed"][breed]
        author = report["author_holdout"]["per_breed"].get(breed, {})
        proposed = report["proposed_splits"]["per_breed"].get(breed, {})
        counts = proposed.get("images_by_split", {})
        lines.append(
            f"| {breed} | {feas['groups']} | {author.get('author_groups', '?')} "
            f"| {author.get('feasible', '?')} "
            f"| {counts.get('train', 0)}/{counts.get('val', 0)}/{counts.get('test', 0)} |")
    lines.append("")
    lines.append("Proposed splits are group-atomic by image group "
                 "(individual + cattery + hash/title union): no identified "
                 "individual crosses train/val/test. Author-held-out is "
                 "feasible separately (see table) but thin for Siberian and "
                 "Tonkinese (11 author groups each), so it is not enforced in "
                 "this primary split. Breeds below the group minimum would "
                 "be all-train and flagged, never split by image.")
    lines.append("")
    lines.append("## Proposed freeze")
    lines.append("")
    lines.append(f"- Proposal version: `{PROPOSED_FREEZE_VERSION}`; manifest file: "
                 f"`backend/datasets/breed-v1/{PROPOSED_MANIFEST_NAME}` "
                 f"(status `PROPOSED_NOT_FROZEN`).")
    lines.append(f"- Source hashes: {report['source_hashes']}.")
    lines.append("- Next step: explicit approval to create the immutable snapshot "
                 "with `backend/scripts/freeze_breed_dataset.py`; training remains "
                 "a separate, later approval.")
    lines.append("")
    return "\n".join(lines)
