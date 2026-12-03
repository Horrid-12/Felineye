import asyncio
import io

import numpy as np
import pytest
from fastapi.testclient import TestClient
from PIL import Image

from backend.app.main import app
from backend.app.models.identification import IdentificationStatus
from backend.app.services.identification.base import RawInferenceResult, RawPrediction
from backend.app.services.identification.breed_classifier import (
    BreedClassifier,
    BreedInferenceResult,
    BreedScore,
)
from backend.app.services.identification.dev_provider import DevelopmentMockClassifier
from backend.app.services.identification.pipeline import (
    IdentificationPipeline,
    UnavailableClassifier,
)

client = TestClient(app)


def _generate_image_bytes(color=(160, 120, 70), size=(180, 180)) -> bytes:
    img = Image.new("RGB", size, color=color)
    buf = io.BytesIO()
    img.save(buf, format="JPEG")
    return buf.getvalue()


def _textured_image(size=(160, 160)) -> Image.Image:
    rng = np.random.default_rng(11)
    array = rng.integers(0, 256, size=(size[1], size[0], 3), dtype=np.uint8)
    return Image.fromarray(array, mode="RGB")


class StubBreedClassifier:
    """Deterministic breed estimator injected into the pipeline."""

    is_available = True
    model_info = {
        "name": "stub-breed",
        "version": "test",
        "license": "test",
        "available": True,
    }

    def __init__(self, scores, *, fail=False):
        self.scores = scores
        self.fail = fail

    async def predict(self, image):
        if self.fail:
            raise RuntimeError("stub breed classifier failure")
        return BreedInferenceResult(
            scores=sorted(self.scores, key=lambda item: item.score, reverse=True),
            model_name="stub-breed",
            model_version="test",
            model_license="test",
        )


class StubClassifier:
    """Deterministic provider that lets tests exercise pipeline decisions."""

    def __init__(
        self,
        predictions,
        *,
        feline_detected=True,
        content_conflict=False,
        is_mock=False,
        diagnostics=None,
    ):
        self.predictions = predictions
        self.feline_detected = feline_detected
        self.content_conflict = content_conflict
        self.is_mock = is_mock
        self.diagnostics = diagnostics or {}

    @property
    def is_available(self):
        return True

    @property
    def model_info(self):
        return {
            "name": "stub",
            "version": "test",
            "license": "test",
            "available": True,
        }

    async def predict(self, image):
        return RawInferenceResult(
            predictions=self.predictions,
            feline_detected=self.feline_detected,
            feline_evidence=0.12,
            content_conflict=self.content_conflict,
            score_semantics="test_similarity",
            is_mock=self.is_mock,
            model_name="stub",
            model_version="test",
            model_license="test",
            diagnostics=self.diagnostics,
        )


def _run(
    predictions,
    *,
    image=None,
    feline_detected=True,
    content_conflict=False,
    is_mock=False,
    breed_classifier=None,
    diagnostics=None,
):
    pipe = IdentificationPipeline(
        classifier=StubClassifier(
            predictions,
            feline_detected=feline_detected,
            content_conflict=content_conflict,
            is_mock=is_mock,
            diagnostics=diagnostics,
        ),
        breed_classifier=breed_classifier,
    )
    return asyncio.run(
        pipe.identify(
            image or _textured_image(),
            {"image_fingerprint": "a" * 64, "filename": "fixture.jpg"},
        )
    )


def _pred(species_id, score, label=None):
    return RawPrediction(
        species_id=species_id,
        label=label or species_id,
        score=score,
        is_felid=True,
    )


# 1. Chihuahua with a crocodilian in the background must not become a serval.
def test_chihuahua_and_crocodile_are_not_classified_as_serval():
    result = _run(
        [
            RawPrediction(label="Chihuahua", score=0.35, is_felid=False),
            RawPrediction(label="Crocodile", score=0.30, is_felid=False),
        ],
        feline_detected=False,
    )

    assert result.status == IdentificationStatus.NON_FELINE_DETECTED
    assert result.top_candidate is None
    assert result.candidates == []
    assert result.is_discovery_eligible is False
    assert result.xp_reward == 0
    assert all(
        candidate.species_id != "leptailurus-serval" for candidate in result.candidates
    )


