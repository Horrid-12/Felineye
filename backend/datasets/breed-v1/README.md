# breed-v1 (candidate pool)

Provenance + licensing + labels for the reproducible domestic-cat breed
dataset. Images are gitignored; `manifest.jsonl` + `splits.json` are tracked.

**Current:** 220 reviewed candidates (127 approved, 70 training-eligible across
five breeds), 220/220 `split=candidates`. Category membership is a weak retrieval
hint, never a label. Nothing here is in a training split.

Rows now record `width`/`height`/`bytes`/`format` from the stored thumbnail and
source-stated `individual_id`/`cattery_id` (null when the source does not state
one); training groups union those IDs. Repair stale metadata with
`collect_breed_dataset.py --repair-metadata`.

**Re-run:** `backend\.venv\Scripts\python.exe backend\scripts\collect_breed_dataset.py --offline-report`
