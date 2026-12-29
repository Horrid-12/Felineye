# Taskflow — Roadmap

> AI-powered feline identification and wildlife discovery platform.
>
> **Status:** Alpha v0.1.0. Real BioCLIP + ImageNet identification is integrated with conservative abstention, and discovery rewards are server-authoritative and idempotent. Domestic cats also receive an optional closest visual breed match from a separate ViT classifier; it never changes the species result or XP, and its thresholds were set from real-photo validation. Weights are gitignored and reproduced with `backend/scripts/setup_identification_models.py`.
>
> **Last verified:** 2026-12-28 - 232 backend tests passed (1 expected xfail) and 65 frontend tests passed, frontend build passing. Cobalt & Pomegranate Anatolian Natural-History Journal visual identity migration implemented across all routes and shared components (`Inter` unified typography across display/sans/mono with reduced compact sizing, hidden scrollbars, wider `max-w-[1680px]` layout cards, CSS-variable-backed `felid-*` light `#F2E7D5`/`#FBF7F0`/`#302A30`/`#344E8C`/`#B74750`/`#C49A52` & dark `#241B29`/`#352A3B`/`#403447`/`#C58C91`/`#526DA8`/`#C49A52` tokens with WCAG AA text and graphical `*-line` contrast calibration and zero green/teal accents, Light/Dark theme toggle persisted via `felineye_theme_preference_v1` with pre-paint FOUC guard, footer and Methodology route removed, structured field-note Observations, and Cobalt & Pomegranate Dataset Review split inspector). Round-2 collection-gap report, per-run collector semantics and dedupe guards verified, alongside domestic cat gate cooperation, Felis catus promotion, IdentifyPage integration tests, breed test-time augmentation, sanitized 500 responses, per-key observation cache TTL, coordinate safety regression tests. Training-readiness freeze/audit/baseline/experimental pilot completed (`Documentation/Breed-Training-Readiness-Audit.md`, `Breed-Split-Feasibility.md`, `Breed-Baseline-Evaluation.md`, `Breed-Experiment-Results.md`). See `Documentation/Breed-Validation.md` for the real-photo coverage report and `Documentation/Breed-Dataset-Review.md` for the round-2 gap report.

## How to Use This File

- Work on phases in order unless a task is explicitly marked parallelizable.
- Mark a checkbox `[x]` only after the task is implemented and verified.
- If a task is blocked, record the reason next to it and continue with independent work.
- Keep mock data and simulated AI predictions clearly labelled as development-only.
- Never claim a test, integration, model capability, or deployment succeeded unless it was actually verified.
- After every behaviour, command, architecture, or roadmap-relevant change, update this file (see `AGENTS.md`).

## Roadmap at a Glance

| Horizon         | Focus                                                           | State       |
| :-------------- | :-------------------------------------------------------------- | :---------- |
| **Now**   | Calibration benchmark, breed-match hardening + real-photo validation, security hardening | In progress |
| **Next**  | CI, automated quality gates, accessibility, data-quality tests  | Planned     |
| **Later** | Release readiness, deployment, deep-linkable URLs               | Planned     |

## Phase 0 — Reconnaissance and Planning

- [X] Inspect the repository, dependencies, and current Git state.
- [X] Confirm the FastAPI + React/Vite architecture and package boundaries.
- [X] Document the provider-independent classifier strategy and mock fallback.
- [X] Document data sources, attribution, and conservation constraints.
- [X] Record architecture decisions and constraints in `Documentation/Decisions.md`.
- [X] Establish this roadmap with phases, checkboxes, and exit criteria.

**Exit criteria:** Architecture, risks, data sources, and implementation sequence are documented. No unverified model capability is presented as fact.

## Phase 1 — Foundation and Design System

- [X] Set up React 18, TypeScript, Vite 5, and Tailwind CSS 3.
- [X] Set up the Python/FastAPI backend skeleton and requirements.
- [X] Add `.env.example` and ignore local secrets and model weights.
- [X] Add root launchers: `start.py`, `start.ps1`, `start.bat`.
- [X] Add `GET /api/health` with provider and catalog status.
- [X] Define the Cobalt & Pomegranate Anatolian Natural-History Journal `felid-*` semantic design tokens (light `#F2E7D5`/`#FBF7F0` & dark `#241B29`/`#352A3B`/`#403447` with Royal Cobalt, Pomegranate, Burnished Gold, and Dusty Rose accents, zero green/teal), unified `Inter` typography, and Light/Dark theme toggle (`felineye_theme_preference_v1`).
- [X] Build reusable cards, badges, modal, loading, empty, and error patterns.
- [X] Add basic focus styles, aria labels, and semantic layout landmarks.
- [X] Implement responsive navbar and mobile menu (footer removed per layout simplification).
- [X] Remove navbar duplication: entries that mirrored another control were dropped — `Paw Scanner` and the `SCAN` shortcut (both duplicated the home hero "Scan a Cat Photo" CTA), `Expedition Log` (duplicated the rank capsule, which already opens the collection page), and `Cat Haven` (duplicated the `FELINEYE` brand button, which returns home).
- [X] Implement state-driven page switching (`ActivePage` in `App.tsx`).
- [X] Scaffold Home, Identify, Atlas, Detail, Collection, Observations, and Dataset Review pages (Methodology route removed).

**Exit criteria:** Frontend and backend start locally; pages render; design tokens and shared patterns are reusable.

## Phase 2 — Home Dashboard

- [X] Build the hero section and primary identification call to action.
- [X] Compact the hero (tighter padding, smaller display type, shorter metrics strip) so the fold shows the featured feline sooner.
- [X] Drop the "Scientific Rigor & Feline Protection" card strip from the home page; that material lives in the methodology and identification documentation.
- [X] Add the featured feline of the day.
- [X] Add discovery progress, rank, and XP summaries.
- [X] Add entry points to the Species Atlas and Collection.
- [ ] Add a home-page entry point to the Observation Explorer.
- [ ] Add a "recently discovered" section.
- [X] Use licensed imagery with attribution (Wikimedia Commons lead image per species, author + license recorded).
- [X] Make the displayed species count derive from the catalog instead of hardcoded copy.
- [ ] Add an explicit error/retry state when the featured-species request fails.
- [ ] Add automated responsive/visual regression coverage.

**Exit criteria:** The home page is polished, responsive, and its scientific claims match the actual catalog.

## Phase 3 — Identification Experience and API Contract

### Frontend

- [X] Implement drag-and-drop upload, file picker, and mobile camera capture.
- [X] Preview and remove the selected image.
- [X] Validate file type and size before upload.
- [X] Display upload, scanning, success, uncertain, non-feline, model-unavailable, and processing-error states.
- [X] Display ranked candidate cards with explicit score semantics and model rationales (no `CONFIRMED` label).
- [X] Add retry and upload-another-image actions.
- [X] Show a persistent warning when `is_mock` is true.
- [X] Show an explicit "model unavailable" panel instead of a fake prediction, with the setup hint from the server.
- [X] Surface the independent feline gate result and the uncalibrated-score disclosure.
- [X] Show a separate closest-breed-match panel for accepted domestic cats, with the visual similarity score, closest curated classes (even when not asserted), and an explicit "not pedigree verification" caveat. Breeds never receive XP.
- [X] Award XP only from the server's `is_discovery_eligible` / `xp_reward` fields, with new-species, new-photo, and repeat-image notices.
- [ ] Make the dropzone fully keyboard-operable and add a complete accessibility pass.
- [X] Add a frontend test for the full identify flow (success, uncertain, non-feline, model-unavailable, API error, reward notices). `IdentifyPage.test.tsx` covers all of these; the breed panel, candidate card, collection store, dataset review, and theme/view tests cover their respective contracts.

