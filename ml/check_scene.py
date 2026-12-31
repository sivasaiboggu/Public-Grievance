"""Verify production isolation, local inference parity and unlabelled street response rates."""

import csv
import json
from pathlib import Path

import numpy as np
import onnxruntime as ort
from app.config import get_settings
from app.ml import photo_classifier as api
from install_scene import install
from PIL import Image
from street_pool import fetch, pool
from ward_benchmark import evaluate


def run():
    settings = get_settings()
    if settings.environment != "development" or settings.citizen_photo_hint_enabled:
        raise ValueError(
            "Use a local development configuration without resident predictions"
        )
    install()
    settings.research_scene_enabled = True
    codes = list(api.CATEGORY_TO_MODEL)

    def classify(p):
        result = api.run_photo_classification(p)
        if not result["models_available"] or not all(
            x["model_version"] == "gg-scene-research-1"
            for x in result["predictions"].values()
        ):
            raise ValueError("Research bundle unavailable")
        return result["flagged_categories"]

    baseline = json.loads(Path("ml/clip_results.json").read_text())
    with open("datasets/india.csv") as f:
        rows = [r for r in csv.DictReader(f) if r["split"] == "test"]
    pred = [
        classify(Path("datasets/india-clean") / (r["sha256"] + ".png")) for r in rows
    ]
    actual = {
        c: evaluate([r["label"] == c for r in rows], [c in p for p in pred])
        for c in codes
    }
    if actual != baseline["metrics"]:
        raise ValueError("API and evaluation disagree")
    print("API matched", len(rows), flush=True)
    options = ort.SessionOptions()
    options.intra_op_num_threads = 2
    model = ort.InferenceSession(
        "checkpoints/india-b0.onnx", options, providers=["CPUExecutionProvider"]
    )
    thresholds = json.loads(Path("checkpoints/india-b0.json").read_text())["thresholds"]

    def old(p):
        with Image.open(p) as im:
            return np.array(codes)[
                model.run(None, {"image": api.preprocess_image_for_model(im)})[0][0]
                >= thresholds
            ].tolist()

    sample = pool()[::16]
    photos = [fetch(row) for row in sample]
    report = {"sample": len(photos), "labels": "unknown", "api_replay": len(rows)}
    for name, method in [("b0", old), ("scene", classify)]:
        flags = [method(p) for p in photos]
        report[name] = {c: sum(c in p for p in flags) for c in codes}
    print(report)
    Path("ml/scene_audit.json").write_text(json.dumps(report, indent=2) + "\n")


if __name__ == "__main__":
    run()
