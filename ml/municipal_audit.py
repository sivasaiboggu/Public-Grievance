"""Audit source files and create a private, unlabelled pair-review sheet."""

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.neighbors import BallTree


def audit(root: Path):
    bbmp = pd.read_csv(
        root / "bbmp.gz",
        usecols=["Grievance Date", "Grievance Status", "Category"],
        compression="gzip",
    )
    date = pd.to_datetime(bbmp["Grievance Date"], errors="coerce")
    valid = date.dt.year.between(2020, 2026)
    summary = bbmp[valid].groupby(["Category", "Grievance Status"]).size()
    summary.rename("count").to_csv(root / "bbmp_counts.csv")
    nyc = pd.read_csv(root / "nyc.csv", usecols=["status", "resolution_description"])
    source = next((root / "city/data").glob("*.csv"))
    city = pd.read_csv(
        source, usecols=["created_at", "latitude", "longitude", "sub_category_title"]
    )
    dates = pd.to_datetime(city.created_at, format="mixed", errors="coerce")
    coords = np.radians(city[["latitude", "longitude"]].to_numpy())
    assert np.isfinite(coords).all()
    pairs = []
    tree = BallTree(coords, metric="haversine")
    neighbors, distances = tree.query_radius(
        coords, r=100 / 6371000, return_distance=True
    )
    for i, group in enumerate(neighbors):
        for j, dist in zip(group, distances[i]):
            if (
                j <= i
                or city.sub_category_title.iat[i] != city.sub_category_title.iat[j]
            ):
                continue
            days = abs((dates.iat[i] - dates.iat[j]).days)
            if days <= 90:
                pairs.append((i, j, round(dist * 6371000), days, "", ""))
    frame = pd.DataFrame(
        pairs, columns=["row_a", "row_b", "meters", "days", "decision", "reason"]
    )
    frame.to_csv(root / "review_pairs.csv", index=False)
    return {
        "bbmp_rows": len(bbmp),
        "excluded_dates": int((~valid).sum()),
        "nyc_rows": len(nyc),
        "nyc_with_response": int(nyc.resolution_description.notna().sum()),
        "city_rows": len(city),
        "candidate_pairs": len(frame),
        "reviewed_by_script": 0,
        "sha256": {
            path.name: hashlib.sha256(path.read_bytes()).hexdigest()
            for path in [source, root / "bbmp.gz", root / "nyc.csv"]
        },
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("directory", type=Path)
    print(json.dumps(audit(parser.parse_args().directory), indent=2))
