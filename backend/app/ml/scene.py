"""Opt-in research model. Never download assets from an API request."""

import hashlib
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image, ImageOps

VISION_SHA = "583fd1110a514667812fee7d684952aaf82a99b959760c8d7dca7e0ab9839299"
HEAD_SHA = "74f9974f486d7d4eed258671314515b12bf2099cae0044c3f8e30ece11f40940"


def pixels(im):
    rgb = ImageOps.exif_transpose(im).convert("RGB").resize((224, 224), Image.Resampling.BICUBIC)
    x = (np.asarray(rgb) / 255 - [0.48145466, 0.4578275, 0.40821073]) / [
        0.26862954,
        0.26130258,
        0.27577711,
    ]
    return x.transpose(2, 0, 1)[None].astype("float32")


@lru_cache(maxsize=1)
def load(folder: Path):

    model = folder / "vision_model_quantized.onnx"
    heads = folder / "clip_heads.npy"
    for file, digest in [(model, VISION_SHA), (heads, HEAD_SHA)]:
        with file.open("rb") as stream:
            if hashlib.file_digest(stream, "sha256").hexdigest() != digest:
                raise ValueError("Scene model checksum mismatch")
    import onnxruntime as ort

    ort.disable_telemetry_events()
    opts = ort.SessionOptions()
    opts.intra_op_num_threads = 2
    return ort.InferenceSession(str(model), opts, providers=["CPUExecutionProvider"]), np.load(
        heads, allow_pickle=False
    )


REVIEW_SHA = "539b81a6495cf90f322be3e26766fc8d8cd017b82ebe6450e7f15f021f3803b9"


@lru_cache(maxsize=1)
def review_data(folder):
    path = folder / "scene_review.npz"
    if not path.exists():
        return None
    with path.open("rb") as f:
        if hashlib.file_digest(f, "sha256").hexdigest() != REVIEW_SHA:
            raise ValueError("Review checksum mismatch")
        f.seek(0)
        with np.load(f, allow_pickle=False) as bundle:
            return bundle["vectors"], bundle["limits"]


def review_index(values, similarities, limits):
    if np.any(values >= 0.5) or not np.isfinite(similarities).all():
        return None
    i = int(similarities.argmax())
    if i >= len(limits) or similarities[i] - np.delete(similarities, i).max() < limits[i]:
        return None
    return i


def scores(folder, inputs):
    session, heads = load(folder)
    x = session.run(None, {"pixel_values": inputs})[0][0]
    if x.shape != (512,) or not np.isfinite(x).all() or np.linalg.norm(x) < 1e-9:
        raise ValueError("Invalid scene features")
    logits = heads[:, :-1] @ (x / np.linalg.norm(x)) + heads[:, -1]
    values = 1 / (1 + np.exp(-np.clip(logits, -40, 40)))
    data = review_data(folder)
    if data is None:
        return values, None
    vectors, limits = data
    return values, review_index(values, vectors @ (x / np.linalg.norm(x)), limits)
