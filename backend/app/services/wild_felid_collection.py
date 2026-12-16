"""Wild Felidae image collection from iNaturalist and GBIF (staging only).

Breed images come from Commons/Openverse/Flickr because domestic breeds are not
recorded in biodiversity databases. Wild species are the opposite: iNaturalist
observations and GBIF occurrence media are the primary sources, with Wikimedia
treated as one option among several.

Everything here is *staging*: rows land pending, ``training_eligible=False``,
with no coordinates (conservation requirement) and no breed-dataset paths. A
human review promotes anything later.

Only CC0 / CC BY / CC BY-SA / public-domain media is listed, and a candidate
without a named author, licence or landing page is dropped.
"""
from __future__ import annotations

import json
import time
import urllib.error
import urllib.parse
import urllib.request
from collections import Counter
from pathlib import Path
from typing import Any, Callable, Dict, Iterable, List, Mapping, Optional, Sequence

from .breed_dataset import (
    USER_AGENT, clean, colour_profile, dhash64, hamming, license_decision,
    load_manifest, sha256_bytes, validate_image_bytes,
)

INAT_OBSERVATIONS_API = "https://api.inaturalist.org/v1/observations"
GBIF_OCCURRENCE_API = "https://api.gbif.org/v1/occurrence/search"
NEAR_DUPLICATE_THRESHOLD = 10
ALLOWED_INAT_LICENSES = {"cc0", "cc-by", "cc-by-sa"}
COLLECTION_ROUND = "wild-felid-inat-gbif"

_LICENSE_LABELS = {
    "cc0": "CC0 1.0",
    "cc-by": "CC BY",
    "cc-by-sa": "CC BY-SA",
}

_GBIF_LICENSE_LABELS = (
    ("cc0", "CC0 1.0"),
    ("publicdomain", "Public domain"),
    ("by-sa", "CC BY-SA 4.0"),
    ("by", "CC BY 4.0"),
)


def _gbif_license(value: str) -> str:
    text = value.lower()
    if "nc" in text or "nd" in text:
        return value
    for marker, label in _GBIF_LICENSE_LABELS:
        if marker in text:
            return label
    return value


def _inat_author(photo: Mapping[str, Any], observer: str) -> str:
    attribution = clean(str(photo.get("attribution") or ""))
    if attribution:
        # "(c) Graham Whittaker, some rights reserved (CC BY)" -> "Graham Whittaker"
        author = attribution.split(", some rights")[0]
        author = author.removeprefix("(c)").removeprefix("©").strip()
        if author:
            return author
    return observer


def _inat_photo_url(url: str) -> str:
    # iNat serves square/medium/large/original; prefer the original.
    return url.replace("/square.", "/original.").replace("/medium.", "/original.")


class JsonHttpClient:
    """Throttled JSON/download client shared by the biodiversity sources."""

    def __init__(self, min_interval: float = 1.0, retries: int = 4):
        self.min_interval = min_interval
        self.retries = retries
        self._last_call = 0.0
        self.requests = 0
        self.downloads = 0

    def _throttle(self) -> None:
        elapsed = time.monotonic() - self._last_call
        if elapsed < self.min_interval:
            time.sleep(self.min_interval - elapsed)
        self._last_call = time.monotonic()

    def _open(self, url: str, *, timeout: int = 60) -> bytes:
        req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
        last: Optional[Exception] = None
        for attempt in range(self.retries):
            try:
                self._throttle()
                with urllib.request.urlopen(req, timeout=timeout) as resp:  # noqa: S310
                    return resp.read()
            except urllib.error.HTTPError as exc:
                last = exc
                if exc.code not in (429, 500, 502, 503, 504):
                    raise
                time.sleep(int(exc.headers.get("Retry-After", 10)) + 2 * (attempt + 1))
            except urllib.error.URLError as exc:
                last = exc
                time.sleep(3 * (attempt + 1))
        raise RuntimeError(f"request failed after {self.retries} attempts: {last}")

    def api(self, url: str, params: Mapping[str, Any]) -> Dict[str, Any]:
        self.requests += 1
        return json.loads(self._open(f"{url}?{urllib.parse.urlencode(params)}").decode("utf-8"))

    def download(self, url: str, destination: Path) -> None:
        self.downloads += 1
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_bytes(self._open(url))


