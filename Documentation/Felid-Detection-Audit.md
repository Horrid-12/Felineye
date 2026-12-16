# Dark-Coat Felid Detection Failure - Root Cause and Audit

**Date:** 2026-12-03 · **Status:** audit complete, with one status-only stopgap
enabled. No production weight, detection threshold, species threshold, XP or
discovery behaviour was changed. When both detectors reject, a *P. pardus*/*P. onca*
top candidate at or above `0.24` now returns `unable_to_identify` (“possible
melanistic felid”) instead of `non_feline_detected`. The gate still does not confirm
these images, so the `melanistic-leopard.jpg` gate regression remains
`xfail(strict=True)`.

A melanistic leopard or jaguar can return `NO FELINE DETECTED` because the pipeline
has no object detector. It uses two whole-image classifiers, and both can reject a
uniformly black felid before species ranking or XP are reached.

## 1. Complete inference path

`POST /api/identify` (`backend/app/routes/identify.py:15`) validates the upload,
keeps the image in memory, and calls `pipeline.identify()`
(`backend/app/services/identification/pipeline.py:525`). The default provider is
BioCLIP ViT-B/16 with the MobileNetV2-12 ImageNet gate
(`bioclip_classifier.py`, `imagenet_gate.py`).

There is **no detector and no bounding box** anywhere in the path. The image is
resized and classified whole:

1. **BioCLIP** resizes the shortest side to 224, centre-crops 224×224, and compares
   one image embedding against 49 text embeddings (41 species + 8 non-feline
   prompts: dog, crocodile, car, landscape, person, building, food, bird).
   - `feline_evidence = best cat similarity − best non-feline similarity`
   - `bioclip_feline = feline_evidence >= FELINE_MARGIN_THRESHOLD` (default `0.04`)
   (`bioclip_classifier.py:178-180`).
2. **ImageNet gate** resizes the whole image to 224×224 with no crop and runs
   MobileNetV2-12 over 1,000 ImageNet classes.
   - `gate_feline = top_label in FELINE_IMAGENET_LABELS`
     **or** `sum(feline class probabilities) >= 0.20`
   (`imagenet_gate.py:186-193`).
3. **Merge** (`bioclip_classifier.py:229-248`):
   - both true → feline detected;
   - both false → feline **not** detected, no conflict;
   - disagreement → `content_conflict`, unless the gate is strong enough to rescue
     (`top label is feline` or `feline mass >= 0.40`, and BioCLIP evidence `>= -0.05`).
4. `pipeline.py:602` checks for the melanistic stopgap (lines 604-617), then
   converts “not detected” into `non_feline_detected`; the frontend
   maps that status to `NO FELINE DETECTED` (`IdentifyPage.tsx:57,216`).

The quality gate is not responsible: `assess_image_quality()` runs before inference
but does not reject at the detection stage. It only downgrades an already accepted
species result when the image is blurry or badly exposed.

### Exact rejection condition

For the reported case, both conditions below were true:

- ImageNet gate: top class not feline **and** aggregate feline softmax `< 0.20`.
- BioCLIP: cat-minus-non-feline cosine margin `< 0.04`.

With both false, `content_conflict` stays false and the pipeline returns
`non_feline_detected`, not `unable_to_identify`.

## 2. Test set and method

33 photographs, six cohorts, all from Wikimedia Commons except four existing local
fixtures. Images were fetched at 1,200 px and classified by the unmodified
production pipeline (`IdentificationPipeline()`); nothing was tuned.

| Cohort | n | Examples |
| --- | ---: | --- |
| Melanistic leopard | 6 | India, Kenya (Giza), captive |
| Melanistic jaguar | 5 | USFWS, captive zoo |
| Normally coloured leopard | 5 | Etosha, Kruger |
| Normally coloured jaguar | 5 | Pantanal |
| Other large felids | 6 | tiger, lion, cheetah, cougar, serval |
| Non-felid negatives | 6 | black Labrador, American black bear, Chihuahua, crocodile |

The same images were re-run through seven label-preserving variants: original,
brightened (γ 0.55), darkened (γ 1.8), histogram-equalised, autocontrast, 60% centre
crop, and greyscale. These test causes; they are never written to source files and
never affect production.

Artifacts: `backend/experiments/felid-detection-audit-2026-12-03/`
(`probe_results.json`, `probe_set.json`, `summary.json`). Models are pinned in
section 9.

## 3. Detection results

Rates are fractions of each cohort. “Margin” is BioCLIP only; “gate” is the
ImageNet gate; “both” is both stages passing. “Species floor” is top cat
similarity `>= 0.32`.

| Cohort | Non-feline | Conflict | BioCLIP margin | Gate | Both | Species floor | Mean evidence | Mean gate mass |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Melanistic leopard | **5/6** | 1/6 | 1/6 | **0/6** | **0/6** | 0/6 | +0.003 | 0.041 |
| Melanistic jaguar | 2/5 | 1/5 | 3/5 | 2/5 | 2/5 | 1/5 | +0.070 | 0.405 |
| Normal leopard | 0/5 | 0/5 | 5/5 | 5/5 | 5/5 | 5/5 | +0.121 | 0.988 |
| Normal jaguar | 0/5 | 0/5 | 5/5 | 5/5 | 5/5 | 5/5 | +0.150 | 1.000 |
| Other large felids | 0/6 | 0/6 | 6/6 | 6/6 | 6/6 | 6/6 | +0.129 | 0.994 |
| Negative controls | 5/6 | 1/6 | 1/6 | 0/6 | 0/6 | 0/6 | −0.062 | 0.0001 |

Observed ranges (original images): black-leopard BioCLIP evidence −0.074 to +0.075
and gate mass 0.0002 to 0.170; black-jaguar evidence +0.025 to +0.153 and gate mass
0.0007 to 1.000; normal-leopard evidence +0.110 to +0.134 and gate mass 0.944 to
1.000; negative-control evidence −0.173 to +0.065 and gate mass 0 to 0.0005. The
black-leopard and normal-leopard distributions do not overlap on gate mass, but the
black-coat mass is below the floor rather than above it.

Outcomes:

- **Black leopards: 0/6 pass detection.** Five are hard `NO FELINE DETECTED`; one
  (`melanistic_leopard_02`) clears the BioCLIP margin but the gate rejects it, so it
  becomes a content conflict (`unable_to_identify`). The gate found a feline top-1
  class in **none** of the six.
- **Black jaguars: 2/5 pass detection**, one of which clears the species floor and
  is identified as *Panthera onca*. Two are hard non-feline; one is a conflict; one
  passes both detection stages but stops at the species similarity floor (0.316).
- **Normally coloured leopards and jaguars: 10/10 identified**, with 100% gate and
  BioCLIP detection. The same pipeline, same weights, same thresholds.
- **Negatives:** 5/6 hard non-feline, 0/6 gate detections. One black bear clears the
  BioCLIP margin (0.065) but the gate rejects it, producing a conflict. That conflict
  guard is doing real work.
- **Other large felids:** all detected. One tiger was classified as a domestic cat
  (`felis-catus`, 0.387) — a species-ranking error, not a detection failure.

No bounding boxes can be reported because the gate emits none. Its top-8 classes are
whole-image predictions only.

## 4. False-negative examples

Seven black-coat images were rejected at detection. BioCLIP often ranks the correct
genus first, but with low similarity; the gate maps the dark coat to unrelated
ImageNet classes.

| Image | BioCLIP top cat | Margin | Gate top class | Feline mass |
| --- | --- | ---: | --- | ---: |
| `melanistic_leopard_01` | *Panthera pardus* 0.270 | +0.022 | mongoose 0.176 | 0.005 |
| `melanistic_leopard_03` | *Panthera pardus* 0.261 | −0.005 | Gordon setter 0.592 | 0.0002 |
| `melanistic_leopard_04` | *Puma concolor* 0.254 | −0.074 | sea lion 0.211 | 0.170 |
| `melanistic_leopard_05` | *Panthera onca* 0.285 | +0.011 | American black bear 0.885 | 0.001 |
| `melanistic_leopard_06` | *Panthera onca* 0.299 | −0.013 | chimpanzee 0.213 | 0.034 |
| `melanistic_jaguar_02` | *Panthera onca* 0.265 | +0.025 | American black bear 0.964 | 0.004 |
| `melanistic_jaguar_05` | *Panthera onca* 0.232 | +0.028 | American black bear 0.980 | 0.001 |

The pattern is consistent: the gate has no melanistic *Panthera* class, so black fur
becomes “black bear”, “Gordon setter”, “mongoose”, “warthog”, “sea lion”, or
“chimpanzee”. In `melanistic_leopard_01` and `_03`, **no feline class appears in the
gate’s top eight at all**. The highest gate mass among six black leopards is 0.170,
still below the 0.20 floor.

## 5. What actually causes it

**Dark fur is the dominant factor, but not simple under-exposure.**

| Variant | Black leopard non-feline / gate / both | Black jaguar non-feline / gate / both |
| --- | --- | --- |
| Original | 0.83 / 0.00 / 0.00 | 0.40 / 0.40 / 0.40 |
| Brighten | 0.83 / 0.00 / 0.00 | 0.20 / 0.40 / 0.40 |
| Darken | 0.83 / 0.00 / 0.00 | 0.60 / 0.40 / 0.40 |
| Equalise | 0.50 / 0.00 / 0.00 | 0.40 / 0.40 / 0.40 |
| Autocontrast | 0.83 / 0.00 / 0.00 | 0.40 / 0.40 / 0.40 |
| 60% centre crop | 0.50 / 0.17 / 0.00 | 0.60 / 0.40 / 0.20 |
| Greyscale | 0.50 / 0.00 / 0.00 | 0.20 / 0.60 / 0.40 |

- **Brightening does not recover detection.** Autocontrast and gamma correction
  leave black leopards at 5/6 non-feline.
- **Darkening normal leopards does not create the failure.** All five normal
  leopards still pass at γ 1.8. The problem is the uniform black coat and absent
  rosette texture, not luminance alone.
- **Contrast/framing helps only partially.** Equalisation and centre-cropping move
  some black leopards from hard rejection to abstention, but the gate still detects
  at most 1/6.
- **Colour cues matter more for jaguars.** Greyscale raises jaguar gate detection
  from 2/5 to 3/5 and lowers hard rejection from 2/5 to 1/5, but does not help black
  leopards.
- **Background/subject size contributes.** The 60% crop proves that framing can
  change the gate decision for one leopard, but without localisation this cannot be
  controlled.

Root cause, in order:

1. **No localisation.** Whole-image 224×224 classification; a dark animal occupying
   part of the frame is never cropped or attended to.
2. **Gate domain gap.** MobileNetV2-12 has no melanistic leopard/jaguar/black-panther
   class. Its feline classes depend on rosettes, stripes and colour; a black coat
   maps to black bear, dogs, mongoose, warthog, sea lion, chimpanzee.
3. **BioCLIP margin gap.** The eight non-feline prompts do not include black bears or
   generic dark animals, and melanistic cats sit at only 0.25–0.30 similarity with
   small margins. Five of six black leopards miss the 0.04 threshold.
4. **Merge rule has no dark-felid ambiguity state.** When both stages are weak, the
   result is `non_feline_detected`, even when BioCLIP’s top cat is a *Panthera*
   species and the image is visibly a big cat.

## 6. Detection failure versus species uncertainty

These are different outcomes and must not be conflated:

| Case | Detection | Species stage | Result |
| --- | --- | --- | --- |
| `melanistic_leopard_02` | BioCLIP passes (0.075), gate rejects | not reached | `unable_to_identify` (conflict) |
| `melanistic_jaguar_03` | BioCLIP passes (0.048), gate rejects | not reached | `unable_to_identify` (conflict) |
| `melanistic_jaguar_04` | **Both pass** (gate jaguar 99.99%) | top *P. pardus* 0.316 < 0.32 | `unable_to_identify` (species floor) |
| `melanistic_jaguar_01` | Both pass | *P. onca* 0.352 | `identified_wild_species` |

- **9/11 black cats fail at detection** (7 hard non-feline + 2 content conflicts).
- **1/11 passes detection but fails species evidence** (jaguar 04).
- **1/11 is fully identified** (jaguar 01).

All six black leopards have top-cat similarity 0.254–0.299, below the 0.32 wild
floor. A correct detector fix should therefore produce **feline detected, species
uncertain** (abstention with candidates), not a forced leopard/jaguar call. That is
also the only honest treatment of “black panther”: melanism is a coat variant of
*Panthera pardus* or *Panthera onca*, not a species.

## 7. Threshold sensitivity

No global threshold cleanly separates the cohorts.

| Change | Black leopard | Black jaguar | Negatives |
| --- | ---: | ---: | ---: |
| BioCLIP `>= 0.04` (current) | 1/6 | 3/5 | 1/6 |
| BioCLIP `>= 0.02` | 2/6 | 5/5 | 1/6 |
| BioCLIP `>= 0.01` | 3/6 | 5/5 | 1/6 |
| BioCLIP `>= 0.00` | 3/6 | 5/5 | 1/6 |
| Gate mass `>= 0.20` (current) | 0/6 | 2/5 | 0/6 |
| Gate mass `>= 0.03` | 3/6 | 2/5 | 0/6 |
| Gate mass `>= 0.001` | 5/6 | 4/5 | 0/6 |
| Gate mass `>= 0.0001` | 6/6 | 4/5 | 1/6 |

- Lowering the BioCLIP floor to `0.02` recovers all black jaguars but only two black
  leopards; the black bear already passes at `0.065`.
- Lowering the gate floor to `0.03` recovers half the leopards with no observed
  negative false positive, but still misses three.
- At `0.0001` the gate catches all leopards, but the black bear’s 0.000518 mass now
  passes too. Separation is not monotonic.
- The current negative false positive is absorbed by the conflict rule, not by the
  gate. Weakening both stages would turn more hard rejections into conflicts, not
  into verified detections.

**Do not lower the global thresholds.** The measured overlap is a model-coverage
problem, not a cut-point problem.

## 8. Recommended improvements (validation-gated)

Ordered by cost and risk. Only item 1 is deployed, as a status-only stopgap.

1. **Dark-coat abstention path — implemented as a stopgap.** When both detection
   stages reject, BioCLIP’s top candidate is *Panthera pardus* or *Panthera onca*,
   and its similarity is at or above `BIOCLIP_MIN_POSSIBLE_MELANISTIC_SIMILARITY`
   (`0.24`), the pipeline returns `unable_to_identify` with a “possible melanistic
   felid” note instead of `non_feline_detected`. No top candidate, species, XP or
   discovery is produced. This converts 4/6 black leopards and 1/2 hard black
   jaguars to abstention with no new negative abstentions on the six controls. It
   does not rescue images whose top candidate is another felid (`puma`,
   `felis-catus`) or whose score is below `0.24`; those still return
   `non_feline_detected`. Thirty-three images is not a validation set, so the real
   fix remains items 2–4.
2. **Add melanistic-aware BioCLIP text prompts.** Rebuild the embedding table with
   coat-aware prompts (`a photo of a melanistic leopard`, `a photo of a black jaguar`,
   `a photo of a dark-coated big cat`) and explicit dark negatives (`a photo of a
   black bear`, `a photo of a black dog`, `a photo of a shadow`). Cheapest model-side
   change; no new runtime dependency. Validate on dark felids and dark non-felids.
3. **Replace or recalibrate the ImageNet gate.** MobileNetV2-12 cannot represent a
   melanistic *Panthera*. Fine-tune or retrain a binary felid/non-felid gate with
   dark-coated felid positives and black bear/dog/vehicle/person negatives, or move
   to a dedicated animal detector. Keep it independent of BioCLIP.
4. **Add localisation / multi-crop inference.** Run the gate on a subject crop or
   several crops instead of only the full frame. The 60% crop result (1/6 black
   leopards recovered) shows framing matters, but a real detector or saliency step is
   needed to place the crop reliably.
5. **Add a melanistic *Panthera* species head only after detection works.** Leopard
   vs jaguar should remain evidence-based (*P. pardus* vs *P. onca*). Do not add a
   “black panther” taxon, and do not let a dark-coat detector award XP by itself.
6. **Instrument the gap.** Track dark-felid detection recall, negative false-positive
   rate, and detection-stage abstention separately from species accuracy. Current
   tests prove the pipeline contract, not dark-coat coverage.

Acceptance criteria for any future change: dark-felid detection recall improves on a
held-out set without increasing negative false positives; normal-coat recall and
existing thresholds are unchanged; species assertions still require the current
similarity/margin floors; XP and discovery remain server-authoritative.

## 9. Regression tests added

Five small, licence-documented Wikimedia fixtures were added to
`backend/tests/fixtures/` (see its README):

| Fixture | Test | Expected |
| --- | --- | --- |
| `african-leopard.jpg` | normally coloured leopard | `identified_wild_species`, *P. pardus* |
| `jaguar.jpg` | normally coloured jaguar | `identified_wild_species`, *P. onca* |
| `melanistic-jaguar.jpg` | dark jaguar | not non-feline, gate detects, *P. onca* |
| `american-black-bear.jpg` | dark non-felid | `non_feline_detected`, no XP |
| `melanistic-leopard.jpg` | dark leopard | `unable_to_identify`, no species/XP; gate-confirmation test is `xfail(strict=True)` |

The stopgap test is a real-model assertion on the fixture; the strict `xfail` now
covers only the remaining gate gap. Fixing the gate turns that test into an XPASS
failure that forces the marker to be removed. `test_species.py` also asserts
`black-panther` is not a catalog species while `panthera-pardus` and
`panthera-onca` are. Unit tests cover the stopgap rule, including non-*Panthera*
top candidates, the `0.24` floor, and a missing gate decision.

Run:

```powershell
backend\.venv\Scripts\python.exe -m pytest backend/tests/test_real_provider.py backend/tests/test_species.py -q
```

Observed: **24 passed, 1 xfailed**. The full backend suite is **157 passed, 1 xfailed**.

## 10. Reproduction and pinned artifacts

```powershell
backend\.venv\Scripts\python.exe backend\scripts\probe_felid_detection.py `
  --images <fetched-images> --index backend\experiments\felid-detection-audit-2026-12-03\probe_set.json `
  --output <results>.json --variants none,brighten,darken,equalize,autocontrast,crop60,gray
```

`probe_set.json` records each Commons page, 1,200 px thumbnail URL, author, licence and
cohort. The 33 source images are not committed; the five regression fixtures are.
`probe_results.json` contains every per-image measurement and top-8 gate prediction.

Pinned models on this machine:

| Artifact | SHA-256 |
| --- | --- |
| `bioclip_vit_b16_vision.onnx` | `CB411A644003CAE68E96989DF0212D8A50620B34CBD27DA70CD75BDDEADF685D` |
| `mobilenetv2-12.onnx` | `C0C3F76D93FA3FD6580652A45618618A220FCED18BABF65774ED169DE0432AD5` |
| `imagenet_classes.txt` | `1F386E0D1CB6E28B9C2DAC651C3DEA6801E98AD1B41A14CE6BB1A093D72069F5` |

## 11. Limitations

- 33 curated web photos, not a benchmark; 6 black leopards and 5 black jaguars is a
  small sample and the confidence intervals are wide.
- Cohorts were selected from Commons search/category results and may over-represent
  clear, centred subjects; no night-time, infrared, motion-blur, rain or heavy
  occlusion images.
- The gate produces no bounding box, so subject size/occlusion cannot be measured
  directly. The crop experiment is a proxy, not localisation.
- The transforms are simple global operations; they test gross brightness/contrast,
  colour and framing, not sensor noise or flash shadow.
- “Black panther” labels come from Commons descriptions; melanistic leopards and
  jaguars are grouped by the source description, not genetic verification.
- One BioCLIP/gate version was tested. The result is a reproducible failure, not an
  estimate of field prevalence.
- The gate `xfail` documents the remaining detection failure; the stopgap abstains but
  does not fix it. No production model, detection threshold, species threshold, XP or
  discovery rule was changed; only the both-reject outcome can now abstain as a
  possible melanistic felid.
