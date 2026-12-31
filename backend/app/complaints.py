import hashlib
import json
import secrets
from datetime import timedelta
from typing import Annotated, Literal

from fastapi import APIRouter, HTTPException, Query
from pydantic import Field
from sqlalchemy import func, select, update
from sqlalchemy.exc import IntegrityError

from app.appeals import summary
from app.config import get_settings
from app.models import (
    Assignment,
    CategoryRecord,
    Complaint,
    ComplaintStatus,
    Evidence,
    Role,
    StatusEvent,
    SystemSetting,
    Team,
    User,
    now_utc,
)
from app.notifications import create_notification
from app.schemas import ComplaintCreate, ComplaintDetail, ComplaintPage, Input, StatusUpdate
from app.security import CurrentUser, Database, can_review, get_visible_complaint

router = APIRouter(prefix="/complaints", tags=["Complaints"])

TRANSITIONS = {
    "submitted": {"under_review"},
    "under_review": {"in_progress", "resolved", "rejected"},
    "in_progress": {"under_review", "resolved"},
    "resolved": set(),
    "rejected": set(),
}


def extract_area_name(db, jurisdiction, location_text):
    raw = db.scalar(select(SystemSetting.value).where(SystemSetting.key == "wards:" + jurisdiction))
    wards = json.loads(raw or "[]")
    return next(
        (
            ward
            for ward in sorted(wards, key=len, reverse=True)
            if ward.casefold() in location_text.casefold()
        ),
        None,
    )


def complaint_detail(db, complaint):
    import time

    from app.evidence import make_evidence_signature
    from app.schemas import ComplaintOut, EvidenceOut

    expires = int(time.time()) + 300  # 5 minutes
    evidence_items = []
    for ev in db.scalars(
        select(Evidence)
        .where(Evidence.complaint_id == complaint.id)
        .order_by(Evidence.uploaded_at, Evidence.id)
    ):
        sig = make_evidence_signature(complaint.tracking_id, ev.id, expires)
        signed_url = f"/api/v1/complaints/{complaint.tracking_id}/evidence/{ev.id}?expires={expires}&sig={sig}"
        evidence_items.append(
            EvidenceOut(
                id=ev.id,
                media_type=ev.media_type,
                size_bytes=ev.size_bytes,
                uploaded_at=ev.uploaded_at,
                phase=getattr(ev, "phase", "report") or "report",
                taken_at=getattr(ev, "taken_at", None),
                signed_url=signed_url,
            )
        )

    # Check current active assignment
    active_assign = db.scalar(
        select(Assignment)
        .where(
            Assignment.complaint_id == complaint.id,
            Assignment.status.in_(["assigned", "in_progress"]),
        )
        .order_by(Assignment.assigned_at.desc())
        .limit(1)
    )
    assigned_worker_id = None
    assigned_worker_name = None
    assigned_team_name = None
    if active_assign:
        worker = db.get(User, active_assign.assigned_to_id)
        if worker:
            assigned_worker_id = worker.id
            assigned_worker_name = worker.name
            if worker.team_id:
                team = db.get(Team, worker.team_id)
                assigned_team_name = team.name if team else None

    # Attach cluster_count
    try:
        from app.models import IncidentClusterMember

        member_rec = db.scalar(
            select(IncidentClusterMember).where(IncidentClusterMember.report_id == complaint.id)
        )
        if member_rec:
            complaint.cluster_count = (
                db.scalar(
                    select(func.count(IncidentClusterMember.id)).where(
                        IncidentClusterMember.cluster_id == member_rec.cluster_id
                    )
                )
                or 1
            )
        else:
            complaint.cluster_count = 1
    except Exception:
        complaint.cluster_count = 1

    hours = db.scalar(
        select(CategoryRecord.target_hours).where(CategoryRecord.code == complaint.category)
    )
    complaint.due_at = complaint.received_at + timedelta(hours=hours) if hours else None
    return ComplaintDetail(
        appeal=summary(db, complaint),
        allowed_transitions=sorted(TRANSITIONS[complaint.status]),
        **ComplaintOut.model_validate(complaint).model_dump(),
        events=list(
            db.scalars(
                select(StatusEvent)
                .where(StatusEvent.complaint_id == complaint.id)
                .order_by(StatusEvent.created_at, StatusEvent.id)
            )
        ),
        evidence=evidence_items,
        assigned_worker_id=assigned_worker_id,
        assigned_worker_name=assigned_worker_name,
        assigned_team_name=assigned_team_name,
    )