def list_inaturalist_candidates(
    client: Any,
    slug: str,
    scientific_name: str,
    taxon_id: int,
    *,
    limit: int = 40,
    per_page: int = 50,
    min_dimension: int = 400,
) -> List[Dict[str, Any]]:
    """Licensed research-grade iNaturalist photos for one wild species."""
    found: Dict[str, Dict[str, Any]] = {}
    page = 1
    while len(found) < limit:
        data = client.api(INAT_OBSERVATIONS_API, {
            "taxon_id": taxon_id,
            "photos": "true",
            "quality_grade": "research",
            "photo_license": ",".join(sorted(ALLOWED_INAT_LICENSES)),
            "per_page": per_page,
            "page": page,
            "order_by": "created_at",
            "order": "desc",
        })
        observations = data.get("results") or []
        if not observations:
            break
        for observation in observations:
            observer = str((observation.get("user") or {}).get("login") or "")
            for photo in observation.get("photos") or []:
                code = str(photo.get("license_code") or "").lower()
                url = str(photo.get("url") or "")
                if code not in ALLOWED_INAT_LICENSES or not url:
                    continue
                dims = photo.get("original_dimensions") or {}
                width = int(dims.get("width") or 0)
                height = int(dims.get("height") or 0)
                if width and height and min(width, height) < min_dimension:
                    continue
                author = _inat_author(photo, observer)
                if not author:
                    continue
                key = f"{observation.get('id')}:{photo.get('id')}"
                if key in found:
                    continue
                found[key] = {
                    "title": f"{scientific_name} observation {observation.get('id')}",
                    "url": _inat_photo_url(url),
                    "description_url": str(observation.get("uri") or ""),
                    "author": author,
                    "license": _LICENSE_LABELS[code],
                    "license_url": f"https://creativecommons.org/licenses/{code}/4.0/",
                    "width": width,
                    "height": height,
                    "source": "inaturalist",
                    "provider": "inaturalist",
                    "external_id": key,
                    "retrieval": "inat:taxon",
                    "quality_grade": str(observation.get("quality_grade") or ""),
                    "observed_on": str(observation.get("observed_on") or ""),
                    # Coordinates are deliberately never copied: conservation
                    # policy keeps locations generalized.
                    "description": clean(str(observation.get("description") or ""))[:3000],
                }
                if len(found) >= limit:
                    break
            if len(found) >= limit:
                break
        if len(observations) < per_page:
            break
        page += 1
    return list(found.values())[:limit]


def list_gbif_candidates(
    client: Any,
    slug: str,
    scientific_name: str,
    taxon_key: int,
    *,
    limit: int = 40,
    page_size: int = 100,
    min_dimension: int = 400,
) -> List[Dict[str, Any]]:
    """Licensed human-observation media for one wild species from GBIF."""
    found: Dict[str, Dict[str, Any]] = {}
    offset = 0
    while len(found) < limit:
        data = client.api(GBIF_OCCURRENCE_API, {
            "taxonKey": taxon_key,
            "mediaType": "StillImage",
            "basisOfRecord": "HUMAN_OBSERVATION",
            "limit": page_size,
            "offset": offset,
        })
        results = data.get("results") or []
        if not results:
            break
        for occurrence in results:
            occurrence_key = str(occurrence.get("key") or "")
            for index, media in enumerate(occurrence.get("media") or []):
                url = str(media.get("identifier") or "")
                if not url:
                    continue
                author = str(media.get("creator") or media.get("rightsHolder") or "").strip()
                license_name = _gbif_license(str(media.get("license") or ""))
                if not author or not license_name:
                    continue
                ok, _ = license_decision(author, license_name)
                if not ok:
                    continue
                width = int(media.get("width") or 0)
                height = int(media.get("height") or 0)
                if width and height and min(width, height) < min_dimension:
                    continue
                key = f"{occurrence_key}:{index}"
                if key in found:
                    continue
                found[key] = {
                    "title": str(media.get("title") or "").strip()
                    or f"{scientific_name} GBIF occurrence {occurrence_key}",
                    "url": url,
                    "description_url": str(
                        occurrence.get("references")
                        or f"https://www.gbif.org/occurrence/{occurrence_key}"),
                    "author": author,
                    "license": license_name,
                    "license_url": str(media.get("license") or ""),
                    "width": width,
                    "height": height,
                    "source": "gbif",
                    "provider": str(occurrence.get("institutionCode") or "gbif"),
                    "external_id": key,
                    "retrieval": "gbif:occurrence",
                    "quality_grade": str(occurrence.get("basisOfRecord") or ""),
                    "observed_on": str(occurrence.get("eventDate") or "")[:10],
                    "description": clean(str(media.get("description") or ""))[:3000],
                }
                if len(found) >= limit:
                    break
            if len(found) >= limit:
                break
        offset += page_size
        if len(results) < page_size:
            break
    return list(found.values())[:limit]


def _guard_root(root: Path) -> None:
    resolved = root.resolve()
    forbidden = ("breed-v1", "breed-v2-test", "frozen")
    if any(part in forbidden for part in resolved.parts):
        raise ValueError(f"refusing to stage wild-felid media inside a breed dataset: {resolved}")


def _interleave_by_author(candidates: Sequence[Mapping[str, Any]]) -> List[Mapping[str, Any]]:
    """Round-robin authors so one prolific observer cannot fill the quota."""
    groups: Dict[str, List[Mapping[str, Any]]] = {}
    for candidate in candidates:
        groups.setdefault(str(candidate.get("author") or ""), []).append(candidate)
    ordered: List[Mapping[str, Any]] = []
    while any(groups.values()):
        for queue in groups.values():
            if queue:
                ordered.append(queue.pop(0))
    return ordered


