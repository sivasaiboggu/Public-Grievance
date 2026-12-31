"""Train a paired-photo baseline only on independently adjudicated same-site outcomes."""

import csv
import hashlib
import json
from pathlib import Path

import numpy as np
import torch
from PIL import Image, ImageOps
from torch import nn
from ward_benchmark import evaluate

ROOT = Path("datasets/resolution")


def load_pairs(root):
    groups = {}
    photos = set()
    folds = {k: [] for k in ("train", "validation", "test")}
    with (root / "pairs.csv").open() as stream:
        for row in csv.DictReader(stream):
            site, split = row["site_id"].strip(), row["split"]
            if (
                not site
                or split not in folds
                or groups.setdefault(site, split) != split
            ):
                raise ValueError("Missing site or site shared across folds")
            if (
                row["same_site"] != "yes"
                or row["independent_review"] != "yes"
                or row["resolved"] not in ("0", "1")
            ):
                raise ValueError("Need reviewed same-site binary outcomes")
            pair = []
            for key in ("before", "after"):
                path = (root / row[key]).resolve()
                if not path.is_relative_to(root.resolve()):
                    raise ValueError("Photo outside dataset")
                with Image.open(path) as im:
                    digest = hashlib.sha256(
                        ImageOps.exif_transpose(im)
                        .convert("RGB")
                        .resize((64, 64))
                        .tobytes()
                    ).digest()
                if digest in photos:
                    raise ValueError("Repeated photo")
                photos.add(digest)
                pair.append(path)
            folds[split].append((*pair, int(row["resolved"])))
    if any({r[-1] for r in rows} != {0, 1} for rows in folds.values()):
        raise ValueError("Both outcomes required in every split")
    return folds


def train():
    if not (ROOT / "pairs.csv").exists():
        raise SystemExit(
            "NOT RUN. Missing independently reviewed datasets/resolution/pairs.csv"
        )
    parts = load_pairs(ROOT)
    from torchvision.models import EfficientNet_B0_Weights, efficientnet_b0

    torch.manual_seed(42)
    device = "cuda" if torch.cuda.is_available() else "cpu"
    weights = EfficientNet_B0_Weights.DEFAULT
    encoder = efficientnet_b0(weights=weights)
    encoder.classifier = nn.Identity()
    encoder.to(device).eval().requires_grad_(False)
    transform = weights.transforms()

    def image(path):
        with Image.open(path) as im:
            return transform(ImageOps.exif_transpose(im).convert("RGB"))

    def features(rows):
        batches = []
        for start in range(0, len(rows), 16):
            inputs = torch.stack(
                [image(p) for a, b, _ in rows[start : start + 16] for p in (a, b)]
            )
            x = encoder(inputs.to(device))
            a, b = x[::2], x[1::2]
            batches.append(torch.cat([a, b, b - a, a * b], 1))
        return torch.cat(batches), torch.tensor(
            [r[-1] for r in rows], device=device, dtype=torch.float32
        )

    (x, y), (v, w), (z, t) = map(features, parts.values())
    head = nn.Sequential(nn.Dropout(0.3), nn.Linear(x.size(1), 1)).to(device)
    opt = torch.optim.AdamW(head.parameters(), lr=0.001)
    loss = nn.BCEWithLogitsLoss(pos_weight=(1 - y).sum() / y.sum())
    best = float("inf")
    out = Path("checkpoints/resolution")
    out.mkdir(exist_ok=True, parents=True)
    for _ in range(20):
        head.train()
        for ids in torch.randperm(len(x)).split(32):
            opt.zero_grad()
            loss(head(x[ids]).flatten(), y[ids]).backward()
            opt.step()
        head.eval()
        with torch.no_grad():
            score = loss(head(v).flatten(), w).item()
        if score < best:
            best = score
            torch.save(head.state_dict(), out / "head.pt")
    head.load_state_dict(torch.load(out / "head.pt", weights_only=True))
    with torch.no_grad():
        val = head(v).flatten().sigmoid().cpu().numpy()
        threshold = max(
            np.arange(1, 20) / 20,
            key=lambda u: evaluate(w.cpu().numpy(), val >= u)["f1"],
        )
        pred = head(z).flatten().sigmoid().cpu().numpy() >= threshold
    report = dict(
        sizes={k: len(v) for k, v in parts.items()},
        threshold=float(threshold),
        release=False,
        **evaluate(t.cpu().numpy(), pred),
    )
    (out / "metrics.json").write_text(json.dumps(report, indent=2))


if __name__ == "__main__":
    train()
