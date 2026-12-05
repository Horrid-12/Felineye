# Frozen dataset breed-v1-freeze-2026-12-06

Read-only snapshot of **222 training-eligible images**, created
2026-12-05T20:44:19Z.

| Breed | Images |
|---|---:|
| manx | 28 |
| norwegian-forest-cat | 44 |
| siamese | 78 |
| siberian | 34 |
| tonkinese | 38 |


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
- The snapshot is small (imbalance 2.79x) and
  cannot support an independent per-breed test set.
- The production breed classifier's scores are uncalibrated softmax values.

Verify integrity with:

```
backend\.venv\Scripts\python.exe backend\scripts\freeze_breed_dataset.py --verify --version breed-v1-freeze-2026-12-06
```
