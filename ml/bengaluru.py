"""Shared Bengaluru preparation and evaluation folds."""

import csv
from pathlib import Path

import numpy as np
from app.ml.indic import normalize
from sklearn.model_selection import StratifiedGroupKFold

root = Path("datasets")
classes = [
    {66, 67, 594},
    {155, 433, 442, 444, 538, 540, 609, 610, 713},
    {56},
    {63, 349, 542},
]
examples = {}
with (root / "bbmp/data/cleaned/complaints_clean.csv").open() as f:
    records = list(csv.DictReader(f))
for row in records:
    text = normalize(row["description"])
    if len(text) < 12 or row["is_possible_duplicate"] == "True":
        continue
    label = next(
        (i for i, c in enumerate(classes) if int(row["sub_category_id"]) in c), 4
    )
    examples.setdefault(text, set()).add(label)
texts = sorted((s for s, v in examples.items() if len(v) == 1), key=len)
y = np.array([next(iter(examples[t])) for t in texts])
groups = [t[:60] for t in texts]
split = np.zeros(len(y), int)
for fold, (_, idx) in enumerate(
    StratifiedGroupKFold(5, shuffle=True, random_state=42).split(texts, y, groups)
):
    split[idx] = fold
print(len(y), np.bincount(y), flush=True)
