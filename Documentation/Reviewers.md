# Reviewer Roster

**Date:** 2026-11-11 (updated 2026-12-01) · **Status:** Handles registered; sessions require a configured secret. **One reviewer decides by default** (`REVIEW_APPROVALS_REQUIRED=1`); set `2` for dual verification.

| Handle         | Role                                    | Rationale                                                                                    |
| -------------- | --------------------------------------- | -------------------------------------------------------------------------------------------- |
| `reviewer-a` | **Primary reviewer (operator)**   | Owner/approver of the pilot candidates; sign in via Dataset Review → handle                  |
| `reviewer-b` | **Second reviewer (optional)**    | Required only when `REVIEW_APPROVALS_REQUIRED=2`; also the independent voice for contested rows |
| `reviewer-c` | **Reserve**                       | Available for contested tie-input (never auto-resolves)                                      |

## Configuration (backend env, never committed)

```powershell
$env:REVIEWER_NAMES="reviewer-a,reviewer-b,reviewer-c"
$env:REVIEWER_SESSION_SECRET="<generated 32-byte hex secret, rotated per season>"
$env:DATASET_ROOT="D:\Software\Felineye\backend\datasets\breed-v1"
$env:REVIEW_APPROVALS_REQUIRED="1"   # 1 = single reviewer decides; 2 = dual sign-off
```

- Without a secret, `/api/dataset-review/login` returns **503** and the workspace cannot start — no anonymous reviews.
- Sessions are HMAC tokens per handle; chat/CLI `--reviewer` values are compared case-insensitively and duplicates are refused.
- Decisions land in `backend/datasets/breed-v1/reviews.jsonl` with reviewer, decision, reason, UTC timestamp.

## Rules

- With the default `REVIEW_APPROVALS_REQUIRED=1`, one reviewer's decision is final. Set `2` to require two **different handles** on different sessions.
- No reviewer may edit another reviewer's row (append-only; reconciliation = new contested input, never silent overwrite).
- Reject/ambiguous decisions always carry a reason; categories stay `candidates` until verified.

## Second-review queue

Contested rows and optional dual sign-off do not require changing the global quorum. Generate a focused gallery and hand it to the second handle:

```powershell
# Only rows with conflicting decisions (reviewer-b decides independently)
backend\.venv\Scripts\python.exe backend\scripts\review_breed_candidates.py gallery --status contested

# Rows that already have one review but no verdict (requires REVIEW_APPROVALS_REQUIRED=2)
backend\.venv\Scripts\python.exe backend\scripts\review_breed_candidates.py report
```

Record the second decision with `decide --reviewer reviewer-b`. A conflicting decision leaves the row `contested`; it never silently overwrites the first review. Keep the default quorum of 1 unless a batch is explicitly enrolled in dual verification, because raising it retroactively turns every one-review row back into `pending`.
