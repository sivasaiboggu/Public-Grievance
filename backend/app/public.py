"""Public projections never include resident data, notes or evidence."""

from fastapi import APIRouter, HTTPException, Response
from sqlalchemy import func, select

from app.config import get_settings
from app.models import Complaint, StatusEvent
from app.security import Database

router = APIRouter(prefix="/public", tags=["Public"])


@router.get("/counts")
def counts(db: Database):
    rows = dict(
        db.execute(
            select(Complaint.status, func.count())
            .where(Complaint.jurisdiction_id == get_settings().jurisdiction_id)
            .group_by(Complaint.status)
        ).all()
    )
    return {
        "total": sum(rows.values()),
        "open": sum(rows.get(k, 0) for k in ("submitted", "in_progress", "under_review")),
        "resolved": rows.get("resolved", 0),
    }


@router.get("/track/{tracking}")
def track(tracking: str, db: Database, response: Response):
    response.headers["Cache-Control"] = "no-store"
    report = db.scalar(
        select(Complaint).where(
            Complaint.tracking_id == tracking.strip().upper(),
            Complaint.jurisdiction_id == get_settings().jurisdiction_id,
        )
    )
    if not report:
        raise HTTPException(404, "No report found. Check the tracking ID.")
    timeline = []
    for status, at in db.execute(
        select(StatusEvent.status, StatusEvent.created_at)
        .where(StatusEvent.complaint_id == report.id)
        .order_by(StatusEvent.created_at, StatusEvent.id)
    ):
        if not timeline or timeline[-1]["status"] != status:
            timeline.append({"status": status, "day": at.date()})
    return {"status": report.status, "timeline": timeline}
