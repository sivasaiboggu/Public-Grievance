"""Build per-image vectors. Keep source images and vectors local."""

import csv
from pathlib import Path

import numpy as np
from semantic_photo import encode, setup

CACHE = Path("datasets/india-clean")
OUT = CACHE / "clip"


def scenes():
    with open("datasets/india.csv") as f:
        return [r for r in csv.DictReader(f) if r["scene"] != "India-RDD"]


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    model, _ = setup()
    for i, row in enumerate(scenes()):
        key = row["sha256"]
        dest = OUT / (key + ".npy")
        if not dest.exists():
            np.save(dest, encode(model, CACHE / (key + ".png")))
        if i % 100 == 0:
            print(i, flush=True)
