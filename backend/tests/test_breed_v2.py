"""Offline tests for Dataset v2 lockbox collection and partitioning."""
import hashlib
import io
import json
import random
import time
import urllib.error
from pathlib import Path

import pytest
from PIL import Image, ImageDraw

from backend.app.services.breed_dataset import append_manifest, dhash64, hamming, load_manifest
from backend.app.services.breed_v2_collection import (
    OpenverseClient,
    _commons_candidate,
    author_matches_any,
    author_key,
    collect_v2_candidates,
    diversity_tags,
    independence_report,
    list_openverse_candidates,
    order_diverse_candidates,
)
from backend.app.services.breed_v2_partition import apply_partition_assignments


def _block_image(seed):
    rnd = random.Random(seed)
    im = Image.new("RGB", (600, 600), (0, 0, 0))
    draw = ImageDraw.Draw(im)
    for _ in range(40):
        x, y = rnd.randrange(600), rnd.randrange(600)
        draw.rectangle([x, y, x + rnd.randrange(40, 220), y + rnd.randrange(40, 220)],
                       fill=(rnd.randrange(256), rnd.randrange(256), rnd.randrange(256)))
    return im


def _unique_images(n, start, avoid=()):
    out = []
    seed = start
    while len(out) < n:
        im = _block_image(seed)
        seed += 1
        h = dhash64(im)
        if all(hamming(h, dhash64(other)) > 10 for other in list(avoid) + out):
            out.append(im)
    return out


def _jpeg(im):
    buf = io.BytesIO()
    im.save(buf, format="JPEG", quality=90)
    return buf.getvalue()


def _candidate(title, url, author="New Photographer"):
    return {
        "title": title, "url": url, "description_url": "https://example.test/file",
        "author": author, "license": "CC BY-SA 4.0", "license_url": "",
        "width": 600, "height": 600, "mime": "image/jpeg",
        "retrieval": "subcategory", "source": "wikimedia-commons",
        "description": "", "categories": [], "category_path": ["Tonkinese"],
        "category_hint": "Tonkinese", "tags": [],
    }


class _Downloader:
    def __init__(self, blobs):
        self.blobs = blobs

    def __call__(self, url, destination):
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_bytes(self.blobs[url])


def test_author_matching_collapses_name_variants():
    assert author_matches_any("Dr Stephen Dann", [{"author": "Stephen Dann"}])
    assert author_matches_any("Elma from Reykjavík", [{"author": "Elma"}])
    assert not author_matches_any("Alice Smith", [{"author": "Bob Jones"}])
    assert author_key("Dr Stephen Dann") == author_key("Stephen Dann")


def test_diversity_tags_capture_tonkinese_strata():
    tags = diversity_tags(
        "File:Platinum mink Tonkinese kitten sleeping in window light.jpg",
        "adult profile outdoors daylight Tonkinese solid natural coat",
    )
    assert "mink" in tags["coat_pattern"]
    assert "platinum" in tags["coat_color"]
    assert "platinum-mink" in tags["coat_combo"]
    assert "kitten" in tags["age"] and "adult" in tags["age"]
    assert "sleeping" in tags["pose"] and "profile" in tags["pose"]


def test_order_diverse_candidates_front_loads_new_authors():
    candidates = [
        _candidate("File:a1.jpg", "a1", "Alice One"),
        _candidate("File:a2.jpg", "a2", "Alice One"),
        _candidate("File:b1.jpg", "b1", "Bob Two"),
        _candidate("File:c1.jpg", "c1", "Carol Three"),
    ]
    ordered = order_diverse_candidates(candidates, "tonkinese")
    first_three_authors = {author_key(c["author"]) for c in ordered[:3]}
    assert len(first_three_authors) == 3


