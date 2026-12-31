"""Replay the India research export without activating it for residents."""

import csv
import hashlib
import json
from pathlib import Path

import numpy as np
import onnxruntime as ort
from app.ml.photo_classifier import preprocess_image_for_model
from PIL import Image


def replay():
    root = Path("checkpoints")
    model = root / "india-b0.onnx"
    config = json.loads((root / "india-b0.json").read_text())
    if hashlib.sha256(model.read_bytes()).hexdigest() != config["onnx_sha256"]:
        raise ValueError("Export checksum mismatch")
    ort.disable_telemetry_events()
    opts = ort.SessionOptions()
    opts.intra_op_num_threads = 2
    session = ort.InferenceSession(str(model), opts, providers=["CPUExecutionProvider"])

    def infer(path):
        with Image.open(path) as image:
            x = preprocess_image_for_model(image)
        return session.run(None, {"image": x})[0][0]

    codes = config["classes"]
    thresholds = np.array(config["thresholds"])
    expected = json.loads(Path("ml/india_metrics.json").read_text())
    with Path("datasets/india.csv").open() as f:
        cases = [row for row in csv.DictReader(f) if row["split"] == "test"]
    matrix = {code: [[0, 0], [0, 0]] for code in codes}
    for row in cases:
        scores = infer(Path("datasets/india-clean") / (row["sha256"] + ".png"))
        for code, decision in zip(codes, scores >= thresholds, strict=True):
            matrix[code][int(row["label"] == code)][int(decision)] += 1
    for code, values in matrix.items():
        if values != expected[code]["confusion"]:
            raise ValueError((code, values))
    print("Replayed", len(cases), "test images")
    probes = {}
    for i, code in enumerate(codes, 1):
        (photo,) = Path("apps/web/public/images/auth/source").glob(f"slide-{i}-*.jpg")
        scores = infer(photo)
        probes[photo.name] = {
            "expected": code,
            "score": round(float(scores[i - 1]), 5),
            "flagged": [
                c for c, yes in zip(codes, scores >= thresholds, strict=True) if yes
            ],
        }
    report = {
        "test_images": len(cases),
        "matrix_match": True,
        "project_probes": probes,
        "field_validation": "NOT RUN",
    }
    Path("ml/india_replay.json").write_text(json.dumps(report, indent=2) + "\n")
    print(report)


if __name__ == "__main__":
    replay()
