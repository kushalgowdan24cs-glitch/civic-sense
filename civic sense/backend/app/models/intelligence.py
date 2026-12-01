from datetime import datetime
import uuid

from sqlalchemy import (
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    JSON,
    String,
    Text,
    UniqueConstraint,
    Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.user import utcnow


class DuplicateRelationship(Base):
    __tablename__ = "duplicate_relationships"
    __table_args__ = (
        UniqueConstraint("source_complaint_id", "target_complaint_id", name="uq_dup_source_target"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    source_complaint_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("complaints.id", ondelete="CASCADE"), index=True, nullable=False
    )
    target_complaint_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("complaints.id", ondelete="CASCADE"), index=True, nullable=False
    )
    distance_meters: Mapped[float] = mapped_column(Float, nullable=False)
    category_similarity: Mapped[float] = mapped_column(Float, nullable=False)
    image_similarity: Mapped[float | None] = mapped_column(Float, nullable=True)
    text_similarity: Mapped[float] = mapped_column(Float, nullable=False)
    composite_score: Mapped[float] = mapped_column(Float, nullable=False)
    review_status: Mapped[str] = mapped_column(
        String(24), default="pending_review", index=True, nullable=False
    )
    reviewed_by: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    review_notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    source_complaint = relationship("Complaint", foreign_keys=[source_complaint_id], lazy="joined")
    target_complaint = relationship("Complaint", foreign_keys=[target_complaint_id], lazy="joined")


class PriorityConfig(Base):
    __tablename__ = "priority_configs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    weight_severity: Mapped[float] = mapped_column(Float, default=0.30, nullable=False)
    weight_frequency: Mapped[float] = mapped_column(Float, default=0.20, nullable=False)
    weight_safety: Mapped[float] = mapped_column(Float, default=0.25, nullable=False)
    weight_age: Mapped[float] = mapped_column(Float, default=0.10, nullable=False)
    weight_location: Mapped[float] = mapped_column(Float, default=0.15, nullable=False)
    threshold_critical: Mapped[float] = mapped_column(Float, default=80.0, nullable=False)
    threshold_high: Mapped[float] = mapped_column(Float, default=60.0, nullable=False)
    threshold_medium: Mapped[float] = mapped_column(Float, default=40.0, nullable=False)
    duplicate_radius_meters: Mapped[int] = mapped_column(Integer, default=250, nullable=False)
    duplicate_score_threshold: Mapped[float] = mapped_column(Float, default=0.60, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    updated_by: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False
    )


class PriorityAssessment(Base):
    __tablename__ = "priority_assessments"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    complaint_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("complaints.id", ondelete="CASCADE"), index=True, nullable=False
    )
    config_id: Mapped[int | None] = mapped_column(ForeignKey("priority_configs.id"), nullable=True)
    severity_score: Mapped[float] = mapped_column(Float, nullable=False)
    frequency_score: Mapped[float] = mapped_column(Float, nullable=False)
    safety_score: Mapped[float] = mapped_column(Float, nullable=False)
    age_score: Mapped[float] = mapped_column(Float, nullable=False)
    location_score: Mapped[float] = mapped_column(Float, nullable=False)
    final_score: Mapped[float] = mapped_column(Float, nullable=False)
    priority_level: Mapped[str] = mapped_column(String(16), nullable=False)
    explanation_json: Mapped[dict] = mapped_column(JSON, nullable=False)
    is_manual_override: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    override_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    assessed_by: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    complaint = relationship("Complaint", back_populates="priority_assessments")
