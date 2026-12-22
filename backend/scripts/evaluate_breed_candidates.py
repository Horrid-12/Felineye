#!/usr/bin/env python
"""Generate validation/test score records for shipped + frozen-head models.

Phase 1 of the Dataset v2 comparison (run in the backend venv, which has
onnxruntime but no torch). The frozen head is trained on the train partition
only. Output is a JSON record file consumed by ``compare_breed_models.py``;
the fine-tuned BioCLIP records come from ``train_breed_finetune.py``.
"""
from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from pathlib import Path
from typing import Any, Dict, List

import numpy as np
from PIL import Image

REPO = Path(__file__).resolve().parents[2]
SCRIPTS = REPO / "backend/scripts"
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

from backend.app.config import settings  # noqa: E402
from backend.app.services.license_exclusions import filter_license_excluded  # noqa: E402
from backend.app.services.breed_training_audit import normalize_title, read_jsonl  # noqa: E402
from backend.app.services.breed_v2_collection import author_matches_any  # noqa: E402
import train_breed_experiment as experiment  # noqa: E402


def _load_split(name: str, root: Path) -> Dict[str, Any]:
    manifest = filter_license_excluded(read_jsonl(root / "manifest.jsonl"))
    version = {}
    version_path = root / "dataset_version.json"
    if version_path.exists():
        version = json.loads(version_path.read_text(encoding="utf-8"))
    return {"name": name, "root": str(root), "version": version.get("version"),
            "rows": manifest}


def _independence(splits: Dict[str, Dict[str, Any]]) -> Dict[str, Any]:
    names = list(splits)
    overlaps: Dict[str, Any] = {}
    for index, left in enumerate(names):
        for right in names[index + 1:]:
            left_rows = splits[left]["rows"]
            right_rows = splits[right]["rows"]
            overlaps[f"{left}__{right}"] = {
                "sha256": sorted({r.get("sha256") for r in left_rows} & {r.get("sha256") for r in right_rows}),
                "id": sorted({r.get("id") for r in left_rows} & {r.get("id") for r in right_rows}),
                "title": sorted({
                    str(r.get("title")) for r in left_rows
                    if normalize_title(str(r.get("title") or "")) in {
                        normalize_title(str(x.get("title") or "")) for x in right_rows}
                }),
                "author": sorted({
                    str(r.get("id")) for r in left_rows
                    if author_matches_any(str(r.get("author") or ""), right_rows)
                }),
            }
    # Generic Commons titles (e.g. "Tonkinese Cat.jpg") collide across
    # different authors/images; leakage is sha/id/author overlap. Title
    # collisions are reported informationally only.
    clean = all(
        not v["sha256"] and not v["id"] and not v["author"]
        for v in overlaps.values()
    )
    return {"clean": clean, "pairwise_overlaps": overlaps,
            "counts": {name: len(data["rows"]) for name, data in splits.items()}}


def _embed_split(split: Dict[str, Any], encoder: Any) -> Dict[str, np.ndarray]:
    root = Path(split["root"])
    features: Dict[str, np.ndarray] = {}
    for index, row in enumerate(split["rows"], start=1):
        with Image.open(root / row["file"]) as image:
            features[row["id"]] = encoder.embed(image.convert("RGB"), experiment.TRAIN_VIEWS)
        if index % 25 == 0:
            print(f"  embedded {split['name']} {index}/{len(split['rows'])}")
    return features


def _score_records(rows, probabilities, classes) -> List[Dict[str, Any]]:
    records = []
    for row, probs in zip(rows, probabilities):
        records.append({
            "id": row["id"],
            "breed_id": row["breed_id"],
            "scores": {label: round(float(probs[index]), 6)
                       for index, label in enumerate(classes)},
        })
    return records


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--train-root", type=Path, required=True)
    parser.add_argument("--val-root", type=Path, required=True)
    parser.add_argument("--test-root", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--encoder", type=Path, default=experiment.DEFAULT_ENCODER)
    parser.add_argument("--skip-shipped", action="store_true")
    parser.add_argument("--skip-frozen-head", action="store_true")
    args = parser.parse_args(argv)

    splits = {
        "train": _load_split("train", args.train_root),
        "val": _load_split("val", args.val_root),
        "test": _load_split("test", args.test_root),
    }
    independence = _independence(splits)
    if not independence["clean"]:
        raise SystemExit(f"split independence check failed: {json.dumps(independence, indent=2)}")
    classes = sorted({row["breed_id"] for row in splits["train"]["rows"]})
    models: Dict[str, Any] = {}

    if not args.skip_frozen_head:
        encoder = experiment.BioclipEncoder(args.encoder)
        features = {name: _embed_split(data, encoder) for name, data in splits.items()}
        train_rows = splits["train"]["rows"]
        train_matrix = np.stack([features["train"][r["id"]] for r in train_rows])
        train_labels = [r["breed_id"] for r in train_rows]
        weights, bias = experiment.train_logistic_regression(
            train_matrix, train_labels, classes)
        model_records: Dict[str, Any] = {"available": True, "val_records": [], "test_records": []}
        for split_name in ("val", "test"):
            rows = splits[split_name]["rows"]
            matrix = np.stack([features[split_name][r["id"]] for r in rows])
            probabilities = experiment.predict_proba(matrix, weights, bias)
            model_records[f"{split_name}_records"] = _score_records(rows, probabilities, classes)
        models["frozen_bioclip_head"] = {
            **model_records,
            "training": {
                "train_images": len(train_rows),
                "class_counts": dict(sorted(Counter(train_labels).items())),
                "head": {"l2": experiment.L2, "learning_rate": experiment.LEARNING_RATE,
                         "steps": experiment.STEPS, "seed": experiment.SEED},
                "views": list(experiment.TRAIN_VIEWS),
            },
        }
        print("frozen head trained on train partition only")

    if not args.skip_shipped:
        from backend.app.services.identification.breed_classifier import BreedClassifier
        from backend.app.services.identification.policy import decide_breed

        classifier = BreedClassifier(
            settings.breed_model_path, settings.breed_labels_path,
            tta_enabled=settings.breed_tta_enabled)
        if not classifier.is_available:
            raise SystemExit(f"shipped breed classifier unavailable: {classifier.load_error}")
        shipped: Dict[str, Any] = {
            "available": True,
            "model_info": classifier.model_info,
            "production_thresholds": {
                "breed_min_confidence": settings.breed_min_confidence,
                "breed_min_margin": settings.breed_min_margin,
                "breed_confusable_margin": settings.breed_confusable_margin,
            },
            "val_records": [],
            "test_records": [],
        }
        for split_name in ("val", "test"):
            root = Path(splits[split_name]["root"])
            for row in splits[split_name]["rows"]:
                with Image.open(root / row["file"]) as image:
                    result = classifier.predict_sync(image.convert("RGB"))
                asserted, _reason = decide_breed(result.scores)
                shipped[f"{split_name}_records"].append({
                    "id": row["id"],
                    "breed_id": row["breed_id"],
                    "scores": [score.model_dump() for score in result.scores],
                    "production_asserted": asserted.breed_id if asserted else None,
                })
            print(f"shipped classifier scored {split_name}")
        models["shipped_classifier"] = shipped

    payload = {
        "classes": classes,
        "splits": {
            name: {"root": data["root"], "version": data["version"], "n": len(data["rows"]),
                   "breed_counts": dict(sorted(Counter(r["breed_id"] for r in data["rows"]).items()))}
            for name, data in splits.items()
        },
        "independence": independence,
        "models": models,
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"wrote {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
