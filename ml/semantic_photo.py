"""Independent zero-shot defect checks using pinned CLIP embeddings."""

import csv
import hashlib
import json
from pathlib import Path

import numpy as np
import onnxruntime as ort
import requests
from PIL import Image, ImageOps
from tokenizers import Tokenizer

ROOT = Path("checkpoints/clip")
REV = "6b7c523703ae26e39be4b03774966f8571c7f523"
FILES = {
    "text_model_quantized.onnx": "73baab855d406190da9faa498cfedf65f15cf309f4cc7385b7b032e6d08e5c3a",
    "vision_model_quantized.onnx": "583fd1110a514667812fee7d684952aaf82a99b959760c8d7dca7e0ab9839299",
    "tokenizer.json": "f7f3b7af117d467b58374797691a6438d3e6b9e9cef800dfd5dced7f697a90cd",
}
PROMPTS = {
    "road_damage": [
        "a pothole in a damaged asphalt road",
        "cracked and broken road pavement",
    ],
    "garbage": [
        "a pile of garbage dumped beside a street",
        "litter, trash, plastic waste and rubbish",
    ],
    "waterlogging": [
        "a flooded street after heavy rain",
        "standing water covering a road",
    ],
    "open_drain": [
        "a dangerous open manhole without a cover in a street",
        "an uncovered sewer hole in the road",
    ],
    "other": [
        "a normal intact paved street",
        "a construction site",
        "an unrelated photograph",
    ],
}


def unit(a):
    return a / np.linalg.norm(a, axis=-1, keepdims=True).clip(1e-9)


def setup():
    ROOT.mkdir(exist_ok=True, parents=True)
    for name, sha in FILES.items():
        p = ROOT / name
        if not p.exists():
            remote = ("onnx/" if name.endswith(".onnx") else "") + name
            response = requests.get(
                f"https://huggingface.co/Xenova/clip-vit-base-patch32/resolve/{REV}/{remote}",
                timeout=180,
            )
            response.raise_for_status()
            if hashlib.sha256(response.content).hexdigest() != sha:
                raise ValueError(name)
            p.write_bytes(response.content)
        if hashlib.sha256(p.read_bytes()).hexdigest() != sha:
            raise ValueError(name)
    opts = ort.SessionOptions()
    opts.intra_op_num_threads = 3
    ort.disable_telemetry_events()

    def load(kind):
        return ort.InferenceSession(
            str(ROOT / f"{kind}_model_quantized.onnx"),
            opts,
            providers=["CPUExecutionProvider"],
        )

    tok = Tokenizer.from_file(str(ROOT / "tokenizer.json"))
    text = load("text")
    vectors = []
    for prompts in PROMPTS.values():
        items = []
        for prompt in prompts:
            ids = tok.encode("a photo of " + prompt).ids
            items.append(
                text.run(None, {"input_ids": np.array([ids], dtype=np.int64)})[0][0]
            )
        vectors.append(unit(items).mean(0))
    return load("vision"), unit(vectors)


def encode(session, path):
    with Image.open(path) as im:
        rgb = (
            ImageOps.exif_transpose(im)
            .convert("RGB")
            .resize((224, 224), Image.Resampling.BICUBIC)
        )
        x = (np.asarray(rgb) / 255 - [0.48145466, 0.4578275, 0.40821073]) / [
            0.26862954,
            0.26130258,
            0.27577711,
        ]
    return unit(
        session.run(
            None, {"pixel_values": x.transpose(2, 0, 1)[None].astype("float32")}
        )[0]
    )[0]


def benchmark():
    from ward_benchmark import evaluate

    model, vectors = setup()

    def score(p):
        return encode(model, p) @ vectors.T

    codes = list(PROMPTS)
    probes = {}
    for p in sorted(Path("apps/web/public/images/auth/source").glob("slide-*.jpg")):
        s = score(p)
        probes[p.name] = codes[s.argmax()]
    print(probes, flush=True)
    with open("datasets/india.csv") as stream:
        rows = [r for r in csv.DictReader(stream) if r["split"] == "test"]
    pred = [
        codes[score(Path("datasets/india-clean") / (r["sha256"] + ".png")).argmax()]
        for r in rows
    ]
    metrics = {
        c: evaluate([r["label"] == c for r in rows], [p == c for p in pred])
        for c in codes[:-1]
    }
    result = {
        "probes": probes,
        "metrics": metrics,
        "abstained": pred.count("other"),
        "total": len(rows),
        "release": False,
    }
    Path("ml/semantic_photo.json").write_text(json.dumps(result, indent=2) + "\n")
    print(result)


if __name__ == "__main__":
    benchmark()
