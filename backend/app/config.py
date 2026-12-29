import os
from pathlib import Path
from typing import List

from pydantic import BaseModel

BASE_DIR = Path(__file__).resolve().parent.parent


def _load_dotenv() -> None:
    """Load backend/.env (manual parse; no new dependency).

    Precedence: existing process environment wins; .env fills the rest.
    Tolerates `KEY = value`, quotes, comments. Best-effort only.
    """
    env_path = BASE_DIR / ".env"
    if not env_path.exists():
        return
    for line in env_path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key and key not in os.environ:
            os.environ[key] = value


_load_dotenv()


class Settings(BaseModel):
    environment: str = os.getenv("ENVIRONMENT", "development")
    host: str = os.getenv("HOST", "127.0.0.1")
    port: int = int(os.getenv("PORT", "8000"))
    cors_origins: List[str] = ["http://localhost:5173", "http://127.0.0.1:5173", "http://localhost:3000"]

    # ------------------------------------------------------------------
    # Identification provider
    # ------------------------------------------------------------------
    #: auto | bioclip | imagenet | consensus | dev_mock
    #: ``auto`` prefers BioCLIP + the ImageNet gate, then ImageNet alone, and
    #: otherwise returns model_unavailable. It never falls back to the mock.
    classifier_provider: str = os.getenv("CLASSIFIER_PROVIDER", "auto")

    bioclip_model_path: str = os.getenv(
        "BIOCLIP_MODEL_PATH", str(BASE_DIR / "models" / "bioclip_vit_b16_vision.onnx")
    )
    bioclip_text_embeddings_path: str = os.getenv(
        "BIOCLIP_TEXT_EMBEDDINGS_PATH",
        str(BASE_DIR / "app" / "data" / "bioclip_text_embeddings.npz"),
    )
    imagenet_model_path: str = os.getenv(
        "IMAGENET_MODEL_PATH", str(BASE_DIR / "models" / "mobilenetv2-12.onnx")
    )
    imagenet_labels_path: str = os.getenv(
        "IMAGENET_LABELS_PATH", str(BASE_DIR / "app" / "data" / "imagenet_classes.txt")
    )
    breed_classifier_enabled: bool = os.getenv("BREED_CLASSIFIER_ENABLED", "true").lower() in (
        "1",
        "true",
        "yes",
        "on",
    )
    breed_model_path: str = os.getenv(
        "BREED_MODEL_PATH", str(BASE_DIR / "models" / "cat_breed_vit.onnx")
    )
    breed_labels_path: str = os.getenv(
        "BREED_LABELS_PATH", str(BASE_DIR / "app" / "data" / "cat_breed_labels.json")
    )
    feline_gate_enabled: bool = os.getenv("FELINE_GATE_ENABLED", "true").lower() in (
        "1",
        "true",
        "yes",
        "on",
    )

    # ------------------------------------------------------------------
    # Decision thresholds
    # ------------------------------------------------------------------
    # These are deliberately conservative. They were selected against the
    # 41 reference images in the curated catalog plus dog/crocodile/object
    # negatives; see Documentation/Identification-Model.md. They are
    # *abstention* thresholds for a cosine-similarity ranker, not calibrated
    # probabilities.
    bioclip_min_wild_similarity: float = float(os.getenv("BIOCLIP_MIN_WILD_SIMILARITY", "0.32"))
    bioclip_min_wild_margin: float = float(os.getenv("BIOCLIP_MIN_WILD_MARGIN", "0.030"))
    bioclip_min_domestic_similarity: float = float(
        os.getenv("BIOCLIP_MIN_DOMESTIC_SIMILARITY", "0.30")
    )
    bioclip_min_domestic_margin: float = float(
        os.getenv("BIOCLIP_MIN_DOMESTIC_MARGIN", "0.015")
    )
    feline_margin_threshold: float = float(os.getenv("FELINE_MARGIN_THRESHOLD", "0.04"))
    #: Stopgap abstention floor for dark-coated *Panthera*. When both detection
    #: stages reject, a *P. pardus* / *P. onca* top candidate at or above this
    #: similarity becomes "possible melanistic felid — species withheld" instead
    #: of "no feline detected". This is NOT a species-acceptance threshold and
    #: must stay below ``BIOCLIP_MIN_WILD_SIMILARITY``; it never awards XP.
    bioclip_min_possible_melanistic_similarity: float = float(
        os.getenv("BIOCLIP_MIN_POSSIBLE_MELANISTIC_SIMILARITY", "0.24")
    )

    # Breed estimate thresholds. These apply only after the species pipeline has
    # already accepted a domestic cat. A breed is reported only when the dedicated
    # classifier's top catalogue breed is both confident and clearly separated
    # from the next class; otherwise the breed stays explicitly undetermined.
    # The defaults are deliberately conservative because the source model's
    # softmax scores are not calibrated. Real-photo validation showed that a
    # 0.45 floor asserted too many wrong close-breed matches, while the
    # test-time-augmented scores hold ~87-90% precision at a 0.80 floor and
    # surface more breeds (37% fire rate vs 34%). See
    # Documentation/Breed-Validation.md.
    breed_min_confidence: float = float(os.getenv("BREED_MIN_CONFIDENCE", "0.80"))
    breed_min_margin: float = float(os.getenv("BREED_MIN_MARGIN", "0.10"))
    # Within a confusable group a wider margin is required because colourpoint
    # pairs (Tonkinese/Siamese/Balinese…) share coat features the frozen softmax
    # cannot separate; scores are NOT calibrated probabilities.
    breed_confusable_margin: float = float(os.getenv("BREED_CONFUSABLE_MARGIN", "0.20"))
    # Test-time augmentation for the breed stage: average the classifier's
    # probabilities over the full image, two centre crops, and a flipped copy.
    # The full-image view keeps off-centre cats visible; the crops act as an
    # approximate cat-region zoom. Measured with
    # backend/scripts/validate_breed_coverage.py; see Documentation/Breed-Validation.md.
    breed_tta_enabled: bool = os.getenv("BREED_TTA_ENABLED", "true").lower() in (
        "1",
        "true",
        "yes",
        "on",
    )

    # Dataset review workspace (Phase 4). Images are served only through
    # authenticated routes; paths never reach the browser.
    dataset_root: str = os.getenv(
        "DATASET_ROOT", str(BASE_DIR / "datasets" / "breed-v1")
    )
    # Independent test lockbox used only for read-only coverage reporting.
    breed_test_root: str = os.getenv(
        "BREED_TEST_ROOT", str(BASE_DIR / "datasets" / "breed-v2-test")
    )
    # Shared secret for reviewer sessions. Empty disables login entirely.
    reviewer_session_secret: str = os.getenv("REVIEWER_SESSION_SECRET", "")
    # Comma-separated allow-list of reviewer handles for login.
    reviewer_names: str = os.getenv("REVIEWER_NAMES", "reviewer-a,reviewer-b,reviewer-c")

    # Quality gates. A poor-quality image is allowed to produce an abstention,
    # never a fabricated identification.
    quality_blur_threshold: float = float(os.getenv("QUALITY_BLUR_THRESHOLD", "12.0"))
    quality_brightness_min: float = float(os.getenv("QUALITY_BRIGHTNESS_MIN", "18.0"))
    quality_brightness_max: float = float(os.getenv("QUALITY_BRIGHTNESS_MAX", "238.0"))
    quality_contrast_min: float = float(os.getenv("QUALITY_CONTRAST_MIN", "8.0"))

    max_image_size_mb: int = int(os.getenv("MAX_IMAGE_SIZE_MB", "15"))

    # External Wildlife APIs
    inaturalist_api_base: str = os.getenv("INATURALIST_API_BASE", "https://api.inaturalist.org/v1")
    # Smithsonian Open Access is supplementary; a registered key is recommended
    # for volume, while the public DEMO_KEY fallback keeps light runs keyless.
    smithsonian_api_key: str = os.getenv("SMITHSONIAN_API_KEY", "DEMO_KEY")
    openverse_client_id: str = os.getenv("OPENVERSE_CLIENT_ID", "")
    openverse_client_secret: str = os.getenv("OPENVERSE_CLIENT_SECRET", "")
    request_timeout_seconds: float = 8.0


settings = Settings()
