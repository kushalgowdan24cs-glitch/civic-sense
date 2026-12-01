from datetime import datetime, timezone
import math
from typing import Any, Dict, Tuple
import uuid

from sqlalchemy.orm import Session

from app.models.complaint import Complaint, IssueCategory, Location
from app.models.intelligence import PriorityAssessment, PriorityConfig
from app.models.workflow import AuditLog

SEVERITY_KEYWORDS = {
    "collapsed": 25.0,
    "sinkhole": 28.0,
    "major": 15.0,
    "severe": 18.0,
    "huge": 12.0,
    "deep": 15.0,
    "burst": 22.0,
    "flooding": 22.0,
    "submerged": 24.0,
    "overflowing": 16.0,
    "blocked": 14.0,
    "broken": 12.0,
    "urgent": 14.0,
    "emergency": 25.0,
    "accident": 20.0,
}

SAFETY_KEYWORDS = {
    "live wire": 35.0,
    "electric": 28.0,
    "electrocution": 40.0,
    "sparking": 32.0,
    "open manhole": 35.0,
    "manhole": 24.0,
    "school": 18.0,
    "hospital": 20.0,
    "ambulance": 22.0,
    "child": 18.0,
    "children": 18.0,
    "collapse": 30.0,
    "collapsed": 30.0,
    "deep water": 25.0,
    "darkness": 16.0,
    "pitch dark": 20.0,
    "traffic accident": 28.0,
    "hazard": 20.0,
    "danger": 22.0,
    "gas": 30.0,
    "sewage": 16.0,
    "contamination": 24.0,
}

LOCATION_ZONE_SCORES = {
    "hospital_zone": 95.0,
    "school_zone": 90.0,
    "major_arterial": 75.0,
    "industrial": 60.0,
    "standard": 40.0,
}


def get_active_priority_config(db: Session) -> PriorityConfig:
    config = db.query(PriorityConfig).filter(PriorityConfig.is_active.is_(True)).first()
    if not config:
        config = PriorityConfig(name="default", is_active=True)
        db.add(config)
        db.flush()
    return config


def classify_priority_level(score: float, config: PriorityConfig) -> str:
    if score >= config.threshold_critical:
        return "Critical"
    if score >= config.threshold_high:
        return "High"
    if score >= config.threshold_medium:
        return "Medium"
    return "Low"


def _clamp_100(val: float) -> float:
    return round(max(0.0, min(100.0, val)), 2)


def compute_priority_factors(
    category: IssueCategory,
    location: Location,
    description: str,
    report_count: int,
    created_at: datetime,
    config: PriorityConfig,
    now: datetime | None = None,
) -> Tuple[Dict[str, float], Dict[str, Any], bool]:
    """Compute normalized [0..100] priority factors independently of AI confidence."""
    text = (description or "").lower()
    now_dt = now or datetime.now(timezone.utc)
    if created_at.tzinfo is None:
        created_at = created_at.replace(tzinfo=timezone.utc)

    # 1. Issue Severity (independent of AI confidence)
    severity_boost = 0.0
    matched_sev = []
    for kw, boost in SEVERITY_KEYWORDS.items():
        if kw in text:
            severity_boost += boost
            matched_sev.append(kw)
    severity_score = _clamp_100(category.base_severity_score + min(40.0, severity_boost))

    # 2. Report Frequency (1 -> 20, 2 -> 45, 3 -> 65, 5 -> 85, 8+ -> 100)
    count = max(1, report_count)
    if count == 1:
        frequency_score = 20.0
    else:
        frequency_score = _clamp_100(20.0 + 38.0 * math.log2(count))

    # 3. Safety Impact
    safety_boost = 0.0
    matched_safety = []
    for kw, boost in SAFETY_KEYWORDS.items():
        if kw in text:
            safety_boost += boost
            matched_safety.append(kw)
    safety_score = _clamp_100(category.safety_risk_weight + min(45.0, safety_boost))

    # 4. Complaint Age (linear ramp over 7 days = 168 hours)
    hours_elapsed = max(0.0, (now_dt - created_at).total_seconds() / 3600.0)
    age_score = _clamp_100((hours_elapsed / 168.0) * 100.0)

    # 5. Location Sensitivity
    location_score = _clamp_100(LOCATION_ZONE_SCORES.get(location.sensitivity_zone, 40.0))

    raw_weighted = (
        severity_score * config.weight_severity
        + frequency_score * config.weight_frequency
        + safety_score * config.weight_safety
        + age_score * config.weight_age
        + location_score * config.weight_location
    )

    escalation_eligible = safety_score >= 85.0 or any(
        k in text for k in ("live wire", "electrocution", "open manhole", "collapse", "collapsed", "emergency")
    )
    final_score = _clamp_100(raw_weighted)
    escalation_floor_applied = False
    if escalation_eligible and final_score < config.threshold_high + 5.0:
        final_score = _clamp_100(max(final_score, config.threshold_high + 5.0))
        escalation_floor_applied = True

    priority_level = classify_priority_level(final_score, config)

    reasons = [
        f"Category '{category.name}' sets baseline severity {category.base_severity_score:.0f}/100 and safety {category.safety_risk_weight:.0f}/100.",
    ]
    if matched_sev:
        reasons.append(f"Severity elevated by hazard descriptors: {', '.join(matched_sev[:4])}.")
    if matched_safety:
        reasons.append(f"Safety impact elevated by risk indicators: {', '.join(matched_safety[:4])}.")
    if count > 1:
        reasons.append(f"Corroborated by {count} citizen reports (frequency score {frequency_score:.0f}/100).")
    if location.sensitivity_zone != "standard":
        reasons.append(f"Located in sensitive zone '{location.sensitivity_zone}' ({location_score:.0f}/100).")
    if hours_elapsed >= 1.0:
        reasons.append(f"Open for {hours_elapsed:.1f} hours (aging score {age_score:.1f}/100).")
    if escalation_floor_applied:
        reasons.append("Safety escalation rule applied: elevated to ensure rapid human review.")

    explanation = {
        "formula": "Priority = (Severity*w_s) + (Frequency*w_f) + (Safety*w_i) + (Age*w_a) + (Location*w_l)",
        "ai_confidence_used": False,
        "escalation_eligible": escalation_eligible,
        "escalation_floor_applied": escalation_floor_applied,
        "factors": {
            "severity": {
                "score": severity_score,
                "weight": config.weight_severity,
                "contribution": round(severity_score * config.weight_severity, 2),
            },
            "frequency": {
                "score": frequency_score,
                "weight": config.weight_frequency,
                "contribution": round(frequency_score * config.weight_frequency, 2),
                "report_count": count,
            },
            "safety": {
                "score": safety_score,
                "weight": config.weight_safety,
                "contribution": round(safety_score * config.weight_safety, 2),
            },
            "age": {
                "score": age_score,
                "weight": config.weight_age,
                "contribution": round(age_score * config.weight_age, 2),
                "hours_elapsed": round(hours_elapsed, 2),
            },
            "location": {
                "score": location_score,
                "weight": config.weight_location,
                "contribution": round(location_score * config.weight_location, 2),
                "sensitivity_zone": location.sensitivity_zone,
            },
        },
        "reasons": reasons,
    }

    scores = {
        "severity_score": severity_score,
        "frequency_score": frequency_score,
        "safety_score": safety_score,
        "age_score": age_score,
        "location_score": location_score,
        "final_score": final_score,
        "priority_level": priority_level,
    }
    return scores, explanation, escalation_eligible


