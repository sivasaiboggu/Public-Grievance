"""Four offline visual heads. Source labels are proxies, never municipal verdicts."""

import csv
import hashlib
import io
import json
import zipfile
from collections import Counter
from pathlib import Path

import fetch_india
import india_images as data
import numpy as np
import torch
from fetch import HF, fetch
from PIL import Image, ImageOps
from prepare import dhash
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import classification_report, f1_score
from train_images import backbone


def training_archive():
    repo = "keremberke/garbage-object-detection"
    rev = "d8ad1490da2686d7af5c6a7f3d8844f0f9542b0f"
    sha = "9b69a508febe33f1b317bb288c768e87ec129598112451c2e8ee40ba3797d17e"
    name = "garbage-object-detection-train.zip"
    fetch(
        f"{HF}/datasets/{repo}/resolve/{rev}/data/train.zip",
        data.DATA / name,
        {name: sha},
    )
    return rev, sha


def extend(rows, source, splits, label, limit=None):
    seen = []
    known = {row["sha256"] for row in rows}
    for digest in sorted(known):
        with Image.open(data.CACHE / (digest + ".png")) as base:
            seen.append(dhash(base))
    counts = Counter()
    for split in splits:
        name = f"{source}-{split}.zip"
        if source == "pothole-segmentation":
            fetch(
                f"{HF}/datasets/keremberke/{source}/resolve/main/data/{split}.zip",
                data.DATA / name,
            )
        with zipfile.ZipFile(data.DATA / name) as archive:
            meta = json.loads(archive.read("_annotations.coco.json"))
            positive = {a["image_id"] for a in meta["annotations"]}
            for image in sorted(
                meta["images"],
                key=lambda i: hashlib.sha256(i["file_name"].encode()).digest(),
            ):
                if limit and counts["added"] >= limit:
                    break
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
                    im = (
                        ImageOps.exif_transpose(src)
                        .convert("RGB")
                        .resize((224, 224), Image.Resampling.BILINEAR)
                    )
                a, b = dhash(im), dhash(ImageOps.mirror(im))
                if any(
                    min((a ^ h).bit_count(), (b ^ h).bit_count()) <= 6 for h in seen
                ):
                    counts["similar"] += 1
                    continue
                im.save(data.CACHE / (digest + ".png"))
                seen.append(a)
                rows.append({"sha256": digest, "label": label, "split": "train"})
                counts["added"] += 1
    print(source, splits, dict(counts), flush=True)
    if not counts["added"]:
        raise RuntimeError("No new annotated photos")
    return counts


@torch.inference_mode()
def experiment(large=False):
    torch.set_num_threads(2)
    if not large:
        fetch_india.main()
        data.build(shared_scenes=True)
    with data.MANIFEST.open() as stream:
        rows = list(csv.DictReader(stream))
    if large:
        counts = Counter(r["split"] for r in rows)
        if (
            len({r["sha256"] for r in rows}) != len(rows)
            or sum(r["scene"] == "India-RDD" for r in rows) != 2755
            or counts != {"train": 3501, "validation": 256, "test": 236}
            or any(r["split"] != "train" for r in rows if r["scene"] == "India-RDD")
        ):
            raise ValueError("Prepare the complete India research split first")
    waste = "garbage-object-detection"
    previous = extend(rows, waste, ("valid", "test"), "garbage")
    roads = extend(
        rows, "pothole-segmentation", ("train", "valid", "test"), "road_damage"
    )
    revision, checksum = training_archive()
    extra = extend(rows, waste, ("train",), "garbage", 4000 if large else 2000)
    net = backbone(data.DATA / "efficientnet.pth").to(memory_format=torch.channels_last)
    features = []
    for start in range(0, len(rows), 32):
        if start % 1024 == 0:
            print(f"Extracted features for {start} of {len(rows)} images", flush=True)
        batch = []
        for row in rows[start : start + 32]:
            with Image.open(data.CACHE / (row["sha256"] + ".png")) as im:
                batch.append(np.asarray(im, dtype=np.float32) / 255)
        x = torch.from_numpy(np.stack(batch))
        x = (x - torch.tensor([0.485, 0.456, 0.406])) / torch.tensor(
            [0.229, 0.224, 0.225]
        )
        batch_tensor = x.permute(0, 3, 1, 2)
        features.append(((net(batch_tensor) + net(batch_tensor.flip(3))) / 2).numpy())
    features = np.concatenate(features)
    split = np.array([r["split"] for r in rows])
    val, test = split == "validation", split == "test"
    report = {
        "previous": dict(previous),
        "roads": dict(roads),
        "extra": dict(extra),
        "revision": revision,
        "checksum": checksum,
        "total": len(rows),
        "validation": int(val.sum()),
        "test": int(test.sum()),
    }
    print(f"Fitting classifiers for {len(rows)} images", flush=True)
    params = {}
    for label in ["road_damage", "garbage", "waterlogging", "open_drain"]:
        y = np.array([r["label"] == label for r in rows], dtype=int)
        scores = {}
        for name in ("uniform", "balanced"):
            train = split == "train"
            clf = LogisticRegression(class_weight="balanced", C=0.1, max_iter=1000)
            labels = np.array([r["label"] for r in rows])[train]
            # Preserve class priors from the shared training scenes despite source expansion.
            ref = Counter(
                r["label"]
                for r in rows
                if r.get("scene") not in (None, "India-RDD") and r["split"] == "train"
            )
            freq = Counter(labels)
            w = np.array([ref[k] / freq[k] for k in labels])
            for value in (0, 1):
                group = y[train] == value
                w[group] *= group.sum() / w[group].sum()
            clf.fit(
                features[train],
                y[train],
                sample_weight=w if name == "balanced" else None,
            )
            prob = clf.predict_proba(features)[:, 1]
            threshold = max(
                [i / 100 for i in range(30, 91, 5)],
                key=lambda t: (f1_score(y[val], prob[val] >= t), t),
            )
            stats = classification_report(
                y[test], prob[test] >= threshold, output_dict=True, zero_division=0
            )["1"]
            scores[name] = dict(train=int(train.sum()), threshold=threshold, **stats)
            if name == "balanced":
                params[label] = np.r_[clf.coef_[0], clf.intercept_, threshold]
        report[label] = scores
        print(label, scores["balanced"], flush=True)
    if large:
        report["india_rdd"] = sum(r.get("scene") == "India-RDD" for r in rows)
        report["folds"] = {
            k: dict(Counter(r["label"] for r in rows if r["split"] == k))
            for k in ("train", "validation", "test")
        }
        np.savez("ml/extended-heads.npz", **params)
        Path("ml/extended-results.json").write_text(json.dumps(report, indent=2) + "\n")
        return
    np.savez("scene-weights.npz", **params)
    print("OBJECT_METRICS", json.dumps(report), flush=True)
    Path("expanded-results.json").write_text(json.dumps(report, indent=2))


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument("--large", action="store_true")
    experiment(parser.parse_args().large)
