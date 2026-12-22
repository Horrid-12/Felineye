#!/usr/bin/env python
"""Isolated transfer-learning pilot for the frozen breed dataset.

This is an *experiment*, not a production model. It never touches
``backend/models/``, the inference pipeline, XP or discovery. The design is
deliberately small and honest:

* encoder: the frozen BioCLIP ViT-B/16 vision ONNX model (512-d embeddings);
* head: multinomial logistic regression trained from scratch on those features;
* sampling: inverse-frequency class weights (the loss-level equivalent of
  class-balanced sampling);
* augmentation: label-preserving horizontal flip and centre crops only;
* validation: 5-fold grouped stratified CV plus leave-one-group-out, so images
  of the same cat / near-duplicates never straddle a fold;
* fixed seed and recorded dataset version for every run.

There is no independent test set because the audit showed one would contain
fewer than five images for some breeds. Results are a feasibility probe with
wide uncertainty, never a production-readiness claim.

Usage
-----
    backend\\.venv\\Scripts\\python.exe backend\\scripts\\train_breed_experiment.py
    backend\\.venv\\Scripts\\python.exe backend\\scripts\\train_breed_experiment.py --smoke-test

Requires the BioCLIP vision weights (``setup_identification_models.py --bioclip``).
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Sequence, Tuple

import numpy as np
from PIL import Image

REPO = Path(__file__).resolve().parents[2]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from backend.app.services.license_exclusions import filter_license_excluded  # noqa: E402
from backend.app.services.breed_training_audit import (  # noqa: E402
    DEFAULT_FREEZE_VERSION,
    build_image_groups,
    classification_metrics,
    grouped_folds,
    read_jsonl,
)

FROZEN_ROOT = REPO / "backend" / "datasets" / "frozen"
EXPERIMENTS_ROOT = REPO / "backend" / "experiments"
DEFAULT_ENCODER = REPO / "backend" / "models" / "bioclip_vit_b16_vision.onnx"
DEFAULT_EXPERIMENT = "breed-v1-pilot-2026-11-14"

#: Fixed a priori; no threshold or hyperparameter was selected on the eval set.
SEED = 20261114
L2 = 0.01
LEARNING_RATE = 0.02
STEPS = 600
FOLDS = 5
TRAIN_VIEWS = ("full", "flip", "center_085", "center_070")
EVAL_VIEWS = ("full", "flip")

_CLIP_MEAN = np.array([0.48145466, 0.4578275, 0.40821073], dtype=np.float32)
_CLIP_STD = np.array([0.26862954, 0.26130258, 0.27577711], dtype=np.float32)


# ---------------------------------------------------------------------------
# Encoder
# ---------------------------------------------------------------------------


class BioclipEncoder:
    """Frozen BioCLIP vision encoder used only for this experiment."""

    def __init__(self, model_path: Path):
        import onnxruntime as ort

        self.session = ort.InferenceSession(str(model_path), providers=["CPUExecutionProvider"])
        self.input_name = self.session.get_inputs()[0].name
        self.output_name = self.session.get_outputs()[0].name

    @staticmethod
    def _centre_crop(image: Image.Image, fraction: float) -> Image.Image:
        width, height = image.size
        side = max(8, int(round(min(width, height) * fraction)))
        left = (width - side) // 2
        top = (height - side) // 2
        return image.crop((left, top, left + side, top + side))

    @staticmethod
    def _tensor(image: Image.Image) -> np.ndarray:
        width, height = image.size
        scale = 224.0 / min(width, height)
        resized = image.resize(
            (max(224, round(width * scale)), max(224, round(height * scale))),
            Image.Resampling.BICUBIC,
        )
        width, height = resized.size
        left = (width - 224) // 2
        top = (height - 224) // 2
        cropped = resized.crop((left, top, left + 224, top + 224))
        arr = np.asarray(cropped, dtype=np.float32) / 255.0
        arr = (arr - _CLIP_MEAN) / _CLIP_STD
        return np.transpose(arr, (2, 0, 1))[None, ...]

    def embed_view(self, image: Image.Image, view: str) -> np.ndarray:
        if view == "flip":
            image = image.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
        elif view.startswith("center_"):
            fraction = int(view.split("_")[1]) / 100.0
            image = self._centre_crop(image, fraction)
        elif view != "full":
            raise ValueError(f"unknown view {view!r}")
        vector = self.session.run(
            [self.output_name], {self.input_name: self._tensor(image)}
        )[0][0]
        vector = np.asarray(vector, dtype=np.float32)
        norm = float(np.linalg.norm(vector))
        if norm <= 0:
            raise RuntimeError("encoder produced an empty embedding")
        return vector / norm

    def embed(self, image: Image.Image, views: Sequence[str]) -> np.ndarray:
        stacked = np.stack([self.embed_view(image, view) for view in views])
        mean = stacked.mean(axis=0)
        norm = float(np.linalg.norm(mean))
        return mean / norm if norm else mean


# ---------------------------------------------------------------------------
# Linear head
# ---------------------------------------------------------------------------


def _softmax(logits: np.ndarray) -> np.ndarray:
    shifted = logits - logits.max(axis=1, keepdims=True)
    exp = np.exp(shifted)
    return exp / exp.sum(axis=1, keepdims=True)


def class_balanced_weights(labels: Sequence[str]) -> np.ndarray:
    counts = Counter(labels)
    total = len(labels)
    per_class = {label: total / (len(counts) * count) for label, count in counts.items()}
    weights = np.array([per_class[label] for label in labels], dtype=np.float64)
    return weights / weights.mean()


def train_logistic_regression(
    features: np.ndarray,
    labels: Sequence[str],
    classes: Sequence[str],
    *,
    seed: int = SEED,
    l2: float = L2,
    steps: int = STEPS,
    learning_rate: float = LEARNING_RATE,
) -> Tuple[np.ndarray, np.ndarray]:
    """Deterministic full-batch Adam on weighted cross-entropy."""
    class_index = {label: index for index, label in enumerate(classes)}
    y = np.array([class_index[label] for label in labels])
    one_hot = np.zeros((len(y), len(classes)), dtype=np.float64)
    one_hot[np.arange(len(y)), y] = 1.0
    sample_weights = class_balanced_weights(labels)[:, None]

    rng = np.random.default_rng(seed)
    weights = rng.normal(0.0, 0.01, (features.shape[1], len(classes)))
    bias = np.zeros(len(classes))
    m_w = np.zeros_like(weights)
    v_w = np.zeros_like(weights)
    m_b = np.zeros_like(bias)
    v_b = np.zeros_like(bias)
    beta1, beta2, epsilon = 0.9, 0.999, 1e-8

    x = features.astype(np.float64)
    for step in range(1, steps + 1):
        probabilities = _softmax(x @ weights + bias)
        error = (probabilities - one_hot) * sample_weights
        grad_w = x.T @ error / len(y) + l2 * weights
        grad_b = error.mean(axis=0)

        m_w = beta1 * m_w + (1 - beta1) * grad_w
        v_w = beta2 * v_w + (1 - beta2) * (grad_w ** 2)
        m_b = beta1 * m_b + (1 - beta1) * grad_b
        v_b = beta2 * v_b + (1 - beta2) * (grad_b ** 2)
        weights -= learning_rate * (m_w / (1 - beta1 ** step)) / (np.sqrt(v_w / (1 - beta2 ** step)) + epsilon)
        bias -= learning_rate * (m_b / (1 - beta1 ** step)) / (np.sqrt(v_b / (1 - beta2 ** step)) + epsilon)
    return weights, bias


def predict_proba(features: np.ndarray, weights: np.ndarray, bias: np.ndarray) -> np.ndarray:
    return _softmax(features.astype(np.float64) @ weights + bias)


# ---------------------------------------------------------------------------
# Grouped validation
# ---------------------------------------------------------------------------


def fit_and_predict(
    train_features: np.ndarray,
    train_labels: Sequence[str],
    test_features: np.ndarray,
    classes: Sequence[str],
) -> np.ndarray:
    weights, bias = train_logistic_regression(train_features, train_labels, classes)
    return predict_proba(test_features, weights, bias)


def _metrics_for(
    truths: Sequence[str],
    predictions: Sequence[str],
    classes: Sequence[str],
    top3: Sequence[Sequence[str]] | None = None,
) -> Dict[str, Any]:
    present = [label for label in classes if label in set(truths)]
    metrics = classification_metrics(truths, list(predictions), present)
    if top3 is not None:
        metrics["top3_accuracy"] = round(
            sum(1 for truth, ranked in zip(truths, top3) if truth in ranked) / len(truths),
            4,
        )
    return metrics


def run_experiment(
    frozen_root: Path,
    *,
    experiment_id: str = DEFAULT_EXPERIMENT,
    encoder_path: Path = DEFAULT_ENCODER,
    smoke_test: bool = False,
    group_by_author: bool = False,
) -> Dict[str, Any]:
    rows = filter_license_excluded(read_jsonl(frozen_root / "manifest.jsonl"))
    dataset_version = json.loads(
        (frozen_root / "dataset_version.json").read_text(encoding="utf-8")
    )
    groups = build_image_groups(rows, group_by_author=group_by_author)
    if smoke_test:
        rows = rows[:12]
        selected = {row["id"] for row in rows}
        groups = [
            {**group, "ids": [image_id for image_id in group["ids"] if image_id in selected]}
            for group in groups
            if any(image_id in selected for image_id in group["ids"])
        ]
    id_to_row = {row["id"]: row for row in rows}
    classes = sorted({row["breed_id"] for row in rows})

    encoder = BioclipEncoder(encoder_path)
    features: Dict[str, np.ndarray] = {}
    for index, row in enumerate(rows, start=1):
        with Image.open(frozen_root / row["file"]) as image:
            features[row["id"]] = encoder.embed(image.convert("RGB"), TRAIN_VIEWS)
        if index % 10 == 0:
            print(f"  embedded {index}/{len(rows)}")

    train_matrix = np.stack([features[row["id"]] for row in rows])
    train_labels = [row["breed_id"] for row in rows]

    # 5-fold grouped CV.
    folds = grouped_folds(groups)
    fold_reports = []
    oof_fold: Dict[str, str] = {}
    oof_fold_probabilities: Dict[str, Dict[str, float]] = {}
    for fold_index, held_out in enumerate(folds):
        held_ids = {image_id for group in held_out for image_id in group["ids"]}
        train_ids = [row["id"] for row in rows if row["id"] not in held_ids]
        test_ids = [row["id"] for row in rows if row["id"] in held_ids]
        if not test_ids or not train_ids:
            continue
        train_index = [i for i, row in enumerate(rows) if row["id"] in set(train_ids)]
        test_index = [i for i, row in enumerate(rows) if row["id"] in set(test_ids)]
        probabilities = fit_and_predict(
            train_matrix[train_index],
            [train_labels[i] for i in train_index],
            train_matrix[test_index],
            classes,
        )
        predictions = [classes[int(index)] for index in probabilities.argmax(axis=1)]
        top3 = [
            [classes[int(index)] for index in row.argsort()[-3:][::-1]]
            for row in probabilities
        ]
        truths = [train_labels[i] for i in test_index]
        for image_id, prediction in zip(test_ids, predictions):
            oof_fold[image_id] = prediction
        for image_id, row_probabilities in zip(test_ids, probabilities):
            oof_fold_probabilities[image_id] = {
                label: round(float(row_probabilities[index]), 6)
                for index, label in enumerate(classes)
            }
        report = _metrics_for(truths, predictions, classes, top3)
        report["fold"] = fold_index
        report["train_images"] = len(train_ids)
        report["test_images"] = len(test_ids)
        report["test_groups"] = len(held_out)
        report["breeds_in_test"] = sorted(set(truths))
        fold_reports.append(report)

    fold_truths = [id_to_row[image_id]["breed_id"] for image_id in oof_fold]
    fold_predictions = [oof_fold[image_id] for image_id in oof_fold]
    fold_pooled = classification_metrics(fold_truths, fold_predictions, classes)
    fold_pooled["top3_accuracy"] = round(
        sum(report.get("top3_accuracy", 0.0) * report["n"] for report in fold_reports)
        / max(1, sum(report["n"] for report in fold_reports)),
        4,
    )

    # Leave-one-group-out: every image gets exactly one out-of-group prediction.
    logo_predictions: Dict[str, str] = {}
    logo_probabilities: Dict[str, Dict[str, float]] = {}
    logo_reports = []
    for group in groups:
        held_ids = set(group["ids"])
        train_index = [i for i, row in enumerate(rows) if row["id"] not in held_ids]
        test_index = [i for i, row in enumerate(rows) if row["id"] in held_ids]
        if not train_index or not test_index:
            continue
        probabilities = fit_and_predict(
            train_matrix[train_index],
            [train_labels[i] for i in train_index],
            train_matrix[test_index],
            classes,
        )
        predictions = [classes[int(index)] for index in probabilities.argmax(axis=1)]
        top3 = [
            [classes[int(index)] for index in row.argsort()[-3:][::-1]]
            for row in probabilities
        ]
        truths = [train_labels[i] for i in test_index]
        for image_id, prediction in zip([rows[i]["id"] for i in test_index], predictions):
            logo_predictions[image_id] = prediction
        for image_id, row_probabilities in zip(
                [rows[i]["id"] for i in test_index], probabilities):
            logo_probabilities[image_id] = {
                label: round(float(row_probabilities[index]), 6)
                for index, label in enumerate(classes)
            }
        logo_reports.append(_metrics_for(truths, predictions, classes, top3))

    logo_truths = [id_to_row[image_id]["breed_id"] for image_id in logo_predictions]
    logo_preds = [logo_predictions[image_id] for image_id in logo_predictions]
    logo_metrics = _metrics_for(logo_truths, logo_preds, classes)
    logo_metrics["top3_accuracy"] = round(
        sum(report.get("top3_accuracy", 0.0) * report["n"] for report in logo_reports)
        / max(1, sum(report["n"] for report in logo_reports)),
        4,
    )

    # Final checkpoint: fit on every group. Never used for reported metrics.
    final_weights, final_bias = train_logistic_regression(
        train_matrix, train_labels, classes
    )

    experiment_dir = EXPERIMENTS_ROOT / experiment_id
    experiment_dir.mkdir(parents=True, exist_ok=True)
    np.savez(
        experiment_dir / "model.npz",
        weights=final_weights,
        bias=final_bias,
        classes=np.array(classes, dtype=object),
        embedding_dim=np.array([train_matrix.shape[1]]),
        dataset_version=np.array([dataset_version.get("version", "")], dtype=object),
        seed=np.array([SEED]),
    )

    config = {
        "experiment_id": experiment_id,
        "created_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "dataset_version": dataset_version.get("version"),
        "dataset_records": len(rows),
        "dataset_groups": len(groups),
        "class_counts": dict(sorted(Counter(train_labels).items())),
        "encoder": {
            "name": "BioCLIP ViT-B/16 vision (ONNX)",
            "path": str(encoder_path).replace("\\", "/"),
            "embedding_dim": int(train_matrix.shape[1]),
            "frozen": True,
        },
        "head": {
            "type": "multinomial_logistic_regression",
            "l2": L2,
            "optimizer": "adam",
            "learning_rate": LEARNING_RATE,
            "steps": STEPS,
            "class_balanced": True,
        },
        "augmentation": {
            "train_views": list(TRAIN_VIEWS),
            "eval_views": list(EVAL_VIEWS),
            "label_preserving": True,
            "note": "horizontal flip and centre crops only; no rotation, colour or occlusion",
        },
        "seed": SEED,
        "cv": {
            "primary": f"{FOLDS}-fold grouped stratified",
            "secondary": "leave-one-group-out",
            "grouping": (
                "exact SHA-256 + pHash <= 10 + explicit individual/cattery ID "
                "+ same title/author + same author"
                if group_by_author
                else "exact SHA-256 + pHash <= 10 + explicit individual/cattery ID "
                "+ same title/author"
            ),
            "group_by_author": group_by_author,
        },
        "smoke_test": smoke_test,
        "production_impact": "none; separate checkpoint under backend/experiments/",
    }
    (experiment_dir / "config.json").write_text(
        json.dumps(config, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )

    metrics = {
        "dataset_version": dataset_version.get("version"),
        "n": len(rows),
        "groups": len(groups),
        "classes": classes,
        "five_fold": {
            "folds": fold_reports,
            "pooled": fold_pooled,
        },
        "leave_one_group_out": {
            "folds": logo_reports,
            "pooled": logo_metrics,
        },
        "predictions": {
            "five_fold": oof_fold,
            "leave_one_group_out": logo_predictions,
        },
        "probabilities": {
            "five_fold": oof_fold_probabilities,
            "leave_one_group_out": logo_probabilities,
        },
        "production_baseline_on_same_rows": _load_production_baseline(frozen_root),
        "majority_class_accuracy": round(
            max(Counter(train_labels).values()) / len(train_labels), 4
        ),
        "limitations": [
            "No independent test set: the audit showed every breed cannot supply one.",
            "Groups are inferred; different photos of the same cat can still straddle folds.",
            "Labels are single-reviewer Commons-category labels, not pedigrees.",
            f"Results are a feasibility probe at n={len(train_labels)}, not a production candidate.",
            "BioCLIP is a species encoder; it was not trained for breed discrimination.",
        ],
    }
    (experiment_dir / "metrics.json").write_text(
        json.dumps(metrics, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    return {"config": config, "metrics": metrics, "directory": str(experiment_dir)}


def _load_production_baseline(frozen_root: Path) -> Dict[str, Any]:
    path = frozen_root / "baseline.json"
    if not path.exists():
        return {"available": False}
    payload = json.loads(path.read_text(encoding="utf-8"))
    return {
        "available": True,
        "top1_accuracy": payload.get("top1_accuracy"),
        "top3_accuracy": payload.get("top3_accuracy"),
        "asserted": payload.get("asserted"),
        "asserted_accuracy": payload.get("asserted_accuracy"),
        "macro_f1_asserted": payload.get("macro_f1_asserted"),
        "abstention_rate": payload.get("abstention_rate"),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--version", default=DEFAULT_FREEZE_VERSION)
    parser.add_argument("--experiment-id", default=DEFAULT_EXPERIMENT)
    parser.add_argument("--frozen-root", type=Path, default=None)
    parser.add_argument("--encoder", type=Path, default=DEFAULT_ENCODER)
    parser.add_argument("--smoke-test", action="store_true", help="use the first 12 rows only")
    parser.add_argument(
        "--group-by-author",
        action="store_true",
        help=("stricter sensitivity grouping: same photographer/cattery in one group. "
              "Explicit manifest individual_id/cattery_id values always group regardless."),
    )
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)

    frozen_root = args.frozen_root or (FROZEN_ROOT / args.version)
    if not args.encoder.exists():
        raise SystemExit(
            f"BioCLIP vision weights not found at {args.encoder}. Install with "
            "backend\\.venv\\Scripts\\python.exe backend\\scripts\\setup_identification_models.py --bioclip"
        )
    result = run_experiment(
        frozen_root,
        experiment_id=args.experiment_id,
        encoder_path=args.encoder,
        smoke_test=args.smoke_test,
        group_by_author=args.group_by_author,
    )
    metrics = result["metrics"]
    if args.json:
        print(json.dumps(result, indent=2, ensure_ascii=False))
        return 0

    print(f"experiment {result['config']['experiment_id']} on {metrics['n']} images / {metrics['groups']} groups")
    for name in ("five_fold", "leave_one_group_out"):
        pooled = metrics[name]["pooled"]
        print(
            f"  {name:20} accuracy={pooled['accuracy']:.1%} "
            f"macro_f1={pooled['macro_f1']:.3f} n={pooled['n']}"
        )
    print(f"  majority-class accuracy: {metrics['majority_class_accuracy']:.1%}")
    baseline = metrics["production_baseline_on_same_rows"]
    if baseline.get("available"):
        print(
            f"  production top-1: {baseline['top1_accuracy']:.1%}; "
            f"asserted accuracy: {baseline['asserted_accuracy']:.1%} "
            f"at {baseline['asserted']} assertions"
        )
    print(f"  artifacts: {result['directory']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
