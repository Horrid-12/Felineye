"""Dataset v3 helpers: diversity, test-lockbox protection, calibration.

Read-only analysis shared by the audit/calibration scripts and the Dataset
Studio dashboard. Nothing here trains a model, changes a threshold, or
mutates a dataset. The independent test lockbox is treated as immutable:
helpers only *detect* leakage and insufficient coverage, they never move rows.
"""
from __future__ import annotations

import math
import re
from collections import Counter
from typing import Any, Dict, Iterable, List, Mapping, Optional, Sequence, Tuple

from .breed_abstention import candidate_and_margin, truth_of
from .breed_training_audit import (
    PHASH_NEAR_DUPLICATE_THRESHOLD,
    build_image_groups,
    normalize_title,
    phash_distance,
)

STUDY_BREEDS: Tuple[str, ...] = (
    "manx", "norwegian-forest-cat", "siamese", "siberian", "tonkinese",
)

#: A per-breed test rate is not a measurement below this many author groups.
MIN_INDEPENDENT_TEST_GROUPS = 5
#: Comfortable target for a stable per-breed test estimate.
TARGET_INDEPENDENT_TEST_GROUPS = 10
#: Default per-breed image target for breeder-consented intake.
TARGET_BREEDER_IMAGES = 30

TEST_SPLITS = ("test", "test_lockbox")
TEST_PARTITION = "test"

_AUTHOR_HONORIFICS = {
    "dr", "prof", "professor", "mr", "mrs", "ms", "miss", "sir", "madam",
}


def author_group_key(author: str) -> str:
    """Conservative author key that collapses honorific/name variants.

    Same contract as the v2 collector: over-grouping distinct people who share
    a first name is the safe direction for independence checks.
    """
    text = (author or "").lower()
    text = re.sub(r"\([^)]*\)", " ", text)
    text = re.sub(r"https?://\S+", " ", text)
    text = re.sub(r"[^a-z0-9 ]+", " ", text)
    tokens = [token for token in text.split() if token]
    meaningful = [token for token in tokens if token not in _AUTHOR_HONORIFICS]
    return (meaningful or tokens)[0] if tokens else ""


# ---------------------------------------------------------------------------
# Independent test protection
# ---------------------------------------------------------------------------


def is_test_protected(row: Mapping[str, Any]) -> bool:
    """True when a manifest row belongs to the independent test lockbox."""
    return (
        str(row.get("partition") or "").strip().lower() == TEST_PARTITION
        or str(row.get("split") or "").strip().lower() in TEST_SPLITS
        or bool(row.get("lockbox_protocol"))
    )


def assert_rows_not_test(rows: Iterable[Mapping[str, Any]], *, context: str = "training") -> None:
    """Refuse to place lockbox rows in a training/validation operation."""
    protected = [str(row.get("id") or "<no-id>") for row in rows if is_test_protected(row)]
    if protected:
        raise ValueError(
            f"{len(protected)} independent-test row(s) cannot enter {context}: "
            f"{protected[:5]}"
        )


def _ids(rows: Sequence[Mapping[str, Any]], field: str) -> List[str]:
    values = {
        str(row.get(field)).strip().lower()
        for row in rows
        if row.get(field)
    }
    return sorted(values)


def _intersection(left: Sequence[str], right: Sequence[str]) -> List[str]:
    return sorted(set(left) & set(right))


