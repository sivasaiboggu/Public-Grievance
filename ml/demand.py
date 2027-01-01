"""Fit nonnegative weekly demand weights on past weeks only."""

import csv
import gzip
import hashlib
import json
from collections import Counter
from datetime import date
from pathlib import Path

import numpy as np
from sahaaya import FILE, SHA
from scipy.optimize import nnls


def workload():
    with FILE.open("rb") as stream:
        assert hashlib.file_digest(stream, "sha256").hexdigest() == SHA
    counts = Counter()
    seen = set()
    with gzip.open(FILE, "rt", encoding="utf-8-sig") as f:
        for row in csv.DictReader(f):
            try:
                day = date.fromisoformat(row["Grievance Date"][:10])
            except ValueError:
                continue
            key = row["Complaint ID"].strip()
            if key and date(2021, 1, 4) <= day < date(2026, 11, 30) and key not in seen:
                seen.add(key)
                counts[(day - date(2021, 1, 4)).days // 7] += 1
    return np.array(
        [counts[k] for k in range((date(2026, 11, 30) - date(2021, 1, 4)).days // 7)]
    )


if __name__ == "__main__":
    series = workload()
    windows = np.lib.stride_tricks.sliding_window_view(series, 5)
    windows = windows[(windows > 0).all(1)]
    x, y = windows[:, :4], windows[:, 4]
    weights, _ = nnls(x[:-45], y[:-45])
    weights /= weights.sum()
    report = {
        "weights": weights.round(6).tolist(),
        "reports": int(series.sum()),
        "windows": len(y),
        "test_weeks": 45,
        "mae": {},
    }
    for name, pred in [
        ("model", x @ weights),
        ("mean", x.mean(1)),
        ("previous", x[:, -1]),
    ]:
        report["mae"][name] = round(float(np.mean(abs(pred[-45:] - y[-45:]))), 2)
    print(report)
    Path("ml/demand.json").write_text(json.dumps(report, indent=2) + "\n")
