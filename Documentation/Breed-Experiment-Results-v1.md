# Breed Experiment Results — Dataset v1 (2026-12-06)

Frozen-encoder comparison on `breed-v1-freeze-2026-12-06` (222 images).
Experiment only: no checkpoint in `backend/models/`, no production
inference, threshold, XP or discovery change. Training was explicitly
authorised after the freeze inspection; this report is the evidence for
any later production decision, which remains separate.

## Setup

- Encoder: frozen BioCLIP ViT-B/16 vision ONNX (512-d), unchanged.
- Head: multinomial logistic regression from scratch, class-balanced,
  L2 0.01, Adam lr 0.02 × 600 steps, seed 20261114.
- Augmentation (train): full + flip + centre crops 0.85/0.70.
- Grouped run: 175 groups (exact hash + pHash ≤10 + explicit
  individual/cattery + same title/author).
- Author-held-out run: 95 groups (additionally same-author union).
- No independent test set: 5-fold grouped CV + leave-one-group-out only.
- The experiment head always predicts (no abstention), so compare it
  against the shipped classifier's **top-1**, not its asserted accuracy.

## Shipped classifier baseline (same 222 images)

- Top-1 **31.5%** (70/222), top-3 52.2%, macro-F1 (top-1) 0.282.
- Asserted (confidence ≥0.80, margin ≥0.10): 41/222 (18.5% coverage),
  asserted accuracy 58.5% (24/41). All 24 correct assertions are Siamese.
- Per-breed top-1: Siamese 54/78, Manx 6/28, Norwegian Forest 6/44,
  Siberian 1/34, Tonkinese 3/38.
- Per-breed asserted correct: Siamese 24/27, Manx 0/1, NFO 0/0,
  Siberian 0/3, **Tonkinese 0/10** — every asserted Tonkinese estimate
  on this freeze is wrong, consistent with the reported weak Tonkinese
  confidence. Abstentions: 154 below confidence floor, 23 unmapped top
  class, 4 generic top class.

## Experiment head vs baseline

| Protocol | Accuracy | Macro-F1 | Top-3 |
| --- | ---: | ---: | ---: |
| Grouped 5-fold (175 groups) | 65.8% | 0.617 | 96.9% |
| Grouped LOGO | 68.0% | 0.653 | 96.9% |
| Author-held-out 5-fold (95 groups) | 57.2% | 0.507 | 95.1% |
| Author-held-out LOGO | 59.5% | 0.543 | 93.7% |
| Shipped classifier top-1 | 31.5% | 0.282 | 52.2% |
| Majority class (Siamese) | 35.1% | — | — |

Per-label F1 (grouped 5-fold / author LOGO):

| Breed | Grouped 5-fold | Author LOGO | Shipped top-1 recall |
| --- | ---: | ---: | ---: |
| Manx | 0.38 | 0.42 | 0.21 |
| Norwegian Forest Cat | 0.68 | 0.26 | 0.14 |
| Siamese | 0.74 | 0.76 | 0.69 |
| Siberian | 0.79 | 0.76 | 0.03 |
| Tonkinese | 0.49 | 0.52 | 0.08 |

Main confusions (grouped LOGO): Tonkinese↔Siamese (12–14 each way),
Manx↔Norwegian Forest/Siberian. Under author-held-out, Norwegian Forest
recall collapses to 0.18: one author (Elma, 28/44 NFO images) dominates
the breed, so holding that author out removes most of its training
signal — the clearest author-diversity gap in the dataset.

## Limitations

- No independent test set; grouped CV only, wide uncertainty at n=222.
- 165/222 images have unknown individual identity; same-cat photos can
  still straddle grouped folds (author-held-out bounds this).
- 150/222 labels are category-only evidence (Commons category + visual
  review), not pedigree.
- BioCLIP was trained for species, not breed discrimination.
- The experiment head has no abstention policy; production use would
  need calibrated confidence/margin rules and per-breed thresholds —
  a separate change requiring separate approval.

## Conclusion

The frozen-encoder head roughly doubles shipped top-1 accuracy even
under author-held-out grouping (57–60% vs 31.5%), driven by Siberian,
Siamese and Tonkinese gains. It is **not** production-ready: no
abstention calibration, NFO author concentration, Manx/Tonkinese
confusion, and no independent test set. Recommended next steps before
any production consideration: collect author-diverse NFO and more
Manx/Tonkinese specimens (breeder intake), freeze a v2 with an
independent group-held-out test set, and calibrate abstention on it.

Artifacts: `backend/experiments/breed-v1-grouped-2026-12-06/`,
`backend/experiments/breed-v1-author-heldout-2026-12-06/`,
`backend/datasets/frozen/breed-v1-freeze-2026-12-06/baseline.json`.
