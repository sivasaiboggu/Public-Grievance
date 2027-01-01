"""Offline test of additional annotated waste objects. Never infer illegal dumping."""

import csv
import hashlib
import io
import json
import zipfile
from collections import Counter
from pathlib import Path

import numpy as np
import torch
from PIL import Image, ImageOps
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import classification_report, f1_score

import fetch_india
import india_images as data
from prepare import dhash
from train_images import backbone


def extend(rows):
    seen = []
    known = {row["sha256"] for row in rows}
    for digest in sorted(known):
        with Image.open(data.CACHE / (digest + ".png")) as base:
            seen.append(dhash(base))
    counts = Counter()
    for split in ("valid", "test"):
        name = f"garbage-object-detection-{split}.zip"
        with zipfile.ZipFile(data.DATA / name) as archive:
            meta = json.loads(archive.read("_annotations.coco.json"))
            positive = {a["image_id"] for a in meta["annotations"]}
            for image in sorted(meta["images"], key=lambda i: i["file_name"]):
                if image["id"] not in positive:
                    continue
                counts["annotated"] += 1
                raw = archive.read(image["file_name"])
                digest = hashlib.sha256(raw).hexdigest()
                if digest in known:
                    counts["exact"] += 1
                    continue
                known.add(digest)
                with Image.open(io.BytesIO(raw)) as src:
                    src.draft("RGB", (448, 448))
                    im = ImageOps.exif_transpose(src).convert("RGB").resize(
                        (224, 224), Image.Resampling.BILINEAR
                    )
                a, b = dhash(im), dhash(ImageOps.mirror(im))
                if any(min((a ^ h).bit_count(), (b ^ h).bit_count()) <= 6 for h in seen):
                    counts["similar"] += 1
                    continue
                im.save(data.CACHE / (digest + ".png"))
                seen.append(a)
                rows.append(dict(sha256=digest, label="garbage", split="train"))
                counts["added"] += 1
    print("Waste-object audit", dict(counts), flush=True)
    if not counts["added"]:
        raise RuntimeError("No new annotated photos")
    return counts


@torch.inference_mode()
def experiment():
    torch.set_num_threads(2)
    fetch_india.main()
    data.build(shared_scenes=True)
    with data.MANIFEST.open() as stream:
        rows = list(csv.DictReader(stream))
    old = len(rows)
    counts = extend(rows)
    net = backbone(data.DATA / "efficientnet.pth").to(memory_format=torch.channels_last)
    features = []
    for start in range(0, len(rows), 32):
        batch = []
        for row in rows[start:start+32]:
            with Image.open(data.CACHE / (row["sha256"] + ".png")) as im:
                batch.append(np.asarray(im, dtype=np.float32) / 255)
        x = torch.from_numpy(np.stack(batch))
        x = (x - torch.tensor([.485, .456, .406])) / torch.tensor([.229, .224, .225])
        features.append(net(x.permute(0, 3, 1, 2)).numpy())
    features = np.concatenate(features)
    y = np.array([r["label"] == "garbage" for r in rows], dtype=int)
    split = np.array([r["split"] for r in rows])
    val, test = split == "validation", split == "test"
    report = {"audit": dict(counts), "total": len(rows), "test": int(test.sum())}
    for name, n in (("baseline", old), ("expanded", len(rows))):
        train = (split == "train") & (np.arange(len(rows)) < n)
        clf = LogisticRegression(class_weight="balanced", C=.1, max_iter=1000)
        clf.fit(features[train], y[train])
        prob = clf.predict_proba(features)[:, 1]
        threshold = max([i/100 for i in range(30, 91, 5)],
                        key=lambda t: (f1_score(y[val], prob[val] >= t), t))
        stats = classification_report(y[test], prob[test] >= threshold,
                                      output_dict=True, zero_division=0)["1"]
        report[name] = dict(train=int(train.sum()), threshold=threshold, **stats)
    print("OBJECT_METRICS", json.dumps(report), flush=True)
    Path("waste-results.json").write_text(json.dumps(report, indent=2))


if __name__ == "__main__":
    experiment()
