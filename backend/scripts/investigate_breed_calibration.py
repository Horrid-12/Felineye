#!/usr/bin/env python
"""Investigate breed calibration transfer (validation → independent test).

Consumes an existing comparison artifact. Threshold selection is repeated on
validation records only; the test lockbox is evaluated once and is never used
to choose a configuration, threshold or breed pair. No model is trained and no
production threshold is read or written.

Usage (repo root)::

    backend\\.venv\\Scripts\\python.exe backend\\scripts\\investigate_breed_calibration.py
    backend\\.venv\\Scripts\\python.exe backend\\scripts\\investigate_breed_calibration.py \
        --experiment backend/experiments/breed-v2-comparison-2026-12-07 \
        --out backend/experiments/breed-v3-calibration-2026-12-07
"""
from __future__ import annotations

import argparse
import json
import sys
from collections import defaultdict
from pathlib import Path
from typing import Any, Dict, List, Mapping, Sequence

REPO = Path(__file__).resolve().parents[2]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from backend.app.services.breed_abstention import (  # noqa: E402
    calibrate_abstention, candidate_and_margin, evaluate_with_calibration,
    truth_of,
)
from backend.app.services.breed_dataset import load_manifest  # noqa: E402
from backend.app.services.license_exclusions import filter_license_excluded  # noqa: E402
from backend.app.services.breed_v3 import (  # noqa: E402
    calibration_diagnostics, source_shift,
)

DEFAULT_EXPERIMENT = REPO / "backend/experiments/breed-v2-comparison-2026-12-07"
DEFAULT_SPLITS = {
    "val": REPO / "backend/datasets/frozen/breed-v2-val-freeze-2026-12-07",
    "test": REPO / "backend/datasets/frozen/breed-v2-test-freeze-2026-12-07",
}


def _model_records(experiment: Path) -> Dict[str, Dict[str, Any]]:
    models: Dict[str, Dict[str, Any]] = {}
    candidate_path = experiment / "candidate_records.json"
    if candidate_path.exists():
        payload = json.loads(candidate_path.read_text(encoding="utf-8"))
        for name, model in (payload.get("models") or {}).items():
            if model.get("available"):
                models[name] = model
    finetune_path = experiment / "finetune_records.json"
    if finetune_path.exists():
        payload = json.loads(finetune_path.read_text(encoding="utf-8"))
        for name, model in (payload.get("models") or {}).items():
            if model.get("available"):
                models[name] = model
    return models


def _metadata(root: Path) -> Dict[str, Dict[str, Any]]:
    return {row["id"]: row for row in filter_license_excluded(
        load_manifest(root / "manifest.jsonl"))}


def _join(records: Sequence[Mapping[str, Any]],
          metadata: Mapping[str, Mapping[str, Any]]) -> List[Dict[str, Any]]:
    joined = []
    for record in records:
        row = metadata.get(str(record.get("id")), {})
        joined.append({
            **record,
            "source": row.get("source") or row.get("provider") or "unknown",
            "provider": row.get("provider"),
            "author": row.get("author"),
            "individual_id": row.get("individual_id"),
            "cattery_id": row.get("cattery_id"),
        })
    return joined


def _by_source(records: Sequence[Mapping[str, Any]]) -> Dict[str, Dict[str, Any]]:
    buckets: Dict[str, List[Mapping[str, Any]]] = defaultdict(list)
    for record in records:
        buckets[str(record.get("source") or "unknown")].append(record)
    output = {}
    for source, members in sorted(buckets.items()):
        correct = sum(
            1 for record in members if candidate_and_margin(record)["candidate"] == truth_of(record)
        )
        confidences = [
            float(candidate_and_margin(record)["confidence"] or 0.0)
            for record in members
        ]
        output[source] = {
            "n": len(members),
            "top1_correct": correct,
            "top1_accuracy": round(correct / len(members), 4),
            "mean_confidence": round(sum(confidences) / len(confidences), 4),
        }
    return output


def _display(path: Path) -> str:
    try:
        return path.resolve().relative_to(REPO).as_posix()
    except ValueError:
        return str(path)


