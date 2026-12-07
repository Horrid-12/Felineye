# Breed Calibration Investigation

Thresholds selected on validation only; the test lockbox is evaluated once.

| Model | Val top-1 | Test top-1 | Val precision | Test precision | ECE val | ECE test | Conf KS |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| fine_tuned_bioclip | 71.9% | 51.4% | 89.2% | 57.1% | 0.127 | 0.159 | 0.095 |
| frozen_bioclip_head | 61.4% | 51.4% | 92.9% | 61.5% | 0.295 | 0.194 | 0.130 |
| shipped_classifier | 33.3% | 45.7% | 37.2% | 46.7% | 0.221 | 0.228 | 0.232 |

Source JS divergence (val vs test): 0.187

## Per-breed test top-1

| Model | manx | norwegian-forest-cat | siamese | siberian | tonkinese |
| --- | ---: | ---: | ---: | ---: | ---: |
| fine_tuned_bioclip | 0/2 | 4/11 | 7/12 | 6/7 | 1/3 |
| frozen_bioclip_head | 0/2 | 3/11 | 10/12 | 4/7 | 1/3 |
| shipped_classifier | 1/2 | 3/11 | 11/12 | 1/7 | 0/3 |

No production threshold or model weight was read or changed. Thin per-breed cells are not measurements.
