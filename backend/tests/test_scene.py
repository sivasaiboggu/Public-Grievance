from types import SimpleNamespace

import numpy as np
import pytest
from PIL import Image

from app.ml import photo_classifier as api
from app.ml import scene


@pytest.mark.parametrize(
    "env,hints,allowed",
    [("production", False, False), ("development", True, False), ("development", False, True)],
)
def test_scene_isolated(tmp_path, monkeypatch, env, hints, allowed):
    settings = SimpleNamespace(
        environment=env,
        citizen_photo_hint_enabled=hints,
        research_scene_enabled=True,
        ml_enabled=True,
        photo_check_enabled=True,
        ml_assets_dir=tmp_path,
    )
    monkeypatch.setattr(api, "get_settings", lambda: settings)
    monkeypatch.setattr(api, "get_onnx_session", lambda name: None)
    photo = tmp_path / "photo.jpg"
    Image.new("RGB", (80, 40)).save(photo)
    assert not api.run_photo_classification(photo)["models_available"]
    calls = []

    def scores(path, x):
        calls.append(x.shape)
        return np.array([0.1, 0.7, 0.6, 0.05]), None

    monkeypatch.setattr(scene, "scores", scores)
    result = api.run_photo_classification(photo)
    assert calls == ([(1, 3, 224, 224)] if allowed else [])
    assert result["flagged_categories"] == (["garbage", "waterlogging"] if allowed else [])
    if allowed:
        assert result["predictions"]["garbage_dumping"]["decision"] == "research"


def test_scene_rejects_corruption(tmp_path):
    (tmp_path / "vision_model_quantized.onnx").write_bytes(b"corrupt")
    with pytest.raises(ValueError, match="checksum"):
        scene.load(tmp_path)


def test_review_requires_abstention_and_clear_margin():
    low = np.array([0.05, 0.13, 0.12, 0.21])
    sim = np.array([0.21, 0.18, 0.20, 0.25, 0.19])
    limits = np.full(4, 0.02)
    assert scene.review_index(low, sim, limits) == 3
    for index, value in [(0, 0.24), (4, 0.30), (2, np.nan)]:
        changed = sim.copy()
        changed[index] = value
        assert scene.review_index(low, changed, limits) is None
    assert scene.review_index(np.ones(4), sim, limits) is None


def test_review_is_not_a_classification(tmp_path, monkeypatch):
    settings = SimpleNamespace(
        environment="development",
        citizen_photo_hint_enabled=False,
        research_scene_enabled=True,
        ml_enabled=True,
        photo_check_enabled=True,
        ml_assets_dir=tmp_path,
    )
    monkeypatch.setattr(api, "get_settings", lambda: settings)
    monkeypatch.setattr(scene, "scores", lambda *args: (np.full(4, 0.1), 3))
    photo = tmp_path / "photo.jpg"
    Image.new("RGB", (80, 40)).save(photo)
    result = api.run_photo_classification(photo, "open_drain")
    assert result["review_category"] == "open_drain"
    assert not result["flagged_categories"] and result["primary_suggestion"] is None
    assert result["predictions"]["manhole_defect"]["decision"] == "review_only"
