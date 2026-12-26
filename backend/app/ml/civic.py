"""Small local advisory models. No outgoing requests, raw text storage or automatic decisions."""

import hashlib
import re
from functools import lru_cache
from pathlib import Path

import numpy as np

WEIGHTS = Path(__file__).parent / "weights"
BACKBONE_SHA = "c1c513582d56afceff8516c73804e484c81c6a830712ab6d682253f4a3cd042f"
LABELS = ["road_damage", "garbage", "waterlogging", "open_drain"]
SIZE = 32768
CUES = [
    r"potholes?|pot holes?|craters?|road (?:damage|damaged|cracks|broken)|broken road",
    r"garbage|waste|trash|rubbish|dumping|litter|dumps?",
    r"water ?log[a-z]*|flood[a-z]*|water (?:stagn[a-z]*|standing|accum[a-z]*)|(?:stagnant|standing) water",
    r"man ?holes?|open drain|missing cover",
]


def tokens(text):
    return re.findall("[a-z]{3,}", re.sub(r"https?://\S+|\S+@\S+", " ", text.lower()))


def features(words):
    text = " ".join(words)
    cue_ids = [
        SIZE - 1 - i
        for i, pattern in enumerate(CUES)
        if re.search(r"\b(?:" + pattern + r")\b", text)
    ]
    return cue_ids + list(
        {
            int.from_bytes(hashlib.blake2s(w.encode(), digest_size=4).digest(), "big") % (SIZE - 4)
            for w in words
        }
    )


def sigmoid(logits):
    return 1 / (1 + np.exp(-np.clip(logits, -50, 50)))


@lru_cache
def weights(kind):
    with np.load(WEIGHTS / f"{kind}.npz", allow_pickle=False) as archive:
        return dict(archive)


# Suppress explicit denials before scoring the draft and its clauses. Avoid
# negating service failures such as "no garbage collection" or "no manhole cover".
DENIAL = re.compile(
    r"\b(?:no(?:\s+more)?|not(?:\s+an?|\s+any)?|without(?:\s+an?|\s+any)?)\s+"
    r"(?:pot\s*holes?|road damage|water\s*logging|flooding|standing water|"
    r"garbage dumping|garbage dumps?|open manholes?|broken manholes?)\b",
    re.IGNORECASE,
)


def suggest(text):
    """Score clauses independently to surface multiple categories without labelling spans."""
    try:
        model = weights("text")
    except (ValueError, OSError, KeyError):
        return []
    text, removed = DENIAL.subn(" ", text)
    if removed and not any(i >= SIZE - 4 for i in features(tokens(text))):
        return []
    results = {}
    for clause in [text, *re.split(r"[.;!?,\n]|\band\b|\balso\b", text, flags=re.I)[:20]]:
        indices = features(tokens(clause))
        if not indices:
            continue
        vec = model["idf"][indices]
        logits = model["w"][:, indices] @ (vec / max(1e-9, np.linalg.norm(vec))) + model["b"]
        for label, score, cutoff in zip(LABELS, sigmoid(logits), model["cut"]):
            if score >= cutoff and (
                (clause == text and label in LABELS[:2])
                or SIZE - 1 - LABELS.index(label) in indices
            ):
                results[label] = max(results.get(label, 0), round(float(score), 3))
    return sorted(results, key=results.get, reverse=True)


@lru_cache
def backbone(path):
    import onnxruntime as ort

    if hashlib.sha256(path.read_bytes()).hexdigest() != BACKBONE_SHA:
        raise ValueError("Unexpected MobileNet weights")
    options = ort.SessionOptions()
    options.intra_op_num_threads = 2
    return ort.InferenceSession(str(path), options, providers=["CPUExecutionProvider"])


def image_scores(tensor):
    model = weights("vision")
    net = backbone(WEIGHTS / "mobile.onnx")
    x = net.run(None, {"data": tensor})[0].ravel()
    scores = sigmoid(model["w"] @ x + model["b"])
    return {
        name: (float(score), float(cut)) for name, score, cut in zip(LABELS, scores, model["cut"])
    }
