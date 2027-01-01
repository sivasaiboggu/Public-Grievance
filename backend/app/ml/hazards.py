"""Ephemeral, CPU-only scene suggestions. No request-time downloads or file writes."""

import base64
import hashlib
import io
import json
from functools import lru_cache
from pathlib import Path
from threading import BoundedSemaphore

import numpy as np
from PIL import Image, UnidentifiedImageError

CODES = ("road_damage", "garbage", "waterlogging", "open_drain")
SLOT = BoundedSemaphore(1)
VERSION = "civic-scenes-1"


@lru_cache(maxsize=1)
def load_model():
    import onnxruntime as ort

    folder = Path(__file__).parent
    bundle = json.loads((folder / "hazard-heads.json").read_text())
    raw = base64.b64decode(bundle["weights"], validate=True)
    if tuple(bundle["classes"]) != CODES or hashlib.sha256(raw).hexdigest() != bundle["sha256"]:
        raise ValueError("Invalid classifier")
    params = np.frombuffer(raw, dtype="<f4").reshape(4, 1281)
    thresholds = np.array(bundle["thresholds"])
    if thresholds.shape != (4,) or not np.isfinite(params).all():
        raise ValueError("Invalid parameters")
    ort.disable_telemetry_events()
    opts = ort.SessionOptions()
    opts.intra_op_num_threads = 1
    opts.inter_op_num_threads = 1
    opts.enable_cpu_mem_arena = False
    session = ort.InferenceSession(
        str(folder / "civic-encoder.onnx"), opts, providers=["CPUExecutionProvider"]
    )
    return session, params, thresholds


def pixels(raw):
    try:
        with Image.open(io.BytesIO(raw), formats=("JPEG", "PNG")) as im:
            if im.size != (224, 224) or getattr(im, "n_frames", 1) != 1:
                raise ValueError("Expected a single 224px preview")
            rgb = np.asarray(im.convert("RGB"), dtype=np.float32)
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError) as exc:
        raise ValueError("Invalid preview") from exc
    if rgb.mean(axis=2).std() < 12:
        return None
    scaled = (rgb / 255 - [0.485, 0.456, 0.406]) / [0.229, 0.224, 0.225]
    return scaled.transpose(2, 0, 1)[None].astype("float32")


def classify(x, active):
    session, params, thresholds = load_model()
    views = [x, x[:, :, :, ::-1].copy()]
    features = np.vstack([session.run(None, {"x": v})[0] for v in views])
    logits = features @ params[:, :-1].T + params[:, -1]
    scores = 1 / (1 + np.exp(-np.clip(logits.mean(axis=0), -40, 40)))
    floors = np.maximum(0.65, thresholds)
    ranking = np.argsort(-scores)
    top, runner = ranking[:2]
    code = CODES[top]
    if code not in active or scores[top] < floors[top]:
        return {"state": "uncertain"}
    if scores[top] - scores[runner] < 0.2 or not np.all(logits.argmax(axis=1) == top):
        return {"state": "uncertain"}
    return {"state": "match", "code": code}
