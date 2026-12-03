#!/usr/bin/env python
"""Probe the shipped feline-detection stage on dark- and normal-coated felids.

Diagnostic only. Loads the same provider selection as production, runs the
unmodified BioCLIP + ImageNet gate, and records every intermediate decision:

* BioCLIP's best cat similarity, best non-feline prompt similarity and margin.
* The ImageNet gate's top class, aggregate feline mass and gate decision.
* Content-conflict resolution and the final pipeline status/reason.

Optional ``--variants`` apply label-preserving image transforms (brightness,
contrast, centre crop, greyscale) to test *why* detection fails. They are never
written back to the source images and never change production behaviour.

Usage
-----
    backend\\.venv\\Scripts\\python.exe backend\\scripts\\probe_felid_detection.py \
        --images C:\\path\\to\\images --index C:\\path\\to\\probe_set.json \
        --output C:\\path\\to\\results.json --variants none,brighten,equalize
"""

from __future__ import annotations

import argparse
import asyncio
import json
import sys
from collections import Counter
from pathlib import Path
from typing import Any, Dict, List

from PIL import Image, ImageOps

REPO = Path(__file__).resolve().parents[2]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from backend.app.config import settings  # noqa: E402
from backend.app.services.identification.imagenet_gate import (  # noqa: E402
    FELINE_IMAGENET_LABELS,
)
from backend.app.services.identification.pipeline import IdentificationPipeline  # noqa: E402

#: Diagnostic transforms. ``none`` is the production input path.
VARIANTS = ("none", "brighten", "darken", "equalize", "autocontrast", "crop60", "gray")


def _gamma(image: Image.Image, gamma: float) -> Image.Image:
    lut = [min(255, max(0, round((i / 255.0) ** gamma * 255))) for i in range(256)]
    return image.point(lut * 3)


def apply_variant(image: Image.Image, variant: str) -> Image.Image:
    if variant == "none":
        return image
    if variant == "brighten":
        return _gamma(image, 0.55)
    if variant == "darken":
        return _gamma(image, 1.8)
    if variant == "equalize":
        return ImageOps.equalize(image)
    if variant == "autocontrast":
        return ImageOps.autocontrast(image, cutoff=1)
    if variant == "crop60":
        width, height = image.size
        box = (
            int(width * 0.2),
            int(height * 0.2),
            int(width * 0.8),
            int(height * 0.8),
        )
        return image.crop(box)
    if variant == "gray":
        return ImageOps.grayscale(image).convert("RGB")
    raise ValueError(f"Unknown variant {variant!r}; choose from {VARIANTS}")


def _round(value: Any, digits: int = 4) -> Any:
    return round(float(value), digits) if isinstance(value, (int, float)) else value


def _raw_diagnostics(classifier: Any, image: Image.Image) -> Dict[str, Any]:
    raw = classifier.predict_sync(image)
    gate = raw.diagnostics.get("imagenet_gate") or {}
    cat_candidates = raw.diagnostics.get("cat_candidates") or []
    top_cat = cat_candidates[0] if cat_candidates else {}
    return {
        "provider": raw.model_name,
        "bioclip": {
            "feline_detected_after_gate_merge": raw.feline_detected,
            "feline_evidence": _round(raw.feline_evidence),
            "margin_pass": float(raw.feline_evidence) >= settings.feline_margin_threshold,
            "species_similarity_pass": float(top_cat.get("score") or 0.0)
            >= settings.bioclip_min_wild_similarity,
            "top_cat_species": top_cat.get("species_id"),
            "top_cat_similarity": top_cat.get("score"),
            "top_non_feline": raw.non_feline_label,
            "top_non_feline_similarity": _round(raw.non_feline_score),
            "content_conflict": bool(raw.content_conflict),
            "cat_candidates": cat_candidates[:5],
        },
        "gate": {
            "available": bool(gate),
            "feline_detected": gate.get("feline_detected"),
            "feline_probability": gate.get("feline_probability"),
            "top_label": gate.get("top_label"),
            "top_probability": gate.get("top_probability"),
            "non_feline_label": gate.get("non_feline_label"),
            "non_feline_probability": gate.get("non_feline_probability"),
            "feline_evidence": gate.get("feline_evidence"),
            "top_feline_class": gate.get("top_label") in FELINE_IMAGENET_LABELS,
            "top_predictions": [
                {"label": p.get("label"), "score": p.get("score"), "is_felid": p.get("is_felid")}
                for p in (gate.get("predictions") or [])[:8]
            ],
        },
        "notes": raw.notes,
    }