def _melanistic_diagnostics(species_id, score, *, gate_label="mongoose"):
    return {
        "imagenet_gate": {
            "top_label": gate_label,
            "feline_detected": False,
            "feline_probability": 0.005,
        },
        "cat_candidates": [{"species_id": species_id, "score": score}],
    }


def test_possible_melanistic_leopard_abstains_instead_of_non_feline():
    result = _run(
        [_pred("panthera-pardus", 0.27, "Leopard")],
        feline_detected=False,
        diagnostics=_melanistic_diagnostics("panthera-pardus", 0.27),
    )

    assert result.status == IdentificationStatus.UNABLE_TO_IDENTIFY
    assert result.top_candidate is None
    assert result.candidates[0].species_id == "panthera-pardus"
    assert "melanistic" in (result.uncertainty_note or "").lower()
    assert result.is_discovery_eligible is False
    assert result.xp_reward == 0


def test_possible_melanistic_jaguar_abstains_instead_of_non_feline():
    result = _run(
        [_pred("panthera-onca", 0.26, "Jaguar")],
        feline_detected=False,
        diagnostics=_melanistic_diagnostics("panthera-onca", 0.26),
    )

    assert result.status == IdentificationStatus.UNABLE_TO_IDENTIFY
    assert result.top_candidate is None
    assert result.candidates[0].species_id == "panthera-onca"
    assert result.xp_reward == 0


def test_possible_melanistic_rule_does_not_apply_to_other_felids():
    result = _run(
        [_pred("puma-concolor", 0.27, "Cougar")],
        feline_detected=False,
        diagnostics=_melanistic_diagnostics("puma-concolor", 0.27),
    )

    assert result.status == IdentificationStatus.NON_FELINE_DETECTED


def test_possible_melanistic_rule_needs_the_stopgap_similarity():
    result = _run(
        [_pred("panthera-onca", 0.20, "Jaguar")],
        feline_detected=False,
        diagnostics=_melanistic_diagnostics("panthera-onca", 0.20),
    )

    assert result.status == IdentificationStatus.NON_FELINE_DETECTED


def test_possible_melanistic_rule_needs_a_gate_decision():
    result = _run(
        [_pred("panthera-pardus", 0.27, "Leopard")],
        feline_detected=False,
        diagnostics={
            "imagenet_gate": {"available": False},
            "cat_candidates": [{"species_id": "panthera-pardus", "score": 0.27}],
        },
    )

    assert result.status == IdentificationStatus.NON_FELINE_DETECTED


# 2. A Ragdoll must not become a margay.
def test_ragdoll_is_domestic_cat_not_margay():
    result = _run(
        [
            _pred("felis-catus", 0.36, "Domestic Cat"),
            _pred("leopardus-wiedii", 0.24, "Margay"),
        ]
    )

    assert result.status == IdentificationStatus.IDENTIFIED_DOMESTIC_CAT
    assert result.top_candidate is not None
    assert result.top_candidate.species_id == "felis-catus"
    assert result.top_candidate.category == "domestic_species"
    assert all(candidate.species_id != "leopardus-wiedii" for candidate in result.candidates[:1])
    assert result.is_discovery_eligible is True


# 3. A tiger must return a tiger candidate when the real model supports it.
def test_tiger_returns_tiger_candidate():
    result = _run(
        [
            _pred("panthera-tigris", 0.365, "Tiger"),
            _pred("felis-chaus", 0.27, "Jungle Cat"),
        ]
    )

    assert result.status == IdentificationStatus.IDENTIFIED_WILD_SPECIES
    assert result.top_candidate is not None
    assert result.top_candidate.species_id == "panthera-tigris"
    assert result.top_candidate.category == "wild_species"
    assert result.is_discovery_eligible is True
    assert result.xp_reward == 350


