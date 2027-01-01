"""Select language-prior strength and intercept on validation scenes."""

import csv
import json
from pathlib import Path

import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import precision_recall_curve
from ward_benchmark import evaluate


def main():
    with open("datasets/india.csv") as f:
        rows = [r for r in csv.DictReader(f) if r["scene"] != "India-RDD"]
    x = np.stack(
        [
            np.load(Path("datasets/india-clean/clip") / (r["sha256"] + ".npy"))
            for r in rows
        ]
    )
    train, val, test = [
        np.array([r["split"] == s for r in rows])
        for s in ["train", "validation", "test"]
    ]
    vectors = np.load("ml/scene_review.npz")["vectors"]
    results = {}
    heads = []
    incumbent = np.load("ml/clip_heads.npy")
    for i, name in enumerate(["road_damage", "garbage", "waterlogging", "open_drain"]):
        y = np.array([r["label"] == name for r in rows])
        model = LogisticRegression(
            C=10, class_weight="balanced", max_iter=1000, random_state=42
        ).fit(x[train], y[train])
        prior = vectors[i] - np.delete(vectors, i, axis=0).mean(0)
        candidates = []
        for scale in (0, 25, 50, 75, 100, 125, 150):
            weights = model.coef_[0] + scale * prior
            p, r, t = precision_recall_curve(y[val], x[val] @ weights)
            f = (2 * p * r / (p + r + 1e-12))[:-1]
            j = f.argmax()
            cut = (t[j] + t[j - 1]) / 2 if j else t[j]
            candidates.append((float(f[j]), scale, np.r_[weights, -cut]))
        score, scale, params = max(candidates, key=lambda a: a[0])
        params = ((params + 2 * incumbent[i]) / 3).astype("float32")
        score = evaluate(y[val], x[val] @ params[:-1] + params[-1] >= 0)["f1"]
        heads.append(params)
        results[name] = dict(
            scale=scale,
            validation_f1=round(score, 4),
            **evaluate(y[test], x[test] @ params[:-1] + params[-1] >= 0),
        )
    Path("checkpoints").mkdir(exist_ok=True)
    np.save("checkpoints/scene_candidate.npy", np.stack(heads))
    Path("ml/scene_search.json").write_text(json.dumps(results, indent=2) + "\n")
    print({k: v["f1"] for k, v in results.items()})


if __name__ == "__main__":
    main()
