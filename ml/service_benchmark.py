"""Ward-disjoint experiments using descriptions only. Keep fitted parameters private."""

import csv
import json
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics import accuracy_score, f1_score, precision_recall_curve
from sklearn.pipeline import FeatureUnion
from sklearn.svm import LinearSVC
from ward_benchmark import classes, clean, evaluate, prepare


def benchmark():
    rows = prepare()
    agencies = defaultdict(set)
    with open("datasets/bbmp/data/cleaned/complaints_clean.csv") as stream:
        for r in csv.DictReader(stream):
            agencies[clean(r["description"])].add(r["civic_agency_title"].strip())
    texts, _, labels, folds = map(np.array, zip(*rows, strict=True))
    train, val, test = [folds == s for s in ("train", "validation", "test")]
    model = FeatureUnion(
        [
            ("word", TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True, min_df=2)),
            (
                "char",
                TfidfVectorizer(
                    analyzer="char_wb", ngram_range=(3, 5), min_df=3, sublinear_tf=True
                ),
            ),
        ]
    )
    model.fit(texts[train])
    x = model.transform(texts)
    metrics = {}
    for name in classes:
        y = labels == name
        clf = LinearSVC(class_weight="balanced", C=1, random_state=42).fit(
            x[train], y[train]
        )
        p, r, t = precision_recall_curve(y[val], clf.decision_function(x[val]))
        threshold = t[np.argmax((2 * p * r / (p + r + 1e-12))[:-1])]
        metrics[name] = dict(
            threshold=float(threshold),
            **evaluate(y[test], clf.decision_function(x[test]) >= threshold),
        )
    y = np.array(
        [next(iter(agencies[s])) if len(agencies[s]) == 1 else "" for s in texts]
    )
    eligible = [
        k for k, n in Counter(y[train]).items() if k and k != "Unassigned" and n >= 50
    ]
    assigned = np.isin(y, eligible)
    tr = train & assigned
    ts = test & assigned
    clf = LinearSVC(class_weight="balanced", random_state=42).fit(x[tr], y[tr])
    pred = clf.predict(x[ts])
    routing = dict(
        labels=eligible,
        train=int(tr.sum()),
        test=int(ts.sum()),
        excluded_test=int(test.sum() - ts.sum()),
        accuracy=accuracy_score(y[ts], pred),
        majority_accuracy=float(np.mean(y[ts] == Counter(y[tr]).most_common(1)[0][0])),
        macro_f1=f1_score(y[ts], pred, average="macro"),
        per_agency={k: evaluate(y[ts] == k, pred == k) for k in eligible},
    )
    return dict(
        publish=False,
        topics=metrics,
        macro_f1=float(np.mean([v["f1"] for v in metrics.values()])),
        routing=routing,
    )


if __name__ == "__main__":
    report = benchmark()
    Path("ml/service_benchmark.json").write_text(json.dumps(report, indent=2) + "\n")
    print(report["macro_f1"], report["routing"]["macro_f1"])
