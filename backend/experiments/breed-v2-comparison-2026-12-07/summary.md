# Breed Model Comparison — Dataset v2

Generated: 2026-12-07T14:08:46Z · Test lockbox: evaluated unchanged after validation-only calibration.

| Model | Test top-1 | Test top-3 | Calibrated coverage | Calibrated precision | Calibrated macro-F1 |
| --- | ---: | ---: | ---: | ---: | ---: |
| Frozen BioCLIP head | 51.4% | 94.3% | 37.1% | 61.5% (8/13) | 0.273 |
| Shipped breed classifier | 45.7% | 68.6% | 82.9% | 44.8% (13/29) | 0.255 |
| Shipped breed classifier (production thresholds) | 45.7% | 68.6% | 20.0% | 85.7% (6/7) | 0.151 |
| Fine-tuned BioCLIP (partial) | 51.4% | 97.1% | 60.0% | 57.1% (12/21) | 0.344 |

## Limitations

- Test labels are single-reviewer visual reviews of public/breeder photos, not pedigrees.
- Thresholds are chosen on small validation sets; per-breed pairs with thin support are flagged.
- Asserted precision is not a calibrated probability; scores remain model-specific.
- No production threshold or weight is changed by this comparison.
