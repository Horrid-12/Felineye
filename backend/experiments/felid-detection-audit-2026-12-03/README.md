# Felid detection audit artifacts

Snapshot for `Documentation/Felid-Detection-Audit.md` (2026-12-03).

- `probe_set.json` — 33 images across six cohorts, with Commons page, 1,200 px
  thumbnail URL, author, licence and description. Source images are not committed.
- `probe_results.json` — full production-pipeline output for seven image variants
  (original, brighten, darken, equalise, autocontrast, 60% centre crop, greyscale),
  including BioCLIP evidence, gate top-8 classes and final status.
- `summary.json` — cohort rates, threshold sweep, and the seven hard false negatives.

This is diagnostic data only. It does not train, tune or replace the production
classifier. Models used:

| Artifact | SHA-256 |
| --- | --- |
| `bioclip_vit_b16_vision.onnx` | `CB411A644003CAE68E96989DF0212D8A50620B34CBD27DA70CD75BDDEADF685D` |
| `mobilenetv2-12.onnx` | `C0C3F76D93FA3FD6580652A45618618A220FCED18BABF65774ED169DE0432AD5` |
| `imagenet_classes.txt` | `1F386E0D1CB6E28B9C2DAC651C3DEA6801E98AD1B41A14CE6BB1A093D72069F5` |

The five licence-cleared regression images live in `backend/tests/fixtures/` and are
tracked separately.
