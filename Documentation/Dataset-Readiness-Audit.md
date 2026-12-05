# Dataset Readiness Audit — Breed v1 (proposed freeze)

**Generated:** 2026-12-06 · **Verdict:** `READY_FOR_APPROVAL_WITH_WARNINGS`

This is a proposal audit only. No immutable freeze snapshot has been created and no training has been started; approval is required before freezing.

## Blockers

- None. All mechanical checks pass (sync, files, groups).

## Warnings

- manx: 19/28 eligible labels are category-only evidence (68%)
- norwegian-forest-cat: 41/44 eligible labels are category-only evidence (93%)
- siamese: 49/78 eligible labels are category-only evidence (63%)
- siberian: 26/34 eligible labels are category-only evidence (76%)
- 165/222 eligible images have unknown individual identity (74%)
- no breeder-attested rows yet; all eligible labels rest on Commons cattery/institutional/named or category evidence
- manx: 28 eligible images (below the 30/breed collection target)

## Integrity checks

- Manifest rows: 313; review-status mismatches: 0; eligibility mismatches: 0; missing image files: 0.
- Provenance completeness over eligible images: license 100%, author 100%, description URL 100%; breeder-consented rows: 0.
- Exact duplicate rows: 0; near-duplicate/same-title groups: 175 atomic image groups for 222 eligible images (20 multi-image groups, largest 8).
- Resolution buckets: {'400_799': 160, '800_999': 62}.
- Greyscale-by-pixels: 2; collector quality flags: {'greyscale': 10, 'toned_monochrome': 1, 'foreign_breed': 3}.

## Breed evidence quality (eligible images)

| Breed | Eligible | Breeder-attested | Cattery | Named specimen | Institutional | Category-only (insufficient) | Title does not name breed |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| manx | 28 | 0 | 0 | 6 | 3 | 19 | 1 |
| norwegian-forest-cat | 44 | 0 | 1 | 2 | 0 | 41 | 37 |
| siamese | 78 | 0 | 0 | 25 | 4 | 49 | 46 |
| siberian | 34 | 0 | 1 | 7 | 0 | 26 | 16 |
| tonkinese | 38 | 0 | 12 | 11 | 0 | 15 | 21 |

Priority breeds (Manx, Tonkinese, Norwegian Forest Cat) — weakest evidence concentrates in category-only rows. Largest category-only authors per breed:

- **manx** (19 insufficient): EliasAlucard at English Wikipedia ×2, Desaix83, d'après le travail d'Heikki Siltala ×2, EliasAlucard at English Wikipedia. Later vers… ×1, Joachim Jesußek Joachim Jesußek ×1, Murka Šántová ×1
- **tonkinese** (15 insufficient): Silke Lautz ×3, Angela Thomas from Sydney, NSW, Australia ×2, Barb Henry from Albany, OR, USA ×2, Luisdaniel18 ×1, Rem Nightfall ×1
- **norwegian-forest-cat** (41 insufficient): Elma from Reykjavík ×28, Dick Smit from Netherlands ×4, Mezuah ×1, NOESCATS ×1, Haggis MacHaggis ×1

Labels are never changed by this audit; `category_only` means the only evidence is Commons category membership plus the existing visual human approval.

## Specimen coverage

| Breed | Eligible | Identified images | Unique specimens | Unknown identity | Max images/specimen | Catteries |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| manx | 28 | 6 | 2 | 22 | 4 | 0 |
| norwegian-forest-cat | 44 | 2 | 1 | 42 | 2 | 0 |
| siamese | 78 | 25 | 7 | 53 | 8 | 0 |
| siberian | 34 | 7 | 3 | 27 | 3 | 0 |
| tonkinese | 38 | 17 | 5 | 21 | 7 | 2 |

Photographer/author distribution (top authors among eligible):

- **manx** (21 authors): De Insomniis ×4, Joseph Mischyshyn ×3, EliasAlucard at English Wikipedia ×2, Desaix83, d'après le travail d'Heikki Siltala ×2, EliasAlucard at English Wikipedia. Later vers… ×1
- **norwegian-forest-cat** (13 authors): Elma from Reykjavík ×28, Dick Smit from Netherlands ×4, Don Williams (talk) / Don Williams at en.wiki… ×2, Mezuah ×1, NOESCATS ×1
- **siamese** (46 authors): Nickolas Titkov from Moscow, Russian Federati… ×8, 5chw4r7z ×5, Mario Gabinio ×4, OldYorkGuy ×4, sam.romilly ×3
- **siberian** (16 authors): Nickolas Titkov from Moscow, Russian Federati… ×8, Gatto Siberiano Murmur's ×8, Heikki Siltala https://catza.net/ ×4, Tadeáš Bednarz ×2, Heikki Siltala-catza.net ×1
- **tonkinese** (15 authors): Nickolas Titkov from Moscow, Russian Federati… ×7, Barb Henry from Albany, OR, USA ×6, Edenvane Chatterie de l'ESprit d'Edenvane ×4, Edenvane ×4, Van Zuylenhove ×4

## Split readiness

Image-group feasibility (groups union individual/cattery/hash/title): feasible=True.

| Breed | Image groups | Author groups | Author-held-out feasible | Proposed train/val/test images |
| --- | ---: | ---: | --- | --- |
| manx | 24 | 16 | True | 17/6/5 |
| norwegian-forest-cat | 42 | 12 | True | 35/4/5 |
| siamese | 60 | 39 | True | 68/4/6 |
| siberian | 29 | 11 | True | 26/3/5 |
| tonkinese | 20 | 11 | True | 29/3/6 |

Proposed splits are group-atomic by image group (individual + cattery + hash/title union): no identified individual crosses train/val/test. Author-held-out is feasible separately (see table) but thin for Siberian and Tonkinese (11 author groups each), so it is not enforced in this primary split. Breeds below the group minimum would be all-train and flagged, never split by image.

## Proposed freeze

- Proposal version: `breed-v1-proposed`; manifest file: `backend/datasets/breed-v1/proposed-v1-freeze-manifest.json` (status `PROPOSED_NOT_FROZEN`).
- Source hashes: {'manifest.jsonl': '40ba026a19b5ea0cde5ea2b88ccf27caba085f75fb71fefa076d9bd7f4ef9c37', 'reviews.jsonl': '5730b5d3f3d3ce0bb304801a921c725542025d0c935ad693572865b485e81dae', 'asset_types.jsonl': '1a4d406ef4f12a77cba7a8ba1caee4d9d13a8b854ee109b9cca102b2ff73ec4b', 'specimen_assignments.jsonl': '923da730fdaaf4f8506ce9879167ef788a90fd3d6c913eb77b3082411f67bdef'}.
- Next step: explicit approval to create the immutable snapshot with `backend/scripts/freeze_breed_dataset.py`; training remains a separate, later approval.

