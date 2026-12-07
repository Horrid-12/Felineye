# Frozen dataset breed-v2-test-freeze-2026-12-07

Read-only snapshot of **35 training-eligible images** (partition:
test), created
2026-12-07T13:55:58Z.

| Breed | Images |
|---|---:|
| manx | 2 |
| norwegian-forest-cat | 11 |
| siamese | 12 |
| siberian | 7 |
| tonkinese | 3 |


## What is frozen

- `manifest.jsonl` — the eligible rows exactly as they were at freeze time.
- `reviews.jsonl` / `asset_types.jsonl` — every decision touching those rows.
- `provenance.json` — source page, author, licence and attribution per image.
- `identification_evidence.json` — review decisions, asset classifications and
  quality flags behind each label.
- `images/` — byte-identical copies; `checksums.sha256` is the integrity contract.

## Limitations

- Five breeds only; no other CFA breed is represented.
- Each row has one human approval. There is no inter-reviewer agreement and no
  pedigree evidence; Commons category membership is a weak label.
- `individual_id` coverage is partial: only evidence-backed same-cat series
  carry IDs (see `specimen_assignments.jsonl`). Other same-cat groups are
  inferred from SHA-256, pHash distance and title/author, and may miss
  different photos of one cat.
- The snapshot is small (imbalance 6.0x) and
  cannot support an independent per-breed test set.
- The production breed classifier's scores are uncalibrated softmax values.

Verify integrity with:

```
backend\.venv\Scripts\python.exe backend\scripts\freeze_breed_dataset.py --verify --version breed-v2-test-freeze-2026-12-07
```
