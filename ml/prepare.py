"""Build a reproducible image inventory. Never copy raw files into git."""

import csv
import json
import sys
import zipfile
from collections import Counter
from hashlib import sha256
from io import BytesIO
from pathlib import Path

import numpy as np
from PIL import Image, ImageOps
from sklearn.model_selection import StratifiedGroupKFold

LABELS = dict(
    potholes="road_damage",
    cracks="road_damage",
    broken_edges="road_damage",
    open_manholes="open_drain",
    waterlogged_roads="waterlogging",
    construction_zones="other",
)


def sources(root):
    with zipfile.ZipFile(root / "pune.zip") as archive:
        for key in sorted(archive.namelist()):
            if key.endswith("/"):
                continue
            _, task, result, _ = key.split("/")
            if result not in ("yes", "no"):
                raise ValueError(key)
            label = {"garbage": "garbage", "pothole": "road_damage"}[task]
            yield (
                f"pune.zip/{key}",
                label if result == "yes" else "other",
                archive.read(key),
            )

    for file in sorted((root / "irdid/images").glob("*/*.jpg")):
        yield str(file.relative_to(root)), LABELS[file.parent.name], file.read_bytes()
    for name, label, splits in [
        ("garbage-object-detection", "garbage", ["valid", "test"]),
        ("pothole-segmentation", "road_damage", ["train", "valid", "test"]),
    ]:
        for split in splits:
            path = root / f"{name}-{split}.zip"
            with zipfile.ZipFile(path) as z:
                info = json.loads(z.read("_annotations.coco.json"))
                positives = {a["image_id"] for a in info["annotations"]}
                for item in sorted(
                    info["images"],
                    key=lambda i: sha256(i["file_name"].encode()).digest(),
                )[:300]:
                    if item["id"] in positives:
                        key = item["file_name"]
                        yield f"{path.name}/{key}", label, z.read(key)


def dhash(image):
    a = np.array(image.convert("L").resize((9, 8), Image.Resampling.LANCZOS))
    return int.from_bytes(np.packbits(a[:, 1:] > a[:, :-1]).tobytes(), "big")


def prepare(root):
    cache = root / "clean"
    cache.mkdir(exist_ok=True)
    counts = Counter()
    hashes = {}
    conflicts = set()
    rows = {}
    for key, label, raw in sources(root):
        counts["candidates"] += 1
        digest = sha256(raw).hexdigest()
        if digest in rows:
            counts["duplicate"] += 1
            if rows[digest]["label"] != label:
                conflicts.add(digest)
            continue
        try:
            target = cache / (digest + ".png")
            if not target.exists():
                with Image.open(BytesIO(raw)) as im:
                    if min(im.size) < 32 or not 0.2 <= im.width / im.height <= 5:
                        counts["size"] += 1
                        continue
                    if key.startswith("pune.zip/"):
                        im.draft("RGB", (448, 448))
                    image = ImageOps.exif_transpose(im).convert("RGB")
                    image.resize((224, 224), Image.Resampling.BILINEAR).save(
                        target, compress_level=0
                    )
            with Image.open(target) as im:
                hashes[digest] = (dhash(im), dhash(ImageOps.mirror(im)))
        except OSError:
            counts["corrupt"] += 1
            continue
        rows[digest] = dict(source=key, label=label, sha256=digest)
    for digest in conflicts:
        del rows[digest]
    counts["conflicting_labels"] = len(conflicts)
    parents = list(range(len(rows)))

    def find(i):
        while parents[i] != i:
            parents[i] = parents[parents[i]]
            i = parents[i]
        return i

    seen = []
    for i, digest in enumerate(rows):
        a, b = hashes[digest]
        for j, h in enumerate(seen):
            if min((a ^ h).bit_count(), (b ^ h).bit_count()) <= 6:
                parents[find(i)] = find(j)
        seen.append(a)
    records = list(rows.values())
    groups = [find(i) for i in range(len(records))]
    labels = [r["label"] for r in records]
    folds = StratifiedGroupKFold(5, shuffle=True, random_state=42)
    for fold, (_, idx) in enumerate(folds.split(groups, labels, groups)):
        for i in idx:
            records[i].update(
                scene=groups[i],
                split=["test", "validation", "train", "train", "train"][fold],
            )
    with open("ml/manifest.csv", "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(records[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(records)
    counts.update(kept=len(records), groups=len(set(groups)))
    print(counts, Counter((r["label"], r["split"]) for r in records))
    Path("ml/audit.json").write_text(json.dumps(counts, indent=2) + "\n")


if __name__ == "__main__":
    prepare(Path(sys.argv[1]))
