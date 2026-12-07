"""Pure helpers for the breed training-readiness audit.

Nothing in this module trains a model, touches the production classifier, or
mutates the review log. It freezes an eligible snapshot, measures dataset
health, and decides whether a leakage-safe split is honest at this sample size.

The functions are deliberately dependency-light (stdlib + Pillow for image
probes) so the audit scripts and the tests share exactly one implementation.
"""

from __future__ import annotations

import hashlib
import itertools
import json
import re
import shutil
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Dict, Iterable, List, Optional, Sequence

#: Hamming distance on a 64-bit perceptual hash below which two photos are
#: treated as near-duplicates for grouping. 10 is the common pHash working
#: point; the audit reports the pairs so the choice stays visible.
PHASH_NEAR_DUPLICATE_THRESHOLD = 10

#: A group-disjoint split is only "feasible" if every breed can put at least
#: this many *groups* into the independent test set and the validation set.
#: Five test images per breed is the floor at which a per-breed rate is not a
#: coin flip; three validation images per breed is the floor for a noisy
#: early-stopping signal.
MIN_TEST_GROUPS_PER_BREED = 5
MIN_VAL_GROUPS_PER_BREED = 3

#: Resolution buckets used by the audit report.
RESOLUTION_BUCKETS = (
    ("ge_2000", 2000),
    ("1000_1999", 1000),
    ("800_999", 800),
    ("400_799", 400),
    ("lt_400", 0),
)

DEFAULT_FREEZE_VERSION = "breed-v1-freeze-2026-11-14"


