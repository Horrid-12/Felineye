#!/usr/bin/env python
"""Lock Dataset v2 train/val partitions in the breed-v1 pool (dry-run default)."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from backend.app.services.breed_v2_partition import (  # noqa: E402
    DEFAULT_VAL_FRACTION, PARTITION_SEED, apply_partition_assignments,
)

DEFAULT_ROOT = REPO / "backend/datasets/breed-v1"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=DEFAULT_ROOT)
    parser.add_argument("--seed", type=int, default=PARTITION_SEED)
    parser.add_argument("--val-fraction", type=float, default=DEFAULT_VAL_FRACTION)
    parser.add_argument("--apply", action="store_true")
    args = parser.parse_args(argv)
    result = apply_partition_assignments(
        args.root, seed=args.seed, val_fraction=args.val_fraction, apply=args.apply)
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