### Backend

- [X] Implement `POST /api/identify`.
- [X] Define typed request/response schemas and explicit identification states.
- [X] Validate actual image content, MIME type, dimensions, and size with Pillow.
- [X] Process uploads in memory; do not persist temporary image files.
- [X] Normalize EXIF orientation and convert to RGB before inference.
- [X] Add a provider interface (`BaseClassifier`) and pipeline.
- [X] Implement the development simulation provider and propagate `is_mock`.
- [X] Replace the hash/thumbnail heuristic and the silent mock fallback: `auto` never falls back to the mock, and an explicit `dev_mock` is required for simulation.
- [X] Return the eight substantive outcomes: wild species, domestic cat, domestic breed, non-feline, unable to identify, model unavailable, processing error, and development simulation.
- [X] Integrate BioCLIP ViT-B/16 as the zero-shot species ranker and MobileNetV2-12 ImageNet as an independent feline/non-feline gate.
- [X] Add a deterministic quality gate (Laplacian sharpness, brightness, contrast) that can abstain but never fabricates a species.
- [X] Report candidate scores honestly: `score_semantics` is a cosine similarity, `is_calibrated: false`, and `entropy: null` because no categorical distribution is produced.
- [X] Enforce category-aware identification: hybrids are never returned, and breed-labelled species candidates are downgraded to the domestic cat species. A breed estimate is produced only by the separate breed stage.
- [X] Add a dedicated domestic-cat breed estimator (`dima806/cat_breed_image_detection`, ViT-B/16, Apache-2.0) that runs only after `identified_domestic_cat`, reports `breed`/`breed_candidates`/`breed_note`, and never changes the species status or XP.
- [X] Map all 48 breed-model classes onto the curated catalogue; keep generic coat/type classes and non-catalogue breeds as explicit abstention classes instead of nearest-neighbour fallbacks.
- [X] Add conservative breed thresholds (`BREED_MIN_CONFIDENCE=0.80`, `BREED_MIN_MARGIN=0.10`) and abstain on weak confidence, close margins, generic classes, or unmapped breeds.
- [X] Add a reproducible real-photo coverage harness (`backend/scripts/validate_breed_coverage.py`), audit the sample, and set the confidence floor from the measured precision/fire-rate trade-off. Report: `Documentation/Breed-Validation.md`.
- [X] Add breed-stage test-time augmentation (full image + centre crops + flipped copy, logits averaged): top-1 53.5%, top-3 75.6%, and Ragdoll lifts from ~78% to ~85% single-shot, so the 0.80 floor asserts 32/86 at 87.5% precision (18/18 at 0.90).
- [X] Benchmark alternative breed classifiers (`ferdifdi/cat-breed-60-classes`, `ISxOdin/vit-base-oxford-iiit-pets`, `Bubunur/animals-classifier`) vs baseline: configs/labels/licenses verified via HF API, baseline reproduced (53.5% acc, macro F1 0.497, 100% prec @ 21.6% coverage, 806 ms/img), candidate inference blocked on export venv — report `Documentation/Breed-Model-Benchmark.md`, harness `backend/scripts/benchmark_breed_models.py`. Production model unchanged.
- [X] Evaluate `ferdifdi/cat-breed-60-classes` on identical 86 images (pinned revision `86c9620`, ONNX opset 17, max-abs-diff 4.77e-06): TTA accuracy 51.2% vs 53.5%, 0.90 benchmark-gate coverage 10.5% vs 20.9% at 100% precision, Persian recall 0.6→0.4 — **fails pass rule, baseline retained**. Scripts `backend/scripts/export_ferdifdi.py`, `backend/scripts/evaluate_ferdifdi.py`; results `backend/tests/fixtures/breed-validation/benchmark_ferdifdi.json`. Production inference/thresholds/XP/UI unchanged.
- [X] Dataset audit + collection plan: 86 usable unique weak-label images (1–5/breed, 2 duplicates, 7 audited out; Norwegian Forest catalogue-only), weak breeds separated (American Shorthair/Balinese genuine, Siamese/Manx sample-contaminated, Maine Coon confidence-only). Plan targets 230 net/breed (4,974 new), splits/manifest design, licensing/verification rules. Docs `Documentation/Breed-Dataset-Audit.md`, `Documentation/Breed-Dataset-Collection-Plan.md`, audit script `backend/scripts/audit_breed_dataset.py`. **No training, no production/threshold/XP/UI change.**
- [X] Collection pipeline (Phase 3A): Commons API + subcat recursion + search fallback, throttled downloader with retries, licence allow-list (PD/CC0/CC BY/CC BY-SA, reject NC/ND/missing), SHA-256 + dHash-64 dedupe, integrity ≥400px gate, `breed-v1/manifest.jsonl` (125 rows, all `candidates/unverified`), legacy-86 SHA overlap blocked, `progress.json`. Pilot: 25/breed × Norwegian Forest/Siamese/Manx/Siberian/Tonkinese = **125 candidates, 34.7 MB, 0 NC/ND, 0 in train**. Scripts `backend/scripts/collect_breed_dataset.py`, lib `backend/app/services/breed_dataset.py`, tests `backend/tests/test_breed_collection.py` (8), docs `Documentation/Breed-Dataset-Collection.md`, `Documentation/Breed-Dataset-Pilot-Report.md`. **No training, production/threshold/XP/UI unchanged.**
- [X] Two-reviewer verification (Phase 3B; dual mode is now opt-in via `REVIEW_APPROVALS_REQUIRED=2`): HTML gallery (breed/source/author/licence/resolution/special checks), CLI `decide/sync/report`, append-only `reviews.jsonl`, statuses verified/rejected/ambiguous/contested/pending (contested never auto-resolves), reason-required rejects, no relabel, splits untouched. Initial report: **125 pending, 0 verified**. Lib `backend/app/services/breed_review.py`, tests `backend/tests/test_breed_review.py` (7 at the time; 9 now), doc `Documentation/Breed-Dataset-Review.md`. Full suite **93 passed at the time**. **No training, production unchanged.**
- [X] Native Dataset Review workspace: authenticated API (`/api/dataset-review/*`, HMAC reviewer sessions, optimistic concurrency 409, authenticated image serving, no fs paths) + Dataset Studio page (dashboard stats/filters, one-image workspace 0.5–4× zoom, A/R/U + ←/→, reason guard) + Navbar/App route `dataset-review`; CLI gallery fallback retained. Backend **106 passed**, frontend **40 passed**, build OK.
- [X] Asset-type verification: `asset_type` vocabulary (9 values, default `unknown`), training eligibility (`animal_photograph`/`historical_photograph` + verified assets only; one reviewer by default, dual when configured), reviewer manual classification, `non_photographic_asset` exclusion with metadata retained for a historical archive, collector title heuristic, workspace selector + eligibility display. Pilot audit: 114 unknown, 11 classified non-photographic (7 book, 2 diagram, 1 coin, 1 painting), 0 deletions. Decide now advances to the next unreviewed image; dashboard stats refresh live. Backend **112 passed**, frontend **41 passed**.
- [X] Review-progress visibility: single decisions no longer look like a dead dashboard. `review_report`/`/stats` expose `reviewed`, `unreviewed`, `awaiting_second`, `mine` per breed and in total; `/candidates` exposes `review_count`/`reviewers`/`my_decision` plus `review_state` filters; workspace hides already-decided rows (toggle to include), advances down the shrinking queue, and sends the true `expected_reviews`; dashboard has progress cards, per-breed two-tone progress bars and a candidate table. Backend **113 passed**, frontend **43 passed**, build OK.
- [X] Dataset Review pagination fix: the workspace now loads every candidate page instead of only the first 100, so pending rows appended after decided rows remain visible. Frontend **61 passed**.
- [X] Single-reviewer mode: `REVIEW_APPROVALS_REQUIRED` (default `1`) makes one reviewer's decision final (`approved`→verified, `rejected`→rejected, `ambiguous`→ambiguous); conflicting second decisions still become contested. Set `2` for the previous dual-sign-off rule; `sync` re-derives statuses from the existing `reviews.jsonl`. Asset-type eligibility is unchanged. Backend **116 passed**, frontend **43 passed**, build OK.
- [X] Fix 500 on review submission with `asset_type` (missing `json` import in the route; the manual manifest rewrite was redundant with `sync_manifest` and is removed). A review row was already appended before the crash, so the failed decision was recovered by re-syncing. Regression test added; global 500 text no longer says "wildlife request". Backend **117 passed**.
- [X] Pilot review complete: 125/125 decided (71 verified, 49 rejected, 5 ambiguous, 0 contested). Audited bulk asset classification (`asset_types.jsonl` + `classify_assets.py`, dry-run/`--apply`) marked the 70 verified `unknown` photos as `animal_photograph` → **70 training-eligible** (manx 9, Norwegian Forest 16, siamese 4, siberian 24, tonkinese 17). 23 non-photographic assets + 1 verified painting retained but excluded. Backend **120 passed**, frontend **43 passed**, build OK.
- [X] Round-2 collection prep: `services/collection_gap.py` + `--gaps` / authenticated `GET /api/dataset-review/gaps` report eligible photos vs a 30/breed target with priority order (Siamese, Manx → Norwegian Forest, Tonkinese → Siberian), remaining counts and pilot-yield estimates (70 eligible, 80 remaining, ~271 candidates). `--per-breed` now means **new candidates this run**; re-collection is blocked by SHA-256, frozen legacy hashes, existing titles and dHash ≤5 near-duplicates. Dashboard adds priority chips and eligible/target bars. Nothing promoted or trained; production classifier/XP untouched. Backend **127 passed**, frontend **44 passed**, build OK.
- [X] Round-2 collection batch 1: **+50 new candidates** (25 Siamese, 25 Manx), manifest now 175 rows. All remain `candidates`/`unverified` and awaiting review; dedupe skipped 2 near-dupes + 1 legacy overlap, rejected 1 licence. Siamese/Manx moved from 25→50 collected each (eligible counts unchanged until review).
- [X] Round-2 batch-1 quality fix: batch 1 was unusable (23/25 Siamese were B&W/sepia scans, 13/25 Manx were TT motorcycles, Cymric/Owyhee Bob mislabels or portraits). Added a white-balanced colour gate (`colour_profile`/`monochrome_reason`; greyscale floor 0.02, toned-monochrome rule) and a relevance gate (search rows must name the breed; vehicle/race/sport/memorial and foreign-breed titles rejected; foreign subcategories not recursed) to the collector, plus `retrieval`/`quality`/`quality_flags` provenance on new rows. `--audit-quality` flags existing rows without deleting or reviewing; `--reject-flagged` records a `quality-gate` rejection for pending flagged rows. Batch 1: 36 rejected, 14 kept pending, all 175 files and rows preserved. Backend **136 passed**, frontend **61 passed**, build OK.
- [X] Round-2 batch-2 replacement collection: Siamese **+40 colour candidates** (224 listings; 4 monochrome, 3 licence, 2 near-dupe, 4 legacy overlap skipped); Manx **+5** (only 33 Commons listings exist; 27 already collected, 1 licence + 1 legacy overlap skipped). Category traversal now recurses 2 subcategory levels and search paginates 2 pages; artwork/culture categories are skipped, and search hits still require breed + cat context. Manifest **220 rows / 220 files** (71 verified, 85 rejected, 59 pending, 5 ambiguous); all 45 new rows flag-free after `--audit-quality`. **Blocker:** Manx has exhausted Wikimedia Commons — 30 eligible/breed is unreachable for Manx without a second image source.
- [X] Confusable breed groups (4 groups, `BREED_CONFUSABLE_MARGIN=0.20`, production thresholds unchanged): API `breed_group_name/candidates`, uncertain UI card `BREED GROUP — UNCERTAIN` never the confirmed presentation, synthetic colourpoint regressions (Tonkinese 0.56 withheld; Siamese 0.84 vs Tonkinese 0.72 now withheld) + 4 pairs + clear-winner. Doc `Documentation/Confusable-Breeds.md`. Backend **101 passed**, frontend **37 passed**, build OK.
- [X] Dataset freeze v1: `freeze_breed_dataset.py` snapshots exactly the 70 `training_eligible` rows (Siberian 24, Tonkinese 17, NFO 16, Manx 9, Siamese 4) with byte-identical images, SHA-256 contract, provenance, review/asset trails and identification evidence. `--verify` recomputes all hashes; 150 rows stayed excluded (57 verified-but-`unknown` assets included). Snapshot `backend/datasets/frozen/breed-v1-freeze-2026-11-14/`. **No record deleted, relabelled or promoted.**
- [X] Dataset audit: 0 exact duplicates, 3 near-duplicate groups → **67 atomic groups**; all images decode, 0 below 400 px short side; effective max 960 px (44/70 manifest dimensions were stale; repaired 2026-12-03); 9 licences, no NC/ND, `license_url` empty for all; single reviewer; 6.0× imbalance. Report `Documentation/Breed-Training-Readiness-Audit.md`.
- [X] Split feasibility: **no independent test set** is honest — Siamese has 4 groups and needs 5 test + 3 validation + 1 train; Manx only just clears the floor. Recommend repeated grouped stratified CV + leave-one-group-out, with author/cattery-level holdouts once new data exists. Report `Documentation/Breed-Split-Feasibility.md`.
- [X] Existing-model baseline on the frozen 70: top-1 **14.3%**, top-3 45.7%, asserted 9/70 at **0.0%** asserted accuracy, macro F1 0.000, abstention 87.1% (52 low-confidence, 9 unmapped). Five study breeds score 3/10 in the existing validation set, so this is the model's known weak-class pool, not a regression. No tuning. Report `Documentation/Breed-Baseline-Evaluation.md`, JSON `baseline.json`.
- [X] Experimental pilot (not production): frozen BioCLIP ViT-B/16 embeddings + class-balanced logistic head, fixed seed 20261114, label-preserving flip/centre-crop augmentation, 5-fold grouped CV + LOGO. Results **72.9% / 68.6%** top-1 (macro F1 0.623 / 0.583), dropping to **57.1% / 62.9%** when grouped by author/cattery. No independent test set, no checkpoint in `backend/models/`, no inference/XP/discovery change. Report `Documentation/Breed-Experiment-Results.md`, artifacts `backend/experiments/`.
- [X] Audit/evaluation tests: 9 tests for hashing/grouping/author sensitivity, split rules, metrics with abstention/other buckets, freeze verification/tamper detection, grey-scale probe and grouped folds. No test writes to the real dataset.
- [X] Dark-coat detection audit: traced `NO FELINE DETECTED` to the whole-image BioCLIP margin (`0.04`) plus ImageNet gate mass (`0.20`); there is no object detector. 33-image probe: black leopards **0/6** cleared both detection stages, black jaguars **2/5**, normally coloured leopards/jaguars **10/10**; 7 hard false negatives mapped black coats to black bear/dog/mongoose/warthog/sea lion. No threshold, model, XP or discovery change. Added a status-only stopgap: when both detectors reject and the top BioCLIP candidate is *P. pardus*/*P. onca* at or above `0.24`, return `unable_to_identify` (“possible melanistic felid”) instead of `non_feline_detected`; no species or XP. Report `Documentation/Felid-Detection-Audit.md`, artifacts `backend/experiments/felid-detection-audit-2026-12-03/`, five fixtures/tests (melanistic leopard gate confirmation is `xfail(strict=True)`).
- [X] Breed collection tooling: stored-file metadata repair (all 220 pre-existing rows now match decoded width/height/bytes/format), explicit `individual_id`/`cattery_id` annotation with group unioning, and a `gallery --status contested` second-review queue. Two source-stated Tonkinese cattery IDs recorded; no individual IDs invented.
- [X] Round-3 candidate top-up: 83 new Commons candidates (Siamese 30, Manx 0, NFO 30, Tonkinese 13, Siberian 10); all 303 rows then had final review statuses, with 206 verified and 71 eligible rows. Automated `quality-gate` conflicts are superseded by the solo human review and are not treated as a second reviewer. Measured source limits: Manx category tree exposes only 33 listings (31 already collected) and Siamese cannot supply +26 at the 4.4% pilot yield. No training or production change.
- [X] Tonkinese confidence follow-up: collected 10 additional Commons candidates; one monochrome candidate was rejected by the collector. All 10 were human-reviewed on 2026-12-05 and approved. The 21 verified Tonkinese rows still at `asset_type=unknown` were then visually classified as `animal_photograph` (agent inspection of each stored image, recorded as reviewer `opencode` in `asset_types.jsonl`; the solo reviewer can override — latest log entry wins), taking Tonkinese to 38 training-eligible images and the dataset total to 94 eligible. Caveat: this is an image count, not group-distinct specimens — several are crops of one photo or same-cat/author series (e.g. the Edelweiss series) with no `individual_id` recorded, so author-grouped splitting still applies. The manifest has 313 rows, all human-reviewed. No training or production change.
- [X] Breeder-consented intake workflow: authenticated contributor records with explicit machine-learning consent and revocation, unique animal/cattery records, original-hash provenance, consent-gated multipart uploads into Dataset Studio, and a Manx/Siamese/Tonkinese collection dashboard showing eligible images, unique animals/catteries, consent completion and remaining targets. No production, XP, discovery or training change. Report `Documentation/Breeder-Collection-Workflow.md`.
- [X] Review workspace queue fix: rows rejected only by the automated `quality-gate` (status `rejected`, human `review_count=0`) now render in the default workspace queue with an "automated rejection — no human review yet" chip, and the submit route's optimistic `expected_reviews` check counts human reviews only, so the solo reviewer can confirm or supersede them instead of hitting a spurious 409. Human-decided rows stay out of the default queue. All 20 affected Siamese rows were human-reviewed on 2026-12-05 (11 approved, 6 rejected, 3 ambiguous; 2 became training-eligible). Dataset state: 313 rows — 227 verified, 77 rejected, 9 ambiguous, 0 pending/unreviewed; 94 training-eligible after the Tonkinese asset classification above.
- [X] Asset classification for remaining breeds: visually inspected all 128 verified+`asset_type=unknown` rows (Siamese 72, NFO 27, Manx 19, Siberian 10) via labeled contact sheets and classified per-image through a new explicit-ID path in `classify_assets` (8 `historical_photograph` — B&W Gabinio/Paolo Monti/Watterson/Anne Adams plus the vintage Amy Carter portrait — and 120 `animal_photograph`; reviewer `opencode`, scope `explicit`). No verified+`unknown` rows remain, so eligible images are now Siamese 78, NFO 44, Tonkinese 38, Siberian 34, Manx 28 = 222 total. These are image counts, not distinct specimens: many rows are same-cat/same-author series with no `individual_id`, so author-grouped splitting and ID recording remain required before any training freeze.
- [X] Specimen identity audit + evidence-backed assignments: assigned `individual_id` only where ≥2 rows share a named cat, same-photo pair, or same-session series (18 individuals, 57/222 eligible images identified; catteries `edenvane`/`van-zuylenhove` from source-stated titles), via append-only `specimen_assignments.jsonl` + `backend/scripts/assign_specimen_ids.py` (dry-run default, idempotent). 165 eligible images remain explicitly unknown (incl. the 28-image Elma NFO household, Gabinio series, named singletons) — reported, never guessed. Dataset Studio gaps + breeder panels now show specimens/identified/unknown/max-per-specimen. Split safety: `build_image_groups` unions `individual_id`, `grouped_folds` is group-atomic (175 groups, feasible all breeds), and author-held-out feasibility passes per breed (Siberian/Tonkinese thin at 11 author groups vs 9 required). Report `Documentation/Specimen-Identity.md`. No freeze, training, review or production change.
- [X] Dataset Readiness Audit + proposed Dataset v1 freeze manifest (`backend/scripts/audit_dataset_readiness.py`, regenerable): evidence tiers per eligible label (breeder-attested 0, cattery-documented 14, named-specimen 51, institutional 7, category-only 150 — weakest in NFO 41/44 and Manx 19/28), provenance 100% license/author/source URL, sync/files clean, author-held-out feasible all breeds (thin Siberian/Tonkinese), proposed group-atomic splits (train 175 / val 20 / test 27). Verdict `READY_FOR_APPROVAL_WITH_WARNINGS`, blockers none; proposal is `PROPOSED_NOT_FROZEN` at `backend/datasets/breed-v1/proposed-v1-freeze-manifest.json` — no snapshot created, no training. Report `Documentation/Dataset-Readiness-Audit.md`. **Freeze approved and created 2026-12-06** as `breed-v1-freeze-2026-12-06` (222 records, checksums verify OK, destination-reuse refused, frozen rows byte-identical to source eligible rows; images gitignored, records tracked). Snapshot inspected: evidence tiers, specimen coverage, sync and split feasibility all match the proposal. Training not yet authorised — awaiting separate approval.
- [X] Dataset v1 experiment comparison (authorised after freeze inspection, experiment-only): shipped classifier top-1 31.5% (asserted 58.5% at 18.5% coverage; Tonkinese 0/10 asserted correct) vs frozen-BioCLIP logistic head — grouped 5-fold 65.8% / LOGO 68.0%, author-held-out 57.2% / 59.5%. NFO recall collapses under author-held-out (Elma = 28/44 images). Head always predicts (no abstention calibration), so not production-ready; no production change. Report `Documentation/Breed-Experiment-Results-v1.md`, artifacts `backend/experiments/breed-v1-{grouped,author-heldout}-2026-12-06/`.
- [X] Dataset v2 targeted collection + independent test lockbox: author-diverse Commons/Openverse collector with per-author caps and coat/age/pose/lighting tag novelty (`collect_breed_v2.py`); separate lockbox root excluding train authors/titles/hashes (77 candidates reviewed → 35 eligible: Manx 2, NFO 11, Tonkinese 3, Siamese 12, Siberian 7; independence clean). Train top-up +20 eligible (Manx 4, NFO 9, Tonkinese 7 incl. lilac/blue-mink pattern-verified cats); author-disjoint train185/val57 partitions locked and frozen (`breed-v2-{train,val,test}-freeze-2026-12-07`, checksums OK). Breeder intake extended to all five study breeds with coat/age/pose/lighting metadata. Report `Documentation/Breed-Dataset-v2.md`.
- [X] Dataset v2 three-way comparison on the lockbox (experiment-only): shipped top-1 45.7% (production thresholds 85.7% precision at 20% coverage, 6/7) vs frozen-BioCLIP head 51.4% vs partially fine-tuned BioCLIP 51.4% (top-3 69%/94%/97%). Validation-calibrated 90%-precision abstention does **not** transfer (test precision 58–62% BioCLIP, 45% shipped-calibrated); fine-tune val 71.9% → test 51.4%. No production change. Report `Documentation/Breed-Experiment-Results-v2.md`, artifacts `backend/experiments/breed-v2-comparison-2026-12-07/`.
- [ ] Freeze Dataset v3: **NOT YET** (2026-12-19 human-review and specimen/evidence re-audit). Live eligible pool is **272** (Siamese 86, NFO 59, Tonkinese 50, Siberian 42, Manx 35), 19 unique individuals, 60 identified / 212 unknown. The 34 v1 human reviews added 8 newly eligible rows (0 identified specimens) and rejected 1 previously verified row; all 272 eligible rows are partitioned (205 train / 67 val, 221 atomic groups, 0 unassigned, 0 cross-partition; rerun changed 0). All 77 `breed-v2-test` lockbox rows were then human-reviewed (60 verified / 13 rejected / 4 ambiguous; the 23 previously ambiguous rows resolved to 16 verified / 3 rejected / 4 ambiguous), lifting live test author groups to Manx 6, NFO 12, Siamese 14, Siberian 11, Tonkinese 9; all five meet the 5-group floor and only Manx/Tonkinese remain below the 10-group target. The frozen v2 test snapshot remains 35 rows (Manx 2 / Tonkinese 3) and verifies unchanged. Remaining blockers to freeze: NFO has 1 identified individual across 71 pool images, 0 breeder-attested rows, source mix differs from validation, and a decision is needed on freezing the expanded 60-row live lockbox versus keeping the 35-row snapshot. Readiness audit regenerated (`READY_FOR_APPROVAL_WITH_WARNINGS`, 272-record proposal `PROPOSED_NOT_FROZEN`); no snapshot was created and no model was benchmarked or retrained.
- [X] Dataset v3 public-source top-up (2026-12-07, after the v3 tooling): 1,255 Commons/Openverse candidates listed → **27 new pending candidates** (Manx 1, NFO 6, Siamese 10, Siberian 10, Tonkinese 0). Manx/Tonkinese exhaustion reconfirmed (86/63 author-excluded, 45/50 already collected, Tonkinese capped 27 + 4 near-dupes). Manifest 347→374; all 27 reviewed → 270 verified total (23 newly approved, 4 rejected/ambiguous), 0 pending. 23 verified rows classified `animal_photograph` on reviewer confirmation → eligible pool 242→265 (Siamese 86, NFO 59, Tonkinese 45, Siberian 42, Manx 33). No split/model change.
- [X] Dataset v3 collection/evaluation improvement (tooling + audit only): breeder intake now records breeder reference and breed-ID status, blocks ambiguous IDs from training eligibility, caps same-individual series and rejects near-duplicates; Dataset Studio reports unique individuals/breeders/catteries/photographers, coat/age distributions, training-vs-independent-test groups and remaining targets; train/val partitioning and freezing refuse lockbox rows; `audit_breed_v3.py` verifies SHA/id/title/author/individual/cattery/pHash separation and flags breeds below 5 groups; `investigate_breed_calibration.py` measures confidence bins, ECE, per-breed gaps and source shift without tuning on test. Measured pool: Manx 41 images/2 individuals, NFO 71/**1**, Siamese 104/7, Siberian 51/3, Tonkinese 55/6; test groups Manx 2, Tonkinese 3, NFO 11, Siamese 11, Siberian 7. Dashboard Dataset v3 panel shows per-breed specimen diversity, breeder intake and independent-test group coverage with a human-verification strip that opens the review workspace per breed. No frozen dataset, weight, threshold, XP or discovery change. Report `Documentation/Breed-Dataset-v3.md`, artifacts `backend/experiments/breed-v3-{audit,calibration}-2026-12-07/`.
- [X] Source expansion beyond Wikimedia (2026-12-08; strategy revised 2026-12-19): breed discovery runs Wikimedia Commons plus Openverse by upstream source, with direct Flickr collection disabled and Flickr-provider Openverse results excluded at request and response (`OPENVERSE_EXCLUDED_PROVIDERS`; `FLICKR_API_KEY` removed), while Manx/NFO/Tonkinese stay on breeder/cattery intake first. Wild Felidae get an expanded staging pipeline (`collect_wild_felids.py` + `wild_felid_collection.py`) over paginated research-grade iNaturalist and GBIF human-observation media (primary) plus supplementary Smithsonian Open Access (record and per-media open licence check) and Vanderbilt Bioimages (open usage terms only; currently zero Felidae rows in its metadata), CC0/CC BY/CC BY-SA/public domain only, named author required, no coordinates, `training_eligible=False`, breed roots refused. Catalog identifiers repaired: 38/41 iNaturalist/GBIF IDs were wrong; `resolve_taxon_ids.py` resolved all 41 into `taxon_ids.json`, `build_catalog.py` applies and validates them, `--check` catches drift. Dry run: 116 Manx / 121 Tonkinese / 109 NFO Openverse candidates; 23 ambiguous lockbox rows (Manx 10, Tonkinese 13) remain the real bottleneck. Pilot: 19 wild-felid staging rows (manul 8, snow leopard 11), 0 checksum mismatches, 0 coordinate fields. Backend **214 passed, 1 xfailed**. No training, threshold, XP or discovery change.
- [X] Lockbox licence/identity re-audit (2026-12-22): re-verified all 30 Flickr-origin approved rows against Openverse and their Flickr pages; 25 licences match, **5 are non-open at source** (A.Davey Manx x2 All Rights Reserved; Anne Worner Manx and Andy Atzert Tonkinese x2 CC BY-NC-SA 2.0) and need human rejection. Source-evidence identity review found no valid named multi-row series: Lucy and Shugo are same-cat series but entirely on the non-open rows, and Chatelaine/Tropea photos contain both cats; no new `individual_id`. Corrected test coverage: Manx 4 images/4 author groups (below the 5-group floor), Tonkinese 13/8, other breeds unchanged. Validation-diversity top-up was attempted via Openverse with Flickr excluded but blocked by the anonymous quota (HTTP 429, retry-after 1886 s); no rows added. **Decision: do not promote the 60-row lockbox; the 35-row frozen test snapshot is preserved and verifies.** A permanent registry (`backend/app/data/license_exclusions.json`, matched by sha256/external_id/id) now hard-blocks the 5 rows and the frozen Shugo copy in eligibility, freezing, training and evaluation; the live manifest keeps the human verified status but sets `training_eligible=false`. Cross-dataset sweep (`audit_dataset_licenses.py`, all 470 unique rows across breed-v1, breed-v2-test, wild staging and five frozen snapshots): 464 open, 6 non-open (the 5 registry rows + 1 already-rejected row), 0 unknown. Collection attempts to add 1 Manx / 2 Tonkinese author groups and new NFO specimens wrote 0 rows: Commons candidates were all existing authors, Openverse anonymous quota is exhausted for ~24 h (HTTP 429, retry-after 85,744 s), and no breeder contributions exist. No training, threshold, inference, XP or discovery change.
- [X] External collection (2026-12-22): wild Felidae staging expanded from 19 to 159 rows across 37 species with iNaturalist (116) and GBIF (43) media, 5 per species cap, 2 per author, all pending / `partition=staging` / `training_eligible=false`, open licences, named authors, no coordinates. Openverse breed collection remains blocked (no registered key; anonymous quota exhausted, retry-after about 24 h). Direct breeder contributions for Manx/NFO/Tonkinese remain unavailable: the consent-gated intake exists, but the repository has no submissions.

**Open follow-ups from the audit:** 165/222 v1 eligible images still have unknown identity (74%) — extend `specimen_identity` rules only with new per-photo evidence (e.g. visual ID for the Elma NFO household), and use breeder-consented intake (now all five study breeds, with coat/age/pose/lighting metadata) to add distinct, already-identified animals rather than more crops of existing cats; add a second reviewer for contested rows and optional dual verification. **V2 follow-ups (2026-12-07):** Manx (2) and Tonkinese (3) lockbox groups are below the 5-group floor — public sources are exhausted under author independence, so breeder intake is the only honest top-up; validation→test calibration transfer failed at the 90% target, so thresholds need a larger author-disjoint validation set before any production reconsideration; re-run the v2 comparison only after a re-frozen lockbox reaches ≥5 (ideally 10+) groups per breed. **V3 follow-ups (2026-12-07, re-audited 2026-12-08):** no breeder-consented images exist yet (Manx/Tonkinese first, 30/breed target); NFO still has one identified individual across 71 pool images (205/265 eligible images unknown identity); source mix differs between validation (Wikimedia-heavy) and test (Openverse/Flickr-heavy), so calibration needs a source-stratified validation set before thresholds move; per-breed test cells for Manx/Tonkinese remain placeholders until new specimens arrive. Do not train again until collection and evaluation requirements are reviewed.
**Open follow-up from the detection audit:** validate the stopgap on a held-out dark-felid and dark-non-felid set; add melanistic-aware BioCLIP prompts; retrain or localise the gate with melanistic felid positives plus black bear/dog negatives. Do not lower the global detection thresholds.

**Remaining breed-data work (updated 2026-12-19; supersedes the 2026-12-16 note):** all five study breeds now have 272 eligible images, but specimen diversity is still the blocker (Manx 2, NFO 1, Siberian 3, Tonkinese 6, Siamese 7 identified individuals). Source new unique animals through breeder-consented intake, record IDs at intake, expand the author-disjoint validation set, and only then consider re-freezing or changing thresholds; the v2 three-way comparison (2026-12-07, shipped 45.7% vs head/BioCLIP 51.4%) remains the latest model comparison. Source expansion is implemented but not a substitute for specimens: direct Flickr discovery is disabled and Flickr-provider Openverse results are excluded, wild-felid staging (159-row iNaturalist/GBIF staging; Smithsonian/Bioimages supplementary) stays outside every breed split, and the expanded 60-row live lockbox has not been benchmarked. Review workspace separates agent decisions (`opencode`) from human decisions: agent-only rows remain in the human-unreviewed queue, human verdicts supersede agent ones without becoming contested, later agent decisions cannot override humans, and conflicting human verdicts stay contested. On 2026-12-19 the human reviewer (Howwid) completed two queues: the 34 agent-only rows in the live v1 workspace (27 approved, 6 rejected, 1 ambiguous; Manx 13, NFO 9, Tonkinese 12) and all 77 rows in the `breed-v2-test` lockbox queue (60 approved, 13 rejected, 4 ambiguous). Net v1 effect: eligible pool 265 → 272 (8 newly eligible, 1 previously verified rejected), verified rows 277 (5 non-photo), 0 new identified specimens, 19 unique individuals, 212/272 unknown identity; partitions 205 train / 67 val, 0 unassigned, 221 atomic groups, 0 cross-partition. Lockbox effect: 60 verified, 13 rejected, 4 ambiguous; live author groups Manx 6, NFO 12, Siamese 14, Siberian 11, Tonkinese 9 (all pass 5-group floor; Manx/Tonkinese below 10); frozen v2 test snapshot untouched at 35 rows and verifies OK. The 2026-12-22 licence audit then found 5 non-open Flickr-origin rows, dropping the valid figures to Manx 4 groups (below floor) and Tonkinese 8; promotion of the 60-row lockbox is declined. A registered Openverse key (or a 24 h quota reset) is required before more author groups or non-Wikimedia validation rows can be collected; real breeder submissions remain the other route. Audits: readiness `READY_FOR_APPROVAL_WITH_WARNINGS`, 272-record `PROPOSED_NOT_FROZEN`, v3 check exits 0 for both frozen and live test roots with no leakage, all five frozen snapshots verify. Freeze still NO. Backend 232 passed, 1 xfailed; frontend 65 passed; build passes.
- [X] Add structured 4xx errors and a global safe 500 handler.
- [X] Cover validation, status handling, breed abstention, and API contracts with tests, including the named regression cases.
- [X] Resolve gate disagreement and small-wildcat prompt ambiguity for domestic cats: ImageNet gate cooperates with BioCLIP to resolve borderline zero-shot margins and elevates Felis catus when a domestic-cat class is detected, reducing domestic cat abstentions from 46.2% to 17.2% with zero regressions on non-felines.
- [X] Add real-photo fixtures and a separate test module that exercises the actual ONNX weights (skips when the weights are absent).
- [X] Add real breed fixtures (British Shorthair, generic domestic shorthair) and mocked breed acceptance/abstention regressions, including "wild species never gets a breed" and "breed never changes XP".
- [X] Validate that MIME acceptance alone is insufficient: a decodable image can still be rejected as non-feline.
- [ ] Add per-request inference timeouts.
- [ ] Add rate limiting and a server-level upload size limit.
- [X] Stop returning raw exception text in `/api/identify` 500 responses.
- [ ] Replace the BioCLIP non-feline prompt margin with a dedicated out-of-domain detector if one proves materially better.

**Exit criteria:** Upload flows are robust, predictions are never misrepresented, and all identification tests pass from the repository root.

## Phase 4 — Species Atlas

- [X] Implement `GET /api/species` with search, subfamily, lineage, IUCN, wild/domestic, habitat, and pagination support.
- [X] Build the atlas grid with search, subfamily, wild/domestic, and IUCN filters.
- [X] Implement species detail profiles with morphology, diet, behaviour, range, and similar taxa.
- [X] Add the comparative morphology modal for lookalike species.
- [X] Add the daily featured species endpoint and UI.
- [X] Complete the wild catalog to the 2017 CatSG set: 40 wild species plus the domestic cat. The audit of the previous 37 entries found no duplicates and no per-entry binomial errors, but four CatSG species were missing (`Leopardus tigrinus`, `Leopardus guttulus`, `Leopardus colocolo`, `Prionailurus javanensis`).
- [X] Replace remaining hardcoded "41 species" UI copy with values derived from the catalog.
- [ ] Surface lineage and habitat filters in the frontend.
- [X] Add a schema-validation test for catalog IDs, required fields, and duplicate keys (`backend/tests/test_catalog.py` plus generator assertions).
- [X] Re-source every species image from Wikimedia Commons; the earlier Unsplash URLs were mismatched (cheetah, snow leopard, clouded leopards, Asian golden cat and others showed unrelated subjects).
- [ ] Verify IUCN statuses and taxon IDs for every record (image attribution is verified for all 41 species records; all 41 iNaturalist/GBIF IDs are resolved into `taxon_ids.json` and validated by `build_catalog.py`, so IUCN statuses are the remaining check).
- [X] Re-verify every image URL with rate-limit-safe pacing. All 110 unique catalog image URLs returned HTTP 200 on 2026-10-25; the earlier 14 failures were Wikimedia HTTP 429 throttling, not missing files.

### Taxonomy split: wild species, domestic breeds, and hybrids

- [X] Audit the existing 41-species claim before changing counts; keep every valid record.
- [X] Model explicit categories: `wild_species`, `domestic_species`, `domestic_breed`, `hybrid`, with `rank` and `parent_id` on each record.
- [X] Regenerate `species_catalog.json` as `{taxonomy, species, breeds, hybrids}` and enforce counts in `build_catalog.py` (40 wild, 1 domestic, 22 breeds, 4 hybrids, unique IDs, parent links, registry URLs, images, provenance).
- [X] Curate 22 CFA-verified domestic breeds, including all eight required breeds (Ragdoll, Persian, Siamese, Maine Coon, Bengal, Sphynx, British Shorthair, Scottish Fold). TICA was blocked (403) and is not claimed; Exotic and Oriental Shorthair were excluded because their CFA URLs returned 404.
- [X] Keep hybrids (Liger, Tigon, Leopon, Pumapard) in a separate collection excluded from species and breed counts.
- [X] Add `/api/breeds`, `/api/breeds/{slug}`, `/api/catalog/meta`, `/api/catalog/hybrids`, and unified `/api/taxa/{slug}`; add a `category` filter to `/api/species`.
- [X] Add a Domestic Cats section under the Species Atlas “Domestic Cat” filter: domestic species card, searchable CFA breed grid, hybrids, and taxonomy note. The earlier standalone page and navbar entry were removed so there is one canonical route to breeds; the home CTA opens the atlas with that filter active.
- [X] Add separate counts on Home, Atlas, and Collection, plus category-aware candidate badges.
- [X] Keep the collection roster species-only; breeds are not discoverable and never inflate progress totals.
- [X] Document the taxonomy authority, CFA registry, hybrid exclusion, and breed-estimate policy in `Decisions.md` and `Identification-Model.md`.
- [ ] Decide whether the breed roster should expand toward the full CFA list or stay a representative subset.
- [ ] Add a documented refresh procedure for CFA URLs and registry verification dates.

**Exit criteria:** The atlas matches the curated catalog exactly, wild species and breeds are counted separately, and tests prevent count/schema drift.

## Phase 5 — Responsible Observations

- [X] Fetch research-grade feline observations from iNaturalist.
- [X] Generalize locations and always set `coordinates_obscured: true`.
- [X] Provide curated fallback records when the external API fails.
- [X] Add source links and attribution in the observations UI.
- [X] Add loading, empty, and error states.
- [X] Cache successful responses in memory.
- [X] Fix caching so the TTL is tracked per query key rather than globally.
- [X] Either use `GbifService` for taxonomy verification or remove it from the codebase (removed dead code to adhere strictly to CatSG 2017 authority).
- [X] Add tests that mock both iNaturalist success and failure (no live network in unit tests).
- [X] Add a regression test asserting that no latitude/longitude fields are exposed.

**Exit criteria:** Observations are resilient offline, tested without network access, and cannot leak precise coordinates.

## Phase 6 — Collection and Gamification

- [X] Persist discoveries, XP, and rank progress in `localStorage`.
- [X] Implement rank tiers and progression.
- [X] Implement badge evaluation, progress display, and unlock feedback.
- [X] Add confetti, journal visuals, and clear-progress support.
- [X] Cover discovery de-duplication and rank-up behaviour with tests.
- [X] Keep the collection roster species-only; domestic breeds are catalogue-only and never unlock discoveries or XP.
- [X] Award XP only when the server marks a real, successful species-level result as discovery-eligible; mock, uncertain, non-feline, failed, and unavailable results never reward.
- [X] Distinguish new-species discovery, new-photo-of-known-species (no XP), and repeat-image no-op, keyed by server image fingerprint.
- [X] Make reward updates atomic and idempotent with a shared module store (`useSyncExternalStore`), an injectable clock, and XP recomputed from persisted records.
- [X] Use the catalog `xp_reward` instead of the old fixed 150/100 rule.
- [X] Normalize legacy localStorage records and recompute totals during load.
- [ ] Consolidate badge and rank definitions so backend and frontend cannot drift.
- [ ] Add an explicit versioned schema migration path (beyond best-effort normalization) for the localStorage key.
- [X] Add a frontend test that mounts the identify page and asserts rewards are only recorded for eligible results.

**Exit criteria:** Collection state has a single documented source of truth and survives schema changes safely.

## Phase 7 — Methodology and Responsible AI

- [X] Document the real inference pipeline and the abstention policy (similarities, not entropy or calibrated probabilities).
- [X] Document the conservation and coordinate-obscuring protocol.
- [X] Add data provenance and taxonomy citations.
- [X] Document the separate wild/domestic/breed/hybrid categories, the CFA registry source, and the breed-uncertainty disclosure.
- [X] Disclose the development simulation in the identification UI.
- [X] Publish model provenance, licences (BioCLIP MIT, MobileNetV2 Apache-2.0), thresholds, limitations, and the real-vs-mocked verification record in `Documentation/Identification-Model.md`.
- [ ] Calibrate the abstention thresholds on an independent, held-out evaluation set and publish accuracy/coverage per species.
- [X] Add breed support only with evidence appropriate to breed-level claims: a separate dedicated classifier, conservative thresholds, explicit abstention classes, and a "not pedigree verification" disclosure.
- [X] Independently measure breed accuracy and coverage across all 22 catalogue breeds on a reproducible real-photo sample; the source model's ~77% figure is not a substitute. The sample is small and public-photo biased, so a larger held-out benchmark remains open.
- [ ] Expand the breed validation sample beyond 4 photos per breed and publish per-breed precision, not only aggregate top-1/top-3.
- [X] Write the internal private collection strategy and source-discovery report (`Documentation/Private-Collection-Plan.md`): per-breed specimen/evidence gaps, required independent cats, photographic variations, licensing/consent requirements, private-source candidates, intake audit and blockers. No outreach, contact, freeze or model change.
- [X] Validate candidate private sources read-only and stage fresh lockbox candidates separately
(`Documentation/Source-Validation.md`, `backend/scripts/stage_private_candidates.py`): Commons produced 0 fresh Manx/Tonkinese/NFO candidates after exclusion/quality gates; Openverse briefly returned HTTP 200 then HTTP 429 (retry-after ~84,414 s, no key); Wellcome has low breed relevance; Smithsonian/Europeana/LoC/TICA returned 403 and LOOF timed out. Registries/PawPeds are identity/pedigree references only. Staging tracks collection, human verification, specimen identification and training eligibility as separate stages; no dataset, lockbox, frozen snapshot or model changed.
- [X] Target private collection run (2026-12-24): NFO staged 10 rows (7 provisional distinct single-cat candidates, 1 multi-cat household, 2 repeat views; all pending/unverified) via `stage_private_candidates.py`; Manx 0 (2 legacy hashes, 1 missing author); Tonkinese 0 (2 legacy hashes, 1 monochrome). Openverse retried and still HTTP 429 with no key; Flickr excluded. Report `Documentation/Private-Collection-Run-2026-12-24.md`; no lockbox, dataset, frozen snapshot, model, training or freeze change.
- [ ] Acquire real consented Manx/NFO/Tonkinese contributions and non-Flickr validation rows; Manx remains below the 5-group test floor (4 valid groups), NFO has 1 identified pool cat (7 provisional candidates staged pending review), and Tonkinese test has 8 author groups. Openverse credentials are now registered in `backend/.env` (`OPENVERSE_CLIENT_ID`/`OPENVERSE_CLIENT_SECRET`), the email is verified (`/v1/rate_limit/` returns `verified:true`), and `OpenverseClient` fetches and refreshes a client-credentials bearer token. Keyed staging attempt (2026-12-30) listed 19 Manx and 5 Tonkinese Openverse candidates, staged 0 (exclusions, 1 integrity failure per breed, 1 monochrome Tonkinese), and subsequent requests hit Cloudflare HTTP 429 throttling. Non-Flickr Openverse results are still too sparse for the missing rows.

**Exit criteria:** The documentation accurately describes the implementation, including its limits.

## Phase 8 — Real Inference Integration

- [X] Select a Felidae-capable model and document its license, input contract, and class set (BioCLIP ViT-B/16, MIT; 41 species prompts + 8 non-feline prompts).
- [X] Export the BioCLIP vision encoder to ONNX and precompute text embeddings so runtime needs only `onnxruntime`, `numpy`, and `pillow`; verify ONNX output against PyTorch.
- [X] Define model artifact naming, placement (`backend/models/`), checksums, and a reproducible setup script (`backend/scripts/setup_identification_models.py`).
- [X] Add an independent MobileNetV2-12 ImageNet feline gate and require both models to agree before accepting a feline result.
- [X] Add preprocessing and inference smoke tests with real fixtures, plus weight-gated real-provider regression tests.
- [X] Add out-of-domain handling for the real model path (BioCLIP non-feline prompts + independent gate + quality gate).
- [X] Pass a real species mapping into the classifier; `species_idx_N` placeholders were removed with the old `OnnxClassifier`.
- [X] Export the dedicated breed classifier to ONNX (`cat_breed_vit.onnx`) and generate the audited 48-class label map (`cat_breed_labels.json`); verify ONNX output against PyTorch.
- [X] Add `--breed` and include it in `--all`/`--check`; document the separate breed export and its licence.
- [X] Verify `/api/health` reports a non-mock provider and `/api/identify` returns `is_mock: false` with the local weights installed.
- [X] Publish model limitations and failure modes in `Documentation/Identification-Model.md`.
- [ ] Calibrate confidence and similarity thresholds on a held-out evaluation set (current thresholds are conservative abstention settings tuned on the curated catalog plus negatives).
- [ ] Publish accuracy/coverage metrics per species and a confusion matrix.
- [ ] Add a per-request inference timeout and bounded concurrency for CPU inference.
- [ ] Add automated checksum verification (or a CI cache) for the reproducible weight setup.

**Exit criteria:** A real model runs end-to-end with verified catalog mappings, documented metrics, and honest uncertainty reporting.

## Phase 9 — Hardening and Quality Gates

- [ ] Make CORS origins environment-driven (`.env` loading is already implemented by the manual parser in `backend/app/config.py`).
- [X] Remove the unused `components/layout/Footer.tsx`; the layout simplification ships no footer.
- [ ] Add catalog schema validation to startup or CI (the generator validates counts and links, but nothing enforces it at runtime or in CI).
- [ ] Add frontend test setup for jest-dom and accessibility assertions.
- [ ] Add error boundaries and reduced-motion support.
- [ ] Configure linting and formatting, and document the commands.
- [ ] Add CI that runs backend tests, frontend tests, typecheck, and build.
- [ ] Add a minimal end-to-end smoke test for the full-stack flow.
- [ ] Add coverage baselines and a performance budget for the frontend bundle.

**Exit criteria:** CI is the source of truth for correctness, and unit tests do not depend on live external services.

## Phase 10 — Release Readiness

- [X] Organize project documentation in `Documentation/`.
- [X] Define the roadmap and keep it updated after changes.
- [X] Keep `AGENTS.md` at the root for coding-agent discovery.
- [X] Provide interactive API documentation via FastAPI `/docs`.
- [X] Correct the README environment setup and document the manual `backend/.env` loader plus the hardcoded CORS origins.
- [X] Link the identification-model documentation from the README.
- [X] Rename the product from FelidLens to Felineye across UI, package metadata, backend metadata, scripts, tests, and documentation. The pre-rename `felidlens_discovery_store_v1` localStorage key is retained as a read-only legacy fallback so existing journals survive the migration.
- [ ] Choose and document a deployment target and production serving model.
- [ ] Define versioning and release checklist (changelog, screenshots, license, attribution).
- [ ] Decide whether deep-linkable URLs are required; if so, replace state navigation with a router.
- [ ] Decide whether the Home, Identify, and Collection pages need nav entries or active-state mappings now that their navbar shortcuts were removed (Home: highlight the brand button; Identify: map to Home; Collection: the rank capsule/drawer status row already opens it).
- [ ] Complete a manual accessibility, responsive, and performance pass.

**Exit criteria:** A new maintainer can set up, verify, deploy, and release from the documentation alone.
