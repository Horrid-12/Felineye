# Wild Felidae staging

Pilot collection written by `backend/scripts/collect_wild_felids.py` on
2026-12-16: 19 rows (Pallas's cat / manul 8, snow leopard 11) from
research-grade iNaturalist observations and GBIF human-observation media.

- `manifest.jsonl` is tracked; `images/` is gitignored.
- Every row is `review_status=pending`, `training_eligible=false`,
  `partition=staging`, `dataset=wild-felid`.
- Licences are CC0 / CC BY / CC BY-SA only, with a named author and a landing
  page. Coordinates are never stored.
- This is evidence for a future species dataset. It is not a breed split and
  nothing here may be promoted without human review.
