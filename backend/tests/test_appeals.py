from datetime import timedelta

import pytest
from sqlalchemy import update

from app.models import Role, StatusEvent, now_utc
from tests.test_workflow import API, payload, submit


@pytest.mark.parametrize(
    "terminal,outcome", [("resolved", "accepted"), ("rejected", "upheld"), ("resolved", "expired")]
)
def test_appeal(client, account, db_factory, terminal, outcome):
    owner, gro = account(), account(Role.GRO)
    c = submit(client, owner)
    path = f"{API}/complaints/{c['tracking_id']}"
    reason = {"reason": "The pavement remains damaged."}
    assert client.post(path + "/appeal", headers=owner, json=reason).status_code == 422
    for status in ("under_review", terminal):
        assert status in c["allowed_transitions"]
        c = client.post(
            path + "/status",
            headers=gro,
            json={
                "status": status,
                "expected_version": c["version"],
                "note": "Inspection complete",
            },
        ).json()
    assert c["allowed_transitions"] == []
    assert c["appeal"]["outcome"] == "eligible"
    if outcome == "expired":
        with db_factory() as db:
            db.execute(
                update(StatusEvent)
                .where(StatusEvent.status == terminal)
                .values(created_at=now_utc() - timedelta(days=16))
            )
            db.commit()
        assert client.post(path + "/appeal", headers=owner, json=reason).status_code == 422
        return
    assert client.post(path + "/appeal", headers=account(), json=reason).status_code == 404
    assert client.post(path + "/appeal", headers=owner, json=reason).status_code == 201
    assert client.post(path + "/appeal", headers=owner, json=reason).status_code == 409
    judge = account(Role.APPELLATE_OFFICER)
    outside = account(Role.APPELLATE_OFFICER, "other")
    queue = API + "/appeals"
    assert client.get(queue, headers=outside).json() == []
    (appeal,) = client.get(queue, headers=judge).json()
    url = queue + "/" + appeal["id"] + "/decision"
    decision = {"outcome": outcome, "reason": "Evidence reviewed on location"}
    for user, code in [(gro, 403), (owner, 403), (outside, 404), (judge, 200), (judge, 409)]:
        assert client.post(url, headers=user, json=decision).status_code == code
    final = client.get(path, headers=owner).json()
    assert final["appeal"]["decision"] == decision["reason"]
    assert final["status"] == ("under_review" if outcome == "accepted" else terminal)
    assert client.get(queue, headers=judge).json() == []


def test_admin_catalog(client, account):
    admin, owner = account(Role.ADMIN), account()
    assert client.put(API + "/admin/wards", headers=admin, json=["Main Gate"]).status_code == 200
    cat = client.post(
        API + "/admin/categories",
        headers=admin,
        json={
            "code": "signal",
            "label": "Signal",
            "description": "Signal repair",
            "target_hours": 36,
        },
    ).json()
    data = dict(payload(), category="signal")
    c = submit(client, owner, data)
    assert c["area_name"] == "Main Gate" and c["due_at"]
    client.patch(API + "/admin/categories/" + cat["id"] + "/toggle", headers=admin)
    assert submit(client, owner, data)["id"] == c["id"]
    assert (
        client.post(
            API + "/complaints", headers=owner, json=dict(payload(), category="signal")
        ).status_code
        == 422
    )


def test_public_projection(client, account):
    c = submit(client, account())
    public = client.get(API + "/public/track/" + c["tracking_id"].lower())
    assert public.headers["cache-control"] == "no-store"
    assert public.json() == {
        "status": "submitted",
        "timeline": [{"status": "submitted", "day": c["received_at"][:10]}],
    }
    assert client.get(API + "/public/counts").json() == {"total": 1, "open": 1, "resolved": 0}
    assert client.get(API + "/public/track/invalid").status_code == 404


def test_reminder_scope(client, account):
    owner = account()
    account(Role.GRO)
    c = submit(client, owner)
    path = API + "/complaints/" + c["tracking_id"] + "/resident-note"
    for actor, status in [(account(), 404), (owner, 200), (owner, 429)]:
        assert (
            client.post(
                path, headers=actor, json={"action": "reminder", "note": "Please check the status."}
            ).status_code
            == status
        )
