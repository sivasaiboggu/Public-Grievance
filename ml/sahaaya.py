"""Offline low-rating benchmark. No resident, staff or location identifiers as features."""

import csv
import gzip
import hashlib
import json
import re
from collections import Counter
from datetime import datetime
from pathlib import Path

import numpy as np
import requests
from sklearn.feature_extraction.text import HashingVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score
from ward_benchmark import evaluate

REV = "d5f684c452af479ffdf577f6574873857041e0cc"
SHA = "cd7c20690a52e7a64243c61dbe8125cbb384aa886be59ebe2d7c9c21a148c37d"
FILE = Path("datasets/sahaaya.csv.gz")


def prepare():
    if not FILE.exists():
        FILE.parent.mkdir(parents=True, exist_ok=True)
        r = requests.get(
            f"https://raw.githubusercontent.com/Vonter/bbmp-citizen-grievances/{REV}/data/citizen-grievances.csv.gz",
            timeout=180,
        )
        r.raise_for_status()
        if hashlib.sha256(r.content).hexdigest() != SHA:
            raise ValueError("Unexpected archive")
        FILE.write_bytes(r.content)
    if hashlib.sha256(FILE.read_bytes()).hexdigest() != SHA:
        raise ValueError("Unexpected archive")
    counts = Counter()
    seen = set()
    rows = []
    with gzip.open(FILE, "rt", encoding="utf-8-sig") as f:
        for row in csv.DictReader(f):
            counts["raw"] += 1
            rating = row["Rating"]
            counts["rated"] += bool(rating)
            key = row["Complaint ID"].strip()
            if not key or key in seen:
                counts["missing_or_duplicate_id"] += 1
                continue
            seen.add(key)
            try:
                year = datetime.fromisoformat(row["Grievance Date"]).year
            except ValueError:
                year = 0
            if not 2020 <= year <= 2026:
                counts["invalid_year"] += 1
                continue
            if row["Grievance Status"] not in ("Closed", "Resolved") or rating not in (
                "1",
                "2",
                "4",
                "5",
            ):
                continue
            note = " ".join(
                re.sub(
                    r"https?://\S+|\S+@\S+|\d+", " ", row["Staff Remarks"].casefold()
                ).split()
            )
            if len(note) < 12:
                continue
            rows.append(
                (
                    year,
                    note,
                    row["Category"] + " " + row["Sub Category"] + " " + note,
                    int(rating) <= 2,
                )
            )
    unique = set()
    parts = [[], [], []]
    for year, note, text, label in sorted(rows, key=lambda x: x[0]):
        if note in unique:
            counts["repeated_note"] += 1
            continue
        unique.add(note)
        parts[min(2, max(0, year - 2024))].append((text, label))
    return parts, counts


def main():
    parts, counts = prepare()
    vec = HashingVectorizer(
        analyzer="char_wb", ngram_range=(3, 5), n_features=2**17, alternate_sign=False
    )
    (x, y), (v, w), (a, b) = [
        (vec.transform([x for x, _ in part]), np.array([z for _, z in part]))
        for part in parts
    ]
    model = LogisticRegression(
        class_weight="balanced", max_iter=400, random_state=42
    ).fit(x, y)
    val = model.predict_proba(v)[:, 1]
    threshold = max(np.arange(1, 20) / 20, key=lambda t: evaluate(w, val >= t)["f1"])
    scores = model.predict_proba(a)[:, 1]
    report = dict(
        counts=counts,
        split_sizes=list(map(len, parts)),
        target="1 or 2 stars vs 4 or 5 on closed or resolved cases",
        threshold=float(threshold),
        test_prevalence=float(b.mean()),
        average_precision=float(average_precision_score(b, scores)),
        **evaluate(b, scores >= threshold),
        release=False,
    )
    print(report)
    Path("ml/sahaaya.json").write_text(json.dumps(report, indent=2) + "\n")


if __name__ == "__main__":
    main()
