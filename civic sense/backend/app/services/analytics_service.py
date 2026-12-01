from collections import defaultdict
from datetime import datetime, timezone
from typing import Any, Dict, Optional

from sqlalchemy.orm import Session

from app.models.complaint import Complaint, IssueCategory, Location
from app.models.intelligence import DuplicateRelationship
from app.models.user import Department


def compute_analytics(
    db: Session,
    date_from: Optional[datetime] = None,
    date_to: Optional[datetime] = None,
    ward: Optional[str] = None,
    category_slug: Optional[str] = None,
    department_id: Optional[int] = None,
    status: Optional[str] = None,
) -> Dict[str, Any]:
    """Calculate all Administrator dashboard analytics directly from database records."""
    query = db.query(Complaint).join(Location, Complaint.location_id == Location.id).join(
        IssueCategory, Complaint.category_id == IssueCategory.id
    )

    if date_from:
        query = query.filter(Complaint.created_at >= date_from)
    if date_to:
        query = query.filter(Complaint.created_at <= date_to)
    if ward:
        query = query.filter(Location.ward_or_area.ilike(f"%{ward}%"))
    if category_slug:
        query = query.filter(IssueCategory.slug == category_slug)
    if department_id:
        query = query.filter(Complaint.assigned_department_id == department_id)
    if status:
        query = query.filter(Complaint.status == status)

    complaints = query.all()
    total = len(complaints)
    resolved_list = [c for c in complaints if c.status == "Resolved"]
    pending_list = [c for c in complaints if c.status not in ("Resolved", "Rejected")]
    critical_list = [
        c
        for c in complaints
        if c.current_priority_level == "Critical" and c.status not in ("Resolved", "Rejected")
    ]

    resolution_hours = []
    for c in resolved_list:
        if c.resolved_at and c.created_at:
            r_at = c.resolved_at if c.resolved_at.tzinfo else c.resolved_at.replace(tzinfo=timezone.utc)
            c_at = c.created_at if c.created_at.tzinfo else c.created_at.replace(tzinfo=timezone.utc)
            diff_h = max(0.0, (r_at - c_at).total_seconds() / 3600.0)
            resolution_hours.append(diff_h)

    avg_resolution_hours = (
        round(sum(resolution_hours) / len(resolution_hours), 2) if resolution_hours else 0.0
    )

    # Category distribution
    cat_counts: Dict[str, int] = defaultdict(int)
    for c in complaints:
        cat_counts[c.category.name] += 1
    category_distribution = [
        {"category": k, "count": v}
        for k, v in sorted(cat_counts.items(), key=lambda x: x[1], reverse=True)
    ]

    # Area/Ward distribution
    area_counts: Dict[str, int] = defaultdict(int)
    for c in complaints:
        area = c.location.ward_or_area or c.location.city or "Unspecified"
        area_counts[area] += 1
    area_distribution = [
        {"area": k, "count": v}
        for k, v in sorted(area_counts.items(), key=lambda x: x[1], reverse=True)[:10]
    ]

    # Monthly trends
    monthly_map: Dict[str, Dict[str, int]] = defaultdict(lambda: {"submitted": 0, "resolved": 0})
    for c in complaints:
        month_key = c.created_at.strftime("%Y-%m")
        monthly_map[month_key]["submitted"] += 1
        if c.status == "Resolved":
            monthly_map[month_key]["resolved"] += 1
    monthly_trends = [
        {"month": k, "submitted": v["submitted"], "resolved": v["resolved"]}
        for k, v in sorted(monthly_map.items())
    ]

    # Department performance
    all_depts = {d.id: d.name for d in db.query(Department).all()}
    dept_stats: Dict[str, Dict[str, Any]] = defaultdict(
        lambda: {"total": 0, "resolved": 0, "pending": 0, "hours": []}
    )
    for c in complaints:
        d_name = all_depts.get(c.assigned_department_id, "Unassigned")
        dept_stats[d_name]["total"] += 1
        if c.status == "Resolved":
            dept_stats[d_name]["resolved"] += 1
            if c.resolved_at and c.created_at:
                r_at = c.resolved_at if c.resolved_at.tzinfo else c.resolved_at.replace(tzinfo=timezone.utc)
                c_at = c.created_at if c.created_at.tzinfo else c.created_at.replace(tzinfo=timezone.utc)
                dept_stats[d_name]["hours"].append(max(0.0, (r_at - c_at).total_seconds() / 3600.0))
        elif c.status != "Rejected":
            dept_stats[d_name]["pending"] += 1

    department_performance = []
    for d_name, st in dept_stats.items():
        hrs = st["hours"]
        avg_h = round(sum(hrs) / len(hrs), 2) if hrs else 0.0
        rate = round((st["resolved"] / st["total"]) * 100, 1) if st["total"] else 0.0
        department_performance.append(
            {
                "department": d_name,
                "total": st["total"],
                "resolved": st["resolved"],
                "pending": st["pending"],
                "resolution_rate_pct": rate,
                "avg_resolution_hours": avg_h,
            }
        )

    # Priority & Status distributions
    prio_counts = {"Critical": 0, "High": 0, "Medium": 0, "Low": 0}
    status_counts: Dict[str, int] = defaultdict(int)
    for c in complaints:
        prio_counts[c.current_priority_level] = prio_counts.get(c.current_priority_level, 0) + 1
        status_counts[c.status] += 1

    priority_distribution = [{"level": k, "count": v} for k, v in prio_counts.items()]
    status_distribution = [{"status": k, "count": v} for k, v in status_counts.items()]

    # Duplicate stats from DuplicateRelationship
    complaint_ids = {c.id for c in complaints}
    dup_rels = db.query(DuplicateRelationship).all()
    if complaint_ids:
        filtered_dups = [
            d
            for d in dup_rels
            if d.source_complaint_id in complaint_ids or d.target_complaint_id in complaint_ids
        ]
    else:
        filtered_dups = []

    duplicate_stats = {
        "total_flagged": len(filtered_dups),
        "pending_review": sum(1 for d in filtered_dups if d.review_status == "pending_review"),
        "confirmed": sum(1 for d in filtered_dups if d.review_status == "confirmed_duplicate"),
        "dismissed": sum(1 for d in filtered_dups if d.review_status == "dismissed"),
        "linked_child_complaints": sum(1 for c in complaints if c.parent_complaint_id is not None),
    }

    return {
        "kpis": {
            "total_complaints": total,
            "pending_complaints": len(pending_list),
            "resolved_complaints": len(resolved_list),
            "critical_complaints": len(critical_list),
            "avg_resolution_hours": avg_resolution_hours,
            "resolution_rate_pct": round((len(resolved_list) / total) * 100, 1) if total else 0.0,
        },
        "category_distribution": category_distribution,
        "area_distribution": area_distribution,
        "monthly_trends": monthly_trends,
        "department_performance": department_performance,
        "priority_distribution": priority_distribution,
        "status_distribution": status_distribution,
        "duplicate_stats": duplicate_stats,
    }
