"""One appeal per report. Only the jurisdiction's appellate officer decides."""

import json
from datetime import UTC, timedelta
from typing import Literal

from fastapi import APIRouter, HTTPException
from pydantic import Field
from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError

from app.models import Appeal, AuditLog, Complaint, Role, StatusEvent, now_utc
from app.notifications import create_notification
from app.schemas import Input
from app.security import CurrentUser, Database, get_visible_complaint

router = APIRouter(tags=["Appeals"])


class Reason(Input):
    reason: str = Field(min_length=10, max_length=1500)


class Decision(Reason):
    outcome: Literal["upheld", "accepted"]


def deadline(db, report):
    if report.status not in ("resolved", "rejected"):
        return None
    closed = db.scalar(
        select(StatusEvent.created_at)
        .where(StatusEvent.complaint_id == report.id, StatusEvent.status == report.status)
        .order_by(StatusEvent.created_at.desc())
        .limit(1)
    )
    if not closed:
        return None
    return (closed if closed.tzinfo else closed.replace(tzinfo=UTC)) + timedelta(days=15)


def summary(db, report):
    appeal = db.scalar(select(Appeal).where(Appeal.complaint_id == report.id))
    if appeal:
        return {
            "outcome": appeal.outcome,
            "reason": appeal.reason,
            "decision": appeal.decision,
            "filed_at": appeal.filed_at,
            "decided_at": appeal.decided_at,
        }
    due = deadline(db, report)
    return (
        {"outcome": "eligible" if now_utc() <= due else "expired", "due_at": due} if due else None
    )


def record(db, user, report, action, reason):
    db.add(
        AuditLog(
            actor_id=user.id,
            actor_name=user.name,
            action=action,
            target_type="complaint",
            target_id=report.id,
            details=json.dumps({"reason": reason}),
        )
    )
    create_notification(
        db,
        report.citizen_id,
        action.replace("_", " ").capitalize(),
        reason,
        report.tracking_id,
        f"/citizen/reports/{report.tracking_id}",
    )


@router.post("/complaints/{tracking}/appeal", status_code=201)
def file_appeal(tracking: str, data: Reason, user: CurrentUser, db: Database):
    if user.role != Role.CITIZEN:
        raise HTTPException(403, "Citizen access required")
    report = get_visible_complaint(db, tracking, user)
    due = deadline(db, report)
    if not due or now_utc() > due:
        raise HTTPException(422, "Appeals are available for 15 days after resolution or rejection")
    v = report.version
    if (
        db.execute(
            update(Complaint)
            .where(Complaint.id == report.id, Complaint.version == v)
            .values(version=v + 1)
        ).rowcount
        != 1
    ):
        raise HTTPException(409, "Report changed. Refresh and retry")
    db.add(Appeal(complaint_id=report.id, reason=data.reason))
    try:
        db.flush()
        record(db, user, report, "appeal_filed", data.reason)
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "An appeal already exists for this report") from None
    return summary(db, report)


@router.get("/appeals")
def queue(user: CurrentUser, db: Database):
    if user.role != Role.APPELLATE_OFFICER:
        raise HTTPException(403, "Appellate officer access required")
    rows = db.execute(
        select(Appeal, Complaint)
        .join(Complaint, Complaint.id == Appeal.complaint_id)
        .where(Complaint.jurisdiction_id == user.jurisdiction_id, Appeal.outcome == "pending")
        .order_by(Appeal.filed_at)
        .limit(50)
    )
    return [
        dict(
            id=a.id,
            tracking_id=c.tracking_id,
            title=c.title,
            description=c.description,
            status=c.status,
            reason=a.reason,
            filed_at=a.filed_at,
            events=[
                dict(status=e.status, note=e.note, at=e.created_at)
                for e in db.scalars(
                    select(StatusEvent)
                    .where(StatusEvent.complaint_id == c.id)
                    .order_by(StatusEvent.created_at)
                )
            ],
        )
        for a, c in rows
    ]


@router.post("/appeals/{appeal_id}/decision")
def decide(appeal_id: str, data: Decision, user: CurrentUser, db: Database):
    if user.role != Role.APPELLATE_OFFICER:
        raise HTTPException(403, "Appellate officer access required")
    report = db.scalar(
        select(Complaint)
        .join(Appeal, Appeal.complaint_id == Complaint.id)
        .where(Appeal.id == appeal_id, Complaint.jurisdiction_id == user.jurisdiction_id)
    )
    if not report:
        raise HTTPException(404, "Appeal not found")
    now = now_utc()
    if (
        report.status not in ("resolved", "rejected")
        or db.execute(
            update(Appeal)
            .where(Appeal.id == appeal_id, Appeal.outcome == "pending")
            .values(outcome=data.outcome, decided_at=now, decided_by=user.id, decision=data.reason)
        ).rowcount
        != 1
    ):
        raise HTTPException(409, "Appeal no longer open")
    status = "under_review" if data.outcome == "accepted" else report.status
    if (
        db.execute(
            update(Complaint)
            .where(Complaint.id == report.id, Complaint.version == report.version)
            .values(status=status, updated_at=now, version=Complaint.version + 1)
        ).rowcount
        != 1
    ):
        db.rollback()
        raise HTTPException(409, "Report changed. Refresh before deciding")
    db.add(
        StatusEvent(
            complaint_id=report.id,
            actor_id=user.id,
            status=status,
            note=f"Appeal {data.outcome}. {data.reason}",
        )
    )
    record(db, user, report, "appeal_" + data.outcome, data.reason)
    db.commit()
    return summary(db, report)
