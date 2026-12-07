#!/usr/bin/env python
"""Calibrate abstention on validation and compare models on the v2 test set.

Phase 3 of the Dataset v2 comparison. Inputs are score-record files from
``evaluate_breed_candidates.py`` (shipped classifier + frozen-encoder head)
and ``train_breed_finetune.py`` (fine-tuned BioCLIP). Confidence/margin
thresholds are selected on validation records only, then applied unchanged
to the test lockbox. No production threshold, weight or inference code is
modified; outputs are experiment artifacts.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Mapping, Optional, Sequence

REPO = Path(__file__).resolve().parents[2]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from backend.app.services.breed_abstention import (  # noqa: E402
    calibrate_abstention, candidate_and_margin, evaluate_with_calibration,
    threshold_metrics, wilson_interval,
)
from backend.app.services.breed_training_audit import classification_metrics  # noqa: E402

MODEL_MARGIN_BASIS = {
    "shipped_classifier": ("overall", True),
    "frozen_bioclip_head": ("breed", False),
    "fine_tuned_bioclip": ("breed", False),
}
MODEL_DISPLAY = {
    "shipped_classifier": "Shipped breed classifier",
    "frozen_bioclip_head": "Frozen BioCLIP head",
    "fine_tuned_bioclip": "Fine-tuned BioCLIP (partial)",
}


def _file_sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _top_prediction(record: Mapping[str, Any]) -> Optional[str]:
    return candidate_and_margin(record, margin_basis="breed")["candidate"]


def _top3(record: Mapping[str, Any]) -> List[str]:
    raw = record.get("scores")
    entries: List[Dict[str, Any]] = []
    if isinstance(raw, Mapping):
        entries = [{"breed_id": k, "score": v} for k, v in raw.items()]
    elif isinstance(raw, Sequence):
        entries = [e for e in raw if e.get("breed_id")]
    entries.sort(key=lambda e: float(e.get("score") or 0.0), reverse=True)
    seen: List[str] = []
    for entry in entries:
        breed = str(entry["breed_id"])
        if breed not in seen:
            seen.append(breed)
        if len(seen) >= 3:
            break
    return seen


def _ranking_metrics(records: Sequence[Mapping[str, Any]], labels: Sequence[str]) -> Dict[str, Any]:
    truths = [str(r.get("breed_id")) for r in records]
    predictions = [_top_prediction(r) for r in records]
    metrics = classification_metrics(truths, predictions, list(labels)) if records else {
        "n": 0, "correct": 0, "accuracy": 0.0, "macro_f1": 0.0, "per_label": {}}
    top3_correct = sum(1 for r in records if str(r.get("breed_id")) in _top3(r))
    return {
        **metrics,
        "top3_accuracy": round(top3_correct / len(records), 4) if records else 0.0,
        "accuracy_wilson_95": wilson_interval(int(metrics.get("correct", 0)), len(records)),
    }


def _production_metrics(records: Sequence[Mapping[str, Any]], labels: Sequence[str]) -> Dict[str, Any]:
    truths = [str(r.get("breed_id")) for r in records]
    predictions = [r.get("production_asserted") for r in records]
    metrics = classification_metrics(truths, predictions, list(labels)) if records else {
        "n": 0, "correct": 0, "accuracy": 0.0, "macro_f1": 0.0, "per_label": {}}
    asserted = sum(1 for p in predictions if p is not None)
    correct = sum(1 for t, p in zip(truths, predictions) if p is not None and p == t)
    return {
        **metrics,
        "asserted": asserted,
        "asserted_correct": correct,
        "coverage": round(asserted / len(records), 4) if records else 0.0,
        "asserted_precision": round(correct / asserted, 4) if asserted else 0.0,
        "asserted_precision_wilson_95": wilson_interval(correct, asserted),
    }


def _slim(metrics: Mapping[str, Any]) -> Dict[str, Any]:
    return {k: metrics[k] for k in (
        "n", "correct", "accuracy", "macro_f1", "asserted", "asserted_correct",
        "coverage", "asserted_precision", "abstentions", "per_label", "confusion")
        if k in metrics}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--candidates", type=Path, required=True,
                        help="records from evaluate_breed_candidates.py")
    parser.add_argument("--finetune-records", type=Path, default=None)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--min-precision", type=float, default=0.90)
    parser.add_argument("--min-asserted-per-breed", type=int, default=3)
    args = parser.parse_args(argv)

    candidate_payload = json.loads(args.candidates.read_text(encoding="utf-8"))
    classes = list(candidate_payload.get("classes") or [])
    models: Dict[str, Any] = dict(candidate_payload.get("models") or {})
    sources = {args.candidates.name: _file_sha256(args.candidates)}
    if args.finetune_records:
        fine = json.loads(args.finetune_records.read_text(encoding="utf-8"))
        for name, payload in (fine.get("models") or {}).items():
            models[name] = payload
        sources[args.finetune_records.name] = _file_sha256(args.finetune_records)
    if not classes:
        raise SystemExit("candidate records contain no classes")

    results: Dict[str, Any] = {}
    for name, payload in models.items():
        if not payload.get("available", True):
            results[name] = {"available": False}
            continue
        margin_basis, veto = MODEL_MARGIN_BASIS.get(name, ("breed", False))
        val_records = list(payload.get("val_records") or [])
        test_records = list(payload.get("test_records") or [])
        calibration = calibrate_abstention(
            val_records, classes,
            min_precision=args.min_precision,
            min_asserted_per_breed=args.min_asserted_per_breed,
            margin_basis=margin_basis,
            veto_non_breed_top=veto,
        )
        calibrated_test = evaluate_with_calibration(test_records, classes, calibration)
        entry: Dict[str, Any] = {
            "available": True,
            "display_name": MODEL_DISPLAY.get(name, name),
            "training": payload.get("training"),
            "model_info": payload.get("model_info"),
            "val_ranking": _ranking_metrics(val_records, classes),
            "test_ranking": _ranking_metrics(test_records, classes),
            "calibration": calibration,
            "test_calibrated": {
                **_slim(calibrated_test),
                "asserted_precision_wilson_95": wilson_interval(
                    int(calibrated_test.get("asserted_correct", 0)),
                    int(calibrated_test.get("asserted", 0))),
            },
            "val_calibrated": _slim(threshold_metrics(
                val_records, classes,
                confidence=float(calibration["global"]["confidence"]),
                margin=float(calibration["global"]["margin"]),
                per_breed=calibration.get("per_breed"),
                margin_basis=margin_basis, veto_non_breed_top=veto,
            )),
        }
        if name == "shipped_classifier":
            entry["production_thresholds"] = payload.get("production_thresholds")
            entry["val_production"] = _production_metrics(val_records, classes)
            entry["test_production"] = _production_metrics(test_records, classes)
        results[name] = entry

    report = {
        "created_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "classes": classes,
        "splits": candidate_payload.get("splits"),
        "independence": candidate_payload.get("independence"),
        "source_record_sha256": sources,
        "calibration_policy": {
            "selected_on": "validation records only",
            "min_precision": args.min_precision,
            "min_asserted_per_breed": args.min_asserted_per_breed,
            "objective": "maximise macro-F1 at the precision target, then coverage",
        },
        "models": results,
        "limitations": [
            "Test labels are single-reviewer visual reviews of public/breeder photos, not pedigrees.",
            "Thresholds are chosen on small validation sets; per-breed pairs with thin support are flagged.",
            "Asserted precision is not a calibrated probability; scores remain model-specific.",
            "No production threshold or weight is changed by this comparison.",
        ],
    }
    args.output_dir.mkdir(parents=True, exist_ok=True)
    (args.output_dir / "metrics.json").write_text(
        json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    (args.output_dir / "config.json").write_text(json.dumps({
        "created_at": report["created_at"],
        "inputs": sources,
        "calibration_policy": report["calibration_policy"],
        "models": sorted(results),
    }, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    lines = [
        "# Breed Model Comparison — Dataset v2",
        "",
        f"Generated: {report['created_at']} · Test lockbox: evaluated unchanged after validation-only calibration.",
        "",
        "| Model | Test top-1 | Test top-3 | Calibrated coverage | Calibrated precision | Calibrated macro-F1 |",
        "| --- | ---: | ---: | ---: | ---: | ---: |",
    ]
    for name, entry in results.items():
        if not entry.get("available"):
            lines.append(f"| {MODEL_DISPLAY.get(name, name)} | unavailable | | | | |")
            continue
        ranking = entry["test_ranking"]
        calibrated = entry["test_calibrated"]
        lines.append(
            f"| {entry['display_name']} | {ranking['accuracy']:.1%} | "
            f"{ranking['top3_accuracy']:.1%} | {calibrated['coverage']:.1%} | "
            f"{calibrated['asserted_precision']:.1%} "
            f"({calibrated['asserted_correct']}/{calibrated['asserted']}) | "
            f"{calibrated['macro_f1']:.3f} |"
        )
        if "test_production" in entry:
            prod = entry["test_production"]
            lines.append(
                f"| {entry['display_name']} (production thresholds) | {ranking['accuracy']:.1%} | "
                f"{ranking['top3_accuracy']:.1%} | {prod['coverage']:.1%} | "
                f"{prod['asserted_precision']:.1%} ({prod['asserted_correct']}/{prod['asserted']}) | "
                f"{prod['macro_f1']:.3f} |"
            )
    lines += ["", "## Limitations", ""]
    lines += [f"- {item}" for item in report["limitations"]]
    lines.append("")
    (args.output_dir / "summary.md").write_text("\n".join(lines), encoding="utf-8")

    for name, entry in results.items():
        if not entry.get("available"):
            print(f"{name}: unavailable")
            continue
        ranking = entry["test_ranking"]
        calibrated = entry["test_calibrated"]
        print(f"{name}: test top1={ranking['accuracy']:.1%} top3={ranking['top3_accuracy']:.1%} "
              f"calibrated precision={calibrated['asserted_precision']:.1%} "
              f"at coverage={calibrated['coverage']:.1%}")
    print(f"artifacts: {args.output_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
