"""Data integrity fixtures only. Test files are never used to train a model."""

import csv

import pytest
from PIL import Image
from resolution_pairs import load_pairs


def write(root, corruption):
    fields = [
        "before",
        "after",
        "resolved",
        "site_id",
        "split",
        "independent_review",
        "same_site",
    ]
    with (root / "pairs.csv").open("w") as f:
        writer = csv.writer(f)
        writer.writerow(fields)
        for i, fold in enumerate(
            ["train", "train", "validation", "validation", "test", "test"]
        ):
            names = [f"{i}-{n}.png" for n in range(2)]
            for n, path in enumerate(names):
                Image.new("RGB", (8, 8), (i * 20, n * 100, 25)).save(root / path)
            row = [*names, i % 2, str(i), fold, "yes", "yes"]
            if i == 5 and corruption:
                key, value = corruption
                row[fields.index(key)] = value
            writer.writerow(row)


@pytest.mark.parametrize(
    "change",
    [
        ("site_id", "0"),
        ("resolved", "pending"),
        ("same_site", "no"),
        ("independent_review", "no"),
        ("after", "0-0.png"),
        ("before", "../private.png"),
        ("resolved", "0"),
    ],
)
def test_rejects_invalid_pair(tmp_path, change):
    write(tmp_path, change)
    with pytest.raises(ValueError):
        load_pairs(tmp_path)


def test_grouped_folds(tmp_path):
    write(tmp_path, None)
    assert [len(rows) for rows in load_pairs(tmp_path).values()] == [2, 2, 2]
