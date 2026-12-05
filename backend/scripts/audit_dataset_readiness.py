#!/usr/bin/env python
"""Dataset Readiness Audit + proposed (not frozen) Dataset v1 manifest.

Reads the live breed-v1 pool read-only and writes two regenerable artifacts:
``Documentation/Dataset-Readiness-Audit.md`` and
``backend/datasets/breed-v1/proposed-v1-freeze-manifest.json``.
It never freezes a snapshot, trains, or modifies source records.

Usage (repo root):
    backend\\.venv\\Scripts\\python.exe backend\\scripts\\audit_dataset_readiness.py
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from backend.app.services.breed_evidence import (  # noqa: E402
    PROPOSED_MANIFEST_NAME,
    build_readiness_report,
    proposed_freeze_manifest,
    render_markdown,
)

ROOT = REPO / "backend/datasets/breed-v1"
REPORT_PATH = REPO / "Documentation/Dataset-Readiness-Audit.md"


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    args = ap.parse_args()

    report = build_readiness_report(ROOT)
    proposal = proposed_freeze_manifest(ROOT)
    REPORT_PATH.write_text(render_markdown(report) + "\n", encoding="utf-8")
    (ROOT / PROPOSED_MANIFEST_NAME).write_text(
        json.dumps(proposal, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")

    print(f"verdict={report['verdict']}")
    print(f"blockers={report['blockers']}")
    for warning in report["warnings"]:
        print(f"warning: {warning}")
    print(f"report: {REPORT_PATH}")
    print(f"proposal: {ROOT / PROPOSED_MANIFEST_NAME} "
          f"({len(proposal['records'])} records, status={proposal['status']})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
