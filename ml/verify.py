"""Replay held-out cases through the application, including preprocessing and thresholds."""

import argparse
import csv
import json
from collections import Counter
from pathlib import Path

from app.ml.photo_classifier import CATEGORY_TO_MODEL, run_photo_classification


def verify(root):
    expected = json.loads(Path("ml/metrics.json").read_text())
    observed = {name: Counter() for name in CATEGORY_TO_MODEL.values()}
    with open("ml/manifest.csv") as f:
        for row in csv.DictReader(f):
            if row["split"] != "test":
                continue
            result = run_photo_classification(root / "clean" / (row["sha256"] + ".png"))
            for category, name in CATEGORY_TO_MODEL.items():
                pred = result["predictions"][name]
                observed[name][
                    row["label"] == category, pred["decision"] == "certain"
                ] += 1
    for name, counts in observed.items():
        matrix = [[counts[y, p] for p in (False, True)] for y in (False, True)]
        print(name, matrix)
        if matrix != expected[name]["confusion"]:
            raise ValueError(f"Mismatch for {name}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("root", type=Path)
    verify(parser.parse_args().root)
