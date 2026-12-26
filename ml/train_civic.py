"""Run with PYTHONPATH=backend. Inputs stay outside git. See docs/civic.md."""

import argparse
import csv
import json
from collections import Counter

import numpy as np
from app.ml.civic import LABELS, SIZE, WEIGHTS, features, suggest, tokens
from scipy.sparse import csr_matrix
from sklearn.feature_extraction.text import TfidfTransformer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import precision_recall_curve, precision_recall_fscore_support
from sklearn.model_selection import GroupKFold, GroupShuffleSplit


def text_data(path):
    counts = Counter()
    rows, targets, groups = [], [], []
    seen = set()
    inputs = []
    with open(path, encoding="utf-8-sig") as f:
        for row in csv.DictReader(f):
            title = row["sub_category_title"].lower()
            label = "other"
            for term, category in zip(
                ["pothole", "garbage dump", "waterlogging", "manhole"], LABELS
            ):
                if term in title:
                    label = category
                    break
            counts[label] += 1
            words = tokens(row["title"] + " " + row["description"])
            key = tuple(sorted(set(words)))
            if len(key) < 3 or key in seen or not row["ward_id"]:
                continue
            seen.add(key)
            inputs.append(row["title"] + ". " + row["description"])
            rows.append(features(words))
            groups.append(row["ward_id"])
            targets.append(label)
    print("Source labels", counts)
    cols = np.concatenate(rows)
    return (
        csr_matrix(
            (np.ones(len(cols)), cols, np.cumsum([0] + list(map(len, rows)))),
            shape=(len(rows), SIZE),
        ),
        np.array(targets),
        np.array(groups),
        inputs,
    )


def split(y, groups):
    train, test = next(
        GroupShuffleSplit(test_size=0.2, random_state=42).split(y, groups=groups)
    )
    a, b = next(
        GroupShuffleSplit(test_size=0.2, random_state=38).split(
            y[train], groups=groups[train]
        )
    )
    return train[a], train[b], test


def train(kind, x, y, groups, inputs=None):
    tr, va, te = split(y, groups)
    report = {"partition": [len(tr), len(va), len(te)], "classes": {}}
    parameters = {}

    def fit_transform(rows):
        encoder = TfidfTransformer().fit(x[rows])
        idf = encoder.idf_
        idf[-4:] *= 3
        encoder.idf_ = idf
        return encoder

    def classifier():
        return LogisticRegression(
            C=1 if kind == "text" else 0.005, class_weight="balanced", max_iter=1000
        )

    if kind == "text":
        # Each calibration prediction comes from a model that never saw that ward.
        tr = np.concatenate([tr, va])
        calibration = np.zeros((len(tr), len(LABELS)))
        for fit, check in GroupKFold(n_splits=5).split(tr, groups=groups[tr]):
            enc = fit_transform(tr[fit])
            training = enc.transform(x[tr[fit]])
            held = enc.transform(x[tr[check]])
            for i, label in enumerate(LABELS):
                fold = classifier().fit(training, y[tr[fit]] == label)
                calibration[check, i] = fold.predict_proba(held)[:, 1]
        va = tr
        encoder = fit_transform(tr)
        parameters["idf"] = encoder.idf_
        x = encoder.transform(x)
        report["partition"] = [len(tr), 0, len(te)]
        report["calibration"] = "five-fold out-of-ward on training"
    weights, bias, thresholds = [], [], []
    for i, name in enumerate(LABELS):
        target = y == name
        clf = classifier().fit(x[tr], target[tr])
        scores = calibration[:, i] if kind == "text" else clf.predict_proba(x[va])[:, 1]
        test_scores = clf.predict_proba(x[te])[:, 1]
        if kind == "text" and i >= 2:
            # Match the explicit cue requirement used by the inference path.
            cue = x[:, SIZE - 1 - i].toarray().ravel() > 0
            scores = scores * cue[va]
            test_scores *= cue[te]
        p, r, ts = precision_recall_curve(target[va], scores)
        cut = max(0.50, ts[np.argmax(2 * p[:-1] * r[:-1] / (p[:-1] + r[:-1] + 1e-9))])
        predicted = test_scores >= cut
        p, r, f, _ = precision_recall_fscore_support(
            target[te], predicted, average="binary", zero_division=0
        )
        report["classes"][name] = {
            "positive_counts": [
                int(target[i].sum()) for i in (tr, [] if kind == "text" else va, te)
            ],
            "precision": round(float(p), 3),
            "recall": round(float(r), 3),
            "f1": round(float(f), 3),
            "threshold": round(float(cut), 5),
        }
        weights.append(clf.coef_[0])
        bias.append(clf.intercept_[0])
        thresholds.append(cut)
    np.savez_compressed(
        WEIGHTS / f"{kind}.npz",
        w=np.array(weights),
        b=bias,
        cut=thresholds,
        **parameters,
    )
    if inputs is not None:
        # Measure what the user actually sees, including clause-level suggestions.
        from app.ml.civic import weights as cached_weights

        cached_weights.cache_clear()
        outputs = [suggest(inputs[j]) for j in te]
        for name in LABELS:
            p, r, f, _ = precision_recall_fscore_support(
                y[te] == name,
                [name in output for output in outputs],
                average="binary",
                zero_division=0,
            )
            report["classes"][name]["with_clauses"] = {
                "precision": round(float(p), 3),
                "recall": round(float(r), 3),
                "f1": round(float(f), 3),
            }
    print(json.dumps(report, indent=2))
    (WEIGHTS / f"{kind}.json").write_text(json.dumps(report, indent=2) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("kind", choices=["text", "vision"])
    parser.add_argument("source")
    args = parser.parse_args()
    if args.kind == "text":
        train("text", *text_data(args.source))
    else:
        with np.load(args.source) as d:
            train("vision", d["x"], d["y"], d["groups"])
