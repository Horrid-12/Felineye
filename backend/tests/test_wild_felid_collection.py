"""Offline tests for wild Felidae staging collection (iNaturalist + GBIF)."""
import io
import json
import random
from pathlib import Path

import pytest
from PIL import Image, ImageDraw

from backend.app.services.breed_dataset import dhash64, hamming, load_manifest
from backend.app.services.wild_felid_collection import (
    SMITHSONIAN_SEARCH_API,
    collect_wild_felid_media,
    list_bioimages_candidates,
    list_gbif_candidates,
    list_inaturalist_candidates,
    list_smithsonian_candidates,
)

REPO = Path(__file__).resolve().parents[2]


def _block_image(seed):
    rnd = random.Random(seed)
    im = Image.new("RGB", (600, 600), (0, 0, 0))
    draw = ImageDraw.Draw(im)
    for _ in range(40):
        x, y = rnd.randrange(600), rnd.randrange(600)
        draw.rectangle([x, y, x + rnd.randrange(40, 220), y + rnd.randrange(40, 220)],
                       fill=(rnd.randrange(256), rnd.randrange(256), rnd.randrange(256)))
    return im


def _unique_images(n, start):
    out = []
    seed = start
    while len(out) < n:
        im = _block_image(seed)
        seed += 1
        h = dhash64(im)
        if all(hamming(h, dhash64(other)) > 10 for other in out):
            out.append(im)
    return out


def _jpeg(im):
    buf = io.BytesIO()
    im.save(buf, format="JPEG", quality=90)
    return buf.getvalue()


def _inat_client(photos):
    class FakeInat:
        def api(self, url, params):
            assert params["quality_grade"] == "research"
            assert "cc-by-nc" not in params["photo_license"]
            return {"results": [{
                "id": 9001, "uri": "https://www.inaturalist.org/observations/9001",
                "quality_grade": "research", "observed_on": "2026-05-01",
                "description": "wild cat",
                "place_guess": "Somewhere", "geojson": {"coordinates": [1.0, 2.0]},
                "user": {"login": "observer"},
                "photos": photos,
            }]}

    return FakeInat()


def test_inaturalist_listing_keeps_licensed_photos_and_drops_coordinates():
    photos = [
        {"id": 1, "license_code": "cc-by",
         "attribution": "(c) Graham Whittaker, some rights reserved (CC BY)",
         "url": "https://inat.test/photos/1/square.jpg",
         "original_dimensions": {"width": 800, "height": 600}},
        {"id": 2, "license_code": "cc-by-nc",
         "attribution": "(c) Someone, some rights reserved (CC BY-NC)",
         "url": "https://inat.test/photos/2/square.jpg",
         "original_dimensions": {"width": 800, "height": 600}},
        {"id": 3, "license_code": "cc0", "attribution": "",
         "url": "https://inat.test/photos/3/square.jpg",
         "original_dimensions": {"width": 120, "height": 90}},
    ]
    rows = list_inaturalist_candidates(
        _inat_client(photos), "panthera-uncia", "Panthera uncia", 74831, limit=10)
    assert len(rows) == 1
    row = rows[0]
    assert row["source"] == "inaturalist"
    assert row["author"] == "Graham Whittaker"
    assert row["license"] == "CC BY"
    assert row["url"].endswith("/original.jpg")
    assert row["description_url"].endswith("/observations/9001")
    assert "geojson" not in row and "coordinates" not in row


