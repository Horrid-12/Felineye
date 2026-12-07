"""Confidence/margin abstention calibration for breed classifiers.

Pure helpers shared by the experiment scripts. Records are normalised from
either a probability dict over breeds or a ranked score list (the shipped
classifier's ``BreedScore`` shape: label/breed_id/kind/score). Thresholds are
selected on validation records only; this module never sees test records in
its selection functions, so applying the chosen thresholds to a test set
stays honest.

Selection policy (fixed before looking at any test set):
- global thresholds maximise macro-F1 (abstention counted as an error)
  among grid points whose asserted precision reaches ``min_precision``;
- per-breed thresholds then maximise correct assertions per breed under
  the same precision constraint, falling back to the global pair when a
  breed has too little validation support.
"""
from __future__ import annotations

from collections import Counter
from typing import Any, Dict, Iterable, List, Mapping, Optional, Sequence

from .breed_training_audit import classification_metrics


def _entry_breed_id(entry: Mapping[str, Any]) -> Optional[str]:
    if entry.get("kind") in ("generic", "unmapped"):
        return None
    breed_id = entry.get("breed_id")
    return str(breed_id) if breed_id else None


def candidate_and_margin(
    record: Mapping[str, Any],
    *,
    margin_basis: str = "breed",
) -> Dict[str, Any]:
    """Top catalogue-breed entry, veto flag and margin for one record.

    ``margin_basis="breed"`` measures the margin to the next distinct breed;
    ``"overall"`` measures it to the next ranked score of any kind (the
    shipped classifier's production rule).
    """
    scores: List[Dict[str, Any]] = []
    raw = record.get("scores")
    if isinstance(raw, Mapping):
        scores = [
            {"breed_id": breed, "label": breed, "score": float(value), "kind": "breed"}
            for breed, value in raw.items()
        ]
    elif isinstance(raw, Sequence):
        scores = [dict(entry) for entry in raw]  # type: ignore[arg-type]
    elif record.get("top1_breed_id") is not None or record.get("top1_label"):
        scores = [{
            "breed_id": record.get("top1_breed_id"),
            "label": record.get("top1_label"),
            "score": float(record.get("top1_score") or 0.0),
            "kind": record.get("top1_kind") or "breed",
        }]
        if record.get("top2_label") is not None:
            scores.append({
                "breed_id": record.get("top2_breed_id"),
                "label": record.get("top2_label"),
                "score": float(record.get("top2_score") or 0.0),
                "kind": record.get("top2_kind") or "breed",
            })
    scores.sort(key=lambda entry: float(entry.get("score") or 0.0), reverse=True)

    breed_entries = [e for e in scores if _entry_breed_id(e)]
    if not breed_entries:
        return {"candidate": None, "vetoed": True, "margin": None, "confidence": None,
                "top_overall": scores[0] if scores else None}
    candidate = breed_entries[0]
    confidence = float(candidate.get("score") or 0.0)
    vetoed = bool(scores and _entry_breed_id(scores[0]) is None)
    if margin_basis == "overall":
        second_score = float(scores[1].get("score") or 0.0) if len(scores) > 1 else 0.0
    elif margin_basis == "breed":
        rivals = [e for e in breed_entries[1:] if _entry_breed_id(e) != _entry_breed_id(candidate)]
        second_score = float(rivals[0].get("score") or 0.0) if rivals else 0.0
    else:
        raise ValueError(f"unknown margin_basis {margin_basis!r}")
    return {
        "candidate": _entry_breed_id(candidate),
        "candidate_label": candidate.get("label"),
        "vetoed": vetoed,
        "confidence": confidence,
        "margin": round(confidence - second_score, 6),
        "top_overall": scores[0] if scores else None,
    }


def truth_of(record: Mapping[str, Any]) -> str:
    return str(record.get("breed_id") or record.get("truth") or "")


def apply_thresholds(
    record: Mapping[str, Any],
    *,
    confidence: float,
    margin: float,
    per_breed: Optional[Mapping[str, Mapping[str, float]]] = None,
    margin_basis: str = "breed",
    veto_non_breed_top: bool = False,
) -> Optional[str]:
    """Asserted breed for one record, or ``None`` when it abstains."""
    info = candidate_and_margin(record, margin_basis=margin_basis)
    if info["candidate"] is None:
        return None
    if veto_non_breed_top and info["vetoed"]:
        return None
    breed = info["candidate"]
    pair = (per_breed or {}).get(breed, {})
    min_confidence = float(pair.get("confidence", confidence))
    min_margin = float(pair.get("margin", margin))
    if info["confidence"] < min_confidence or info["margin"] < min_margin:
        return None
    return breed


