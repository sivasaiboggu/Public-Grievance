"""Fit compact offline suggestions without publishing a vocabulary of resident text."""

import json
from collections import Counter
from pathlib import Path

import numpy as np
from app.ml.indic import LABELS
from app.ml.topics import MODEL, buckets
from bengaluru import split, texts, y
from scipy.sparse import csr_matrix
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import classification_report
from sklearn.preprocessing import normalize

tr, val, test = split >= 2, split == 1, split == 0
tokens = [buckets(text) for text in texts]
counts = Counter(w for idx in np.flatnonzero(tr) for w in tokens[idx])
vocab = sorted(w for w, n in counts.items() if n >= 12)
lookup = {w: i for i, w in enumerate(vocab)}
rows, cols = zip(
    *((i, lookup[w]) for i, words in enumerate(tokens) for w in words if w in lookup)
)
x = normalize(
    csr_matrix((np.ones(len(rows)), (rows, cols)), shape=(len(y), len(vocab)))
)
model = LogisticRegression(C=8, max_iter=400, class_weight="balanced").fit(x[tr], y[tr])
probs = model.predict_proba(x)
pred = probs.argmax(1)
threshold = []
for i in range(4):
    for cutoff in np.arange(0.55, 0.96, 0.05):
        selected = val & (pred == i) & (probs[:, i] >= cutoff)
        if selected.sum() >= 10 and (y[selected] == i).mean() >= 0.8:
            break
    else:
        cutoff = 1.1
    threshold.append(round(float(cutoff), 2))
params = dict(
    labels=LABELS,
    bias=model.intercept_.round(6).tolist(),
    threshold=threshold,
    weights=dict(zip(vocab, model.coef_.T.round(6).tolist())),
)
MODEL.write_text(json.dumps(params, separators=(",", ":")) + "\n")
accepted = np.where(probs.max(1) >= np.array(threshold + [0])[pred], pred, 4)
metrics = classification_report(
    y[test], accepted[test], target_names=LABELS, output_dict=True, zero_division=0
)
Path("ml/topics_metrics.json").write_text(json.dumps(metrics, indent=2) + "\n")
print(metrics)
