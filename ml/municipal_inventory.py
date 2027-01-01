"""Stream public records into a non-identifying audit. No row-level joins or outcome labels."""

import csv
import hashlib
import io
import json
import math
import re
import zipfile
from collections import Counter
from datetime import date
from pathlib import Path

import requests

SOURCES = {
    "bills": (
        "https://raw.githubusercontent.com/Vonter/blr-municipal-accounts/14b88093d18b9ba10c60a7a72b0b1411d24e2c5d/data/bills.csv.zip",
        "239d3b67396b10500b38ff43ed6665326f452f5c73432c303201797f3b35cdf6",
    ),
    "tenders": (
        "https://raw.githubusercontent.com/Vonter/blr-tenders-bids/d405c52e842cfdd1b1b225eaca1112bf76d03a0c/data/tenders.csv.zip",
        "1ae026b5e09fe467cd7df19a26db09b731d235e9f50697ee53ecd9f4249cd4a3",
    ),
    "edk": (
        "https://huggingface.co/datasets/EDK-Earth/global-potholes-dataset/resolve/a196a6b77c9fa19ba4b045850bb427985ec89fbc/Global_Potholes_Dataset.csv",
        "8415272d308f220b98c73b0079b93f6326f1a82ac9a54239a83a9c4eb2918498",
    ),
}
TOPICS = {
    "road": r"\b(potholes?|roads?|asphalt|pavement)\b",
    "waste": r"\b(garbage|solid waste|litter|swm)\b",
    "drainage": r"\b(drains?|drainage|desilting|sewerage)\b",
    "manhole": r"\bmanholes?\b",
    "lighting": r"\bstreet\s*lights?\b",
    "water": r"\bwater supply\b",
}


def get(name):
    url, sha = SOURCES[name]
    file = Path("datasets") / (name + (".csv" if name == "edk" else ".zip"))
    file.parent.mkdir(exist_ok=True)
    if not file.exists():
        response = requests.get(url, timeout=180)
        response.raise_for_status()
        if hashlib.sha256(response.content).hexdigest() != sha:
            raise ValueError(name)
        file.write_bytes(response.content)
    with file.open("rb") as source:
        if hashlib.file_digest(source, "sha256").hexdigest() != sha:
            raise ValueError(name)
    return file


def audit(rows, name):
    seen = set()
    counts = Counter()
    topics = Counter()
    for row in rows:
        counts["rows"] += 1
        if name == "edk":
            if row["region"] != "India":
                continue
            counts["india"] += 1
            try:
                lat, lon = float(row["latitude"]), float(row["longitude"])
                if not (
                    math.isfinite(lat)
                    and math.isfinite(lon)
                    and -90 <= lat <= 90
                    and -180 <= lon <= 180
                ):
                    raise ValueError
            except ValueError:
                counts["invalid_point"] += 1
                continue
            key = (lat, lon)
            text = ""
        else:
            bill = name == "bills"
            key = (
                (row["work_bill_id"],)
                if bill
                else (row["source"], row["tender_number"])
            )
            if not all(k.strip() for k in key):
                counts["missing_key"] += 1
                continue
            try:
                dt = date.fromisoformat(row["date" if bill else "published_at"][:10])
                if dt.year > 2026 or dt.year < 1990:
                    raise ValueError
            except ValueError:
                counts["invalid_date"] += 1
                continue
            text = " ".join(
                row[k]
                for k in (
                    ("work_description", "work_order_title")
                    if bill
                    else ("title", "description")
                )
            ).casefold()
        if key in seen:
            counts["repeat_key"] += 1
            continue
        seen.add(key)
        counts["retained"] += 1
        if text:
            matches = [k for k, pattern in TOPICS.items() if re.search(pattern, text)]
            counts["any_topic"] += bool(matches)
            topics.update(matches)
    return {"audit": dict(counts), "topic_mentions": dict(topics)}


def main():
    csv.field_size_limit(32 * 1024**2)
    results = {}
    for name in SOURCES:
        file = get(name)
        if name == "edk":
            with file.open() as stream:
                results[name] = audit(csv.DictReader(stream), name)
        else:
            with (
                zipfile.ZipFile(file) as z,
                io.TextIOWrapper(z.open(name + ".csv"), encoding="utf-8-sig") as stream,
            ):
                results[name] = audit(csv.DictReader(stream), name)
        print(name, results[name], flush=True)
    Path("ml/municipal_inventory.json").write_text(json.dumps(results, indent=2) + "\n")


if __name__ == "__main__":
    main()
