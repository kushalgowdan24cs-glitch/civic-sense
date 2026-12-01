from datetime import datetime
from typing import Literal, Optional
import uuid

from pydantic import BaseModel, Field


class AssignComplaintRequest(BaseModel):
    department_id: int
    assigned_officer_id: Optional[uuid.UUID] = None
    notes: Optional[str] = Field(default=None, max_length=1000)


class StatusUpdateRequest(BaseModel):
    new_status: Literal[
        "Submitted",
        "Under Review",
        "Assigned",
        "In Progress",
        "Resolved",
        "Rejected",
    ]
    remarks: Optional[str] = Field(default=None, max_length=1500)
    internal_notes: Optional[str] = Field(default=None, max_length=1500)


class PriorityOverrideRequest(BaseModel):
    new_score: float = Field(ge=0.0, le=100.0)
    reason: str = Field(min_length=5, max_length=1000)


class DuplicateCandidateOut(BaseModel):
    id: uuid.UUID
    source_complaint_id: uuid.UUID
    source_complaint_code: str
    source_description: str
    source_category_name: str
    source_thumbnail_url: Optional[str] = None
    target_complaint_id: uuid.UUID
    target_complaint_code: str
    target_description: str
    target_category_name: str
    target_thumbnail_url: Optional[str] = None
    distance_meters: float
    category_similarity: float
    image_similarity: Optional[float] = None
    text_similarity: float
    composite_score: float
    review_status: str
    review_notes: Optional[str] = None
    created_at: datetime


class DuplicateReviewRequest(BaseModel):
    decision: Literal["confirmed_duplicate", "dismissed"]
    notes: Optional[str] = Field(default=None, max_length=1000)
