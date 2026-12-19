# Dataset Readiness Audit — 272-record proposal (manifest `breed-v1-proposed`)

**Generated:** 2026-12-19 · **Verdict:** `READY_FOR_APPROVAL_WITH_WARNINGS`

This is a proposal audit for the 272-record eligible pool only. No immutable snapshot has been created from this proposal (the earlier 222-image `breed-v1-freeze-2026-12-06` and v2 freezes remain separate snapshots), and no training has been started; approval is required before freezing.

## Blockers

- None. All mechanical checks pass (sync, files, groups).

## Warnings

- manx: 23/35 eligible labels are category-only evidence (66%)
- norwegian-forest-cat: 56/59 eligible labels are category-only evidence (95%)
- siamese: 57/86 eligible labels are category-only evidence (66%)
- siberian: 34/42 eligible labels are category-only evidence (81%)
- 212/272 eligible images have unknown individual identity (78%)
- no breeder-attested rows yet; all eligible labels rest on Commons cattery/institutional/named or category evidence

## Integrity checks

- Manifest rows: 374; review-status mismatches: 0; eligibility mismatches: 0; missing image files: 0.
- Provenance completeness over eligible images: license 100%, author 100%, description URL 92%; breeder-consented rows: 0.
- Exact duplicate rows: 0; near-duplicate/same-title groups: 221 atomic image groups for 272 eligible images (21 multi-image groups, largest 10).
- Resolution buckets: {'1000_1999': 3, '400_799': 196, '800_999': 67, 'ge_2000': 6}.
- Greyscale-by-pixels: 2; collector quality flags: {'greyscale': 10, 'toned_monochrome': 1, 'foreign_breed': 3}.

## Breed evidence quality (eligible images)

| Breed | Eligible | Breeder-attested | Cattery | Named specimen | Institutional | Category-only (insufficient) | Title does not name breed |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| manx | 35 | 0 | 0 | 6 | 6 | 23 | 2 |
| norwegian-forest-cat | 59 | 0 | 1 | 2 | 0 | 56 | 40 |
| siamese | 86 | 0 | 0 | 25 | 4 | 57 | 47 |
| siberian | 42 | 0 | 1 | 7 | 0 | 34 | 21 |
| tonkinese | 50 | 0 | 14 | 14 | 0 | 22 | 31 |

Priority breeds (Manx, Tonkinese, Norwegian Forest Cat) — weakest evidence concentrates in category-only rows. Largest category-only authors per breed:

- **manx** (23 insufficient): EliasAlucard at English Wikipedia ×2, Desaix83, d'après le travail d'Heikki Siltala ×2, Michelle Weigold ×2, EliasAlucard at English Wikipedia. Later vers… ×1, Joachim Jesußek Joachim Jesußek ×1
- **tonkinese** (22 insufficient): Silke Lautz ×4, Dr Stephen Dann ×3, Angela Thomas from Sydney, NSW, Australia ×2, Barb Henry from Albany, OR, USA ×2, Luisdaniel18 ×1
- **norwegian-forest-cat** (56 insufficient): Elma from Reykjavík ×28, Dick Smit from Netherlands ×4, Mezuah ×3, Pieter Lanser ×3, Pieter Lanser from The Netherlands ×2

Labels are never changed by this audit; `category_only` means the only evidence is Commons category membership plus the existing visual human approval.

## Specimen coverage

| Breed | Eligible | Identified images | Unique specimens | Unknown identity | Max images/specimen | Catteries |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| manx | 35 | 6 | 2 | 29 | 4 | 0 |
| norwegian-forest-cat | 59 | 2 | 1 | 57 | 2 | 0 |
| siamese | 86 | 25 | 7 | 61 | 8 | 0 |
| siberian | 42 | 7 | 3 | 35 | 3 | 0 |
| tonkinese | 50 | 20 | 6 | 30 | 7 | 2 |

Photographer/author distribution (top authors among eligible):

- **manx** (26 authors): De Insomniis ×4, Joseph Mischyshyn ×3, EliasAlucard at English Wikipedia ×2, Desaix83, d'après le travail d'Heikki Siltala ×2, Richard Hoare ×2
- **norwegian-forest-cat** (22 authors): Elma from Reykjavík ×28, Dick Smit from Netherlands ×4, Mezuah ×3, Pieter Lanser ×3, Pieter Lanser from The Netherlands ×2
- **siamese** (49 authors): Nickolas Titkov from Moscow, Russian Federati… ×8, 5chw4r7z ×5, Mario Gabinio ×4, OldYorkGuy ×4, sam.romilly ×3
- **siberian** (21 authors): Nickolas Titkov from Moscow, Russian Federati… ×8, Gatto Siberiano Murmur's ×8, Heikki Siltala https://catza.net/ ×4, Tadeáš Bednarz ×3, Heikki Siltala-catza.net ×2
- **tonkinese** (19 authors): Nickolas Titkov from Moscow, Russian Federati… ×10, Edenvane ×6, Barb Henry from Albany, OR, USA ×6, Edenvane Chatterie de l'ESprit d'Edenvane ×4, Silke Lautz ×4

## Split readiness

Image-group feasibility (groups union individual/cattery/hash/title): feasible=True.

| Breed | Image groups | Author groups | Author-held-out feasible | Proposed train/val/test images |
| --- | ---: | ---: | --- | --- |
| manx | 31 | 20 | True | 26/4/5 |
| norwegian-forest-cat | 57 | 20 | True | 50/4/5 |
| siamese | 68 | 40 | True | 78/3/5 |
| siberian | 37 | 15 | True | 34/3/5 |
| tonkinese | 28 | 11 | True | 42/3/5 |

Proposed splits are group-atomic by image group (individual + cattery + hash/title union): no identified individual crosses train/val/test. Author-held-out is feasible separately (see table) but thin for Siberian and Tonkinese (11 author groups each), so it is not enforced in this primary split. Breeds below the group minimum would be all-train and flagged, never split by image.

## Proposed freeze

- Proposal version: `breed-v1-proposed`; manifest file: `backend/datasets/breed-v1/proposed-v1-freeze-manifest.json` (status `PROPOSED_NOT_FROZEN`).
- Source hashes: {'manifest.jsonl': '98989f6b2cf3edc40e0dc0753eec4d1fd143212cb66a8d5a2cb763149ec09dfd', 'reviews.jsonl': 'f94e09556cd9e408d509eb3ef37d7492acbcdf19aab16ea0924123866d2318f2', 'asset_types.jsonl': '478cebe1c3e513dfff7cfbbfd210baa1ebc65e11ddbba83ecd35b9713f91971b', 'specimen_assignments.jsonl': 'bf46eb83f814b0350da6e6ce2bd558acbe660e9d4572d8df6210fc781e534d23'}.
- Next step: explicit approval to create the immutable snapshot with `backend/scripts/freeze_breed_dataset.py`; training remains a separate, later approval.

