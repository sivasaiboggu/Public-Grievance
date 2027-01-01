"""Calibrate a separate manual inspection cue on validation only."""

from pathlib import Path

import numpy as np
from clip_features import OUT, scenes
from semantic_photo import PROMPTS, setup


def calibrate(x, y, vectors):
    sims = x @ vectors.T
    limits = []
    for i, c in enumerate(list(PROMPTS)[:-1]):
        gap = sims[:, i] - np.delete(sims, i, axis=1).max(1)
        # Smallest grid margin with no false matches and at least five positives.
        limit = next(
            (
                m
                for m in np.arange(2, 11) / 100
                if not np.any((gap >= m) & (y != c))
                and ((gap >= m) & (y == c)).sum() >= 5
            ),
            3.0,
        )
        limits.append(limit)
    return np.array(limits, dtype=np.float32)


if __name__ == "__main__":
    _, vectors = setup()
    rows = [r for r in scenes() if r["split"] == "validation"]
    x = np.stack([np.load(OUT / (r["sha256"] + ".npy")) for r in rows])
    limits = calibrate(x, np.array([r["label"] for r in rows]), vectors)
    print(limits)
    np.savez(Path("ml/scene_review.npz"), vectors=vectors, limits=limits)
