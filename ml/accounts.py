"""Nonidentifying coverage audit. Never export raw financial rows."""

import csv
import hashlib
import io
import json
import zipfile
from collections import Counter
from datetime import date
from pathlib import Path

import requests

BASE = "https://raw.githubusercontent.com/Vonter/blr-municipal-accounts/14b88093d18b9ba10c60a7a72b0b1411d24e2c5d/data/"
FILES = {
    "receipts": (
        "receipt_id",
        "a2257aa6989135c26289ed14d11ebaf0fc09018a027542544dc4025545d00ef3",
    ),
    "payments": (
        "work_bill_id",
        "fbfb844c9a6e569b29594ad60be00c446c14a69939bf810279183398f315a6c2",
    ),
    "dc-bills": (
        "dc_bill_id",
        "398571e93ef946d5f57a5a35a14d48d9c7eb8bdce44046c6bfa2f40383f8eefb",
    ),
}


def audit(name):
    key, expected = FILES[name]
    local = Path("datasets") / (name + ".zip")
    if local.exists():
        raw = local.read_bytes()
    else:
        response = requests.get(BASE + name + ".csv.zip", timeout=240)
        response.raise_for_status()
        raw = response.content
    if hashlib.sha256(raw).hexdigest() != expected:
        raise ValueError("Archive checksum mismatch")
    ids = set()
    counts = Counter()
    with (
        zipfile.ZipFile(io.BytesIO(raw)) as z,
        io.TextIOWrapper(z.open(name + ".csv"), encoding="utf-8-sig") as stream,
    ):
        for r in csv.DictReader(stream):
            counts["rows"] += 1
            try:
                year = date.fromisoformat(r["date"][:10]).year
            except ValueError:
                year = 0
            if not 1990 <= year <= 2026:
                counts["excluded_dates"] += 1
            elif not r[key].strip():
                counts["missing_key"] += 1
            else:
                ids.add(r[key].strip())
                counts["usable_rows"] += 1
    return {**counts, "distinct_keys": len(ids), "key": key}


if __name__ == "__main__":
    csv.field_size_limit(32 * 1024**2)
    data = {k: audit(k) for k in FILES}
    print(data)
    Path("ml/accounts.json").write_text(json.dumps(data, indent=2) + "\n")