@router.post("", response_model=ComplaintDetail, status_code=201)
def submit(data: ComplaintCreate, user: CurrentUser, db: Database):
    if user.role != Role.CITIZEN:
        raise HTTPException(403, "Only citizen accounts can submit complaints")
    payload = data.model_dump(mode="json")
    request_hash = hashlib.sha256(json.dumps(payload, sort_keys=True).encode()).hexdigest()
    request_id = str(data.client_request_id)

    def existing_retry():
        existing = db.scalar(
            select(Complaint).where(
                Complaint.citizen_id == user.id, Complaint.client_request_id == request_id
            )
        )
        if existing and existing.request_hash != request_hash:
            raise HTTPException(409, "Retry ID already used with different complaint details")
        return existing

    existing = existing_retry()
    if existing:
        return complaint_detail(db, existing)
    if payload["category"] == "manhole":
        payload["category"] = "open_drain"
    if not db.scalar(
        select(CategoryRecord.active).where(CategoryRecord.code == payload["category"])
    ):
        raise HTTPException(422, "Select an active report category")
    complaint = Complaint(
        **{k: v for k, v in payload.items() if k != "client_request_id"},
        client_request_id=request_id,
        request_hash=request_hash,
        citizen_id=user.id,
        jurisdiction_id=user.jurisdiction_id,
        tracking_id=f"GG-{now_utc():%Y}-{secrets.token_hex(6).upper()}",
        area_name=extract_area_name(db, user.jurisdiction_id, data.location_text),
    )
    db.add(complaint)
    try:
        db.flush()
        db.add(
            StatusEvent(
                complaint_id=complaint.id,
                actor_id=user.id,
                status="submitted",
                note="Complaint received. Awaiting officer review.",
            )
        )
        # In-app notification for resident
        create_notification(
            db=db,
            user_id=user.id,
            title=f"Report {complaint.tracking_id} received",
            body=f"Your report {complaint.tracking_id} was received.",
            complaint_id=complaint.tracking_id,
            link=f"/citizen/reports/{complaint.tracking_id}",
        )
        # In-app notification for GRO staff in this jurisdiction
        officers = db.scalars(
            select(User).where(
                User.jurisdiction_id == complaint.jurisdiction_id,
                User.role == Role.GRO,
                User.active.is_(True),
            )
        ).all()
        for off in officers:
            create_notification(
                db=db,
                user_id=off.id,
                title=f"New report: {complaint.tracking_id}",
                body=f"New report in your area: {complaint.tracking_id}.",
                complaint_id=complaint.tracking_id,
                link=f"/officer?id={complaint.tracking_id}",
            )
        db.commit()

        # Incremental analysis: cluster assignment, duplicate matching, priority recommendation
        try:
            from app.ml.cluster_engine import assign_report_to_cluster

            assign_report_to_cluster(db, complaint)
        except Exception:
            db.rollback()
            import logging

            logging.getLogger(__name__).warning("Unable to assign report cluster")

        if get_settings().analysis_state == "enabled":
            try:
                from app.worker.tasks import compute_priority, match_incidents

                match_incidents.delay(complaint.id)
                compute_priority.delay(complaint.id)
            except Exception:
                pass
    except IntegrityError:
        db.rollback()
        existing = existing_retry()
        if existing:
            return complaint_detail(db, existing)
        raise HTTPException(409, "Registration conflict; retry the same request") from None
    return complaint_detail(db, complaint)