def split_overlaps(
    train_rows: Sequence[Mapping[str, Any]],
    test_rows: Sequence[Mapping[str, Any]],
    *,
    phash_threshold: int = PHASH_NEAR_DUPLICATE_THRESHOLD,
) -> Dict[str, Any]:
    """Measure every relation that would make a test row non-independent.

    Author matching uses the conservative normalised key (first name token)
    so name variants such as "Dr Stephen Dann" / "Stephen Dann" collide.
    """
    train_authors = {
        author_group_key(str(row.get("author") or ""))
        for row in train_rows if author_group_key(str(row.get("author") or ""))
    }
    test_authors = {
        author_group_key(str(row.get("author") or ""))
        for row in test_rows if author_group_key(str(row.get("author") or ""))
    }
    train_titles = {normalize_title(str(row.get("title") or "")) for row in train_rows}
    test_titles = {normalize_title(str(row.get("title") or "")) for row in test_rows}

    near_pairs: List[Dict[str, Any]] = []
    for left in train_rows:
        for right in test_rows:
            distance = phash_distance(left.get("phash", ""), right.get("phash", ""))
            if distance <= phash_threshold:
                near_pairs.append({
                    "train_id": left.get("id"),
                    "test_id": right.get("id"),
                    "distance": distance,
                })

    overlaps = {
        "id": _intersection(_ids(train_rows, "id"), _ids(test_rows, "id")),
        "sha256": _intersection(_ids(train_rows, "sha256"), _ids(test_rows, "sha256")),
        "title": sorted((train_titles & test_titles) - {""}),
        "author": sorted(train_authors & test_authors),
        "individual_id": _intersection(_ids(train_rows, "individual_id"), _ids(test_rows, "individual_id")),
        "cattery_id": _intersection(_ids(train_rows, "cattery_id"), _ids(test_rows, "cattery_id")),
        "near_duplicate": near_pairs,
    }
    return {"clean": not any(overlaps.values()), "overlaps": overlaps}


def _author_groups(rows: Sequence[Mapping[str, Any]]) -> int:
    return len({
        author_group_key(str(row.get("author") or ""))
        for row in rows if author_group_key(str(row.get("author") or ""))
    })


def _specimen_groups(rows: Sequence[Mapping[str, Any]]) -> int:
    """Atomic groups under duplicate/individual/cattery/title relations."""
    if not rows:
        return 0
    return len(build_image_groups(list(rows), group_by_author=False))


def independent_test_coverage(
    train_rows: Sequence[Mapping[str, Any]],
    test_rows: Sequence[Mapping[str, Any]],
    *,
    breeds: Sequence[str] = STUDY_BREEDS,
    min_groups: int = MIN_INDEPENDENT_TEST_GROUPS,
    target_groups: int = TARGET_INDEPENDENT_TEST_GROUPS,
) -> Dict[str, Any]:
    """Per-breed test group counts, separation status and remaining targets."""
    per_breed: Dict[str, Dict[str, Any]] = {}
    for breed in breeds:
        train = [row for row in train_rows if row.get("breed_id") == breed]
        test = [row for row in test_rows if row.get("breed_id") == breed]
        overlaps = split_overlaps(train, test)
        author_groups = _author_groups(test)
        specimen_groups = _specimen_groups(test)
        sufficient = author_groups >= min_groups
        per_breed[breed] = {
            "breed_id": breed,
            "test_images": len(test),
            "test_author_groups": author_groups,
            "test_specimen_groups": specimen_groups,
            "training_images": len(train),
            "training_author_groups": _author_groups(train),
            "minimum_groups": min_groups,
            "target_groups": target_groups,
            "sufficient": sufficient,
            "status": (
                "insufficient" if not sufficient
                else "provisional" if author_groups < target_groups
                else "target_met"
            ),
            "remaining_to_minimum": max(0, min_groups - author_groups),
            "remaining_to_target": max(0, target_groups - author_groups),
            "independent": overlaps["clean"],
            "overlaps": overlaps["overlaps"],
        }
    return {
        "minimum_groups_per_breed": min_groups,
        "target_groups_per_breed": target_groups,
        "breeds_below_minimum": [b for b, row in per_breed.items() if not row["sufficient"]],
        "breeds_below_target": [
            b for b, row in per_breed.items()
            if row["test_author_groups"] < target_groups
        ],
        "all_independent": all(row["independent"] for row in per_breed.values()),
        "per_breed": per_breed,
    }


# ---------------------------------------------------------------------------
# Specimen / author diversity
# ---------------------------------------------------------------------------


def _distribution(values: Iterable[Any]) -> Dict[str, int]:
    return dict(sorted(Counter(
        str(value) for value in values if value not in (None, "")
    ).items()))


