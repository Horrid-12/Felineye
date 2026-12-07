# Breed Dataset v3 — Collection and Evaluation Improvement

Date: 2026-12-07. Builds on `breed-v2-{train,val,test}-freeze-2026-12-07`.
Tooling and analysis only: no image was added to a frozen dataset, no model was
trained, and no production inference, threshold, XP or discovery code changed.
The v2 test lockbox was read for measurement, never for selection.

## What changed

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
- **Dataset v3 dashboard panel**: Dataset Studio now renders the v3 view in
  one place: per-breed specimen diversity (individuals, max images per
  individual, breeders/catteries/photographers/authors), coat and age
  distributions, breeder intake progress, and training-pool vs independent-test
  group coverage with the 5-group floor and 10-group target. Thin breeds are
  highlighted (Manx, Tonkinese today), and a compact human-verification strip
  keeps human decisions separate from automated flags with a direct
  `Verify next` / per-breed entry into the review workspace. Nothing
  auto-approves.

## Collection progress

No breeder-consented rows existed at audit time, so none are claimed. Every
intake breed still has a 30-image breeder target, with Manx and Tonkinese first.
Manx (2 test groups) and Tonkinese (3) cannot be topped up honestly from public
sources under author independence; breeder intake with new individuals is the
remaining path. NFO and Siamese already meet the 10-group test target, and
Siberian is provisional at 7.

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
eligible pool to **265** (Siamese 86, NFO 59, Tonkinese 45, Siberian 42,
Manx 33).

## Specimen diversity (training pool: train 265 + val 57 images)

| Breed | Images | Unique individuals | Identified | Unknown ID | Max images/individual |
| --- | ---: | ---: | ---: | ---: | ---: |
| Manx | 41 | 2 | 6 | 35 | 4 |
| Norwegian Forest Cat | 71 | **1** | 2 | 69 | 2 |
| Siamese | 104 | 7 | 25 | 79 | 8 |
| Siberian | 51 | 3 | 7 | 44 | 3 |
| Tonkinese | 55 | 6 | 20 | 35 | 7 |

These are image counts, not independent cats. NFO remains the clearest author
dependency: 71 pool images resolve to one recorded individual (the Elma
household), which is why its held-out behaviour collapses. Most rows still have
no identity evidence; unknown identity is reported, never guessed.

## Independent test coverage

| Breed | Test images | Author groups | Status | To 5-group floor | To 10-group target |
| --- | ---: | ---: | --- | ---: | ---: |
| Manx | 2 | 2 | insufficient | 3 | 8 |
| Norwegian Forest Cat | 11 | 11 | target met | 0 | 0 |
| Siamese | 12 | 11 | target met | 0 | 0 |
| Siberian | 7 | 7 | provisional | 0 | 3 |
| Tonkinese | 3 | 3 | insufficient | 2 | 7 |

The lockbox is independent of the 322-row train/val pool: no SHA-256, id,
title, author, individual, cattery or pHash ≤ 10 overlap. All 35 frozen test rows
were checked, not only the per-breed slices.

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
variants; the shipped classifier has no 90% validation point to transfer. Scores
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

## Remaining weaknesses

- Manx and Tonkinese lockboxes are below the 5-group floor; per-breed test rates
  for them are not measurements.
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
