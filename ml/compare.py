"""Opt-in GPU comparisons. The field set is never used by the optimiser or threshold search."""

import argparse
import csv
import hashlib
import io
import json
import random
from pathlib import Path

import numpy as np
import torch
from india_images import CACHE, MANIFEST
from PIL import Image, ImageDraw
from torch import nn
from torch.utils.data import DataLoader, Dataset
from torchvision import transforms
from train_images import CODES
from ward_benchmark import classes, evaluate, prepare

MODELS = {
    "efficientnet": "efficientnet_b0",
    "convnext": "convnext_tiny",
    "vit": "vit_tiny_patch16_224",
    "indic": "ai4bharat/IndicBERTv2-MLM-only",
    "muril": "google/muril-base-cased",
}


def revision(name):
    return (
        {"revision": "8598f13fe52443bc3fc054fcd665944560145b5c"}
        if name == MODELS["indic"]
        else {}
    )


def weather(image):
    if random.random() < 0.2:
        buffer = io.BytesIO()
        image.save(buffer, "JPEG", quality=random.randint(28, 72))
        image = Image.open(io.BytesIO(buffer.getvalue())).convert("RGB")
    if random.random() < 0.15:
        image = image.copy()
        draw = ImageDraw.Draw(image, "RGBA")
        for _ in range(96):
            x, y = random.randrange(224), random.randrange(224)
            draw.line((x, y, x - 3, y + 10), fill=(190, 205, 215, 72))
    return image


class Cases(Dataset):
    def __init__(self, items, labels, tokenizer, train):
        self.items = items
        self.labels = labels
        self.tokenizer = tokenizer
        aug = (
            [
                transforms.RandomHorizontalFlip(),
                transforms.RandomApply([transforms.GaussianBlur(5)], p=0.2),
                transforms.ColorJitter(brightness=(0.35, 1.1)),
                weather,
            ]
            if train
            else []
        )
        self.transform = transforms.Compose(
            [
                transforms.Resize((224, 224)),
                *aug,
                transforms.ToTensor(),
                transforms.Normalize([0.485, 0.456, 0.406], [0.229, 0.224, 0.225]),
            ]
        )

    def __len__(self):
        return len(self.items)

    def __getitem__(self, i):
        data, label = self.items[i]
        if self.tokenizer:
            tokens = self.tokenizer(
                data,
                max_length=96,
                padding="max_length",
                truncation=True,
                return_tensors="pt",
            )
            inputs = (tokens.input_ids[0], tokens.attention_mask[0])
        else:
            with Image.open(data) as im:
                inputs = (self.transform(im.convert("RGB")),)
        return inputs, torch.tensor(
            [float(code in label.split("|")) for code in self.labels]
        )


class TextHead(nn.Module):
    def __init__(self, name, n):
        super().__init__()
        from transformers import AutoModel

        self.encoder = AutoModel.from_pretrained(
            name, trust_remote_code=False, attn_implementation="eager", **revision(name)
        )
        self.head = nn.Linear(self.encoder.config.hidden_size, n)

    def forward(self, ids, mask):
        x = self.encoder(input_ids=ids, attention_mask=mask).last_hidden_state
        return self.head(
            (x * mask.unsqueeze(-1)).sum(1) / mask.sum(1, keepdim=True).clamp_min(1)
        )


def indic_tokenizer(path):
    from transformers import PreTrainedTokenizerFast

    return PreTrainedTokenizerFast(
        tokenizer_file=str(path),
        pad_token="[PAD]",
        cls_token="[CLS]",
        sep_token="[SEP]",
        unk_token="[UNK]",
        mask_token="[MASK]",
    )


