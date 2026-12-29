"""Store a consistent set of advisory signals for inline and background runs."""

import json
from io import BytesIO

from app.ml.photo_classifier import run_photo_classification
from app.models import MLPrediction


def review_photo(db, complaint, evidence, data):
    # Seeded report cards are drawings, never resident photographs.
    if evidence.object_key.startswith("evidence/") and evidence.object_key.endswith(
        "/photo_main.jpg"
    ):
        return {"models_available": False, "predictions": {}}
    result = run_photo_classification(BytesIO(data), target_category=complaint.category)
    if result["dhash"]:
        evidence.dhash = result["dhash"]
    for name, prediction in result["predictions"].items():
        db.add(
            MLPrediction(
                kind="field_check" if evidence.phase in {"before", "after"} else "photo_check",
                report_id=complaint.id,
                photo_id=evidence.id,
                model_name=name,
                model_version=prediction["model_version"],
                output_json=json.dumps(prediction),
            )
        )
    return result
