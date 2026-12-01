from datetime import datetime, timezone
import json
from typing import List, Optional
import uuid

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, Request, UploadFile, status
from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.database import get_db
from app.core.rate_limit import limiter
from app.models.complaint import Complaint, ComplaintImage, IssueCategory, Location
from app.models.intelligence import DuplicateRelationship
from app.models.user import User
from app.models.workflow import StatusHistory
from app.schemas.complaint import (
    ALLOWED_SENSITIVITY_ZONES,
    AIPredictionCandidate,
    ComplaintDetailOut,
    ComplaintImageOut,
    ComplaintSummaryOut,
    ImageAnalysisResponse,
    LocationOut,
    MapMarkerOut,
    PriorityAssessmentOut,
    StatusHistoryOut,
)
from app.services.ai_client import analyze_image_with_ai
from app.services.duplicate_engine import detect_potential_duplicates
from app.services.geo import haversine_meters
from app.services.notification_service import notify_complaint_submitted
from app.services.priority_engine import assess_and_persist_priority
from app.services.storage import save_upload_bytes, validate_and_sanitize_image

router = APIRouter(prefix="/complaints", tags=["Complaints"])


def _generate_complaint_code(db: Session) -> str:
    year = datetime.now(timezone.utc).year
    prefix = f"CIV-{year}-"
    existing_codes = (
        db.query(Complaint.complaint_code)
        .filter(Complaint.complaint_code.like(f"{prefix}%"))
        .all()
    )
    max_num = 0
    for (code,) in existing_codes:
        try:
            num = int(code.replace(prefix, ""))
            if num > max_num:
                max_num = num
        except ValueError:
            continue
    return f"{prefix}{max_num + 1:04d}"


def serialize_complaint_summary(db: Session, c: Complaint) -> ComplaintSummaryOut:
    pending_dups = (
        db.query(DuplicateRelationship)
        .filter(
            or_(
                DuplicateRelationship.source_complaint_id == c.id,
                DuplicateRelationship.target_complaint_id == c.id,
            ),
            DuplicateRelationship.review_status == "pending_review",
        )
        .count()
    )
    thumb = c.images[0].file_url if c.images else None
    return ComplaintSummaryOut(
        id=c.id,
        complaint_code=c.complaint_code,
        title=c.title,
        description=c.description,
        category_slug=c.category.slug,
        category_name=c.category.name,
        status=c.status,
        current_severity_score=c.current_severity_score,
        current_priority_score=c.current_priority_score,
        current_priority_level=c.current_priority_level,
        is_priority_overridden=c.is_priority_overridden,
        escalation_eligible=c.escalation_eligible,
        report_count=c.report_count,
        ai_predicted_category_slug=(
            c.ai_predicted_category.slug if c.ai_predicted_category else None
        ),
        ai_confidence=float(c.ai_confidence) if c.ai_confidence is not None else None,
        ai_inference_source=c.ai_inference_source,
        assigned_department_name=c.assigned_department.name if c.assigned_department else None,
        assigned_department_id=c.assigned_department_id,
        parent_complaint_id=c.parent_complaint_id,
        latitude=c.location.latitude,
        longitude=c.location.longitude,
        address=c.location.address,
        ward_or_area=c.location.ward_or_area,
        sensitivity_zone=c.location.sensitivity_zone,
        thumbnail_url=thumb,
        citizen_name=c.citizen.full_name if c.citizen else None,
        pending_duplicates_count=pending_dups,
        created_at=c.created_at,
        updated_at=c.updated_at,
    )


def serialize_complaint_detail(
    db: Session, c: Complaint, include_internal: bool
) -> ComplaintDetailOut:
    summary = serialize_complaint_summary(db, c)
    assessments = [PriorityAssessmentOut.model_validate(a) for a in c.priority_assessments]
    history = [
        StatusHistoryOut(
            id=h.id,
            previous_status=h.previous_status,
            new_status=h.new_status,
            changed_by_name=h.actor.full_name if h.actor else "System",
            changed_by_role=h.actor.role.name if h.actor and h.actor.role else "system",
            remarks=h.remarks,
            internal_notes=h.internal_notes if include_internal else None,
            created_at=h.created_at,
        )
        for h in c.status_history
    ]
    return ComplaintDetailOut(
        **summary.model_dump(),
        citizen_id=c.citizen_id,
        resolution_remarks=c.resolution_remarks,
        resolved_at=c.resolved_at,
        location=LocationOut.model_validate(c.location),
        images=[ComplaintImageOut.model_validate(img) for img in c.images],
        latest_priority_assessment=assessments[0] if assessments else None,
        priority_history=assessments,
        status_history=history,
    )


