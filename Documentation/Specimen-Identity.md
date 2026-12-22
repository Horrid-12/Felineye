# Specimen Identity — Audit and Assignments

**Status:** evidence-backed IDs applied 2026-12-06 (65 rows changed, append-only
log `backend/datasets/breed-v1/specimen_assignments.jsonl`). Coverage below
refreshed 2026-12-19 after human review of the v1 queue (8 newly eligible rows,
0 new identified specimens); the 2026-12-22 lockbox source-evidence review
added no assignments. No review decision, eligibility, split, training or
production behaviour changed. The dataset is **not** frozen.

## Rule

An `individual_id` is assigned only when the evidence supports one specific
cat across ≥2 rows:

1. **Named series** — the same cat named in multiple Commons titles by the
   same author (e.g. `SIA Alexy an Angel Sighs of Americano` ×8,
   `TON Edelweiss Ashana Magical` ×7, `Sid` ×5, `Linus the Manx` ×4).
2. **Same-photo pairs** — original + cropped revision of one photograph
   (same normalized title + author; verified pairs only).
3. **Same-session series** — sequential same-day files with a distinctive
   shared title (`Friendly cat, 2016 09 13` a/b/d/e; consecutive geograph
   IDs for the Ballavolley white Manx).
4. **Cattery-only** — cattery stated in the Commons title/author
   (Edenvane, van Zuylenhove) without a stated individual.

Everything else stays explicitly unknown. In particular, **no singletons**
were assigned (a name in one title, with no corroborating photo, gets no ID),
and image counts are never reported as specimen counts.

Rules live in `backend/app/services/specimen_identity.py` (`_RULES`, each with
its evidence note). Re-run:

```text
backend\.venv\Scripts\python.exe backend\scripts\assign_specimen_ids.py --reviewer opencode
backend\.venv\Scripts\python.exe backend\scripts\assign_specimen_ids.py --reviewer opencode --apply
```

Dry-run is the default; apply is idempotent and append-only. To extend
coverage, add a rule only with evidence of the kinds above — never guess
from author alone.

## Coverage (training-eligible images, 2026-12-19)

| Breed | Eligible images | Identified images | Unique individuals | Unknown identity | Max images / specimen |
| --- | ---: | ---: | ---: | ---: | ---: |
| Siamese | 86 | 25 | 7 | 61 | 8 |
| Norwegian Forest Cat | 59 | 2 | 1 | 57 | 2 |
| Tonkinese | 50 | 20 | 6 | 30 | 7 |
| Siberian | 42 | 7 | 3 | 35 | 3 |
| Manx | 35 | 6 | 2 | 29 | 4 |
| **Total** | **272** | **60** | **19** | **212** | 8 |

Catteries among eligible images: Tonkinese — `edenvane`, `van-zuylenhove`
(source-stated). All other breeds: none stated.

Dataset Studio shows these numbers per breed: the breeder-collection panel
(identified / unknown ID / max per specimen) and the collection-gaps panel
(specimens + unknown ID). API fields: `eligible_specimens`,
`identified_images`, `unknown_identity_images`, `unique_catteries`,
`images_per_specimen_max`.

## Deliberately left unknown

- **Elma NFO household (28 images)** — ≥2 cats (titles name Bella/Víkingur
  together); per-photo cat cannot be established from titles alone.
- **Gabinio / Paolo Monti historical Siamese** — same era/author, generic
  titles, possibly several cats.
- **Named singletons** (e.g. Manx `Beatrice`, `Dante`; Siberian show-cat
  names) — one photo each, no corroborating series.
- **Murmur's `golden` / `cuccioli`** — colour/litter titles, not one
  identified cat (the crop pair still groups via pHash for splits).
- **Karen England kittens (Petal/Pixie/Poe)** — photos contain multiple
  kittens; no single-subject ID is honest.
- Generic colour titles (`Siam chocolate point`, `Brown-mink`, …) and
  single-photo authors generally.
- **Lockbox named subjects (2026-12-22 source-evidence review)** - Manx
  *Lucy* (A.Davey ×2) and Tonkinese *Shugo* (Andy Atzert ×2) are same-cat
  series confirmed by the photographers' captions, but all four rows are now
  non-open-licensed (All Rights Reserved / CC BY-NC-SA 2.0), so no ID was
  applied to ineligible rows. Chatelaine/Tropea photos each contain both cats,
  so no single-subject ID is honest. No rule changed; the 19 pool individuals
  are unchanged.

## Split safety

- `build_image_groups` (breed_training_audit) unions rows sharing an
  `individual_id` (or cattery, exact hash, pHash ≤10, same title+author), and
  `grouped_folds` assigns whole groups to folds — an identified individual
  can never straddle train/val/test. Regression-tested.
- Current eligible set forms 221 image groups; group-disjoint split
  feasibility passes for every breed (min. 28 groups, Tonkinese).
- **Author-held-out** feasibility counts distinct author groups per breed
  (need ≥9 = 5 test + 3 val + 1 train): Manx 20, NFO 20, Siamese 40,
  Siberian 15, Tonkinese 11 — feasible for all five breeds, but Siberian and
  Tonkinese margins are thin. Note `normalize_author`
  keeps the first author token, so author groups are conservative
  (over-grouped, never under-grouped).
- Unknown-identity images form singleton groups unless linked by
  hash/title rules, so same-cat leakage among the 212 unknown images is
  possible and is the main residual risk. That is exactly what breeder
  intake with recorded animal IDs fixes going forward.

## Remaining gaps

- 212/272 eligible images (78%) have no individual identity.
- No Commons-row `individual_id` exists for the Elma NFO household or other
  multi-cat series above; assigning them needs per-photo visual evidence
  recorded as new rules, not inference from author.
- Breeder-consented intake records IDs at collection time
  (`animals.jsonl` workflow) — future rows should arrive identified.
