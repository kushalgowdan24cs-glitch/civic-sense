from datetime import datetime
from typing import Any, Dict, List, Optional
import uuid

from pydantic import BaseModel, Field, model_validator


class PriorityConfigOut(BaseModel):
    id: int
    name: str
    weight_severity: float
    weight_frequency: float
    weight_safety: float
    weight_age: float
    weight_location: float
    threshold_critical: float
    threshold_high: float
    threshold_medium: float
    duplicate_radius_meters: int
    duplicate_score_threshold: float
    updated_at: datetime


class PriorityConfigUpdateRequest(BaseModel):
    weight_severity: float = Field(ge=0.0, le=1.0)
    weight_frequency: float = Field(ge=0.0, le=1.0)
    weight_safety: float = Field(ge=0.0, le=1.0)
    weight_age: float = Field(ge=0.0, le=1.0)
    weight_location: float = Field(ge=0.0, le=1.0)
    threshold_critical: float = Field(ge=50.0, le=99.0)
    threshold_high: float = Field(ge=30.0, le=90.0)
    threshold_medium: float = Field(ge=10.0, le=70.0)
    duplicate_radius_meters: int = Field(ge=25, le=5000)
    duplicate_score_threshold: float = Field(ge=0.2, le=0.99)

    @model_validator(mode="after")
    def validate_weights_and_thresholds(self):
        total = (
            self.weight_severity
            + self.weight_frequency
            + self.weight_safety
            + self.weight_age
            + self.weight_location
        )
        if abs(total - 1.0) > 0.01:
            raise ValueError(f"Priority weights must sum to 1.0 (got {total:.3f})")
        if not (self.threshold_critical > self.threshold_high > self.threshold_medium):
            raise ValueError("Thresholds must satisfy critical > high > medium")
        return self


class AdminUserUpdateRequest(BaseModel):
    role_name: Optional[str] = None
    department_id: Optional[int] = None
    is_active: Optional[bool] = None


class AuditLogOut(BaseModel):
    id: uuid.UUID
    actor_email: Optional[str] = None
    actor_name: Optional[str] = None
    action: str
    entity_type: str
    entity_id: str
    before_state: Optional[Dict[str, Any]] = None
    after_state: Optional[Dict[str, Any]] = None
    reason: Optional[str] = None
    created_at: datetime


class AnalyticsResponse(BaseModel):
    kpis: Dict[str, Any]
    category_distribution: List[Dict[str, Any]]
    area_distribution: List[Dict[str, Any]]
    monthly_trends: List[Dict[str, Any]]
    department_performance: List[Dict[str, Any]]
    priority_distribution: List[Dict[str, Any]]
    status_distribution: List[Dict[str, Any]]
    duplicate_stats: Dict[str, Any]
