"""Deduplicate unlabelled street photos against prior manifests without assigning labels."""

import csv
import hashlib
import json
from collections import Counter
from pathlib import Path

from PIL import Image, ImageOps
from prepare import dhash
from street_pool import fetch, pool


def main():
    counts = Counter()
    seen = set()
    hashes = []
    with open("datasets/india.csv") as f:
        for r in csv.DictReader(f):
            seen.add(r["sha256"])
            with Image.open(
                Path("datasets/india-clean") / (r["sha256"] + ".png")
            ) as im:
                hashes.append(dhash(im))
    with open("datasets/street_inventory.csv", "w") as out:
        writer = csv.writer(out)
        writer.writerow(["path", "sha256", "status"])
        for row in pool():
            path = fetch(row)
            digest = hashlib.sha256(path.read_bytes()).hexdigest()
            with Image.open(path) as im:
                im.draft("RGB", (448, 448))
                a, b = dhash(im), dhash(ImageOps.mirror(im))
            if digest in seen:
                status = "exact"
            elif any(
                (a ^ x).bit_count() <= 6 or (b ^ x).bit_count() <= 6 for x in hashes
            ):
                status = "similar"
            else:
                status = "unlabelled"
                hashes.append(a)
            seen.add(digest)
            writer.writerow([str(path), digest, status])
            counts[status] += 1
    print(counts)
    Path("ml/street_counts.json").write_text(json.dumps(counts, indent=2) + "\n")


if __name__ == "__main__":
    main()
