# Breed Dataset — Collection Pipeline

**Date:** 2026-11-10 (updated 2026-12-03) · **Status:** Infrastructure ready; pilot collected and reviewed. Stored-file metadata repaired; individual/cattery annotation and a contested-row second-review gallery added. No training, no production change.

## How to run

```powershell
# Round 2: collection-gap report only (no network)
backend\.venv\Scripts\python.exe backend\scripts\collect_breed_dataset.py --gaps

# Round-2 top-up: 20 *new* candidates each for the two priority breeds
backend\.venv\Scripts\python.exe backend\scripts\collect_breed_dataset.py --breeds siamese,manx --per-breed 20

# Rewrite width/height/bytes/format from the decoded files (no network; --dry-run first)
backend\.venv\Scripts\python.exe backend\scripts\collect_breed_dataset.py --repair-metadata --dry-run
backend\.venv\Scripts\python.exe backend\scripts\collect_breed_dataset.py --repair-metadata

# Quality audit of already-collected rows (no network; --dry-run to preview)
backend\.venv\Scripts\python.exe backend\scripts\collect_breed_dataset.py --audit-quality
backend\.venv\Scripts\python.exe backend\scripts\collect_breed_dataset.py --reject-flagged --reviewer quality-gate

# Record source-stated grouping IDs, then rebuild the review galleries
backend\.venv\Scripts\python.exe backend\scripts\review_breed_candidates.py annotate --image <sha256> --individual-id <id> --cattery-id <id> --note "<source>"
backend\.venv\Scripts\python.exe backend\scripts\review_breed_candidates.py gallery --status contested

# Progress only (no network)
backend\.venv\Scripts\python.exe backend\scripts\collect_breed_dataset.py --offline-report
```

`--per-breed` is **new candidates collected by this run**, not the breed total.
A thin breed is topped up even if it already has 25 rows (including rejected
ones). Use `--gaps` to see how many eligible photos are still missing.

**Outputs** (`backend/datasets/breed-v1/`, images gitignored; manifest tracked):
- `manifest.jsonl` — one JSON row/image: `id` (=SHA-256), `breed_id`, `split`, `file`, `sha256`, `phash` (dHash-64), `source`, `title`, `description_url`, `author`, `license`, `license_url`, `attribution_required`, `width`, `height`, `bytes`, `format`, `label_confidence`, `review_status`, `reviewers`, `asset_type`, `training_eligible`, `exclusion_reason`, `audit_reason`, `collected_at`, `category_hint`, `retrieval` (category/subcategory/search), `individual_id`, `cattery_id`, `group_notes`, `quality` (colour profile) and `quality_flags`.
  - `width`/`height`/`bytes`/`format` always describe the **stored thumbnail**, not the Commons original. `--repair-metadata` backfills rows written before this was fixed.
  - `individual_id`/`cattery_id` are source-stated identifiers, not guesses. Record them with `review_breed_candidates.py annotate`; they union training groups so one cat or one cattery cannot straddle a split. `null` means the source did not state it.
- `progress.json` — per-breed candidates vs 230 target + shortage.
- `collection_gap.json` — round-2 gap: eligible photos, target (default 30), remaining and estimated new candidates per priority breed.
- `images/candidates/{breed_id}/{sha256}.jpg` — always `unverified`, never `train`.

**Safety rails baked in:**
- Rate limit (`--min-interval` 2.0 s API / 0.6 s downloads) + 4 retries with `Retry-After` backoff on 429/5xx.
- Licence filter: accepts Public domain / CC0 / CC BY / CC BY-SA only; rejects NC, ND, missing author or licence, unrecognised terms.
- Integrity: Pillow verify + decode; JPEG/PNG only; both dimensions ≥400px; junk-title tokens (logo/map/artwork/museum/specimen…) skipped.
- Re-collection guard: exact SHA-256, frozen legacy-86 hashes, existing Commons titles, and dHash-64 near-duplicates (≤5 bits on 8×8 gray) all skip before a file is written.
- Colour gate: a photo must carry usable colour. White-balanced colour fraction and hue spread reject greyscale and sepia/duotone scans before they reach the manifest (`rejected_monochrome`).
- Relevance gate: Commons search fallback rows must name the breed in the file title, and titles naming vehicles/races/sports/memorials or a different breed (Cymric, bobtails) are dropped (`rejected_irrelevant`). Direct category and subcategory members keep the category hint but still drop irrelevant titles.
- Category recursion to **two** subcategory levels + paginated Commons `filetype:bitmap` search fallback so thin categories don't starve (Norwegian Forest cats = 0 files + 1 subcat; Manx files most photos under `Black tabby Manx cats → Black blotched tabby Manx cats`). Artwork/culture subcategories are never entered. Listing limits are capped at the Commons maximum of 500 per response.

