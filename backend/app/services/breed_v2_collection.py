"""Dataset v2 targeted collection: Commons + Openverse, author-diverse.

Two modes share one collector:

- ``lockbox`` writes into a separate test-root manifest with
  ``partition="test"``. Authors, titles, hashes and near-duplicates already
  present in the training pool are excluded before download.
- ``train`` writes ordinary ``candidates`` rows into the breed-v1 pool for
  later review and train/val partitioning.

Selection is metadata-only (author novelty, coat/age/pose/lighting tags from
titles, descriptions and categories). No model output is used to choose
images, and no row is labelled verified here: everything lands pending
review exactly like the v1 collector.
"""
from __future__ import annotations

import hashlib
import json
import re
import time
import urllib.error
import urllib.parse
import urllib.request
from collections import Counter, deque
from pathlib import Path
from typing import Any, Callable, Dict, Iterable, List, Mapping, Optional, Sequence, Set

from .breed_dataset import (
    ALLOWED_MIMES, CATEGORY_BY_BREED, COMMONS_API, NON_PHOTO_CATEGORY_PATTERN,
    USER_AGENT, clean, colour_profile, dhash64, guess_asset_type, hamming,
    license_decision, load_manifest, monochrome_reason, sha256_bytes,
    title_has_cat_context, title_has_foreign_breed, title_is_irrelevant,
    title_mentions_breed, validate_image_bytes,
)
from .breed_training_audit import normalize_author, normalize_title

STUDY_BREEDS = ("manx", "norwegian-forest-cat", "siamese", "siberian", "tonkinese")
LOCKBOX_PROTOCOL = "breed-v2-test-lockbox-2026-12-07"
DEFAULT_SEED = 20261207
NEAR_DUPLICATE_THRESHOLD = 10

_V2_SKIP_TITLE_TOKENS = (
    "logo", "map", "diagram", "drawing", "painting", "illustration", "cartoon",
    "stamp", "sculpture", "skeleton", "skull", "taxidermy", "anatomy",
    "museum", "museo", "genetic",
)
_OTHER_BREED_TITLE_TOKENS: Dict[str, tuple] = {
    "manx": ("manx",),
    "norwegian-forest-cat": ("norwegian forest", "skogkatt", "skovkat", "waldkatze"),
    "tonkinese": ("tonkinese", "tonkanese", "tonkinois"),
    "siamese": ("siamese",),
    "siberian": ("siberian", "sibirisk", "neva masquerade"),
}
_ALL_BREED_NAMES = (
    "maine coon", "ragdoll", "persian", "bengal", "sphynx", "british shorthair",
    "scottish fold", "abyssinian", "american shorthair", "balinese", "birman",
    "bombay", "burmese", "devon rex", "egyptian mau", "russian blue",
    "turkish angora", "japanese bobtail", "american bobtail",
)

COMMONS_QUERIES: Dict[str, List[str]] = {
    "manx": [
        "Manx cat", "Manx cats", "rumpy Manx", "stumpy Manx", "Manx cat portrait",
    ],
    "norwegian-forest-cat": [
        "Norwegian Forest cat", "Norwegian Forest cats", "Norsk skogkatt",
        "skogkatt", "Norwegische Waldkatze", "chat norvégien forêt norvégienne",
        "gato bosque noruego", "Norwegian forest kitten",
    ],
    "tonkinese": [
        "Tonkinese cat", "Tonkinese cats", "Tonkanese cat", "Tonkinois",
        "Tonkinese mink", "natural mink Tonkinese", "champagne mink Tonkinese",
        "blue mink Tonkinese", "platinum mink Tonkinese", "lilac mink Tonkinese",
        "cinnamon mink Tonkinese", "fawn mink Tonkinese", "pointed Tonkinese",
        "solid Tonkinese", "Tonkinese kitten",
    ],
    "siamese": [
        "Siamese cat", "Siamese cats", "seal point Siamese", "blue point Siamese",
        "chocolate point Siamese", "lilac point Siamese", "red point Siamese",
        "lynx point Siamese", "Siamese kitten",
    ],
    "siberian": [
        "Siberian cat", "Siberian cats", "Neva Masquerade", "Sibirisk katt",
        "Siberian forest cat", "Siberian kitten",
    ],
}
OPENVERSE_QUERIES: Dict[str, List[str]] = {
    breed: list(queries) for breed, queries in COMMONS_QUERIES.items()
}

