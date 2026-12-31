"""Fixed credentials for disposable end-to-end test databases ONLY."""

from pathlib import Path

from sqlalchemy import select
from sqlalchemy.engine import make_url

from app.config import get_settings
from app.db import SessionLocal
from app.models import Appeal, Assignment, Complaint, Role, StatusEvent, User, new_id
from app.security import password_hasher


def main():
    url = make_url(get_settings().database_url)
    db_name = url.database or ""
    if not (db_name.endswith("_test") or Path(db_name).stem.endswith("_test")):
        raise RuntimeError("Refusing test accounts outside a dedicated *_test database")
    with SessionLocal() as db:
        if db.scalar(select(User).where(User.email == "gro.e2e@example.com")):
            return
        db.add(
            User(
                email="gro.e2e@example.com",
                name="E2E officer",
                role=Role.GRO,
                jurisdiction_id=get_settings().jurisdiction_id,
                password_hash=password_hasher.hash("e2e-local-only-password"),
            )
        )
        actors = {}
        for role in [
            Role.FIELD_OFFICER,
            Role.APPELLATE_OFFICER,
            Role.ADMIN,
            Role.SUPERVISOR,
            Role.CITIZEN,
            Role.GRO,
        ]:
            actors[role] = User(
                email=f"{role.value}.service.e2e@example.com",
                name=f"E2E {role.value}",
                role=role,
                jurisdiction_id="journeys",
                password_hash=password_hasher.hash("e2e-local-only-password"),
            )
            db.add(actors[role])
        db.flush()
        for width in [390, 1366]:
            for appeal in [True, False]:
                case = Complaint(
                    tracking_id=f"GG-TEST-{width}-{int(appeal)}",
                    title=("Appeal review " if appeal else "Field inspection ") + str(width),
                    citizen_id=actors[Role.CITIZEN].id,
                    client_request_id=new_id(),
                    request_hash="test",
                    jurisdiction_id="journeys",
                    description="Broken road surface outside the college.",
                    category="road_damage",
                    latitude=10,
                    longitude=76,
                    location_text="Outside gate",
                    status="resolved" if appeal else "under_review",
                )
                db.add(case)
                db.flush()
                db.add(
                    StatusEvent(
                        complaint_id=case.id,
                        actor_id=actors[Role.GRO].id,
                        status=case.status,
                        note="Checked at the site",
                    )
                )
                if appeal:
                    db.add(Appeal(complaint_id=case.id, reason="The surface is still damaged."))
                else:
                    db.add(
                        Assignment(
                            complaint_id=case.id,
                            assigned_by_id=actors[Role.GRO].id,
                            assigned_to_id=actors[Role.FIELD_OFFICER].id,
                            status="assigned",
                        )
                    )
        db.commit()


if __name__ == "__main__":
    main()
