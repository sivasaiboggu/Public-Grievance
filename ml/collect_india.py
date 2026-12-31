"""Collect the India subset of the four-class RDD export. No image redistribution."""

import argparse
import hashlib
import json
import re
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from threading import local

import requests
from PIL import Image

REV = "992911b855dc45b5be66a6efcd11b9a04f660ed0"
REPO = "dronefreak/RDD2022"
ROOT = Path("datasets/rdd")
THREAD = local()


def get(url):
    if not hasattr(THREAD, "http"):
        THREAD.http = requests.Session()
    for attempt in range(4):
        try:
            r = THREAD.http.get(url, timeout=45)
            if r.status_code == 429:
                time.sleep(max(60, int(r.headers.get("retry-after", "60"))))
                continue
            r.raise_for_status()
            return r
        except requests.RequestException:
            if attempt == 3:
                raise
            time.sleep(2**attempt)
    raise RuntimeError("Download throttled. Retry later.")


def index():
    cache = ROOT / "index.json"
    if cache.exists():
        rows = json.loads(cache.read_text())
    else:
        rows = []
        for shard in (
            "train/shard_001",
            "train/shard_002",
            "train/shard_003",
            "valid/shard_000",
            "test/shard_000",
        ):
            url = f"https://huggingface.co/api/datasets/{REPO}/tree/{REV}/data/labels/{shard}"
            while url:
                r = get(url)
                rows.extend(x for x in r.json() if "India_" in x["path"])
                url = r.links.get("next", {}).get("url")
        cache.write_text(json.dumps(rows))
    if len({x["path"] for x in rows}) != 7706 or any(
        not re.fullmatch(
            r"data/labels/(train|valid|test)/shard_\d+/India_\d+\.txt", x["path"]
        )
        for x in rows
    ):
        raise ValueError("Invalid or incomplete RDD inventory")
    return [r for r in rows if r["size"] > 0]


def collect(row, labels_only=False):
    path = ROOT / row["path"]
    photo = ROOT / row["path"].replace("/labels/", "/images/").replace(".txt", ".jpg")
    for f in [path] if labels_only else [path, photo]:
        if not f.exists():
            data = get(
                f"https://huggingface.co/datasets/{REPO}/resolve/{REV}/"
                + f.relative_to(ROOT).as_posix()
            ).content
            f.parent.mkdir(parents=True, exist_ok=True)
            temp = f.with_suffix(".partial")
            temp.write_bytes(data)
            if f == photo:
                with Image.open(temp) as im:
                    im.verify()
            temp.replace(f)
    raw = path.read_bytes()
    if (
        len(raw) != row["size"]
        or hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()
        != row["oid"]
    ):
        raise ValueError("Annotation does not match pinned revision")
    for line in raw.decode().splitlines():
        c, *box = line.split()
        if (
            c not in ("0", "1", "2", "3")
            or len(box) != 4
            or not all(0 <= float(v) <= 1 for v in box)
        ):
            raise ValueError("Invalid YOLO label")
    return photo


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--labels-only", action="store_true")
    parser.add_argument("--workers", type=int, default=5, choices=range(1, 13))
    args = parser.parse_args()
    ROOT.mkdir(parents=True, exist_ok=True)
    rows = index()
    with ThreadPoolExecutor(args.workers) as pool:
        for i, _ in enumerate(
            pool.map(lambda row: collect(row, args.labels_only), rows)
        ):
            if i % 100 == 0:
                print(i, len(rows), flush=True)
    print("Verified", len(rows), "positive annotations")


if __name__ == "__main__":
    main()
