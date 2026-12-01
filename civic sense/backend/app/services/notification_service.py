from typing import Optional
import uuid

from sqlalchemy.orm import Session

from app.models.complaint import Complaint
from app.models.user import Role, User
from app.models.workflow import Notification


def create_notification(
    db: Session,
    user_id: uuid.UUID,
    event_type: str,
    title: str,
    message: str,
    complaint_id: Optional[uuid.UUID] = None,
) -> Notification:
    notif = Notification(
        user_id=user_id,
        complaint_id=complaint_id,
        event_type=event_type,
        title=title,
        message=message,
    )
    db.add(notif)
    db.flush()
    return notif


def notify_complaint_submitted(db: Session, complaint: Complaint) -> None:
    create_notification(
        db=db,
        user_id=complaint.citizen_id,
        complaint_id=complaint.id,
        event_type="complaint_submitted",
        title=f"Complaint {complaint.complaint_code} Submitted",
        message=(
            f"Your {complaint.category.name} report has been received with "
            f"{complaint.current_priority_level} priority ({complaint.current_priority_score:.0f}/100)."
        ),
    )

    if complaint.current_priority_level in ("Critical", "High"):
        officers = (
            db.query(User)
            .join(Role, User.role_id == Role.id)
            .filter(Role.name.in_(["officer", "admin"]), User.is_active.is_(True))
            .all()
        )
        for officer in officers:
            create_notification(
                db=db,
                user_id=officer.id,
                complaint_id=complaint.id,
                event_type="high_priority_alert",
                title=f"{complaint.current_priority_level} Alert: {complaint.complaint_code}",
                message=(
                    f"New {complaint.current_priority_level.lower()} priority "
                    f"{complaint.category.name} issue reported at "
                    f"{complaint.location.ward_or_area or complaint.location.address or 'pinned location'}."
                ),
            )


def notify_status_updated(
    db: Session,
    complaint: Complaint,
    new_status: str,
    remarks: Optional[str] = None,
) -> None:
    event_type = "complaint_resolved" if new_status == "Resolved" else "status_updated"
    title = (
        f"Complaint {complaint.complaint_code} Resolved"
        if new_status == "Resolved"
        else f"Status Update: {complaint.complaint_code} is now {new_status}"
    )
    msg = f"Your complaint status changed to {new_status}."
    if remarks:
        msg += f" Remarks: {remarks}"

    create_notification(
        db=db,
        user_id=complaint.citizen_id,
        complaint_id=complaint.id,
        event_type=event_type,
        title=title,
        message=msg,
    )


def notify_department_assigned(db: Session, complaint: Complaint, department_name: str) -> None:
    create_notification(
        db=db,
        user_id=complaint.citizen_id,
        complaint_id=complaint.id,
        event_type="department_assigned",
        title=f"Assigned: {complaint.complaint_code}",
        message=f"Your complaint has been assigned to the {department_name}.",
    )
