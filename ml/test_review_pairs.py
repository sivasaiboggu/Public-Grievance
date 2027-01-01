"""File-integrity fixtures only. These images are never used for ML."""

import csv
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from PIL import Image

from review_pairs import prepare, photo


class ReviewTests(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.rows = [
            dict(
                before=str(i * 2),
                after=str(i * 2 + 1),
                site_id=f"s{i}",
                split=split,
                reviewer_a="a",
                reviewer_b="b",
                submitter="c",
                licensed="yes",
                consent="yes",
                redacted="yes",
                same_site="yes",
                outcome_a=str(i % 2),
                outcome_b=str(i % 2),
            )
            for i, split in enumerate(["train", "validation", "test"] * 2)
        ]

    def execute(self):
        with (self.root / "reviews.csv").open("w", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=self.rows[0].keys())
            writer.writeheader()
            writer.writerows(self.rows)
        with patch(
            "review_pairs.photo",
            side_effect=lambda root, name: (name, int(name) * 0x11111111),
        ):
            prepare(self.root)

    def test_export_is_exclusive(self):
        self.execute()
        with self.assertRaises(FileExistsError):
            self.execute()

    def test_invalid_review(self):
        for field, value in [
            ("reviewer_b", "A"),
            ("consent", "no"),
            ("outcome_b", "1"),
            ("outcome_a", "unknown"),
            ("site_id", "s1"),
            ("before", "1"),
            ("same_site", "no"),
            ("redacted", "no"),
            ("licensed", "no"),
        ]:
            with self.subTest(field=field), patch.dict(self.rows[0], {field: value}):
                with self.assertRaises(ValueError):
                    self.execute()
                self.assertFalse((self.root / "pairs.csv").exists())

    def test_pixels_and_paths(self):
        Image.new("RGB", (24, 24)).save(self.root / "sample.png")
        self.assertEqual(photo(self.root, "sample.png")[1], 0)
        with self.assertRaises(ValueError):
            photo(self.root, str(self.root / "sample.png"))
