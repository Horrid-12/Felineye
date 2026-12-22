# Breed Dataset v3 — Collection and Evaluation Improvement

Date: 2026-12-07. Builds on `breed-v2-{train,val,test}-freeze-2026-12-07`.
Tooling and analysis only: no image was added to a frozen dataset, no model was
trained, and no production inference, threshold, XP or discovery code changed.
The v2 test lockbox was read for measurement, never for selection.

## What changed

- **Collection-strategy update** (`breed_v2_collection.py`,
  `collect_breed_v2.py`, `wild_felid_collection.py`, `collect_wild_felids.py`,
  `config.py`): direct Flickr collection and `FLICKR_API_KEY` removed; Openverse
  results from provider `flickr` filtered at request and response; wild Felidae
  iNaturalist/GBIF pagination expanded; Smithsonian Open Access and Vanderbilt
  Bioimages supplementary listers added (staging only, no training or
  inference use). Dataset v3 freeze remains **NO** (`PROPOSED_NOT_FROZEN`).
- **Breeder intake** (`backend/app/services/breeder_collection.py`): Manx and
  Tonkinese are first in intake priority; contributors carry an explicit
  breeder reference; animals carry breeder reference and breed-ID status
  (`confirmed` / `unverified` / `ambiguous`); contributions record individual,
  cattery, breeder, photographer, consent, coat pattern/colour, age, pose and
  lighting. Ambiguous breed IDs cannot be uploaded and stay training-ineligible
  even if a reviewer later approves the photograph. A per-individual image cap
  (default 12, `BREEDER_MAX_IMAGES_PER_INDIVIDUAL`) and dHash near-duplicate
  rejection stop one cat's photo series from posing as diversity.
- **Dataset Studio diversity** (`/api/dataset-review/collection-dashboard`):
  per breed it now reports unique individuals, images per individual and the
  largest series, unique breeders/catteries/photographers/authors, coat pattern,
  coat colour and age distributions, training-pool images and author groups,
  independent-test images and groups, the 5-group floor and 10-group target,
  remaining counts, and whether the test set is independent.
- **Independent-test protection** (`backend/app/services/breed_v3.py`,
  `breed_v2_partition.py`, `freeze_breed_dataset.py`): lockbox rows are refused
  by train/val partitioning and by train/val/all freezes; an `all` freeze must be
  split explicitly. The audit measures SHA-256, id, normalised title, author
  (name-variant aware), individual, cattery and pHash ≤ 10 overlaps, and flags
  every breed below five independent test groups. No test row is moved.
- **Calibration investigation** (`backend/scripts/investigate_breed_calibration.py`):
  re-derives thresholds on validation only, then reports confidence bins,
  ECE, per-breed accuracy/confidence gaps, source/author shift and confidence KS
  on the unchanged lockbox. Artifacts:
  `backend/experiments/breed-v3-calibration-2026-12-07/`.
- **Audit** (`backend/scripts/audit_breed_v3.py`): reproducible diversity,
  coverage and leakage report; `--check` fails only on real test leakage.
- **Review workspace human override** (`breed_review.py`, `dataset_review.py`,
  `DatasetReviewPage.tsx`): agent review handles (`AGENT_REVIEWERS`, default
  `opencode`) are tracked separately from human reviewers. Agent-only rows stay
  in the human-unreviewed queue and still count as needing human review. A
  human decision supersedes an agent decision on the same row instead of
  becoming `contested`; a later agent decision can never override a human one.
  Conflicting human decisions remain `contested`. All decisions stay
  append-only in `reviews.jsonl`.
- **Dataset v3 dashboard panel**: Dataset Studio now renders the v3 view in
  one place: per-breed specimen diversity (individuals, max images per
  individual, breeders/catteries/photographers/authors), coat and age
  distributions, breeder intake progress, and training-pool vs independent-test
  group coverage with the 5-group floor and 10-group target. Thin breeds are
  highlighted (Manx, Tonkinese today), and a compact human-verification strip
  keeps human decisions separate from automated flags with a direct
  `Verify next` / per-breed entry into the review workspace. Nothing
  auto-approves.

