# Breed Training-Readiness — Dataset Freeze and Audit

**Date:** 2026-11-14 · **Status:** audit only; no production model, inference route,
XP or discovery code changed.

This is Phase 1 (freeze) and Phase 2 (data audit) of the training-readiness
review. The companion reports are [Split Feasibility](Breed-Split-Feasibility.md),
[Production Baseline](Breed-Baseline-Evaluation.md) and
[Experimental Pilot](Breed-Experiment-Results.md).

## Reproduce

```powershell
backend\.venv\Scripts\python.exe backend\scripts\freeze_breed_dataset.py
backend\.venv\Scripts\python.exe backend\scripts\freeze_breed_dataset.py --verify
backend\.venv\Scripts\python.exe backend\scripts\audit_breed_training.py
```

Artifacts live in `backend/datasets/frozen/breed-v1-freeze-2026-11-14/`:
`manifest.jsonl`, `reviews.jsonl`, `asset_types.jsonl`, `provenance.json`,
`identification_evidence.json`, `quality_audit_snapshot.json`, `checksums.sha256`
and byte-identical `images/`. The images are gitignored; the provenance and
checksums are tracked so the snapshot can be verified after a clone.

## 1. What was frozen

The freeze contains exactly the rows for which the existing eligibility rule
`training_eligibility(asset_type, review_status)` is true — **70 records**. The
rule was recomputed from the live review log, not trusted from the manifest.

| Breed | Images | Atomic groups |
|---|---:|---:|
| Siberian | 24 | 23 |
| Tonkinese | 17 | 16 |
| Norwegian Forest Cat | 16 | 15 |
| Manx | 9 | 9 |
| Siamese | 4 | 4 |
| **Total** | **70** | **67** |

150 rows were excluded: 57 verified rows still have `asset_type=unknown`
(`asset_type_unknown`), and 93 rows were not verified or not photographic. This
is intentional: label confidence is not an eligibility rule, and an unknown
asset is not a photograph until someone classifies it.

The snapshot records, per image: SHA-256, perceptual hash, breed label, source
page, author, licence, attribution flag, asset classification, every review
decision with reviewer and timestamp, collector quality flags, and the scan
quality flags. `checksums.sha256` covers all 70 image files; `--verify`
recomputes both the checksum contract and every manifest hash.

**Limitations recorded in the snapshot itself**

- Five breeds only; the other 17 CFA breeds are absent.
- One reviewer (`Howwid`) approved every row; there is no inter-reviewer
  agreement estimate.
- Labels are Commons category membership plus one visual approval, not pedigree.
- No `individual_id` exists; same-cat grouping is inferred from hashes, pHash,
  title and author, and may miss different photos of one cat.
- The production classifier's scores are uncalibrated softmax values.

## 2. Duplicates and same-individual evidence

- **Exact SHA-256 duplicates:** 0.
- **Near-duplicate groups:** 3 (67 atomic groups from 70 images).

| Group | Files | Relation | Distance |
|---|---|---|---|
| `grp-10d39fbd2fa5` | `BlackNorwegianForestCatWinter.jpg` / `… (2009; cropped 2023).jpg` | pHash + same title/author | 10 |
| `grp-6bc8e3c7adb9` | `Eoleet Arcadia.jpg` / `… (2010; cropped 2026).jpg` | same title/author | — |
| `grp-b9ebbbd0366d` | `Gatto Siberiano cuccioli.JPG` / `… (cropped).JPG` | pHash + same title/author | 6 |

There is no `duplicate_of` or individual field in the source schema. The audit
reports what it can prove (same file, pHash ≤ 10, crop/revision siblings) and
does not claim that the remaining 67 groups are different cats. This is why
Phase 3 groups before splitting.

## 3. Image quality and resolution

Measured on the **decoded** files, not on the manifest metadata:

| Short side | Images |
|---|---:|
| ≥ 2000 px | 0 |
| 1000–1999 px | 0 |
| 800–999 px | 27 |
| 400–799 px | 43 |
| < 400 px | 0 |

All 70 decode, and none are below 400 px on the short side. That is a
reasonable floor but not high-resolution: the collector stored 960 px
thumbnails while the manifest's `width`/`height` still describe the original
Commons file. **44 of 70 rows therefore report larger dimensions than the bytes
on disk.** File size matches the stored file; only the dimensions are stale.
This matters for any future training run: the effective dataset is 960 px, not
the multi-megapixel values in the manifest.

