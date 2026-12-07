# Breed Dataset v2 — Targeted Collection and Independent Test Lockbox

Date: 2026-12-07. Builds on the Dataset v1 freeze
(`breed-v1-freeze-2026-12-06`) and its author-held-out comparison, which
exposed a severe Norwegian Forest Cat author dependency (one author =
28/44 images) and weak Manx/Tonkinese evidence. No production model,
threshold, XP or discovery code was changed.

## Protocol (locked before evaluation)

- **Train/val pool:** the breed-v1 manifest (313 rows) plus targeted v2
  train candidates, partitioned author-disjoint into train/val with
  `backend/scripts/assign_v2_partitions.py` (seed 20261207, ~22% val).
  Assignments are append-only in `v2_partition_assignments.jsonl`; locked
  rows never move. Frozen as `breed-v2-train-freeze-2026-12-07`
  (185 images) and `breed-v2-val-freeze-2026-12-07` (57 images), both
  checksum-verified.
- **Test lockbox:** a separate root, `backend/datasets/breed-v2-test/`,
  collected prospectively after the v1 comparison. Candidates whose
  author (name-variant aware), title, SHA-256 or pHash (≤10) matched the
  training pool, or the historical validation set, were excluded before
  download. Rows carry `partition="test"` and enter no training freeze.
  Frozen as `breed-v2-test-freeze-2026-12-07` (35 images).
- **Collection:** `backend/scripts/collect_breed_v2.py` over Wikimedia
  Commons (deep category BFS + targeted search) and Openverse
  (CC0/PDM/CC BY/CC BY-SA only), with per-author caps and metadata-tag
  novelty ordering (coat colour/pattern, age, pose, lighting/setting from
  titles, descriptions, categories and tags). Selection never uses model
  outputs.
- **Review:** every candidate was visually inspected (contact sheets) and
  decided in the append-only review log (reviewer `opencode`; the solo
  human reviewer can override). Manx required a visible rump/tail;
  Tonkinese required separation from Siamese (aqua eyes / soft points /
  mink context). Ambiguous images stay in the manifest, never eligible.

## Test lockbox outcome

77 candidates reviewed → **35 eligible** (35 authors, 35 author groups):

| Breed | Candidates | Eligible | Authors | Notes |
| --- | ---: | ---: | ---: | --- |
| Manx | 15 | **2** | 2 | below the 5-group floor — see below |
| Norwegian Forest Cat | 12 | 11 | 11 | 11 first-time authors; Elma excluded |
| Tonkinese | 18 | **3** | 3 | below the 5-group floor — see below |
| Siamese | 20 | 12 | 12 | |
| Siberian | 12 | 7 | 7 | one wild-tiger false hit rejected |

Independence vs the 347-row training pool: clean (0 SHA/title/author/
individual/cattery overlaps, 0 near-duplicate pairs). Eligible sources:
Wikimedia Commons 19, Openverse (mostly Flickr) 16.

**Manx and Tonkinese public-source exhaustion is real.** Commons Manx
categories expose a handful of files, most already in v1, historical
validation or artwork; Openverse Manx results concentrate on a few
authors/cats whose tails are not assessable. Tonkinese colour categories
are dominated by two training authors; most fresh Openverse “Tonkinese”
photos are dark-pointed Siamese-like cats that fail the separation check.
The remaining path for both breeds is breeder-consented intake, extended
in this change to all five study breeds with optional coat pattern/colour,
age class, pose and lighting fields on animals and photographs
(`backend/app/services/breeder_collection.py`, Dataset Studio). No
breeder rows existed at audit time; none were invented.

## Train-pool top-up

34 targeted train candidates (Manx 13, Norwegian Forest 9, Tonkinese 12)
→ 20 eligible (Manx 4, NFO 9, Tonkinese 7), including new NFO authors
(Bfe, Guni Abel, Ocdp, Keegan, Pieter Lanser) and pattern-verified
Tonkinese (lilac/blue mink, blue tabby mink, Pamela Anderson). The Archi
White series (3 photos, one registered cat) carries
`individual_id=tonkinese-beautyburm-archi-white`. Lockbox authors were
excluded from train collection.

Author-disjoint partition result: train 185 images (Manx 24, NFO 41,
Siamese 60, Siberian 25, Tonkinese 35); val 57 (8/12/18/9/10). Train
author diversity is uneven (Siberian train = 3 large author groups),
reported in the comparison limitations.

## Reproduce

```
backend\.venv\Scripts\python.exe backend\scripts\collect_breed_v2.py --dry-run
backend\.venv\Scripts\python.exe backend\scripts\assign_v2_partitions.py --apply
backend\.venv\Scripts\python.exe backend\scripts\freeze_breed_dataset.py --source backend/datasets/breed-v1 --version breed-v2-train-freeze-2026-12-07 --partition train
backend\.venv\Scripts\python.exe backend\scripts\freeze_breed_dataset.py --source backend/datasets/breed-v2-test --version breed-v2-test-freeze-2026-12-07 --partition test
```

Images are gitignored (manifests/reviews tracked), frozen snapshots carry
`checksums.sha256`. The lockbox must stay out of every future training
freeze; its authors are excluded from train collection by construction.