## Source strategy

Domestic breeds do not exist in biodiversity databases, and the public image
hosts are nearly exhausted for Manx and Tonkinese. Sources are therefore split
by taxon rather than by convenience:

- **Manx, Norwegian Forest Cat, Tonkinese and the other breeds**: breeder and
  documented-cattery intake is the primary route (consent-gated, in Dataset
  Studio). Public discovery is supplementary and spans Wikimedia Commons plus
  Openverse. Direct Flickr collection is **disabled**: `FLICKR_API_KEY` is no
  longer read, and Flickr-provider results are excluded from Openverse at both
  the request filter and the response gate
  (`OPENVERSE_EXCLUDED_PROVIDERS`), so `--openverse-providers flickr` is
  ignored with a warning instead of surfacing Flickr media.
- **Wild Felidae**: a separate staging pipeline
  (`backend/scripts/collect_wild_felids.py`, `wild_felid_collection.py`) is the
  expanded route. iNaturalist observations and GBIF human-observation media are
  primary and now paginate (iNaturalist `per_page` ≤ 200, GBIF page size ≤ 300,
  optional `--max-pages-per-source`) up to `--limit-per-species` candidates
  (default 100). Smithsonian Open Access (CC0 records **and** per-media open
  licences, named creator) and Vanderbilt Bioimages (usage terms 0/1/2 only,
  named owner/credit) are supplementary listers behind `--sources
  inat,gbif,smithsonian,bioimages` (`all` accepted; default stays `inat,gbif`).
  All sources accept only CC0 / CC BY / CC BY-SA / public-domain files with a
  named author, and store no coordinates. Rows land `pending`,
  `training_eligible=False`, `partition="staging"`; breed roots are refused by
  the collector.
  - Smithsonian needs `SMITHSONIAN_API_KEY`; `DEMO_KEY` is the fallback and is
    hard rate-limited (HTTP 429), which the lister treats as "no rows" rather
    than an error.
  - Vanderbilt Bioimages currently has **zero Felidae rows** in its public
    `images.csv`; the lister is wired and monitored, and reports no wild-cat
    yield rather than inventing records.
- **Identifiers**: 38 of the 41 catalog iNaturalist/GBIF identifiers were wrong.
  `backend/scripts/resolve_taxon_ids.py` re-resolved all 41 from scientific
  names into the tracked `backend/app/data/taxon_ids.json`;
  `build_catalog.py` applies it and asserts uniqueness, and `--check` fails if
  the live APIs drift. Taxonomy itself remains CatSG 2017 (ADR-020); the
  external identifiers are for retrieval, not classification.

A dry run of Openverse for the three thin breeds (with upstream-source filters,
Flickr excluded) listed 116 Manx,
121 Tonkinese and 109 NFO candidates (107/90/106 author-fresh). That is
discovery, not specimen supply: the 10 Manx and 13 Tonkinese ambiguous lockbox
rows were human-reviewed on 2026-12-19 (16 verified, 3 rejected, 4 ambiguous),
lifting live test author groups to Manx 6 and Tonkinese 9. Several of those rows
name individual cats (for example *Chatelaine* and *Tropea* for Manx;
*Edison Bear*, *Chandelle* and *Vegas/Chandel/Tuscany* for Tonkinese); the
remaining ambiguous and rejected rows stay uncertain. A 19-image wild-felid
pilot (manul 8, snow leopard 11) validated the iNaturalist/GBIF path end to end
with checksums and no coordinates.



No breeder-consented rows existed at audit time, so none are claimed. Every
intake breed still has a 30-image breeder target, with Manx and Tonkinese first.
Live Manx (6 author groups) and Tonkinese (9) clear the 5-group floor after
human review but remain below the 10-group target, so breeder intake with new
individuals is the remaining path to breadth. NFO and Siamese already meet the
10-group test target, and Siberian is now at 11.