def run_variant(
    pipe: IdentificationPipeline,
    classifier: Any,
    images_dir: Path,
    records: List[Dict[str, Any]],
    variant: str,
) -> List[Dict[str, Any]]:
    rows: List[Dict[str, Any]] = []
    for record in records:
        path = images_dir / record["file"]
        with Image.open(path) as handle:
            image = apply_variant(handle.convert("RGB"), variant)
        result = asyncio.run(pipe.identify(image, {"filename": path.name}))
        raw = _raw_diagnostics(classifier, image)
        top = result.top_candidate
        rows.append(
            {
                "file": record["file"],
                "label": record["label"],
                "title": record.get("title"),
                "license": record.get("license"),
                "source_url": record.get("descurl"),
                "variant": variant,
                "image_size": list(image.size),
                "status": result.status.value,
                "top_species": top.species_id if top else None,
                "top_common_name": top.common_name if top else None,
                "top_score": _round(top.confidence_score) if top else None,
                "uncertainty_note": result.uncertainty_note,
                "quality": dict(result.quality or {}),
                "raw": raw,
            }
        )
    return rows


def summarise(rows: List[Dict[str, Any]]) -> Dict[str, Any]:
    by_label: Dict[str, Dict[str, Any]] = {}
    for label in sorted({row["label"] for row in rows}):
        subset = [row for row in rows if row["label"] == label]
        statuses = Counter(row["status"] for row in subset)
        by_label[label] = {
            "n": len(subset),
            "statuses": dict(statuses),
            "non_feline_rate": round(statuses.get("non_feline_detected", 0) / len(subset), 4),
            "unable_rate": round(statuses.get("unable_to_identify", 0) / len(subset), 4),
            "conflict_rate": round(
                sum(row["raw"]["bioclip"]["content_conflict"] for row in subset) / len(subset), 4
            ),
            "gate_detected_rate": round(
                sum(bool(row["raw"]["gate"]["feline_detected"]) for row in subset) / len(subset), 4
            ),
            "bioclip_margin_pass_rate": round(
                sum(bool(row["raw"]["bioclip"]["margin_pass"]) for row in subset) / len(subset), 4
            ),
            "species_similarity_pass_rate": round(
                sum(bool(row["raw"]["bioclip"]["species_similarity_pass"]) for row in subset)
                / len(subset),
                4,
            ),
            "mean_bioclip_evidence": round(
                sum(float(row["raw"]["bioclip"]["feline_evidence"] or 0.0) for row in subset)
                / len(subset),
                4,
            ),
            "mean_gate_mass": round(
                sum(float(row["raw"]["gate"]["feline_probability"] or 0.0) for row in subset)
                / len(subset),
                4,
            ),
            "mean_top_cat_similarity": round(
                sum(float(row["raw"]["bioclip"]["top_cat_similarity"] or 0.0) for row in subset)
                / len(subset),
                4,
            ),
            "top_species": dict(Counter(row["top_species"] or "none" for row in subset)),
        }
    return {
        "status_counts": dict(Counter(row["status"] for row in rows)),
        "by_label": by_label,
        "rows": rows,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--images", type=Path, required=True)
    parser.add_argument("--index", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument(
        "--variants",
        default="none",
        help=f"Comma-separated transforms from {', '.join(VARIANTS)}",
    )
    args = parser.parse_args()

    variants = [item.strip() for item in args.variants.split(",") if item.strip()]
    unknown = set(variants) - set(VARIANTS)
    if unknown:
        raise SystemExit(f"Unknown variants: {sorted(unknown)}")

    records = json.loads(args.index.read_text(encoding="utf-8"))
    pipe = IdentificationPipeline()
    if not pipe.is_ready:
        raise SystemExit(f"Identification provider is unavailable: {pipe.model_info}")
    classifier = pipe._classifier
    if not hasattr(classifier, "embeddings") or getattr(classifier, "gate", None) is None:
        raise SystemExit(
            "This probe requires the BioCLIP provider with the ImageNet gate; "
            f"active provider is {pipe.active_provider_name!r}."
        )

    report: Dict[str, Any] = {
        "provider": pipe.model_info,
        "localisation": "none (whole-image classifiers; the gate emits no bounding box)",
        "thresholds": {
            "feline_margin_threshold": 0.04,
            "gate_aggregate_mass_threshold": 0.20,
            "gate_confirmation_mass": 0.40,
            "gate_confirmation_bioclip_evidence_floor": -0.05,
        },
        "n": len(records),
        "variants": {},
    }
    for variant in variants:
        rows = run_variant(pipe, classifier, args.images, records, variant)
        summary = summarise(rows)
        report["variants"][variant] = summary
        print(f"[{variant}] statuses={summary['status_counts']}")
        for label, s in summary["by_label"].items():
            print(
                f"  {label:22s} n={s['n']} non_feline={s['non_feline_rate']:.2f} "
                f"gate={s['gate_detected_rate']:.2f} margin={s['bioclip_margin_pass_rate']:.2f} "
                f"evidence={s['mean_bioclip_evidence']:+.3f} mass={s['mean_gate_mass']:.3f}"
            )

    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"wrote {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
