"""Fit four independent heads on frozen EfficientNet-B0 features and export for CPU."""

import argparse
import csv
import hashlib
import json
from pathlib import Path

import numpy as np
import torch
from PIL import Image
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import confusion_matrix, f1_score, precision_score, recall_score
from torch import nn
from torchvision.models import EfficientNet_B0_Weights, efficientnet_b0

CODES = ["road_damage", "garbage", "waterlogging", "open_drain"]
NAMES = [
    "pothole_road_damage",
    "garbage_dumping",
    "road_waterlogging",
    "manhole_defect",
]
HEADS = Path("ml/heads.npz")
MANIFEST = Path("ml/manifest.csv")


def backbone(checkpoint):
    if checkpoint:
        if (
            hashlib.sha256(checkpoint.read_bytes()).hexdigest()
            != "7f5810bc96def8f7552d5b7e68d53c4786f81167d28291b21c0d90e1fca14934"
        ):
            raise ValueError("Unexpected EfficientNet checkpoint")
        model = efficientnet_b0(weights=None)
        model.load_state_dict(
            torch.load(checkpoint, map_location="cpu", weights_only=True)
        )
    else:
        model = efficientnet_b0(weights=EfficientNet_B0_Weights.IMAGENET1K_V1)
    model.classifier = nn.Identity()
    return model.eval()


@torch.inference_mode()
def train(model, root):
    with MANIFEST.open() as f:
        rows = list(csv.DictReader(f))
    x = []
    for offset in range(0, len(rows), 32):
        batch = []
        for row in rows[offset : offset + 32]:
            with Image.open(root / "clean" / (row["sha256"] + ".png")) as im:
                batch.append(np.asarray(im, dtype=np.float32) / 255)
        images = torch.from_numpy(np.stack(batch))
        inputs = (
            (images - torch.tensor([0.485, 0.456, 0.406]))
            / torch.tensor([0.229, 0.224, 0.225])
        ).permute(0, 3, 1, 2)
        x.append(model(inputs).numpy())
        if offset % 160 == 0:
            print("Extracted", offset + len(batch), flush=True)
    x = np.concatenate(x)
    splits = np.array([r["split"] for r in rows])
    tr, val, test = [splits == s for s in ("train", "validation", "test")]
    weights = []
    biases = []
    metrics = {}
    for code, name in zip(CODES, NAMES):
        y = np.array([r["label"] == code for r in rows])
        clf = LogisticRegression(class_weight="balanced", max_iter=500, C=0.1).fit(
            x[tr], y[tr]
        )
        scores = clf.predict_proba(x)[:, 1]
        threshold = max(
            [i / 100 for i in range(30, 91, 5)],
            key=lambda t: (f1_score(y[val], scores[val] >= t), t),
        )
        pred = scores[test] >= threshold
        truth = y[test]
        metrics[name] = dict(
            threshold=threshold,
            version="gg-pune-2",
            precision=precision_score(truth, pred, zero_division=0),
            recall=recall_score(truth, pred),
            f1=f1_score(truth, pred),
            confusion=confusion_matrix(truth, pred).tolist(),
        )
        weights.append(clf.coef_[0])
        biases.append(clf.intercept_[0])
    np.savez(HEADS, weights=np.float32(weights), bias=np.float32(biases))
    print(metrics)
    Path("ml/metrics.json").write_text(json.dumps(metrics, indent=2) + "\n")


def export(model, out):
    import onnxruntime as ort

    ort.disable_telemetry_events()
    head = nn.Linear(1280, 4)
    with np.load(HEADS, allow_pickle=False) as params:
        head.load_state_dict(
            {
                "weight": torch.from_numpy(params["weights"]),
                "bias": torch.from_numpy(params["bias"]),
            }
        )
    net = nn.Sequential(model, head, nn.Sigmoid()).eval()
    sample = torch.randn(1, 3, 224, 224)
    out.mkdir(exist_ok=True, parents=True)
    tmp = out / "civic.tmp"
    torch.onnx.export(
        net,
        sample,
        str(tmp),
        opset_version=17,
        input_names=["image"],
        output_names=["probabilities"],
        dynamo=False,
    )
    options = ort.SessionOptions()
    options.intra_op_num_threads = 2
    session = ort.InferenceSession(
        str(tmp), options, providers=["CPUExecutionProvider"]
    )
    result = session.run(None, {"image": sample.numpy()})[0]
    np.testing.assert_allclose(result, net(sample).detach().numpy(), atol=1e-5)
    (out / "thresholds.json").write_bytes(Path("ml/metrics.json").read_bytes())
    tmp.replace(out / "civic.onnx")
    print("ONNX parity passed")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--train", type=Path, help="Prepared dataset root. Omit to export saved heads."
    )
    parser.add_argument("--checkpoint", type=Path)
    parser.add_argument("--out", type=Path, default=Path("ml_assets/models"))
    args = parser.parse_args()
    torch.set_num_threads(1)
    net = backbone(args.checkpoint).to(memory_format=torch.channels_last)
    if args.train:
        train(net, args.train)
    export(net, args.out)
