import io

import numpy as np
from PIL import Image

from app.config import get_settings
from app.ml import hazards
from app.models import Role


def photo(flat=False):
    im = Image.new("RGB", (224, 224))
    if not flat:
        im.paste("white", (0, 0, 112, 224))
    buf = io.BytesIO()
    im.save(buf, "PNG")
    return buf.getvalue()


def test_preview_guards(client, account, monkeypatch):
    url = "/api/v1/topics/photo"
    auth = account()
    staff = account(Role.GRO)
    settings = get_settings()
    monkeypatch.setattr(settings, "scene_preview_enabled", False)
    files = {"file": ("preview.png", photo(), "image/png")}
    assert client.post(url, files=files).status_code == 401
    assert client.post(url, files=files, headers=auth).json()["state"] == "disabled"
    monkeypatch.setattr(settings, "scene_preview_enabled", True)
    assert client.post(url, files=files, headers=staff).status_code == 403

    def send(raw):
        return client.post(url, headers=auth, files={"file": ("preview.png", raw)})

    assert send(b"invalid").status_code == 422
    assert send(bytes(262145)).status_code == 413
    assert send(photo(True)).json()["state"] == "low_contrast"

    def unavailable():
        raise FileNotFoundError

    monkeypatch.setattr(hazards, "load_model", unavailable)
    assert send(photo()).status_code == 503
    monkeypatch.setattr(hazards, "classify", lambda x, active: {"state": "uncertain"})
    assert send(photo()).json()["state"] == "uncertain"


def test_preview_abstains_on_conflict_or_disabled_category(monkeypatch):
    class Session:
        def run(self, outputs, inputs):
            return [np.array([[inputs["x"][0, 0, 0, 0]]])]

    params = np.zeros((4, 2))
    params[2, 1] = 5
    thresholds = np.full(4, 0.5)
    monkeypatch.setattr(hazards, "load_model", lambda: (Session(), params, thresholds))
    x = hazards.pixels(photo())
    assert hazards.classify(x, hazards.CODES)["code"] == "waterlogging"
    assert hazards.classify(x, {"road_damage"})["state"] == "uncertain"
    params[3, 1] = 4.9
    assert hazards.classify(x, hazards.CODES)["state"] == "uncertain"
    params[3] = [5, 0]
    assert hazards.classify(x, hazards.CODES)["state"] == "uncertain"
