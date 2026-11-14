# Breed Classifier — Existing-Model Baseline

**Date:** 2026-11-14 · **Dataset:** `breed-v1-freeze-2026-11-14` (70 images) ·
**Status:** measurement only; no tuning, threshold change or model replacement.

This is Phase 4 of the training-readiness review. It evaluates the **shipped**
breed stage exactly as production uses it: `BreedClassifier` with its four TTA
views (full image, two centre crops, horizontal flip, logit-averaged) and
`policy.decide_breed` with the current thresholds.

```
backend\.venv\Scripts\python.exe backend\scripts\evaluate_breed_baseline.py
```

Artifact: `backend/datasets/frozen/breed-v1-freeze-2026-11-14/baseline.json`.

## Configuration

| Item | Value |
|---|---|
| Model | `dima806/cat_breed_image_detection` ViT-B/16 (ONNX) |
| Classes | 48 (22 catalogue breeds, 10 generic coat/type, 16 unmapped) |
| Input | 224×224, ImageNet mean/std 0.5 |
| TTA | 4 views, logit-averaged |
| Confidence floor | `BREED_MIN_CONFIDENCE=0.80` |
| Margin floor | `BREED_MIN_MARGIN=0.10` |
| Confusable-group margin | `BREED_CONFUSABLE_MARGIN=0.20` |
| Score semantics | uncalibrated softmax, **not** a probability |

No value above was chosen from this evaluation.

## Overall result

| Metric | Value |
|---|---:|
| Images | 70 |
| Top-1 accuracy (mapped catalogue breed) | **14.3%** (10/70) |
| Top-3 accuracy | **45.7%** (32/70) |
| Breed asserted | 9/70 |
| Abstention rate | **87.1%** |
| Accuracy when asserted | **0.0%** (0/9) |
| Macro F1 (assertion counted as prediction, abstention as error) | **0.000** |
| Majority-class accuracy | 34.3% |

The 95% Wilson interval for 10/70 top-1 is **7.9–24.3%**. For 0/9 asserted
correct it is **0–29.9%**: the sample is too small to say the asserted cases are
always wrong, but it gives no evidence that they are right.

## Per-breed

Top-1 uses the mapped class regardless of threshold. Asserted precision/recall
use the production decision; an abstention is a recall miss.

| Breed | n | Top-1 | Top-3 | Asserted | Asserted correct | Precision | Recall | F1 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Siberian | 24 | 1 | 5 | 1 | 0 | 0.00 | 0.00 | 0.00 |
| Tonkinese | 17 | 0 | 5 | 8 | 0 | 0.00 | 0.00 | 0.00 |
| Norwegian Forest Cat | 16 | 4 | 9 | 0 | 0 | 0.00 | 0.00 | 0.00 |
| Manx | 9 | 2 | 9 | 0 | 0 | 0.00 | 0.00 | 0.00 |
| Siamese | 4 | 3 | 4 | 0 | 0 | 0.00 | 0.00 | 0.00 |

Ranking is clearly better than assertion: Siamese is top-1 correct for 3 of 4
images, Norwegian Forest for 4 of 16, but the confidence floor blocks them. The
model's *ordering* is not useless; its *calibration* is the problem on this
pool, and this is exactly the known failure mode documented in
[Breed Validation](Breed-Validation.md).

## Top-1 confusion (mapped breed or explicit fallback)

| Truth ↓ / Prediction → | Manx | NFO | Siamese | Siberian | Tonkinese | Other breed | Generic / unmapped |
|---|---:|---:|---:|---:|---:|---:|---:|
| Manx (9) | **2** | 0 | 0 | 0 | 0 | 3 | 4 |
| Norwegian Forest (16) | 1 | **4** | 0 | 0 | 0 | 11 | 0 |
| Siamese (4) | 0 | 0 | **3** | 0 | 0 | 1 | 0 |
| Siberian (24) | 0 | 6 | 0 | **1** | 0 | 12 | 5 |
| Tonkinese (17) | 0 | 0 | 11 | 0 | **0** | 6 | 0 |

