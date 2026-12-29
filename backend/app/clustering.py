from datetime import UTC

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from sqlalchemy import or_, select

from app.ml.incident_matcher import haversine_distance_km
from app.models import (
    AuditLog,
    Complaint,
    IncidentCluster,
    IncidentClusterMember,
    Role,
)
from app.security import CurrentUser, Database

router = APIRouter(tags=["Clustering"])


class ClusterMemberOut(BaseModel):
    id: str
    tracking_id: str
    title: str
    location: str | None
    latitude: float | None
    longitude: float | None
    distance_meters: float
    days_apart: int
    status: str
    added_by: str


class ClusterDetailOut(BaseModel):
    cluster_id: str
    category: str
    state: str  # suggested, confirmed
    is_clustered: bool
    total_members: int
    members: list[ClusterMemberOut]
    is_recurrence: bool = False
    resident_line: str = ""


@router.get("/api/v1/complaints/{complaint_id}/cluster", response_model=ClusterDetailOut)
def get_complaint_cluster(complaint_id: str, db: Database, user: CurrentUser):
    """Retrieve cluster members for an officer or citizen."""
    comp = db.scalar(
        select(Complaint).where(
            or_(Complaint.id == complaint_id, Complaint.tracking_id == complaint_id)
        )
    )
    if (
        not comp
        or comp.jurisdiction_id != user.jurisdiction_id
        or (user.role == Role.CITIZEN and comp.citizen_id != user.id)
    ):
        raise HTTPException(404, "Complaint not found")

    member_record = db.scalar(
        select(IncidentClusterMember).where(IncidentClusterMember.report_id == comp.id)
    )
    if not member_record:
        return ClusterDetailOut(
            cluster_id="",
            category=comp.category,
            state="single",
            is_clustered=False,
            total_members=1,
            members=[],
            is_recurrence=False,
        )

    cluster = db.get(IncidentCluster, member_record.cluster_id)
    if not cluster:
        return ClusterDetailOut(
            cluster_id="",
            category=comp.category,
            state="single",
            is_clustered=False,
            total_members=1,
            members=[],
            is_recurrence=False,
        )

    # Fetch all members of this cluster
    all_member_records = list(
        db.scalars(
            select(IncidentClusterMember)
            .join(Complaint, Complaint.id == IncidentClusterMember.report_id)
            .where(
                IncidentClusterMember.cluster_id == cluster.id,
                Complaint.jurisdiction_id == comp.jurisdiction_id,
            )
        )
    )

    members_out: list[ClusterMemberOut] = []
    comp_rcv = (
        comp.received_at.replace(tzinfo=UTC)
        if comp.received_at.tzinfo is None
        else comp.received_at
    )

    for m in all_member_records:
        if m.report_id == comp.id:
            continue
        c = db.get(Complaint, m.report_id)
        if not c:
            continue

        c_rcv = c.received_at.replace(tzinfo=UTC) if c.received_at.tzinfo is None else c.received_at
        days_apart = abs(comp_rcv - c_rcv).days
        dist = 0.0
        if None not in (comp.latitude, comp.longitude, c.latitude, c.longitude):
            dist = 1000 * haversine_distance_km(
                comp.latitude, comp.longitude, c.latitude, c.longitude
            )

        # Citizens only see that a cluster exists, not other people's details
        if user.role == Role.CITIZEN and c.id != comp.id:
            continue

        members_out.append(
            ClusterMemberOut(
                id=c.id,
                tracking_id=c.tracking_id,
                title=c.title,
                location=c.location_text,
                latitude=c.latitude,
                longitude=c.longitude,
                distance_meters=round(dist, 1),
                days_apart=days_apart,
                status=c.status,
                added_by=m.added_by,
            )
        )

    is_clustered = len(all_member_records) > 1

    return ClusterDetailOut(
        cluster_id=cluster.id,
        category=cluster.category,
        state=cluster.state,
        is_clustered=is_clustered,
        total_members=len(all_member_records),
        members=members_out,
        is_recurrence=cluster.state == "recurrence",
        resident_line="An officer linked related reports."
        if is_clustered and cluster.state == "confirmed"
        else "",
    )


class ClusterDecisionRequest(BaseModel):
    decision: str  # same_problem, different_problem, came_back