def assess_and_persist_priority(
    db: Session,
    complaint: Complaint,
    respect_override: bool = True,
) -> PriorityAssessment | None:
    """Calculate priority for a complaint and record PriorityAssessment unless manually overridden."""
    if respect_override and complaint.is_priority_overridden:
        return None

    config = get_active_priority_config(db)
    scores, explanation, escalation_eligible = compute_priority_factors(
        category=complaint.category,
        location=complaint.location,
        description=complaint.description,
        report_count=complaint.report_count,
        created_at=complaint.created_at,
        config=config,
    )

    complaint.current_severity_score = scores["severity_score"]
    complaint.current_priority_score = scores["final_score"]
    complaint.current_priority_level = scores["priority_level"]
    complaint.escalation_eligible = escalation_eligible

    assessment = PriorityAssessment(
        complaint_id=complaint.id,
        config_id=config.id,
        severity_score=scores["severity_score"],
        frequency_score=scores["frequency_score"],
        safety_score=scores["safety_score"],
        age_score=scores["age_score"],
        location_score=scores["location_score"],
        final_score=scores["final_score"],
        priority_level=scores["priority_level"],
        explanation_json=explanation,
        is_manual_override=False,
        assessed_by=None,
    )
    db.add(assessment)
    db.flush()
    return assessment


def override_complaint_priority(
    db: Session,
    complaint: Complaint,
    new_score: float,
    reason: str,
    actor_id: uuid.UUID,
) -> PriorityAssessment:
    """Allow an officer/admin to manually override priority with a recorded reason and audit log."""
    config = get_active_priority_config(db)
    previous_score = complaint.current_priority_score
    previous_level = complaint.current_priority_level

    clamped_score = _clamp_100(new_score)
    new_level = classify_priority_level(clamped_score, config)

    latest = complaint.priority_assessments[0] if complaint.priority_assessments else None
    sev = latest.severity_score if latest else complaint.current_severity_score
    freq = latest.frequency_score if latest else 20.0
    safe = latest.safety_score if latest else complaint.category.safety_risk_weight
    age = latest.age_score if latest else 0.0
    loc = latest.location_score if latest else 40.0

    complaint.current_priority_score = clamped_score
    complaint.current_priority_level = new_level
    complaint.is_priority_overridden = True

    assessment = PriorityAssessment(
        complaint_id=complaint.id,
        config_id=config.id,
        severity_score=sev,
        frequency_score=freq,
        safety_score=safe,
        age_score=age,
        location_score=loc,
        final_score=clamped_score,
        priority_level=new_level,
        explanation_json={
            "manual_override": True,
            "previous_score": previous_score,
            "previous_level": previous_level,
            "override_reason": reason,
            "reasons": [f"Manual officer override from {previous_score:.1f} ({previous_level}) to {clamped_score:.1f} ({new_level}): {reason}"],
        },
        is_manual_override=True,
        override_reason=reason,
        assessed_by=actor_id,
    )
    db.add(assessment)

    audit = AuditLog(
        actor_id=actor_id,
        action="PRIORITY_OVERRIDE",
        entity_type="complaint",
        entity_id=str(complaint.id),
        before_state={"priority_score": previous_score, "priority_level": previous_level},
        after_state={"priority_score": clamped_score, "priority_level": new_level},
        reason=reason,
    )
    db.add(audit)
    db.flush()
    return assessment
