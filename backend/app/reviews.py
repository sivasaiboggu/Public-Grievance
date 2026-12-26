"""Jurisdiction-scoped issue assessment, evidence comparison and opt-in research."""

import io
import json
from typing import Literal

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError

from app.config import get_settings
from app.ml.civic import LABELS, suggest
from app.ml.photo_classifier import dhash_distance, run_photo_classification
from app.models import Complaint, Evidence, IssueReview, Role
from app.security import CurrentUser, Database, get_visible_complaint
from app.storage import get_storage

router = APIRouter(tags=["Issue review"])
Issue = Literal["road_damage", "garbage", "waterlogging", "open_drain"]
Outcome = Literal["pending", "resolved", "partial", "unresolved"]


class Decision(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    revision: int = Field(ge=0)
    outcomes: dict[Issue, Outcome] = Field(min_length=1, max_length=4)
    rationale: str = Field(min_length=8, max_length=500)


class Consent(BaseModel):
    enabled: bool


class Draft(BaseModel):
    text: str = Field(min_length=3, max_length=5200)


def latest(db, report):
    return db.scalar(
        select(IssueReview)
        .where(IssueReview.complaint_id == report.id)
        .order_by(IssueReview.revision.desc())
        .limit(1)
    )


def require_complete_review(db, report):
    row = latest(db, report)
    if row and set(json.loads(row.outcomes).values()) != {"resolved"}:
        raise HTTPException(409, "Review every issue and resolve outstanding work before closing.")


@router.post("/issue-hints")
def draft_hints(data: Draft, user: CurrentUser):
    return {"categories": suggest(data.text) if get_settings().ml_enabled else []}


def evidence_check(db, report):
    result = {}
    hashes = {}
    settings = get_settings()
    if not (settings.ml_enabled and settings.photo_check_enabled):
        return result
    for key, phases in [("before", ["report", "before"]), ("after", ["after"])]:
        if key == "after" and not settings.after_photo_check_enabled:
            continue
        ev = db.scalar(
            select(Evidence)
            .where(Evidence.complaint_id == report.id, Evidence.phase.in_(phases))
            .order_by(Evidence.uploaded_at.desc())
            .limit(1)
        )
        if not ev:
            continue
        result[key] = None
        try:
            data = get_storage().get(ev.object_key)
            analysis = run_photo_classification(io.BytesIO(data))
        except Exception:
            continue
        hashes[key] = analysis["dhash"]
        if analysis["models_available"]:
            result[key] = analysis["flagged_categories"]
    if len(hashes) == 2:
        result["similar"] = dhash_distance(hashes["before"], hashes["after"]) <= 6
    return result


@router.get("/reports/{tracking}/issues")
def get_issues(tracking: str, db: Database, user: CurrentUser):
    report = get_visible_complaint(db, tracking, user)
    row = latest(db, report)
    result = {
        "revision": row.revision if row else 0,
        "outcomes": json.loads(row.outcomes) if row else {},
    }
    if user.role == Role.CITIZEN:
        return {**result, "consent": report.research_consent}
    if user.role != Role.GRO:
        raise HTTPException(403, "Officer review only")
    text = suggest(report.title + ". " + report.description) if get_settings().ml_enabled else []
    photos = evidence_check(db, report)
    return {
        **result,
        "text": text,
        "photos": photos,
        "rationale": row.rationale if row else "",
        "disagreement": bool(
            text and photos.get("before") and set(text).isdisjoint(photos["before"])
        ),
    }


@router.post("/reports/{tracking}/issues")
def save_issues(tracking: str, data: Decision, db: Database, user: CurrentUser):
    if user.role != Role.GRO:
        raise HTTPException(403, "Only reviewing officers may record decisions.")
    report = get_visible_complaint(db, tracking, user)
    row = latest(db, report)
    if data.revision != (row.revision if row else 0):
        raise HTTPException(409, "Review changed. Reload the report.")
    if report.status == "resolved" and set(data.outcomes.values()) != {"resolved"}:
        raise HTTPException(409, "Reopen this report before recording outstanding work.")
    review = IssueReview(
        complaint_id=report.id,
        reviewer_id=user.id,
        revision=data.revision + 1,
        outcomes=json.dumps(data.outcomes, sort_keys=True),
        rationale=data.rationale,
    )
    db.add(review)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(409, "Review changed. Reload the report.") from exc
    return {"revision": review.revision}


@router.put("/reports/{tracking}/research")
def consent(tracking: str, data: Consent, db: Database, user: CurrentUser):
    if user.role != Role.CITIZEN:
        raise HTTPException(403, "Only the reporting resident can change consent.")
    report = get_visible_complaint(db, tracking, user)
    report.research_consent = data.enabled
    db.commit()
    return {"consent": data.enabled}


@router.get("/admin/research/labels")
def export_labels(db: Database, user: CurrentUser):
    if user.role != Role.ADMIN:
        raise HTTPException(403, "Administrator access required")
    versions = (
        select(IssueReview.complaint_id, func.max(IssueReview.revision).label("rev"))
        .group_by(IssueReview.complaint_id)
        .subquery()
    )
    rows = db.execute(
        select(Complaint.category, IssueReview.outcomes)
        .join(IssueReview, IssueReview.complaint_id == Complaint.id)
        .join(
            versions,
            (versions.c.complaint_id == Complaint.id) & (versions.c.rev == IssueReview.revision),
        )
        .where(
            Complaint.research_consent.is_(True), Complaint.jurisdiction_id == user.jurisdiction_id
        )
    )
    return [
        {"reported": category if category in LABELS else "other", "reviewed": json.loads(outcomes)}
        for category, outcomes in rows
    ]


@router.get("/review-queue")
def uncertain(user: CurrentUser, db: Database):
    """Find unreviewed, open reports where text gives no clear single match."""
    if user.role != Role.GRO:
        raise HTTPException(403, "Officer access required")
    if not get_settings().ml_enabled:
        return []
    reports = db.scalars(
        select(Complaint)
        .where(
            Complaint.jurisdiction_id == user.jurisdiction_id,
            Complaint.status.in_(["submitted", "under_review", "in_progress"]),
            ~select(IssueReview.id).where(IssueReview.complaint_id == Complaint.id).exists(),
        )
        .order_by(Complaint.received_at.desc())
        .limit(100)
    )
    return [
        c.tracking_id for c in reports if suggest(c.title + ". " + c.description) != [c.category]
    ]