def test_gbif_listing_filters_nc_media_and_missing_creators():
    class FakeGbif:
        def api(self, url, params):
            assert params["mediaType"] == "StillImage"
            return {"results": [{
                "key": 555, "basisOfRecord": "HUMAN_OBSERVATION",
                "eventDate": "2026-04-02T10:00:00",
                "references": "https://www.gbif.org/occurrence/555",
                "institutionCode": "iNaturalist",
                "media": [
                    {"identifier": "https://gbif.test/ok.jpg", "creator": "Alice One",
                     "license": "http://creativecommons.org/licenses/by-sa/4.0/",
                     "width": 900, "height": 700},
                    {"identifier": "https://gbif.test/nc.jpg", "creator": "Bob Two",
                     "license": "http://creativecommons.org/licenses/by-nc/4.0/"},
                    {"identifier": "https://gbif.test/noauthor.jpg", "creator": "",
                     "license": "http://creativecommons.org/licenses/by/4.0/"},
                ],
            }]}

    rows = list_gbif_candidates(FakeGbif(), "panthera-uncia", "Panthera uncia", 74831, limit=10)
    assert len(rows) == 1
    assert rows[0]["license"] == "CC BY-SA 4.0"
    assert rows[0]["author"] == "Alice One"
    assert rows[0]["description_url"] == "https://www.gbif.org/occurrence/555"
    assert rows[0]["observed_on"] == "2026-04-02"


def _candidate(url, author, external_id):
    return {"url": url, "author": author, "external_id": external_id,
            "source": "inaturalist", "provider": "inaturalist",
            "license": "CC BY", "license_url": "", "title": "cat",
            "description_url": "https://example.test/1", "description": "",
            "quality_grade": "research", "observed_on": "2026-01-01",
            "retrieval": "inat:taxon", "width": 600, "height": 600}


def test_catalog_taxon_ids_match_resolved_file():
    catalog = json.loads((REPO / "backend/app/data/species_catalog.json").read_text(encoding="utf-8"))
    resolved = json.loads((REPO / "backend/app/data/taxon_ids.json").read_text(encoding="utf-8"))["species"]
    assert {s["id"] for s in catalog["species"]} == set(resolved)
    for species in catalog["species"]:
        row = resolved[species["id"]]
        assert species["scientific_name"] == row["scientific_name"]
        assert species["inaturalist_taxon_id"] == row["inaturalist_taxon_id"]
        assert species["gbif_taxon_key"] == row["gbif_taxon_key"]
    inat = [s["inaturalist_taxon_id"] for s in catalog["species"]]
    gbif = [s["gbif_taxon_key"] for s in catalog["species"]]
    assert len(set(inat)) == len(inat)
    assert len(set(gbif)) == len(gbif)


def test_collector_writes_pending_staging_rows_and_caps_authors(tmp_path):
    images = _unique_images(4, 900)
    blobs = {f"u{i}": _jpeg(im) for i, im in enumerate(images)}
    candidates = [
        _candidate("u0", "Alice One", "1"),
        _candidate("u1", "Alice One", "2"),
        _candidate("u2", "Alice One", "3"),
        _candidate("u3", "Bob Two", "4"),
    ]
    counts = collect_wild_felid_media(
        "panthera-uncia", "Panthera uncia", candidates,
        downloader=lambda url, dest: dest.write_bytes(blobs[url]),
        staging_root=tmp_path / "wild", quota=4, max_new_per_author=2,
    )
    assert counts["capped_author"] == 1
    assert counts["written"] == 3
    rows = load_manifest(tmp_path / "wild/manifest.jsonl")
    assert {row["review_status"] for row in rows} == {"pending"}
    assert {row["training_eligible"] for row in rows} == {False}
    assert {row["partition"] for row in rows} == {"staging"}
    assert all(row["dataset"] == "wild-felid" for row in rows)


def test_collector_refuses_breed_roots(tmp_path):
    with pytest.raises(ValueError):
        collect_wild_felid_media(
            "panthera-uncia", "Panthera uncia", [],
            downloader=lambda url, dest: None,
            staging_root=tmp_path / "breed-v1" / "staging",
        )

