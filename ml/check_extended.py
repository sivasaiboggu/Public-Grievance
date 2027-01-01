"""Replay the four project illustrations against offline EfficientNet heads."""

import argparse
import json
from pathlib import Path

import numpy as np
import torch
from PIL import Image, ImageOps
from scipy.special import expit
from train_images import backbone

LABELS = ("road_damage", "garbage", "waterlogging", "open_drain")


@torch.inference_mode()
def replay(weights):
    torch.set_num_threads(2)
    images = sorted(Path("ml_assets/local_eval/genuine").glob("slide-*.jpg"))
    if [p.name.split("-")[1] for p in images] != ["1", "2", "3", "4"]:
        raise ValueError("Expected exactly the four ordered demonstration images")
    with np.load(weights, allow_pickle=False) as heads:
        params = np.stack([heads[name] for name in LABELS])
    if params.shape != (4, 1282) or not np.isfinite(params).all():
        raise ValueError("Invalid head weights")
    model = backbone(Path("datasets/efficientnet.pth")).to(
        memory_format=torch.channels_last
    )
    batch = []
    for path in images:
        with Image.open(path) as src:
            im = ImageOps.exif_transpose(src).convert("RGB")
            batch.append(
                np.asarray(
                    im.resize((224, 224), Image.Resampling.BILINEAR), dtype=np.float32
                )
                / 255
            )
    x = torch.from_numpy(np.stack(batch))
    x = (
        (x - torch.tensor([0.485, 0.456, 0.406])) / torch.tensor([0.229, 0.224, 0.225])
    ).permute(0, 3, 1, 2)
    features = ((model(x) + model(x.flip(3))) / 2).numpy()
    scores = expit(features @ params[:, :-2].T + params[:, -2])
    return [
        {
            "image": path.name,
            "expected": expected,
            "flagged": [k for k, passed in zip(LABELS, row >= params[:, -1]) if passed],
            "scores": {k: round(float(s), 5) for k, s in zip(LABELS, row)},
        }
        for path, expected, row in zip(images, LABELS, scores)
    ]


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--weights", type=Path, default=Path("ml/extended-heads.npz"))
    print(json.dumps(replay(parser.parse_args().weights), indent=2))
