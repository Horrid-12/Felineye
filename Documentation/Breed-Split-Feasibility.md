# Breed Split Feasibility

**Date:** 2026-11-14 · **Dataset:** `breed-v1-freeze-2026-11-14` (70 images,
67 groups) · **Status:** no independent test split created.

This is Phase 3 of the training-readiness review. It asks one question: can the
frozen data support a **leakage-safe** train/validation/test split that is also
statistically meaningful? The answer is **no**.

## Method

1. Treat each image group as atomic. A group is any set of rows joined by an
   exact SHA-256 match, a pHash distance ≤ 10, or the same normalised title and
   author (crop/revision siblings). The freeze has 70 images in **67 groups**.
2. Require every breed to supply, from distinct groups:
   - at least **5 test groups** — the floor at which a per-breed rate is not a
     coin flip,
   - at least **3 validation groups** — the floor for an early-stopping signal,
   - at least **1 training group**.
3. If any breed cannot meet that floor, report the split as infeasible and do
   not create a tiny test set.

A five-image test slice is already weak: a 4/5 correct result has a 95% Wilson
interval of **0.38–0.96**. A 1/4 result spans **0.05–0.70**. Creating such a
test set would invite over-reading noise.

## Result

| Breed | Images | Groups | Groups needed | Test possible | Val possible | Feasible |
|---|---:|---:|---:|---:|---:|---|
| Siberian | 24 | 23 | 9 | 5 | 3 | yes |
| Tonkinese | 17 | 16 | 9 | 5 | 3 | yes |
| Norwegian Forest Cat | 16 | 15 | 9 | 5 | 3 | yes |
| Manx | 9 | 9 | 9 | 5 | 3 | yes (no slack) |
| **Siamese** | **4** | **4** | **9** | **4** | **3** | **no** |

**Bottleneck:** Siamese. Four groups cannot yield five test groups *and* three
validation groups *and* a training group. Manx only just clears the floor, so a
split would leave no margin for a second fold or a bad-luck holdout.

Even the four "feasible" breeds would be evaluated on five images each — 20 test
images in total, with 95% intervals roughly ±30–40 percentage points. That is
not an independent test set in any useful sense.

## Recommendation

**Do not hold out a test set from this snapshot.**

Use **repeated grouped stratified cross-validation** instead:

- 5-fold grouped CV over the 67 atomic groups, stratified by breed, repeated
  with several fixed seeds (at minimum the one recorded in the pilot).
- Report mean and spread across folds, not a single headline number.
- Keep an additional **leave-one-group-out** pass as a stability check. It gives
  every image exactly one out-of-group prediction and handles the tiny Siamese
  class without pretending a fold is representative.
- Once new, independent data arrives, reserve a genuine holdout at the **author
  or cattery level**, not just the image level, so backgrounds cannot leak.
- Do not compare models on the same 70 images and call the winner "better"
  without the fold spread.

The experimental pilot in
[Experiment Results](Breed-Experiment-Results.md) follows this recommendation.

## What additional data would make a real split possible

The statistical floor above is 9 groups per breed (5 test + 3 validation + 1
train), so the immediate arithmetic gap is **5 more Siamese groups** and no
strict gap for the other four. That is a floor for *a split existing*, not for a
trustworthy model.

A practical target is **25–30 verified, group-distinct images per breed**:

| Breed | Current | Target | Additional |
|---|---:|---:|---:|
| Siberian | 24 | 30 | 6 |
| Tonkinese | 17 | 30 | 13 |
| Norwegian Forest Cat | 16 | 30 | 14 |
| Manx | 9 | 30 | 21 |
| Siamese | 4 | 30 | 26 |
| **Total** | **70** | **150** | **80** |

That would support a 70/15/15 grouped split with roughly 4–5 test images per
breed — still small, but no longer a single-image anecdote. For per-breed
confidence intervals tighter than ±20 points, 50+ images per breed are needed.

The collection priorities are therefore Siamese, Manx, Norwegian Forest Cat and
Tonkinese, with extra Siberian images useful mainly for balance. See the
[Dataset Audit](Breed-Training-Readiness-Audit.md) for the constraints these
new images must satisfy (tail-visible Manx, colourpoint checks, real
photographs, second reviewer).
