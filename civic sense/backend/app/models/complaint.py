from datetime import datetime
import uuid

from sqlalchemy import (
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    JSON,
    Numeric,
    String,
    Text,
    Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.user import utcnow


class IssueCategory(Base):
    __tablename__ = "issue_categories"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    slug: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    default_department_id: Mapped[int | None] = mapped_column(
        ForeignKey("departments.id"), nullable=True
    )
    base_severity_score: Mapped[float] = mapped_column(Float, default=50.0, nullable=False)
    safety_risk_weight: Mapped[float] = mapped_column(Float, default=50.0, nullable=False)

    default_department = relationship("Department", lazy="joined")


class Location(Base):
    __tablename__ = "locations"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    latitude: Mapped[float] = mapped_column(Float, nullable=False, index=True)
    longitude: Mapped[float] = mapped_column(Float, nullable=False, index=True)
    address: Mapped[str | None] = mapped_column(String(500), nullable=True)
    ward_or_area: Mapped[str | None] = mapped_column(String(120), index=True, nullable=True)
    city: Mapped[str | None] = mapped_column(String(120), nullable=True)
    postal_code: Mapped[str | None] = mapped_column(String(32), nullable=True)
    sensitivity_zone: Mapped[str] = mapped_column(String(64), default="standard", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)


class Complaint(Base):
    __tablename__ = "complaints"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    complaint_code: Mapped[str] = mapped_column(String(32), unique=True, index=True, nullable=False)
    citizen_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id"), index=True, nullable=False
    )
    category_id: Mapped[int] = mapped_column(
        ForeignKey("issue_categories.id"), index=True, nullable=False
    )
    ai_predicted_category_id: Mapped[int | None] = mapped_column(
        ForeignKey("issue_categories.id"), nullable=True
    )
    ai_confidence: Mapped[float | None] = mapped_column(Numeric(5, 4), nullable=True)
    ai_inference_source: Mapped[str] = mapped_column(String(32), default="manual", nullable=False)
    location_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("locations.id"), unique=True, nullable=False
    )
    title: Mapped[str | None] = mapped_column(String(200), nullable=True)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(String(32), default="Submitted", index=True, nullable=False)
    assigned_department_id: Mapped[int | None] = mapped_column(
        ForeignKey("departments.id"), index=True, nullable=True
    )
    parent_complaint_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("complaints.id"), index=True, nullable=True
    )
    report_count: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    current_severity_score: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    current_priority_score: Mapped[float] = mapped_column(
        Float, default=0.0, index=True, nullable=False
    )
    current_priority_level: Mapped[str] = mapped_column(
        String(16), default="Low", index=True, nullable=False
    )
    is_priority_overridden: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    escalation_eligible: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    resolution_remarks: Mapped[str | None] = mapped_column(Text, nullable=True)
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, index=True, nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False
    )

    citizen = relationship("User", foreign_keys=[citizen_id], lazy="joined")
    category = relationship("IssueCategory", foreign_keys=[category_id], lazy="joined")
    ai_predicted_category = relationship(
        "IssueCategory", foreign_keys=[ai_predicted_category_id], lazy="joined"
    )
    location = relationship("Location", lazy="joined")
    assigned_department = relationship("Department", lazy="joined")
    images: Mapped[list["ComplaintImage"]] = relationship(
        back_populates="complaint", cascade="all, delete-orphan", order_by="ComplaintImage.created_at"
    )
    priority_assessments = relationship(
        "PriorityAssessment",
        back_populates="complaint",
        cascade="all, delete-orphan",
        order_by="PriorityAssessment.created_at.desc()",
    )
    status_history = relationship(
        "StatusHistory",
        back_populates="complaint",
        cascade="all, delete-orphan",
        order_by="StatusHistory.created_at.asc()",
    )
    assignments = relationship(
        "ComplaintAssignment",
        back_populates="complaint",
        cascade="all, delete-orphan",
        order_by="ComplaintAssignment.assigned_at.desc()",
    )


class ComplaintImage(Base):
    __tablename__ = "complaint_images"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    complaint_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("complaints.id", ondelete="CASCADE"), index=True, nullable=False
    )
    image_type: Mapped[str] = mapped_column(String(16), default="before", nullable=False)
    file_url: Mapped[str] = mapped_column(String(500), nullable=False)
    storage_key: Mapped[str] = mapped_column(String(255), nullable=False)
    mime_type: Mapped[str] = mapped_column(String(64), nullable=False)
    file_size_bytes: Mapped[int] = mapped_column(Integer, nullable=False)
    perceptual_hash: Mapped[str | None] = mapped_column(String(64), index=True, nullable=True)
    embedding_json: Mapped[list[float] | None] = mapped_column(JSON, nullable=True)
    uploaded_by: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id"), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    complaint: Mapped["Complaint"] = relationship(back_populates="images")