def test_lockbox_collector_excludes_train_authors_and_caps(tmp_path):
    images = _unique_images(5, 500)
    blobs = {f"u{i}": _jpeg(im) for i, im in enumerate(images)}
    train_rows = [{
        "id": "train-1", "breed_id": "tonkinese", "author": "Known Trainer",
        "title": "File:known.jpg", "sha256": "0" * 64, "phash": "0" * 16,
    }]
    candidates = [
        _candidate("File:train author.jpg", "u0", "Known Trainer"),
        _candidate("File:new one.jpg", "u1", "Alice One"),
        _candidate("File:new two.jpg", "u2", "Alice One"),
        _candidate("File:new three.jpg", "u3", "Alice One"),
        _candidate("File:platinum mink tonkinese kitten.jpg", "u4", "Bob Two"),
    ]
    target = tmp_path / "lockbox"
    counts = collect_v2_candidates(
        "tonkinese", candidates,
        downloader=_Downloader(blobs), target_root=target,
        exclusion_rows=train_rows, quota=3, mode="lockbox",
        max_new_per_author=2, max_total_per_author=2,
    )
    assert counts["excluded_author"] == 1
    assert counts["written"] == 3
    rows = load_manifest(target / "manifest.jsonl")
    assert {r["partition"] for r in rows} == {"test"}
    assert {r["split"] for r in rows} == {"test_lockbox"}
    assert len({author_key(r["author"]) for r in rows}) == 2
    report = independence_report(rows, train_rows)
    assert report["clean"] is True


def test_independence_report_detects_author_overlap():
    report = independence_report(
        [{"id": "t1", "breed_id": "manx", "author": "Dr Stephen Dann",
          "title": "File:other.jpg", "sha256": "a" * 64, "phash": "f" * 16}],
        [{"id": "x1", "breed_id": "manx", "author": "Stephen Dann",
          "title": "File:train.jpg", "sha256": "b" * 64, "phash": "0" * 16}],
    )
    assert report["clean"] is False
    assert report["overlaps"]["author"] == ["t1"]


def test_commons_candidate_allows_kittens_but_rejects_foreign_breeds():
    page = {"title": "File:Tonkinese kitten.jpg", "categories": [{"*": "Category:Tonkinese"}],
            "imageinfo": [{"mime": "image/jpeg", "width": 900, "height": 900,
                           "thumburl": "thumb", "descriptionurl": "desc",
                           "extmetadata": {"Artist": {"value": "Alice"},
                                           "LicenseShortName": {"value": "CC BY-SA 4.0"},
                                           "ImageDescription": {"value": "platinum mink"}}}]}
    candidate = _commons_candidate(page, "subcategory", ["Tonkinese"], "tonkinese", "Tonkinese")
    assert candidate is not None
    assert candidate["diversity_tags"]["coat_pattern"] == ["mink"]
    foreign = json.loads(json.dumps(page))
    foreign["title"] = "File:Maine Coon Tonkinese mix.jpg"
    assert _commons_candidate(foreign, "subcategory", ["Tonkinese"], "tonkinese", "Tonkinese") is None
    localized = {
        "title": "File:Noorse-boskat wikipedia 1.JPG",
        "categories": [{"ns": 14, "title": "Category:Norwegian Forest Cat portraits"}],
        "imageinfo": [{"mime": "image/jpeg", "width": 480, "height": 640,
                       "thumburl": "thumb", "descriptionurl": "desc",
                       "extmetadata": {"Artist": {"value": "Wieke de Rijk"},
                                       "LicenseShortName": {"value": "CC BY 2.5"},
                                       "ImageDescription": {"value": "Noorse Boskat, head"}}}],
    }
    localized_candidate = _commons_candidate(
        localized, "search:norwegian forest cat", ["Norwegian Forest Cat"],
        "norwegian-forest-cat", "Norwegian Forest Cat",
    )
    assert localized_candidate is not None
    assert "Norwegian Forest Cat portraits" in localized_candidate["categories"]


def test_openverse_listing_excludes_flickr_provider_and_maps_licence():
    class FakeOpenverse:
        def api(self, params):
            assert params["license"] == "cc0,pdm,by,by-sa"
            # Flickr must never be requested, even if the caller passes it.
            assert params["source"] == "wordpress"
            return {"results": [
                {"id": "1", "title": "Norwegian Forest cat portrait", "creator": "Alice One",
                 "url": "https://example.test/cat.jpg", "foreign_landing_page": "https://example.test/1",
                 "license": "by", "license_version": "2.0", "license_url": "https://example.test/lic",
                 "width": 1024, "height": 768, "source": "wordpress",
                 "tags": [{"name": "skogkatt"}], "description": "indoor daylight"},
                {"id": "2", "title": "Norwegian Forest cat portrait", "creator": "Bob Two",
                 "url": "https://example.test/flickr-cat.jpg", "foreign_landing_page": "https://flickr.test/2",
                 "license": "by", "license_version": "4.0", "width": 1024, "height": 768,
                 "source": "flickr", "tags": [], "description": "indoor"},
                {"id": "3", "title": "Siamese fighting fish", "creator": "Carol Three",
                 "url": "https://example.test/fish.jpg", "license": "by",
                 "license_version": "4.0", "width": 1024, "height": 768,
                 "source": "wordpress", "tags": [], "description": "fish"},
            ]}

    rows = list_openverse_candidates(
        FakeOpenverse(), "norwegian-forest-cat", limit=10,
        sources=["flickr", "wordpress"],
    )
    assert len(rows) == 1
    assert rows[0]["license"] == "CC BY 2.0"
    assert rows[0]["source"] == "openverse"
    assert rows[0]["provider"] == "wordpress"
    assert set(rows[0]["diversity_tags"]["lighting_setting"]) == {"daylight", "indoor"}


