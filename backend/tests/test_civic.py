import uuid

from app.ml.civic import suggest
from app.models import Role

API = "/api/v1"


def submit(client, owner):
    res = client.post(
        API + "/complaints",
        headers=owner,
        json={
            "client_request_id": str(uuid.uuid4()),
            "title": "Open manhole",
            "description": "Open manhole near the school and garbage dumped on the road.",
            "latitude": 9.97,
            "longitude": 76.25,
            "location_text": "Example school",
            "category": "open_drain",
        },
    )
    assert res.status_code == 201, res.text
    return res.json()


def test_hints_do_not_replace_labels(client, account):
    assert not suggest("")
    assert not suggest("123456789")
    assert set(suggest("Pothole and garbage dump")) == {"road_damage", "garbage"}
    assert client.post(API + "/issue-hints", json={"text": "Pothole"}).status_code in (401, 403)
    assert client.post(
        API + "/issue-hints", headers=account(), json={"text": "Pothole"}
    ).json() == {"categories": ["road_damage"]}


def test_review_and_consent(client, account):
    owner = account()
    gro = account(Role.GRO)
    admin = account(Role.ADMIN)
    other = account(Role.GRO, "other-town")
    complaint = submit(client, owner)
    tracking = complaint["tracking_id"]
    url = f"{API}/reports/{tracking}"
    export = API + "/admin/research/labels"
    decision = {
        "revision": 0,
        "outcomes": {"open_drain": "partial", "garbage": "unresolved"},
        "rationale": "Debris still across pavement.",
    }
    assert client.get(url + "/issues", headers=account()).status_code == 404
    for route in ["issues", "suggestions", "duplicates"]:
        assert client.get(url + "/" + route, headers=other).status_code == 404
    assert client.post(url + "/issues", headers=owner, json=decision).status_code == 403
    assert tracking in client.get(API + "/review-queue", headers=gro).json()
    assert client.post(url + "/issues", headers=gro, json=decision).json() == {"revision": 1}
    assert tracking not in client.get(API + "/review-queue", headers=gro).json()
    assert client.post(url + "/issues", headers=gro, json=decision).status_code == 409
    assert client.get(url + "/issues", headers=owner).json() == {
        "outcomes": decision["outcomes"],
        "revision": 1,
        "consent": False,
    }
    assert client.get(export, headers=gro).status_code == 403
    assert client.get(export, headers=admin).json() == []
    assert client.put(url + "/research", headers=gro, json={"enabled": True}).status_code == 403
    assert client.put(url + "/research", headers=owner, json={"enabled": True}).status_code == 200
    assert client.get(export, headers=admin).json() == [
        {"reported": "open_drain", "reviewed": decision["outcomes"]}
    ]
    endpoint = f"{API}/complaints/{tracking}/status"
    change = {
        "status": "under_review",
        "note": "Checking evidence now",
        "expected_version": complaint["version"],
    }
    assert client.post(endpoint, headers=gro, json=change).status_code == 200
    change.update(status="resolved", expected_version=complaint["version"] + 1)
    assert client.post(endpoint, headers=gro, json=change).status_code == 409
    decision.update(revision=1, outcomes={"open_drain": "resolved", "garbage": "resolved"})
    assert client.post(url + "/issues", headers=gro, json=decision).status_code == 200
    assert client.post(endpoint, headers=gro, json=change).status_code == 200
    assert client.put(url + "/research", headers=owner, json={"enabled": False}).status_code == 200
    assert client.get(export, headers=admin).json() == []


def test_recurrence_requires_review(client, account):
    owner = account()
    gro = account(Role.GRO)
    a, b = submit(client, owner), submit(client, owner)
    path = f"{API}/reports/{b['tracking_id']}/duplicates"
    url = path + "/" + a["tracking_id"]
    assert client.post(url, headers=gro, json={"decision": "recurrence"}).status_code == 422
    assert (
        client.post(
            url, headers=gro, json={"decision": "recurrence", "reason": "New report after repair."}
        ).status_code
        == 200
    )
    assert client.get(path, headers=gro).json()[0]["existing_decision"] == "recurrence"
    assert client.delete(url, headers=gro).status_code == 200
    assert client.get(path, headers=gro).json()[0]["existing_decision"] is None


def test_photo_worker_inspection_reads_bytes_and_records_advice():
    from datetime import UTC, datetime
    from io import BytesIO
    from types import SimpleNamespace
    from unittest.mock import Mock

    from PIL import Image

    from app.ml.photo_authenticity import extract_and_save_photo_signals

    payload = BytesIO()
    Image.new("RGB", (320, 240)).save(payload, "JPEG")
    db = Mock()
    db.scalar.return_value = None
    report = SimpleNamespace(id="r", latitude=9.97, longitude=76.25, received_at=datetime.now(UTC))
    signals = extract_and_save_photo_signals(
        db, SimpleNamespace(id="e"), report, payload.getvalue()
    )
    assert signals["dimensions"] == "320x240"
    assert signals["authenticity_level"] == "none"
    assert db.add.call_count == 2


def test_draft_denials_do_not_mask_other_issues():
    assert suggest("No potholes on this street") == []
    assert suggest("This is not a pothole") == []
    assert suggest("No waterlogging, but an open manhole") == ["open_drain"]
    assert "open_drain" in suggest("No manhole cover near the shop")
    assert "garbage" in suggest("No garbage collection for a week")
