from datetime import datetime
from typing import List, Optional
import uuid

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.api.deps import require_roles
from app.api.v1.auth import serialize_user
from app.core.database import get_db
from app.models.user import Department, Role, User
from app.models.workflow import AuditLog
from app.schemas.admin import (
    AdminUserUpdateRequest,
    AnalyticsResponse,
    AuditLogOut,
    PriorityConfigOut,
    PriorityConfigUpdateRequest,
)
from app.schemas.auth import UserOut
from app.services.analytics_service import compute_analytics
from app.services.priority_engine import get_active_priority_config

router = APIRouter(prefix="/admin", tags=["Administrator"])


@router.get("/analytics", response_model=AnalyticsResponse)
def get_analytics(
    date_from: Optional[datetime] = Query(default=None),
    date_to: Optional[datetime] = Query(default=None),
    ward: Optional[str] = Query(default=None),
    category_slug: Optional[str] = Query(default=None),
    department_id: Optional[int] = Query(default=None),
    status: Optional[str] = Query(default=None),
    _current_user: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
):
    data = compute_analytics(
        db=db,
        date_from=date_from,
        date_to=date_to,
        ward=ward,
        category_slug=category_slug,
        department_id=department_id,
        status=status,
    )
    return AnalyticsResponse(**data)


@router.get("/priority-config", response_model=PriorityConfigOut)
def get_priority_config(
    _current_user: User = Depends(require_roles("admin", "officer")),
    db: Session = Depends(get_db),
):
    cfg = get_active_priority_config(db)
    return PriorityConfigOut(
        id=cfg.id,
        name=cfg.name,
        weight_severity=cfg.weight_severity,
        weight_frequency=cfg.weight_frequency,
        weight_safety=cfg.weight_safety,
        weight_age=cfg.weight_age,
        weight_location=cfg.weight_location,
        threshold_critical=cfg.threshold_critical,
        threshold_high=cfg.threshold_high,
        threshold_medium=cfg.threshold_medium,
        duplicate_radius_meters=cfg.duplicate_radius_meters,
        duplicate_score_threshold=cfg.duplicate_score_threshold,
        updated_at=cfg.updated_at,
    )


@router.put("/priority-config", response_model=PriorityConfigOut)
def update_priority_config(
    payload: PriorityConfigUpdateRequest,
    current_user: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
):
    cfg = get_active_priority_config(db)
    before = {
        "weight_severity": cfg.weight_severity,
        "weight_frequency": cfg.weight_frequency,
        "weight_safety": cfg.weight_safety,
        "weight_age": cfg.weight_age,
        "weight_location": cfg.weight_location,
        "threshold_critical": cfg.threshold_critical,
        "threshold_high": cfg.threshold_high,
        "threshold_medium": cfg.threshold_medium,
        "duplicate_radius_meters": cfg.duplicate_radius_meters,
        "duplicate_score_threshold": cfg.duplicate_score_threshold,
    }

    for field, value in payload.model_dump().items():
        setattr(cfg, field, value)
    cfg.updated_by = current_user.id

    db.add(
        AuditLog(
            actor_id=current_user.id,
            action="PRIORITY_CONFIG_UPDATED",
            entity_type="priority_config",
            entity_id=str(cfg.id),
            before_state=before,
            after_state=payload.model_dump(),
        )
    )
    db.commit()
    db.refresh(cfg)
    return PriorityConfigOut(
        id=cfg.id,
        name=cfg.name,
        weight_severity=cfg.weight_severity,
        weight_frequency=cfg.weight_frequency,
        weight_safety=cfg.weight_safety,
        weight_age=cfg.weight_age,
        weight_location=cfg.weight_location,
        threshold_critical=cfg.threshold_critical,
        threshold_high=cfg.threshold_high,
        threshold_medium=cfg.threshold_medium,
        duplicate_radius_meters=cfg.duplicate_radius_meters,
        duplicate_score_threshold=cfg.duplicate_score_threshold,
        updated_at=cfg.updated_at,
    )


@router.get("/users", response_model=List[UserOut])
def list_users(
    _current_user: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
):
    users = db.query(User).order_by(User.created_at.desc()).all()
    return [serialize_user(u) for u in users]


@router.patch("/users/{user_id}", response_model=UserOut)
def update_user(
    user_id: uuid.UUID,
    payload: AdminUserUpdateRequest,
    current_user: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found.")

    before = {
        "role": user.role.name,
        "department_id": user.department_id,
        "is_active": user.is_active,
    }

    if payload.role_name is not None:
        role = db.query(Role).filter(Role.name == payload.role_name).first()
        if not role:
            raise HTTPException(status_code=422, detail="Invalid role name.")
        user.role_id = role.id

    if payload.department_id is not None:
        dept = db.query(Department).filter(Department.id == payload.department_id).first()
        if not dept:
            raise HTTPException(status_code=404, detail="Department not found.")
        user.department_id = dept.id

    if payload.is_active is not None:
        user.is_active = payload.is_active

    db.flush()
    db.refresh(user)
    db.add(
        AuditLog(
            actor_id=current_user.id,
            action="USER_UPDATED",
            entity_type="user",
            entity_id=str(user.id),
            before_state=before,
            after_state={
                "role": user.role.name,
                "department_id": user.department_id,
                "is_active": user.is_active,
            },
        )
    )
    db.commit()
    db.refresh(user)
    return serialize_user(user)


@router.get("/audit-logs", response_model=List[AuditLogOut])
def list_audit_logs(
    limit: int = Query(default=100, ge=1, le=500),
    _current_user: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
):
    logs = db.query(AuditLog).order_by(AuditLog.created_at.desc()).limit(limit).all()
    return [
        AuditLogOut(
            id=log.id,
            actor_email=log.actor.email if log.actor else None,
            actor_name=log.actor.full_name if log.actor else "System",
            action=log.action,
            entity_type=log.entity_type,
            entity_id=log.entity_id,
            before_state=log.before_state,
            after_state=log.after_state,
            reason=log.reason,
            created_at=log.created_at,
        )
        for log in logs
    ]