**What this is not:** a labelling tool. Rows stay `candidates/unverified` with empty `reviewers` until a review pass (single reviewer by default; set `REVIEW_APPROVALS_REQUIRED=2` for dual sign-off). Do not promote to train/val/test splits from this script.

## Quality gates (round 2, added after batch 1)

Batch 1 (2026-11-10, 50 candidates) was unusable: 23 of the 25 Siamese rows were 1920s plates, book scans and B&W press photos, and 13 of the 25 Manx rows were Isle of Man TT motorcycles, Cymric/Owyhee Bob mislabels and portraits. Coat colour is a primary Siamese/Manx cue, so a monochrome scan cannot be labelled at all, and a motorcycle is not a cat photo however colourful it is.

**Colour gate** (`colour_profile` / `monochrome_reason`): sample to 160 px, apply a grey-world white balance (removes a global sepia cast), then count pixels with chroma ≥20 and value ≥45. A real colour photo keeps a broad hue spread; a B&W or sepia scan loses its tint and collapses to grey. Reject when `colour_fraction < 0.02` (greyscale) or `colour_fraction < 0.06` with `hue_entropy < 2.2` and `dominant_share ≥ 0.45` (toned monochrome). Calibrated on the pilot and batch 1: every historical B&W/sepia row sits below the line, while the pilot's colour photos keep ≥6 hue bins. Two already-verified but genuinely near-grey NFO photos are flagged too — the gate is deliberately conservative and only blocks **new** rows.

**Relevance gate** (`title_is_irrelevant`, `title_mentions_breed`, `title_has_foreign_breed`, `title_has_cat_context`): search-derived rows must contain the breed token as a whole word **and** a cat-context word (so "MV Manxman", "1966 Manx" the dune buggy and "Siamese fighting fish" are not cats); category and subcategory rows are trusted as retrieval hints. Titles naming motorcycles, races, ships, railways, sports, memorials, livestock (sheep/horses/cattle) or a different breed (Cymric, Owyhee/Mountain/Pixie-Bob, bobtails) are dropped everywhere, and foreign/artwork subcategories are not recursed into.

`--audit-quality` recomputes `quality_flags` on every existing row without deleting anything or inventing a review. `--reject-flagged` records a normal `rejected` verdict from the `quality-gate` reviewer for pending flagged rows; files, manifest rows and provenance stay. Reversing one needs a second reviewer, like any decision. The colour check runs after download (the thumb URL is all we have), so rejected scans still cost one fetch.

**Tests:** `backend\.venv\Scripts\python.exe -m pytest backend/tests/test_breed_collection.py backend/tests/test_collection_gap.py -q` — offline (mocked images, licence matrix, hash/dHash, manifest, progress, legacy-set size guard, gap math/exclusions, priority order, per-run semantics, colour/relevance gates, two-level category recursion, search pagination, quality audit and flagged-row rejection).

## Round-2 result (2026-11-12)

| Breed | Listings found | New candidates | Notes |
| --- | --- | --- | --- |
| Siamese | 224 | **40** | 4 monochrome, 4 legacy overlap, 3 licence, 2 near-dupe skipped; 50 already collected |
| Manx | 33 | **5** | 27 already collected; 1 licence + 1 legacy overlap skipped |

The Siamese top-up is healthy: every new row is a colour photo and `--audit-quality` leaves it flag-free. **Manx is the limiting case** — Wikimedia Commons exposes only ~33 usable listings across the whole category tree and search, so a repeat run always skips the same titles. Manx cannot reach 30 eligible photographs from Commons alone; it needs a second source or an accepted lower target.

Nothing was promoted: all 45 new rows are `pending` / `candidates` / `unverified` / `training_eligible=false`.

## Round-3 top-up (2026-12-03)

The target was 80 additional eligible photos (Siamese +26, Manx +21, NFO +14,
Tonkinese +13) to reach 25–30/breed. Review is now complete:
**303/303 rows have a final status, with 206 verified and 71 training-eligible**.
Automated `quality-gate` flags are retained in the append-only log but do not
count as a second human reviewer; your human decision supersedes them.

| Breed | Listings scanned | New candidates | Skipped / rejected | Eligible after | Remaining to 30 |
| --- | ---: | ---: | --- | ---: | ---: |
| Siamese | 300 | **30** | 76 already, 6 monochrome, 4 legacy, 2 licence, 1 near-dupe | 4 | 26 |
| Manx | 33 | **0** | 31 already, 1 licence, 1 legacy | 9 | 21 |
| Norwegian Forest Cat | 49 | **30** | 1 near-dupe, 1 monochrome | 16 | 14 |
| Tonkinese | 65 (+ first pass) | **13** | 15 already, 2 legacy, 1 monochrome | 17 | 13 |
| Siberian | 100 | **10** | 3 already, 1 legacy | 24 | 6 |
| **Total** | | **83** | | **71** | **79** |