# ---------------------------------------------------------------------------
# Small utilities
# ---------------------------------------------------------------------------


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def read_jsonl(path: Path) -> List[Dict[str, Any]]:
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def write_jsonl(path: Path, rows: Iterable[Dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="\n") as handle:
        for row in rows:
            handle.write(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n")


def phash_distance(left: str, right: str) -> int:
    """Hamming distance between two hexadecimal perceptual hashes."""
    if not left or not right or len(left) != len(right):
        return 64
    return bin(int(left, 16) ^ int(right, 16)).count("1")


def normalize_title(title: str) -> str:
    """Strip crop/revision suffixes and ``File:`` so sibling uploads collide."""
    text = (title or "").strip()
    if text.lower().startswith("file:"):
        text = text[5:]
    text = re.sub(r"\s*\([^)]*(?:crop|edit|retouch|restor)[^)]*\)", "", text, flags=re.IGNORECASE)
    text = re.sub(r"\.(?:jpe?g|png|webp|tiff?)$", "", text, flags=re.IGNORECASE)
    text = re.sub(r"\s+", " ", text)
    return text.strip().lower()


def resolution_bucket(width: int, height: int) -> str:
    shortest = min(int(width or 0), int(height or 0))
    for name, floor in RESOLUTION_BUCKETS:
        if shortest >= floor:
            return name
    return "lt_400"


# ---------------------------------------------------------------------------
# Duplicate / individual grouping
# ---------------------------------------------------------------------------


def _union_find(n: int) -> tuple[Callable[[int], int], Callable[[int, int], None]]:
    parent = list(range(n))

    def find(x: int) -> int:
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    def union(a: int, b: int) -> None:
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[rb] = ra

    return find, union


def normalize_author(author: str) -> str:
    """Collapse author strings to a stable grouping key.

    Used only for the stricter author-grouped sensitivity check: parentheticals
    and URLs are dropped and the first name token is kept, so obvious variants
    ("Edenvane Chatterie …" / "Edenvane") share a group. Over-grouping distinct
    people with the same first name is conservative (larger groups, less power).
    """
    text = (author or "").lower()
    text = re.sub(r"\([^)]*\)", " ", text)
    text = re.sub(r"https?://\S+", " ", text)
    text = re.sub(r"[^a-z0-9 ]+", " ", text)
    tokens = [token for token in text.split() if token]
    return tokens[0] if tokens else ""


def _same_group_id(left: Dict[str, Any], right: Dict[str, Any], field: str) -> bool:
    left_id = str(left.get(field) or "").strip().lower()
    right_id = str(right.get(field) or "").strip().lower()
    return bool(left_id and left_id == right_id)


def build_image_groups(
    records: Sequence[Dict[str, Any]],
    *,
    phash_threshold: int = PHASH_NEAR_DUPLICATE_THRESHOLD,
    group_same_title_author: bool = True,
    group_by_author: bool = False,
) -> List[Dict[str, Any]]:
    """Group rows that must not be split across train/val/test.

    Relations unioned: identical SHA-256, perceptual-hash distance at or below
    ``phash_threshold``, explicit source-stated ``individual_id`` or
    ``cattery_id``, and (optionally) the same normalised title plus the same
    author (crop/revision siblings). Exact duplicates and phash
    near-duplicates are *measured* relations; the title/author rule only adds a
    cautious bucket for uploads that are obviously the same photo session.
    """
    rows = list(records)
    find, union = _union_find(len(rows))

    for i, j in itertools.combinations(range(len(rows)), 2):
        left, right = rows[i], rows[j]
        if left.get("sha256") and left.get("sha256") == right.get("sha256"):
            union(i, j)
            continue
        if phash_distance(left.get("phash", ""), right.get("phash", "")) <= phash_threshold:
            union(i, j)
            continue
        if _same_group_id(left, right, "individual_id") or _same_group_id(left, right, "cattery_id"):
            union(i, j)
            continue
        if group_same_title_author:
            if (
                left.get("author")
                and right.get("author")
                and left["author"].strip().lower() == right["author"].strip().lower()
                and normalize_title(left.get("title", "")) == normalize_title(right.get("title", ""))
            ):
                union(i, j)
                continue
        if group_by_author:
            left_author = normalize_author(left.get("author", ""))
            right_author = normalize_author(right.get("author", ""))
            if left_author and left_author == right_author:
                union(i, j)

    buckets: Dict[int, List[Dict[str, Any]]] = defaultdict(list)
    for index, row in enumerate(rows):
        buckets[find(index)].append(row)

    groups: List[Dict[str, Any]] = []
    for members in buckets.values():
        ids = sorted(member["id"] for member in members)
        group_id = "grp-" + hashlib.sha256("|".join(ids).encode("utf-8")).hexdigest()[:12]
        breeds = sorted({member.get("breed_id", "") for member in members})
        relations: set[str] = set()
        distances: List[int] = []
        for left, right in itertools.combinations(members, 2):
            if left.get("sha256") and left.get("sha256") == right.get("sha256"):
                relations.add("exact_duplicate")
            if phash_distance(left.get("phash", ""), right.get("phash", "")) <= phash_threshold:
                relations.add("near_duplicate")
                distances.append(phash_distance(left.get("phash", ""), right.get("phash", "")))
            if (
                left.get("author")
                and right.get("author")
                and left["author"].strip().lower() == right["author"].strip().lower()
                and normalize_title(left.get("title", "")) == normalize_title(right.get("title", ""))
            ):
                relations.add("same_title_author")
            if (
                group_by_author
                and normalize_author(left.get("author", ""))
                and normalize_author(left.get("author", "")) == normalize_author(right.get("author", ""))
            ):
                relations.add("same_author")
            if _same_group_id(left, right, "individual_id"):
                relations.add("same_individual")
            if _same_group_id(left, right, "cattery_id"):
                relations.add("same_cattery")
        groups.append(
            {
                "group_id": group_id,
                "size": len(members),
                "breed_ids": breeds,
                "ids": ids,
                "titles": sorted({member.get("title", "") for member in members}),
                "authors": sorted({member.get("author", "") for member in members}),
                "mixed_breed": len(breeds) > 1,
                "relations": sorted(relations),
                "phash_distance_min": min(distances) if distances else None,
            }
        )
    groups.sort(key=lambda item: (-item["size"], item["group_id"]))
    return groups


def duplicate_findings(records: Sequence[Dict[str, Any]], groups: Sequence[Dict[str, Any]]) -> Dict[str, Any]:
    rows = list(records)
    by_sha: Dict[str, List[str]] = defaultdict(list)
    for row in rows:
        by_sha[row.get("sha256", "")].append(row["id"])
    exact = [
        {"sha256": sha, "ids": sorted(ids), "count": len(ids)}
        for sha, ids in by_sha.items()
        if sha and len(ids) > 1
    ]

    pairs = []
    for left, right in itertools.combinations(rows, 2):
        distance = phash_distance(left.get("phash", ""), right.get("phash", ""))
        if distance <= PHASH_NEAR_DUPLICATE_THRESHOLD:
            pairs.append(
                {
                    "distance": distance,
                    "left": left["id"],
                    "right": right["id"],
                    "left_title": left.get("title", ""),
                    "right_title": right.get("title", ""),
                    "same_breed": left.get("breed_id") == right.get("breed_id"),
                }
            )
    pairs.sort(key=lambda item: (item["distance"], item["left"], item["right"]))

    return {
        "exact": exact,
        "exact_duplicate_rows": sum(item["count"] - 1 for item in exact),
        "near_duplicate_pairs": pairs,
        "near_duplicate_rows": sum(item["size"] - 1 for item in groups if item["size"] > 1),
        "groups": [group for group in groups if group["size"] > 1],
        "group_count": len(groups),
        "singleton_count": sum(1 for group in groups if group["size"] == 1),
        "mixed_breed_groups": sum(1 for group in groups if group["mixed_breed"]),
    }


# ---------------------------------------------------------------------------
# Audit
# ---------------------------------------------------------------------------


def image_probe(path: Path) -> Dict[str, Any]:
    """Decode one image and report the measurements the audit needs."""
    from PIL import Image

    raw = path.read_bytes()
    with Image.open(path) as image:
        width, height = image.size
        mode = image.mode
        rgb = image.convert("RGB")
        small = rgb.copy()
        small.thumbnail((256, 256))
        import numpy as np

        array = np.asarray(small, dtype=np.int16)
        channel_spread = int((array.max(axis=2) - array.min(axis=2)).max()) if array.size else 0
        greyscale = channel_spread <= 2
    return {
        "width": width,
        "height": height,
        "mode": mode,
        "bytes": len(raw),
        "greyscale_by_pixels": greyscale,
        "aspect_ratio": round(width / height, 4) if height else None,
    }


def class_imbalance(records: Sequence[Dict[str, Any]]) -> Dict[str, Any]:
    counts = Counter(row.get("breed_id", "unknown") for row in records)
    values = [counts[key] for key in sorted(counts)]
    smallest = min(values) if values else 0
    return {
        "counts": dict(sorted(counts.items())),
        "total": len(records),
        "breeds": len(counts),
        "smallest": smallest,
        "largest": max(values) if values else 0,
        "imbalance_ratio": round(max(values) / smallest, 2) if smallest else None,
    }


def build_audit(
    records: Sequence[Dict[str, Any]],
    probes: Dict[str, Dict[str, Any]],
    *,
    groups: Optional[Sequence[Dict[str, Any]]] = None,
    quality_flags: Optional[Dict[str, List[str]]] = None,
    freeze_version: str = "",
) -> Dict[str, Any]:
    """Measure dataset health without changing any source record."""
    rows = list(records)
    groups = list(groups) if groups is not None else build_image_groups(rows)
    quality_flags = quality_flags or {}

    per_breed: Dict[str, Any] = {}
    for breed in sorted({row["breed_id"] for row in rows}):
        members = [row for row in rows if row["breed_id"] == breed]
        resolutions = Counter()
        for row in members:
            probe = probes.get(row["id"], {})
            resolutions[resolution_bucket(probe.get("width", 0), probe.get("height", 0))] += 1
        per_breed[breed] = {
            "images": len(members),
            "groups": sum(1 for group in groups if breed in group["breed_ids"]),
            "resolution_buckets": dict(resolutions),
            "greyscale_by_pixels": sum(1 for row in members if probes.get(row["id"], {}).get("greyscale_by_pixels")),
            "reviewer_counts": dict(Counter(len(row.get("reviewers") or []) for row in members)),
            "collector_quality_flags": dict(
                Counter(flag for row in members for flag in (quality_flags.get(row["id"]) or row.get("quality_flags") or []))
            ),
        }

    resolution_all = Counter()
    for row in rows:
        probe = probes.get(row["id"], {})
        resolution_all[resolution_bucket(probe.get("width", 0), probe.get("height", 0))] += 1

    sizes = [probes.get(row["id"], {}) for row in rows]
    widths = [item.get("width", 0) for item in sizes]
    heights = [item.get("height", 0) for item in sizes]
    aspects = [item.get("aspect_ratio") for item in sizes if item.get("aspect_ratio")]

    manifest_mismatches = []
    for row in rows:
        probe = probes.get(row["id"], {})
        if not probe:
            manifest_mismatches.append({"id": row["id"], "reason": "image_missing"})
            continue
        if probe.get("width") != row.get("width") or probe.get("height") != row.get("height"):
            manifest_mismatches.append(
                {
                    "id": row["id"],
                    "reason": "dimension_mismatch",
                    "manifest": [row.get("width"), row.get("height")],
                    "actual": [probe.get("width"), probe.get("height")],
                }
            )
        elif probe.get("bytes") != row.get("bytes"):
            manifest_mismatches.append(
                {
                    "id": row["id"],
                    "reason": "size_mismatch",
                    "manifest": row.get("bytes"),
                    "actual": probe.get("bytes"),
                }
            )

    flag_counts = Counter(
        flag
        for row in rows
        for flag in (quality_flags.get(row["id"]) or row.get("quality_flags") or [])
    )

    licenses = Counter(row.get("license") or "(blank)" for row in rows)
    missing_license_url = sum(1 for row in rows if not row.get("license_url"))
    missing_description = sum(1 for row in rows if not row.get("description_url"))
    missing_author = sum(1 for row in rows if not row.get("author"))
    missing_attribution = sum(1 for row in rows if not row.get("attribution_required"))

    duplicate = duplicate_findings(rows, groups)

    #: Label-risk notes are qualitative. They describe known confusions and
    #: review depth; this function never re-labels a record.
    label_risk = {
        "single_reviewer_records": sum(1 for row in rows if len(row.get("reviewers") or []) < 2),
        "verified_by": dict(Counter(name for row in rows for name in (row.get("reviewers") or []))),
        "label_confidence": dict(Counter(row.get("label_confidence") for row in rows)),
        "review_status": dict(Counter(row.get("review_status") for row in rows)),
        "confusable_pairs": [
            ["siamese", "tonkinese"],
            ["siberian", "norwegian-forest-cat"],
            ["manx", "japanese-bobtail"],
        ],
        "note": (
            "Commons category membership is a weak label. Every row has one human "
            "approval; no pedigree or microchip evidence exists. Cross-breed "
            "confusions remain possible even for verified rows."
        ),
    }

    provenance = {
        "sources": dict(Counter(row.get("source") or "(blank)" for row in rows)),
        "licenses": dict(sorted(licenses.items())),
        "non_commercial_licenses": sorted(
            licence for licence in licenses if "NC" in licence or "ND" in licence
        ),
        "missing_license_url": missing_license_url,
        "missing_description_url": missing_description,
        "missing_author": missing_author,
        "attribution_not_required": missing_attribution,
        "distinct_authors": len({row.get("author") for row in rows if row.get("author")}),
        "note": (
            "All rows are Wikimedia Commons files with a description page and a "
            "named author. license_url is not stored by the collector, so the "
            "licence string is the recorded evidence; verify at the description "
            "page before redistribution."
        ),
    }

    return {
        "freeze_version": freeze_version,
        "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "total_records": len(rows),
        "class_imbalance": class_imbalance(rows),
        "per_breed": per_breed,
        "resolution": {
            "buckets": dict(sorted(resolution_all.items())),
            "width_min": min(widths) if widths else 0,
            "width_max": max(widths) if widths else 0,
            "height_min": min(heights) if heights else 0,
            "height_max": max(heights) if heights else 0,
            "aspect_ratio_min": round(min(aspects), 3) if aspects else None,
            "aspect_ratio_max": round(max(aspects), 3) if aspects else None,
            "below_400_short_side": sum(
                1 for item in sizes if min(item.get("width", 0), item.get("height", 0)) < 400
            ),
        },
        "duplicates": duplicate,
        "quality": {
            "collector_flags": dict(flag_counts),
            "greyscale_by_pixels": sum(1 for item in sizes if item.get("greyscale_by_pixels")),
            "smallest_file_bytes": min((item.get("bytes", 0) for item in sizes), default=0),
            "largest_file_bytes": max((item.get("bytes", 0) for item in sizes), default=0),
            "manifest_mismatches": manifest_mismatches,
        },
        "labels": label_risk,
        "provenance": provenance,
        "limitations": [
            "Five breeds only; all other CFA breeds are absent.",
            "One human reviewer per row; no inter-reviewer agreement estimate.",
            "The label is Commons category membership plus a visual review, not pedigree.",
            "individual_id coverage is partial (evidence-backed series only); remaining same-cat grouping is inferred from hashes, pHash, title and author.",
            "Scores from the production breed classifier are uncalibrated softmax values.",
        ],
    }


# ---------------------------------------------------------------------------
# Split feasibility
# ---------------------------------------------------------------------------


def grouped_folds(
    groups: Sequence[Dict[str, Any]],
    *,
    n_splits: int = 5,
    seed: int = 20261114,
) -> List[List[Dict[str, Any]]]:
    """Assign whole groups to folds, balancing breeds round-robin.

    Deterministic for a given seed. Tiny classes may end up absent from one
    fold; the caller must compute metrics over the classes present in that
    fold rather than pretending the missing class scored zero.
    """
    import random

    folds: List[List[Dict[str, Any]]] = [[] for _ in range(n_splits)]
    by_breed: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
    for group in groups:
        by_breed[group["breed_ids"][0]].append(group)
    for breed in sorted(by_breed):
        items = list(by_breed[breed])
        random.Random(f"{seed}:{breed}").shuffle(items)
        for group in items:
            index = min(
                range(n_splits),
                key=lambda fold: (
                    sum(1 for item in folds[fold] if breed in item["breed_ids"]),
                    len(folds[fold]),
                ),
            )
            folds[index].append(group)
    return folds


def split_feasibility(
    records: Sequence[Dict[str, Any]],
    groups: Sequence[Dict[str, Any]],
    *,
    min_test_groups_per_breed: int = MIN_TEST_GROUPS_PER_BREED,
    min_val_groups_per_breed: int = MIN_VAL_GROUPS_PER_BREED,
) -> Dict[str, Any]:
    """Decide whether a group-disjoint train/val/test split is honest.

    Groups are atomic. A split is feasible only when *every* breed can supply
    the minimum number of test groups and validation groups while leaving at
    least one training group. Anything smaller is reported as infeasible
    instead of being dressed up as a test set.
    """
    rows = list(records)
    breeds = sorted({row["breed_id"] for row in rows})
    groups_by_breed: Dict[str, List[Dict[str, Any]]] = {}
    for breed in breeds:
        groups_by_breed[breed] = [
            group for group in groups if breed in group["breed_ids"]
        ]

    per_breed: Dict[str, Any] = {}
    bottlenecks: List[str] = []
    feasible = True
    for breed in breeds:
        breed_groups = groups_by_breed[breed]
        # Groups that mix breeds cannot be assigned to a single breed's split
        # without leaking; count them as blockers.
        mixed = [group for group in breed_groups if group["mixed_breed"]]
        available = len(breed_groups) - len(mixed)
        needed = min_test_groups_per_breed + min_val_groups_per_breed + 1
        ok = available >= needed
        if not ok:
            feasible = False
            bottlenecks.append(breed)
        per_breed[breed] = {
            "images": sum(1 for row in rows if row["breed_id"] == breed),
            "groups": len(breed_groups),
            "groups_available_after_mixed": available,
            "mixed_breed_groups": len(mixed),
            "test_groups_possible": min(available, MIN_TEST_GROUPS_PER_BREED),
            "val_groups_possible": min(available, MIN_VAL_GROUPS_PER_BREED),
            "required_groups": needed,
            "feasible": ok,
            "max_test_fraction_of_groups": round(available / len(breed_groups), 3) if breed_groups else 0.0,
        }

    total_groups = len(groups)
    return {
        "feasible": feasible,
        "rules": {
            "atomic_unit": "image group (exact + pHash <= 10 + same title/author)",
            "min_test_groups_per_breed": min_test_groups_per_breed,
            "min_val_groups_per_breed": min_val_groups_per_breed,
            "min_train_groups_per_breed": 1,
            "note": (
                "A test set smaller than five images per breed cannot estimate a "
                "per-breed rate with useful precision, so it is not created."
            ),
        },
        "per_breed": per_breed,
        "bottleneck_breeds": bottlenecks,
        "total_images": len(rows),
        "total_groups": total_groups,
        "singleton_groups": sum(1 for group in groups if group["size"] == 1),
        "alternative": {
            "recommended": "repeated grouped stratified cross-validation",
            "detail": (
                "Train and evaluate with 5-fold grouped cross-validation over the "
                "68 atomic groups, reporting mean and spread across folds. Keep no "
                "independent test set until at least 5 groups per breed exist "
                "outside training and validation."
            ),
            "minimum_external_holdout_per_breed": min_test_groups_per_breed,
            "additional_images_needed": {
                breed: max(
                    0,
                    (
                        min_test_groups_per_breed
                        + min_val_groups_per_breed
                        + 1
                    )
                    - per_breed[breed]["groups_available_after_mixed"],
                )
                for breed in breeds
            },
        },
    }


# ---------------------------------------------------------------------------
# Metrics
# ---------------------------------------------------------------------------


def classification_metrics(
    y_true: Sequence[str],
    y_pred: Sequence[Optional[str]],
    labels: Sequence[str],
    *,
    other_label: str = "__other__",
) -> Dict[str, Any]:
    """Accuracy, per-label precision/recall/F1, macro F1 and a confusion matrix.

    ``None`` in ``y_pred`` means the system abstained. A prediction outside
    ``labels`` is counted in the ``other_label`` bucket (a real but out-of-scope
    class), separate from abstention. Both count as errors for recall and
    accuracy, and neither is treated as a study label.
    """
    if len(y_true) != len(y_pred):
        raise ValueError("y_true and y_pred must have the same length")
    label_list = list(labels)
    unknown = sorted(set(y_true) - set(label_list))
    if unknown:
        raise ValueError(f"y_true contains labels outside the label list: {unknown}")

    confusion: Dict[str, Dict[str, int]] = {
        label: {other: 0 for other in label_list + [other_label, "__abstain__"]}
        for label in label_list
    }
    for truth, prediction in zip(y_true, y_pred):
        if prediction is None:
            key = "__abstain__"
        elif prediction in label_list:
            key = prediction
        else:
            key = other_label
        confusion[truth][key] += 1

    per_label: Dict[str, Any] = {}
    f1_values = []
    for label in label_list:
        true_positive = confusion[label][label]
        support = sum(confusion[label].values())
        predicted = sum(confusion[other][label] for other in label_list)
        false_positive = predicted - true_positive
        false_negative = support - true_positive
        precision = true_positive / predicted if predicted else 0.0
        recall = true_positive / support if support else 0.0
        f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
        f1_values.append(f1)
        per_label[label] = {
            "support": support,
            "predicted": predicted,
            "true_positive": true_positive,
            "false_positive": false_positive,
            "false_negative": false_negative,
            "precision": round(precision, 4),
            "recall": round(recall, 4),
            "f1": round(f1, 4),
        }

    correct = sum(1 for truth, prediction in zip(y_true, y_pred) if truth == prediction)
    abstentions = sum(1 for prediction in y_pred if prediction is None)
    return {
        "n": len(y_true),
        "correct": correct,
        "accuracy": round(correct / len(y_true), 4) if y_true else 0.0,
        "abstentions": abstentions,
        "abstention_rate": round(abstentions / len(y_true), 4) if y_true else 0.0,
        "macro_f1": round(sum(f1_values) / len(f1_values), 4) if f1_values else 0.0,
        "per_label": per_label,
        "confusion": confusion,
    }


def score_histogram(values: Sequence[float], *, bins: int = 10) -> Dict[str, Any]:
    """Fixed-width histogram plus summary statistics for confidence scores."""
    numbers = [float(value) for value in values]
    edges = [round(i / bins, 2) for i in range(bins + 1)]
    counts = [0] * bins
    for value in numbers:
        index = min(bins - 1, max(0, int(value * bins)))
        counts[index] += 1
    ordered = sorted(numbers)
    return {
        "bins": counts,
        "edges": edges,
        "min": round(ordered[0], 4) if ordered else None,
        "max": round(ordered[-1], 4) if ordered else None,
        "mean": round(sum(ordered) / len(ordered), 4) if ordered else None,
        "median": round(ordered[len(ordered) // 2], 4) if ordered else None,
    }


# ---------------------------------------------------------------------------
# Freeze / verify
# ---------------------------------------------------------------------------


def freeze_dataset(
    source_root: Path,
    destination_root: Path,
    *,
    version: str = DEFAULT_FREEZE_VERSION,
    eligible_rows: Sequence[Dict[str, Any]],
    reviews: Sequence[Dict[str, Any]],
    asset_types: Sequence[Dict[str, Any]],
    quality_audit: Optional[Dict[str, Any]] = None,
    source_manifest_path: Optional[Path] = None,
    partition: Optional[str] = None,
) -> Dict[str, Any]:
    """Copy eligible rows and their images into a new, immutable snapshot.

    Refuses to reuse an existing destination. The snapshot keeps the original
    relative image paths so the copied manifest row still resolves inside the
    freeze. ``checksums.sha256`` is the integrity contract verified later.
    """
    destination_root = Path(destination_root)
    if destination_root.exists():
        raise FileExistsError(f"freeze destination already exists: {destination_root}")

    rows = sorted(eligible_rows, key=lambda row: (row["breed_id"], row["id"]))
    ids = {row["id"] for row in rows}
    if not rows:
        raise ValueError("no eligible rows to freeze")

    destination_root.mkdir(parents=True)
    write_jsonl(destination_root / "manifest.jsonl", rows)
    write_jsonl(
        destination_root / "reviews.jsonl",
        [row for row in reviews if row.get("image_id") in ids],
    )
    write_jsonl(
        destination_root / "asset_types.jsonl",
        [row for row in asset_types if row.get("image_id") in ids],
    )

    checksum_lines: List[str] = []
    for row in rows:
        source = Path(source_root) / row["file"]
        if not source.exists():
            raise FileNotFoundError(f"image missing for {row['id']}: {source}")
        destination = destination_root / row["file"]
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, destination)
        checksums = sha256_file(destination)
        if checksums != row.get("sha256"):
            raise ValueError(
                f"image hash mismatch while freezing {row['id']}: "
                f"manifest={row.get('sha256')} file={checksums}"
            )
        checksum_lines.append(f"{checksums}  {row['file']}")
    (destination_root / "checksums.sha256").write_text(
        "\n".join(sorted(checksum_lines)) + "\n", encoding="utf-8"
    )

    provenance = {
        row["id"]: {
            "breed_id": row.get("breed_id"),
            "title": row.get("title"),
            "source": row.get("source"),
            "description_url": row.get("description_url"),
            "author": row.get("author"),
            "license": row.get("license"),
            "license_url": row.get("license_url"),
            "attribution_required": row.get("attribution_required"),
            "collected_at": row.get("collected_at"),
            "category_hint": row.get("category_hint"),
        }
        for row in rows
    }
    (destination_root / "provenance.json").write_text(
        json.dumps(provenance, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )

    reviews_by_id: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
    for review in reviews:
        reviews_by_id[review.get("image_id")].append(review)
    assets_by_id: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
    for entry in asset_types:
        assets_by_id[entry.get("image_id")].append(entry)
    flags_by_id = {
        item.get("id"): item.get("flags") or []
        for item in (quality_audit or {}).get("items", [])
        if item.get("id")
    }

    evidence = {
        row["id"]: {
            "breed_id": row.get("breed_id"),
            "label_confidence": row.get("label_confidence"),
            "review_status": row.get("review_status"),
            "reviewers": row.get("reviewers") or [],
            "review_decisions": reviews_by_id.get(row["id"], []),
            "asset_type": row.get("asset_type"),
            "asset_classifications": assets_by_id.get(row["id"], []),
            "training_eligible": row.get("training_eligible"),
            "collector_quality_flags": row.get("quality_flags") or [],
            "scan_quality_flags": flags_by_id.get(row["id"], []),
            "evidence_sources": ["human_review", "asset_classification", "collector_metadata"],
        }
        for row in rows
    }
    (destination_root / "identification_evidence.json").write_text(
        json.dumps(evidence, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )

    if quality_audit is not None:
        (destination_root / "quality_audit_snapshot.json").write_text(
            json.dumps(quality_audit, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
        )

    source_hashes: Dict[str, str] = {}
    for name in ("manifest.jsonl", "reviews.jsonl", "asset_types.jsonl", "quality_audit.json"):
        candidate = Path(source_root) / name
        if candidate.exists():
            source_hashes[name] = sha256_file(candidate)

    by_breed = Counter(row["breed_id"] for row in rows)
    dataset_version = {
        "version": version,
        "created_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "frozen_from": str(source_root).replace("\\", "/"),
        "eligible_rule": "training_eligibility(asset_type, review_status) is true",
        "partition": partition or "all",
        "record_count": len(rows),
        "by_breed": dict(sorted(by_breed.items())),
        "source_file_sha256": source_hashes,
        "image_checksums": "checksums.sha256",
        "schema_files": {
            "manifest": "manifest.jsonl",
            "reviews": "reviews.jsonl",
            "asset_types": "asset_types.jsonl",
            "provenance": "provenance.json",
            "identification_evidence": "identification_evidence.json",
        },
        "notes": (
            "Immutable audit snapshot. The source dataset continues to evolve; "
            "this directory is never updated in place. Re-run the freeze script "
            "with a new version string to snapshot a later state."
        ),
    }
    (destination_root / "dataset_version.json").write_text(
        json.dumps(dataset_version, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )

    limitations = f"""# Frozen dataset {version}

Read-only snapshot of **{len(rows)} training-eligible images** (partition:
{partition or 'all'}), created
{dataset_version['created_at']}.

| Breed | Images |
|---|---:|
""" + "".join(f"| {breed} | {count} |\n" for breed, count in sorted(by_breed.items())) + f"""

## What is frozen

- `manifest.jsonl` — the eligible rows exactly as they were at freeze time.
- `reviews.jsonl` / `asset_types.jsonl` — every decision touching those rows.
- `provenance.json` — source page, author, licence and attribution per image.
- `identification_evidence.json` — review decisions, asset classifications and
  quality flags behind each label.
- `images/` — byte-identical copies; `checksums.sha256` is the integrity contract.

## Limitations

- Five breeds only; no other CFA breed is represented.
- Each row has one human approval. There is no inter-reviewer agreement and no
  pedigree evidence; Commons category membership is a weak label.
- `individual_id` coverage is partial: only evidence-backed same-cat series
  carry IDs (see `specimen_assignments.jsonl`). Other same-cat groups are
  inferred from SHA-256, pHash distance and title/author, and may miss
  different photos of one cat.
- The snapshot is small (imbalance {class_imbalance(rows)['imbalance_ratio']}x) and
  cannot support an independent per-breed test set.
- The production breed classifier's scores are uncalibrated softmax values.

Verify integrity with:

```
backend\\.venv\\Scripts\\python.exe backend\\scripts\\freeze_breed_dataset.py --verify --version {version}
```
"""
    (destination_root / "LIMITATIONS.md").write_text(limitations, encoding="utf-8")

    return {
        "version": version,
        "destination": str(destination_root),
        "record_count": len(rows),
        "by_breed": dict(sorted(by_breed.items())),
        "created_at": dataset_version["created_at"],
    }


def verify_freeze(destination_root: Path) -> Dict[str, Any]:
    """Recompute every frozen hash and compare it with the recorded contract."""
    destination_root = Path(destination_root)
    version_path = destination_root / "dataset_version.json"
    if not version_path.exists():
        raise FileNotFoundError(f"not a frozen dataset: {destination_root}")
    version = json.loads(version_path.read_text(encoding="utf-8"))
    checksum_path = destination_root / "checksums.sha256"
    expected: Dict[str, str] = {}
    for line in checksum_path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        digest, relative = line.split("  ", 1)
        expected[relative] = digest

    mismatches: List[Dict[str, str]] = []
    missing: List[str] = []
    for relative, digest in expected.items():
        path = destination_root / relative
        if not path.exists():
            missing.append(relative)
            continue
        actual = sha256_file(path)
        if actual != digest:
            mismatches.append({"file": relative, "expected": digest, "actual": actual})

    manifest = read_jsonl(destination_root / "manifest.jsonl")
    manifest_issues = []
    for row in manifest:
        path = destination_root / row["file"]
        if not path.exists():
            manifest_issues.append({"id": row["id"], "reason": "missing"})
        elif sha256_file(path) != row.get("sha256"):
            manifest_issues.append({"id": row["id"], "reason": "hash_mismatch"})

    return {
        "version": version.get("version"),
        "ok": not mismatches and not missing and not manifest_issues,
        "checked": len(expected),
        "records": len(manifest),
        "mismatches": mismatches,
        "missing": missing,
        "manifest_issues": manifest_issues,
    }