# 4. A domestic cat with uncertain breed may resolve to the domestic species but
#    must not force a breed.
def test_domestic_cat_uncertain_breed_does_not_force_breed():
    result = _run(
        [
            _pred("ragdoll", 0.40, "Ragdoll"),
            _pred("persian", 0.20, "Persian"),
            _pred("panthera-leo", 0.10, "Lion"),
        ]
    )

    assert result.status == IdentificationStatus.IDENTIFIED_DOMESTIC_CAT
    assert result.top_candidate is not None
    assert result.top_candidate.species_id == "felis-catus"
    assert result.top_candidate.category == "domestic_species"
    assert all(candidate.category != "domestic_breed" for candidate in result.candidates)
    assert "breed" in (result.uncertainty_note or "").lower()


def test_domestic_cat_close_to_small_wildcat_abstains():
    result = _run(
        [
            _pred("felis-catus", 0.34, "Domestic Cat"),
            _pred("felis-nigripes", 0.335, "Black-footed Cat"),
        ]
    )

    assert result.status == IdentificationStatus.UNABLE_TO_IDENTIFY
    assert result.top_candidate is None
    assert result.is_discovery_eligible is False


# 5. A non-feline image must not unlock a feline discovery.
def test_non_feline_image_never_unlocks_discovery():
    result = _run(
        [RawPrediction(label="Landscape", score=0.8, is_felid=False)],
        feline_detected=False,
    )

    assert result.status == IdentificationStatus.NON_FELINE_DETECTED
    assert result.is_discovery_eligible is False
    assert result.xp_reward == 0
    assert result.candidates == []


# 6. Invalid, corrupted, or unsupported images are rejected before inference.
def test_invalid_image_is_rejected():
    response = client.post(
        "/api/identify",
        files={"file": ("corrupt.jpg", b"this is not an image", "image/jpeg")},
    )
    assert response.status_code == 400
    assert "corrupt" in response.json()["detail"].lower()


def test_non_image_mimetype_is_rejected():
    response = client.post(
        "/api/identify",
        files={"file": ("notes.txt", b"plain text", "text/plain")},
    )
    assert response.status_code == 415


# 7. A low-quality or ambiguous feline image is allowed to abstain.
def test_low_quality_feline_image_abstains():
    pipe = IdentificationPipeline(
        classifier=StubClassifier([_pred("panthera-tigris", 0.365, "Tiger")])
    )
    solid = Image.new("RGB", (180, 180), color=(120, 120, 120))
    result = asyncio.run(
        pipe.identify(solid, {"image_fingerprint": "b" * 64, "filename": "blur.jpg"})
    )

    assert result.status == IdentificationStatus.UNABLE_TO_IDENTIFY
    assert result.top_candidate is None
    assert result.is_discovery_eligible is False
    assert result.quality["low_quality"] is True


def test_ambiguous_top_two_candidates_abstain():
    result = _run(
        [
            _pred("panthera-pardus", 0.34, "Leopard"),
            _pred("panthera-onca", 0.338, "Jaguar"),
        ]
    )

    assert result.status == IdentificationStatus.UNABLE_TO_IDENTIFY
    assert result.top_candidate is None
    assert len(result.candidates) >= 2


# 8. An unavailable model must not trigger fake predictions or XP.
def test_unavailable_model_returns_explicit_state_without_predictions():
    pipe = IdentificationPipeline(classifier=UnavailableClassifier("model weights missing"))
    result = asyncio.run(
        pipe.identify(_textured_image(), {"image_fingerprint": "c" * 64})
    )

    assert result.status == IdentificationStatus.MODEL_UNAVAILABLE
    assert result.top_candidate is None
    assert result.candidates == []
    assert result.is_mock is False
    assert result.is_discovery_eligible is False
    assert result.xp_reward == 0
    assert "weights missing" in (result.uncertainty_note or "")


# 9. Repeated submissions must not duplicate discovery rewards.
def test_repeated_submission_is_not_eligible_twice_on_the_server_contract():
    result_one = _run([_pred("panthera-tigris", 0.365, "Tiger")])
    result_two = _run([_pred("panthera-tigris", 0.365, "Tiger")])

    assert result_one.image_fingerprint == result_two.image_fingerprint
    assert result_one.is_discovery_eligible is True
    # The server describes eligibility; the client store is idempotent by species
    # and image fingerprint (covered by the frontend storage test).
    assert result_two.xp_reward == result_one.xp_reward


