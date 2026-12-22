"""Permanent licence exclusions for breed dataset rows.

The registry ``backend/app/data/license_exclusions.json`` lists rows whose
upstream source licence is not open even though the stored (Openverse) licence
said it was. Matching is by ``sha256``, then ``external_id``, then ``id`` so it
survives metadata edits and also covers copies in frozen snapshots.

An exclusion is not a review decision: it never rewrites ``reviews.jsonl`` or a
frozen manifest. It makes the row ineligible for training, freezing, export and
evaluation regardless of a human approval recorded earlier.
"""
from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path
from typing import Any, Dict, Mapping, Optional

EXCLUSION_REASON_LICENSE = "license_not_open"
REGISTRY_PATH = Path(__file__).resolve().parents[1] / "data" / "license_exclusions.json"


@lru_cache(maxsize=4)
def _load_cached(path: str, mtime_ns: int) -> Dict[str, Any]:
    del mtime_ns  # cache key only
    return json.loads(Path(path).read_text(encoding="utf-8"))


def load_license_exclusions(path: Optional[Path] = None) -> Dict[str, Any]:
    """Load the registry (cached until the file's mtime changes)."""
    target = Path(path) if path is not None else REGISTRY_PATH
    stat = target.stat()
    return _load_cached(str(target), stat.st_mtime_ns)


def _entry_matches(entry: Mapping[str, Any], row: Mapping[str, Any]) -> bool:
    sha = str(row.get("sha256") or "").strip().lower()
    if sha and sha == str(entry.get("sha256") or "").strip().lower():
        return True
    external_id = str(row.get("external_id") or "").strip()
    if external_id and external_id == str(entry.get("external_id") or "").strip():
        return True
    row_id = str(row.get("id") or "").strip()
    if not row_id:
        return False
    return row_id in {
        str(entry.get("id") or "").strip(),
        str(entry.get("sha256") or "").strip(),
    }


def license_exclusion_for(
    row: Mapping[str, Any],
    exclusions: Optional[Mapping[str, Any]] = None,
) -> Optional[Dict[str, Any]]:
    """Return the registry entry excluding ``row``, or ``None``."""
    data = exclusions if exclusions is not None else load_license_exclusions()
    for entry in data.get("entries", []):
        if isinstance(entry, Mapping) and _entry_matches(entry, row):
            return dict(entry)
    return None


def is_license_excluded(
    row: Mapping[str, Any],
    exclusions: Optional[Mapping[str, Any]] = None,
) -> bool:
    return license_exclusion_for(row, exclusions) is not None


def filter_license_excluded(
    rows: Iterable[Mapping[str, Any]],
    exclusions: Optional[Mapping[str, Any]] = None,
) -> list:
    """Drop rows covered by the registry; load the registry once per call."""
    data = exclusions if exclusions is not None else load_license_exclusions()
    return [row for row in rows if license_exclusion_for(row, data) is None]