@router.post("/analyze-image", response_model=ImageAnalysisResponse)
@limiter.limit("30/minute")
async def analyze_image(
    request: Request,
    file: UploadFile = File(...),
    _current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    raw_bytes = await file.read()
    sanitized_bytes, mime_type, ext = validate_and_sanitize_image(raw_bytes)
    storage_key, file_url = save_upload_bytes(sanitized_bytes, ext, subdir="complaints")

    ai_result = await analyze_image_with_ai(
        sanitized_bytes, file.filename or f"upload{ext}", mime_type
    )

    cats = {c.slug: c.name for c in db.query(IssueCategory).all()}
    pred_slug = ai_result.get("predicted_category_slug")
    pred_name = cats.get(pred_slug) if pred_slug else ai_result.get("predicted_category_name")

    candidates = []
    for item in ai_result.get("top_predictions", []):
        slug = item.get("slug")
        if slug:
            candidates.append(
                AIPredictionCandidate(
                    slug=slug,
                    name=cats.get(slug, item.get("name", slug)),
                    confidence=float(item.get("confidence", 0.0)),
                )
            )

    return ImageAnalysisResponse(
        predicted_category_slug=pred_slug,
        predicted_category_name=pred_name,
        confidence=float(ai_result.get("confidence", 0.0)),
        inference_source=ai_result.get("inference_source", "rule_based_fallback"),
        model_version=ai_result.get("model_version", "unknown"),
        is_trained_model=bool(ai_result.get("is_trained_model", False)),
        top_predictions=candidates,
        perceptual_hash=ai_result.get("perceptual_hash"),
        embedding=ai_result.get("embedding"),
        fallback_reason=ai_result.get("fallback_reason"),
        staged_file_url=file_url,
        staged_storage_key=storage_key,
        mime_type=mime_type,
        file_size_bytes=len(sanitized_bytes),
    )


@router.post("", response_model=ComplaintDetailOut, status_code=status.HTTP_201_CREATED)
@limiter.limit("20/minute")
async def create_complaint(
    request: Request,
    category_slug: str = Form(...),
    description: str = Form(..., min_length=10, max_length=3000),
    latitude: float = Form(...),
    longitude: float = Form(...),
    title: Optional[str] = Form(default=None, max_length=200),
    address: Optional[str] = Form(default=None, max_length=500),
    ward_or_area: Optional[str] = Form(default=None, max_length=120),
    city: Optional[str] = Form(default=None, max_length=120),
    postal_code: Optional[str] = Form(default=None, max_length=32),
    sensitivity_zone: str = Form(default="standard"),
    ai_predicted_category_slug: Optional[str] = Form(default=None),
    ai_confidence: Optional[float] = Form(default=None),
    ai_inference_source: str = Form(default="manual"),
    staged_file_url: Optional[str] = Form(default=None),
    staged_storage_key: Optional[str] = Form(default=None),
    staged_mime_type: Optional[str] = Form(default=None),
    staged_file_size: Optional[int] = Form(default=None),
    perceptual_hash: Optional[str] = Form(default=None),
    embedding_json: Optional[str] = Form(default=None),
    file: Optional[UploadFile] = File(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if not (-90.0 <= latitude <= 90.0) or not (-180.0 <= longitude <= 180.0):
        raise HTTPException(status_code=422, detail="Invalid latitude or longitude bounds.")
    if sensitivity_zone not in ALLOWED_SENSITIVITY_ZONES:
        raise HTTPException(status_code=422, detail="Invalid sensitivity_zone.")

    category = db.query(IssueCategory).filter(IssueCategory.slug == category_slug).first()
    if not category:
        raise HTTPException(status_code=422, detail=f"Unknown issue category: {category_slug}")

    ai_cat_id = None
    if ai_predicted_category_slug:
        ai_cat = (
            db.query(IssueCategory).filter(IssueCategory.slug == ai_predicted_category_slug).first()
        )
        if ai_cat:
            ai_cat_id = ai_cat.id

    location = Location(
        latitude=latitude,
        longitude=longitude,
        address=address.strip() if address else None,
        ward_or_area=ward_or_area.strip() if ward_or_area else None,
        city=city.strip() if city else None,
        postal_code=postal_code.strip() if postal_code else None,
        sensitivity_zone=sensitivity_zone,
    )
    db.add(location)
    db.flush()

    complaint_code = _generate_complaint_code(db)
    complaint = Complaint(
        complaint_code=complaint_code,
        citizen_id=current_user.id,
        category_id=category.id,
        ai_predicted_category_id=ai_cat_id,
        ai_confidence=ai_confidence,
        ai_inference_source=ai_inference_source,
        location_id=location.id,
        title=title.strip() if title else f"{category.name} report",
        description=description.strip(),
        status="Submitted",
    )
    db.add(complaint)
    db.flush()

    # Handle image attachment (either newly uploaded file or staged image from /analyze-image)
    if file is not None:
        raw_bytes = await file.read()
        sanitized_bytes, mime_type, ext = validate_and_sanitize_image(raw_bytes)
        storage_key, file_url = save_upload_bytes(sanitized_bytes, ext, subdir="complaints")
        ai_res = await analyze_image_with_ai(sanitized_bytes, file.filename or f"img{ext}", mime_type)
        db.add(
            ComplaintImage(
                complaint_id=complaint.id,
                image_type="before",
                file_url=file_url,
                storage_key=storage_key,
                mime_type=mime_type,
                file_size_bytes=len(sanitized_bytes),
                perceptual_hash=ai_res.get("perceptual_hash"),
                embedding_json=ai_res.get("embedding"),
                uploaded_by=current_user.id,
            )
        )
    elif staged_file_url and staged_storage_key:
        if ".." in staged_storage_key or not staged_storage_key.startswith("complaints/"):
            raise HTTPException(status_code=400, detail="Invalid staged storage key.")
        parsed_emb = None
        if embedding_json:
            try:
                parsed_emb = json.loads(embedding_json)
            except Exception:
                parsed_emb = None
        db.add(
            ComplaintImage(
                complaint_id=complaint.id,
                image_type="before",
                file_url=staged_file_url,
                storage_key=staged_storage_key,
                mime_type=staged_mime_type or "image/jpeg",
                file_size_bytes=staged_file_size or 0,
                perceptual_hash=perceptual_hash,
                embedding_json=parsed_emb,
                uploaded_by=current_user.id,
            )
        )

    db.flush()
    db.refresh(complaint)

    # Initial status timeline entry
    db.add(
        StatusHistory(
            complaint_id=complaint.id,
            previous_status=None,
            new_status="Submitted",
            changed_by=current_user.id,
            remarks="Complaint submitted by citizen.",
        )
    )

    # Run intelligent Priority Engine and Duplicate Detection
    assess_and_persist_priority(db, complaint, respect_override=False)
    detect_potential_duplicates(db, complaint)
    notify_complaint_submitted(db, complaint)

    db.commit()
    db.refresh(complaint)
    include_internal = current_user.role.name in ("officer", "admin")
    return serialize_complaint_detail(db, complaint, include_internal=include_internal)


@router.get("/map", response_model=List[MapMarkerOut])
def get_map_markers(
    category_slug: Optional[str] = Query(default=None),
    status_filter: Optional[str] = Query(default=None, alias="status"),
    priority_level: Optional[str] = Query(default=None),
    lat: Optional[float] = Query(default=None),
    lng: Optional[float] = Query(default=None),
    radius_meters: Optional[float] = Query(default=None, ge=50, le=50000),
    db: Session = Depends(get_db),
):
    query = (
        db.query(Complaint)
        .join(Location, Complaint.location_id == Location.id)
        .join(IssueCategory, Complaint.category_id == IssueCategory.id)
    )
    if category_slug:
        query = query.filter(IssueCategory.slug == category_slug)
    if status_filter:
        query = query.filter(Complaint.status == status_filter)
    if priority_level:
        query = query.filter(Complaint.current_priority_level == priority_level)

    rows = query.order_by(Complaint.current_priority_score.desc()).limit(500).all()
    markers: List[MapMarkerOut] = []
    for c in rows:
        if lat is not None and lng is not None and radius_meters is not None:
            dist = haversine_meters(lat, lng, c.location.latitude, c.location.longitude)
            if dist > radius_meters:
                continue
        markers.append(
            MapMarkerOut(
                id=c.id,
                complaint_code=c.complaint_code,
                title=c.title,
                category_slug=c.category.slug,
                category_name=c.category.name,
                status=c.status,
                priority_score=c.current_priority_score,
                priority_level=c.current_priority_level,
                report_count=c.report_count,
                latitude=c.location.latitude,
                longitude=c.location.longitude,
                address=c.location.address,
                ward_or_area=c.location.ward_or_area,
                thumbnail_url=c.images[0].file_url if c.images else None,
                created_at=c.created_at,
            )
        )
    return markers


@router.get("", response_model=List[ComplaintSummaryOut])
def list_complaints(
    scope: str = Query(default="default"),
    status_filter: Optional[str] = Query(default=None, alias="status"),
    category_slug: Optional[str] = Query(default=None),
    priority_level: Optional[str] = Query(default=None),
    department_id: Optional[int] = Query(default=None),
    ward: Optional[str] = Query(default=None),
    search: Optional[str] = Query(default=None),
    sort_by: str = Query(default="priority"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    query = (
        db.query(Complaint)
        .join(Location, Complaint.location_id == Location.id)
        .join(IssueCategory, Complaint.category_id == IssueCategory.id)
    )

    role_name = current_user.role.name
    if role_name == "citizen" and scope != "public":
        query = query.filter(Complaint.citizen_id == current_user.id)

    if status_filter:
        query = query.filter(Complaint.status == status_filter)
    if category_slug:
        query = query.filter(IssueCategory.slug == category_slug)
    if priority_level:
        query = query.filter(Complaint.current_priority_level == priority_level)
    if department_id:
        query = query.filter(Complaint.assigned_department_id == department_id)
    if ward:
        query = query.filter(Location.ward_or_area.ilike(f"%{ward}%"))
    if search:
        pattern = f"%{search.strip()}%"
        query = query.filter(
            or_(
                Complaint.complaint_code.ilike(pattern),
                Complaint.title.ilike(pattern),
                Complaint.description.ilike(pattern),
                Location.address.ilike(pattern),
            )
        )

    if sort_by == "created_at":
        query = query.order_by(Complaint.created_at.desc())
    else:
        query = query.order_by(
            Complaint.current_priority_score.desc(), Complaint.created_at.desc()
        )

    rows = query.limit(200).all()
    return [serialize_complaint_summary(db, c) for c in rows]


@router.get("/track/{complaint_code}", response_model=ComplaintDetailOut)
def track_complaint_by_code(
    complaint_code: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    complaint = (
        db.query(Complaint)
        .filter(Complaint.complaint_code == complaint_code.strip().upper())
        .first()
    )
    if not complaint:
        raise HTTPException(status_code=404, detail="Complaint code not found.")

    role_name = current_user.role.name
    if role_name == "citizen" and complaint.citizen_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You can only track detailed status for your own complaints.",
        )

    return serialize_complaint_detail(
        db, complaint, include_internal=role_name in ("officer", "admin")
    )


@router.get("/{complaint_id}", response_model=ComplaintDetailOut)
def get_complaint_detail(
    complaint_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    complaint = db.query(Complaint).filter(Complaint.id == complaint_id).first()
    if not complaint:
        raise HTTPException(status_code=404, detail="Complaint not found.")

    include_internal = current_user.role.name in ("officer", "admin")
    return serialize_complaint_detail(db, complaint, include_internal=include_internal)
