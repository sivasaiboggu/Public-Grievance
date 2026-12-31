from datetime import UTC, datetime, timedelta
from types import SimpleNamespace

import numpy as np
import pytest
from PIL import Image

from app.ml import photo_classifier as vision
from app.ml.topics import suggest
from app.models import Role
from app.suggestions import compare_photos
from tests.test_workflow import payload, submit


def test_topics():
    assert suggest("pothole and garbage") == ["garbage", "road_damage"]
    assert suggest("A broken manhole cover and overflowing garbage bin") == [
        "garbage",
        "open_drain",
    ]
    assert suggest("xyzzy") == []


def test_review_requires_two_different_phases():
    now = datetime.now(UTC)
    after = SimpleNamespace(phase="after", uploaded_at=now, dhash="0100")
    before = SimpleNamespace(phase="before", uploaded_at=now - timedelta(days=1), dhash="0100")
    assert compare_photos([before]) is None
    assert "manually" in compare_photos([after])
    assert "similar" in compare_photos([after, before])
    after.dhash = "ffff"
    assert "confirm" in compare_photos([before, after])


def test_topic_and_review_permissions(client, account):
    citizen = account()
    officer = account(Role.GRO)
    elsewhere = account(Role.GRO, "elsewhere")
    assert client.post("/api/v1/topics", json={"text": "garbage"}).status_code == 401
    assert (
        "garbage"
        in client.post("/api/v1/topics", headers=citizen, json={"text": "garbage"}).json()[
            "categories"
        ]
    )
    a = submit(client, citizen, {**payload(), "category": "open_drain"})["tracking_id"]
    b = submit(client, citizen)["tracking_id"]
    url = f"/api/v1/reports/{a}"
    assert client.get(url + "/suggestions", headers=elsewhere).status_code == 404
    link = url + "/duplicates/" + b
    decision = {"decision": "different_problem", "reason": "Two separate hazards"}
    assert client.post(link, headers=elsewhere, json=decision).status_code == 404
    assert client.post(link, headers=officer, json={"decision": "same_problem"}).status_code == 422
    assert client.post(link, headers=officer, json=decision).status_code == 200
    assert client.delete(link, headers=officer).status_code == 200


def test_invalid_inference_is_unavailable(tmp_path, monkeypatch):
    path = tmp_path / "photo.png"
    Image.new("RGB", (64, 64)).save(path)
    session = SimpleNamespace(run=lambda *_: [np.array([[0.9, 0.1, 0.1, float("nan")]])])
    monkeypatch.setattr(vision, "get_onnx_session", lambda _: session)
    assert not vision.run_photo_classification(path)["models_available"]


def test_inline_evidence_and_mixed_predictions(client, account, db_factory, monkeypatch):
    from app.config import get_settings
    from app.models import MLPrediction
    from tests.test_workflow import jpeg

    monkeypatch.setattr(get_settings(), "analysis_state", "inline")
    citizen = account()
    officer = account(Role.GRO)
    report = submit(client, citizen)
    result = client.post(
        f"/api/v1/complaints/{report['tracking_id']}/evidence",
        headers=citizen,
        files={"file": ("evidence.jpg", jpeg(), "image/jpeg")},
    )
    assert result.status_code == 201
    with db_factory() as db:
        db.add(
            MLPrediction(
                kind="duplicate_match",
                report_id=report["id"],
                model_name="test",
                model_version="test",
                output_json="[]",
            )
        )
        db.commit()
    response = client.get(f"/api/v1/reports/{report['id']}/suggestions", headers=officer)
    assert response.status_code == 200
    assert (
        client.post(f"/api/v1/reports/{report['id']}/recheck", headers=officer).status_code == 200
    )
    predictions = response.json()["predictions"]
    assert any(p["kind"] == "photo_authenticity" for p in predictions)
    assert all(p["kind"] != "duplicate_match" for p in predictions)


def test_cluster_panel_and_separation(client, account):
    first = account()
    second = account()
    officer = account(Role.GRO)
    a = submit(client, first)
    url = f"/api/v1/complaints/{a['tracking_id']}/cluster"
    assert client.get(url, headers=officer).json()["state"] == "single"
    b = submit(client, second)
    assert client.get(url, headers=second).status_code == 404
    assert client.get(url, headers=first).json()["members"] == []
    cluster = client.get(url, headers=officer).json()
    assert cluster["is_clustered"]
    assert [m["tracking_id"] for m in cluster["members"]] == [b["tracking_id"]]
    assert cluster["members"][0]["location"] == b["location_text"]
    response = client.post(
        url + "/decision", headers=officer, json={"decision": "different_problem"}
    )
    assert response.status_code == 200
    assert not client.get(url, headers=officer).json()["is_clustered"]


def test_local_language_topics():
    assert suggest("सड़क में गड्ढे और कचरा") == ["garbage", "road_damage"]
    assert suggest("വെള്ളക്കെട്ട്") == ["waterlogging"]
    assert suggest("చెత్త") == ["garbage"]


def test_resolution_cues_require_comparable_model_versions():
    now = datetime.now(UTC)
    before = SimpleNamespace(id="a", phase="before", uploaded_at=now, dhash="0000")
    after = SimpleNamespace(id="b", phase="after", uploaded_at=now, dhash="ffff")
    pair = [before, after]
    records = [
        SimpleNamespace(
            photo_id=ev.id,
            kind="field_check",
            model_name="garbage_dumping",
            model_version="2",
            output_json='{"decision":"certain"}',
        )
        for ev in pair
    ]
    assert "still flags" in compare_photos(pair, records, "garbage")
    records[1].output_json = '{"decision":"none"}'
    assert "only before" in compare_photos(pair, records, "garbage")
    records[1].model_version = "1"
    assert "only before" not in compare_photos(pair, records, "garbage")
    assert "only before" not in compare_photos(pair, records, "road_damage")


def test_pune_export_requires_supported_threshold_version(tmp_path, monkeypatch):
    path = tmp_path / "input.jpg"
    Image.new("RGB", (128, 128)).save(path)
    session = SimpleNamespace(run=lambda *_: [np.array([[0.91, 0.09, 0.11, 0.03]])])
    config = {
        name: {"threshold": 0.5, "version": "gg-pune-2"}
        for name in vision.CATEGORY_TO_MODEL.values()
    }
    monkeypatch.setattr(vision, "get_onnx_session", lambda _: session)
    monkeypatch.setattr(vision, "load_thresholds", lambda: config)
    assert vision.run_photo_classification(path)["flagged_categories"] == ["road_damage"]
    for item in config.values():
        item["version"] = "unrecognised"
    assert not vision.run_photo_classification(path)["models_available"]


def test_short_clauses_skip_indic_encoder(monkeypatch):
    from app.ml import indic

    def unexpected_load(_):
        raise AssertionError("A short clause should not start the transformer")

    monkeypatch.setattr(indic, "load", unexpected_load)
    assert indic.predict("xyzzy and pothole", "configured") == set()
    assert indic.predict("a1234567891234 !?", "configured") == set()


def test_keyword_fallback_without_weights(monkeypatch):
    from app.ml import topics

    monkeypatch.setattr(topics, "load", lambda: pytest.fail("must not load offline models"))
    assert suggest("కచरा చెత్త and broken street light") == ["garbage", "street_light"]
    assert suggest("जलभराव और पानी का रिसाव") == ["water_supply", "waterlogging"]
