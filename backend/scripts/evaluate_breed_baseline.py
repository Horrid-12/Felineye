#!/usr/bin/env python
"""Evaluate the shipped breed classifier on the frozen eligible dataset.

Phase 4 baseline: the production ONNX model and the production
``policy.decide_breed`` thresholds, on the 70 frozen images. Nothing is tuned,
no threshold is changed, and no file outside the frozen snapshot is written.

Usage
-----
    backend\\.venv\\Scripts\\python.exe backend\\scripts\\evaluate_breed_baseline.py

The model weights are gitignored; install them with
``setup_identification_models.py --breed`` first.
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from pathlib import Path
from typing import Any, Dict, List

from PIL import Image

REPO = Path(__file__).resolve().parents[2]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from backend.app.config import settings  # noqa: E402
from backend.app.services.license_exclusions import filter_license_excluded  # noqa: E402
from backend.app.services.breed_training_audit import (  # noqa: E402
    DEFAULT_FREEZE_VERSION,
    classification_metrics,
    read_jsonl,
    score_histogram,
)
from backend.app.services.identification.breed_classifier import BreedClassifier  # noqa: E402
from backend.app.services.identification.policy import decide_breed  # noqa: E402

FROZEN_ROOT = REPO / "backend" / "datasets" / "frozen"


def abstention_category(scores: List[Any]) -> str:
    """Mirror the production decision order without re-implementing it.

    The category is diagnostic only; the asserted/abstained outcome itself is
    always taken from ``policy.decide_breed``.
    """
    if not scores:
        return "no_scores"
    top = scores[0]
    if top.kind == "generic":
        return "generic_top_class"
    if top.kind == "unmapped":
        return "unmapped_top_class"
    if top.score < settings.breed_min_confidence:
        return "below_confidence_floor"
    second = scores[1] if len(scores) > 1 else None
    margin = top.score - second.score if second else top.score
    if margin < settings.breed_min_margin:
        return "below_margin_floor"
    from backend.app.services.identification.policy import (
        confusable_group_for,
        group_competitors,
    )

    group = confusable_group_for(top)
    if group:
        rivals = group_competitors(scores, top, group)
        if rivals and top.score - rivals[0].score < settings.breed_confusable_margin:
            return "confusable_group_margin"
    return "asserted"


def evaluate(frozen_root: Path) -> Dict[str, Any]:
    rows = filter_license_excluded(read_jsonl(frozen_root / "manifest.jsonl"))
    classifier = BreedClassifier(
        settings.breed_model_path,
        settings.breed_labels_path,
        tta_enabled=settings.breed_tta_enabled,
    )
    if not classifier.is_available:
        raise SystemExit(
            "Breed classifier unavailable: "
            + (classifier.load_error or "unknown error")
            + "\nInstall weights with: backend\\.venv\\Scripts\\python.exe "
            "backend\\scripts\\setup_identification_models.py --breed"
        )

    records: List[Dict[str, Any]] = []
    for index, row in enumerate(rows, start=1):
        path = frozen_root / row["file"]
        with Image.open(path) as image:
            result = classifier.predict_sync(image.convert("RGB"))
        scores = result.scores
        top = scores[0]
        second = scores[1] if len(scores) > 1 else None
        asserted, reason = decide_breed(scores)
        top3_breeds = [score.breed_id for score in scores[:3] if score.breed_id]
        records.append(
            {
                "id": row["id"],
                "breed_id": row["breed_id"],
                "title": row.get("title"),
                "top1_label": top.label,
                "top1_breed_id": top.breed_id,
                "top1_kind": top.kind,
                "top1_score": round(top.score, 6),
                "top2_label": second.label if second else None,
                "top2_breed_id": second.breed_id if second else None,
                "top2_score": round(second.score, 6) if second else None,
                "margin": round(top.score - second.score, 6) if second else round(top.score, 6),
                "top3_breed_ids": top3_breeds,
                "asserted": asserted.breed_id if asserted else None,
                "asserted_label": asserted.label if asserted else None,
                "asserted_score": round(asserted.score, 6) if asserted else None,
                "abstention_category": abstention_category(scores),
                "reason": reason,
                "tta_views": result.diagnostics.get("tta_views", []),
            }
        )
        if index % 10 == 0:
            print(f"  scored {index}/{len(rows)}")

    study_breeds = sorted({row["breed_id"] for row in rows})
    truths = [record["breed_id"] for record in records]

    # Ranking quality: map the top-1 model class to a catalogue breed (None for
    # generic/unmapped) and ignore the confidence thresholds.
    top1_pred = [record["top1_breed_id"] for record in records]
    top1_metrics = classification_metrics(truths, top1_pred, study_breeds)

    top3_correct = sum(
        1 for record in records if record["breed_id"] in record["top3_breed_ids"]
    )

    asserted_pred = [record["asserted"] for record in records]
    asserted_metrics = classification_metrics(truths, asserted_pred, study_breeds)

    reasons = Counter(record["abstention_category"] for record in records)
    asserted_rows = [record for record in records if record["asserted"]]
    asserted_correct = sum(
        1 for record in asserted_rows if record["asserted"] == record["breed_id"]
    )

    per_breed: Dict[str, Any] = {}
    for breed in study_breeds:
        members = [record for record in records if record["breed_id"] == breed]
        asserted_members = [record for record in members if record["asserted"]]
        per_breed[breed] = {
            "n": len(members),
            "top1_correct": sum(1 for record in members if record["top1_breed_id"] == breed),
            "top3_correct": sum(1 for record in members if breed in record["top3_breed_ids"]),
            "asserted": len(asserted_members),
            "asserted_correct": sum(1 for record in asserted_members if record["asserted"] == breed),
            "confidence": score_histogram([record["top1_score"] for record in members]),
            "abstention_categories": dict(Counter(record["abstention_category"] for record in members)),
            "top1_predictions": dict(Counter(
                record["top1_breed_id"] or f"{record['top1_kind']}:{record['top1_label']}"
                for record in members
            ).most_common(8)),
        }

    # Confusion over the five study breeds plus honest fallback buckets.
    confusion: Dict[str, Dict[str, int]] = {
        breed: {breed: 0 for breed in study_breeds}
        for breed in study_breeds
    }
    for breed in study_breeds:
        confusion[breed]["other_breed"] = 0
        confusion[breed]["generic_or_unmapped"] = 0
        confusion[breed]["no_breed_class"] = 0
    for record in records:
        truth = record["breed_id"]
        prediction = record["top1_breed_id"]
        if prediction in study_breeds:
            confusion[truth][prediction] += 1
        elif prediction:
            confusion[truth]["other_breed"] += 1
        elif record["top1_kind"] in {"generic", "unmapped"}:
            confusion[truth]["generic_or_unmapped"] += 1
        else:
            confusion[truth]["no_breed_class"] += 1

    return {
        "freeze_version": json.loads(
            (frozen_root / "dataset_version.json").read_text(encoding="utf-8")
        ).get("version", ""),
        "model": classifier.model_info,
        "thresholds": {
            "breed_min_confidence": settings.breed_min_confidence,
            "breed_min_margin": settings.breed_min_margin,
            "breed_confusable_margin": settings.breed_confusable_margin,
            "tta_enabled": settings.breed_tta_enabled,
        },
        "n": len(records),
        "study_breeds": study_breeds,
        "top1_accuracy": round(
            sum(1 for record in records if record["top1_breed_id"] == record["breed_id"]) / len(records),
            4,
        ),
        "top3_accuracy": round(top3_correct / len(records), 4),
        "asserted": len(asserted_rows),
        "asserted_accuracy": round(asserted_correct / len(asserted_rows), 4) if asserted_rows else 0.0,
        "abstention_rate": round(1 - len(asserted_rows) / len(records), 4),
        "abstention_categories": dict(reasons),
        "top1_metrics_unconstrained": top1_metrics,
        "asserted_metrics": asserted_metrics,
        "macro_f1_asserted": asserted_metrics["macro_f1"],
        "confidence_top1": score_histogram([record["top1_score"] for record in records]),
        "confidence_asserted": score_histogram([record["asserted_score"] for record in asserted_rows]),
        "per_breed": per_breed,
        "confusion_top1_mapped": confusion,
        "records": records,
        "limitations": [
            "The test set is the training pool: the shipped model was never fine-tuned on these labels, but the images are the same public Commons pool used for validation work.",
            "Breed labels are single-reviewer Commons-category labels, not pedigrees.",
            "Scores are uncalibrated softmax values; thresholds are the shipped production values and were not tuned here.",
            "Five breeds only; per-breed estimates at n=4 (Siamese) have very wide uncertainty.",
        ],
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--version", default=DEFAULT_FREEZE_VERSION)
    parser.add_argument("--frozen-root", type=Path, default=None)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)

    frozen_root = args.frozen_root or (FROZEN_ROOT / args.version)
    report = evaluate(frozen_root)
    out_path = frozen_root / "baseline.json"
    out_path.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    if args.json:
        print(json.dumps(report, indent=2, ensure_ascii=False))
        return 0

    print(f"baseline on {report['n']} frozen images")
    print(f"  top-1 accuracy (mapped breed): {report['top1_accuracy']:.1%}")
    print(f"  top-3 accuracy:                {report['top3_accuracy']:.1%}")
    print(f"  asserted: {report['asserted']} ({1 - report['abstention_rate']:.1%} coverage), "
          f"asserted accuracy: {report['asserted_accuracy']:.1%}")
    print(f"  macro F1 (abstention counted as error): {report['macro_f1_asserted']:.3f}")
    print(f"  abstention reasons: {report['abstention_categories']}")
    for breed, row in report["per_breed"].items():
        metrics = report["asserted_metrics"]["per_label"][breed]
        print(
            f"    {breed:22} n={row['n']:2} top1={row['top1_correct']:2} "
            f"asserted={row['asserted']:2} correct={row['asserted_correct']:2} "
            f"P={metrics['precision']:.2f} R={metrics['recall']:.2f} F1={metrics['f1']:.2f}"
        )
    print(f"  report: {out_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