def collect_wild_felid_media(
    slug: str,
    scientific_name: str,
    candidates: Sequence[Mapping[str, Any]],
    *,
    downloader: Callable[[str, Path], None],
    staging_root: Path,
    quota: int = 20,
    max_new_per_author: int = 3,
) -> Dict[str, Any]:
    """Download ordered candidates into the wild-felid staging manifest."""
    staging_root = Path(staging_root)
    _guard_root(staging_root)
    staging_root.mkdir(parents=True, exist_ok=True)
    manifest_path = staging_root / "manifest.jsonl"
    existing = load_manifest(manifest_path) if manifest_path.exists() else []
    known_sha = {row.get("sha256") for row in existing if row.get("sha256")}
    known_ph = [int(row["phash"], 16) for row in existing if row.get("phash")]
    author_new: Counter = Counter()
    counts = {
        "listed": len(candidates), "written": 0, "capped_author": 0,
        "exact_dupe": 0, "near_dupe": 0, "integrity_fail": 0,
        "rejected_license": 0, "rejected_resolution": 0,
    }
    ordered = _interleave_by_author(candidates)
    for candidate in ordered:
        if counts["written"] >= quota:
            break
        author = str(candidate.get("author") or "")
        ok, _ = license_decision(author, str(candidate.get("license") or ""))
        if not ok:
            counts["rejected_license"] += 1
            continue
        if author_new[author] >= max_new_per_author:
            counts["capped_author"] += 1
            continue
        tmp = staging_root / "images" / slug / "_tmp.jpg"
        tmp.parent.mkdir(parents=True, exist_ok=True)
        try:
            downloader(str(candidate.get("url") or ""), tmp)
            data = tmp.read_bytes()
        except Exception:
            counts["integrity_fail"] += 1
            tmp.unlink(missing_ok=True)
            continue
        digest = sha256_bytes(data)
        if digest in known_sha:
            counts["exact_dupe"] += 1
            tmp.unlink(missing_ok=True)
            continue
        try:
            image, width, height, fmt = validate_image_bytes(data)
        except ValueError as exc:
            counts["rejected_resolution" if "below_min_resolution" in str(exc) else "integrity_fail"] += 1
            tmp.unlink(missing_ok=True)
            continue
        profile = colour_profile(image)
        # The breed collector's greyscale/toned-monochrome gate targets archival
        # B&W scans. Wild observation photos are often naturally muted (manul,
        # snow leopard on rock), so the profile is recorded but never rejects
        # here; a human reviewer judges the asset.
        phash = dhash64(image)
        if any(hamming(phash, seen) <= NEAR_DUPLICATE_THRESHOLD for seen in known_ph):
            counts["near_dupe"] += 1
            tmp.unlink(missing_ok=True)
            continue
        destination = staging_root / "images" / slug / f"{digest}.jpg"
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_bytes(data)
        tmp.unlink(missing_ok=True)
        known_sha.add(digest)
        known_ph.append(phash)
        author_new[author] += 1
        counts["written"] += 1
        row = {
            "id": digest,
            "dataset": "wild-felid",
            "species_slug": slug,
            "scientific_name": scientific_name,
            "partition": "staging",
            "file": f"images/{slug}/{digest}.jpg",
            "sha256": digest,
            "phash": format(phash, "016x"),
            "source": candidate.get("source") or "unknown",
            "provider": candidate.get("provider") or "",
            "external_id": candidate.get("external_id") or "",
            "title": candidate.get("title") or "",
            "description_url": candidate.get("description_url") or "",
            "author": author,
            "license": candidate.get("license") or "",
            "license_url": candidate.get("license_url") or "",
            "attribution_required": True,
            "width": width,
            "height": height,
            "format": fmt,
            "bytes": len(data),
            "quality_grade": candidate.get("quality_grade") or "",
            "observed_on": candidate.get("observed_on") or "",
            "retrieval": candidate.get("retrieval") or "",
            "source_description": str(candidate.get("description") or "")[:3000],
            "quality": profile,
            "asset_type": "animal_photograph",
            "label_confidence": "unverified",
            "review_status": "pending",
            "reviewers": [],
            "training_eligible": False,
            "collected_at": time.strftime("%Y-%m-%d"),
            "collection_round": COLLECTION_ROUND,
        }
        with manifest_path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(row, ensure_ascii=False) + "\n")
    counts["remaining_quota"] = max(0, quota - counts["written"])
    return counts


def source_mix(rows: Iterable[Mapping[str, Any]]) -> Dict[str, Dict[str, int]]:
    """Per-species source counts for the staging review dashboard."""
    report: Dict[str, Dict[str, int]] = {}
    for row in rows:
        slug = str(row.get("species_slug") or "")
        source = str(row.get("source") or "unknown")
        report.setdefault(slug, {}).setdefault(source, 0)
        report[slug][source] += 1
    return report
