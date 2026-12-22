#!/usr/bin/env python
"""Audit a frozen breed dataset and test whether a leakage-safe split exists.

Phase 2 (data audit) and Phase 3 (split feasibility) of the training-readiness
review. Reads a frozen snapshot, never the evolving source pool, and only
writes the two regenerable reports inside that snapshot.

Usage
-----
    backend\\.venv\\Scripts\\python.exe backend\\scripts\\audit_breed_training.py
    backend\\.venv\\Scripts\\python.exe backend\\scripts\\audit_breed_training.py --version breed-v1-freeze-2026-11-14

No images or review decisions are modified.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from backend.app.services.license_exclusions import filter_license_excluded  # noqa: E402
from backend.app.services.breed_training_audit import (  # noqa: E402
    DEFAULT_FREEZE_VERSION,
    build_audit,
    build_image_groups,
    image_probe,
    read_jsonl,
    split_feasibility,
)

FROZEN_ROOT = REPO / "backend" / "datasets" / "frozen"


def run(frozen_root: Path) -> dict:
    manifest_path = frozen_root / "manifest.jsonl"
    if not manifest_path.exists():
        raise FileNotFoundError(f"no frozen manifest at {manifest_path}")
    rows = filter_license_excluded(read_jsonl(manifest_path))
    quality_snapshot = frozen_root / "quality_audit_snapshot.json"
    flags: dict[str, list[str]] = {}
    if quality_snapshot.exists():
        payload = json.loads(quality_snapshot.read_text(encoding="utf-8"))
        flags = {
            item["id"]: item.get("flags") or []
            for item in payload.get("items", [])
            if item.get("id")
        }

    probes = {}
    for row in rows:
        path = frozen_root / row["file"]
        probes[row["id"]] = image_probe(path)

    groups = build_image_groups(rows)
    version_path = frozen_root / "dataset_version.json"
    version = ""
    if version_path.exists():
        version = json.loads(version_path.read_text(encoding="utf-8")).get("version", "")

    audit = build_audit(
        rows,
        probes,
        groups=groups,
        quality_flags=flags,
        freeze_version=version,
    )
    feasibility = split_feasibility(rows, groups)

    id_to_group = {
        image_id: group["group_id"]
        for group in groups
        for image_id in group["ids"]
    }
    feasibility["id_to_group"] = id_to_group
    feasibility["groups"] = groups

    (frozen_root / "audit.json").write_text(
        json.dumps(audit, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    (frozen_root / "split_feasibility.json").write_text(
        json.dumps(feasibility, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    return {"audit": audit, "feasibility": feasibility}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--version", default=DEFAULT_FREEZE_VERSION)
    parser.add_argument("--frozen-root", type=Path, default=None)
    parser.add_argument("--json", action="store_true", help="print the full audit")
    args = parser.parse_args(argv)

    frozen_root = args.frozen_root or (FROZEN_ROOT / args.version)
    result = run(frozen_root)
    audit = result["audit"]
    feasibility = result["feasibility"]

    if args.json:
        print(json.dumps(result, indent=2, ensure_ascii=False))
        return 0

    imbalance = audit["class_imbalance"]
    print(f"freeze {audit['freeze_version']}: {audit['total_records']} records")
    print(f"  breeds: {imbalance['counts']} (imbalance {imbalance['imbalance_ratio']}x)")
    print(
        "  exact duplicate rows: "
        f"{audit['duplicates']['exact_duplicate_rows']}; "
        f"near-duplicate groups: {len(audit['duplicates']['groups'])}; "
        f"atomic groups: {audit['duplicates']['group_count']}"
    )
    print(f"  resolution: {audit['resolution']['buckets']}")
    print(
        "  quality: "
        f"greyscale={audit['quality']['greyscale_by_pixels']}, "
        f"collector_flags={audit['quality']['collector_flags']}"
    )
    print(
        "  provenance: "
        f"sources={audit['provenance']['sources']}, "
        f"licences={len(audit['provenance']['licenses'])}, "
        f"license_url_missing={audit['provenance']['missing_license_url']}"
    )
    print(f"  split feasible: {feasibility['feasible']} "
          f"(bottlenecks: {', '.join(feasibility['bottleneck_breeds']) or 'none'})")
    for breed, row in feasibility["per_breed"].items():
        print(
            f"    {breed:22} images={row['images']:2} groups={row['groups']:2} "
            f"needed={row['required_groups']} feasible={row['feasible']}"
        )
    print(f"  reports: {frozen_root / 'audit.json'}")
    print(f"           {frozen_root / 'split_feasibility.json'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
