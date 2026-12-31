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
    import onnxruntime as ort

    model = folder / "vision_model_quantized.onnx"
    heads = folder / "clip_heads.npy"
    for file, digest in [(model, VISION_SHA), (heads, HEAD_SHA)]:
        with file.open("rb") as stream:
            if hashlib.file_digest(stream, "sha256").hexdigest() != digest:
                raise ValueError("Scene model checksum mismatch")
    ort.disable_telemetry_events()
    opts = ort.SessionOptions()
    opts.intra_op_num_threads = 2
    return ort.InferenceSession(str(model), opts, providers=["CPUExecutionProvider"]), np.load(
        heads, allow_pickle=False
    )


def scores(folder, inputs):
    session, heads = load(folder)
    x = session.run(None, {"pixel_values": inputs})[0][0]
    if x.shape != (512,) or not np.isfinite(x).all() or np.linalg.norm(x) < 1e-9:
        raise ValueError("Invalid scene features")
    logits = heads[:, :-1] @ (x / np.linalg.norm(x)) + heads[:, -1]
    return 1 / (1 + np.exp(-np.clip(logits, -40, 40)))
