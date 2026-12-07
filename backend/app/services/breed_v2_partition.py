"""Locked Dataset v2 train/val partitioning for the breed-v1 pool.

The partition is author-disjoint (``build_image_groups(group_by_author=True)``)
so calibration scores are out-of-author, and it is append-only once written:
re-running never moves an already-locked image. New test-lockbox rows live in
a separate dataset root and are never assigned here.
"""
from __future__ import annotations

import hashlib
import json
import math
import random
import time
from collections import Counter
from pathlib import Path
from typing import Any, Dict, List, Mapping, Sequence

from .breed_dataset import load_manifest
from .breed_training_audit import build_image_groups
from .breed_v3 import assert_rows_not_test

PARTITION_LOG = "v2_partition_assignments.jsonl"
PARTITION_SEED = 20261207
DEFAULT_VAL_FRACTION = 0.22


def _read_log(path: Path) -> List[Dict[str, Any]]:
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def locked_assignments(dataset_root: Path) -> Dict[str, str]:
    locked: Dict[str, str] = {}
    for row in _read_log(dataset_root / PARTITION_LOG):
        if row.get("image_id") and row.get("partition") in ("train", "val"):
            locked[str(row["image_id"])] = str(row["partition"])
    # Manifest values written by an earlier apply are locked too.
    manifest_path = dataset_root / "manifest.jsonl"
    if manifest_path.exists():
        for row in load_manifest(manifest_path):
            if row.get("partition") in ("train", "val"):
                locked.setdefault(str(row["id"]), str(row["partition"]))
    return locked


def plan_partitions(
    rows: Sequence[Mapping[str, Any]],
    locked: Mapping[str, str] | None = None,
    *,
    seed: int = PARTITION_SEED,
    val_fraction: float = DEFAULT_VAL_FRACTION,
) -> Dict[str, Any]:
    """Assign eligible rows to train/val whole author-groups at a time."""
    # The independent test lockbox is immutable: a test row that leaked into
    # this pool must stop the partition instead of being assigned train/val.
    assert_rows_not_test(rows, context="the train/val partition")
    locked = dict(locked or {})
    eligible = [r for r in rows if r.get("training_eligible")]
    eligible_ids = {str(r["id"]) for r in eligible}
    locked = {k: v for k, v in locked.items() if k in eligible_ids}
    groups = build_image_groups(list(eligible), group_by_author=True) if eligible else []

    assignments: Dict[str, str] = {}
    group_partition: Dict[str, str] = {}
    conflicts: List[str] = []
    for group in groups:
        wanted = {locked[i] for i in group["ids"] if i in locked}
        if len(wanted) > 1:
            conflicts.append(group["group_id"])
            continue
        if wanted:
            group_partition[group["group_id"]] = next(iter(wanted))
    if conflicts:
        raise ValueError(f"locked assignments split author groups: {conflicts[:5]}")

    per_breed: Dict[str, Any] = {}
    for breed in sorted({str(r.get("breed_id", "")) for r in eligible}):
        breed_groups = [
            g for g in groups
            if breed in g["breed_ids"] and not g["mixed_breed"]
            and g["group_id"] not in group_partition
        ]
        breed_rows = [r for r in eligible if r.get("breed_id") == breed]
        total_images = len(breed_rows)
        target_val_images = int(math.ceil(total_images * val_fraction))
        locked_val_images = sum(
            1 for r in breed_rows if locked.get(str(r["id"])) == "val")
        locked_val_groups = sum(
            1 for gid, part in group_partition.items()
            if part == "val"
            and any(breed in g["breed_ids"] for g in groups if g["group_id"] == gid)
        )
        ordered = sorted(
            breed_groups,
            key=lambda g: hashlib.sha256(
                f"{seed}:{breed}:{g['group_id']}".encode("utf-8")).hexdigest(),
        )
        random.Random(f"{seed}:{breed}").shuffle(ordered)
        val_images = locked_val_images
        val_groups = locked_val_groups
        locked_train_groups = sum(
            1 for gid, part in group_partition.items() if part == "train")
        # First pass: prefer groups that approach (not overshoot) the target,
        # so one dominant author cannot become the entire validation set.
        # Never consume the last available group: training must stay non-empty.
        for group in ordered:
            groups_left = len(ordered) - val_groups + locked_val_groups + locked_train_groups
            if groups_left <= 1:
                break
            if val_images >= target_val_images:
                break
            if val_images and val_images + group["size"] > target_val_images * 1.35:
                continue
            group_partition[group["group_id"]] = "val"
            val_images += group["size"]
            val_groups += 1
        # Guarantee a minimal validation signal when the pool allows it.
        remaining = [g for g in ordered if g["group_id"] not in group_partition]
        for group in sorted(remaining, key=lambda g: g["size"]):
            if val_groups >= 3 and val_images >= target_val_images:
                break
            if len(remaining) <= 1:
                break
            group_partition[group["group_id"]] = "val"
            val_images += group["size"]
            val_groups += 1
            remaining.remove(group)
        for group in ordered:
            group_partition.setdefault(group["group_id"], "train")

    for group in groups:
        part = group_partition.get(group["group_id"], "train")
        for image_id in group["ids"]:
            assignments[image_id] = part

    counts: Dict[str, Counter] = {}
    for row in eligible:
        breed = str(row.get("breed_id", ""))
        counts.setdefault(breed, Counter())[assignments[str(row["id"])]] += 1
    for breed, counter in counts.items():
        per_breed[breed] = {
            "breed_id": breed,
            "train_images": counter.get("train", 0),
            "val_images": counter.get("val", 0),
            "train_groups": sum(
                1 for g in groups
                if breed in g["breed_ids"] and not g["mixed_breed"]
                and assignments.get(g["ids"][0]) == "train"),
            "val_groups": sum(
                1 for g in groups
                if breed in g["breed_ids"] and not g["mixed_breed"]
                and assignments.get(g["ids"][0]) == "val"),
        }
    return {
        "assignments": assignments,
        "per_breed": per_breed,
        "seed": seed,
        "val_fraction": val_fraction,
        "atomic_unit": "author group (build_image_groups group_by_author=True)",
        "groups": len(groups),
        "locked_images": len(locked),
    }


