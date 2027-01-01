import json

import numpy as np
import pytest

from app.ml.indic_export import CATEGORIES, ResearchEncoder, classify_logits


def test_independent_heads_and_disabled_label():
    scores = np.array([[1, 1, -1, -1, -1, -1, -1, 99], [-1] * 8])
    assert classify_logits(scores, [0.5] * 7 + [1.1]) == [["road_damage", "garbage"], []]


@pytest.mark.parametrize(
    "data,thresholds",
    [
        (np.zeros((1, 4)), [0.5] * 8),
        (np.zeros((1, 8)), [0] * 8),
        (np.full((1, 8), np.nan), [0.5] * 8),
    ],
)
def test_rejects_invalid_arrays(data, thresholds):
    with pytest.raises(ValueError):
        classify_logits(data, thresholds)


def test_refuses_unverified_weights_before_runtime_load(tmp_path):
    (tmp_path / "metrics.json").write_text(
        json.dumps(
            {
                "name": "ai4bharat/IndicBERTv2-MLM-only",
                "classes": CATEGORIES,
                "output": "logits",
                "thresholds": [0.5] * 8,
                "sha256": "bad",
            }
        )
    )
    (tmp_path / "logits.onnx").write_bytes(b"invalid")
    with pytest.raises(ValueError, match="checksum"):
        ResearchEncoder(tmp_path)
