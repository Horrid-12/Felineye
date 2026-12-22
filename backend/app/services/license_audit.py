"""Licence classification helpers for the dataset compliance sweep.

Pure parsing/classification only; the sweep script owns HTTP and file output.
"""
from __future__ import annotations

import html as html_module
import re
from typing import Any, Dict, Mapping, Optional

OPEN = "open"
NON_OPEN = "non_open"
UNKNOWN = "unknown"

# Flickr numeric licence ids (photo model field ``"license":N``).
FLICKR_LICENSES = {
    0: "All Rights Reserved",
    1: "CC BY-NC-SA 2.0",
    2: "CC BY-NC 2.0",
    3: "CC BY-NC-ND 2.0",
    4: "CC BY 2.0",
    5: "CC BY-SA 2.0",
    6: "CC BY-ND 2.0",
    7: "No known copyright restrictions",
    8: "US Government Work",
    9: "CC0 1.0",
    10: "Public Domain Mark",
}


def strip_html(value: str) -> str:
    text = re.sub(r"<[^>]+>", " ", value or "")
    return re.sub(r"\s+", " ", html_module.unescape(text)).strip()


def classify_license(value: str) -> str:
    """open | non_open | unknown for a licence name or URL."""
    text = (value or "").strip().lower()
    if not text:
        return UNKNOWN
    compact = re.sub(r"[\s_]+", " ", text)
    if "all rights reserved" in compact or "noncommercial" in compact:
        return NON_OPEN
    if "no restrictions" in compact or "no known copyright" in compact:
        return OPEN
    if "non-commercial" in compact:
        return NON_OPEN
    if re.search(r"(^|[^a-z])nc([^a-z]|$)", compact) or "by-nc" in compact:
        return NON_OPEN
    if re.search(r"(^|[^a-z])nd([^a-z]|$)", compact) or "by-nd" in compact:
        return NON_OPEN
    if "no derivative" in compact:
        return NON_OPEN
    if compact.startswith("cc0") or "publicdomain/zero" in compact or "public domain" in compact:
        return OPEN
    if compact in ("pdm", "pd", "public domain mark"):
        return OPEN
    # Bare Openverse codes ("by 2.0", "by-sa 4.0") and short forms.
    if compact in ("by", "by-sa", "cc0", "pdm"):
        return OPEN
    if compact.startswith("by ") or compact.startswith("by-sa "):
        return OPEN
    if "creativecommons.org/licenses/by" in compact:
        return OPEN
    if compact.startswith("cc by") or compact.startswith("cc-by"):
        return OPEN
    return UNKNOWN


def flickr_license_name(number: Optional[int]) -> str:
    if number is None:
        return ""
    return FLICKR_LICENSES.get(int(number), f"Flickr licence {number}")


def flickr_license_from_html(page: str) -> Optional[int]:
    match = re.search(r'"license":(\d+),"isVideo"', page or "")
    return int(match.group(1)) if match else None


def commons_title_from_url(url: str) -> Optional[str]:
    text = (url or "").strip()
    match = re.search(r"commons\.wikimedia\.org/wiki/(File:[^#?]+)", text)
    if not match:
        return None
    from urllib.parse import unquote
    return unquote(match.group(1)).replace("_", " ")


def commons_license_from_metadata(metadata: Mapping[str, Any]) -> Dict[str, str]:
    """Normalise a Commons ``extmetadata`` block."""
    def value(key: str) -> str:
        item = metadata.get(key) or {}
        if isinstance(item, Mapping):
            return strip_html(str(item.get("value") or ""))
        return strip_html(str(item or ""))

    short = value("LicenseShortName")
    usage = value("UsageTerms")
    license_name = short or usage
    return {
        "license": license_name,
        "license_url": value("LicenseUrl"),
        "author": value("Artist") or value("Credit"),
        "usage_terms": usage,
        "classification": classify_license(license_name),
    }
