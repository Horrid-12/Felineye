#!/usr/bin/env python
"""Assign evidence-backed specimen identities to breed-v1 rows.

Dry-run by default: prints the planned assignments and coverage. With
``--apply`` it appends to ``specimen_assignments.jsonl`` and updates the
manifest (individual/cattery IDs + evidence notes). It never guesses: rows
without multi-photo series or same-photo evidence stay explicitly unknown
and are listed in the report.

Usage (repo root):
    backend\\.venv\\Scripts\\python.exe backend\\scripts\\assign_specimen_ids.py --reviewer opencode
    backend\\.venv\\Scripts\\python.exe backend\\scripts\\assign_specimen_ids.py --reviewer opencode --apply
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from backend.app.services.breed_dataset import load_manifest  # noqa: E402
from backend.app.services.specimen_identity import (  # noqa: E402
    apply_assignments,
    author_holdout_feasibility,
    specimen_coverage,
    unknown_identity_rows,
)

ROOT = REPO / "backend/datasets/breed-v1"


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--reviewer", required=True, help="handle recorded in the audit log")
    ap.add_argument("--apply", action="store_true", help="write log + manifest (default: dry run)")
    args = ap.parse_args()

    rows = load_manifest(ROOT / "manifest.jsonl")
    before = specimen_coverage(rows)
    result = apply_assignments(ROOT, args.reviewer, apply=args.apply)
    print(f"matched={result['matched']} changed={result['changed']} "
          f"applied={result['applied']} reviewer={args.reviewer}")
    for item in result["items"]:
        print(f"  {item['breed_id']:22} {item['image_id'][:8]} "
              f"{item['individual_id'] or '-'} cattery={item['cattery_id'] or '-'}")

    rows = load_manifest(ROOT / "manifest.jsonl")
    coverage = specimen_coverage(rows)
    print(json.dumps(coverage, indent=2))
    print(json.dumps(author_holdout_feasibility(rows), indent=2))
    unknown = unknown_identity_rows(rows)
    by_breed: dict[str, int] = {}
    for row in unknown:
        by_breed[row["breed_id"]] = by_breed.get(row["breed_id"], 0) + 1
    print(f"unknown_identity_images={len(unknown)} by_breed={by_breed}")
    if not args.apply:
        print("dry run — re-run with --apply to record")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
