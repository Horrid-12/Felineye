# Breed Experiment Results — Dataset v2 (2026-12-07)

Same-lockbox comparison of the shipped classifier, a frozen-BioCLIP
logistic head and a partially fine-tuned BioCLIP on
`breed-v2-test-freeze-2026-12-07` (35 images). Experiment only: no
checkpoint in `backend/models/`, no production inference, threshold, XP
or discovery change. Protocol and independence guarantees are in
`Documentation/Breed-Dataset-v2.md`.

## Setup

- Train partition only (185 images) fits both BioCLIP models; the
  validation partition (57 images, author-disjoint) selects
  confidence/margin abstention thresholds; the test lockbox (35 images,
  unseen authors/sources) is evaluated once, unchanged.
- Frozen head: frozen BioCLIP ONNX embeddings + class-balanced logistic
  regression (same recipe as v1).
- Fine-tuned BioCLIP: last 2 visual transformer blocks + projection +
  new linear head, 8 fixed epochs, AdamW (head 1e-3, encoder 1e-5),
  flip augmentation, seed 20261207. No validation-based checkpoint
  selection. Run in `.model-export` (torch CPU).
- Shipped classifier: production ONNX + production `decide_breed` shown
  separately from its validation-calibrated conf/margin variant
  (generic/unmapped top classes veto, shipped margin definition).
- Calibration (`backend/app/services/breed_abstention.py`): global pair
  maximises macro-F1 subject to ≥90% asserted precision on validation,
  then per-breed pairs under the same constraint (thin-support breeds
  fall back to global). Scores are model-specific and uncalibrated.

Scripts: `evaluate_breed_candidates.py` → `train_breed_finetune.py` →
`compare_breed_models.py`. Artifacts:
`backend/experiments/breed-v2-comparison-2026-12-07/` (candidate records,
fine-tune records/checkpoint, `metrics.json`, `summary.md`).

## Results (test lockbox, n=35)

| Model | Top-1 | Top-3 | Calibrated coverage | Calibrated precision | Calibrated macro-F1 |
| --- | ---: | ---: | ---: | ---: | ---: |
| Shipped (production thresholds) | 45.7% | 68.6% | 20.0% | 85.7% (6/7) | 0.151 |
| Shipped (val-calibrated conf/margin) | 45.7% | 68.6% | 82.9% | 44.8% (13/29) | 0.255 |
| Frozen BioCLIP head | 51.4% | 94.3% | 37.1% | 61.5% (8/13) | 0.273 |
| Fine-tuned BioCLIP (partial) | 51.4% | 97.1% | 60.0% | 57.1% (12/21) | 0.344 |

Validation ranking (n=57) for context: shipped 33.3% top-1, frozen head
61.4%, fine-tuned 71.9%. The fine-tune’s validation gain does **not**
transfer to unseen authors (test top-1 ties the frozen head), consistent
with train-author overfitting on 185 images.

## Calibration transfer (the uncomfortable part)

| Model | Val precision (selected) | Test precision | Val coverage | Test coverage |
| --- | ---: | ---: | ---: | ---: |
| Frozen head (global) | 91.7% (22/24) | 58.3% (7/12) | 42.1% | 34.3% |
| Fine-tuned (global) | 90.0% (27/30) | 57.9% (11/19) | 52.6% | 54.3% |
| Shipped (global) | 36.7% (18/49) — no 90% point exists on val | 44.8% (13/29) | 86.0% | 82.9% |

Thresholds chosen on 57 author-disjoint validation images do not hold
90% precision on 35 lockbox images from a different source mix
(Openverse/Flickr heavy, agent-reviewed to stricter breed criteria).
Per-breed pairs are thinner still (several rest on 3–5 asserted
validation images and are flagged `thin_support`). The shipped
production rule is the only variant above 80% test precision, at 20%
coverage and only 7 assertions — also unstable (its validation
precision was 40% on 5 assertions). **No model is production-ready on
this evidence, and no production threshold was changed.**

Per-breed test behaviour (calibrated): Siamese is the only class any
model separates reliably (precision 0.83–0.86). Manx (n=2) is never
correctly asserted; Tonkinese (n=3) tops out at recall 1/3. Norwegian
Forest assertions collapse under new authors (frozen head asserts none),
confirming the v1 author-dependency finding from the other side.

## Limitations

- Test lockbox is below the 5-group/breed floor for Manx (2) and
  Tonkinese (3); per-breed rates for those classes are placeholders, not
  measurements. Overall n=35 gives wide intervals (top-1 51% ≈ ±17pts).
- Train/val labels are single-reviewer Commons/Openverse categories with
  visual review, not pedigrees; test labels are agent visual reviews
  (`opencode`, overrideable in Dataset Studio).
- Validation and test differ in source mix, so calibration transfer is
  pessimistic/optimistic per breed in unknown directions.
- Fine-tuning is partial (2 blocks) on CPU with fixed epochs; fuller
  fine-tuning is unjustified at this data scale and was not attempted.

## Conclusion

On genuinely unseen authors/sources, the frozen-encoder head and its
partial fine-tune tie at 51% top-1, modestly above the shipped
classifier’s 46%, with far better top-3 (94–97% vs 69%). Abstention
calibration at a 90% precision target does not transfer from validation
to the lockbox for any model. Next steps are data, not tuning: breeder-
consented Manx/Tonkinese/NFO specimens to reach ≥5 verified lockbox
groups per breed (ideally 10+), a larger author-disjoint validation
partition, then re-freeze and re-run this exact comparison. Production
inference and thresholds remain unchanged.
