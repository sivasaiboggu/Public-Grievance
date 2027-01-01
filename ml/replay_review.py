"""Measure incremental officer review suggestions separately from model decisions."""

import csv
import json
from pathlib import Path

from app.config import get_settings
from app.ml.photo_classifier import run_photo_classification
from install_scene import install


def run():
    install()
    settings = get_settings()
    settings.research_scene_enabled = True

    def check(path):
        result = run_photo_classification(path)
        if not result["models_available"]:
            raise ValueError("Missing model")
        return result["flagged_categories"], result.get("review_category")

    with open("datasets/india.csv") as f:
        rows = [r for r in csv.DictReader(f) if r["split"] == "test"]
    extra = []
    for r in rows:
        flags, cue = check(Path("datasets/india-clean") / (r["sha256"] + ".png"))
        if cue:
            assert not flags
            extra.append({"label": r["label"], "review": cue})
    probes = {
        p.name: check(p)
        for p in sorted(Path("apps/web/public/images/auth/source").glob("slide-*.jpg"))
    }
    report = {"test": len(rows), "review_only": extra, "diagnostic": probes}
    Path("ml/review_results.json").write_text(json.dumps(report, indent=2) + "\n")
    print(report)


if __name__ == "__main__":
    run()