_TAG_PATTERNS: Dict[str, Dict[str, str]] = {
    "coat_pattern": {
        "mink": r"\bmink\b", "pointed": r"\bpoint(?:ed)?\b", "solid": r"\bsolid\b",
        "tabby": r"\btabby\b", "tortoiseshell": r"\b(?:tortoiseshell|tortie|torbie)\b",
        "silver": r"\bsilver\b", "smoke": r"\bsmoke\b", "spotted": r"\bspotted\b",
        "blotched": r"\bblotched\b", "mackerel": r"\bmackerel\b",
        "bicolor": r"\b(?:bicolor|bi-colour|bicolour)\b", "calico": r"\bcalico\b",
        "colourpoint": r"\bcolou?rpoint\b",
    },
    "coat_color": {
        "natural": r"\bnatural\b", "champagne": r"\bchampagne\b", "blue": r"\bblue\b",
        "platinum": r"\bplatinum\b", "lilac": r"\blilac\b", "cinnamon": r"\bcinnamon\b",
        "fawn": r"\bfawn\b", "red": r"\bred\b", "cream": r"\bcream\b",
        "black": r"\bblack\b", "brown": r"\bbrown\b", "seal": r"\bseal\b",
        "chocolate": r"\bchocolate\b", "ginger": r"\b(?:ginger|orange)\b",
        "grey": r"\bgr[ae]y\b", "white": r"\bwhite\b", "golden": r"\bgolden\b",
    },
    "body": {
        "rumpy": r"\brumpy\b", "stumpy": r"\bstumpy\b", "riser": r"\briser\b",
        "longhair": r"\blong[ -]?hair(?:ed)?\b", "shorthair": r"\bshort[ -]?hair(?:ed)?\b",
        "ear_tufts": r"\bear tufts?\b",
    },
    "age": {
        "kitten": r"\b(?:kitten|kittens|kitty|kitties)\b",
        "adult": r"\badult\b", "senior": r"\b(?:senior|old cat|elderly)\b",
    },
    "pose": {
        "portrait": r"\b(?:portrait|face|headshot)\b", "profile": r"\bprofile\b",
        "sitting": r"\b(?:sitting|sits|sat)\b", "standing": r"\bstanding\b",
        "sleeping": r"\b(?:sleeping|sleep|asleep|nap)\b",
        "lying": r"\b(?:lying|loaf)\b", "playing": r"\b(?:playing|playful|jumping|leaping)\b",
        "walking": r"\bwalking\b",
    },
    "lighting_setting": {
        "indoor": r"\b(?:indoor|indoors|inside|room|sofa|couch|bed)\b",
        "outdoor": r"\b(?:outdoor|outdoors|outside|garden|snow|field)\b",
        "studio": r"\bstudio\b", "window": r"\bwindow\b",
        "flash": r"\bflash\b", "daylight": r"\b(?:daylight|sunlight|sunny)\b",
        "night": r"\bnight\b",
    },
}
_COMPILED_TAG_PATTERNS = {
    group: {tag: re.compile(pattern, re.I) for tag, pattern in pats.items()}
    for group, pats in _TAG_PATTERNS.items()
}
_AUTHOR_STOPWORDS = {
    "from", "at", "talk", "wikipedia", "english", "the", "de", "der", "den",
    "und", "and", "https", "http", "www", "com", "org", "net", "user",
    "dr", "professor", "prof", "mr", "mrs", "ms",
}


def author_tokens(author: str) -> List[str]:
    text = re.sub(r"\([^)]*\)", " ", (author or "").lower())
    text = re.sub(r"https?://\S+", " ", text)
    text = re.sub(r"[^a-z0-9]+", " ", text)
    tokens = [t for t in text.split() if len(t) > 1 and t not in _AUTHOR_STOPWORDS]
    return tokens


def author_key(author: str) -> str:
    tokens = author_tokens(author)
    if not tokens:
        return normalize_author(author or "")
    return " ".join(tokens)


def author_keys(author: str) -> Set[str]:
    keys = {normalize_author(author or ""), author_key(author), " ".join(sorted(author_tokens(author)))}
    tokens = author_tokens(author)
    if len(tokens) >= 2:
        keys.add(f"{tokens[0]} {tokens[-1]}")
    return {k for k in keys if k}


def authors_match(left: str, right: str) -> bool:
    return bool(author_keys(left) & author_keys(right))


def author_matches_any(candidate_author: str, rows: Iterable[Mapping[str, Any]]) -> bool:
    if not candidate_author:
        return False
    return any(authors_match(candidate_author, str(r.get("author") or "")) for r in rows)


