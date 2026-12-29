"""Fit a bag-of-words classifier from fictional reports, with no real citizen data."""

import ast
import json
import runpy
from pathlib import Path

import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import classification_report
from sklearn.model_selection import StratifiedKFold

topics = runpy.run_path("backend/app/ml/topics.py")
tree = ast.parse(Path("backend/app/seed_demo.py").read_text())
samples = next(
    ast.literal_eval(n.value)
    for n in tree.body
    if isinstance(n, ast.Assign)
    and getattr(n.targets[0], "id", "") == "REALISTIC_COMPLAINTS"
)
labels = np.array([r[0] for r in samples])
texts = [topics["features"](r[1] + " " + r[2]) for r in samples]


def fit(train, test):
    vocab = sorted(set.union(*(texts[i] for i in train)))
    x = np.array([[w in t for w in vocab] for t in texts])
    clf = LogisticRegression(C=4, max_iter=500).fit(x[train], labels[train])
    if len(test):
        return clf.predict(x[test])
    model = dict(
        labels=clf.classes_.tolist(),
        bias=clf.intercept_.round(6).tolist(),
        weights=dict(zip(vocab, clf.coef_.T.round(6).tolist())),
    )
    topics["MODEL"].write_text(json.dumps(model, sort_keys=True) + "\n")


predictions = labels.copy()
for train, test in StratifiedKFold(5, shuffle=True, random_state=17).split(
    texts, labels
):
    predictions[test] = fit(train, test)
print(classification_report(labels, predictions))
fit(np.arange(len(labels)), [])
