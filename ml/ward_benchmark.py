"""Offline CPU benchmark. Only aggregate counts and metrics leave the data directory."""

import csv
import hashlib
import json
import re
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
from sklearn.feature_extraction.text import HashingVectorizer
from sklearn.linear_model import SGDClassifier
from sklearn.metrics import confusion_matrix, precision_recall_fscore_support

classes = {
    "road_damage": {66, 67, 594},
    "garbage": {155, 433, 442, 444, 538, 540, 609, 610, 713},
    "waterlogging": {56},
    "open_drain": {63, 349, 542},
    "street_light": {62, 471},
    "water_supply": {182, 88, 420, 231},
    "drainage": {72, 73, 311, 415, 344, 242},
    "damaged_property": {712},
}


def clean(text):
    text = re.sub(r"https?://\S+|\S+@\S+|\d+", " ", text.casefold())
    return " ".join(text.split())


def group(ward):
    n = int(hashlib.sha256(("BBMP-42-" + ward).encode()).hexdigest()[:8], 16) % 10
    return "test" if n < 2 else "validation" if n < 4 else "train"


def prepare():
    samples = defaultdict(set)
    with open("datasets/bbmp/data/cleaned/complaints_clean.csv") as stream:
        for r in csv.DictReader(stream):
            text = clean(r["description"])
            if (
                len(text) < 12
                or r["is_possible_duplicate"].lower() == "true"
                or not r["ward_id"]
            ):
                continue
            code = next(
                (k for k, v in classes.items() if int(r["sub_category_id"]) in v),
                "other",
            )
            samples[text].add((r["ward_id"], code))
    rows = [
        (text, *next(iter(info)))
        for text, info in sorted(samples.items())
        if len(info) == 1
    ]
    folds = defaultdict(set)
    for text, ward, _ in rows:
        folds[text[:60]].add(group(ward))
    return [
        (text, ward, code, group(ward))
        for text, ward, code in rows
        if len(folds[text[:60]]) == 1
    ]


def evaluate(y, pred):
    p, r, f, _ = precision_recall_fscore_support(
        y, pred, average="binary", zero_division=0
    )
    return {
        "precision": round(float(p), 4),
        "recall": round(float(r), 4),
        "f1": round(float(f), 4),
        "confusion": confusion_matrix(y, pred, labels=[False, True]).tolist(),
    }


def main():
    rows = prepare()
    vectors = HashingVectorizer(
        n_features=2**17, ngram_range=(1, 2), alternate_sign=False
    )
    x = vectors.transform([r[0] for r in rows])
    y = np.array([r[2] for r in rows])
    train, val, test = [
        np.array([r[3] == k for r in rows]) for k in ("train", "validation", "test")
    ]
    report = {
        "model": "Hashing word bigrams + SGD logistic",
        "seed": 42,
        "field": "NOT RUN",
        "source": "Bengaluru only",
        "folds": Counter(r[3] for r in rows),
        "counts": Counter(y.tolist()),
        "metrics": {},
    }
    for c in classes:
        target = y == c
        clf = SGDClassifier(
            loss="log_loss",
            class_weight="balanced",
            random_state=42,
            alpha=0.00005,
            max_iter=80,
        )
        clf.fit(x[train], target[train])
        scores = clf.predict_proba(x[val])[:, 1]
        threshold = max(
            np.arange(1, 20) / 20,
            key=lambda t: (evaluate(target[val], scores >= t)["f1"], t),
        )
        report["metrics"][c] = dict(
            threshold=float(threshold),
            **evaluate(target[test], clf.predict_proba(x[test])[:, 1] >= threshold),
        )
    Path("ml/ward_metrics.json").write_text(json.dumps(report, indent=2) + "\n")


if __name__ == "__main__":
    main()