All 83 new rows decode, match their stored metadata, and passed the collector
colour and relevance gates. Review galleries:
`review_gallery--{breed}-pending.html` plus `review_gallery-contested.html`.
All rows now have a final status. The three Manx quality-gate conflicts resolve
to your human decisions; they are not treated as unresolved human disputes.

**Source feasibility (measured, not estimated):**

- **Manx cannot reach 30 from Wikimedia Commons.** The whole category tree
  exposed only 33 listings; 31 were already collected and the other two were
  rejected. A repeat run returns the same titles. The +21 target needs a
  breeder-consented second source or an accepted lower target.
- **Siamese cannot reach +26 from Commons alone.** 300 listings were scanned;
  76 were already collected. At the pilot's 4.4% eligible yield, +26 needs about
  586 new candidates, which Commons does not expose. The 30 new rows are a
  top-up, not a solution.
- **NFO, Tonkinese and Siberian candidates can plausibly close their gaps** if
  review approves them at the observed prior yields (0.64 / 0.68 / 0.96). That
  still depends on human review, not on more scraping.

**Conclusion:** the 80-eligible target is not reachable from Commons in one
round. Source Manx and Siamese externally with recorded consent. Freeze and rerun
the author-held-out comparison only after the new rows are collected and
reviewed; the
current comparison remains the 2026-11-14 result (fine-tuned head 62.9% vs
shipped 14.3% top-1), not a new claim.

## Tonkinese follow-up (2026-12-03)

Collected 10 additional Wikimedia Commons Tonkinese candidates to address the
breed estimator's weak confidence. One monochrome candidate was rejected by the
collector; 10 rows were written. All 10 were human-reviewed on 2026-12-05 and
approved, but with `asset_type: unknown`, so they are verified yet still
`training_eligible: false`. No training or classifier change was started.

The manifest now contains 313 rows, all human-reviewed: 227 verified,
77 rejected and 9 ambiguous, with 0 pending. The 20 Siamese rows previously
rejected only by the automated `quality-gate` were also human-reviewed on
2026-12-05 (11 approved, 6 rejected, 3 ambiguous; 2 became
training-eligible). The new Tonkinese rows are ordinary Commons candidates
with source title, author, licence, dimensions, hash and stored-file
provenance. They are not breeder-consented records.

**Asset classification (2026-12-05):** the 21 verified Tonkinese rows left at
`asset_type: unknown` were each viewed and classified as
`animal_photograph` (append-only `asset_types.jsonl`, reviewer `opencode`;
latest entry wins if reclassified). Tonkinese training-eligible images rose
17 → 38 and the dataset total to 94. This is an image count, not distinct
specimens: several rows are crops of a single photo or same-author/same-cat
series and `individual_id` is still unrecorded, so grouped splitting by
author remains necessary.

**Specimen identity (2026-12-06):** evidence-backed `individual_id`s were
assigned to same-cat series (named multi-photo cats, same-photo crop pairs,
same-session series) — 18 individuals covering 57/222 eligible images, with
the remaining 165 explicitly unknown. Rules, coverage table, deliberate
unknowns and split-safety guarantees: `Documentation/Specimen-Identity.md`.
Image counts above are not specimen counts.

**Asset classification, remaining breeds (2026-12-05):** all 128 remaining
verified+`unknown` rows (Siamese 72, Norwegian Forest Cat 27, Manx 19,
Siberian 10) were viewed on labeled contact sheets and classified per image
via `classify_assets(image_ids=...)`: 120 `animal_photograph` and
8 `historical_photograph` (the B&W Anne Adams, Bill Watterson, Gabinio and
Paolo Monti photographs, plus the vintage Amy Carter studio portrait).
Training-eligible images are now Siamese 78, Norwegian Forest Cat 44,
Tonkinese 38, Siberian 34 and Manx 28 (222 total), with no
verified+`unknown` rows left. As above, these are image counts: same-cat
series dominate several breeds (e.g. the NFO household set and the Siamese
cat-show series), so unique-specimen counts are much lower until
`individual_id`/`cattery_id` are recorded and grouped splitting applied.

**Metadata repair (2026-12-03):** the collector now writes decoded thumbnail
width/height/bytes/format, and `--repair-metadata` rewrote all 220 pre-existing
rows. Zero rows now disagree with their stored file. Two Tonkinese rows whose
Commons titles name “chatterie de l’Esprit d’Edenvane” carry an explicit
`cattery_id=edenvane`; no individual IDs were invented.

## Pilot report

See `Documentation/Breed-Dataset-Pilot-Report.md` for the 2026-11-09 pilot (125 candidates, 25/breed × 5).
