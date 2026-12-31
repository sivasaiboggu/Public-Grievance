"""Fit independent EfficientNet heads on restored scenes plus RDD. Never auto-install."""

import csv
import json
from pathlib import Path

import numpy as np
import torch
from india_images import CACHE, MANIFEST
from PIL import Image
from sklearn.linear_model import LogisticRegression
from train_images import CODES, backbone
from ward_benchmark import evaluate


def extract(model, rows):
    target = CACHE / "b0"
    target.mkdir(exist_ok=True)
    missing = [
        r["sha256"] for r in rows if not (target / (r["sha256"] + ".npy")).exists()
    ]
    mean = torch.tensor([0.485, 0.456, 0.406])
    std = torch.tensor([0.229, 0.224, 0.225])
    with torch.inference_mode():
        for i in range(0, len(missing), 32):
            batch = missing[i : i + 32]
            x = []
            for digest in batch:
                with Image.open(CACHE / (digest + ".png")) as im:
                    x.append(np.asarray(im, dtype=np.float32) / 255)
            z = model(
                ((torch.from_numpy(np.stack(x)) - mean) / std).permute(0, 3, 1, 2)
            ).numpy()
            for key, vector in zip(batch, z, strict=True):
                np.save(target / (key + ".npy"), vector)
            if i % 320 == 0:
                print(i, len(missing), flush=True)
    return np.stack([np.load(target / (row["sha256"] + ".npy")) for row in rows])


def main():
    with MANIFEST.open() as f:
        rows = list(csv.DictReader(f))
    model = backbone(Path("datasets/efficientnet.pth"))
    x = extract(model, rows)
    train, val, test = [
        np.array([r["split"] == fold for r in rows])
        for fold in ("train", "validation", "test")
    ]
    results = {}
    weights = {}
    for code in CODES:
        y = np.array([r["label"] == code for r in rows])
        if not all(len(set(y[mask])) == 2 for mask in [train, val, test]):
            results[code] = {
                "status": "NOT RUN — missing positive or negative examples"
            }
            continue
        clf = LogisticRegression(
            C=0.1, class_weight="balanced", max_iter=1000, random_state=42
        ).fit(x[train], y[train])
        scores = clf.predict_proba(x[val])[:, 1]
        t = max(
            np.arange(1, 20) / 20,
            key=lambda v: (evaluate(y[val], scores >= v)["f1"], v),
        )
        results[code] = {
            "threshold": float(t),
            **evaluate(y[test], clf.predict_proba(x[test])[:, 1] >= t),
        }
        weights[code] = np.r_[clf.coef_[0], clf.intercept_[0], t]
    Path("checkpoints").mkdir(exist_ok=True)
    np.savez("checkpoints/india-b0.npz", **weights)
    Path("ml/india_metrics.json").write_text(json.dumps(results, indent=2) + "\n")
    print(results)


if __name__ == "__main__":
    main()