@router.get("", response_model=ComplaintPage)
def list_complaints(
    user: CurrentUser,
    db: Database,
    status: ComplaintStatus | None = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 25,
    offset: Annotated[int, Query(ge=0)] = 0,
):
    query = select(Complaint)
    if user.role == Role.CITIZEN:
        query = query.where(Complaint.citizen_id == user.id)
    elif can_review(user):
        query = query.where(Complaint.jurisdiction_id == user.jurisdiction_id)
    else:
        raise HTTPException(403, "This role has no queue access in this milestone")
    if status is not None:
        query = query.where(Complaint.status == status)
    total = db.scalar(select(func.count()).select_from(query.subquery()))
    items = list(
        db.scalars(
            query.order_by(Complaint.received_at.desc(), Complaint.id).offset(offset).limit(limit)
        )
    )
    item_ids = [c.id for c in items]
    if item_ids:
        hours = dict(db.execute(select(CategoryRecord.code, CategoryRecord.target_hours)).all())
        for item in items:
            if item.category in hours:
                item.due_at = item.received_at + timedelta(hours=hours[item.category])
        try:
            from app.models import IncidentClusterMember

            member_rows = db.execute(
                select(IncidentClusterMember.report_id, IncidentClusterMember.cluster_id).where(
                    IncidentClusterMember.report_id.in_(item_ids)
                )
            ).all()
            cl_ids = [r[1] for r in member_rows if r[1]]
            if cl_ids:
                counts_by_cl = dict(
                    db.execute(
                        select(
                            IncidentClusterMember.cluster_id, func.count(IncidentClusterMember.id)
                        )
                        .where(IncidentClusterMember.cluster_id.in_(cl_ids))
                        .group_by(IncidentClusterMember.cluster_id)
                    ).all()
                )
                report_cl_map = {r[0]: counts_by_cl.get(r[1], 1) for r in member_rows}
                for c in items:
                    c.cluster_count = report_cl_map.get(c.id, 1)
        except Exception:
            pass

    return ComplaintPage(items=items, total=total, offset=offset, limit=limit)


@router.get("/{tracking_id}", response_model=ComplaintDetail)
def get_complaint(tracking_id: str, user: CurrentUser, db: Database):
    return complaint_detail(db, get_visible_complaint(db, tracking_id, user))


@router.post("/{tracking_id}/status", response_model=ComplaintDetail)
def set_status(tracking_id: str, data: StatusUpdate, user: CurrentUser, db: Database):
    if not can_review(user):
        raise HTTPException(403, "Only the jurisdiction's GRO can change complaint status")
    complaint = get_visible_complaint(db, tracking_id, user)
    if complaint.version != data.expected_version:
        raise HTTPException(409, "Complaint changed. Refresh before updating")
    if data.status not in TRANSITIONS[complaint.status]:
        raise HTTPException(422, "Status transition is not allowed")
    result = db.execute(
        update(Complaint)
        .where(
            Complaint.id == complaint.id,
            Complaint.version == data.expected_version,
        )
        .values(status=data.status, version=data.expected_version + 1, updated_at=now_utc())
        .execution_options(synchronize_session=False)
    )
    if result.rowcount != 1:
        db.rollback()
        raise HTTPException(409, "Complaint changed. Refresh before updating")
    db.add(
        StatusEvent(complaint_id=complaint.id, actor_id=user.id, status=data.status, note=data.note)
    )
    # Notify resident of status update
    status_msg = {
        "under_review": f"Your report {complaint.tracking_id} is being reviewed.",
        "in_progress": f"Work has started on {complaint.tracking_id}.",
        "resolved": f"Your report {complaint.tracking_id} is fixed. You can appeal within 15 days.",
        "rejected": f"Your report {complaint.tracking_id} was not accepted.",
    }.get(data.status, f"Update on {complaint.tracking_id}.")

    create_notification(
        db=db,
        user_id=complaint.citizen_id,
        title=f"Update on {complaint.tracking_id}",
        body=status_msg,
        complaint_id=complaint.tracking_id,
        link=f"/citizen/reports/{complaint.tracking_id}",
    )
    db.commit()
    db.refresh(complaint)
    return complaint_detail(db, complaint)


