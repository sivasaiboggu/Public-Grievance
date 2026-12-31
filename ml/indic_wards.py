"""Train eight independent heads on local IndicBERT features. Never install into the app."""

import json
from pathlib import Path

import numpy as np
import torch
from app.ml.indic import encoder
from sklearn.linear_model import LogisticRegression
from ward_benchmark import classes, evaluate, prepare


def train():
    torch.set_num_threads(5)
    rows = sorted(prepare(), key=lambda r: len(r[0]))
    embed, (scale, bias) = encoder(Path("datasets/indic"))
    chunks = []
    for i in range(0, len(rows), 48):
        x = embed([r[0] for r in rows[i : i + 48]])
        chunks.append((x * scale + bias).numpy())
        if i % 960 == 0:
            print(i, flush=True)
    x = np.concatenate(chunks)
    tr, val, test = [
        np.array([r[-1] == f for r in rows]) for f in ("train", "validation", "test")
    ]
    metrics = {}
    weights = {}
    for code in classes:
        y = np.array([r[2] == code for r in rows])
        clf = LogisticRegression(
            class_weight="balanced", C=0.1, max_iter=1000, random_state=42
        ).fit(x[tr], y[tr])
        scores = clf.predict_proba(x[val])[:, 1]
        t = max(
            np.arange(1, 20) / 20, key=lambda t: evaluate(y[val], scores >= t)["f1"]
        )
        metrics[code] = dict(
            threshold=float(t),
            **evaluate(y[test], clf.predict_proba(x[test])[:, 1] >= t),
        )
        weights[code] = np.r_[clf.coef_[0], clf.intercept_[0], t]
    np.savez("checkpoints/indic-wards.npz", **weights)
    Path("ml/indic_wards.json").write_text(
        json.dumps(
            {
                "model": "IndicBERTv2 frozen, 32 tokens",
                "release": False,
                "metrics": metrics,
            },
            indent=2,
        )
        + "\n"
    )


if __name__ == "__main__":
    train()
