#!/usr/bin/env python
"""Licence-compliance sweep across every existing dataset root (read-only).

Checks stored licences against the upstream source: Wikimedia Commons metadata
for Commons rows, Openverse records plus the Flickr photo page for
Flickr-origin rows, and iNaturalist/GBIF records for wild staging rows. Results
are cached and written to a JSON artifact and a Markdown report; no dataset,
review log or frozen snapshot is modified.

Usage (repo root)::

    backend\\.venv\\Scripts\\python.exe backend\\scripts\\audit_dataset_licenses.py
    backend\\.venv\\Scripts\\python.exe backend\\scripts\\audit_dataset_licenses.py --check

``--check`` exits 1 when a source licence is non-open and the row is not
covered by the permanent licence-exclusion registry.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Iterable, List, Mapping, Optional

REPO = Path(__file__).resolve().parents[2]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from backend.app.services.license_audit import (  # noqa: E402
    NON_OPEN,
    OPEN,
    UNKNOWN,
    classify_license,
    commons_license_from_metadata,
    commons_title_from_url,
    flickr_license_from_html,
    flickr_license_name,
)
from backend.app.services.license_exclusions import (  # noqa: E402
    license_exclusion_for,
    load_license_exclusions,
)

USER_AGENT = "Felineye-Licence-Audit/1.0 (+dataset compliance sweep)"
COMMONS_API = "https://commons.wikimedia.org/w/api.php"
OPENVERSE_API = "https://api.openverse.org/v1/images/"
INAT_API = "https://api.inaturalist.org/v1/observations/"
GBIF_API = "https://api.gbif.org/v1/occurrence/"
DEFAULT_CACHE = Path(
    r"C:\Users\Swar\AppData\Local\Temp\opencode\felineye-license-audit-cache.json"
)
DEFAULT_JSON = REPO / "backend/experiments/license-audit-2026-12-22/license-audit.json"
DEFAULT_MD = REPO / "Documentation/Dataset-License-Audit.md"


def _jsonl(path: Path) -> List[Dict[str, Any]]:
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()
            if line.strip()]


def dataset_roots() -> Dict[str, Path]:
    roots: Dict[str, Path] = {}
    for name in ("breed-v1", "breed-v2-test", "wild-felid-staging"):
        root = REPO / "backend/datasets" / name
        if (root / "manifest.jsonl").exists():
            roots[name] = root
    frozen = REPO / "backend/datasets/frozen"
    if frozen.exists():
        for root in sorted(frozen.iterdir()):
            if (root / "manifest.jsonl").exists():
                roots[f"frozen/{root.name}"] = root
    return roots


class Cache:
    def __init__(self, path: Path, refresh: bool = False):
        self.path = path
        self.refresh = refresh
        self.data: Dict[str, Any] = {}
        if path.exists() and not refresh:
            try:
                self.data = json.loads(path.read_text(encoding="utf-8"))
            except json.JSONDecodeError:
                self.data = {}

    def get(self, key: str) -> Any:
        return None if self.refresh else self.data.get(key)

    def set(self, key: str, value: Any) -> Any:
        self.data[key] = value
        self.flush()
        return value

    def flush(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(json.dumps(self.data), encoding="utf-8")


def _request(url: str, *, timeout: int = 60,
             data: Optional[Mapping[str, Any]] = None) -> bytes:
    headers = {"User-Agent": USER_AGENT}
    if data is not None:
        body = urllib.parse.urlencode(data).encode("utf-8")
        request = urllib.request.Request(url, data=body, headers=headers)
    else:
        request = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(request, timeout=timeout) as response:  # noqa: S310
        return response.read()


def fetch_json(cache: Cache, url: str, *, label: str, pause: float = 1.0,
               post_data: Optional[Mapping[str, Any]] = None) -> Dict[str, Any]:
    cached = cache.get(label)
    if cached is not None:
        return cached
    last: Optional[Exception] = None
    for attempt in range(3):
        try:
            data = json.loads(_request(url, data=post_data).decode("utf-8"))
            time.sleep(pause)
            return cache.set(label, data)
        except urllib.error.HTTPError as exc:
            last = exc
            if exc.code == 429:
                time.sleep(5 * (attempt + 1))
                continue
            break
        except (urllib.error.URLError, TimeoutError) as exc:
            last = exc
            time.sleep(2 * (attempt + 1))
    result = {"_error": str(last)}
    return cache.set(label, result)


def fetch_text(cache: Cache, url: str) -> str:
    cached = cache.get("text:" + url)
    if cached is not None:
        return str(cached.get("text", "")) if isinstance(cached, dict) else str(cached)
    try:
        text = _request(url).decode("utf-8", errors="replace")
    except (urllib.error.URLError, urllib.error.HTTPError, TimeoutError):
        text = ""
    time.sleep(0.2)
    cache.set("text:" + url, {"text": text})
    return text


def openverse_record(cache: Cache, external_id: str) -> Dict[str, Any]:
    return fetch_json(cache, OPENVERSE_API + external_id,
                      label=f"openverse:{external_id}", pause=1.0)


def commons_metadata(cache: Cache, titles: Iterable[str]) -> Dict[str, Dict[str, Any]]:
    wanted = sorted({t for t in titles if t})
    out: Dict[str, Dict[str, Any]] = {}
    # Small batches: long title lists overflow the GET URL.
    for start in range(0, len(wanted), 25):
        batch = wanted[start:start + 25]
        params = {
            "action": "query", "format": "json", "formatversion": "2",
            "prop": "imageinfo", "iiprop": "extmetadata|url",
            "titles": "|".join(batch),
        }
        data = fetch_json(cache, COMMONS_API, label="commons:" + "|".join(batch),
                          pause=0.5, post_data=params)
        if data.get("_error"):
            continue
        query = data.get("query") or {}
        normalized = {
            item.get("from"): item.get("to")
            for item in query.get("normalized") or []
        }
        for page in query.get("pages") or []:
            title = page.get("title", "")
            info = (page.get("imageinfo") or [{}])[0]
            meta = commons_license_from_metadata(info.get("extmetadata") or {})
            out[title] = meta
            for original, target in normalized.items():
                if target == title:
                    out[original] = meta
    return out


def _composite_parts(external_id: str) -> List[str]:
    return [part for part in str(external_id or "").split(":") if part]


_UUID_RE = re.compile(
    r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$", re.I)


def _is_openverse_id(value: str) -> bool:
    return bool(_UUID_RE.match(str(value or "").strip()))


def check_inaturalist(cache: Cache, row: Mapping[str, Any]) -> Dict[str, Any]:
    url = str(row.get("description_url") or "")
    observation_id = url.rstrip("/").split("/")[-1] if url else ""
    if not observation_id.isdigit():
        return {}
    data = fetch_json(cache, INAT_API + observation_id,
                      label=f"inat:{observation_id}", pause=0.5)
    if data.get("_error"):
        return {}
    results = data.get("results")
    observation = results[0] if isinstance(results, list) and results else data
    parts = _composite_parts(str(row.get("external_id") or ""))
    photo_id = parts[1] if len(parts) > 1 else ""
    photos = observation.get("photos") or []
    if not photos:
        photos = [item.get("photo") or {} for item in
                  (observation.get("observation_photos") or [])]
    match = next((p for p in photos if str(p.get("id")) == photo_id), None)
    if match is None and len(photos) == 1:
        match = photos[0]
    if not match:
        return {}
    code = str(match.get("license_code") or "")
    return {
        "upstream_url": url,
        "checked_license": code or "All Rights Reserved",
        "author": str(match.get("attribution") or ""),
        "method": "inaturalist",
    }


def check_gbif(cache: Cache, row: Mapping[str, Any]) -> Dict[str, Any]:
    parts = _composite_parts(str(row.get("external_id") or ""))
    url = str(row.get("description_url") or "")
    key = parts[0] if parts and parts[0].isdigit() else (
        url.rstrip("/").split("/")[-1] if "gbif.org" in url else "")
    if not key:
        return {}
    data = fetch_json(cache, GBIF_API + key, label=f"gbif:{key}", pause=0.5)
    if data.get("_error"):
        return {}
    media_list = data.get("media") or []
    if not media_list:
        return {}
    index = int(parts[1]) if len(parts) > 1 and parts[1].isdigit() else 0
    media = media_list[index] if index < len(media_list) else media_list[0]
    return {
        "upstream_url": url or f"https://www.gbif.org/occurrence/{key}",
        "checked_license": str(media.get("license") or ""),
        "author": str(media.get("creator") or media.get("rightsHolder") or ""),
        "method": "gbif",
    }


def check_flickr(cache: Cache, landing: str) -> Dict[str, Any]:
    if not landing:
        return {}
    page = fetch_text(cache, landing)
    number = flickr_license_from_html(page)
    if number is None:
        return {}
    return {
        "upstream_url": landing,
        "checked_license": flickr_license_name(number),
        "flickr_license_number": number,
        "method": "flickr-page",
    }


def check_row(cache: Cache, row: Mapping[str, Any],
              commons: Dict[str, Dict[str, Any]]) -> Dict[str, Any]:
    stored = str(row.get("license") or "")
    result: Dict[str, Any] = {
        "stored_license": stored,
        "stored_classification": classify_license(stored),
        "upstream_url": "", "checked_license": "", "author": "",
        "method": "", "classification": UNKNOWN,
    }
    source = str(row.get("source") or "").lower()
    provider = str(row.get("provider") or "").lower()
    external_id = str(row.get("external_id") or "")
    description_url = str(row.get("description_url") or "")

    if source == "gbif":
        result.update(check_gbif(cache, row))
    elif source == "inaturalist" or provider == "inaturalist":
        result.update(check_inaturalist(cache, row))
    else:
        title = commons_title_from_url(description_url)
        landing = description_url
        if not title and _is_openverse_id(external_id):
            record = openverse_record(cache, external_id)
            if not record.get("_error"):
                landing = str(record.get("foreign_landing_url") or landing)
                provider = str(record.get("source") or provider).lower()
                title = commons_title_from_url(landing)
        if title and title in commons:
            meta = commons[title]
            result.update({
                "upstream_url": landing,
                "checked_license": meta.get("license", ""),
                "author": meta.get("author", ""),
                "method": "commons",
            })
        elif provider == "flickr" or "flickr.com" in landing:
            result.update(check_flickr(cache, landing))
        elif external_id and _is_openverse_id(external_id) and not result["checked_license"]:
            record = openverse_record(cache, external_id)
            if not record.get("_error"):
                result.update({
                    "upstream_url": landing or str(record.get("foreign_landing_url") or ""),
                    "checked_license": f"{record.get('license') or ''} {record.get('license_version') or ''}".strip(),
                    "author": str(record.get("creator") or ""),
                    "method": "openverse-record",
                })
    if result["checked_license"]:
        result["classification"] = classify_license(result["checked_license"])
    else:
        result["classification"] = UNKNOWN
    return result


def collect_unique(roots: Mapping[str, Path]) -> Dict[str, Dict[str, Any]]:
    unique: Dict[str, Dict[str, Any]] = {}
    for name, root in roots.items():
        for row in _jsonl(root / "manifest.jsonl"):
            key = str(row.get("sha256") or row.get("id") or "")
            if not key:
                continue
            item = unique.setdefault(key, {"row": row, "roots": []})
            if name not in item["roots"]:
                item["roots"].append(name)
    return unique


def run(roots: Mapping[str, Path], cache: Cache) -> Dict[str, Any]:
    unique = collect_unique(roots)
    exclusions = load_license_exclusions()
    commons_titles = set()
    for item in unique.values():
        title = commons_title_from_url(str(item["row"].get("description_url") or ""))
        if title:
            commons_titles.add(title)
    # Resolve Openverse landing pages first so Openverse-hosted Commons rows
    # are checked in the same Commons batch.
    openverse_landings: Dict[str, str] = {}
    for key, item in unique.items():
        row = item["row"]
        external_id = str(row.get("external_id") or "")
        if _is_openverse_id(external_id) and not commons_title_from_url(str(row.get("description_url") or "")):
            record = openverse_record(cache, external_id)
            if not record.get("_error"):
                landing = str(record.get("foreign_landing_url") or "")
                openverse_landings[key] = landing
                title = commons_title_from_url(landing)
                if title:
                    commons_titles.add(title)
    commons = commons_metadata(cache, commons_titles)

    rows: List[Dict[str, Any]] = []
    for key, item in unique.items():
        row = item["row"]
        entry = license_exclusion_for(row, exclusions)
        check = check_row(cache, row, commons)
        record = {
            "key": key,
            "roots": item["roots"],
            "breed_id": row.get("breed_id"),
            "author": row.get("author"),
            "title": row.get("title"),
            "source": row.get("source"),
            "provider": row.get("provider"),
            "review_status": row.get("review_status"),
            "stored_license": check["stored_license"],
            "upstream_url": check["upstream_url"],
            "checked_license": check["checked_license"],
            "classification": check["classification"],
            "method": check["method"],
            "registry_excluded": bool(entry),
            "registry_reason": (entry or {}).get("reason", ""),
        }
        rows.append(record)

    per_root: Dict[str, Dict[str, int]] = {}
    for name in roots:
        subset = [r for r in rows if name in r["roots"]]
        per_root[name] = {
            "rows": sum(1 for _ in _jsonl(roots[name] / "manifest.jsonl")),
            "unique": len(subset),
            "open": sum(1 for r in subset if r["classification"] == OPEN),
            "non_open": sum(1 for r in subset if r["classification"] == NON_OPEN),
            "unknown": sum(1 for r in subset if r["classification"] == UNKNOWN),
            "registry_excluded": sum(1 for r in subset if r["registry_excluded"]),
        }
    return {
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "summary": {
            "unique_rows": len(rows),
            "open": sum(1 for r in rows if r["classification"] == OPEN),
            "non_open": sum(1 for r in rows if r["classification"] == NON_OPEN),
            "unknown": sum(1 for r in rows if r["classification"] == UNKNOWN),
            "registry_excluded": sum(1 for r in rows if r["registry_excluded"]),
            "unregistered_non_open": [
                r["key"] for r in rows
                if r["classification"] == NON_OPEN and not r["registry_excluded"]
            ],
            "unregistered_non_open_active": [
                r["key"] for r in rows
                if r["classification"] == NON_OPEN and not r["registry_excluded"]
                and r.get("review_status") not in ("rejected", "ambiguous")
            ],
        },
        "per_root": per_root,
        "rows": rows,
    }


def render_markdown(report: Mapping[str, Any]) -> str:
    summary = report["summary"]
    lines = [
        "# Dataset Licence Audit",
        "",
        f"Generated {report['generated_at']} by "
        "`backend/scripts/audit_dataset_licenses.py` (read-only).",
        "",
        "Each manifest row was deduplicated by SHA-256 and its stored licence "
        "checked against the upstream source: Wikimedia Commons metadata, the "
        "Openverse record plus Flickr photo page, or iNaturalist/GBIF records. "
        "Frozen snapshots are included as copies; the registry flags rows that "
        "must never be used again.",
        "",
        "## Summary",
        "",
        f"- Unique rows: **{summary['unique_rows']}**",
        f"- Open at source: **{summary['open']}**",
        f"- Non-open at source: **{summary['non_open']}**",
        f"- Unverified/unknown: **{summary['unknown']}**",
        f"- Permanently excluded by registry: **{summary['registry_excluded']}**",
        "",
        "| Dataset root | Rows | Unique | Open | Non-open | Unknown | Registry-excluded |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for name, counts in sorted(report["per_root"].items()):
        lines.append(
            f"| `{name}` | {counts['rows']} | {counts['unique']} | {counts['open']} | "
            f"{counts['non_open']} | {counts['unknown']} | {counts['registry_excluded']} |")
    lines += ["", "## Non-open source licences", ""]
    non_open = [r for r in report["rows"] if r["classification"] == NON_OPEN]
    if non_open:
        lines += ["| Breed | Author | Title | Stored | Source | Upstream | Registry |",
                  "| --- | --- | --- | --- | --- | --- | --- |"]
        for r in sorted(non_open, key=lambda x: (str(x["breed_id"]), str(x["author"]))):
            lines.append(
                f"| {r['breed_id']} | {r['author']} | {str(r['title'])[:50]} | "
                f"{r['stored_license']} | {r['checked_license']} | {r['upstream_url']} | "
                f"{'yes' if r['registry_excluded'] else '**NO**'} |")
    else:
        lines.append("None found.")
    unregistered = [r for r in non_open if not r["registry_excluded"]]
    lines += ["", f"Unregistered non-open rows: **{len(unregistered)}**.", ""]
    unknown = [r for r in report["rows"] if r["classification"] == UNKNOWN]
    lines += ["## Unverified rows", "",
              f"{len(unknown)} rows could not be checked live (missing upstream link, "
              "rate limit or unsupported provider) or have an unrecognised licence. "
              "They are not evidence of compliance.", ""]
    if unknown:
        lines += ["| Breed | Author | Stored | Source | Upstream | Method |",
                  "| --- | --- | --- | --- | --- | --- |"]
        for r in unknown[:80]:
            lines.append(
                f"| {r['breed_id']} | {r['author']} | {r['stored_license']} | "
                f"{r['source']} | {str(r['upstream_url'])[:70]} | {r['method']} |")
        if len(unknown) > 80:
            lines.append(f"| … | | | | | {len(unknown) - 80} more in the JSON |")
    lines.append("")
    return "\n".join(lines)


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--cache", type=Path, default=DEFAULT_CACHE)
    parser.add_argument("--refresh", action="store_true", help="ignore the HTTP cache")
    parser.add_argument("--json-out", type=Path, default=DEFAULT_JSON)
    parser.add_argument("--md-out", type=Path, default=DEFAULT_MD)
    parser.add_argument("--check", action="store_true",
                        help="exit 1 on a non-open row not covered by the registry")
    args = parser.parse_args(argv)

    roots = dataset_roots()
    cache = Cache(args.cache, refresh=args.refresh)
    report = run(roots, cache)
    args.json_out.parent.mkdir(parents=True, exist_ok=True)
    args.json_out.write_text(json.dumps(report, indent=1, ensure_ascii=False) + "\n",
                             encoding="utf-8")
    args.md_out.write_text(render_markdown(report) + "\n", encoding="utf-8")
    summary = report["summary"]
    print(f"unique={summary['unique_rows']} open={summary['open']} "
          f"non_open={summary['non_open']} unknown={summary['unknown']} "
          f"registry_excluded={summary['registry_excluded']}")
    print(f"unregistered non-open: {len(summary['unregistered_non_open'])} "
          f"(active: {len(summary['unregistered_non_open_active'])})")
    print(f"report: {args.md_out}")
    print(f"json: {args.json_out}")
    if args.check and summary["unregistered_non_open_active"]:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