- 2 NFO rows carry the collector's `greyscale` flag
  (`All the new borns`, `Castor av Froskeland`). A pixel-level check finds no
  fully greyscale image; both are low-saturation or toned. They were verified
  before the quality gate existed and remain eligible. Do not silently delete
  them; a second reviewer should decide whether they are useful.
- No image is flagged `foreign_breed` or `irrelevant_subject` in the eligible
  set. Those flags live on rejected/pending rows outside the freeze.
- Aspect ratios run 0.60–1.70, so some photos are strongly portrait or
  landscape. The production classifier squashes to 224×224; the experimental
  pilot centre-crops instead.

## 4. Labels and provenance

- **Review status:** 70/70 `verified`; 70/70 `label_confidence=verified`.
- **Asset type:** 70/70 `animal_photograph`.
- **Reviewer:** one reviewer, `Howwid`; every row has exactly one approval.
- **Source:** 70/70 Wikimedia Commons; 70/70 have a description page and author.
- **Authors:** 46 distinct. Some authors supplied several images of one breed
  (up to 6), which is a source/background leakage risk, not proof of one cat.
- **Licences:** 9 distinct, all attribution-friendly —
  CC BY-SA 4.0 ×20, CC BY-SA 3.0 ×15, CC BY 2.0 ×9, CC BY-SA 2.0 ×9,
  CC BY 3.0 ×8, Public domain ×4, CC0 ×3, CC BY 4.0 ×1, CC BY-SA 2.0 de ×1.
  No NC or ND licence is present.
- `license_url` is empty for all 70 rows. The licence string and the Commons
  description page are the recorded evidence; verify the page before
  redistribution.
- **Possible label uncertainty** is concentrated where the visual classes
  overlap: Siamese/Tonkinese/Balinese (colourpoint), Siberian/Norwegian Forest
  Cat/Maine Coon (longhair), and Manx/Japanese Bobtail (tail). The baseline
  errors match those pairs (Phase 4 report). That is a *warning*, not proof of
  mislabelling: the model is known to confuse these classes even on correct
  labels.

## 5. Class imbalance

| Breed | Images | Share |
|---|---:|---:|
| Siberian | 24 | 34.3% |
| Tonkinese | 17 | 24.3% |
| Norwegian Forest Cat | 16 | 22.9% |
| Manx | 9 | 12.9% |
| Siamese | 4 | 5.7% |

Largest/smallest ratio **6.0×**. A majority-class predictor scores 34.3%.
Siamese contributes four images in total, so any per-breed Siamese estimate is
an anecdote, not a rate. This imbalance is a data-collection problem, not
something class weights can fix.

## 6. Findings that constrain the next phases

1. **No exact duplicates, three near-duplicate groups, 67 atomic groups.**
   Grouping is tractable but must be respected; a random split would leak.
2. **Siamese (4) cannot support a per-breed test or validation slice.**
   Five test groups plus three validation groups plus one training group is not
   available for that class; the split is not honest.
3. **Effective resolution is 960 px maximum.** Do not describe this as a
   high-resolution dataset.
4. **44/70 manifest dimension records are stale.** Fix the collector before
   regenerating metadata; the audit keeps actual decoded sizes separately.
5. **Single-reviewer weak labels.** Training can start on them, but claims must
   be limited to "Commons-category agreement", not breed verification.
6. **Author concentration.** Six images from one Siberian cattery and four from
   one NFO photographer mean author-grouped validation is a necessary
   sensitivity check, not an optional one.

No record was removed, relabelled or edited by this audit.

## Addendum — 2026-12-03

- **Stored-file dimensions repaired.** The collector now records `width`, `height`, `bytes` and `format` from the decoded thumbnail. `collect_breed_dataset.py --repair-metadata` rewrote all **220** existing manifest rows; every row now matches its file. The audit's 960 px finding still describes the effective source bytes, but the metadata no longer claims multi-megapixel originals.
- **Explicit grouping fields added.** `individual_id`, `cattery_id` and `group_notes` can be recorded with `review_breed_candidates.py annotate`; training groups union equal non-null IDs, with relation tags `same_individual` / `same_cattery`. No IDs were invented: existing rows default to `null` until a source states one.
- **Second-review queue.** `gallery --status contested` produces a focused gallery for the second reviewer; the review log remains append-only and the default quorum is unchanged, so existing single-review rows are not retroactively invalidated.
- These are tooling/metadata changes only. No label, split, eligibility, model or production inference changed.