def test_inaturalist_pagination_expands_beyond_first_page():
    class FakeInat:
        def __init__(self):
            self.pages = []

        def api(self, url, params):
            self.pages.append((params["page"], params["per_page"]))
            page = params["page"]
            return {"results": [{
                "id": 100 + page,
                "uri": f"https://www.inaturalist.org/observations/{100 + page}",
                "quality_grade": "research",
                "user": {"login": "observer"},
                "photos": [{
                    "id": page,
                    "license_code": "cc-by",
                    "attribution": "(c) Alice One, some rights reserved (CC BY)",
                    "url": f"https://inat.test/photos/{page}/square.jpg",
                    "original_dimensions": {"width": 800, "height": 600},
                }],
            }]}

    client = FakeInat()
    rows = list_inaturalist_candidates(
        client, "panthera-uncia", "Panthera uncia", 74831,
        limit=2, per_page=1,
    )
    assert len(rows) == 2
    assert client.pages == [(1, 1), (2, 1)]
    assert {row["external_id"] for row in rows} == {"101:1", "102:2"}


def test_gbif_offset_pagination_expands_beyond_first_page():
    class FakeGbif:
        def __init__(self):
            self.offsets = []

        def api(self, url, params):
            self.offsets.append(params["offset"])
            offset = params["offset"]
            return {"endOfRecords": False, "results": [{
                "key": 900 + offset,
                "basisOfRecord": "HUMAN_OBSERVATION",
                "eventDate": "2026-04-02T10:00:00",
                "references": f"https://www.gbif.org/occurrence/{900 + offset}",
                "institutionCode": "iNaturalist",
                "media": [{
                    "identifier": f"https://gbif.test/{offset}.jpg",
                    "creator": "Alice One",
                    "license": "http://creativecommons.org/licenses/by/4.0/",
                    "width": 900, "height": 700,
                }],
            }]}

    client = FakeGbif()
    rows = list_gbif_candidates(
        client, "panthera-uncia", "Panthera uncia", 74831,
        limit=2, page_size=1,
    )
    assert len(rows) == 2
    assert client.offsets == [0, 1]
    assert {row["external_id"] for row in rows} == {"900:0", "901:0"}


def test_smithsonian_listing_checks_record_and_media_licences():
    class FakeSmithsonian:
        def api(self, url, params):
            assert url == SMITHSONIAN_SEARCH_API
            assert "Panthera uncia" in params["q"]
            assert params["api_key"] == "test-key"
            return {"response": {"rowCount": 3, "rows": [
                {
                    "id": "record-a", "title": "Panthera uncia",
                    "content": {
                        "freetext": {"name": [{"label": "Photographer",
                                               "content": "Alice One"}]},
                        "descriptiveNonRepeating": {
                            "record_ID": "record-a",
                            "record_link": "https://www.si.edu/object/record-a",
                            "metadata_usage": {"access": "CC0"},
                            "unit_code": "NMNHMAMMALS",
                            "online_media": {"media": [
                                {"id": "m1", "type": "Images",
                                 "usage": {"access": "CC0"},
                                 "content": "https://ids.test/m1",
                                 "width": 1000, "height": 800,
                                 "resources": [{"label": "High-resolution JPEG",
                                                "url": "https://ids.test/m1-hi.jpg",
                                                "width": 1200, "height": 900}]},
                                {"id": "m2", "type": "Images",
                                 "usage": {"access": "CC BY-NC 4.0"},
                                 "content": "https://ids.test/m2",
                                 "width": 1000, "height": 800},
                            ]},
                        },
                    },
                },
                {
                    "id": "record-b", "title": "Panthera uncia skull",
                    "content": {
                        "freetext": {},
                        "descriptiveNonRepeating": {
                            "record_ID": "record-b",
                            "record_link": "https://www.si.edu/object/record-b",
                            "metadata_usage": {"access": "CC0"},
                            "online_media": {"media": [{
                                "id": "m3", "type": "Images",
                                "usage": {"access": "CC0"},
                                "content": "https://ids.test/m3",
                                "width": 1000, "height": 800,
                            }]},
                        },
                    },
                },
                {
                    "id": "record-c", "title": "Panthera uncia",
                    "content": {
                        "freetext": {"name": [{"label": "Creator", "content": "Bob Two"}]},
                        "descriptiveNonRepeating": {
                            "record_ID": "record-c",
                            "record_link": "https://www.si.edu/object/record-c",
                            "metadata_usage": {"access": "CC BY-NC"},
                            "online_media": {"media": [{
                                "id": "m4", "type": "Images",
                                "usage": {"access": "CC0"},
                                "content": "https://ids.test/m4",
                                "width": 1000, "height": 800,
                            }]},
                        },
                    },
                },
            ]}}

    rows = list_smithsonian_candidates(
        FakeSmithsonian(), "panthera-uncia", "Panthera uncia",
        api_key="test-key", limit=10,
    )
    assert len(rows) == 1
    row = rows[0]
    assert row["source"] == "smithsonian"
    assert row["provider"] == "NMNHMAMMALS"
    assert row["author"] == "Alice One"
    assert row["license"] == "CC0 1.0"
    assert row["url"] == "https://ids.test/m1-hi.jpg"
    assert row["width"] == 1200 and row["height"] == 900
    assert row["description_url"] == "https://www.si.edu/object/record-a"
    assert "decimalLatitude" not in row and "coordinates" not in row