# 10. Simulated development predictions are labelled and isolated.
def test_development_simulation_is_labeled_and_never_eligible():
    mock = DevelopmentMockClassifier(
        species_ids=["panthera-tigris", "felis-catus", "panthera-leo"]
    )
    pipe = IdentificationPipeline(classifier=mock)
    result = asyncio.run(
        pipe.identify(_textured_image(), {"image_fingerprint": "d" * 64})
    )

    assert result.status == IdentificationStatus.DEVELOPMENT_SIMULATION
    assert result.is_mock is True
    assert result.is_discovery_eligible is False
    assert result.xp_reward == 0
    assert "simulation" in result.model_name.lower()


def test_content_conflict_abstains_instead_of_forcing_species():
    result = _run(
        [_pred("panthera-tigris", 0.365, "Tiger")],
        content_conflict=True,
    )

    assert result.status == IdentificationStatus.UNABLE_TO_IDENTIFY
    assert result.top_candidate is None
    assert result.is_discovery_eligible is False
    assert "disagree" in (result.uncertainty_note or "").lower()


# ---------------------------------------------------------------------------
# Breed estimate stage
#
# Breed estimation is a separate, optional stage that runs only after a
# domestic cat has been accepted at species level. These tests pin the honesty
# rules: no nearest-neighbour fallback, no species override, no XP change.
# ---------------------------------------------------------------------------

DOMESTIC_PREDICTIONS = [
    _pred("felis-catus", 0.36, "Domestic Cat"),
    _pred("leopardus-wiedii", 0.24, "Margay"),
]


def _breed(label, score, breed_id, kind="breed"):
    return BreedScore(label=label, score=score, breed_id=breed_id, kind=kind)


def test_breed_tta_views_include_full_image_and_centre_crops():
    image = _textured_image(size=(200, 160))

    views = BreedClassifier._views(image, tta_enabled=True)
    names = [name for name, _view in views]
    assert names == ["full", "center_075", "center_050", "flip_full"]
    size_by_name = {name: view.size for name, view in views}
    assert size_by_name["full"] == (200, 160)
    # Centre crops are square, scaled from the shortest side.
    assert size_by_name["center_075"] == (120, 120)
    assert size_by_name["center_050"] == (80, 80)
    assert size_by_name["flip_full"] == (200, 160)

    # Without TTA only the full-image view is scored.
    views_off = BreedClassifier._views(image, tta_enabled=False)
    assert [name for name, _view in views_off] == ["full"]


def test_confident_catalogue_breed_is_reported_as_a_closest_match():
    result = _run(
        DOMESTIC_PREDICTIONS,
        breed_classifier=StubBreedClassifier(
            [
                _breed("Ragdoll", 0.92, "ragdoll"),
                _breed("Birman", 0.15, "birman"),
                _breed("Siamese", 0.03, "siamese"),
            ]
        ),
    )

    assert result.status == IdentificationStatus.IDENTIFIED_DOMESTIC_CAT
    assert result.breed is not None
    assert result.breed.breed_id == "ragdoll"
    assert result.breed.category == "domestic_breed"
    assert result.breed.is_estimate is True
    assert result.breed.score_percentage == 92
    assert [candidate.breed_id for candidate in result.breed_candidates][:2] == [
        "ragdoll",
        "birman",
    ]
    assert "closest visual match" in (result.breed_note or "").lower()
    assert "not pedigree verification" in (result.breed_note or "").lower()


def test_british_shorthair_is_reported_when_confident():
    result = _run(
        DOMESTIC_PREDICTIONS,
        breed_classifier=StubBreedClassifier(
            [
                _breed("British Shorthair", 0.97, "british-shorthair"),
                _breed("Russian Blue", 0.01, "russian-blue"),
            ]
        ),
    )

    assert result.status == IdentificationStatus.IDENTIFIED_DOMESTIC_CAT
    assert result.breed is not None
    assert result.breed.breed_id == "british-shorthair"
    assert result.breed.common_name == "British Shorthair"
    assert result.xp_reward == 50
    assert result.is_discovery_eligible is True


