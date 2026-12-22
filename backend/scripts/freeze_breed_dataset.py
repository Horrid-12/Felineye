#!/usr/bin/env python
"""Freeze the current training-eligible breed dataset into a read-only snapshot.

The source dataset keeps evolving (new candidates, new reviews), so an audit
needs a fixed, hash-verifiable version to point at. This script copies the
rows that satisfy the existing eligibility rule, their review/asset trails,
provenance and byte-identical images into a new directory and refuses to reuse
an existing destination.

Usage
-----
    backend\\.venv\\Scripts\\python.exe backend\\scripts\\freeze_breed_dataset.py
    backend\\.venv\\Scripts\\python.exe backend\\scripts\\freeze_breed_dataset.py --verify
    backend\\.venv\\Scripts\\python.exe backend\\scripts\\freeze_breed_dataset.py --version breed-v2-freeze-2026-12-01

No production model, inference route, XP or discovery code is touched.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from backend.app.services.breed_review import image_status, training_eligibility  # noqa: E402
from backend.app.services.license_exclusions import (  # noqa: E402
    EXCLUSION_REASON_LICENSE,
    is_license_excluded,
)
from backend.app.services.breed_training_audit import (  # noqa: E402
    DEFAULT_FREEZE_VERSION,
    freeze_dataset,
    read_jsonl,
    verify_freeze,
)
from backend.app.services.breed_v3 import is_test_protected  # noqa: E402

DEFAULT_SOURCE = REPO / "backend" / "datasets" / "breed-v1"
DEFAULT_FROZEN_ROOT = REPO / "backend" / "datasets" / "frozen"


def freeze(source_root: Path, destination_root: Path, version: str,
           partition: str | None = None) -> dict:
    manifest = read_jsonl(source_root / "manifest.jsonl")
    reviews = read_jsonl(source_root / "reviews.jsonl")
    asset_types = read_jsonl(source_root / "asset_types.jsonl")
    quality_audit = None
    quality_path = source_root / "quality_audit.json"
    if quality_path.exists():
        quality_audit = json.loads(quality_path.read_text(encoding="utf-8"))

    protected = [row for row in manifest if is_test_protected(row)]
    if partition in (None, "train", "val") and protected:
        raise ValueError(
            f"{len(protected)} independent-test row(s) are present; refusing to "
            "freeze them into a training snapshot. Freeze the lockbox with "
            "--partition test."
        )
    if partition == "test":
        unmarked = [row for row in manifest if row.get("partition") == "test"
                    and not is_test_protected(row)]
        if unmarked:
            raise ValueError(
                f"{len(unmarked)} partition=test row(s) lack lockbox markers: "
                f"{[row['id'] for row in unmarked[:5]]}"
            )

    eligible = []
    excluded = []
    for row in manifest:
        if is_license_excluded(row):
            # Permanent source-licence exclusion, even if a human approved it.
            excluded.append({"id": row["id"], "reason": EXCLUSION_REASON_LICENSE})
            continue
        if str(row.get("breed_identification_status") or "").lower() == "ambiguous":
            excluded.append({"id": row["id"], "reason": "ambiguous_breed_identification"})
            continue
        status = image_status(reviews, row["id"])
        allowed, reason = training_eligibility(row.get("asset_type", "unknown"), status)
        if not allowed:
            excluded.append({"id": row["id"], "reason": reason or "not_eligible"})
            continue
        if partition and row.get("partition") != partition:
            excluded.append({"id": row["id"], "reason": "partition_mismatch"})
            continue
        if not row.get("training_eligible"):
            raise ValueError(
                f"{row['id']} is eligible under the current rule but the manifest "
                "still says training_eligible=false; regenerate the manifest first"
            )
        if status != row.get("review_status"):
            raise ValueError(
                f"{row['id']} review_status drifted: manifest={row.get('review_status')} "
                f"live={status}"
            )
        eligible.append(row)

    report = freeze_dataset(
        source_root,
        destination_root,
        version=version,
        eligible_rows=eligible,
        reviews=reviews,
        asset_types=asset_types,
        quality_audit=quality_audit,
        source_manifest_path=source_root / "manifest.jsonl",
        partition=partition,
    )
    report["excluded_count"] = len(excluded)
    return report


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=DEFAULT_SOURCE)
    parser.add_argument("--version", default=DEFAULT_FREEZE_VERSION)
    parser.add_argument("--destination", type=Path, default=None)
    parser.add_argument("--partition", choices=["all", "train", "val", "test"], default="all",
                        help="only freeze manifest rows whose partition matches (default all)")
    parser.add_argument("--verify", action="store_true", help="verify an existing freeze instead of creating one")
    parser.add_argument("--json", action="store_true", help="print the full report as JSON")
    args = parser.parse_args(argv)

    destination = args.destination or (DEFAULT_FROZEN_ROOT / args.version)
    if args.verify:
        report = verify_freeze(destination)
        print(json.dumps(report, indent=2) if args.json else (
            f"freeze {report['version']}: {'OK' if report['ok'] else 'FAILED'} "
            f"({report['checked']} images / {report['records']} records)"
        ))
        return 0 if report["ok"] else 1

    report = freeze(
        args.source, destination, args.version,
        partition=None if args.partition == "all" else args.partition,
    )
    if args.json:
        print(json.dumps(report, indent=2))
    else:
        counts = ", ".join(f"{breed}={count}" for breed, count in report["by_breed"].items())
        print(f"froze {report['record_count']} records as {report['version']} -> {report['destination']}")
        print(f"  {counts}")
        print(f"  excluded by the eligibility rule: {report['excluded_count']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