class ResidentNote(Input):
    action: Literal["feedback", "reminder"]
    note: str = Field(min_length=5, max_length=500)


@router.post("/{tracking_id}/resident-note")
def resident_note(tracking_id: str, data: ResidentNote, user: CurrentUser, db: Database):
    if user.role != Role.CITIZEN:
        raise HTTPException(403, "Citizen access required")
    report = get_visible_complaint(db, tracking_id, user)
    closed = report.status in ("resolved", "rejected")
    if closed != (data.action == "feedback"):
        raise HTTPException(
            422, "Feedback is for closed reports and reminders are for open reports"
        )
    title = "Resident feedback" if closed else "Resident reminder"
    previous = db.scalar(
        select(StatusEvent.id).where(
            StatusEvent.complaint_id == report.id,
            StatusEvent.actor_id == user.id,
            StatusEvent.note.startswith(title),
            StatusEvent.created_at > now_utc() - timedelta(hours=24),
        )
    )
    if previous:
        raise HTTPException(429, "Allow 24 hours between messages")
    recipients = list(
        db.scalars(
            select(User.id).where(
                User.role == Role.GRO,
                User.jurisdiction_id == report.jurisdiction_id,
                User.active.is_(True),
            )
        )
    )
    if not recipients:
        raise HTTPException(409, "No reviewing officer is available in this demonstration.")
    if (
        db.execute(
            update(Complaint)
            .where(Complaint.id == report.id, Complaint.version == report.version)
            .values(version=Complaint.version + 1, updated_at=now_utc())
        ).rowcount
        != 1
    ):
        raise HTTPException(409, "Report changed. Refresh before sending.")
    db.add(
        StatusEvent(
            complaint_id=report.id,
            actor_id=user.id,
            status=report.status,
            note=title + " · " + data.note,
        )
    )
    for officer in recipients:
        create_notification(
            db, officer, title, data.note, report.tracking_id, "/officer?id=" + report.tracking_id
        )
    create_notification(
        db, user.id, title, "Your message is in the review queue.", report.tracking_id
    )
    db.commit()
    return {"message": "Message sent to the reviewing team."}


class PriorityChoice(Input):
    level: Literal["low", "medium", "high"]
    reason: str = Field(min_length=10, max_length=250)
    expected_version: int = Field(ge=1)


@router.post("/{tracking_id}/priority", response_model=ComplaintDetail)
def set_priority(tracking_id: str, data: PriorityChoice, user: CurrentUser, db: Database):
    if not can_review(user):
        raise HTTPException(403, "Only the reviewing officer may set priority")
    report = get_visible_complaint(db, tracking_id, user)
    if report.status in ("resolved", "rejected"):
        raise HTTPException(422, "Closed report")
    if (
        db.execute(
            update(Complaint)
            .where(Complaint.id == report.id, Complaint.version == data.expected_version)
            .values(
                version=Complaint.version + 1,
                priority_level=data.level,
                priority_reason=data.reason,
                updated_at=now_utc(),
            )
        ).rowcount
        != 1
    ):
        raise HTTPException(409, "Report changed. Refresh before updating.")
    note = f"Officer set {data.level} priority. {data.reason}"
    db.add(StatusEvent(complaint_id=report.id, actor_id=user.id, status=report.status, note=note))
    create_notification(db, report.citizen_id, "Priority changed", note, tracking_id)
    db.commit()
    return complaint_detail(db, report)