Dominant errors:

- **Siberian → Maine Coon / Persian / NFO / American Curl.** Only 1/24 correct;
  6 map to NFO, 12 to other catalogue breeds, 5 to unmapped classes.
- **Tonkinese → Siamese.** 11/17 top-1; the model never predicts Tonkinese.
- **NFO → Maine Coon.** 9/16 top-1, the known longhair confusion.
- **Manx** is split between Bombay, American Bobtail (unmapped) and Manx.
- **Siamese** is the only study breed the model ranks correctly more often than
  not (3/4).

## Assertion behaviour

Nine images clear every production gate; all nine are wrong:

| Truth | Asserted as | Score |
|---|---|---:|
| Tonkinese | Burmese | 0.974 |
| Tonkinese | Balinese | 0.960 |
| Tonkinese | Balinese | 0.891 |
| Tonkinese | Burmese | 0.874 |
| Tonkinese | Siamese | 0.893 |
| Tonkinese | Siamese | 0.867 |
| Tonkinese | Siamese | 0.848 |
| Tonkinese | Siamese | 0.803 |
| Siberian | Norwegian Forest Cat | 0.838 |

This is the dangerous quadrant: high-confidence, out-of-scope mistakes. It is
consistent with uncalibrated softmax scores and the colourpoint/longhair
confusable groups. The production abstention logic cannot catch these because
the rival class is not close enough in the top list; the wrong answer is simply
confident.

## Abstention reasons

| Reason | Count | Share |
|---|---:|---:|
| Top class below 0.80 confidence floor | 52 | 74.3% |
| Top class is generic/unmapped (abstention class) | 9 | 12.9% |
| Asserted | 9 | 12.9% |
| Below margin floor / confusable-group guard | 0 | 0% |

Most abstentions are low confidence, not generic-coat refusal. The score
distribution is broad: mean top-1 score **0.513**, median **0.534**, range
0.127–0.974.

| Top-1 score bin | 0.0–0.1 | 0.1–0.2 | 0.2–0.3 | 0.3–0.4 | 0.4–0.5 | 0.5–0.6 | 0.6–0.7 | 0.7–0.8 | 0.8–0.9 | 0.9–1.0 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Images | 0 | 4 | 15 | 9 | 3 | 14 | 9 | 7 | 7 | 2 |

Per-breed mean top-1 score: Manx 0.31, NFO 0.40, Siamese 0.59, Siberian 0.57,
Tonkinese 0.63. Tonkinese is both the most confident and the least correct.

## Why this is lower than the 53.5% validation figure

The 53.5% figure in [Breed Validation](Breed-Validation.md) covers 22 breeds and
86 audited images. This frozen set is not a random sample of those: it is the
five breeds the model already handles worst. Re-running the shipped model on
the existing validation fixtures reproduces **47/88 = 53.4%** top-1, so the
evaluation code is consistent. Restricting that same validation run to these
five breeds gives **3/10** correct (Manx 1/2, NFO 1/1, Siamese 1/2, Siberian
0/3, Tonkinese 0/2).

The correct conclusion is therefore not "the model suddenly regressed". It is:

- the model is acceptable on the broad 22-breed mix;
- it is weak on exactly the breeds this dataset collects;
- the 70-image pool is harder than the curated validation set (multi-cat
  scenes, kittens, low-saturation photos, 960 px thumbnails).

## Limitations

- The labels are single-reviewer Commons-category labels, not pedigrees.
- The sample is five breeds and 70 images; per-breed intervals are wide.
- The model's scores are uncalibrated, so threshold behaviour is not a
  probability statement.
- This is an evaluation on the pool the new dataset was collected from, not a
  held-out test set. It is a baseline for comparison, not a generalisation
  estimate.
- No tuning was performed. Changing thresholds to improve these numbers would
  violate the review's constraints and would not fix the underlying class
  confusion.
