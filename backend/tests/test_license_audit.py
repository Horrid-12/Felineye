"""Licence classification and source-metadata parsing."""
from __future__ import annotations

from backend.app.services.license_audit import (
    NON_OPEN,
    OPEN,
    UNKNOWN,
    classify_license,
    commons_license_from_metadata,
    commons_title_from_url,
    flickr_license_from_html,
    flickr_license_name,
)


def test_classify_license_open_families():
    for value in ("CC0 1.0", "Public domain", "CC BY 2.0", "CC BY-SA 4.0",
                  "https://creativecommons.org/licenses/by/4.0/"):
        assert classify_license(value) == OPEN, value


def test_classify_license_non_open_families():
    for value in ("CC BY-NC-SA 2.0", "CC BY-NC 4.0", "CC BY-ND 4.0",
                  "All Rights Reserved", "NonCommercial"):
        assert classify_license(value) == NON_OPEN, value


def test_classify_license_unknown():
    assert classify_license("") == UNKNOWN
    assert classify_license("Flickr licence 99") == UNKNOWN


def test_classify_license_no_restrictions_is_open():
    assert classify_license("No restrictions") == OPEN
    assert classify_license("No known copyright restrictions") == OPEN


def test_flickr_license_parsing():
    page = '..."license":1,"isVideo":false...'
    assert flickr_license_from_html(page) == 1
    assert flickr_license_name(1) == "CC BY-NC-SA 2.0"
    assert flickr_license_name(0) == "All Rights Reserved"
    assert flickr_license_from_html("no model") is None


def test_commons_title_and_metadata():
    url = "https://commons.wikimedia.org/wiki/File:18_Months_old_Norwegian_forest_cat..jpg"
    assert commons_title_from_url(url) == "File:18 Months old Norwegian forest cat..jpg"
    meta = {
        "LicenseShortName": {"value": "CC BY-SA 3.0"},
        "LicenseUrl": {"value": "https://creativecommons.org/licenses/by-sa/3.0/"},
        "Artist": {"value": '<a href="#">Alice</a> One'},
        "UsageTerms": {"value": "Creative Commons Attribution-ShareAlike 3.0"},
    }
    parsed = commons_license_from_metadata(meta)
    assert parsed["license"] == "CC BY-SA 3.0"
    assert parsed["author"] == "Alice One"
    assert parsed["classification"] == OPEN
