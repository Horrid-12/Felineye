# Breed Experimental Pilot — Results and Limitations

**Date:** 2026-11-14 · **Dataset:** `breed-v1-freeze-2026-11-14` (70 images,
67 groups) · **Status:** experimental only; **not** a production model.

This is Phase 5 of the training-readiness review. Phase 3 concluded that an
**independent test set is not feasible**. The remaining question was whether a
small, honest experiment could still tell us anything. This pilot does that: it
learns a new head on frozen transfer features and evaluates it with grouped
cross-validation only. It is a feasibility probe, not a model to ship.

## Decision

- **End-to-end fine-tuning of the production ViT on 70 images: not feasible.**
  Four Siamese images cannot support a per-breed estimate, and a 70-image
  fine-tune would overfit the five known-confusable classes.
- **A grouped-CV frozen-encoder probe: feasible and informative.** It answers
  "is there visual signal in this pool that a supervised head can use?" without
  creating a misleading test set and without touching production.
- **Production readiness: no.** No checkpoint is exported to `backend/models/`,
  no inference route changed, and no threshold was lowered.

## Pipeline

| Component | Choice |
|---|---|
| Encoder | Frozen BioCLIP ViT-B/16 vision ONNX, 512-d embedding |
| Head | Multinomial logistic regression, trained from scratch |
| Class balance | Inverse-frequency sample weights (loss-level balanced sampling) |
| Augmentation | Horizontal flip + centre crops 85% and 70%; label-preserving only |
| Optimizer | Adam, learning rate 0.02, 600 full-batch steps |
| Regularisation | L2 0.01 |
| Seed | 20261114 (fixed; deterministic fold assignment and init) |
| Primary validation | 5-fold grouped stratified CV |
| Secondary validation | Leave-one-group-out (67 fits) |
| Grouping | Exact SHA-256 + pHash ≤ 10 + same title/author |
| Sensitivity grouping | Additionally group all images by photographer/cattery |
| Dataset version | `breed-v1-freeze-2026-11-14` |
| Checkpoint | `backend/experiments/breed-v1-pilot-2026-11-14/model.npz` |

The encoder is never updated. The head sees only the frozen embeddings. The
checkpoint is separate from `backend/models/cat_breed_vit.onnx` and is not
referenced by application code.

## Results

### Primary grouping (67 groups)

| Protocol | Top-1 accuracy | Top-3 accuracy | Macro F1 |
|---|---:|---:|---:|
| 5-fold grouped CV, pooled | **72.9%** | 100.0% | **0.623** |
| Leave-one-group-out, pooled | **68.6%** | 98.6% | **0.583** |
| Majority class (Siberian) | 34.3% | — | — |
| Production classifier, same images | 14.3% | 45.7% | 0.000 asserted |

5-fold accuracy spread: 62.5%, 64.3%, 76.9%, 84.6%, 78.6% (mean 73.4%, population
standard deviation 8.6 points). The fold spread matters more than the pooled
headline: n=70 cannot pin down a precise rate.

Per-breed, 5-fold pooled:

| Breed | Precision | Recall | F1 | Support |
|---|---:|---:|---:|---:|
| Manx | 0.67 | 0.67 | 0.67 | 9 |
| Norwegian Forest Cat | 0.86 | 0.38 | 0.52 | 16 |
| Siamese | 0.33 | 0.25 | 0.29 | 4 |
| Siberian | 0.73 | 1.00 | 0.84 | 24 |
| Tonkinese | 0.78 | 0.82 | 0.80 | 17 |

Per-breed, leave-one-group-out:

| Breed | Precision | Recall | F1 | Support |
|---|---:|---:|---:|---:|
| Manx | 0.67 | 0.67 | 0.67 | 9 |
| Norwegian Forest Cat | 0.83 | 0.31 | 0.45 | 16 |
| Siamese | 0.20 | 0.25 | 0.22 | 4 |
| Siberian | 0.70 | 0.96 | 0.81 | 24 |
| Tonkinese | 0.76 | 0.76 | 0.76 | 17 |

The model separates the two coat groups (longhair vs colourpoint) well, but
**Norwegian Forest Cat is still mostly predicted as Siberian** (8 of 16 in the
LOGO pass). Siamese and Manx are too small to interpret; their intervals span
most of the unit range.

### Sensitivity: group by photographer/cattery (42 groups)

