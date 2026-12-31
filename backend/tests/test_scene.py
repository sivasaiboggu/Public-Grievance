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
        return np.array([0.1, 0.7, 0.6, 0.05])

    monkeypatch.setattr(scene, "scores", scores)
    result = api.run_photo_classification(photo)
    assert calls == ([(1, 3, 224, 224)] if allowed else [])
    assert result["flagged_categories"] == (["garbage", "waterlogging"] if allowed else [])
    if allowed:
        assert result["predictions"]["garbage_dumping"]["decision"] == "research"


def test_scene_rejects_corruption(tmp_path):
    pytest.importorskip("onnxruntime")
    (tmp_path / "vision_model_quantized.onnx").write_bytes(b"corrupt")
    with pytest.raises(ValueError, match="checksum"):
        scene.load(tmp_path)