def apply_partition_assignments(
    dataset_root: Path,
    *,
    seed: int = PARTITION_SEED,
    val_fraction: float = DEFAULT_VAL_FRACTION,
    apply: bool = False,
) -> Dict[str, Any]:
    """Lock train/val assignments (dry-run unless ``apply``)."""
    rows = load_manifest(dataset_root / "manifest.jsonl")
    locked = locked_assignments(dataset_root)
    plan = plan_partitions(rows, locked, seed=seed, val_fraction=val_fraction)
    changed = [
        {"image_id": image_id, "partition": part}
        for image_id, part in sorted(plan["assignments"].items())
        if locked.get(image_id) != part
    ]
    # A locked image must never move; plan_partitions honours locks, so any
    # mismatch here would be a bug rather than a re-plan.
    moved = [c for c in changed if c["image_id"] in locked]
    if moved:
        raise ValueError(f"partition plan would move locked images: {moved[:5]}")
    if apply and changed:
        stamp = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
        log_path = dataset_root / PARTITION_LOG
        with log_path.open("a", encoding="utf-8") as handle:
            for item in changed:
                handle.write(json.dumps({
                    **item,
                    "seed": seed,
                    "val_fraction": val_fraction,
                    "atomic_unit": plan["atomic_unit"],
                    "timestamp": stamp,
                }, ensure_ascii=True) + "\n")
        by_id = {row["id"]: row for row in rows}
        for item in changed:
            by_id[item["image_id"]]["partition"] = item["partition"]
        tmp = dataset_root / "manifest.jsonl.tmp"
        tmp.write_text(
            "".join(json.dumps(r, ensure_ascii=True) + "\n" for r in rows),
            encoding="utf-8",
        )
        tmp.replace(dataset_root / "manifest.jsonl")
    return {
        **plan,
        "changed": len(changed),
        "applied": bool(apply and changed),
        "items": changed,
    }