def test_openverse_client_authenticates_and_refreshes_on_401(monkeypatch):
    client = OpenverseClient(min_interval=0, client_id="id", client_secret="secret")
    tokens = iter(["token-1", "token-2"])

    def fake_fetch():
        client._access_token = next(tokens)
        client._token_expires_at = time.monotonic() + 3600
        return client._access_token

    monkeypatch.setattr(client, "_fetch_token", fake_fetch)
    seen_auth = []

    def fake_open(url, *, headers=None, **kwargs):
        seen_auth.append((headers or {}).get("Authorization"))
        if len(seen_auth) == 1:
            raise urllib.error.HTTPError(url, 401, "Unauthorized", {}, None)
        return b'{"results": []}'

    monkeypatch.setattr(client, "_open", fake_open)
    assert client.api({"q": "Manx cat"}) == {"results": []}
    assert seen_auth == ["Bearer token-1", "Bearer token-2"]


def _partition_row(i, breed, author):
    digest = hashlib.sha256(f"{breed}-{author}-{i}".encode()).hexdigest()
    return {
        "id": digest, "breed_id": breed, "sha256": digest,
        "phash": format(i * 2654435761 & ((1 << 64) - 1), "016x"),
        "file": f"images/candidates/{breed}/{digest}.jpg",
        "title": f"File:{breed} {author} {i}.jpg", "author": author,
        "source": "wikimedia-commons", "asset_type": "animal_photograph",
        "review_status": "verified", "training_eligible": True,
        "individual_id": None, "cattery_id": None,
    }


def test_partition_assignment_is_author_disjoint_and_idempotent(tmp_path):
    rows = []
    first_names = ["Alice", "Bob", "Carol", "David", "Emma", "Frank",
                   "Grace", "Heidi", "Ivan", "Judy", "Karl", "Lena"]
    for breed_index, breed in enumerate(("manx", "tonkinese")):
        for author_index in range(6):
            author = f"{first_names[breed_index * 6 + author_index]} {breed} author"
            for i in range(2):
                rows.append(_partition_row(author_index * 2 + i + (0 if breed == "manx" else 100),
                                           breed, author))
    for row in rows:
        append_manifest(tmp_path / "manifest.jsonl", row)
    dry = apply_partition_assignments(tmp_path, apply=False)
    assert dry["changed"] == len(rows)
    assert not (tmp_path / "manifest.jsonl").read_text(encoding="utf-8").count('"partition"')

    applied = apply_partition_assignments(tmp_path, apply=True)
    assert applied["applied"] is True and applied["changed"] == len(rows)
    after = load_manifest(tmp_path / "manifest.jsonl")
    by_author = {}
    for row in after:
        by_author.setdefault(row["author"], set()).add(row["partition"])
    assert all(len(parts) == 1 for parts in by_author.values())
    assert {r["partition"] for r in after} == {"train", "val"}

    again = apply_partition_assignments(tmp_path, apply=True)
    assert again["changed"] == 0 and again["applied"] is False
    assert Path(tmp_path / "v2_partition_assignments.jsonl").exists()


def test_partition_refuses_independent_test_rows(tmp_path):
    row = _partition_row(1, "manx", "Alice")
    row.update({
        "partition": "test",
        "split": "test_lockbox",
        "lockbox_protocol": "breed-v2-test-lockbox-2026-12-07",
    })
    append_manifest(tmp_path / "manifest.jsonl", row)
    with pytest.raises(ValueError, match="independent-test"):
        apply_partition_assignments(tmp_path, apply=True)
    assert not (tmp_path / "v2_partition_assignments.jsonl").exists()