def threshold_metrics(
    records: Sequence[Mapping[str, Any]],
    labels: Sequence[str],
    *,
    confidence: float,
    margin: float,
    per_breed: Optional[Mapping[str, Mapping[str, float]]] = None,
    margin_basis: str = "breed",
    veto_non_breed_top: bool = False,
) -> Dict[str, Any]:
    """Precision/coverage trade-off at one threshold pair."""
    truths = [truth_of(r) for r in records]
    predictions = [
        apply_thresholds(
            r, confidence=confidence, margin=margin, per_breed=per_breed,
            margin_basis=margin_basis, veto_non_breed_top=veto_non_breed_top,
        )
        for r in records
    ]
    metrics = classification_metrics(truths, predictions, list(labels)) if records else {
        "n": 0, "correct": 0, "accuracy": 0.0, "abstentions": 0,
        "abstention_rate": 0.0, "macro_f1": 0.0, "per_label": {}, "confusion": {},
    }
    asserted = sum(1 for p in predictions if p is not None)
    correct = sum(1 for t, p in zip(truths, predictions) if p is not None and p == t)
    return {
        **metrics,
        "confidence": confidence,
        "margin": margin,
        "asserted": asserted,
        "asserted_correct": correct,
        "coverage": round(asserted / len(records), 4) if records else 0.0,
        "asserted_precision": round(correct / asserted, 4) if asserted else 0.0,
        "predictions": predictions,
    }


def _grid_values(records: Sequence[Mapping[str, Any]], key: str,
                 margin_basis: str) -> List[float]:
    values = sorted({
        round(float(v), 6)
        for v in (candidate_and_margin(r, margin_basis=margin_basis)[key] for r in records)
        if v is not None
    })
    return values or [0.0]


def select_global_thresholds(
    records: Sequence[Mapping[str, Any]],
    labels: Sequence[str],
    *,
    min_precision: float = 0.90,
    min_asserted: int = 1,
    margin_basis: str = "breed",
    veto_non_breed_top: bool = False,
) -> Dict[str, Any]:
    """Grid-search one confidence/margin pair on validation records."""
    confidences = _grid_values(records, "confidence", margin_basis)
    margins = _grid_values(records, "margin", margin_basis)
    curve: List[Dict[str, Any]] = []
    feasible: List[Dict[str, Any]] = []
    for confidence in confidences:
        for margin in margins:
            row = threshold_metrics(
                records, labels, confidence=confidence, margin=margin,
                margin_basis=margin_basis, veto_non_breed_top=veto_non_breed_top,
            )
            slim = {k: row[k] for k in (
                "confidence", "margin", "asserted", "asserted_correct",
                "coverage", "asserted_precision", "macro_f1", "accuracy")}
            curve.append(slim)
            if slim["asserted_precision"] >= min_precision and slim["asserted"] >= min_asserted:
                feasible.append(slim)
    pool = feasible or curve
    if not pool:
        return {"confidence": 1.0, "margin": 1.0, "precision_target_met": False,
                "min_precision": min_precision, "curve": [], "metrics": None}
    best = max(pool, key=lambda r: (
        r["macro_f1"], r["coverage"], r["asserted_correct"], -r["confidence"], -r["margin"]))
    metrics = threshold_metrics(
        records, labels, confidence=best["confidence"], margin=best["margin"],
        margin_basis=margin_basis, veto_non_breed_top=veto_non_breed_top,
    )
    return {
        "confidence": best["confidence"],
        "margin": best["margin"],
        "precision_target_met": bool(feasible),
        "min_precision": min_precision,
        "min_asserted": min_asserted,
        "metrics": {k: metrics[k] for k in (
            "n", "correct", "accuracy", "macro_f1", "asserted", "asserted_correct",
            "coverage", "asserted_precision", "abstentions", "per_label", "confusion")},
        "curve": curve,
    }


