"""Refresh local copies of historical folds and add India RDD positives to training only."""

import csv
import hashlib
import io
import json
import zipfile
from collections import Counter
from pathlib import Path

from collect_india import ROOT, collect, index
from PIL import Image, ImageOps
from prepare import dhash

DATA = Path("datasets")
CACHE = DATA / "india-clean"
MANIFEST = DATA / "india.csv"


def build(available=False, shared_scenes=False):
    CACHE.mkdir(exist_ok=True, parents=True)
    with open("ml/manifest.csv") as f:
        old = list(csv.DictReader(f))
    hashes = {r["sha256"] for r in old}
    records = []
    seen = []
    counts = Counter()

    def keep(raw, row, extra=False):
        digest = hashlib.sha256(raw).hexdigest()
        if digest != row["sha256"]:
            raise ValueError("Unexpected content in local dataset")
        if extra and digest in hashes:
            counts["duplicates"] += 1
            return
        target = CACHE / (digest + ".png")
        if not target.exists():
            with Image.open(io.BytesIO(raw)) as image:
                image.draft("RGB", (448, 448))
                rgb = (
                    ImageOps.exif_transpose(image)
                    .convert("RGB")
                    .resize((224, 224), Image.Resampling.BILINEAR)
                )
                rgb.save(target, compress_level=0)
        with Image.open(target) as im:
            a, b = dhash(im), dhash(ImageOps.mirror(im))
        if extra and any(
            min((a ^ h).bit_count(), (b ^ h).bit_count()) <= 6 for h in seen
        ):
            counts["near_duplicates"] += 1
            return
        hashes.add(digest)
        seen.append(a)
        records.append(row)

    archives = {}
    try:
        for row in old:
            key, member = row["source"].split("/", 1)
            if key == "irdid" and (DATA / row["source"]).exists():
                keep((DATA / row["source"]).read_bytes(), row)
            elif key.startswith("garbage-object-detection-") and (DATA / key).exists():
                if key not in archives:
                    archives[key] = zipfile.ZipFile(DATA / key)
                keep(archives[key].read(member), row)
            else:
                counts["legacy_unavailable"] += 1
    finally:
        for z in archives.values():
            z.close()
    counts["legacy_restored"] = len(records)
    if shared_scenes and len(records) != 1238:
        raise ValueError(f"Expected 1,238 shared scenes, recovered {len(records)}")
    for r in [] if shared_scenes else index():
        if available:
            photo = ROOT / r["path"].replace("/labels/", "/images/").replace(
                ".txt", ".jpg"
            )
            if not photo.is_file():
                counts["rdd_unavailable"] += 1
                continue
        else:
            photo = collect(r)
        raw = photo.read_bytes()
        keep(
            raw,
            {
                "source": str(photo.relative_to(DATA)),
                "label": "road_damage",
                "sha256": hashlib.sha256(raw).hexdigest(),
                "scene": "India-RDD",
                "split": "train",
            },
            True,
        )
    counts["rdd_added"] = len(records) - counts["legacy_restored"]
    counts["total"] = len(records)
    with MANIFEST.open("w") as f:
        writer = csv.DictWriter(f, fieldnames=list(old[0]))
        writer.writeheader()
        writer.writerows(records)
    result = {
        "audit": dict(counts),
        "folds": {
            k: dict(Counter(r["label"] for r in records if r["split"] == k))
            for k in ["train", "validation", "test"]
        },
    }
    print(result)
    Path("ml/india_audit.json").write_text(json.dumps(result, indent=2) + "\n")


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser()
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--available", action="store_true")
    mode.add_argument(
        "--shared-scenes",
        action="store_true",
        help="Require all 1,238 historical scenes and exclude RDD positives",
    )
    args = parser.parse_args()
    build(args.available, args.shared_scenes)