A bounded public-source top-up on 2026-12-07 (`collect_breed_v2.py --mode train
--per-breed 10`) listed 1,255 Commons/Openverse candidates and wrote **27 new
pending candidates**: Manx 1, NFO 6, Siamese 10, Siberian 10, Tonkinese 0. The
Manx/Tonkinese exhaustion is measured again in that run: Manx had 86
author-excluded, 45 already collected and 3 monochrome/integrity failures;
Tonkinese had 63 author-excluded, 50 already collected, 27 author-capped and 4
near-duplicates. These 27 are unreviewed candidates, not training data at collection time. They
were reviewed on 2026-12-07: 23 approved and 4 rejected/ambiguous, leaving
**270 verified rows and 0 pending**. The 23 newly approved rows were then
classified `animal_photograph` on the reviewer's confirmation, raising the
eligible pool at that time to 265 (Siamese 86, NFO 59, Tonkinese 45, Siberian
42, Manx 33; now 272 after the 2026-12-19 human review below).

## Specimen diversity (eligible pool 272; live pool partitions 205 train / 67 val)

| Breed | Eligible images | Unique individuals | Identified | Unknown ID | Max images/individual |
| --- | ---: | ---: | ---: | ---: | ---: |
| Manx | 35 | 2 | 6 | 29 | 4 |
| Norwegian Forest Cat | 59 | **1** | 2 | 57 | 2 |
| Siamese | 86 | 7 | 25 | 61 | 8 |
| Siberian | 42 | 3 | 7 | 35 | 3 |
| Tonkinese | 50 | 6 | 20 | 30 | 7 |

These are image counts, not independent cats. NFO remains the clearest author
dependency: 71 pool images resolve to one recorded individual (the Elma
household), which is why its held-out behaviour collapses. Most rows still have
no identity evidence; unknown identity is reported, never guessed.

## Independent test coverage

Live `breed-v2-test` lockbox after the 2026-12-19 human review: **77 candidates
reviewed, 60 verified / 13 rejected / 4 ambiguous**. The frozen
`breed-v2-test-freeze-2026-12-07` snapshot remains the immutable 35-row
measurement set and was not rewritten.

| Breed | Frozen snapshot (images / groups) | Live verified (images / author groups) | Live status | To 10-group target |
| --- | ---: | ---: | --- | ---: |
| Manx | 2 / 2 | 7 / 6 | provisional (5-floor met) | 4 |
| Norwegian Forest Cat | 11 / 11 | 12 / 12 | target met | 0 |
| Siamese | 12 / 11 | 15 / 14 | target met | 0 |
| Siberian | 7 / 7 | 11 / 11 | target met | 0 |
| Tonkinese | 3 / 3 | 15 / 9 | provisional (5-floor met) | 1 |

Both the frozen snapshot and the live 60-row verified subset are independent of
the live train/val pool: `audit_breed_v3.py --check` exits 0, with no SHA-256,
id, title, author, individual, cattery or pHash ≤ 10 overlap. Every row in both
sets was checked, not only the per-breed slices. No live verified test row has
an `individual_id` or `cattery_id`; unique pool specimens are unchanged.

The 60-row figures above predate the 2026-12-22 licence audit. Five Flickr-origin
rows are not open-licensed at their source, so the corrected coverage is Manx
4 images / 4 author groups (below the 5-group floor), Tonkinese 13 / 8, and
unchanged NFO 12 / 12, Siamese 15 / 14, Siberian 11 / 11. See the audit section
below.

New test specimens are prospective only: they are harvested by
`collect_breed_v2.py --mode lockbox` (author/hash/title exclusion against the
training pool) or, for breeders, registered in a separate lockbox root and
never uploaded through the training intake. A test image is never promoted,
re-labelled or moved into a freeze.

## Evidence quality

