"""Fine-tune the final LayerNorm and a classification head on Bengaluru subcategories."""

import json
from pathlib import Path

import numpy as np
import torch
from app.ml.indic import LABELS, PARAMS, encoder
from bengaluru import records, split, texts, y
from sklearn.metrics import classification_report

root = Path("datasets")
torch.manual_seed(42)
torch.set_num_threads(5)
embed, (scale, shift) = encoder(root / "indic")
chunks = []
for i in range(0, len(y), 48):
    chunks.append(embed(texts[i : i + 48]))
    if i % 960 == 0:
        print(i, flush=True)
x = torch.cat(chunks)
scale.requires_grad_()
shift.requires_grad_()
head = torch.nn.Linear(768, 5)
opt = torch.optim.AdamW([scale, shift, *head.parameters()], lr=0.003)
tr = np.where(split >= 2)[0]
val = split == 1
test = split == 0
loss = torch.nn.CrossEntropyLoss(
    weight=torch.tensor(np.bincount(y[tr]) ** -0.5, dtype=torch.float32)
)
rng = np.random.default_rng(42)
for epoch in range(24):
    rng.shuffle(tr)
    for i in range(0, len(tr), 128):
        ids = tr[i : i + 128]
        opt.zero_grad()
        scores = head(x[ids] * scale + shift)
        loss(scores, torch.tensor(y[ids])).backward()
        opt.step()
with torch.no_grad():
    probs = head(x * scale + shift).softmax(1).numpy()
pred = probs.argmax(1)
threshold = []
for i in range(4):
    for cutoff in np.arange(0.55, 0.96, 0.05):
        accepted = val & (pred == i) & (probs[:, i] >= cutoff)
        if accepted.sum() >= 10 and (y[accepted] == i).mean() >= 0.80:
            break
    else:
        cutoff = 1.1
    threshold.append(round(float(cutoff), 2))
np.savez(
    PARAMS,
    scale=scale.detach().numpy(),
    shift=shift.detach().numpy(),
    weight=head.weight.detach().numpy(),
    bias=head.bias.detach().numpy(),
    threshold=threshold,
)
predicted = np.where(probs.max(1) >= np.array(threshold + [0])[pred], pred, 4)
report = dict(
    raw=len(records),
    train=len(tr),
    validation=int(val.sum()),
    test=int(test.sum()),
    threshold=threshold,
)
for name, output in [("classifier", pred), ("accepted", predicted)]:
    report[name] = classification_report(
        y[test], output[test], target_names=LABELS, output_dict=True, zero_division=0
    )
Path("ml/indic_metrics.json").write_text(json.dumps(report, indent=2) + "\n")
print(report)