def test_low_confidence_breed_is_not_asserted():
    result = _run(
        DOMESTIC_PREDICTIONS,
        breed_classifier=StubBreedClassifier(
            [
                _breed("Ragdoll", 0.20, "ragdoll"),
                _breed("Birman", 0.05, "birman"),
            ]
        ),
    )

    assert result.status == IdentificationStatus.IDENTIFIED_DOMESTIC_CAT
    assert result.breed is None
    assert "threshold" in (result.breed_note or "").lower()
    # The domestic-cat species result and its XP are unaffected.
    assert result.top_candidate is not None
    assert result.top_candidate.species_id == "felis-catus"
    assert result.xp_reward == 50
    assert result.is_discovery_eligible is True


def test_close_breed_margin_is_not_asserted():
    result = _run(
        DOMESTIC_PREDICTIONS,
        breed_classifier=StubBreedClassifier(
            [
                _breed("Ragdoll", 0.95, "ragdoll"),
                _breed("Birman", 0.90, "birman"),
            ]
        ),
    )

    assert result.breed is None
    assert "too close" in (result.breed_note or "").lower()


def test_breed_below_080_confidence_is_listed_but_not_asserted():
    """The 0.80 floor (with TTA) was chosen from real-photo validation.

    A 0.78 Ragdoll is below the shipped floor; it must stay visible as a
    candidate without being presented as the breed.
    """

    result = _run(
        DOMESTIC_PREDICTIONS,
        breed_classifier=StubBreedClassifier(
            [
                _breed("Ragdoll", 0.78, "ragdoll"),
                _breed("Birman", 0.15, "birman"),
            ]
        ),
    )

    assert result.status == IdentificationStatus.IDENTIFIED_DOMESTIC_CAT
    assert result.breed is None
    assert "threshold" in (result.breed_note or "").lower()
    assert [candidate.breed_id for candidate in result.breed_candidates] == [
        "ragdoll",
        "birman",
    ]
    assert result.xp_reward == 50
    assert result.is_discovery_eligible is True


def test_generic_coat_class_abstains_instead_of_nearest_breed():
    result = _run(
        DOMESTIC_PREDICTIONS,
        breed_classifier=StubBreedClassifier(
            [
                _breed("Calico", 0.90, None, kind="generic"),
                _breed("Manx", 0.05, "manx"),
            ]
        ),
    )

    assert result.breed is None
    assert "general domestic-cat class" in (result.breed_note or "").lower()


def test_breed_outside_catalogue_abstains_instead_of_nearest_breed():
    result = _run(
        DOMESTIC_PREDICTIONS,
        breed_classifier=StubBreedClassifier(
            [
                _breed("Exotic Shorthair", 0.90, None, kind="unmapped"),
                _breed("Persian", 0.05, "persian"),
            ]
        ),
    )

    assert result.breed is None
    assert "not in the curated" in (result.breed_note or "").lower()


def test_wild_species_never_receives_a_breed_estimate():
    result = _run(
        [
            _pred("panthera-tigris", 0.365, "Tiger"),
            _pred("felis-chaus", 0.27, "Jungle Cat"),
        ],
        breed_classifier=StubBreedClassifier(
            [_breed("Ragdoll", 0.99, "ragdoll")]
        ),
    )

    assert result.status == IdentificationStatus.IDENTIFIED_WILD_SPECIES
    assert result.breed is None
    assert result.breed_candidates == []
    assert result.breed_note is None
    assert result.xp_reward == 350


def test_breed_estimate_never_changes_xp_or_eligibility():
    without_breed = _run(DOMESTIC_PREDICTIONS)
    with_breed = _run(
        DOMESTIC_PREDICTIONS,
        breed_classifier=StubBreedClassifier(
            [_breed("Ragdoll", 0.92, "ragdoll")]
        ),
    )

    assert with_breed.breed is not None
    assert without_breed.breed is None
    assert with_breed.status == without_breed.status
    assert with_breed.xp_reward == without_breed.xp_reward == 50
    assert (
        with_breed.is_discovery_eligible == without_breed.is_discovery_eligible is True
    )