- Breeder rows require active `machine_learning` consent, a registered animal,
  cattery identity evidence, photographer, collection date and consent
  reference before they enter the pending review queue. Public availability is
  never permission.
- Every breeder contribution stays `pending` / `unverified` until the normal
  reviewer decision; no v3 path auto-approves.
- Breed-ID status is explicit. `ambiguous` is excluded from eligibility; only a
  reviewer can verify an `unverified` animal's photograph.
- Provenance stays append-only: contributors, consents, animals, contributions
  and manifest rows all retain their original hashes and references.

## Calibration transfer

| Model | Val top-1 | Test top-1 | Val precision | Test precision | ECE val → test |
| --- | ---: | ---: | ---: | ---: | ---: |
| Frozen BioCLIP head | 61.4% | 51.4% | 92.9% | 61.5% | 0.295 → 0.194 |
| Fine-tuned BioCLIP | 71.9% | 51.4% | 89.2% | 57.1% | 0.127 → 0.159 |
| Shipped classifier | 33.3% | 45.7% | 37.2% | 46.7% | 0.221 → 0.228 |

The 90–92% validation precision becomes 57–62% on the lockbox for both BioCLIP
variants; the shipped classifier has no 90% validation point to transfer. These
figures are from the frozen 35-row v2 test snapshot; the expanded 60-row live
lockbox has not been benchmarked, and no threshold was retuned on it. Scores
are model-specific similarities/probabilities, not calibrated probabilities, so
ECE here is a descriptive reliability gap, not a probability claim. The
confidence distributions are not wildly shifted (KS 0.10–0.13 for BioCLIP), so
the drop is not explained by confidence alone: validation sources are almost
all Wikimedia (57/57), while the lockbox is 10 Flickr, 6 other Wikimedia and
19 Wikimedia Commons rows (source JS divergence 0.187). Per-breed source
divergence is largest where calibration fails most: Manx 1.000, NFO 0.579,
Tonkinese 0.191, Siamese 0.089, Siberian 0.000. Author concentration is similar
across splits (43 author groups for 57 validation images, largest group 4;
34 groups for 35 test images), so source mix and thin per-breed support are the
better explanations than a single dominant author. Per-breed gaps are larger than the
global shift: the fine-tune is overconfident on NFO (36.4% top-1 vs 68.1% mean
confidence) and Tonkinese (33.3% vs 67.9%), and Manx/Tonkinese cells rest on 2–3
images. Validation selects a threshold that is too permissive for a different
source mix and for breeds with thin validation support.

No threshold was changed and no configuration was chosen from these test
numbers. The production breed thresholds remain as shipped.

## 2026-12-19 human review and evidence re-audit

The human reviewer (`Howwid`) completed the 34 agent-only rows in the live
`breed-v1` Dataset Studio review workspace on 2026-12-19: **27 approved, 6
rejected, 1 ambiguous** (Manx 13, NFO 9, Tonkinese 12). This superseded the
agent decisions rather than becoming contested. Net effect: 8 rows became newly
eligible and 1 previously verified row was rejected, raising the eligible pool
from 265 to **272** (Siamese 86, NFO 59, Tonkinese 50, Siberian 42, Manx 35) and
the verified rows to 277 (5 verified rows are non-photographic assets). The 8
newly eligible rows (3 Manx, 5 Tonkinese; all Openverse-indexed animal
photographs) add **0 identified specimens**: all 8 have unknown individual
identity. Unique specimens stay at **19**, identified images at 60, unknown
identity at **212/272 (78%)**.

The lockbox was then reviewed after the backend was restarted on the
`breed-v2-test` root. The human reviewer (`Howwid`) completed **all 77 lockbox
rows**: **60 approved, 13 rejected, 4 ambiguous** (Manx 15: 7/6/2; Tonkinese 18:
15/1/2; NFO 12: 12/0/0; Siamese 20: 15/5/0; Siberian 12: 11/1/0). This included
all 23 originally ambiguous rows: **16 verified, 3 rejected, 4 ambiguous**.
Human decisions superseded the prior agent decisions append-only; nothing
contested. Live verified test rows rose from 35 to **60**, with live author
groups Manx 6, NFO 12, Siamese 14, Siberian 11 and Tonkinese 9. All live
verified test rows are independent of the training pool; the frozen v2 test
snapshot remains untouched and still verifies 35/35.