def specimen_diversity(rows: Sequence[Mapping[str, Any]]) -> Dict[str, Any]:
    """Identity, author, cattery and attribute diversity of one row set."""
    individuals = Counter(
        str(row["individual_id"]) for row in rows if row.get("individual_id")
    )
    identified = sum(individuals.values())
    breeders = {
        str(row.get("breeder_reference") or row.get("contributor_id") or "")
        for row in rows
        if row.get("breeder_reference") or row.get("contributor_id")
    }
    breeders.discard("")
    return {
        "images": len(rows),
        "unique_individuals": len(individuals),
        "identified_images": identified,
        "unknown_identity_images": len(rows) - identified,
        "images_per_individual": dict(sorted(individuals.items())),
        "images_per_individual_max": max(individuals.values(), default=0),
        "individuals_with_multiple_images": sum(1 for n in individuals.values() if n > 1),
        "unique_authors": len({
            author_group_key(str(row.get("author") or ""))
            for row in rows if author_group_key(str(row.get("author") or ""))
        }),
        "unique_breeders": len(breeders),
        "unique_catteries": len({
            str(row.get("cattery_id")) for row in rows if row.get("cattery_id")
        }),
        "unique_photographers": len({
            str(row.get("photographer")) for row in rows if row.get("photographer")
        }),
        "coat_patterns": _distribution(row.get("coat_pattern") for row in rows),
        "coat_colors": _distribution(row.get("coat_color") for row in rows),
        "age_classes": _distribution(row.get("age_class") for row in rows),
    }


# ---------------------------------------------------------------------------
# Source / author shift
# ---------------------------------------------------------------------------


def _shares(values: Iterable[str]) -> Dict[str, float]:
    counts = Counter(value for value in values if value)
    total = sum(counts.values())
    return {key: count / total for key, count in sorted(counts.items())} if total else {}


def jensen_shannon(left: Mapping[str, float], right: Mapping[str, float]) -> float:
    """Jensen-Shannon divergence (base 2, 0 = identical, 1 = disjoint)."""
    keys = set(left) | set(right)
    if not keys:
        return 0.0

    def _kl(p: Mapping[str, float], q: Mapping[str, float]) -> float:
        total = 0.0
        for key in keys:
            pv = float(p.get(key, 0.0))
            qv = float(q.get(key, 0.0))
            if pv > 0 and qv > 0:
                total += pv * math.log2(pv / qv)
        return total

    mixed = {key: (left.get(key, 0.0) + right.get(key, 0.0)) / 2 for key in keys}
    return round(0.5 * _kl(left, mixed) + 0.5 * _kl(right, mixed), 6)


def _row_source(row: Mapping[str, Any]) -> str:
    return str(row.get("provider") or row.get("source") or "unknown")


def source_shift(
    validation_rows: Sequence[Mapping[str, Any]],
    test_rows: Sequence[Mapping[str, Any]],
) -> Dict[str, Any]:
    """Compare source, author and specimen composition of val vs test."""
    def _summary(rows: Sequence[Mapping[str, Any]]) -> Dict[str, Any]:
        authors = Counter(
            author_group_key(str(row.get("author") or ""))
            for row in rows if author_group_key(str(row.get("author") or ""))
        )
        return {
            "images": len(rows),
            "sources": dict(sorted(Counter(_row_source(row) for row in rows).items())),
            "source_shares": _shares(_row_source(row) for row in rows),
            "unique_author_groups": len(authors),
            "largest_author_group": max(authors.values(), default=0),
            "largest_author_group_share": round(
                max(authors.values(), default=0) / len(rows), 4) if rows else 0.0,
            "unique_catteries": len({
                str(row.get("cattery_id")) for row in rows if row.get("cattery_id")
            }),
            "breed_counts": _distribution(row.get("breed_id") for row in rows),
        }

    validation = _summary(validation_rows)
    test = _summary(test_rows)
    per_breed = {}
    for breed in sorted({
        str(row.get("breed_id")) for row in [*validation_rows, *test_rows]
    }):
        val = _summary([row for row in validation_rows if row.get("breed_id") == breed])
        tst = _summary([row for row in test_rows if row.get("breed_id") == breed])
        per_breed[breed] = {
            "validation": val,
            "test": tst,
            "source_js_divergence": jensen_shannon(
                val["source_shares"], tst["source_shares"]),
        }
    return {
        "validation": validation,
        "test": test,
        "source_js_divergence": jensen_shannon(
            validation["source_shares"], test["source_shares"]),
        "breed_js_divergence": jensen_shannon(
            _shares(str(row.get("breed_id") or "") for row in validation_rows),
            _shares(str(row.get("breed_id") or "") for row in test_rows),
        ),
        "per_breed": per_breed,
    }


