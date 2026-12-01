from datetime import datetime, timezone
from typing import List, Optional
import uuid

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile
from sqlalchemy.orm import Session

from app.api.deps import require_roles
from app.api.v1.complaints import serialize_complaint_detail
from app.core.database import get_db
from app.models.complaint import Complaint, ComplaintImage
from app.models.intelligence import DuplicateRelationship
from app.models.user import Department, User
from app.models.workflow import AuditLog, ComplaintAssignment, StatusHistory
from app.schemas.complaint import ComplaintDetailOut, ComplaintImageOut
from app.schemas.officer import (
    AssignComplaintRequest,
    DuplicateCandidateOut,
    DuplicateReviewRequest,
    PriorityOverrideRequest,
    StatusUpdateRequest,
)
from app.services.duplicate_engine import review_duplicate_relationship
from app.services.notification_service import notify_department_assigned, notify_status_updated
from app.services.priority_engine import override_complaint_priority
from app.services.storage import save_upload_bytes, validate_and_sanitize_image

router = APIRouter(tags=["Municipal Officer"])


@router.post("/complaints/{complaint_id}/assign", response_model=ComplaintDetailOut)
def assign_complaint(
    complaint_id: uuid.UUID,
    payload: AssignComplaintRequest,
    current_user: User = Depends(require_roles("officer", "admin")),
    db: Session = Depends(get_db),
):
    complaint = db.query(Complaint).filter(Complaint.id == complaint_id).first()
    if not complaint:
        raise HTTPException(status_code=404, detail="Complaint not found.")

    dept = db.query(Department).filter(Department.id == payload.department_id).first()
    if not dept or not dept.is_active:
        raise HTTPException(status_code=404, detail="Active department not found.")

    previous_dept = complaint.assigned_department_id
    previous_status = complaint.status
    complaint.assigned_department_id = dept.id

    if complaint.status in ("Submitted", "Under Review"):
        complaint.status = "Assigned"
        db.add(
            StatusHistory(
                complaint_id=complaint.id,
                previous_status=previous_status,
                new_status="Assigned",
                changed_by=current_user.id,
                remarks=f"Assigned to {dept.name}.",
                internal_notes=payload.notes,
            )
        )

    db.add(
        ComplaintAssignment(
            complaint_id=complaint.id,
            department_id=dept.id,
            assigned_by=current_user.id,
            assigned_officer_id=payload.assigned_officer_id,
            notes=payload.notes,
        )
    )
    db.add(
        AuditLog(
            actor_id=current_user.id,
            action="COMPLAINT_ASSIGNED",
            entity_type="complaint",
            entity_id=str(complaint.id),
            before_state={"department_id": previous_dept, "status": previous_status},
            after_state={"department_id": dept.id, "status": complaint.status},
            reason=payload.notes,
        )
    )

    notify_department_assigned(db, complaint, dept.name)
    db.commit()
    db.refresh(complaint)
    return serialize_complaint_detail(db, complaint, include_internal=True)


@router.patch("/complaints/{complaint_id}/status", response_model=ComplaintDetailOut)
def update_complaint_status(
    complaint_id: uuid.UUID,
    payload: StatusUpdateRequest,
    current_user: User = Depends(require_roles("officer", "admin")),
    db: Session = Depends(get_db),
):
    complaint = db.query(Complaint).filter(Complaint.id == complaint_id).first()
    if not complaint:
        raise HTTPException(status_code=404, detail="Complaint not found.")

    previous_status = complaint.status
    complaint.status = payload.new_status
    if payload.new_status == "Resolved":
        complaint.resolved_at = datetime.now(timezone.utc)
        if payload.remarks:
            complaint.resolution_remarks = payload.remarks
    elif payload.remarks and payload.new_status == "Rejected":
        complaint.resolution_remarks = payload.remarks

    db.add(
        StatusHistory(
            complaint_id=complaint.id,
            previous_status=previous_status,
            new_status=payload.new_status,
            changed_by=current_user.id,
            remarks=payload.remarks,
            internal_notes=payload.internal_notes,
        )
    )
    db.add(
        AuditLog(
            actor_id=current_user.id,
            action="STATUS_UPDATED",
            entity_type="complaint",
            entity_id=str(complaint.id),
            before_state={"status": previous_status},
            after_state={"status": payload.new_status},
            reason=payload.remarks,
        )
    )

    notify_status_updated(db, complaint, payload.new_status, payload.remarks)
    db.commit()
    db.refresh(complaint)
    return serialize_complaint_detail(db, complaint, include_internal=True)


