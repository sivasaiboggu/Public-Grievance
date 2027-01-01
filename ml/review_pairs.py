"""Prepare a private, independently reviewed manifest. No model decides repair status."""

import argparse
import csv
import hashlib
import re
from collections import Counter
from pathlib import Path

from PIL import Image, ImageOps

FIELDS = "before after resolved site_id split independent_review same_site".split()


def photo(root, name):
    if not name or Path(name).is_absolute():
        raise ValueError("Expected a relative photo path")
    path = (root / name).resolve(strict=True)
    if not path.is_relative_to(root.resolve()):
        raise ValueError("Photo outside dataset")
    with Image.open(path) as raw:
        if raw.getexif().get_ifd(34853):
            raise ValueError("Strip GPS metadata before review")
        image = ImageOps.exif_transpose(raw).convert("RGB")
        digest = hashlib.sha256(image.resize((64, 64)).tobytes()).digest()
        gray = list(image.convert("L").resize((9, 8)).tobytes())
        bits = 0
        for i, pixel in enumerate(gray):
            if i % 9 != 8:
                bits = (bits << 1) | int(pixel > gray[i + 1])
        return digest, bits


def prepare(root):
    rows, sites, seen = [], {}, set()
    fingerprints = {}
    excluded = Counter()
    with (root / "reviews.csv").open(encoding="utf-8-sig", newline="") as stream:
        for line, item in enumerate(csv.DictReader(stream), 2):
            if any(
                item[k] != "yes"
                for k in ("licensed", "consent", "redacted", "same_site")
            ):
                excluded["permission_or_site"] += 1
                continue
            reviewers = {
                item[k].strip().casefold()
                for k in ("reviewer_a", "reviewer_b", "submitter")
            }
            if "" in reviewers or len(reviewers) != 3:
                excluded["independence"] += 1
                continue
            outcome = item["outcome_a"]
            if outcome not in ("0", "1") or outcome != item["outcome_b"]:
                excluded["uncertain_or_disputed"] += 1
                continue
            site, split = item["site_id"].strip().casefold(), item["split"]
            if not re.fullmatch(r"[a-z0-9_-]{1,64}", site) or split not in (
                "train",
                "validation",
                "test",
            ):
                raise ValueError(f"Invalid site or split on row {line}")
            if sites.setdefault(site, split) != split:
                raise ValueError(f"Site crosses folds on row {line}")
            for key in ("before", "after"):
                digest, bits = photo(root, item[key])
                if digest in seen:
                    raise ValueError(f"Repeated image on row {line}")
                seen.add(digest)
                # Four disjoint bands guarantee a shared band for <=3 changed bits.
                for band in range(4):
                    bucket = fingerprints.setdefault(
                        (band, (bits >> (16 * band)) & 65535), []
                    )
                    for prior, prior_site in bucket:
                        if prior_site != site and (bits ^ prior).bit_count() <= 3:
                            raise ValueError(
                                f"Review possible cross-site image reuse on row {line}"
                            )
                    bucket.append((bits, site))
            rows.append(
                [item["before"], item["after"], outcome, site, split, "yes", "yes"]
            )
    print("Excluded", dict(excluded), "Eligible", len(rows))
    if len({(r[4], r[2]) for r in rows}) != 6:
        raise ValueError("Both verified outcomes required in each fold")
    with (root / "pairs.csv").open("x", newline="", encoding="utf-8") as stream:
        writer = csv.writer(stream)
        writer.writerow(FIELDS)
        writer.writerows(rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("root", type=Path)
    prepare(parser.parse_args().root)
