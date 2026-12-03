from __future__ import annotations

import logging
import time
from typing import Any, Dict, List, Optional

from PIL import Image

from ...config import settings
from ...models.identification import (
    BreedPrediction,
    CandidatePrediction,
    IdentificationResult,
    IdentificationStatus,
)
from ..species_service import species_service
from .base import BaseClassifier, RawInferenceResult, RawPrediction
from .bioclip_classifier import MODEL_SETUP_HINT, BioClipClassifier
from .breed_classifier import BreedClassifier, BreedInferenceResult
from .dev_provider import DevelopmentMockClassifier
from .imagenet_gate import DOMESTIC_IMAGENET_LABELS, ImageNetFelineGate
from .policy import (
    DOMESTIC_SPECIES_ID,
    LYNX_SPECIES_IDS,
    confusable_group_for,
    decide_breed,
    decide_status,
)
from .quality import assess_image_quality

logger = logging.getLogger(__name__)

#: Species whose melanistic morph is called a "black panther". A dark coat is a
#: variant, not a taxon; this set only decides whether to abstain instead of
#: declaring "no feline" when both detectors are weak.
MELANISTIC_PANTHERA_SPECIES = {"panthera-pardus", "panthera-onca"}


def _possible_melanistic_felid(raw_result: RawInferenceResult) -> bool:
    """True when a dark-coated *Panthera* is plausible but unconfirmed.

    Requires the ImageNet gate to have run and rejected the image, plus a
    *P. pardus* / *P. onca* top BioCLIP candidate above the stopgap floor. This
    never asserts a species; the caller returns an abstention without XP.
    """
    diagnostics = raw_result.diagnostics or {}
    gate = diagnostics.get("imagenet_gate") or {}
    if not gate.get("top_label"):
        return False
    cat_candidates = diagnostics.get("cat_candidates") or []
    if not cat_candidates:
        return False
    top = cat_candidates[0]
    if top.get("species_id") not in MELANISTIC_PANTHERA_SPECIES:
        return False
    try:
        similarity = float(top.get("score") or 0.0)
    except (TypeError, ValueError):
        return False
    return similarity >= settings.bioclip_min_possible_melanistic_similarity


class UnavailableClassifier(BaseClassifier):
    """Explicit unavailable state. Never fabricates predictions."""

    model_name = "No real identification model installed"
    model_version = "unavailable"
    model_license = ""

    def __init__(self, reason: str):
        self.reason = reason

    @property
    def is_available(self) -> bool:
        return False

    @property
    def model_info(self) -> Dict[str, Any]:
        return {
            "name": self.model_name,
            "version": self.model_version,
            "license": self.model_license,
            "available": False,
            "error": self.reason,
        }

    async def predict(self, image: Image.Image) -> RawInferenceResult:
        raise RuntimeError(self.reason)


class ImageNetOnlyClassifier(BaseClassifier):
    """Fallback real provider with the small ImageNet gate.

    It can recognise domestic cats and the big cats present in ImageNet, and it
    is honest about the rest. BioCLIP is preferred whenever installed.
    """

    def __init__(self, gate: ImageNetFelineGate):
        self.gate = gate
        self.model_name = "MobileNetV2-12 ImageNet classifier"
        self.model_version = gate.model_version
        self.model_license = gate.model_license

    @property
    def is_available(self) -> bool:
        return self.gate.is_available

    @property
    def model_info(self) -> Dict[str, Any]:
        info = self.gate.model_info
        info["fallback"] = True
        info["limitations"] = (
            "ImageNet only covers domestic cats and a small set of big cats; "
            "small wildcats are not supported."
        )
        return info

    async def predict(self, image: Image.Image) -> RawInferenceResult:
        gate_result = await self.gate.predict(image)
        predictions: List[RawPrediction] = []
        for prediction in gate_result.predictions:
            if prediction.model_label == "lynx":
                # ImageNet's lynx class is genus-level. Expand it to the catalog
                # species so the policy can abstain transparently.
                for species_id in sorted(LYNX_SPECIES_IDS):
                    predictions.append(
                        RawPrediction(
                            species_id=species_id,
                            label="Lynx species complex",
                            score=prediction.score,
                            is_felid=True,
                            model_label="lynx",
                            rationale=(
                                "ImageNet 'lynx' is a genus-level class; it cannot "
                                "separate Eurasian lynx, Canada lynx, Iberian lynx, or bobcat."
                            ),
                        )
                    )
                continue
            if prediction.species_id:
                predictions.append(prediction)

        notes = [
            "ImageNet softmax scores are class probabilities for 1000 generic classes, "
            "not calibrated feline species probabilities.",
            "Only domestic cats and ImageNet big-cat classes are supported by this fallback.",
        ]
        notes.extend(gate_result.notes)
        return RawInferenceResult(
            predictions=sorted(predictions, key=lambda p: p.score, reverse=True),
            feline_detected=gate_result.feline_detected,
            feline_evidence=gate_result.feline_evidence,
            non_feline_label=gate_result.non_feline_label,
            non_feline_score=gate_result.non_feline_probability,
            score_semantics="imagenet_softmax_class_score",
            is_mock=False,
            model_name=self.model_name,
            model_version=self.model_version,
            model_license=self.model_license,
            notes=notes,
            diagnostics={"imagenet_gate": gate_result.model_dump()},
        )


