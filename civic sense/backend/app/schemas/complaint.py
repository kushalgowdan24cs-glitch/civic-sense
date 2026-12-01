from datetime import datetime
from typing import Any, Dict, List, Optional
import uuid

from pydantic import BaseModel, ConfigDict, Field


ALLOWED_SENSITIVITY_ZONES = {
    "standard",
    "school_zone",
    "hospital_zone",
    "major_arterial",
    "industrial",
}

ALLOWED_STATUSES = [
    "Submitted",
    "Under Review",
    "Assigned",
    "In Progress",
    "Resolved",
    "Rejected",
]


class CategoryOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    slug: str
    name: str
    description: Optional[str] = None
    default_department_id: Optional[int] = None
    base_severity_score: float
    safety_risk_weight: float


class DepartmentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    code: str
    name: str
    description: Optional[str] = None
    contact_email: Optional[str] = None
    is_active: bool


class AIPredictionCandidate(BaseModel):
    slug: str
    name: str
    confidence: float


class ImageAnalysisResponse(BaseModel):
    predicted_category_slug: Optional[str] = None
    predicted_category_name: Optional[str] = None
    confidence: float = 0.0
    inference_source: str
    model_version: str
    is_trained_model: bool = False
    top_predictions: List[AIPredictionCandidate] = []
    perceptual_hash: Optional[str] = None
    embedding: Optional[List[float]] = None
    fallback_reason: Optional[str] = None
    staged_file_url: Optional[str] = None
    staged_storage_key: Optional[str] = None
    mime_type: Optional[str] = None
    file_size_bytes: Optional[int] = None


class LocationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    latitude: float
    longitude: float
    address: Optional[str] = None
    ward_or_area: Optional[str] = None
    city: Optional[str] = None
    postal_code: Optional[str] = None
    sensitivity_zone: str


class ComplaintImageOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    image_type: str
    file_url: str
    mime_type: str
    file_size_bytes: int
    perceptual_hash: Optional[str] = None
    created_at: datetime


class PriorityAssessmentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    severity_score: float
    frequency_score: float
    safety_score: float
    age_score: float
    location_score: float
    final_score: float
    priority_level: str
    explanation_json: Dict[str, Any]
    is_manual_override: bool
    override_reason: Optional[str] = None
    created_at: datetime


class StatusHistoryOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    previous_status: Optional[str] = None
    new_status: str
    changed_by_name: str
    changed_by_role: str
    remarks: Optional[str] = None
    internal_notes: Optional[str] = None
    created_at: datetime


class ComplaintSummaryOut(BaseModel):
    id: uuid.UUID
    complaint_code: str
    title: Optional[str] = None
    description: str
    category_slug: str
    category_name: str
    status: str
    current_severity_score: float
    current_priority_score: float
    current_priority_level: str
    is_priority_overridden: bool
    escalation_eligible: bool
    report_count: int
    ai_predicted_category_slug: Optional[str] = None
    ai_confidence: Optional[float] = None
    ai_inference_source: str
    assigned_department_name: Optional[str] = None
    assigned_department_id: Optional[int] = None
    parent_complaint_id: Optional[uuid.UUID] = None
    latitude: float
    longitude: float
    address: Optional[str] = None
    ward_or_area: Optional[str] = None
    sensitivity_zone: str
    thumbnail_url: Optional[str] = None
    citizen_name: Optional[str] = None
    pending_duplicates_count: int = 0
    created_at: datetime
    updated_at: datetime


class ComplaintDetailOut(ComplaintSummaryOut):
    citizen_id: uuid.UUID
    resolution_remarks: Optional[str] = None
    resolved_at: Optional[datetime] = None
    location: LocationOut
    images: List[ComplaintImageOut] = []
    latest_priority_assessment: Optional[PriorityAssessmentOut] = None
    priority_history: List[PriorityAssessmentOut] = []
    status_history: List[StatusHistoryOut] = []


class MapMarkerOut(BaseModel):
    id: uuid.UUID
    complaint_code: str
    title: Optional[str] = None
    category_slug: str
    category_name: str
    status: str
    priority_score: float
    priority_level: str
    report_count: int
    latitude: float
    longitude: float
    address: Optional[str] = None
    ward_or_area: Optional[str] = None
    thumbnail_url: Optional[str] = None
    created_at: datetime