Evidence over the 272 eligible images: **0 breeder-attested, 16
cattery-documented, 54 named-specimen, 10 institutional and 192 category-only**;
141 titles do not name the breed. Description-URL provenance is 92% (the only
provenance field below 100%). Weakest evidence is NFO (56/59 category-only),
Siamese (57/86), Siberian (34/42), Manx (23/35) and Tonkinese (22/50). The
earlier 2026-12-08 cohort note remains historical: 23 approved images added 0
identified specimens, 23 atomic groups and 22 author groups, with two Tonkinese
rows receiving the source-stated cattery `edenvane`.

Leakage checks: after assigning the 8 newly eligible rows group-atomically (4
train / 4 val), all 272 eligible rows carry a train/val partition (205 train /
67 val), forming 221 atomic groups with **0 unassigned and 0 cross-partition
groups**. Frozen v2 train/val/test pairs remain clean for author, individual,
cattery, SHA-256 and pHash; `audit_breed_v3.py --check` exits 0 with no leakage,
and all five frozen snapshots verify byte-identically. The full test manifest is
still clean against the live pool.

Test representativeness is the weak point. Test shares vs pool shares: Manx
5.7% vs 12.7%, Tonkinese 8.6% vs 17.1%, NFO 31.4% vs 22.0%, Siamese 34.3% vs
32.3%, Siberian 20.0% vs 15.8%. Validation is Wikimedia-heavy (57/57) while the
lockbox mixes Flickr and Wikimedia (source JS 0.187). Author groups in test:
Manx 2, Tonkinese 3, NFO 11, Siamese 11, Siberian 7. The lockbox is independent
but not representative enough for per-breed claims.

**Freeze decision: do not freeze Dataset v3 yet.**
`audit_dataset_readiness.py` was re-run on 2026-12-19 and regenerated
`Documentation/Dataset-Readiness-Audit.md` plus the 272-record
`proposed-v1-freeze-manifest.json` (`PROPOSED_NOT_FROZEN`); its mechanical
verdict is `READY_FOR_APPROVAL_WITH_WARNINGS`. That is not the v3 bar.

Partition assignment is complete (2026-12-19): the 8 newly eligible rows went
4 train / 4 val, preserving all 264 previously assigned eligible rows; a rerun
reports 0 changes. Remaining before a v3 freeze:

1. Decide whether the expanded live lockbox (60 verified rows; Manx 6 and
   Tonkinese 9 author groups, both above the 5-group floor but below the
   10-group target) should become a new frozen snapshot; the frozen v2 snapshot
   still carries the older 35 rows.
2. Add distinct NFO individuals or resolve the Elma-household identity; one
   identified cat across 71 images is not a specimen-diverse class.
3. Either accept explicitly that the test set cannot support per-breed claims,
   or rebalance/expand it before re-freezing; benchmark the expanded lockbox
   only under a separately approved plan, without tuning thresholds on it.

## 2026-12-22 lockbox licence, identity and freeze re-audit

**Licence audit of the 30 Flickr-origin approved rows.** All 30 were retrieved
through Openverse (`retrieval=openverse:<breed query>`, `source=openverse`,
`provider=flickr`); their `external_id` is the Openverse UUID, not a Flickr
photo id, and `description_url` is empty on every one. Re-resolving all 30
against the Openverse API returned the stored creator and licence in each case.
Checking each photo's own Flickr page (numeric licence field) found **25 rows
matching their stored open licence and 5 rows whose current source licence is
not open**, so the stored licence is stale:

| Breed | Author | Title | Stored | Actual (Flickr) |
| --- | --- | --- | --- | --- |
| Manx | A.Davey | Lucy the Cat | CC BY 2.0 | All Rights Reserved |
| Manx | A.Davey | Kneading Cat | CC BY 2.0 | All Rights Reserved |
| Manx | Anne Worner | May the Force Be With You | CC BY-SA 2.0 | CC BY-NC-SA 2.0 |
| Tonkinese | Andy Atzert | Catitude | CC BY 2.0 | CC BY-NC-SA 2.0 |
| Tonkinese | Andy Atzert | Shugo | CC BY 2.0 | CC BY-NC-SA 2.0 |

Only the human reviewer can reject them, because an agent decision cannot
override a human approval. They are excluded from every corrected figure below
and must not be frozen or evaluated. The landing pages are recoverable from
Openverse but were never stored, which is why the mismatch went unnoticed;
future Openverse rows should keep `foreign_landing_page`.

**Permanent exclusion mechanism.** `backend/app/data/license_exclusions.json`
(matched by `sha256`, then `external_id`, then `id`, through
`backend/app/services/license_exclusions.py`) now hard-blocks the 5 rows and the
immutable frozen copy of *Shugo*. `training_eligibility`, `sync_manifest`, the
freeze script and the training/evaluation/calibration loaders consult it, so a
later human approval cannot make an excluded row trainable, freezable or usable
for evaluation. The live lockbox manifest was re-synced: the human
`review_status=verified` is preserved, but `training_eligible=false` and
`exclusion_reason=license_not_open`. The registry never rewrites
`reviews.jsonl` or a frozen snapshot.