def select_per_breed_thresholds(
    records: Sequence[Mapping[str, Any]],
    labels: Sequence[str],
    global_pair: Mapping[str, float],
    *,
    min_precision: float = 0.90,
    min_asserted_per_breed: int = 3,
    margin_basis: str = "breed",
    veto_non_breed_top: bool = False,
) -> Dict[str, Any]:
    """Per-breed pairs under the global pair; separable by candidate breed."""
    infos = [candidate_and_margin(r, margin_basis=margin_basis) for r in records]
    thresholds: Dict[str, Dict[str, Any]] = {}
    for breed in labels:
        members = [
            (record, info) for record, info in zip(records, infos)
            if info["candidate"] == breed and not (veto_non_breed_top and info["vetoed"])
        ]
        confidences = sorted({round(float(i["confidence"]), 6) for _, i in members}) or [1.0]
        margins = sorted({round(float(i["margin"]), 6) for _, i in members}) or [1.0]
        best: Optional[Dict[str, Any]] = None
        for confidence in confidences:
            for margin in margins:
                asserted = [r for r, i in members
                            if i["confidence"] >= confidence and i["margin"] >= margin]
                correct = sum(1 for r in asserted if truth_of(r) == breed)
                precision = correct / len(asserted) if asserted else 0.0
                if precision < min_precision or len(asserted) < min_asserted_per_breed:
                    continue
                key = (correct, -len(asserted), -confidence, -margin)
                if best is None or key > best["_key"]:
                    best = {"confidence": confidence, "margin": margin,
                            "asserted": len(asserted), "correct": correct,
                            "precision": round(precision, 4), "_key": key}
        if best is None:
            thresholds[breed] = {
                "confidence": float(global_pair["confidence"]),
                "margin": float(global_pair["margin"]),
                "source": "global_fallback",
                "candidate_records": len(members),
            }
        else:
            thresholds[breed] = {
                "confidence": best["confidence"],
                "margin": best["margin"],
                "source": "per_breed",
                "candidate_records": len(members),
                "validation_asserted": best["asserted"],
                "validation_correct": best["correct"],
                "validation_precision": best["precision"],
                "thin_support": best["asserted"] < 5,
            }
    return thresholds


def calibrate_abstention(
    records: Sequence[Mapping[str, Any]],
    labels: Sequence[str],
    *,
    min_precision: float = 0.90,
    min_asserted: int = 1,
    min_asserted_per_breed: int = 3,
    margin_basis: str = "breed",
    veto_non_breed_top: bool = False,
) -> Dict[str, Any]:
    """Validate-only calibration: global pair + per-breed refinement."""
    selected = select_global_thresholds(
        records, labels, min_precision=min_precision, min_asserted=min_asserted,
        margin_basis=margin_basis, veto_non_breed_top=veto_non_breed_top,
    )
    per_breed = select_per_breed_thresholds(
        records, labels, selected,
        min_precision=min_precision,
        min_asserted_per_breed=min_asserted_per_breed,
        margin_basis=margin_basis, veto_non_breed_top=veto_non_breed_top,
    )
    per_breed_metrics = threshold_metrics(
        records, labels,
        confidence=selected["confidence"], margin=selected["margin"],
        per_breed=per_breed, margin_basis=margin_basis,
        veto_non_breed_top=veto_non_breed_top,
    )
    return {
        "mode": "per_breed_with_global_fallback",
        "min_precision": min_precision,
        "margin_basis": margin_basis,
        "veto_non_breed_top": veto_non_breed_top,
        "global": selected,
        "per_breed": per_breed,
        "validation_metrics_per_breed_thresholds": {
            k: per_breed_metrics[k] for k in (
                "n", "correct", "accuracy", "macro_f1", "asserted", "asserted_correct",
                "coverage", "asserted_precision", "abstentions", "per_label", "confusion")
        },
        "validation_label_counts": dict(sorted(Counter(truth_of(r) for r in records).items())),
    }


def evaluate_with_calibration(
    records: Sequence[Mapping[str, Any]],
    labels: Sequence[str],
    calibration: Mapping[str, Any],
) -> Dict[str, Any]:
    """Apply validation-chosen thresholds to (test) records."""
    global_pair = calibration.get("global") or {}
    per_breed = calibration.get("per_breed") if calibration.get("mode") == "per_breed_with_global_fallback" else None
    return threshold_metrics(
        records, labels,
        confidence=float(global_pair.get("confidence", 1.0)),
        margin=float(global_pair.get("margin", 1.0)),
        per_breed=per_breed,
        margin_basis=str(calibration.get("margin_basis") or "breed"),
        veto_non_breed_top=bool(calibration.get("veto_non_breed_top")),
    )


def wilson_interval(correct: int, total: int, z: float = 1.96) -> List[float]:
    """Wilson score interval for a proportion (reported uncertainty)."""
    if total <= 0:
        return [0.0, 1.0]
    p = correct / total
    denom = 1.0 + z * z / total
    centre = (p + z * z / (2 * total)) / denom
    half = z * ((p * (1 - p) / total + z * z / (4 * total * total)) ** 0.5) / denom
    return [round(max(0.0, centre - half), 4), round(min(1.0, centre + half), 4)]