# ---------------------------------------------------------------------------
# Calibration diagnostics (never selects thresholds on test)
# ---------------------------------------------------------------------------

DEFAULT_CONFIDENCE_EDGES = (0.0, 0.2, 0.4, 0.6, 0.8, 1.000001)


def _prediction(record: Mapping[str, Any]) -> Tuple[Optional[str], float, float]:
    info = candidate_and_margin(record)
    if info["candidate"] is None:
        return None, 0.0, 0.0
    return (
        str(info["candidate"]),
        float(info["confidence"] or 0.0),
        float(info["margin"] or 0.0),
    )


def confidence_table(
    records: Sequence[Mapping[str, Any]],
    *,
    edges: Sequence[float] = DEFAULT_CONFIDENCE_EDGES,
) -> List[Dict[str, Any]]:
    """Top-1 confidence reliability bins with accuracy and gap."""
    bins: List[Dict[str, Any]] = []
    for low, high in zip(edges, edges[1:]):
        members = []
        for record in records:
            _, confidence, _ = _prediction(record)
            if low <= confidence < high:
                members.append((record, confidence))
        correct = sum(
            1 for record, _ in members if _prediction(record)[0] == truth_of(record)
        )
        mean_confidence = (
            sum(confidence for _, confidence in members) / len(members)
            if members else 0.0
        )
        mean_margin = (
            sum(_prediction(record)[2] for record, _ in members) / len(members)
            if members else 0.0
        )
        accuracy = correct / len(members) if members else 0.0
        bins.append({
            "low": low,
            "high": high if high <= 1.0 else 1.0,
            "n": len(members),
            "correct": correct,
            "accuracy": round(accuracy, 4),
            "mean_confidence": round(mean_confidence, 4),
            "mean_margin": round(mean_margin, 4),
            "gap": round(accuracy - mean_confidence, 4),
        })
    return bins


def expected_calibration_error(
    records: Sequence[Mapping[str, Any]],
    *,
    edges: Sequence[float] = DEFAULT_CONFIDENCE_EDGES,
) -> float:
    table = confidence_table(records, edges=edges)
    total = sum(row["n"] for row in table)
    if not total:
        return 0.0
    return round(sum(
        row["n"] / total * abs(row["gap"]) for row in table
    ), 4)


def per_breed_calibration(
    records: Sequence[Mapping[str, Any]],
    labels: Sequence[str],
) -> Dict[str, Dict[str, Any]]:
    """Class-conditional top-1 accuracy and confidence per true breed."""
    output: Dict[str, Dict[str, Any]] = {}
    for breed in labels:
        members = [record for record in records if truth_of(record) == breed]
        correct = sum(
            1 for record in members if _prediction(record)[0] == breed
        )
        confidences = [_prediction(record)[1] for record in members]
        margins = [_prediction(record)[2] for record in members]
        output[breed] = {
            "n": len(members),
            "correct": correct,
            "accuracy": round(correct / len(members), 4) if members else 0.0,
            "mean_confidence": (
                round(sum(confidences) / len(confidences), 4) if confidences else 0.0
            ),
            "mean_margin": round(sum(margins) / len(margins), 4) if margins else 0.0,
            "overconfidence": (
                round(sum(confidences) / len(confidences) - correct / len(members), 4)
                if members else 0.0
            ),
            "ece": expected_calibration_error(members),
        }
    return output