@router.post("/api/v1/complaints/{complaint_id}/cluster/decision")
def record_cluster_decision(
    complaint_id: str,
    payload: ClusterDecisionRequest,
    db: Database,
    user: CurrentUser,
):
    """Officer decision on a suggested cluster: Same problem, Different problem, or Came back."""
    if user.role not in (Role.GRO, Role.ADMIN, Role.SUPERVISOR):
        raise HTTPException(403, "Only officers can record cluster decisions")

    comp = db.scalar(
        select(Complaint).where(
            or_(Complaint.id == complaint_id, Complaint.tracking_id == complaint_id)
        )
    )
    if (
        not comp
        or comp.jurisdiction_id != user.jurisdiction_id
        or (user.role == Role.CITIZEN and comp.citizen_id != user.id)
    ):
        raise HTTPException(404, "Complaint not found")

    member = db.scalar(
        select(IncidentClusterMember).where(IncidentClusterMember.report_id == comp.id)
    )
    if not member:
        raise HTTPException(404, "Report is not currently in a cluster")

    cluster = db.get(IncidentCluster, member.cluster_id)
    if not cluster:
        raise HTTPException(404, "Cluster not found")

    if db.scalar(
        select(Complaint.id)
        .join(IncidentClusterMember, IncidentClusterMember.report_id == Complaint.id)
        .where(
            IncidentClusterMember.cluster_id == cluster.id,
            Complaint.jurisdiction_id != user.jurisdiction_id,
        )
    ):
        raise HTTPException(409, "Cluster needs jurisdiction review")
    db.add(
        AuditLog(
            actor_id=user.id,
            actor_name=user.name,
            action="cluster_decision",
            target_type="cluster",
            target_id=cluster.id,
            details=f"{comp.id} {cluster.state} -> {payload.decision}",
        )
    )
    if payload.decision == "same_problem":
        cluster.state = "confirmed"
        member.added_by = "officer"
        db.commit()
        return {
            "status": "success",
            "cluster_state": "confirmed",
            "message": "Cluster confirmed by officer.",
        }
    elif payload.decision == "different_problem":
        # Separate this member into their own cluster
        db.delete(member)
        db.flush()
        # Create separate cluster for this report
        new_cl = IncidentCluster(
            category=comp.category,
            center_latitude=comp.latitude or cluster.center_latitude,
            center_longitude=comp.longitude or cluster.center_longitude,
            center_address=comp.location_text,
            first_reported_at=comp.received_at,
            state="single",
        )
        db.add(new_cl)
        db.flush()
        new_m = IncidentClusterMember(
            cluster_id=new_cl.id,
            report_id=comp.id,
            added_by="officer",
            score=1.0,
        )
        comp.cluster_id = new_cl.id
        db.add(new_m)
        db.commit()
        return {
            "status": "success",
            "cluster_state": "separated",
            "message": "Report separated from cluster.",
        }
    elif payload.decision == "came_back":
        cluster.state = "recurrence"
        member.added_by = "officer"
        db.commit()
        return {
            "status": "success",
            "cluster_state": "recurrence",
            "message": "Marked as recurring issue.",
        }

    raise HTTPException(400, "Invalid decision choice")


@router.get("/api/v1/senior/clusters")
def get_senior_clusters(db: Database, user: CurrentUser):
    """
    Ranks clusters and areas for senior overview: '5 reports, 2 problems'
    with point clustering coordinates for map bubbles.
    """
    if user.role not in (Role.SUPERVISOR, Role.ADMIN, Role.GRO):
        raise HTTPException(403, "Senior authority access required")

    clusters = list(
        db.scalars(
            select(IncidentCluster)
            .where(IncidentCluster.closed_at.is_(None))
            .order_by(IncidentCluster.created_at.desc())
        )
    )

    result = []
    for cl in clusters:
        jurisdictions = set(
            db.scalars(
                select(Complaint.jurisdiction_id)
                .join(IncidentClusterMember, IncidentClusterMember.report_id == Complaint.id)
                .where(IncidentClusterMember.cluster_id == cl.id)
            )
        )
        if jurisdictions != {user.jurisdiction_id}:
            continue
        members = list(
            db.scalars(
                select(IncidentClusterMember).where(IncidentClusterMember.cluster_id == cl.id)
            )
        )
        comp_statuses = list(
            db.scalars(
                select(Complaint.status)
                .join(IncidentClusterMember, IncidentClusterMember.report_id == Complaint.id)
                .where(IncidentClusterMember.cluster_id == cl.id)
            )
        )
        open_count = sum(
            1 for s in comp_statuses if s in ("submitted", "under_review", "in_progress")
        )

        result.append(
            {
                "id": cl.id,
                "category": cl.category,
                "center_latitude": cl.center_latitude,
                "center_longitude": cl.center_longitude,
                "center_address": cl.center_address or "Municipal Ward",
                "state": cl.state,
                "is_estimated": cl.state == "suggested",
                "report_count": len(members),
                "open_report_count": open_count,
                "summary_text": f"{len(members)} {'report' if len(members) == 1 else 'reports'}, 1 problem ({'estimated' if cl.state == 'suggested' else 'confirmed'})",
            }
        )

    result.sort(key=lambda x: x["report_count"], reverse=True)
    return {"clusters": result, "total_clusters": len(result)}