def investigate(experiment: Path, splits: Mapping[str, Path]) -> Dict[str, Any]:
    metadata = {name: _metadata(root) for name, root in splits.items()}
    classes = ["manx", "norwegian-forest-cat", "siamese", "siberian", "tonkinese"]
    models = _model_records(experiment)
    report: Dict[str, Any] = {
        "generated": "2026-12-07",
        "experiment": _display(experiment),
        "threshold_selection_split": "validation only",
        "test_used_for_selection": False,
        "classes": classes,
        "splits": {name: _display(root) for name, root in splits.items()},
        "models": {},
    }
    for name, model in sorted(models.items()):
        val_records = _join(model.get("val_records") or [], metadata["val"])
        test_records = _join(model.get("test_records") or [], metadata["test"])
        if not val_records or not test_records:
            continue
        calibration = calibrate_abstention(val_records, classes, min_precision=0.90)
        validation_metrics = evaluate_with_calibration(val_records, classes, calibration)
        test_metrics = evaluate_with_calibration(test_records, classes, calibration)
        diagnostics = calibration_diagnostics(val_records, test_records, classes)
        report["models"][name] = {
            **diagnostics,
            "calibration": {
                "global": {
                    key: calibration["global"].get(key) for key in (
                        "confidence", "margin", "precision_target_met",
                        "min_precision", "min_asserted",
                    )
                },
                "per_breed": calibration["per_breed"],
            },
            "validation_calibrated": {
                **{
                    key: validation_metrics[key] for key in (
                        "accuracy", "macro_f1", "asserted", "asserted_correct",
                        "coverage", "asserted_precision",
                    )
                },
                "by_source": _by_source(val_records),
            },
            "test_calibrated": {
                **{
                    key: test_metrics[key] for key in (
                        "accuracy", "macro_f1", "asserted", "asserted_correct",
                        "coverage", "asserted_precision",
                    )
                },
                "by_source": _by_source(test_records),
                "per_label": test_metrics["per_label"],
            },
            "precision_transfer": {
                "validation": validation_metrics["asserted_precision"],
                "test": test_metrics["asserted_precision"],
                "drop": round(
                    validation_metrics["asserted_precision"]
                    - test_metrics["asserted_precision"], 4),
            },
        }
    report["source_shift"] = source_shift(
        list(metadata["val"].values()), list(metadata["test"].values()))
    return report


def _write_summary(report: Mapping[str, Any], path: Path) -> None:
    lines = [
        "# Breed Calibration Investigation",
        "",
        "Thresholds selected on validation only; the test lockbox is evaluated once.",
        "",
        "| Model | Val top-1 | Test top-1 | Val precision | Test precision | ECE val | ECE test | Conf KS |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for name, row in report["models"].items():
        lines.append(
            f"| {name} | {row['validation']['top1_accuracy']:.1%} "
            f"| {row['test']['top1_accuracy']:.1%} "
            f"| {row['validation_calibrated']['asserted_precision']:.1%} "
            f"| {row['test_calibrated']['asserted_precision']:.1%} "
            f"| {row['validation']['ece']:.3f} | {row['test']['ece']:.3f} "
            f"| {row['confidence_ks']:.3f} |"
        )
    lines += [
        "",
        f"Source JS divergence (val vs test): "
        f"{report['source_shift']['source_js_divergence']:.3f}",
        "",
        "## Per-breed test top-1",
        "",
        "| Model | " + " | ".join(report["classes"]) + " |",
        "| --- | " + " | ".join("---:" for _ in report["classes"]) + " |",
    ]
    for name, row in report["models"].items():
        cells = []
        for breed in report["classes"]:
            entry = row["test"]["per_breed"][breed]
            cells.append(f"{entry['correct']}/{entry['n']}")
        lines.append(f"| {name} | " + " | ".join(cells) + " |")
    lines += [
        "",
        "No production threshold or model weight was read or changed. "
        "Thin per-breed cells are not measurements.",
    ]
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--experiment", type=Path, default=DEFAULT_EXPERIMENT)
    parser.add_argument("--val-root", type=Path, default=DEFAULT_SPLITS["val"])
    parser.add_argument("--test-root", type=Path, default=DEFAULT_SPLITS["test"])
    parser.add_argument("--out", type=Path, default=None,
                        help="optional directory for calibration.json + summary.md")
    args = parser.parse_args(argv)
    report = investigate(args.experiment, {"val": args.val_root, "test": args.test_root})
    if args.out:
        args.out.mkdir(parents=True, exist_ok=True)
        (args.out / "calibration.json").write_text(
            json.dumps(report, indent=2), encoding="utf-8")
        _write_summary(report, args.out / "summary.md")
        print(f"wrote {args.out / 'calibration.json'} and summary.md")
    else:
        print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
