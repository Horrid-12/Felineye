#!/usr/bin/env python
"""Audit Dataset v3: diversity, independent test protection, collection gaps.

Read-only. It never reviews, moves, promotes or trains anything, and it never
writes into a dataset root. Exit code 1 (with ``--check``) means a real
independence violation, not merely a thin breed.

Usage (repo root)::

    backend\\.venv\\Scripts\\python.exe backend\\scripts\\audit_breed_v3.py
    backend\\.venv\\Scripts\\python.exe backend\\scripts\\audit_breed_v3.py --check --json-out report.json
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
from backend.app.services.breed_v3 import (  # noqa: E402
    TARGET_BREEDER_IMAGES, TARGET_INDEPENDENT_TEST_GROUPS,
    dataset_v3_report, split_overlaps,
)
from backend.app.services.breeder_collection import eligible_manifest_rows  # noqa: E402

FROZEN = REPO / "backend" / "datasets" / "frozen"
DEFAULT_TRAIN = REPO / "backend" / "datasets" / "breed-v1"
DEFAULT_VAL = FROZEN / "breed-v2-val-freeze-2026-12-07"
DEFAULT_TEST = FROZEN / "breed-v2-test-freeze-2026-12-07"


def _display(path: Path) -> str:
    try:
        return path.resolve().relative_to(REPO).as_posix()
    except ValueError:
        return str(path)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--train-root", type=Path, default=DEFAULT_TRAIN)
    parser.add_argument("--val-root", type=Path, default=DEFAULT_VAL)
    parser.add_argument("--test-root", type=Path, default=DEFAULT_TEST)
    parser.add_argument("--breeder-target", type=int, default=TARGET_BREEDER_IMAGES)
    parser.add_argument("--min-test-groups", type=int, default=5)
    parser.add_argument("--target-test-groups", type=int, default=TARGET_INDEPENDENT_TEST_GROUPS)
    parser.add_argument("--json-out", type=Path, default=None)
    parser.add_argument("--check", action="store_true",
                        help="exit 1 on test/pool leakage (thin breeds only warn)")
    args = parser.parse_args(argv)

    train = eligible_manifest_rows(args.train_root)
    validation = eligible_manifest_rows(args.val_root)
    test = eligible_manifest_rows(args.test_root)
    all_test = load_manifest(args.test_root / "manifest.jsonl")
    report = dataset_v3_report(
        train, validation, test,
        breeder_target=args.breeder_target,
    )
    # Re-run the coverage with the requested group floors.
    from backend.app.services.breed_v3 import independent_test_coverage
    coverage = independent_test_coverage(
        [*train, *validation], test,
        min_groups=args.min_test_groups,
        target_groups=args.target_test_groups,
    )
    report["test_coverage"] = coverage
    report["all_test_rows_vs_pool"] = split_overlaps([*train, *validation], all_test)
    report["roots"] = {
        "train": _display(args.train_root),
        "validation": _display(args.val_root),
        "test": _display(args.test_root),
    }
    report["eligible"] = {
        "train": len(train), "validation": len(validation), "test": len(test),
        "test_all_rows": len(all_test),
    }

    if args.json_out:
        args.json_out.parent.mkdir(parents=True, exist_ok=True)
        args.json_out.write_text(json.dumps(report, indent=2), encoding="utf-8")

    print(f"train={len(train)} val={len(validation)} test={len(test)} "
          f"(test manifest {len(all_test)})")
    for breed, row in coverage["per_breed"].items():
        print(f"  {breed:24s} pool={row['training_images']:3d}/{row['training_author_groups']:2d}g "
              f"test={row['test_images']:2d}/{row['test_author_groups']:2d}g "
              f"{row['status']:12s} independent={row['independent']}")
    for breed, row in report["per_breed"].items():
        training = row["training"]
        print(f"  diversity {breed:24s} individuals={training['unique_individuals']:2d} "
              f"max/specimen={training['images_per_individual_max']:2d} "
              f"authors={training['unique_authors']:2d} catteries={training['unique_catteries']:2d}")

    leakage = (
        not coverage["all_independent"]
        or not report["all_test_rows_vs_pool"]["clean"]
    )
    if leakage:
        print("[FAIL] independent-test leakage detected")
        print(json.dumps({
            "per_breed": {
                breed: row["overlaps"]
                for breed, row in coverage["per_breed"].items() if not row["independent"]
            },
            "all_test_rows_vs_pool": report["all_test_rows_vs_pool"]["overlaps"],
        }, indent=2))
    if coverage["breeds_below_minimum"]:
        print(f"[WARN] below {args.min_test_groups} test groups: "
              f"{', '.join(coverage['breeds_below_minimum'])}")
    return 1 if (args.check and leakage) else 0


if __name__ == "__main__":
    raise SystemExit(main())
