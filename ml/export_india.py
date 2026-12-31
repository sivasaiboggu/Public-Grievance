"""Export research heads separately. The application does not auto-install these."""

import hashlib
import json
from pathlib import Path

import numpy as np
import onnxruntime as ort
import torch
from torch import nn
from train_images import CODES, backbone


def export():
    source = Path("checkpoints/india-b0.npz")
    if not source.exists():
        source = Path("ml/india-b0.npz")
    with np.load(source, allow_pickle=False) as bundle:
        rows = np.stack([bundle[name] for name in CODES])
    head = nn.Linear(1280, len(rows))
    head.load_state_dict(
        {
            "weight": torch.tensor(rows[:, :-2], dtype=torch.float32),
            "bias": torch.tensor(rows[:, -2], dtype=torch.float32),
        }
    )
    path = Path("datasets/efficientnet.pth")
    model = nn.Sequential(
        backbone(path if path.exists() else None), head, nn.Sigmoid()
    ).eval()
    target = Path("checkpoints/india-b0.onnx")
    target.parent.mkdir(exist_ok=True)
    torch.manual_seed(42)
    sample = torch.randn(1, 3, 224, 224)
    torch.onnx.export(
        model,
        sample,
        str(target),
        input_names=["image"],
        output_names=["probabilities"],
        opset_version=17,
        dynamo=False,
    )
    opts = ort.SessionOptions()
    opts.intra_op_num_threads = 2
    session = ort.InferenceSession(
        str(target), opts, providers=["CPUExecutionProvider"]
    )
    delta = 0.0
    for example in [sample, torch.zeros_like(sample), torch.ones_like(sample)]:
        expected = model(example).detach().numpy()
        actual = session.run(None, {"image": example.numpy()})[0]
        np.testing.assert_allclose(actual, expected, atol=1e-5, rtol=1e-5)
        delta = max(delta, float(np.max(np.abs(actual - expected))))
    report = {
        "version": "india-research-1",
        "heads_sha256": hashlib.sha256(source.read_bytes()).hexdigest(),
        "onnx_sha256": hashlib.sha256(target.read_bytes()).hexdigest(),
        "classes": CODES,
        "thresholds": rows[:, -1].tolist(),
        "max_abs_delta": delta,
        "field": "NOT RUN",
        "release": False,
    }
    print(report)
    target.with_suffix(".json").write_text(json.dumps(report, indent=2) + "\n")


if __name__ == "__main__":
    export()
