"""Read an explicitly supplied, local IndicBERTv2 research export. No network access."""

import hashlib
import json
from pathlib import Path

import numpy as np

from app.ml.indic import normalize

CATEGORIES = (
    "road_damage",
    "garbage",
    "waterlogging",
    "open_drain",
    "street_light",
    "water_supply",
    "drainage",
    "damaged_property",
)


def classify_logits(logits, thresholds):
    scores = np.asarray(logits, dtype=np.float64)
    cutoffs = np.asarray(thresholds, dtype=np.float64)
    if (
        scores.ndim != 2
        or scores.shape[1] != len(CATEGORIES)
        or cutoffs.shape != (len(CATEGORIES),)
    ):
        raise ValueError("Incompatible output shape")
    if (
        not np.isfinite(scores).all()
        or not np.isfinite(cutoffs).all()
        or not (((0 < cutoffs) & (cutoffs < 1)) | (cutoffs == 1.1)).all()
    ):
        raise ValueError("Invalid logits or thresholds")
    probabilities = 1 / (1 + np.exp(-scores.clip(-60, 60)))
    return [
        [name for name, hit in zip(CATEGORIES, row, strict=True) if hit]
        for row in probabilities >= cutoffs
    ]


class ResearchEncoder:
    def __init__(self, folder: Path):
        info = json.loads((folder / "metrics.json").read_text())
        if (
            info["name"] != "ai4bharat/IndicBERTv2-MLM-only"
            or tuple(info["classes"]) != CATEGORIES
            or info["output"] != "logits"
        ):
            raise ValueError("Wrong encoder or labels")
        self.thresholds = info["thresholds"]
        classify_logits(np.zeros((1, len(CATEGORIES))), self.thresholds)
        model = folder / "logits.onnx"
        with model.open("rb") as stream:
            if hashlib.file_digest(stream, "sha256").hexdigest() != info["sha256"]:
                raise ValueError("Model checksum mismatch")
        import onnxruntime as ort
        from tokenizers import Tokenizer

        ort.disable_telemetry_events()
        self.tokenizer = Tokenizer.from_file(str(folder / "tokenizer" / "tokenizer.json"))
        self.tokenizer.enable_truncation(max_length=96)
        self.tokenizer.enable_padding(length=96, pad_id=3, pad_token="[PAD]")
        opts = ort.SessionOptions()
        opts.intra_op_num_threads = 2
        self.session = ort.InferenceSession(str(model), opts, providers=["CPUExecutionProvider"])

    def predict(self, texts):
        clean = [normalize(s.casefold()) for s in texts]
        if not clean:
            return []
        tokens = self.tokenizer.encode_batch(clean)
        inputs = {
            "ids": np.asarray([x.ids for x in tokens], dtype=np.int64),
            "mask": np.asarray([x.attention_mask for x in tokens], dtype=np.int64),
        }
        logits = self.session.run(["logits"], inputs)[0]
        results = classify_logits(logits, self.thresholds)
        return [labels if s else [] for s, labels in zip(clean, results, strict=True)]
