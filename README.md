# Felineye 
### AI-Powered Feline Identification & Wildlife Discovery Platform

[![Status: Alpha](https://img.shields.io/badge/Status-Alpha-f472b6.svg)](https://github.com/Horrid-12/Felineye)
[![License: MIT](https://img.shields.io/badge/License-MIT-pink.svg)](https://opensource.org/licenses/MIT)
[![Backend: FastAPI](https://img.shields.io/badge/Backend-FastAPI-009688.svg)](https://fastapi.tiangolo.com/)
[![Frontend: React-18](https://img.shields.io/badge/Frontend-React%2018%20+%20Vite-61DAFB.svg)](https://vitejs.dev/)
[![Taxonomy: Felidae](https://img.shields.io/badge/Taxonomy-Felidae%20(41%20Species)-f472b6.svg)](https://www.iucnredlist.org/)

> [!IMPORTANT]
> **Alpha Release Notice:**
> Felineye is currently in **Alpha**. Features, neural inference models, and taxonomic mappings are in active development. Identification runs a local BioCLIP + ImageNet stack and reports visual-similarity estimates — **not calibrated probabilities**. Weak or conflicting evidence produces an explicit abstention rather than a forced species.

> [!NOTE]
> **Original Concept & Attribution:**
> Felineye was inspired by the original idea and architecture of **[BirdLens](https://github.com/sdprojects12/birdlens)** by [sdprojects12](https://github.com/sdprojects12). Reimagined and built from the ground up for the entire cat family (**Felidae**), Felineye pairs a Cobalt & Pomegranate Anatolian natural-history journal aesthetic (with full light, dark, and system theme support), responsible wildlife coordinate obscuration, abstention-aware local inference, and a curated multi-lineage cat taxonomy.

---

**Felineye** is an immersive wildlife discovery platform and AI field guide dedicated to the entire cat family (**Felidae**). Spanning 40 wild species plus the domestic cat (*Felis catus*), 22 CFA-verified breeds, and 4 informational hybrids, the application pairs local computer vision with honest uncertainty reporting, ethical wildlife conservation protocols, and a gamified naturalist expedition journal.

[![Architecture diagram of Felineye](https://gitdiagram.com/horrid-12/felineye/diagram.png)](https://gitdiagram.com/horrid-12/felineye?utm_source=readme&utm_medium=picture)

---

##  Key Features

1. **AI Feline Paw Scanner**:
   - Drag-and-drop, file picker, and mobile camera capture.
   - Pillow-based MIME, file size (up to 15MB), format, and EXIF sanitization.
   - Local inference: BioCLIP ViT-B/16 ranks 41 species prompts, and an independent MobileNetV2-12 ImageNet gate checks feline content.
   - Ranked candidate similarities with explicit score semantics and model rationales.
   - **Closest Breed Match**: accepted domestic cats may also receive a separate closest visual breed match from a dedicated ViT classifier. It is labelled as similarity, not pedigree verification, never changes species status or XP, and lists the closest curated classes when the evidence does not clear the confidence floor. See [Breed Validation](Documentation/Breed-Validation.md).
   - **Honest Abstention**: Weak margins, degraded images, gate disagreement, generic coat classes, or breed evidence below threshold all produce an explicit abstention instead of a guess. The domestic cat stays *Felis catus*.
   - **Out-of-Domain Detection**: Non-feline images (dogs, reptiles, landscapes, vehicles) are rejected without returning deceptive predictions.
   - **No Silent Mock Fallback**: If the real weights are missing, the API returns `model_unavailable`. The simulation provider requires an explicit `CLASSIFIER_PROVIDER=dev_mock` and cannot award XP.
   - See [Identification Model](Documentation/Identification-Model.md) for setup, thresholds, and limitations.

2. **Comparative Morphology Analyzer**:
   - Side-by-side diagnostic comparisons between lookalike species (e.g. Jaguar vs. Leopard, Margay vs. Ocelot, Bobcat vs. Canada Lynx).

3. **Curated Felidae Species Atlas**:
   - 40 wild felids plus the domestic cat cataloged with peer-reviewed data based on Kitchener et al. (IUCN Cat Specialist Group), alongside 22 CFA breeds and 4 hybrids.
   - Filterable by subfamily (*Pantherinae* / *Felinae*), category (*wild_species* / *domestic_species*), ecology (wild vs. domestic), habitat, and IUCN Red List status (CR, EN, VU, NT, LC, DOMESTIC), with pagination.
   - Detailed species profiles with morphometrics, size, weight, diet, behavior, range, habitats, and links to iNaturalist and GBIF.

4. **Expedition Journal & Gamification**:
   - LocalStorage persistent progress for anonymous users.
   - Discovery XP, ranks (*Kitten Scout* up to *Supreme Felid Sovereign*), and milestone badges (*Roar of the Ancients*, *Shadows of the North*, *Guardian of the Wild*).
   - Rewards are server-authoritative and idempotent: a species pays XP once, a new photo of a known species is logged without XP, and the same image fingerprint is a no-op.
   - Visual catalog tracking logged vs. undiscovered felid silhouettes with celebratory confetti.

5. **Responsible Wildlife Observations**:
   - Research-grade feline sightings integrated from the iNaturalist Network API.
   - **Strict Conservation Safety**: All coordinates are generalized to prevent the disturbance or illegal poaching of endangered wildlife.

6. **Provider-Independent Architecture**:
   - Abstract `BaseClassifier` interface with a replaceable provider pipeline (BioCLIP + gate, ImageNet-only fallback, or explicit development simulation), and honest capability metadata on `/api/health`.

---

##  Screenshots

### Light mode

<img src="screenshots/01-home-light.png" alt="Felineye home page in light mode" width="880">

<img src="screenshots/02-identify-results-light.png" alt="Paw Scanner identification result for a domestic cat photo" width="880">

<img src="screenshots/03-species-atlas-light.png" alt="Species Atlas wild species grid in light mode" width="880">

<img src="screenshots/04-species-detail-light.png" alt="Lion species detail page in light mode" width="880">

<img src="screenshots/05-field-journal-light.png" alt="Field Journal collection page in light mode" width="880">

<img src="screenshots/06-observations-light.png" alt="Observations page in light mode" width="880">

### Dark mode

<img src="screenshots/07-home-dark.png" alt="Felineye home page in dark mode" width="880">

<img src="screenshots/08-identify-scanner-dark.png" alt="Paw Scanner upload dropzone in dark mode" width="880">

<img src="screenshots/09-atlas-domestic-dark.png" alt="Domestic breeds grid in dark mode" width="880">

<img src="screenshots/10-breed-detail-dark.png" alt="Maine Coon breed detail page in dark mode" width="880">
---

##  Quick Start Guide

### One-Command Full-Stack Launch (Backend + Frontend)

Start both the FastAPI backend and Vite frontend concurrently with unified logging and graceful shutdown:

```bash
# Windows (PowerShell):
.\start.ps1

# Windows (Command Prompt / Double-Click):
start.bat

# Cross-Platform (Python):
python start.py
```

This launches:
- **Web App**: `http://localhost:5173`
- **Backend API**: `http://127.0.0.1:8000`
- **Interactive Swagger Docs**: `http://127.0.0.1:8000/docs`

Press `Ctrl+C` in the terminal to stop both services cleanly.

---

### Prerequisites
- **Node.js** >= v18.0.0
- **Python** >= 3.10 (Python 3.12 recommended; `uv` supported)

---

### 1. Backend Setup

```bash
# Navigate to backend directory
cd backend

# Create virtual environment (using uv or python venv)
uv venv --python 3.12 .venv
# On Windows:
.venv\Scripts\activate
# On Linux / macOS:
source .venv/bin/activate

# Install dependencies
uv pip install -r requirements.txt
# (or: pip install -r requirements.txt)

# Run backend tests from the REPOSITORY ROOT (they import backend.app.*)
cd ..
backend\.venv\Scripts\python.exe -m pytest backend/tests -q

# Start FastAPI development server from backend/
cd backend
.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```

> Paths above (`backend\.venv\Scripts\...`) are Windows PowerShell. On Linux/macOS use `backend/.venv/bin/python` in their place.

> [!IMPORTANT]
> **Configuration is read at import time.** `backend/.env` **is** loaded by a manual parser in `backend/app/config.py` (existing process environment wins); restart the backend after editing it. CORS origins are still hardcoded. Export variables in your shell or write them to `backend/.env`. See `backend/.env.example` for common names and `backend/app/config.py` for the full set.

#### Install the identification weights

The default `CLASSIFIER_PROVIDER=auto` looks for local weights in `backend/models/`. They are intentionally gitignored. Without them the API returns `model_unavailable` — it does **not** fake a prediction.

```powershell
# Independent ImageNet feline gate (downloads ~13 MB)
backend\.venv\Scripts\python.exe backend\scripts\setup_identification_models.py --imagenet

# BioCLIP species ranker only (needs the .model-export environment below)
.model-export\Scripts\python.exe backend\scripts\setup_identification_models.py --bioclip

# Full stack: export BioCLIP + text embeddings + the breed classifier (~673 MB).
# This step needs a temporary environment with torch, open_clip_torch, and transformers.
python -m venv .model-export
.model-export\Scripts\python.exe -m pip install --upgrade pip
.model-export\Scripts\python.exe -m pip install torch --index-url https://download.pytorch.org/whl/cpu
.model-export\Scripts\python.exe -m pip install -r backend\requirements-models.txt
.model-export\Scripts\python.exe backend\scripts\setup_identification_models.py --all

# Breed classifier only (optional; species identification works without it)
.model-export\Scripts\python.exe backend\scripts\setup_identification_models.py --breed

# Verify what is installed
backend\.venv\Scripts\python.exe backend\scripts\setup_identification_models.py --check
```

Full setup details, provider modes, thresholds, and known limitations: [Identification Model](Documentation/Identification-Model.md).

The backend API will be available at:
- **API Root**: `http://127.0.0.1:8000`
- **Interactive Swagger Docs**: `http://127.0.0.1:8000/docs`
- **System Health**: `http://127.0.0.1:8000/api/health`

---

### 2. Frontend Setup

```bash
# In a new terminal window, navigate to the frontend directory
cd frontend

# Install npm dependencies
npm install

# Build for production verification
npm run build

# Start Vite development server
npm run dev
```

The frontend application will be running at:
- **Web App**: `http://localhost:5173`

Vite is preconfigured to reverse-proxy `/api` requests directly to `http://127.0.0.1:8000`.

---

##  Backend API Endpoints

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `GET` | `/api/health` | Service health, active provider, model availability, and indexed species count |
| `POST` | `/api/identify` | Multipart image upload with validation, feline gating, ranking, and abstention |
| `GET` | `/api/species` | Search and filter Felidae species (subfamily, lineage, IUCN, wild/domestic, category, habitat, pagination) |
| `GET` | `/api/species/featured/today` | Daily featured iconic felid species |
| `GET` | `/api/species/{slug}` | Comprehensive species profile, traits, diet, and similar taxa |
| `GET` | `/api/breeds` | CFA breed catalogue (never counted as species) |
| `GET` | `/api/breeds/{slug}` | Breed profile linked to the domestic cat species |
| `GET` | `/api/catalog/hybrids` | Informational hybrid crosses (never returned by identification) |
| `GET` | `/api/catalog/meta` | Separate wild/domestic/breed/hybrid counts and provenance |
| `GET` | `/api/taxa/{slug}` | Unified species, breed, or hybrid detail |
| `GET` | `/api/observations` | Public feline observations with obscured conservation coordinates |
| `GET` | `/api/collection/species` | Roster checklist, discovery badges, and rank tiers |
| `GET/POST` | `/api/dataset-review/*` | Authenticated reviewer sessions, stats, gaps, candidates, images, and decisions |

---

##  AI Identification & Abstention Handling

### Pipeline

```
upload → content validation → quality gate → feline relevance
      → candidate ranking → taxonomy handling → confidence/uncertainty
      → presentation (or an explicit non-identification outcome)
```

| Role | Model | Licence |
| :--- | :--- | :--- |
| Species ranker | BioCLIP ViT-B/16 (`imageomics/bioclip`) | MIT |
| Feline gate | MobileNetV2-12, ImageNet-1k (ONNX Model Zoo) | Apache-2.0 |
| Breed estimator (optional) | ViT-B/16 cat breeds (`dima806/cat_breed_image_detection`) | Apache-2.0 |

The runtime needs only `onnxruntime`, `numpy`, and `pillow`. BioCLIP's vision encoder is exported to ONNX and the 49 species/non-feline text prompts are precomputed, so inference is fully local. The breed estimator is a separate optional ONNX model: when it is absent, species identification still works and `breed_note` explains why no breed was estimated.

### Provider modes (`CLASSIFIER_PROVIDER`)

1. **`auto`** (default): BioCLIP + ImageNet gate when installed; otherwise ImageNet-only; otherwise `model_unavailable`. It never falls back to the mock.
2. **`bioclip`**: BioCLIP required; unavailable if missing.
3. **`imagenet`**: Degraded fallback for domestic cats and a handful of big cats only.
4. **`consensus`**: BioCLIP + gate required.
5. **`dev_mock`**: Explicit development simulation. Always `is_mock: true`, always `development_simulation`, never awards XP.

### Scores are not probabilities

BioCLIP produces a **cosine similarity** between the image embedding and a scientific-name prompt such as `a photo of a Panthera tigris.` The API therefore reports:

- `score_semantics: "bioclip_image_text_cosine_similarity"`
- `is_calibrated: false`
- `entropy: null` (no categorical distribution is produced)

A wild species is accepted only when its similarity clears a floor **and** separates from the runner-up by a margin. Defaults are `0.32` / `0.030` for wild species and `0.30` / `0.015` for the domestic cat. Those are conservative abstention settings tuned on the curated catalog plus negative images, **not** a calibration benchmark. Lynx genus ambiguity, domestic-vs-small-wildcat conflicts, gate disagreement, and poor image quality all produce `unable_to_identify`.

### Outcomes

| Status | Meaning | Discovery XP |
| :--- | :--- | :--- |
| `identified_wild_species` | Wild species cleared similarity and margin | Catalog reward |
| `identified_domestic_cat` | *Felis catus*; an optional breed estimate may accompany it | Catalog reward |
| `identified_domestic_breed` | Reserved; the current provider never emits it | None |
| `non_feline_detected` | No feline content with sufficient evidence | None |
| `unable_to_identify` | Weak, conflicting, degraded, or genus-level evidence | None |
| `model_unavailable` | No real model installed; no prediction attempted | None |
| `processing_error` | Provider failed during inference | None |
| `development_simulation` | Explicit mock provider | None |

`is_discovery_eligible` and `xp_reward` are computed by the server. The frontend never derives rewards from presentation status.

For model setup, thresholds, the real-vs-mocked verification record, and known failure modes, see [Identification Model](Documentation/Identification-Model.md).

---

##  Responsible Wildlife Data Protocol

Felineye strictly adheres to biodiversity conservation ethics:
- **No Precise GPS Coordinates**: Observations retrieved from the iNaturalist API have their latitude and longitude generalized to broad regional boundaries.
- **Anti-Poaching Protection**: Vulnerable, endangered, and critically endangered species (such as *Panthera tigris*, *Panthera uncia*, *Leopardus jacobita*) are shielded from precise location harvesting.
- **Wildlife Viewing Ethics**: Prominent in-app advisories remind users that past sighting records do not imply present animal location, and wild animals should never be disturbed in their natural habitats.

---

##  Testing

### Backend Test Suite
Run all tests from the **repository root** (tests import `backend.app.*`):
```bash
backend\.venv\Scripts\python.exe -m pytest backend/tests -q
```
This covers image validation, all identification outcomes, breed acceptance/abstention, taxonomy filters, and API contracts. Eighteen additional tests load the **real BioCLIP + ImageNet + breed weights** and their photographic fixtures (including one expected xfail for the melanistic-leopard gate); they skip automatically when the gitignored weights are absent, so run the model setup first to exercise them.

### Frontend Tests & Build
```bash
npm test --prefix frontend
npm run build --prefix frontend      # tsc -b && vite build
```

**Verified on 2026-12-28:** 232 backend tests passed (1 expected xfail, including 18 real-weight tests), 65 frontend tests passed, and the production build succeeded.

---

##  Project Documentation

- [Taskflow](Documentation/Taskflow.md) — living roadmap with phase status, completed work, and next priorities.
- [Identification Model](Documentation/Identification-Model.md) — real model setup, response contract, verification record, and limitations.
- [Breed Validation](Documentation/Breed-Validation.md) — real-photo breed coverage report behind the `BREED_MIN_CONFIDENCE` / `BREED_MIN_MARGIN` thresholds.
- [Breed Training Readiness](Documentation/Breed-Training-Readiness-Audit.md) — frozen 70-image snapshot, duplicate/quality/label audit, and the limits of the current collection.
- [Breed Split Feasibility](Documentation/Breed-Split-Feasibility.md) — why no independent test set exists at 70 images and the grouped-CV alternative.
- [Breed Baseline Evaluation](Documentation/Breed-Baseline-Evaluation.md) — shipped classifier on the frozen eligible set: 14.3% top-1, 0/9 asserted correct, no tuning.
- [Breed Experiment Results](Documentation/Breed-Experiment-Results.md) — isolated frozen-encoder pilot, grouped-CV results and the data-collection recommendation.
- [Breed Experiment Results v1](Documentation/Breed-Experiment-Results-v1.md) — Dataset v1 freeze comparison: shipped top-1 31.5% vs grouped 65.8% and author-held-out 57.2% (experiment only, not production).
- [Breed Dataset v2](Documentation/Breed-Dataset-v2.md) — targeted Manx/NFO/Tonkinese collection and the independent test lockbox (35 eligible images, unseen authors).
- [Breed Experiment Results v2](Documentation/Breed-Experiment-Results-v2.md) — same-lockbox comparison: shipped 45.7% vs frozen head 51.4% vs fine-tuned BioCLIP 51.4% top-1; 90% abstention calibration does not transfer (experiment only, not production).
- [Breed Dataset v3](Documentation/Breed-Dataset-v3.md) — breeder-intake hardening, lockbox protection, specimen-diversity reporting and calibration-transfer investigation (no training, no threshold change).
- [Felid Detection Audit](Documentation/Felid-Detection-Audit.md) — why dark-coated leopards and jaguars can return `NO FELINE DETECTED`, with the test matrix, false negatives and validation-gated fixes.
- [Breeder Collection Workflow](Documentation/Breeder-Collection-Workflow.md) — consent-gated Manx/Tonkinese-first intake, animal/breeder IDs, provenance, Dataset Studio review and collection progress.
- [Specimen Identity](Documentation/Specimen-Identity.md) — evidence-backed individual IDs for breed-v1, coverage (60/272 eligible images identified across 19 individuals), deliberate unknowns, and group-safe split guarantees.
- [Dataset Readiness Audit](Documentation/Dataset-Readiness-Audit.md) — breed-evidence tiers, provenance/sync checks, split readiness and the current unfrozen 272-record freeze proposal (`breed-v1-proposed`).
- [Dataset License Audit](Documentation/Dataset-License-Audit.md) — cross-dataset licence sweep across breed, wild-staging and frozen roots.
- [Private Collection Plan](Documentation/Private-Collection-Plan.md) — current roadmap reference for consented breed collection, specimen gaps and source options.
- [Source Validation](Documentation/Source-Validation.md) — read-only probe of candidate private sources and their licence/consent limits.
- `Documentation/Decisions.md` and `AGENTS.md` — decision log and repo-specific guidance for coding agents. These files are gitignored and local-only; they are not published to GitHub.

---

##  License & Attribution

- **Software**: MIT License
- **Original Inspiration**: [BirdLens](https://github.com/sdprojects12/birdlens) by [sdprojects12](https://github.com/sdprojects12)
- **Identification Models**: [BioCLIP](https://huggingface.co/imageomics/bioclip) (Imageomics Institute, MIT), [MobileNetV2-12](https://github.com/onnx/models) (ONNX Model Zoo, Apache-2.0), and [cat breed ViT](https://huggingface.co/dima806/cat_breed_image_detection) (dima806, Apache-2.0)
- **Taxonomic Classification**: Kitchener et al. (2017) IUCN SSC Cat Specialist Group
- **Observational Data**: [iNaturalist Network](https://www.inaturalist.org) (CC BY-NC 4.0)
- **External Taxon Links**: [GBIF](https://www.gbif.org) (linked from species profiles; taxonomy itself follows CatSG 2017)
- **Conservation Classifications**: [IUCN Red List](https://www.iucnredlist.org)