def test_missing_breed_classifier_keeps_domestic_result_and_explains():
    result = _run(DOMESTIC_PREDICTIONS, breed_classifier=None)

    assert result.status == IdentificationStatus.IDENTIFIED_DOMESTIC_CAT
    assert result.breed is None
    assert "not installed" in (result.breed_note or "").lower()
    assert result.xp_reward == 50


def test_breed_classifier_failure_never_breaks_species_result():
    result = _run(
        DOMESTIC_PREDICTIONS,
        breed_classifier=StubBreedClassifier([], fail=True),
    )

    assert result.status == IdentificationStatus.IDENTIFIED_DOMESTIC_CAT
    assert result.top_candidate is not None
    assert result.top_candidate.species_id == "felis-catus"
    assert result.breed is None
    assert "failed" in (result.breed_note or "").lower()
    assert result.xp_reward == 50
    assert result.is_discovery_eligible is True


def test_pipeline_unexpected_exception_returns_sanitized_500(monkeypatch):
    async def mock_fail(*args, **kwargs):
        raise RuntimeError("Secret internal database / path failure: /secret/disk/path")

    monkeypatch.setattr(
        "backend.app.routes.identify.pipeline.identify",
        mock_fail,
    )
    img_bytes = _generate_image_bytes()
    response = client.post(
        "/api/identify",
        files={"file": ("cat.jpg", img_bytes, "image/jpeg")},
    )
    assert response.status_code == 500
    detail = response.json()["detail"]
    assert "internal server error" in detail.lower()
    assert "/secret/disk/path" not in detail
    assert "Secret internal database" not in detail


def test_gate_domestic_cat_promotes_felis_catus_over_wildcat():
    # When ImageNet gate confirms a domestic cat (e.g. Persian cat) and BioCLIP
    # zero-shot score places a small wildcat slightly higher, felis-catus is elevated
    # to candidate #1 and identified as a domestic cat.
    gate_diag = {
        "feline_detected": True,
        "feline_probability": 0.94,
        "top_label": "Persian cat",
        "top_probability": 0.87,
        "predictions": [
            {"species_id": "felis-catus", "label": "Persian cat", "score": 0.87},
            {"species_id": "felis-catus", "label": "Siamese cat", "score": 0.06},
        ],
    }
    result = _run(
        [
            _pred("felis-nigripes", 0.245),
            _pred("felis-catus", 0.214),
        ],
        diagnostics={"imagenet_gate": gate_diag},
    )

    assert result.status == IdentificationStatus.IDENTIFIED_DOMESTIC_CAT
    assert result.top_candidate is not None
    assert result.top_candidate.species_id == "felis-catus"
    assert result.top_candidate.category == "domestic_species"
    assert result.is_discovery_eligible is True
    assert result.xp_reward == 50
    # Second candidate remains Black-footed Cat for comparison
    assert len(result.candidates) >= 2
    assert result.candidates[1].species_id == "felis-nigripes"


def test_gate_domestic_confirmation_relaxes_confusable_wildcat_penalty():
    # When ImageNet gate confirms tabby domestic cat, a margin of 0.02 over
    # European wildcat (which would be withheld under the strict +0.015 confusable
    # margin when unconfirmed) is accepted.
    gate_diag = {
        "feline_detected": True,
        "feline_probability": 0.92,
        "top_label": "tabby",
        "top_probability": 0.85,
        "predictions": [
            {"species_id": "felis-catus", "label": "tabby", "score": 0.85},
        ],
    }
    result = _run(
        [
            _pred("felis-catus", 0.28),
            _pred("felis-silvestris", 0.26),  # margin = 0.02
        ],
        diagnostics={"imagenet_gate": gate_diag},
    )

    assert result.status == IdentificationStatus.IDENTIFIED_DOMESTIC_CAT
    assert result.top_candidate is not None
    assert result.top_candidate.species_id == "felis-catus"