@router.post("/complaints/{complaint_id}/after-image", response_model=ComplaintImageOut)
async def upload_resolution_image(
    complaint_id: uuid.UUID,
    file: UploadFile = File(...),
    current_user: User = Depends(require_roles("officer", "admin")),
    db: Session = Depends(get_db),
):
    complaint = db.query(Complaint).filter(Complaint.id == complaint_id).first()
    if not complaint:
        raise HTTPException(status_code=404, detail="Complaint not found.")

    raw_bytes = await file.read()
    sanitized_bytes, mime_type, ext = validate_and_sanitize_image(raw_bytes)
    storage_key, file_url = save_upload_bytes(sanitized_bytes, ext, subdir="resolutions")

    img = ComplaintImage(
        complaint_id=complaint.id,
        image_type="after",
        file_url=file_url,
        storage_key=storage_key,
        mime_type=mime_type,
        file_size_bytes=len(sanitized_bytes),
        uploaded_by=current_user.id,
    )
    db.add(img)
    db.commit()
    db.refresh(img)
    return ComplaintImageOut.model_validate(img)


@router.post("/complaints/{complaint_id}/priority-override", response_model=ComplaintDetailOut)
def manual_priority_override(
    complaint_id: uuid.UUID,
    payload: PriorityOverrideRequest,
    current_user: User = Depends(require_roles("officer", "admin")),
    db: Session = Depends(get_db),
):
    complaint = db.query(Complaint).filter(Complaint.id == complaint_id).first()
    if not complaint:
        raise HTTPException(status_code=404, detail="Complaint not found.")

    override_complaint_priority(
        db=db,
        complaint=complaint,
        new_score=payload.new_score,
        reason=payload.reason.strip(),
        actor_id=current_user.id,
    )
    db.commit()
    db.refresh(complaint)
    return serialize_complaint_detail(db, complaint, include_internal=True)


@router.get("/duplicates", response_model=List[DuplicateCandidateOut])
def list_duplicate_candidates(
    review_status: Optional[str] = Query(default="pending_review"),
    _current_user: User = Depends(require_roles("officer", "admin")),
    db: Session = Depends(get_db),
):
    query = db.query(DuplicateRelationship)
    if review_status and review_status != "all":
        query = query.filter(DuplicateRelationship.review_status == review_status)

    rels = query.order_by(DuplicateRelationship.composite_score.desc()).limit(100).all()
    results: List[DuplicateCandidateOut] = []
    for r in rels:
        src = r.source_complaint
        tgt = r.target_complaint
        results.append(
            DuplicateCandidateOut(
                id=r.id,
                source_complaint_id=src.id,
                source_complaint_code=src.complaint_code,
                source_description=src.description,
                source_category_name=src.category.name,
                source_thumbnail_url=src.images[0].file_url if src.images else None,
                target_complaint_id=tgt.id,
                target_complaint_code=tgt.complaint_code,
                target_description=tgt.description,
                target_category_name=tgt.category.name,
                target_thumbnail_url=tgt.images[0].file_url if tgt.images else None,
                distance_meters=r.distance_meters,
                category_similarity=r.category_similarity,
                image_similarity=r.image_similarity,
                text_similarity=r.text_similarity,
                composite_score=r.composite_score,
                review_status=r.review_status,
                review_notes=r.review_notes,
                created_at=r.created_at,
            )
        )
    return results


@router.post("/duplicates/{relationship_id}/review", response_model=DuplicateCandidateOut)
def review_duplicate(
    relationship_id: uuid.UUID,
    payload: DuplicateReviewRequest,
    current_user: User = Depends(require_roles("officer", "admin")),
    db: Session = Depends(get_db),
):
    rel = (
        db.query(DuplicateRelationship)
        .filter(DuplicateRelationship.id == relationship_id)
        .first()
    )
    if not rel:
        raise HTTPException(status_code=404, detail="Duplicate relationship not found.")

    review_duplicate_relationship(
        db=db,
        rel=rel,
        decision=payload.decision,
        reviewer_id=current_user.id,
        notes=payload.notes,
    )
    db.commit()
    db.refresh(rel)

    src = rel.source_complaint
    tgt = rel.target_complaint
    return DuplicateCandidateOut(
        id=rel.id,
        source_complaint_id=src.id,
        source_complaint_code=src.complaint_code,
        source_description=src.description,
        source_category_name=src.category.name,
        source_thumbnail_url=src.images[0].file_url if src.images else None,
        target_complaint_id=tgt.id,
        target_complaint_code=tgt.complaint_code,
        target_description=tgt.description,
        target_category_name=tgt.category.name,
        target_thumbnail_url=tgt.images[0].file_url if tgt.images else None,
        distance_meters=rel.distance_meters,
        category_similarity=rel.category_similarity,
        image_similarity=rel.image_similarity,
        text_similarity=rel.text_similarity,
        composite_score=rel.composite_score,
        review_status=rel.review_status,
        review_notes=rel.review_notes,
        created_at=rel.created_at,
    )