class IdentificationPipeline:
    def __init__(
        self,
        classifier: Optional[BaseClassifier] = None,
        breed_classifier: Optional[BreedClassifier] = None,
    ):
        self._classifier: BaseClassifier = UnavailableClassifier("not initialised")
        self._breed_classifier: Optional[BreedClassifier] = None
        self._provider_kind = "unavailable"
        self._init_note: Optional[str] = None
        if classifier is not None:
            # Test/integration seam: inject a provider without loading real
            # weights. Production always goes through _initialize_provider().
            self._classifier = classifier
            self._provider_kind = "injected"
            self._breed_classifier = breed_classifier
        else:
            self._initialize_provider()

    # ------------------------------------------------------------------
    # Provider selection
    # ------------------------------------------------------------------
    def _initialize_provider(self) -> None:
        self._select_provider()
        self._load_breed_classifier()

    def _select_provider(self) -> None:
        preference = (settings.classifier_provider or "auto").strip().lower()
        if preference not in {"auto", "bioclip", "imagenet", "consensus", "dev_mock"}:
            self._classifier = UnavailableClassifier(
                f"Unknown CLASSIFIER_PROVIDER='{settings.classifier_provider}'. "
                "Use auto, bioclip, imagenet, consensus, or dev_mock."
            )
            self._provider_kind = "unavailable"
            return

        if preference == "dev_mock":
            species_ids = [record["id"] for record in species_service._species_list]
            self._classifier = DevelopmentMockClassifier(species_ids=species_ids)
            self._provider_kind = "development_mock"
            self._init_note = (
                "Development simulation is explicitly enabled. It is non-production "
                "and can never award discovery XP."
            )
            logger.warning(self._init_note)
            return

        gate: Optional[ImageNetFelineGate] = None
        if settings.feline_gate_enabled:
            gate = ImageNetFelineGate(
                settings.imagenet_model_path, settings.imagenet_labels_path
            )
            if not gate.is_available:
                logger.info("ImageNet feline gate unavailable: %s", gate.load_error)
                gate = None

        if preference in {"auto", "bioclip", "consensus"}:
            bioclip = BioClipClassifier(
                settings.bioclip_model_path,
                settings.bioclip_text_embeddings_path,
                gate=gate,
            )
            if bioclip.is_available:
                self._classifier = bioclip
                self._provider_kind = "bioclip"
                if gate is None and preference == "consensus":
                    # BioCLIP-only consensus is not a consensus. Keep the
                    # provider honest instead of pretending.
                    self._classifier = UnavailableClassifier(
                        "CLASSIFIER_PROVIDER=consensus requires both BioCLIP and the "
                        f"ImageNet gate. {MODEL_SETUP_HINT}"
                    )
                    self._provider_kind = "unavailable"
                return
            if preference in {"bioclip", "consensus"}:
                self._classifier = UnavailableClassifier(
                    f"{bioclip.load_error or 'BioCLIP is unavailable'}. {MODEL_SETUP_HINT}"
                )
                self._provider_kind = "unavailable"
                return
            logger.info("BioCLIP unavailable: %s", bioclip.load_error)

        if preference in {"auto", "imagenet"}:
            if gate is None:
                gate = ImageNetFelineGate(
                    settings.imagenet_model_path, settings.imagenet_labels_path
                )
            if gate.is_available:
                self._classifier = ImageNetOnlyClassifier(gate)
                self._provider_kind = "imagenet"
                logger.warning(
                    "Using ImageNet-only fallback. Small wildcats are not supported."
                )
                return
            if preference == "imagenet":
                self._classifier = UnavailableClassifier(
                    f"{gate.load_error or 'ImageNet model is unavailable'}. {MODEL_SETUP_HINT}"
                )
                self._provider_kind = "unavailable"
                return

        self._classifier = UnavailableClassifier(
            "No real identification model is installed. "
            f"{MODEL_SETUP_HINT}"
        )
        self._provider_kind = "unavailable"

    def _load_breed_classifier(self) -> None:
        """Load the breed estimator only when a real species provider is active.

        The breed model is optional: a missing or broken breed model must never
        take down species identification. Development simulation never loads it,
        because simulated ranks must not be mixed with a real breed model.
        """
        if not settings.breed_classifier_enabled:
            logger.info("Breed classifier disabled by configuration.")
            return
        if self.is_mock_active or not self.is_ready:
            return

        breed = BreedClassifier(
            settings.breed_model_path,
            settings.breed_labels_path,
            tta_enabled=settings.breed_tta_enabled,
        )
        if breed.is_available:
            self._breed_classifier = breed
        else:
            logger.info("Breed classifier unavailable: %s", breed.load_error)

    # ------------------------------------------------------------------
    # Provider diagnostics
    # ------------------------------------------------------------------
    @property
    def active_provider_name(self) -> str:
        return self._classifier.model_name

    @property
    def is_mock_active(self) -> bool:
        return isinstance(self._classifier, DevelopmentMockClassifier)

    @property
    def is_ready(self) -> bool:
        return bool(self._classifier.is_available)

    @property
    def provider_kind(self) -> str:
        return self._provider_kind

    @property
    def model_info(self) -> Dict[str, Any]:
        info = self._classifier.model_info
        info["provider_kind"] = self._provider_kind
        info["init_note"] = self._init_note
        info["breed_classifier"] = (
            self._breed_classifier.model_info if self._breed_classifier else None
        )
        return info

    @property
    def capabilities(self) -> Dict[str, Any]:
        # Derive from the active classifier rather than the selection label so
        # an injected provider (tests, integrations) reports the truth too.
        is_bioclip = isinstance(self._classifier, BioClipClassifier)
        is_imagenet = isinstance(self._classifier, ImageNetOnlyClassifier)
        gate_installed = is_imagenet or bool(
            is_bioclip and getattr(self._classifier, "gate", None) is not None
            and self._classifier.gate.is_available  # type: ignore[union-attr]
        )
        breed_available = bool(
            self._breed_classifier and self._breed_classifier.is_available
        )
        return {
            "supports_wild_species": is_bioclip,
            "supports_domestic_cat": is_bioclip or is_imagenet,
            "supports_domestic_breed": breed_available,
            "breed_estimate_only": True,
            "supported_breeds": (
                len(self._breed_classifier.supported_breeds)
                if breed_available
                else 0
            ),
            "supports_hybrids": False,
            "non_feline_gate": "imagenet" if gate_installed else None,
            "discovery_eligible": not self.is_mock_active and self.is_ready,
            "score_semantics": getattr(
                self._classifier, "score_semantics", "model_score_not_calibrated"
            ),
        }

    # ------------------------------------------------------------------
    # Identification
    # ------------------------------------------------------------------
    def _enrich_candidates(
        self, raw_result: RawInferenceResult
    ) -> List[CandidatePrediction]:
        by_species: Dict[str, CandidatePrediction] = {}
        for prediction in raw_result.predictions:
            if not prediction.species_id:
                continue
            record = species_service.get_taxon_record(prediction.species_id)
            if not record:
                continue
            if record.get("category") == "hybrid":
                continue

            raw_category = record.get("category", "wild_species")
            species_id = record["id"]
            category = raw_category
            rationale = prediction.rationale

            # Breed calls are downgraded to the domestic species. A single
            # photograph cannot establish breed ancestry with this model.
            if raw_category == "domestic_breed":
                domestic = species_service.get_by_slug(DOMESTIC_SPECIES_ID)
                if not domestic:
                    continue
                species_id = domestic.id
                category = "domestic_species"
                rationale = (
                    "A breed-level visual cue was noted, but breed identity is not "
                    "asserted from a single photograph. Reported as the domestic cat "
                    "(Felis catus) at species level."
                )
                record = species_service.get_taxon_record(DOMESTIC_SPECIES_ID) or record

            conservation_status = record.get("conservation_status") or (
                "DOMESTIC" if category == "domestic_species" else "UNKNOWN"
            )
            candidate = CandidatePrediction(
                species_id=species_id,
                common_name=record["common_name"],
                scientific_name=record["scientific_name"],
                confidence_score=min(max(float(prediction.score), 0.0), 1.0),
                score_percentage=int(round(min(max(float(prediction.score), 0.0), 1.0) * 100)),
                is_wild=record.get("is_wild", category == "wild_species"),
                conservation_status=conservation_status,
                thumbnail_url=record.get("thumbnail_url") or record.get("image_url") or "",
                category=category,
                rationale=rationale,
                xp_reward=int(record.get("xp_reward", 0)),
                score_semantics=raw_result.score_semantics,
                model_label=prediction.model_label or prediction.label,
            )

            existing = by_species.get(species_id)
            if existing is None or candidate.confidence_score > existing.confidence_score:
                by_species[species_id] = candidate

        # When the independent ImageNet gate specifically identifies a domestic cat class
        # (tabby, tiger cat, Persian cat, Siamese cat, Egyptian cat), elevate Felis catus
        # above wild species so small-wildcat prompt ambiguities do not overshadow it.
        gate_diag = raw_result.diagnostics.get("imagenet_gate") or {}
        is_gate_domestic = (
            gate_diag.get("feline_detected", False)
            and (
                gate_diag.get("top_label") in DOMESTIC_IMAGENET_LABELS
                or (
                    gate_diag.get("feline_probability", 0.0) >= 0.40
                    and any(
                        p.get("label") in DOMESTIC_IMAGENET_LABELS and p.get("score", 0.0) >= 0.20
                        for p in gate_diag.get("predictions", [])
                    )
                )
            )
        )

        if is_gate_domestic:
            if DOMESTIC_SPECIES_ID not in by_species:
                domestic_rec = species_service.get_taxon_record(DOMESTIC_SPECIES_ID)
                if domestic_rec:
                    by_species[DOMESTIC_SPECIES_ID] = CandidatePrediction(
                        species_id=DOMESTIC_SPECIES_ID,
                        common_name=domestic_rec["common_name"],
                        scientific_name=domestic_rec["scientific_name"],
                        confidence_score=0.28,
                        score_percentage=28,
                        is_wild=False,
                        conservation_status="DOMESTIC",
                        thumbnail_url=domestic_rec.get("thumbnail_url") or domestic_rec.get("image_url") or "",
                        category="domestic_species",
                        rationale=(
                            "Identified as domestic cat (Felis catus), supported by independent "
                            f"ImageNet domestic-cat classification ({gate_diag.get('top_label')})."
                        ),
                        xp_reward=int(domestic_rec.get("xp_reward", 50)),
                        score_semantics=raw_result.score_semantics,
                        model_label=gate_diag.get("top_label") or "domestic cat",
                    )
            catus_cand = by_species.get(DOMESTIC_SPECIES_ID)
            if catus_cand:
                top_wild_score = max(
                    (
                        candidate.confidence_score
                        for candidate in by_species.values()
                        if candidate.species_id != DOMESTIC_SPECIES_ID
                    ),
                    default=0.0,
                )
                catus_cand.confidence_score = max(
                    catus_cand.confidence_score,
                    top_wild_score + 0.02,
                    0.28,
                )
                catus_cand.score_percentage = int(round(catus_cand.confidence_score * 100))
                if gate_diag.get("top_label"):
                    catus_cand.rationale = (
                        "Identified as domestic cat (Felis catus), supported by independent "
                        f"ImageNet domestic-cat classification ({gate_diag.get('top_label')})."
                    )

        return sorted(
            by_species.values(),
            key=lambda candidate: candidate.confidence_score,
            reverse=True,
        )

    @staticmethod
    def _quality_note(quality: Dict[str, Any]) -> str:
        flags = ", ".join(quality.get("flags", [])) or "unspecified degradation"
        return (
            "Image quality is too low for a reliable species call "
            f"({flags}). The model was allowed to abstain instead of guessing."
        )

    def _enrich_breed_candidates(
        self, raw_result: BreedInferenceResult
    ) -> List[BreedPrediction]:
        candidates: List[BreedPrediction] = []
        seen: set[str] = set()
        for score in raw_result.scores:
            if score.kind != "breed" or not score.breed_id:
                continue
            if score.breed_id in seen:
                continue
            record = species_service.get_breed_by_slug(score.breed_id)
            if not record:
                continue
            seen.add(score.breed_id)
            confidence = min(max(float(score.score), 0.0), 1.0)
            candidates.append(
                BreedPrediction(
                    breed_id=record.id,
                    common_name=record.common_name,
                    scientific_name=record.scientific_name or "Felis catus",
                    confidence_score=confidence,
                    score_percentage=int(round(confidence * 100)),
                    thumbnail_url=record.thumbnail_url or record.image_url or "",
                    rationale=(
                        f"Breed-classifier softmax score for '{score.label}'. "
                        "Visual similarity only; not pedigree verification."
                    ),
                    score_semantics=raw_result.score_semantics,
                    model_label=score.label,
                )
            )
            if len(candidates) >= 3:
                break
        return candidates

    async def identify(
        self, image: Image.Image, image_metadata: Dict[str, Any]
    ) -> IdentificationResult:
        start_time = time.perf_counter()
        quality = assess_image_quality(image)
        metadata = dict(image_metadata or {})
        metadata["quality"] = quality

        if not self._classifier.is_available:
            elapsed_ms = round((time.perf_counter() - start_time) * 1000, 2)
            reason = self._classifier.model_info.get("error") or "No real model is available."
            return IdentificationResult(
                status=IdentificationStatus.MODEL_UNAVAILABLE,
                model_name=self._classifier.model_name,
                model_version=self._classifier.model_version,
                model_license=self._classifier.model_license,
                model_setup_hint=MODEL_SETUP_HINT,
                uncertainty_note=reason,
                processing_time_ms=elapsed_ms,
                image_metadata=metadata,
                quality=quality,
                disclaimer=(
                    "No identification was performed. Felineye does not fall back to fake "
                    "predictions when the real model is unavailable."
                ),
            )

        try:
            raw_result = await self._classifier.predict(image)
        except Exception as exc:
            logger.error("Classifier execution error: %s", exc, exc_info=True)
            elapsed_ms = round((time.perf_counter() - start_time) * 1000, 2)
            return IdentificationResult(
                status=IdentificationStatus.PROCESSING_ERROR,
                model_name=self._classifier.model_name,
                model_version=self._classifier.model_version,
                model_license=self._classifier.model_license,
                uncertainty_note=(
                    "The inference provider encountered an unexpected execution error. "
                    "No prediction or discovery XP was produced."
                ),
                processing_time_ms=elapsed_ms,
                image_metadata=metadata,
                quality=quality,
            )

        candidates = self._enrich_candidates(raw_result)
        common = dict(
            score_semantics=raw_result.score_semantics,
            is_mock=raw_result.is_mock,
            model_name=raw_result.model_name,
            model_version=raw_result.model_version,
            model_license=raw_result.model_license,
            feline_evidence=raw_result.feline_evidence,
            feline_gate=raw_result.diagnostics.get("imagenet_gate"),
            is_calibrated=False,
            entropy=None,
            image_metadata=metadata,
            quality=quality,
        )

        # Content conflict or a genuine non-feline result never produces a
        # discovery, even if a low-ranked cat class exists.
        if raw_result.content_conflict:
            elapsed_ms = round((time.perf_counter() - start_time) * 1000, 2)
            return IdentificationResult(
                status=IdentificationStatus.UNABLE_TO_IDENTIFY,
                candidates=candidates[:4],
                uncertainty_note=(
                    "The primary species model and the independent feline gate disagree "
                    "about the image content. The result is abstained instead of forcing "
                    "a species prediction."
                ),
                processing_time_ms=elapsed_ms,
                **common,
            )

        if not raw_result.feline_detected:
            elapsed_ms = round((time.perf_counter() - start_time) * 1000, 2)
            if _possible_melanistic_felid(raw_result):
                return IdentificationResult(
                    status=IdentificationStatus.UNABLE_TO_IDENTIFY,
                    candidates=candidates[:4],
                    uncertainty_note=(
                        "Possible melanistic felid (black panther): the image is "
                        "consistent with a dark-coated Panthera, but neither detector "
                        "confirmed feline content with enough evidence to assert a "
                        "species. Melanism is a coat variant, not a separate species. "
                        "No species or discovery XP is awarded."
                    ),
                    processing_time_ms=elapsed_ms,
                    **common,
                )
            return IdentificationResult(
                status=IdentificationStatus.NON_FELINE_DETECTED,
                candidates=[],
                uncertainty_note=(
                    "No feline content was detected with sufficient evidence. "
                    "The image was not matched to a species."
                ),
                processing_time_ms=elapsed_ms,
                **common,
            )

        if not candidates:
            elapsed_ms = round((time.perf_counter() - start_time) * 1000, 2)
            return IdentificationResult(
                status=IdentificationStatus.UNABLE_TO_IDENTIFY,
                candidates=[],
                uncertainty_note=(
                    "Feline content was detected, but the model's candidate classes could "
                    "not be mapped to recognized Felidae taxonomy records."
                ),
                processing_time_ms=elapsed_ms,
                **common,
            )

        top_candidate = candidates[0]
        second_candidate = candidates[1] if len(candidates) > 1 else None

        gate_diag = raw_result.diagnostics.get("imagenet_gate") or {}
        is_gate_domestic = (
            gate_diag.get("feline_detected", False)
            and (
                gate_diag.get("top_label") in DOMESTIC_IMAGENET_LABELS
                or (
                    gate_diag.get("feline_probability", 0.0) >= 0.40
                    and any(
                        p.get("label") in DOMESTIC_IMAGENET_LABELS and p.get("score", 0.0) >= 0.20
                        for p in gate_diag.get("predictions", [])
                    )
                )
            )
        )

        status, status_note = decide_status(
            top_candidate,
            second_candidate,
            is_mock=raw_result.is_mock,
            is_gate_domestic=is_gate_domestic,
        )

        uncertainty_note = status_note
        if quality.get("low_quality") and status in {
            IdentificationStatus.IDENTIFIED_WILD_SPECIES,
            IdentificationStatus.IDENTIFIED_DOMESTIC_CAT,
            IdentificationStatus.IDENTIFIED_DOMESTIC_BREED,
        }:
            status = IdentificationStatus.UNABLE_TO_IDENTIFY
            uncertainty_note = self._quality_note(quality)

        if status == IdentificationStatus.UNABLE_TO_IDENTIFY and not uncertainty_note:
            uncertainty_note = (
                "Evidence was insufficient or conflicting. The closest candidates are "
                "listed for comparison; no species is asserted."
            )

        # Breed estimation is a separate, optional stage. It runs only after a
        # domestic cat has already been accepted at species level, can never
        # change the species status, and never affects XP.
        breed: Optional[BreedPrediction] = None
        breed_candidates: List[BreedPrediction] = []
        breed_note: Optional[str] = None
        breed_group_name: Optional[str] = None
        breed_group_candidates: List[BreedPrediction] = []

        if status == IdentificationStatus.IDENTIFIED_DOMESTIC_CAT:
            if self._breed_classifier and self._breed_classifier.is_available:
                try:
                    breed_raw = await self._breed_classifier.predict(image)
                    selected, breed_note = decide_breed(breed_raw.scores)
                    breed_candidates = self._enrich_breed_candidates(breed_raw)
                    raw_scores = breed_raw.scores
                    if selected is None and raw_scores:
                        # Confusable-group surfacing: surface the group name and
                        # its members with similarity scores when the pipeline
                        # withholds a single breed inside one group.
                        group_name = confusable_group_for(raw_scores[0])
                        if group_name:
                            members = [
                                s for s in raw_scores
                                if confusable_group_for(s) == group_name
                                and (s.kind == "breed" or s.kind == "unmapped")
                            ]
                            if len(members) >= 2:
                                breed_group_name = group_name
                                by_id = {c.breed_id: c for c in breed_candidates}
                                breed_group_candidates = [
                                    by_id[m.breed_id] for m in members if m.breed_id in by_id
                                ]
                    if selected is not None:
                        breed = next(
                            (
                                candidate
                                for candidate in breed_candidates
                                if candidate.breed_id == selected.breed_id
                            ),
                            None,
                        )
                        if breed is None:
                            breed_note = (
                                f"The breed classifier selected '{selected.label}', "
                                "but no matching curated catalogue record exists. "
                                "Breed is not asserted."
                            )

                    if breed is not None:
                        uncertainty_note = (
                            "Domestic cat (Felis catus) identified at species level. "
                            "The closest visual breed match is shown below as "
                            "similarity, not pedigree verification."
                        )
                    else:
                        uncertainty_note = (
                            "Domestic cat (Felis catus) identified at species level. "
                            f"{breed_note}"
                        )
                except Exception as exc:
                    logger.error(
                        "Breed classifier execution error: %s", exc, exc_info=True
                    )
                    breed = None
                    breed_candidates = []
                    breed_note = (
                        "The breed classifier failed, so no breed estimate was "
                        "produced. The domestic-cat species result is unaffected."
                    )
                    uncertainty_note = (
                        "Domestic cat (Felis catus) identified at species level. "
                        f"{breed_note}"
                    )
            else:
                breed_note = (
                    "The breed classifier is not installed, so breed could not be "
                    "estimated. The domestic-cat species result is unaffected."
                )
                uncertainty_note = (
                    "Domestic cat (Felis catus) identified at species level. "
                    f"{breed_note}"
                )

        is_eligible = status in {
            IdentificationStatus.IDENTIFIED_WILD_SPECIES,
            IdentificationStatus.IDENTIFIED_DOMESTIC_CAT,
        } and not raw_result.is_mock

        xp_reward = top_candidate.xp_reward if is_eligible else 0

        # For an abstention, do not expose a "top" result. Candidates remain
        # visible as alternatives for the user to inspect.
        output_top = (
            top_candidate
            if status
            in {
                IdentificationStatus.IDENTIFIED_WILD_SPECIES,
                IdentificationStatus.IDENTIFIED_DOMESTIC_CAT,
                IdentificationStatus.IDENTIFIED_DOMESTIC_BREED,
                IdentificationStatus.DEVELOPMENT_SIMULATION,
            }
            else None
        )

        elapsed_ms = round((time.perf_counter() - start_time) * 1000, 2)
        return IdentificationResult(
            status=status,
            top_candidate=output_top,
            candidates=candidates[:4],
            breed=breed,
            breed_candidates=breed_candidates,
            breed_note=breed_note,
            breed_group_name=breed_group_name,
            breed_group_candidates=breed_group_candidates,
            is_discovery_eligible=is_eligible,
            xp_reward=xp_reward,
            image_fingerprint=metadata.get("image_fingerprint"),
            uncertainty_note=uncertainty_note,
            processing_time_ms=elapsed_ms,
            **common,
        )


# Global singleton pipeline instance
pipeline = IdentificationPipeline()