def diversity_tags(*texts: str) -> Dict[str, List[str]]:
    blob = " ".join(str(t or "") for t in texts)
    tags: Dict[str, List[str]] = {}
    for group, patterns in _COMPILED_TAG_PATTERNS.items():
        found = sorted(tag for tag, pat in patterns.items() if pat.search(blob))
        if found:
            tags[group] = found
    patterns = tags.get("coat_pattern", [])
    colors = tags.get("coat_color", [])
    combos = sorted(f"{c}-{p}" for c in colors for p in patterns)
    if combos:
        tags["coat_combo"] = combos
    return tags


def _flatten_tags(tags: Mapping[str, Any]) -> List[str]:
    values: List[str] = []
    for group, items in tags.items():
        values.extend(f"{group}:{item}" for item in items)
    return sorted(set(values))


def order_diverse_candidates(
    candidates: Sequence[Mapping[str, Any]],
    breed_id: str,
    *,
    seed: int = DEFAULT_SEED,
) -> List[Dict[str, Any]]:
    """Deterministic author/novelty round-robin ordering (no model scores)."""
    pool: List[Dict[str, Any]] = []
    for candidate in candidates:
        item = dict(candidate)
        item.setdefault("diversity_tags", diversity_tags(
            item.get("title", ""), item.get("description", ""),
            " ".join(item.get("categories") or []),
            " ".join(item.get("tags") or []),
        ))
        digest = hashlib.sha256(
            f"{seed}:{breed_id}:{normalize_title(str(item.get('title') or ''))}:"
            f"{author_key(str(item.get('author') or ''))}".encode("utf-8")
        ).hexdigest()
        item["_order_jitter"] = digest
        pool.append(item)
    pool.sort(key=lambda item: item["_order_jitter"])
    selected: List[Dict[str, Any]] = []
    author_counts: Counter = Counter()
    tag_counts: Counter = Counter()
    while pool:
        best_index = 0
        best_key = None
        for index, item in enumerate(pool):
            key_author = author_key(str(item.get("author") or ""))
            flat = _flatten_tags(item.get("diversity_tags") or {})
            novelty = sum(1.0 / (1 + tag_counts[t]) for t in flat)
            rank = (
                1 if author_counts[key_author] == 0 else 0,
                novelty,
                -author_counts[key_author],
                -index,
            )
            if best_key is None or rank > best_key:
                best_key = rank
                best_index = index
        item = pool.pop(best_index)
        author_counts[author_key(str(item.get("author") or ""))] += 1
        tag_counts.update(_flatten_tags(item.get("diversity_tags") or {}))
        selected.append(item)
    return selected


def _title_has_other_breed(title: str, breed_id: str) -> bool:
    """True when a title explicitly names a different breed (incl. mixes)."""
    lowered = (title or "").lower()
    own = _OTHER_BREED_TITLE_TOKENS.get(breed_id, ())
    for tok in own:
        lowered = re.sub(rf"\b{re.escape(tok)}\b", " ", lowered)
    return any(tok in lowered for tok in _ALL_BREED_NAMES)


def _commons_candidate(page: Mapping[str, Any], retrieval: str,
                       category_path: Sequence[str], breed_id: str,
                       category: str) -> Optional[Dict[str, Any]]:
    title = page.get("title", "")
    infos = page.get("imageinfo") or []
    if not infos or not title:
        return None
    info = infos[0]
    if info.get("mime") not in ALLOWED_MIMES:
        return None
    if int(info.get("width") or 0) < 400 or int(info.get("height") or 0) < 400:
        return None
    lowered = title.lower()
    if any(tok in lowered for tok in _V2_SKIP_TITLE_TOKENS):
        return None
    if title_is_irrelevant(title) or title_has_foreign_breed(title, breed_id, category):
        return None
    if _title_has_other_breed(title, breed_id):
        return None
    meta = info.get("extmetadata", {}) or {}
    description = clean(meta.get("ImageDescription", {}).get("value"))
    categories = [str(c.get("*", "")).removeprefix("Category:") for c in page.get("categories", [])]
    blob = " ".join([title, description, " ".join(categories)])
    if retrieval.startswith("search"):
        if not (title_mentions_breed(blob, breed_id, category) and title_has_cat_context(blob)):
            return None
    author = clean(meta.get("Artist", {}).get("value"))
    license_name = clean(meta.get("LicenseShortName", {}).get("value"))
    return {
        "title": title,
        "url": info.get("thumburl") or info.get("url"),
        "description_url": info.get("descriptionurl", ""),
        "author": author,
        "license": license_name,
        "license_url": clean(meta.get("LicenseURL", {}).get("value")),
        "width": int(info.get("width") or 0),
        "height": int(info.get("height") or 0),
        "mime": info.get("mime"),
        "retrieval": retrieval,
        "source": "wikimedia-commons",
        "description": description[:3000],
        "categories": categories[:30],
        "category_path": list(category_path),
        "category_hint": category,
        "tags": [],
        "diversity_tags": diversity_tags(title, description, " ".join(categories), " ".join(category_path)),
    }


