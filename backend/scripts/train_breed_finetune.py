#!/usr/bin/env python
"""Partially fine-tune BioCLIP ViT-B/16 on the v2 train partition.

Phase 2 of the Dataset v2 comparison. Run in the export environment::

    .model-export\\Scripts\\python.exe backend\\scripts\\train_breed_finetune.py \
        --train-root ... --val-root ... --test-root ... --output records.json

Only the last ``--last-blocks`` visual transformer blocks, the visual
LayerNorm/projection and a new linear breed head are trained; the text tower
and the rest of the visual tower stay frozen. Epochs are fixed a priori (no
validation-based checkpoint selection): validation is reserved for
abstention-threshold calibration in ``compare_breed_models.py``.
"""
from __future__ import annotations

import argparse
import json
import random
import sys
from collections import Counter
from pathlib import Path
from typing import Any, Dict, List, Sequence

import numpy as np
from PIL import Image

REPO = Path(__file__).resolve().parents[2]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from backend.app.services.license_exclusions import filter_license_excluded  # noqa: E402

SEED = 20261207
BIOCLIP_MODEL = "hf-hub:imageomics/bioclip"


def _read_jsonl(path: Path) -> List[Dict[str, Any]]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def _load_split(name: str, root: Path) -> Dict[str, Any]:
    return {"name": name, "root": root,
            "rows": filter_license_excluded(_read_jsonl(root / "manifest.jsonl"))}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--train-root", type=Path, required=True)
    parser.add_argument("--val-root", type=Path, required=True)
    parser.add_argument("--test-root", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--checkpoint", type=Path, default=None,
                        help="optional .pt checkpoint path (model + head state)")
    parser.add_argument("--epochs", type=int, default=8)
    parser.add_argument("--last-blocks", type=int, default=2)
    parser.add_argument("--batch-size", type=int, default=16)
    parser.add_argument("--lr-head", type=float, default=1e-3)
    parser.add_argument("--lr-encoder", type=float, default=1e-5)
    parser.add_argument("--weight-decay", type=float, default=0.01)
    parser.add_argument("--seed", type=int, default=SEED)
    args = parser.parse_args(argv)

    try:
        import torch
        import open_clip
    except ImportError as exc:  # pragma: no cover - environment dependent
        raise SystemExit(
            f"fine-tuning needs torch + open_clip_torch (missing: {exc}). "
            "Run with .model-export\\Scripts\\python.exe (see README model setup)."
        ) from exc

    random.seed(args.seed)
    np.random.seed(args.seed)
    torch.manual_seed(args.seed)
    torch.use_deterministic_algorithms(False)
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    print(f"device: {device}")

    splits = {
        "train": _load_split("train", args.train_root),
        "val": _load_split("val", args.val_root),
        "test": _load_split("test", args.test_root),
    }
    classes = sorted({row["breed_id"] for row in splits["train"]["rows"]})
    class_index = {label: index for index, label in enumerate(classes)}
    counts = Counter(row["breed_id"] for row in splits["train"]["rows"])
    missing = [label for label in classes if counts[label] == 0]
    if missing:
        raise SystemExit(f"train partition has no rows for: {missing}")

    model, train_preprocess, val_preprocess = open_clip.create_model_and_transforms(BIOCLIP_MODEL)
    model.to(device)
    # Freeze everything, then unfreeze the visual tail + projection.
    for param in model.parameters():
        param.requires_grad = False
    visual = model.visual
    blocks = visual.transformer.resblocks
    last_blocks = blocks[-args.last_blocks:] if args.last_blocks > 0 else []
    trainable_encoder: List[Any] = []
    for block in last_blocks:
        for param in block.parameters():
            param.requires_grad = True
            trainable_encoder.append(param)
    for module in (visual.ln_post,):
        for param in module.parameters():
            param.requires_grad = True
            trainable_encoder.append(param)
    if getattr(visual, "proj", None) is not None:
        visual.proj.requires_grad = True
        trainable_encoder.append(visual.proj)
    embed_dim = int(visual.proj.shape[1])
    head = torch.nn.Linear(embed_dim, len(classes)).to(device)
    for param in head.parameters():
        param.requires_grad = True

    class BreedDataset(torch.utils.data.Dataset):
        def __init__(self, split: Dict[str, Any], preprocess, augment: bool):
            self.split = split
            self.preprocess = preprocess
            self.augment = augment
            self.epoch = 0

        def __len__(self):
            return len(self.split["rows"])

        def __getitem__(self, index):
            row = self.split["rows"][index]
            with Image.open(self.split["root"] / row["file"]) as image:
                image = image.convert("RGB")
                if self.augment:
                    rng = random.Random(args.seed + self.epoch * 100003 + index)
                    if rng.random() < 0.5:
                        image = image.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
                tensor = self.preprocess(image)
            return tensor, class_index[row["breed_id"]]

    train_dataset = BreedDataset(splits["train"], train_preprocess, augment=True)
    val_dataset = BreedDataset(splits["val"], val_preprocess, augment=False)
    test_dataset = BreedDataset(splits["test"], val_preprocess, augment=False)

    total = sum(counts.values())
    class_weights = torch.tensor(
        [total / (len(classes) * counts[label]) for label in classes],
        dtype=torch.float32, device=device)
    class_weights = class_weights / class_weights.mean()
    criterion = torch.nn.CrossEntropyLoss(weight=class_weights, label_smoothing=0.05)
    optimizer = torch.optim.AdamW([
        {"params": list(head.parameters()), "lr": args.lr_head, "weight_decay": 0.0},
        {"params": trainable_encoder, "lr": args.lr_encoder,
         "weight_decay": args.weight_decay},
    ])

    def evaluate(dataset) -> Dict[str, float]:
        model.eval()
        head.eval()
        loader = torch.utils.data.DataLoader(
            dataset, batch_size=args.batch_size, shuffle=False, num_workers=0)
        correct = 0
        seen = 0
        with torch.no_grad():
            for tensors, labels in loader:
                tensors = tensors.to(device)
                logits = head(model.encode_image(tensors))
                predicted = logits.argmax(dim=1).cpu()
                correct += int((predicted == labels).sum())
                seen += len(labels)
        return {"n": seen, "accuracy": round(correct / seen, 4) if seen else 0.0}

    history = []
    for epoch in range(1, args.epochs + 1):
        train_dataset.epoch = epoch
        model.train()
        head.train()
        generator = torch.Generator().manual_seed(args.seed + epoch)
        loader = torch.utils.data.DataLoader(
            train_dataset, batch_size=args.batch_size, shuffle=True,
            generator=generator, num_workers=0)
        running_loss = 0.0
        batches = 0
        for tensors, labels in loader:
            tensors = tensors.to(device)
            labels = labels.to(device)
            optimizer.zero_grad(set_to_none=True)
            embeddings = model.encode_image(tensors)
            logits = head(embeddings)
            loss = criterion(logits, labels)
            loss.backward()
            optimizer.step()
            running_loss += float(loss.item())
            batches += 1
        val_metrics = evaluate(val_dataset)
        history.append({"epoch": epoch, "train_loss": round(running_loss / max(1, batches), 4),
                        **{f"val_{k}": v for k, v in val_metrics.items()}})
        print(f"epoch {epoch}: loss={history[-1]['train_loss']:.4f} "
              f"val_acc={val_metrics['accuracy']:.1%}")

    def predict_records(dataset, rows: Sequence[Dict[str, Any]]) -> List[Dict[str, Any]]:
        model.eval()
        head.eval()
        loader = torch.utils.data.DataLoader(
            dataset, batch_size=args.batch_size, shuffle=False, num_workers=0)
        probabilities = []
        with torch.no_grad():
            for tensors, _labels in loader:
                logits = head(model.encode_image(tensors.to(device)))
                probabilities.append(
                    torch.softmax(logits, dim=1).cpu().numpy().astype(np.float64))
        matrix = np.concatenate(probabilities) if probabilities else np.zeros((0, len(classes)))
        return [
            {"id": row["id"], "breed_id": row["breed_id"],
             "scores": {label: round(float(matrix[i, index]), 6)
                        for index, label in enumerate(classes)}}
            for i, row in enumerate(rows)
        ]

    payload = {
        "classes": classes,
        "models": {
            "fine_tuned_bioclip": {
                "available": True,
                "val_records": predict_records(val_dataset, splits["val"]["rows"]),
                "test_records": predict_records(test_dataset, splits["test"]["rows"]),
                "training": {
                    "base_model": BIOCLIP_MODEL,
                    "epochs": args.epochs,
                    "last_blocks": args.last_blocks,
                    "batch_size": args.batch_size,
                    "lr_head": args.lr_head,
                    "lr_encoder": args.lr_encoder,
                    "weight_decay": args.weight_decay,
                    "seed": args.seed,
                    "train_images": len(splits["train"]["rows"]),
                    "class_counts": dict(sorted(counts.items())),
                    "history": history,
                    "device": str(device),
                },
            }
        },
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    if args.checkpoint:
        args.checkpoint.parent.mkdir(parents=True, exist_ok=True)
        torch.save({
            "model_state": model.state_dict(),
            "head_state": head.state_dict(),
            "classes": classes,
            "config": payload["models"]["fine_tuned_bioclip"]["training"],
        }, args.checkpoint)
        print(f"checkpoint: {args.checkpoint}")
    print(f"wrote {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