def ks_statistic(left: Sequence[float], right: Sequence[float]) -> float:
    """Two-sample Kolmogorov-Smirnov distance for confidence shifts."""
    if not left or not right:
        return 0.0
    points = sorted(set(left) | set(right))
    a, b = sorted(left), sorted(right)

    def _cdf(values: Sequence[float], point: float) -> float:
        lo, hi = 0, len(values)
        while lo < hi:
            mid = (lo + hi) // 2
            if values[mid] <= point:
                lo = mid + 1
            else:
                hi = mid
        return lo / len(values)

    return round(max(abs(_cdf(a, p) - _cdf(b, p)) for p in points), 6)


def calibration_diagnostics(
    validation_records: Sequence[Mapping[str, Any]],
    test_records: Sequence[Mapping[str, Any]],
    labels: Sequence[str],
) -> Dict[str, Any]:
    """Describe val→test calibration transfer without selecting anything.

    Thresholds are *inputs* to this report (see
    ``breed_abstention.calibrate_abstention``); no value is chosen from the
    test records.
    """
    val_conf = [_prediction(record) for record in validation_records]
    test_conf = [_prediction(record) for record in test_records]
    return {
        "validation": {
            "n": len(validation_records),
            "top1_accuracy": round(
                sum(1 for record in validation_records
                    if _prediction(record)[0] == truth_of(record)) / len(validation_records), 4
            ) if validation_records else 0.0,
            "ece": expected_calibration_error(validation_records),
            "confidence_table": confidence_table(validation_records),
            "per_breed": per_breed_calibration(validation_records, labels),
        },
        "test": {
            "n": len(test_records),
            "top1_accuracy": round(
                sum(1 for record in test_records
                    if _prediction(record)[0] == truth_of(record)) / len(test_records), 4
            ) if test_records else 0.0,
            "ece": expected_calibration_error(test_records),
            "confidence_table": confidence_table(test_records),
            "per_breed": per_breed_calibration(test_records, labels),
        },
        "confidence_ks": ks_statistic(
            [confidence for _, confidence, _ in val_conf],
            [confidence for _, confidence, _ in test_conf],
        ),
        "mean_confidence_validation": round(
            sum(c for _, c, _ in val_conf) / len(val_conf), 4) if val_conf else 0.0,
        "mean_confidence_test": round(
            sum(c for _, c, _ in test_conf) / len(test_conf), 4) if test_conf else 0.0,
        "test_used_for_selection": False,
    }


# ---------------------------------------------------------------------------
# Aggregate report used by Dataset Studio / audit scripts
# ---------------------------------------------------------------------------


def dataset_v3_report(
    train_rows: Sequence[Mapping[str, Any]],
    validation_rows: Sequence[Mapping[str, Any]],
    test_rows: Sequence[Mapping[str, Any]],
    *,
    breeds: Sequence[str] = STUDY_BREEDS,
    breeder_target: int = TARGET_BREEDER_IMAGES,
) -> Dict[str, Any]:
    pool = [*train_rows, *validation_rows]
    coverage = independent_test_coverage(pool, test_rows, breeds=breeds)
    per_breed = {}
    for breed in breeds:
        train = [row for row in train_rows if row.get("breed_id") == breed]
        validation = [row for row in validation_rows if row.get("breed_id") == breed]
        test = [row for row in test_rows if row.get("breed_id") == breed]
        breeder_images = sum(
            1 for row in [*train, *validation]
            if row.get("source") == "breeder-consented" or row.get("contributor_id")
        )
        per_breed[breed] = {
            "breed_id": breed,
            "training": specimen_diversity(train),
            "validation": specimen_diversity(validation),
            "test": specimen_diversity(test),
            "test_coverage": coverage["per_breed"].get(breed),
            "breeder_target": breeder_target,
            "breeder_images": breeder_images,
            "breeder_remaining": max(0, breeder_target - breeder_images),
        }
    return {
        "breeds": list(breeds),
        "splits": {
            "train": len(train_rows),
            "validation": len(validation_rows),
            "test": len(test_rows),
        },
        "test_coverage": coverage,
        "source_shift": source_shift(validation_rows, test_rows),
        "per_breed": per_breed,
        "test_used_for_selection": False,
    }
