"""Small offline topic recommender. No complaint text leaves the API."""

import json
import re
from functools import lru_cache
from pathlib import Path

import numpy as np

MODEL = Path(__file__).with_name("topics.json")


def features(text):
    return set(re.findall(r"[a-z]{3,}", text.lower()))


@lru_cache(maxsize=1)
def load():
    return json.loads(MODEL.read_text())


def suggest(text):
    model = load()
    found = set()
    # High-specificity terms help with short descriptions underrepresented in the seed.
    anchors = {
        "road_damage": {"pothole", "potholes", "asphalt"},
        "garbage": {"garbage", "rubbish", "trash", "litter"},
        "waterlogging": {"waterlogging", "waterlogged", "flooded", "flooding"},
        "open_drain": {"manhole", "manholes"},
    }
    words = features(text)
    found.update(code for code, terms in anchors.items() if words & terms)
    for clause in re.split(r"[.!?;,\n]|\b(?:and|also|plus)\b", text, flags=re.I):
        vectors = [model["weights"][w] for w in sorted(features(clause)) if w in model["weights"]]
        if not vectors:
            continue
        scores = np.sum(vectors, axis=0) + model["bias"]
        top = int(scores.argmax())
        if scores[top] >= 0.45 and scores[top] - np.partition(scores, -2)[-2] >= 0.45:
            found.add(model["labels"][top])
    return sorted(found)
