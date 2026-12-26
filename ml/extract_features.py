"""Build private, deduplicated features without unpacking untrusted drive paths."""

import io
import sys
import zipfile
from collections import Counter
from pathlib import Path

import numpy as np
from app.ml.civic import backbone
from app.ml.photo_classifier import compute_dhash, preprocess_image_for_model
from PIL import Image, UnidentifiedImageError


def records(root):
    for path in sorted((root / "irdid/images").glob("*/*")):
        yield path.parent.name, path.read_bytes()
    for source in ["man", "qr"]:
        with zipfile.ZipFile(root / f"{source}.zip") as archive:
            for path in sorted(archive.namelist()):
                if Path(path).suffix.lower() not in (
                    ".jpg",
                    ".jpeg",
                    ".webp",
                    ".png",
                    ".bmp",
                ):
                    continue
                parts = path.lower().split("/")
                key = parts[-2] if source == "man" else "/".join(parts[1:3])
                yield key, archive.read(path)


LABEL = {
    "potholes": "road_damage",
    "cracks": "road_damage",
    "broken_edges": "road_damage",
    "construction_zones": "other",
    "waterlogged_roads": "waterlogging",
    "open_manholes": "open_drain",
    "broken_manhole": "open_drain",
    "uncovered_manhole": "open_drain",
    "good_manhole": "other",
    "speed_breaker": "other",
    "garbage/yes": "garbage",
    "garbage/no": "other",
    "pothole/yes": "road_damage",
    "pothole/no": "other",
}


def extract(root):
    net = backbone(root / "mobile.onnx")
    seen, xs, ys = [], [], []
    counts = Counter()
    for key, raw in records(root):
        if key not in LABEL:
            counts["excluded:" + key] += 1
            continue
        try:
            with Image.open(io.BytesIO(raw)) as img:
                img.draft("RGB", (320, 320))
                hashes = [
                    int(compute_dhash(x), 16)
                    for x in (img, img.transpose(Image.Transpose.FLIP_LEFT_RIGHT))
                ]
                if any((h ^ old).bit_count() <= 6 for h in hashes for old in seen):
                    counts["near_duplicate"] += 1
                    continue
                tensor = preprocess_image_for_model(img)
        except (OSError, UnidentifiedImageError, Image.DecompressionBombError):
            counts["bad_image"] += 1
            continue
        seen.append(hashes[0])
        xs.append(net.run(None, {"data": tensor})[0].ravel())
        ys.append(LABEL[key])
        counts[key] += 1
        if len(xs) % 500 == 0:
            print(counts, flush=True)
    print(counts, flush=True)
    np.savez(
        root / "features.npz",
        x=np.array(xs),
        y=np.array(ys),
        groups=np.array(seen, dtype=np.uint64),
    )


if __name__ == "__main__":
    extract(Path(sys.argv[1]))