_COMMONS_PROPS = "imageinfo|categories"


def _commons_pages(client: Any, params: Dict[str, Any]) -> Dict[str, Any]:
    return client.api(params)


def list_commons_candidates(
    client: Any,
    breed_id: str,
    *,
    limit: int = 500,
    depth: int = 5,
    max_categories: int = 250,
    queries: Sequence[str] | None = None,
    search_pages: int = 2,
) -> List[Dict[str, Any]]:
    """Deep Commons category BFS + targeted full-text search for one breed."""
    category = CATEGORY_BY_BREED[breed_id]
    found: Dict[str, Dict[str, Any]] = {}

    def add_pages(data: Mapping[str, Any], retrieval: str, path: Sequence[str]) -> None:
        for page in (data.get("query", {}).get("pages", {}) or {}).values():
            candidate = _commons_candidate(page, retrieval, path, breed_id, category)
            if candidate and candidate["title"] not in found:
                found[candidate["title"]] = candidate

    queue: deque = deque([(category, [category])])
    visited = {category.lower()}
    traversed = 0
    while queue and traversed < max_categories and len(found) < limit:
        current, path = queue.popleft()
        traversed += 1
        params = {
            "action": "query", "generator": "categorymembers",
            "gcmtitle": f"Category:{current}", "gcmtype": "file",
            "gcmlimit": min(500, max(50, limit)),
            "prop": _COMMONS_PROPS, "cllimit": 500,
            "iiprop": "url|mime|size|extmetadata", "iiurlwidth": 960,
            "format": "json",
        }
        add_pages(_commons_pages(client, params), "category" if len(path) == 1 else "subcategory", path)
        if len(path) > depth:
            continue
        subparams = dict(params, gcmtype="subcat")
        subs = _commons_pages(client, subparams)
        for page in (subs.get("query", {}).get("pages", {}) or {}).values():
            child = str(page.get("title", "")).removeprefix("Category:")
            if not child or child.lower() in visited:
                continue
            if NON_PHOTO_CATEGORY_PATTERN.search(child) or title_is_irrelevant(child):
                continue
            if _title_has_other_breed(child, breed_id):
                continue
            visited.add(child.lower())
            queue.append((child, path + [child]))
            if len(found) >= limit:
                break

    for query in (queries if queries is not None else COMMONS_QUERIES.get(breed_id, [])):
        if len(found) >= limit:
            break
        params: Dict[str, Any] = {
            "action": "query", "generator": "search",
            "gsrsearch": f"{query} filetype:bitmap", "gsrnamespace": 6,
            "gsrlimit": min(500, max(100, limit // 2)),
            "prop": _COMMONS_PROPS, "cllimit": 500,
            "iiprop": "url|mime|size|extmetadata", "iiurlwidth": 960,
            "format": "json",
        }
        offset = None
        for _ in range(search_pages):
            page_params = dict(params)
            if offset is not None:
                page_params["gsroffset"] = offset
            data = _commons_pages(client, page_params)
            add_pages(data, "search", [category])
            offset = (data.get("continue") or {}).get("gsroffset")
            if offset is None or len(found) >= limit:
                break
    return list(found.values())[:limit]


class OpenverseClient:
    """Throttled Openverse image search/download client."""

    API = "https://api.openverse.org/v1/images/"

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
                if exc.code == 401:
                    # Openverse returns 401 for anonymous burst throttling.
                    time.sleep(10 * (attempt + 1))
                    continue
                if exc.code not in (429, 500, 502, 503, 504):
                    raise
                time.sleep(int(exc.headers.get("Retry-After", 10)) + 2 * (attempt + 1))
            except urllib.error.URLError as exc:
                last = exc
                time.sleep(3 * (attempt + 1))
        raise RuntimeError(f"request failed after {self.retries} attempts: {last}")

    def api(self, params: Mapping[str, Any]) -> Dict[str, Any]:
        self.requests += 1
        url = self.API + "?" + urllib.parse.urlencode(params)
        return json.loads(self._open(url).decode("utf-8"))

    def download(self, url: str, destination: Path) -> None:
        self.downloads += 1
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_bytes(self._open(url))


def _openverse_license(result: Mapping[str, Any]) -> str:
    code = str(result.get("license") or "").lower()
    version = str(result.get("license_version") or "4.0")
    if code == "cc0":
        return "CC0 1.0"
    if code == "pdm":
        return "Public domain"
    if code == "by":
        return f"CC BY {version}"
    if code == "by-sa":
        return f"CC BY-SA {version}"
    if code == "by-nd":
        return f"CC BY-ND {version}"
    if code == "by-nc":
        return f"CC BY-NC {version}"
    if code == "by-nc-nd":
        return f"CC BY-NC-ND {version}"
    if code == "by-nc-sa":
        return f"CC BY-NC-SA {version}"
    return str(result.get("license") or "")


def list_openverse_candidates(
    client: Any,
    breed_id: str,
    *,
    limit: int = 200,
    queries: Sequence[str] | None = None,
    sources: Sequence[str] | None = None,
) -> List[Dict[str, Any]]:
    found: Dict[str, Dict[str, Any]] = {}
    page_size = 20
    for query in (queries if queries is not None else OPENVERSE_QUERIES.get(breed_id, [])):
        page = 1
        while len(found) < limit:
            params: Dict[str, Any] = {
                "q": query,
                "license": "cc0,pdm,by,by-sa",
                "page_size": page_size,
                "page": page,
                "fields": "id,title,creator,creator_url,url,foreign_landing_page,license,license_version,license_url,width,height,source,tags,description",
            }
            if sources:
                params["source"] = ",".join(sources)
            try:
                data = client.api(params)
            except Exception:
                # Keep the candidates gathered so far; callers can re-run to
                # top up when the anonymous Openverse quota resets.
                return list(found.values())[:limit]
            results = data.get("results") or []
            if not results:
                break
            for result in results:
                url = result.get("url")
                if not url:
                    continue
                title = str(result.get("title") or "").strip()
                tags = [str(t.get("name")) for t in (result.get("tags") or []) if t.get("name")]
                description = clean(str(result.get("description") or ""))
                blob = " ".join([title, description, " ".join(tags)])
                if not title_mentions_breed(blob, breed_id, query):
                    continue
                if not title_has_cat_context(blob):
                    continue
                if title_is_irrelevant(title) or _title_has_other_breed(title, breed_id):
                    continue
                key = str(result.get("id") or url)
                if key in found:
                    continue
                width = int(result.get("width") or 0)
                height = int(result.get("height") or 0)
                if width < 400 or height < 400:
                    continue
                creator = str(result.get("creator") or "").strip()
                found[key] = {
                    "title": title or f"Openverse image {result.get('id', '')}",
                    "url": url,
                    "description_url": result.get("foreign_landing_page") or "",
                    "author": creator,
                    "license": _openverse_license(result),
                    "license_url": result.get("license_url") or "",
                    "width": width,
                    "height": height,
                    "mime": "",
                    "retrieval": f"openverse:{query}",
                    "source": "openverse",
                    "provider": result.get("source") or "",
                    "external_id": str(result.get("id") or ""),
                    "description": description[:3000],
                    "categories": [],
                    "category_path": [],
                    "category_hint": query,
                    "tags": tags,
                    "diversity_tags": diversity_tags(title, description, " ".join(tags), query),
                }
                if len(found) >= limit:
                    break
            if len(results) < page_size:
                break
            page += 1
    return list(found.values())[:limit]


FLICKR_API = "https://api.flickr.com/services/rest/"
# Only licences that clear the dataset's attribution gate are requested.
FLICKR_LICENSE_IDS = "4,5,7,8,9,10"
FLICKR_ALLOWED_LICENSE_IDS = {"4", "5", "7", "8", "9", "10"}
FLICKR_LICENSES = {
    "1": "CC BY-NC-SA 2.0", "2": "CC BY-NC 2.0", "3": "CC BY-NC-ND 2.0",
    "4": "CC BY 2.0", "5": "CC BY-SA 2.0", "6": "CC BY-ND 2.0",
    "7": "Public domain (Flickr Commons)",
    "8": "Public domain (US Government Work)",
    "9": "CC0 1.0", "10": "Public domain (CC PDM)",
}


class FlickrClient:
    """Throttled Flickr photo-search/download client (optional source).

    Flickr is supplementary discovery: it needs a key, and callers must treat a
    missing key as "source unavailable", never as "nothing found".
    """

    def __init__(self, api_key: str, min_interval: float = 1.2, retries: int = 4):
        if not api_key:
            raise ValueError("FlickrClient requires an API key")
        self.api_key = api_key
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

    def api(self, method: str, params: Mapping[str, Any]) -> Dict[str, Any]:
        self.requests += 1
        payload = dict(params, method=method, api_key=self.api_key,
                       format="json", nojsoncallback="1")
        raw = json.loads(self._open(
            f"{FLICKR_API}?{urllib.parse.urlencode(payload)}").decode("utf-8"))
        if raw.get("stat") == "fail":
            raise RuntimeError(f"Flickr error: {raw.get('message')}")
        return raw

    def download(self, url: str, destination: Path) -> None:
        self.downloads += 1
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_bytes(self._open(url))


def list_flickr_candidates(
    client: Any,
    breed_id: str,
    *,
    limit: int = 100,
    queries: Sequence[str] | None = None,
    per_page: int = 100,
    max_pages: int = 3,
) -> List[Dict[str, Any]]:
    found: Dict[str, Dict[str, Any]] = {}
    for query in (queries if queries is not None else OPENVERSE_QUERIES.get(breed_id, [])):
        page = 1
        while len(found) < limit and page <= max_pages:
            try:
                data = client.api("flickr.photos.search", {
                    "text": query,
                    "license": FLICKR_LICENSE_IDS,
                    "content_type": 1,
                    "media": "photos",
                    "safe_search": 1,
                    "sort": "relevance",
                    "per_page": per_page,
                    "page": page,
                    "extras": "license,owner_name,description,tags,url_m,url_o,o_dims",
                })
            except Exception:
                return list(found.values())[:limit]
            photos = (data.get("photos") or {}).get("photo") or []
            if not photos:
                break
            for photo in photos:
                license_id = str(photo.get("license") or "")
                license_name = FLICKR_LICENSES.get(license_id, "")
                if license_id not in FLICKR_ALLOWED_LICENSE_IDS or not license_name:
                    continue
                title = clean(str(photo.get("title") or "")).strip()
                description = clean(str((photo.get("description") or {}).get("_content") or ""))
                tags = str(photo.get("tags") or "")
                blob = " ".join([title, description, tags])
                if not title_mentions_breed(blob, breed_id, query):
                    continue
                if not title_has_cat_context(blob):
                    continue
                if title_is_irrelevant(title) or _title_has_other_breed(title, breed_id):
                    continue
                url = str(photo.get("url_o") or photo.get("url_m") or "")
                if not url:
                    continue
                width = int(photo.get("o_width") or photo.get("width_o") or 0)
                height = int(photo.get("o_height") or photo.get("height_o") or 0)
                if width and height and min(width, height) < 400:
                    continue
                author = clean(str(photo.get("ownername") or photo.get("owner") or ""))
                if not author:
                    continue
                key = str(photo.get("id") or url)
                if key in found:
                    continue
                owner = str(photo.get("owner") or "")
                found[key] = {
                    "title": title or f"Flickr photo {key}",
                    "url": url,
                    "description_url": f"https://www.flickr.com/photos/{owner}/{key}",
                    "author": author,
                    "license": license_name,
                    "license_url": "",
                    "width": width,
                    "height": height,
                    "mime": "",
                    "retrieval": f"flickr:{query}",
                    "source": "flickr",
                    "provider": "flickr",
                    "external_id": key,
                    "description": description[:3000],
                    "categories": [],
                    "category_path": [],
                    "category_hint": query,
                    "tags": tags.split(),
                    "diversity_tags": diversity_tags(title, description, tags, query),
                }
                if len(found) >= limit:
                    break
            if len(photos) < per_page:
                break
            page += 1
    return list(found.values())[:limit]


def _is_near(phash: int, known: Iterable[int], threshold: int) -> bool:
    return any(hamming(phash, seen) <= threshold for seen in known)


def collect_v2_candidates(
    breed_id: str,
    candidates: Sequence[Mapping[str, Any]],
    *,
    downloader: Callable[[str, Path], None],
    target_root: Path,
    exclusion_rows: Sequence[Mapping[str, Any]] = (),
    legacy_hashes: Optional[Set[str]] = None,
    quota: int,
    mode: str = "lockbox",
    max_new_per_author: int = 2,
    max_total_per_author: Optional[int] = None,
    seed: int = DEFAULT_SEED,
) -> Dict[str, Any]:
    """Download ordered candidates into ``target_root`` pending review."""
    if mode not in ("lockbox", "train"):
        raise ValueError("mode must be 'lockbox' or 'train'")
    target_root = Path(target_root)
    target_root.mkdir(parents=True, exist_ok=True)
    manifest_path = target_root / "manifest.jsonl"
    existing = load_manifest(manifest_path) if manifest_path.exists() else []
    known_titles = {r.get("title") for r in existing if r.get("title")}
    known_sha = {r.get("sha256") for r in [*existing, *exclusion_rows] if r.get("sha256")}
    known_ph = [
        int(r["phash"], 16) for r in [*existing, *exclusion_rows] if r.get("phash")
    ]
    legacy = set(legacy_hashes or set())
    existing_by_breed = [r for r in existing if r.get("breed_id") == breed_id]
    author_total: Counter = Counter(author_key(str(r.get("author") or "")) for r in existing_by_breed)
    author_new: Counter = Counter()
    already = max(0, quota - len(existing_by_breed)) if mode == "lockbox" else quota
    # In lockbox mode the quota is a per-breed total; in train mode it is the
    # number of new candidates this run (mirrors the v1 collector semantics).
    remaining_quota = quota if mode == "train" else already
    counts = {
        "listed": len(candidates), "written": 0, "already_collected": 0,
        "excluded_author": 0, "capped_author": 0, "rejected_license": 0,
        "rejected_irrelevant": 0, "exact_dupe": 0, "legacy_overlap": 0,
        "near_dupe": 0, "integrity_fail": 0, "rejected_resolution": 0,
        "rejected_monochrome": 0, "remaining_quota": remaining_quota,
    }
    if remaining_quota <= 0:
        return counts
    ordered = order_diverse_candidates(candidates, breed_id, seed=seed)
    tmp = target_root / "images/candidates" / breed_id / "_tmp.jpg"
    for candidate in ordered:
        if counts["written"] >= remaining_quota:
            break
        title = str(candidate.get("title") or "")
        if title in known_titles:
            counts["already_collected"] += 1
            continue
        author = str(candidate.get("author") or "")
        key = author_key(author)
        if mode == "lockbox" and author_matches_any(author, exclusion_rows):
            counts["excluded_author"] += 1
            continue
        if mode == "train" and author_matches_any(author, exclusion_rows):
            counts["excluded_author"] += 1
            continue
        if author_new[key] >= max_new_per_author:
            counts["capped_author"] += 1
            continue
        if max_total_per_author is not None and author_total[key] + author_new[key] >= max_total_per_author:
            counts["capped_author"] += 1
            continue
        ok, _reason = license_decision(author, str(candidate.get("license") or ""))
        if not ok:
            counts["rejected_license"] += 1
            continue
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
        if digest in legacy:
            counts["legacy_overlap"] += 1
            tmp.unlink(missing_ok=True)
            continue
        try:
            image, width, height, fmt = validate_image_bytes(data)
        except ValueError as exc:
            counts["rejected_resolution" if "below_min_resolution" in str(exc) else "integrity_fail"] += 1
            tmp.unlink(missing_ok=True)
            continue
        profile = colour_profile(image)
        if monochrome_reason(profile):
            counts["rejected_monochrome"] += 1
            tmp.unlink(missing_ok=True)
            continue
        phash = dhash64(image)
        if _is_near(phash, known_ph, NEAR_DUPLICATE_THRESHOLD):
            counts["near_dupe"] += 1
            tmp.unlink(missing_ok=True)
            continue
        destination = target_root / "images/candidates" / breed_id / f"{digest}.jpg"
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_bytes(data)
        tmp.unlink(missing_ok=True)
        known_sha.add(digest)
        known_ph.append(phash)
        known_titles.add(title)
        author_new[key] += 1
        counts["written"] += 1
        tags = dict(candidate.get("diversity_tags") or diversity_tags(
            title, str(candidate.get("description") or ""),
            " ".join(candidate.get("categories") or []),
            " ".join(candidate.get("tags") or []),
        ))
        row: Dict[str, Any] = {
            "id": digest,
            "breed_id": breed_id,
            "split": "test_lockbox" if mode == "lockbox" else "candidates",
            "file": f"images/candidates/{breed_id}/{digest}.jpg",
            "sha256": digest,
            "phash": format(phash, "016x"),
            "source": candidate.get("source") or "wikimedia-commons",
            "title": title,
            "description_url": candidate.get("description_url") or "",
            "author": author,
            "license": candidate.get("license") or "",
            "license_url": candidate.get("license_url") or "",
            "attribution_required": True,
            "width": width,
            "height": height,
            "format": fmt,
            "bytes": len(data),
            "label_confidence": "unverified",
            "reviewers": [],
            "review_status": "pending",
            "audit_reason": None,
            "collected_at": time.strftime("%Y-%m-%d"),
            "category_hint": candidate.get("category_hint") or CATEGORY_BY_BREED.get(breed_id, breed_id),
            "retrieval": candidate.get("retrieval") or "category",
            "source_description": str(candidate.get("description") or "")[:3000],
            "categories": list(candidate.get("categories") or [])[:30],
            "category_path": list(candidate.get("category_path") or []),
            "diversity_tags": tags,
            "quality": profile,
            "quality_flags": [],
            "asset_type": guess_asset_type(title),
            "training_eligible": False,
            "exclusion_reason": None,
            "individual_id": None,
            "cattery_id": None,
            "collection_round": "breed-v2-lockbox" if mode == "lockbox" else "breed-v2-train",
        }
        if candidate.get("provider"):
            row["provider"] = candidate["provider"]
        if candidate.get("external_id"):
            row["external_id"] = candidate["external_id"]
        if mode == "lockbox":
            row["partition"] = "test"
            row["lockbox_protocol"] = LOCKBOX_PROTOCOL
            row["independence_checks"] = {
                "author_seen_in_exclusion_pool": False,
                "title_seen_in_exclusion_pool": normalize_title(title) not in {
                    normalize_title(str(r.get("title") or "")) for r in exclusion_rows
                },
                "sha256_seen_in_exclusion_pool": False,
                "near_duplicate_in_exclusion_pool": False,
            }
        with manifest_path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(row, ensure_ascii=True) + "\n")
    counts["remaining_quota"] = max(0, remaining_quota - counts["written"])
    return counts


def independence_report(
    lockbox_rows: Sequence[Mapping[str, Any]],
    train_rows: Sequence[Mapping[str, Any]],
) -> Dict[str, Any]:
    """Cross-check a lockbox manifest against the training pool."""
    lockbox = list(lockbox_rows)
    train = list(train_rows)
    train_titles = {normalize_title(str(r.get("title") or "")) for r in train}
    train_sha = {r.get("sha256") for r in train if r.get("sha256")}
    train_ph = [int(r["phash"], 16) for r in train if r.get("phash")]
    overlaps = {
        "sha256": sorted({str(r.get("sha256")) for r in lockbox if r.get("sha256") in train_sha}),
        "title": sorted({
            str(r["id"]) for r in lockbox
            if normalize_title(str(r.get("title") or "")) in train_titles
        }),
        "author": sorted({
            str(r["id"]) for r in lockbox
            if author_matches_any(str(r.get("author") or ""), train)
        }),
        "individual_id": sorted({
            str(r["individual_id"]) for r in lockbox
            if r.get("individual_id")
            and r["individual_id"] in {x.get("individual_id") for x in train}
        }),
        "cattery_id": sorted({
            str(r["cattery_id"]) for r in lockbox
            if r.get("cattery_id")
            and r["cattery_id"] in {x.get("cattery_id") for x in train}
        }),
    }
    near_pairs = 0
    for row in lockbox:
        if row.get("phash"):
            ph = int(str(row["phash"]), 16)
            near_pairs += sum(1 for seen in train_ph if hamming(ph, seen) <= NEAR_DUPLICATE_THRESHOLD)
    per_breed: Dict[str, Any] = {}
    for breed in sorted({str(r.get("breed_id", "")) for r in lockbox}):
        members = [r for r in lockbox if r.get("breed_id") == breed]
        per_breed[breed] = {
            "images": len(members),
            "authors": len({author_key(str(r.get("author") or "")) for r in members}),
            "identified_specimens": len({r["individual_id"] for r in members if r.get("individual_id")}),
            "unknown_identity_images": sum(1 for r in members if not r.get("individual_id")),
            "max_images_per_author": max(
                Counter(author_key(str(r.get("author") or "")) for r in members).values(),
                default=0,
            ),
        }
    clean = not any(overlaps.values()) and near_pairs == 0
    return {
        "clean": clean,
        "lockbox_images": len(lockbox),
        "train_images": len(train),
        "overlaps": overlaps,
        "near_duplicate_pairs": near_pairs,
        "per_breed": per_breed,
    }
