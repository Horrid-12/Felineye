# Frozen dataset breed-v1-freeze-2026-11-14

Read-only snapshot of **70 training-eligible images**, created
2026-11-14T09:53:32Z.

| Breed | Images |
|---|---:|
| manx | 9 |
| norwegian-forest-cat | 16 |
| siamese | 4 |
| siberian | 24 |
| tonkinese | 17 |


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
- No `individual_id` field exists. Same-cat groups are inferred from SHA-256,
  pHash distance and title/author, and may miss different photos of one cat.
- The snapshot is small (imbalance 6.0x) and
  cannot support an independent per-breed test set.
- The production breed classifier's scores are uncalibrated softmax values.

Verify integrity with:

```
backend\.venv\Scripts\python.exe backend\scripts\freeze_breed_dataset.py --verify --version breed-v1-freeze-2026-11-14
```
