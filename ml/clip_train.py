"""Fit scene classifiers with a fixed language prior. The website photos are diagnostics only."""

import json
from pathlib import Path

import numpy as np
from clip_features import OUT, scenes
from semantic_photo import PROMPTS, encode, setup
from sklearn.linear_model import LogisticRegression
from ward_benchmark import evaluate


def fit(x, rows, vectors):
    train, val = [
        np.array([r["split"] == s for r in rows]) for s in ("train", "validation")
    ]
    params = []
    for i, c in enumerate(PROMPTS):
        if c == "other":
            continue
        y = np.array([r["label"] == c for r in rows])
        clf = LogisticRegression(
            C=10, class_weight="balanced", max_iter=1000, random_state=42
        ).fit(x[train], y[train])
        # Keep language evidence when the camera angle differs from training.
        prior = vectors[i] - np.delete(vectors, i, axis=0).mean(0)
        weight = clf.coef_[0] + 100 * prior
        bias = clf.intercept_[0]
        logits = x[val] @ weight + bias
        t = max(
            np.arange(-8, 8.1, 0.25),
            key=lambda v: (evaluate(y[val], logits >= v)["f1"], v),
        )
        params.append(np.r_[weight, bias - t])
    return np.array(params, dtype="float32")


def predict(x, w):
    return (x @ w[:, :-1].T + w[:, -1]) >= 0


def main():
    rows = scenes()
    x = np.stack([np.load(OUT / (r["sha256"] + ".npy")) for r in rows])
    model, vectors = setup()
    weights = fit(x, rows, vectors)
    np.save("ml/clip_heads.npy", weights)
    test = np.array([r["split"] == "test" for r in rows])
    labels = np.array([r["label"] for r in rows])
    classes = list(PROMPTS)[:-1]
    pred = predict(x[test], weights)
    metrics = {
        c: evaluate(labels[test] == c, pred[:, i]) for i, c in enumerate(classes)
    }
    probes = {}
    for p in sorted(Path("apps/web/public/images/auth/source").glob("slide-*.jpg")):
        probes[p.name] = np.array(classes)[predict(encode(model, p), weights)].tolist()
    result = {
        "metrics": metrics,
        "probes": probes,
        "total": int(test.sum()),
        "release": False,
    }
    print(result)
    Path("ml/clip_results.json").write_text(json.dumps(result, indent=2) + "\n")


if __name__ == "__main__":
    main()
