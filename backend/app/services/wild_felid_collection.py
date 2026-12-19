"""Wild Felidae image collection from biodiversity and museum sources (staging only).

Domestic breeds are not recorded in biodiversity databases, so breed imagery
uses breeder/cattery intake plus Wikimedia Commons/Openverse (Flickr excluded).
Wild species are the opposite: expanded iNaturalist and GBIF collection is the
primary route, with Smithsonian Open Access and Bioimages as supplementary
sources.

Everything here is *staging*: rows land pending, ``training_eligible=False``,
with no coordinates (conservation requirement) and no breed-dataset paths. A
human review promotes anything later.

Only CC0 / CC BY / CC BY-SA / public-domain media is listed, and a candidate
without a named author, licence or landing page is dropped.
"""
from __future__ import annotations

import csv
import io
import json
import re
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
SMITHSONIAN_SEARCH_API = "https://api.si.edu/openaccess/api/v1.0/search"
BIOIMAGES_METADATA_URL = (
    "https://raw.githubusercontent.com/baskaufs/Bioimages/master/images.csv"
)
BIOIMAGES_LICENSE_TERMS = {
    "0": ("CC0 1.0", "http://creativecommons.org/publicdomain/zero/1.0/"),
    "1": ("CC BY 4.0", "http://creativecommons.org/licenses/by/4.0/"),
    "2": ("CC BY-SA 4.0", "http://creativecommons.org/licenses/by-sa/4.0/"),
}
NEAR_DUPLICATE_THRESHOLD = 10
ALLOWED_INAT_LICENSES = {"cc0", "cc-by", "cc-by-sa"}
COLLECTION_ROUND = "wild-felid-multi-source"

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
        self._text_cache: Dict[str, str] = {}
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

    def text(self, url: str, *, timeout: int = 60, cache: bool = True) -> str:
        if cache and url in self._text_cache:
            return self._text_cache[url]
        self.requests += 1
        decoded = self._open(url, timeout=timeout).decode("utf-8", errors="replace")
        if cache:
            self._text_cache[url] = decoded
        return decoded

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
    limit: int = 100,
    per_page: int = 200,
    min_dimension: int = 400,
    max_pages: Optional[int] = None,
    order_by: str = "created_at",
    order: str = "desc",
) -> List[Dict[str, Any]]:
    """Licensed research-grade iNaturalist photos for one wild species.

    Pages are requested until ``limit`` licensed candidates are gathered or the
    API runs out of observations. ``per_page`` is capped at the iNaturalist
    API maximum (200) and ``max_pages`` bounds deliberately broad/expanded runs.
    """
    per_page = max(1, min(int(per_page), 200))
    if max_pages is not None:
        max_pages = max(1, int(max_pages))
    found: Dict[str, Dict[str, Any]] = {}
    page = 1
    pages_read = 0
    while len(found) < limit:
        if max_pages is not None and pages_read >= max_pages:
            break
        pages_read += 1
        data = client.api(INAT_OBSERVATIONS_API, {
            "taxon_id": taxon_id,
            "photos": "true",
            "quality_grade": "research",
            "photo_license": ",".join(sorted(ALLOWED_INAT_LICENSES)),
            "per_page": per_page,
            "page": page,
            "order_by": order_by,
            "order": order,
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
    limit: int = 100,
    page_size: int = 300,
    min_dimension: int = 400,
    max_pages: Optional[int] = None,
) -> List[Dict[str, Any]]:
    """Licensed human-observation media for one wild species from GBIF.

    GBIF occurrence search is offset-paginated; page sizes are capped at 300.
    """
    page_size = max(1, min(int(page_size), 300))
    if max_pages is not None:
        max_pages = max(1, int(max_pages))
    found: Dict[str, Dict[str, Any]] = {}
    offset = 0
    pages_read = 0
    while len(found) < limit:
        if max_pages is not None and pages_read >= max_pages:
            break
        pages_read += 1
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
        if len(results) < page_size or data.get("endOfRecords") is True:
            break
    return list(found.values())[:limit]



def _int_value(value: Any) -> int:
    try:
        text = str(value or "").strip()
        return int(float(text)) if text else 0
    except (TypeError, ValueError):
        return 0


def _clean_text(value: Any) -> str:
    if isinstance(value, Mapping):
        for key in ("content", "value", "name", "label"):
            nested = value.get(key)
            if nested not in (None, ""):
                return _clean_text(nested)
        return ""
    if isinstance(value, (list, tuple)):
        for item in value:
            cleaned = _clean_text(item)
            if cleaned:
                return cleaned
        return ""
    if value is None:
        return ""
    return clean(str(value))


def _labeled_values(value: Any) -> List[tuple]:
    found: List[tuple] = []
    if isinstance(value, list):
        for item in value:
            found.extend(_labeled_values(item))
        return found
    if isinstance(value, Mapping):
        label = _clean_text(value.get("label")).lower()
        text = _clean_text(value.get("content") or value.get("value") or value.get("name"))
        if text:
            found.append((label, text))
        return found
    text = _clean_text(value)
    if text:
        found.append(("", text))
    return found


def _smithsonian_author(content: Mapping[str, Any], dnr: Mapping[str, Any]) -> str:
    freetext = content.get("freetext") or {}
    creator_labels = (
        "creator", "artist", "maker", "photographer", "author", "illustrator",
        "printmaker", "designer", "sculptor", "architect", "attributed", "after",
    )
    creators: List[str] = []
    unlabeled: List[str] = []
    for label, text in _labeled_values(freetext.get("name") or freetext.get("names")):
        if any(token in label for token in creator_labels):
            creators.append(text)
        elif not label or label in ("name", "names"):
            unlabeled.append(text)
    for container in (freetext, content, dnr):
        if not isinstance(container, Mapping):
            continue
        for key in ("creator", "author", "photographer", "artist", "maker"):
            value = _clean_text(container.get(key))
            if value:
                creators.append(value)
    for value in creators:
        if value:
            return value
    if unlabeled:
        return unlabeled[0]
    # The source/unit is not an author. Records without a source-stated
    # creator/maker are skipped rather than credited to the museum by default.
    return ""


def _smithsonian_license_label(value: Any) -> str:
    raw = _clean_text(value)
    if not raw:
        return ""
    lowered = raw.lower()
    if "nc" in lowered or "nd" in lowered:
        return raw
    if "cc0" in lowered or "zero" in lowered:
        return "CC0 1.0"
    if "public domain" in lowered or lowered in ("pdm", "pd"):
        return "Public domain"
    if "by-sa" in lowered or "share" in lowered:
        return "CC BY-SA 4.0"
    if "by" in lowered or "attribution" in lowered:
        return "CC BY 4.0"
    return raw


_SMITH_LICENSE_URLS = {
    "CC0 1.0": "https://creativecommons.org/publicdomain/zero/1.0/",
    "CC BY 4.0": "https://creativecommons.org/licenses/by/4.0/",
    "CC BY-SA 4.0": "https://creativecommons.org/licenses/by-sa/4.0/",
    "Public domain": "https://creativecommons.org/publicdomain/mark/1.0/",
}


def _smithsonian_media_asset(media: Mapping[str, Any]) -> tuple:
    url = _clean_text(media.get("content"))
    width = _int_value(media.get("width"))
    height = _int_value(media.get("height"))
    resources = media.get("resources") or []
    if not isinstance(resources, list):
        resources = []
    high_res = None
    first_resource = None
    for resource in resources:
        if not isinstance(resource, Mapping):
            continue
        resource_url = _clean_text(resource.get("url"))
        if not resource_url:
            continue
        label = _clean_text(resource.get("label")).lower()
        entry = (
            resource_url,
            _int_value(resource.get("width")) or width,
            _int_value(resource.get("height")) or height,
        )
        if first_resource is None:
            first_resource = entry
        if "high" in label and ("jpeg" in label or "jpg" in label):
            high_res = entry
            break
    chosen = high_res or (None if url else first_resource)
    if chosen:
        url, width, height = chosen
    return url, width, height


def _smithsonian_record_matches(row: Mapping[str, Any], content: Mapping[str, Any],
                                 scientific_name: str) -> bool:
    dnr = content.get("descriptiveNonRepeating") or {}
    freetext = content.get("freetext") or {}
    parts = [
        _clean_text(row.get("title")), _clean_text(dnr.get("title")),
        _clean_text(dnr.get("data_source")), _clean_text(freetext.get("taxonomicName")),
        _clean_text(freetext.get("publisher")),
    ]
    return scientific_name.strip().lower() in " ".join(parts).lower()


def list_smithsonian_candidates(
    client: Any,
    slug: str,
    scientific_name: str,
    *,
    limit: int = 100,
    page_size: int = 100,
    min_dimension: int = 400,
    max_pages: Optional[int] = None,
    api_key: str = "DEMO_KEY",
) -> List[Dict[str, Any]]:
    """CC0 Smithsonian Open Access images, checking every media item's licence.

    A record-level CC0 flag is not sufficient: the media item itself must also
    carry an open licence so a restricted attached image is never staged.
    """
    found: Dict[str, Dict[str, Any]] = {}
    page_size = max(1, min(int(page_size), 100))
    if max_pages is not None:
        max_pages = max(1, int(max_pages))
    start = 0
    pages_read = 0
    query = f"{scientific_name.strip()} AND online_media_type:Images"
    while len(found) < limit:
        if max_pages is not None and pages_read >= max_pages:
            break
        pages_read += 1
        params = {
            "q": query,
            "rows": page_size,
            "start": start,
            "api_key": api_key or "DEMO_KEY",
        }
        try:
            data = client.api(SMITHSONIAN_SEARCH_API, params)
        except Exception:
            break
        response = data.get("response") or {}
        rows = response.get("rows") or []
        if not isinstance(rows, list) or not rows:
            break
        for row_index, row in enumerate(rows):
            if not isinstance(row, Mapping):
                continue
            content_block = row.get("content") or {}
            if not isinstance(content_block, Mapping):
                continue
            if not _smithsonian_record_matches(row, content_block, scientific_name):
                continue
            dnr = content_block.get("descriptiveNonRepeating") or {}
            if not isinstance(dnr, Mapping):
                continue
            author = _smithsonian_author(content_block, dnr)
            if not author:
                continue
            record_license_raw = (dnr.get("metadata_usage") or {}).get("access")
            record_license = _smithsonian_license_label(record_license_raw)
            if not record_license or not license_decision(author, record_license)[0]:
                continue
            media_block = dnr.get("online_media") or {}
            media_items = media_block.get("media") or [] if isinstance(media_block, Mapping) else []
            if not isinstance(media_items, list):
                continue
            record_id = (
                _clean_text(dnr.get("record_ID")) or _clean_text(row.get("id"))
                or _clean_text(row.get("url")) or f"row-{start + row_index}"
            )
            link = _clean_text(dnr.get("record_link")) or _clean_text(dnr.get("guid"))
            if not link:
                continue
            provider = (
                _clean_text(dnr.get("unit_code")) or _clean_text(dnr.get("data_source"))
                or "smithsonian"
            )
            for media_index, media in enumerate(media_items):
                if not isinstance(media, Mapping):
                    continue
                media_type = _clean_text(media.get("type")).lower()
                if media_type and "image" not in media_type:
                    continue
                media_access = (media.get("usage") or {}).get("access") if isinstance(media.get("usage"), Mapping) else ""
                media_license = _smithsonian_license_label(media_access)
                if not media_license or not license_decision(author, media_license)[0]:
                    continue
                media_url, width, height = _smithsonian_media_asset(media)
                if not media_url:
                    continue
                if width and height and min(width, height) < min_dimension:
                    continue
                media_id = (
                    _clean_text(media.get("id")) or _clean_text(media.get("guid"))
                    or _clean_text(media.get("idsId")) or str(media_index)
                )
                external_id = f"{record_id}:{media_id}"
                if external_id in found:
                    continue
                title = _clean_text(media.get("title")) or _clean_text(row.get("title")) \
                    or scientific_name
                found[external_id] = {
                    "title": title,
                    "url": media_url,
                    "description_url": link,
                    "author": author,
                    "license": media_license,
                    "license_url": _SMITH_LICENSE_URLS.get(media_license, ""),
                    "width": width,
                    "height": height,
                    "source": "smithsonian",
                    "provider": provider,
                    "external_id": external_id,
                    "retrieval": "smithsonian:search",
                    "quality_grade": "open_access",
                    "observed_on": "",
                    "description": _clean_text(
                        media.get("caption") or media.get("altTextAccessibility") or title
                    )[:3000],
                }
                if len(found) >= limit:
                    break
            if len(found) >= limit:
                break
        start += len(rows)
        total = _int_value(response.get("rowCount"))
        if len(rows) < page_size or (total and start >= total):
            break
    return list(found.values())[:limit]


def _bioimages_author(row: Mapping[str, Any]) -> str:
    placeholders = {"public domain", "none", "unknown", "n/a", "na"}
    owner = _clean_text(row.get("xmpRights_Owner"))
    if owner and owner.lower() not in placeholders:
        return owner
    credit = _clean_text(row.get("photoshop_Credit"))
    credit = re.sub(r"https?://\S+", " ", credit).strip()
    if credit and credit.lower() not in placeholders:
        return credit
    rights = _clean_text(row.get("dc_rights"))
    match = re.match(r"^(?:\(c\)|\u00a9|copyright)\s*(?:\d{4}\s+)?(.+)$", rights, re.I)
    if match:
        candidate = clean(match.group(1))
        if candidate and candidate.lower() not in placeholders:
            return candidate
    return ""


def _bioimages_text(client: Any, url: str) -> str:
    if hasattr(client, "text"):
        return str(client.text(url))
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(request, timeout=120) as response:  # noqa: S310
        return response.read().decode("utf-8", errors="replace")


def list_bioimages_candidates(
    client: Any,
    slug: str,
    scientific_name: str,
    *,
    limit: int = 100,
    min_dimension: int = 400,
    metadata_url: str = BIOIMAGES_METADATA_URL,
) -> List[Dict[str, Any]]:
    """Open-licensed Vanderbilt Bioimages media from the public metadata CSV.

    The collection's metadata is CC0, but individual image rights vary. Only
    usage terms 0/1/2 (CC0, CC BY 4.0, CC BY-SA 4.0) with a named author pass;
    NC/SA-restricted terms are rejected. Coordinates in the CSV are never read.
    """
    try:
        raw = _bioimages_text(client, metadata_url)
    except Exception:
        return []
    raw = raw.lstrip("\ufeff")
    target = re.sub(r"\s+", " ", scientific_name.strip()).lower()
    if not target:
        return []
    found: Dict[str, Dict[str, Any]] = {}
    reader = csv.DictReader(io.StringIO(raw), delimiter="|")
    for row in reader:
        if not isinstance(row, Mapping):
            continue
        title = _clean_text(row.get("dcterms_title"))
        species_name = title.split(" (", 1)[0].strip()
        if re.sub(r"\s+", " ", species_name).lower() != target:
            continue
        terms = str(row.get("usageTermsIndex") or "").strip()
        license_entry = BIOIMAGES_LICENSE_TERMS.get(terms)
        if license_entry is None:
            continue
        license_label, license_url = license_entry
        explicit_license = _clean_text(row.get("license"))
        if explicit_license:
            license_label = explicit_license
        author = _bioimages_author(row)
        if not author or not license_decision(author, license_label)[0]:
            continue
        url = _clean_text(row.get("ac_hasServiceAccessPoint"))
        landing = _clean_text(row.get("ac_attributionLinkURL")) or _clean_text(
            row.get("dcterms_identifier")
        )
        if not url or not landing:
            continue
        width = _int_value(row.get("exif_PixelXDimension"))
        height = _int_value(row.get("exif_PixelYDimension"))
        if width and height and min(width, height) < min_dimension:
            continue
        external_id = (
            _clean_text(row.get("dcterms_identifier")) or _clean_text(row.get("fileName"))
            or url
        )
        if external_id in found:
            continue
        description = _clean_text(row.get("dcterms_description")) or _clean_text(
            row.get("ac_caption")
        )
        found[external_id] = {
            "title": title or scientific_name,
            "url": url,
            "description_url": landing,
            "author": author,
            "license": license_label,
            "license_url": license_url,
            "width": width,
            "height": height,
            "source": "bioimages",
            "provider": "bioimages.vanderbilt.edu",
            "external_id": external_id,
            "retrieval": "bioimages:csv",
            "quality_grade": "open_access",
            "observed_on": "",
            "description": description[:3000],
        }
        if len(found) >= limit:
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