**Specimen identity review.** Flickr captions (source evidence, not titles)
were read for every named Manx/Tonkinese subject in the live lockbox. Two
same-cat series exist: Manx *Lucy* (A.Davey, 2 rows) and Tonkinese *Shugo*
(Andy Atzert, 2 rows) - both entirely among the 5 non-open rows above.
Chatelaine/Tropea rows show both cats in each photo ("Foster sisters", "Good
buddies napping together"), so no single-subject ID is honest; they remain
ambiguous/rejected. The other named rows are singletons (Ramsey, marie,
Nubbins, Pashti, Duke) or multi-cat photos (Edison Bear/Nefarious Grey;
Vegas/Chandel/Tuscany; Zoe and Jump) and stay unknown. **No new
`individual_id` was assigned**; the pool's 19 identified individuals are
unchanged.

**Coverage after correction.**

| Breed | Approved 60 (images / author groups) | Corrected 55 (images / author groups) | Status after correction |
| --- | ---: | ---: | --- |
| Manx | 7 / 6 | **4 / 4** | below the 5-group floor |
| Norwegian Forest Cat | 12 / 12 | 12 / 12 | target met |
| Siamese | 15 / 14 | 15 / 14 | target met |
| Siberian | 11 / 11 | 11 / 11 | target met |
| Tonkinese | 15 / 9 | 13 / 8 | provisional, below 10 target |

All 55 remaining rows still have unknown individual identity, so specimen
groups equal images only as an upper bound, not as evidence of distinct cats.
Tonkinese repeats authors (`angelaathomas` 3, `Preconscious Eye` 3, `VirtKitty`
2). Corrected Manx is 4 rows from 4 authors and 100% Flickr-origin Openverse
(single source). `audit_breed_v3.py` against the live lockbox still reports no
independence overlap and exit 0.

**Validation diversity.** The frozen validation used by the audit (57 rows) is
52 Wikimedia Commons + 5 Openverse/Wikimedia, i.e. 100% Wikimedia; the live
validation partition (67) is 63 Wikimedia + 4 Flickr-origin Tonkinese rows. A
non-Wikimedia top-up was attempted with Openverse (Flickr excluded) but the
anonymous Openverse search quota was exhausted (HTTP 429, retry-after 1886 s),
so no candidate was added; the dry run wrote nothing. Retry after the quota
resets or with a registered Openverse key. Breeder-consented intake remains the
only non-Wikimedia route that does not depend on Openverse.

**Freeze decision (reaffirmed): do not promote the 60-row lockbox.** No next
frozen test snapshot is created. `breed-v2-test-freeze-2026-12-07` stays the
preserved 35-row measurement set and still verifies (35 images / 35 records).
Reasons: 5 rows are not open-licensed; Manx falls below the 5-author-group floor
without them; every test row still has unknown specimen identity; Manx is
single-source and Tonkinese is author-concentrated; and the expanded lockbox has
not been benchmarked. Reconsider promotion after a human rejects the 5 rows,
Manx has at least 5 valid independent author groups, and the identity and
source warnings are accepted or resolved. The preserved 35-row snapshot itself
already contains one non-open row (*Shugo*, Andy Atzert, actually CC BY-NC-SA
2.0); it is immutable, so the discrepancy is documented rather than rewritten.

**Cross-dataset licence sweep (2026-12-22).**
`backend/scripts/audit_dataset_licenses.py` checked all **470 unique manifest
rows** (deduplicated by SHA-256) across `breed-v1`, `breed-v2-test`,
`wild-felid-staging` and all five frozen snapshots against upstream Commons,
Openverse/Flickr, iNaturalist and GBIF records (report
`Documentation/Dataset-License-Audit.md`, JSON
`backend/experiments/license-audit-2026-12-22/license-audit.json`). Result:
**464 open, 6 non-open, 0 unknown**. The 6 non-open are the 5 registry rows plus
Anne Worner's already-rejected *Longing*; no other active row has a non-open
source licence. The frozen *Shugo* copy is flagged by the registry. The sweep
verifies source metadata, not file bytes.

**Collection attempts (2026-12-22).** Commons collection for the Manx/Tonkinese
lockbox found no new independent authors (33/58 listed candidates were existing
authors; **0 written**), and NFO training collection wrote **0** (44 already
collected, 15 capped to existing authors, 2 lockbox authors excluded).
Openverse anonymous search was exhausted after the first probe (HTTP 429,
retry-after 85,744 s ≈ 24 h), and a 10-minute Openverse lockbox run wrote
nothing before timing out. No breeder contributions exist in the repository, so
none can be counted. The requested extra Manx/Tonkinese author groups, new NFO
specimens and non-Wikimedia validation rows therefore **could not be obtained**;
they need a registered Openverse key (or quota reset) or real breeder
submissions. No image was invented, and no identity was inferred from a title.

## Remaining weaknesses

- After the 2026-12-22 licence audit, Manx has 4 valid test author groups
  (below the 5-group floor) and Tonkinese 8 (below the 10-group target); the
  frozen v2 snapshot still has 2 and 3.
- Openverse-sourced rows can carry stale licences because their upstream
  landing page is not stored; 5 of the 30 Flickr-origin lockbox rows now have
  non-open source licences. Always re-check the upstream page before use.
- NFO has one identified individual across the training pool; more images do
  not fix author dependency.
- Validation and test differ in source mix, so calibration transfer estimates
  are unstable in both directions.
- Per-breed validation support is thin (3–5 asserted images for several pairs),
  so per-breed threshold pairs should not be trusted yet.
- Labels are reviewer visual decisions, not pedigrees; a second reviewer and
  breeder identification evidence are still the strongest available upgrade.
- The 70-image legacy weak-label set and all frozen snapshots remain untouched.

## Reproduce

```
backend\.venv\Scripts\python.exe backend\scripts\audit_breed_v3.py --check
backend\.venv\Scripts\python.exe backend\scripts\investigate_breed_calibration.py --out backend\experiments\breed-v3-calibration-2026-12-07
backend\.venv\Scripts\python.exe -m pytest backend/tests -q
npm test --prefix frontend -- --run
npm run build --prefix frontend
```