def test_bioimages_listing_accepts_open_terms_and_rejects_nc_or_missing_author():
    header = (
        "dcterms_title|dcterms_identifier|dcterms_description|ac_caption|"
        "xmpRights_Owner|photoshop_Credit|dc_rights|ac_attributionLinkURL|"
        "ac_hasServiceAccessPoint|usageTermsIndex|exif_PixelXDimension|"
        "exif_PixelYDimension|dwc_decimalLatitude|dwc_decimalLongitude\n"
    )
    csv_text = header + "\n".join([
        "Panthera uncia (Felidae) - whole animal|http://bioimages.test/1|"
        "Image of Panthera uncia||Alice One|||http://bioimages.test/1.htm|"
        "https://zenodo.test/1.jpg|1|1000|800|12.3|45.6",
        "Panthera uncia (Felidae) - head|http://bioimages.test/2|"
        "Image of Panthera uncia||Bob Two|||http://bioimages.test/2.htm|"
        "https://zenodo.test/2.jpg|3|1000|800|12.3|45.6",
        "Panthera uncia (Felidae) - body|http://bioimages.test/3|"
        "Image of Panthera uncia||public domain||Public Domain|"
        "http://bioimages.test/3.htm|https://zenodo.test/3.jpg|0|1000|800|12.3|45.6",
        "Panthera leo (Felidae) - whole animal|http://bioimages.test/4|"
        "Image of Panthera leo||Carol Three|||http://bioimages.test/4.htm|"
        "https://zenodo.test/4.jpg|1|1000|800|12.3|45.6",
        "Panthera uncia (Felidae) - paw|http://bioimages.test/5|"
        "Image of Panthera uncia||Dana Four|||http://bioimages.test/5.htm|"
        "https://zenodo.test/5.jpg|0|1000|800|12.3|45.6",
    ])

    class FakeBioimages:
        def text(self, url):
            assert url.endswith("images.csv")
            return csv_text

    rows = list_bioimages_candidates(
        FakeBioimages(), "panthera-uncia", "Panthera uncia", limit=10)
    assert len(rows) == 2
    by_id = {row["external_id"]: row for row in rows}
    assert by_id["http://bioimages.test/1"]["license"] == "CC BY 4.0"
    assert by_id["http://bioimages.test/5"]["license"] == "CC0 1.0"
    assert all(row["source"] == "bioimages" for row in rows)
    assert all("dwc_decimalLatitude" not in row for row in rows)
    assert all(row["author"] in {"Alice One", "Dana Four"} for row in rows)