| Protocol | Top-1 accuracy | Macro F1 |
|---|---:|---:|
| 5-fold grouped CV, pooled | **57.1%** | 0.477 |
| Leave-one-group-out, pooled | **62.9%** | 0.541 |

Fold accuracy spread: 41.2%, 46.7%, 70.0%, 72.2%, 60.0% (mean 58.0%, standard
deviation 12.3 points).

Grouping every image from the same author removes a possible background /
cattery shortcut and drops accuracy by roughly 6–16 points. It is still well
above the 34.3% majority class, so the signal is not *only* an author artefact —
but the drop is large enough that author-level leakage must be treated as a
real confound. Norwegian Forest recall falls to 0.13 in the 5-fold pass, which
shows how fragile that class is.

## What this does and does not show

**Shows**

- These 70 images contain visual structure a supervised head can learn:
  accuracy is roughly double the majority-class rate even under leave-one-group-out.
- The production model's 14.3% top-1 is not a ceiling imposed by the images.
  A different transfer feature and a small trained head do substantially better
  *on these labels*.
- Confusion is concentrated in the same places: NFO↔Siberian, Tonkinese↔Siamese.

**Does not show**

- That a new production classifier is ready. There is no independent test set,
  no second reviewer, no pedigree label, and no evidence that the signal
  generalises beyond Wikimedia Commons.
- That BioCLIP features are the right long-term encoder for breeds. BioCLIP is
  a species model; foundation-model pretraining may include some of these
  images, which would inflate the result. Treat the number as an upper bound.
- That 70 images are enough. The author-grouped sensitivity and the unstable
  NFO/Siamese recalls are the opposite signal.
- That the production classifier should be replaced. It remains untouched and
  its conservative abstention behaviour is still the safer production choice.

## Limitations

1. **No independent test.** Every number is cross-validated on the same 70
   images used to choose the encoder and head family.
2. **Grouping is inferred.** Same-cat photos with different titles and authors
   can still straddle folds; author grouping is a partial mitigation.
3. **Weak labels.** Single-reviewer Commons categories, not pedigrees. A model
   can fit label noise and look better than it is.
4. **Foundation-model contamination is possible.** CLIP/BioCLIP pretraining data
   may contain some of these public images; the probe cannot rule that out.
5. **Tiny classes.** Siamese n=4 and Manx n=9 produce unstable per-breed rates.
6. **One architecture, fixed hyperparameters.** No tuning was performed, by
   design. A different head or regularisation could move the result; that
   movement would not make the dataset bigger.
7. **No calibration.** The head's softmax is not calibrated and no threshold
   policy was designed. It is not a substitute for `policy.decide_breed`.

## Reproduce

```powershell
# Requires the BioCLIP vision weights
backend\.venv\Scripts\python.exe backend\scripts\setup_identification_models.py --check

# Primary experiment
backend\.venv\Scripts\python.exe backend\scripts\train_breed_experiment.py

# Author-grouped sensitivity
backend\.venv\Scripts\python.exe backend\scripts\train_breed_experiment.py `
  --group-by-author --experiment-id breed-v1-pilot-author-2026-11-14
```

Artifacts:

- `backend/experiments/breed-v1-pilot-2026-11-14/config.json` — architecture,
  hyperparameters, seed, dataset version, grouping rule.
- `backend/experiments/breed-v1-pilot-2026-11-14/metrics.json` — fold metrics,
  pooled metrics, per-image out-of-fold predictions, limitations.
- `backend/experiments/breed-v1-pilot-2026-11-14/model.npz` — isolated head
  checkpoint (gitignored).
- `backend/experiments/breed-v1-pilot-author-2026-11-14/` — sensitivity run.

## Recommendation

Do **not** promote this pilot. Use it as evidence that the images are not
hopeless, then fix the data:

1. Collect to **25–30 group-distinct, second-reviewed images per breed**,
   prioritising Siamese (+26), Manx (+21), NFO (+14) and Tonkinese (+13).
2. Record `individual_id` (or cattery/session ID) at collection time so
   same-cat grouping is explicit rather than inferred.
3. Prefer new photographers and sources; the author-grouped sensitivity shows
   source concentration materially changes the result.
4. Add a tail-visible requirement for Manx, and a colourpoint checklist for
   Siamese/Tonkinese, as already encoded in `SPECIAL_CHECKS`.
5. Only after that, compare a fine-tuned model with the shipped classifier on a
   genuine author-held-out test set. Until then, keep production as is.