def run(key, epochs, evaluate_only=False):
    import timm
    from transformers import AutoTokenizer

    torch.manual_seed(42)
    np.random.seed(42)
    random.seed(42)
    out = Path("checkpoints") / key
    out.mkdir(parents=True, exist_ok=True)
    if not evaluate_only and any(
        (out / name).exists() for name in ("best.pt", "metrics.json", "evaluation.json")
    ):
        raise FileExistsError(
            f"Archive {out} before a fresh run, or use --evaluate-only"
        )
    if evaluate_only and (out / "metrics.json").exists():
        raise FileExistsError("Archive the completed export before re-evaluating")
    text = key in ("indic", "muril")
    labels = list(classes) if text else CODES
    tokenizer = None
    if text:
        if key == "indic":
            from fetch import INDIC, INDIC_SHA, fetch

            path = Path("datasets/indic/tokenizer.json")
            fetch(INDIC + "tokenizer.json", path, INDIC_SHA)
            tokenizer = indic_tokenizer(path)
        else:
            tokenizer = AutoTokenizer.from_pretrained(
                MODELS[key], trust_remote_code=False, **revision(MODELS[key])
            )
        tokenizer.save_pretrained(out / "tokenizer")
        model = TextHead(MODELS[key], len(labels))
        head = model.head
        late = model.encoder.encoder.layer[-1]
        records = [(s, c, fold) for s, _, c, fold in prepare()]
    else:
        model = timm.create_model(MODELS[key], pretrained=True, num_classes=len(labels))
        head = model.get_classifier()
        late = (model.stages if key == "convnext" else model.blocks)[-1]
        with MANIFEST.open() as f:
            records = [
                (CACHE / (r["sha256"] + ".png"), r["label"], r["split"])
                for r in csv.DictReader(f)
            ]
    checkpoint = out / "best.pt"
    if evaluate_only:
        model.load_state_dict(
            torch.load(checkpoint, map_location="cpu", weights_only=True)
        )
    model.cuda()
    loaders = {}
    for fold in ["train", "validation", "test"]:
        ds = Cases(
            [(s, c) for s, c, k in records if k == fold],
            labels,
            tokenizer,
            fold == "train",
        )
        if not len(ds):
            raise ValueError("Empty fold " + fold)
        loaders[fold] = DataLoader(
            ds, batch_size=12, shuffle=fold == "train", num_workers=0
        )
    train = loaders["train"].dataset.items
    pos = torch.tensor(
        [sum(c in y.split("|") for _, y in train) for c in labels], device="cuda"
    )
    mask = pos.gt(0) & pos.lt(len(train))
    loss_fn = nn.BCEWithLogitsLoss(
        pos_weight=((len(train) - pos) / pos.clamp_min(1)).clamp(0.25, 40)
    )

    def epoch(split, optimizer=None):
        model.train(optimizer is not None)
        if optimizer:
            for module in model.modules():
                if (
                    isinstance(module, nn.modules.batchnorm._BatchNorm)
                    and not module.weight.requires_grad
                ):
                    module.eval()
        preds, truth, losses = [], [], []
        for inputs, y in loaders[split]:
            with torch.set_grad_enabled(optimizer is not None):
                logits = model(*(x.cuda() for x in inputs))
                loss = loss_fn_subset(logits, y.cuda())
                if optimizer:
                    optimizer.zero_grad()
                    loss.backward()
                    nn.utils.clip_grad_norm_(model.parameters(), 1.0)
                    optimizer.step()
                losses.append(loss.item() * len(y))
                preds.extend(logits.detach().sigmoid().cpu().numpy())
                truth.extend(y.numpy())
        return (
            sum(losses) / len(truth),
            np.asarray(preds),
            np.asarray(truth, dtype=bool),
        )

    def loss_fn_subset(x, y):
        return nn.functional.binary_cross_entropy_with_logits(
            x[:, mask], y[:, mask], pos_weight=loss_fn.pos_weight[mask]
        )

    best = float("inf")
    for stage, lr in enumerate([] if evaluate_only else [1e-3, 5e-5, 1e-5]):
        model.requires_grad_(stage == 2)
        head.requires_grad_(True)
        if stage:
            late.requires_grad_(True)
        optimizer = torch.optim.AdamW(
            [p for p in model.parameters() if p.requires_grad], lr=lr
        )
        patience = 0
        for i in range(epochs):
            train_loss, _, _ = epoch("train", optimizer)
            score, _, _ = epoch("validation")
            with (out / "history.jsonl").open("a") as history:
                history.write(
                    json.dumps(
                        dict(
                            stage=stage,
                            epoch=i,
                            train_loss=train_loss,
                            validation_loss=score,
                        )
                    )
                    + "\n"
                )
            print(key, stage, i, score, flush=True)
            if score < best:
                best = score
                temporary = out / "best.partial"
                torch.save(model.state_dict(), temporary)
                temporary.replace(checkpoint)
                patience = 0
            else:
                patience += 1
                if patience >= 2:
                    break
        model.load_state_dict(
            torch.load(checkpoint, weights_only=True, map_location="cpu")
        )
    _, scores, y = epoch("validation")
    thresholds = []
    for i in range(len(labels)):
        thresholds.append(
            float(
                max(
                    np.arange(1, 40) / 40,
                    key=lambda t: (evaluate(y[:, i], scores[:, i] >= t)["f1"], t),
                )
            )
            if mask[i] and len(set(y[:, i])) == 2
            else 1.1
        )
    _, scores, y = epoch("test")
    metrics = {
        c: evaluate(y[:, i], scores[:, i] >= thresholds[i])
        for i, c in enumerate(labels)
    }
    # Preserve evaluation even if ONNX export runs out of host RAM.
    evaluation = {
        "name": MODELS[key],
        "classes": labels,
        "thresholds": thresholds,
        "test": metrics,
        "publish": False,
        "field": "NOT RUN",
    }
    (out / "evaluation.json").write_text(json.dumps(evaluation, indent=2))
    model.cpu().eval()
    sample = tuple(t[:2] for t in next(iter(loaders["test"]))[0])
    names = ["ids", "mask"] if text else ["image"]
    path = out / "logits.onnx"
    torch.onnx.export(
        model,
        sample,
        str(path),
        input_names=names,
        output_names=["logits"],
        dynamic_axes={n: {0: "batch"} for n in names + ["logits"]},
        opset_version=17,
        dynamo=False,
    )
    import onnxruntime as ort

    ort.disable_telemetry_events()
    actual = ort.InferenceSession(str(path), providers=["CPUExecutionProvider"]).run(
        None, {n: x.numpy() for n, x in zip(names, sample, strict=True)}
    )[0]
    np.testing.assert_allclose(
        model(*sample).detach().numpy(), actual, atol=1e-4, rtol=1e-3
    )
    with path.open("rb") as source:
        digest = hashlib.file_digest(source, "sha256").hexdigest()
    report = {
        **evaluation,
        "sha256": digest,
        "output": "logits",
    }
    (out / "metrics.json").write_text(json.dumps(report, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("model", choices=list(MODELS))
    parser.add_argument("--epochs", type=int, default=4)
    parser.add_argument(
        "--evaluate-only",
        action="store_true",
        help="Recover a local best.pt after a failed evaluation or export",
    )
    args = parser.parse_args()
    if args.epochs < 1:
        parser.error("epochs must be positive")
    if not torch.cuda.is_available():
        raise SystemExit("NOT RUN. Select a GPU runtime.")
    run(args.model, args.epochs, args.evaluate_only)
