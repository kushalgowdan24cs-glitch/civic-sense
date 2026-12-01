from collections import Counter
from datetime import datetime, timezone
import math
import re
from typing import Dict, List, Optional
import uuid

from sqlalchemy.orm import Session

from app.models.complaint import Complaint, Location
from app.models.intelligence import DuplicateRelationship
from app.models.workflow import AuditLog
from app.services.ai_client import compute_text_similarity_sync
from app.services.geo import bounding_box, haversine_meters
from app.services.priority_engine import assess_and_persist_priority, get_active_priority_config

RELATED_CATEGORY_GROUPS = [
    {"water_leakage", "drainage_sewage", "waterlogging_flooding"},
    {"potholes_roads", "damaged_infrastructure"},
]


def _category_similarity(slug_a: str, slug_b: str) -> float:
    if slug_a == slug_b:
        return 1.0
    for grp in RELATED_CATEGORY_GROUPS:
        if slug_a in grp and slug_b in grp:
            return 0.4
    return 0.0


def _phash_similarity(hash_a: Optional[str], hash_b: Optional[str]) -> Optional[float]:
    if not hash_a or not hash_b or len(hash_a) != len(hash_b):
        return None
    try:
        xor_val = int(hash_a, 16) ^ int(hash_b, 16)
        hamming = xor_val.bit_count()
        total_bits = len(hash_a) * 4
        return round(max(0.0, 1.0 - (hamming / total_bits)), 4)
    except ValueError:
        return None


def _cosine_similarity(vec_a: Optional[List[float]], vec_b: Optional[List[float]]) -> Optional[float]:
    if not vec_a or not vec_b or len(vec_a) != len(vec_b):
        return None
    dot = sum(a * b for a, b in zip(vec_a, vec_b))
    norm_a = math.sqrt(sum(a * a for a in vec_a))
    norm_b = math.sqrt(sum(b * b for b in vec_b))
    if norm_a == 0 or norm_b == 0:
        return None
    return round(max(0.0, min(1.0, dot / (norm_a * norm_b))), 4)


def _local_text_similarity(text_a: str, text_b: str) -> float:
    tokens_a = re.findall(r"[a-z0-9]+", (text_a or "").lower())
    tokens_b = re.findall(r"[a-z0-9]+", (text_b or "").lower())
    if not tokens_a or not tokens_b:
        return 0.0
    ca, cb = Counter(tokens_a), Counter(tokens_b)
    common = set(ca.keys()) & set(cb.keys())
    dot = sum(ca[t] * cb[t] for t in common)
    norm_a = math.sqrt(sum(v * v for v in ca.values()))
    norm_b = math.sqrt(sum(v * v for v in cb.values()))
    if norm_a == 0 or norm_b == 0:
        return 0.0
    return round(dot / (norm_a * norm_b), 4)


def detect_potential_duplicates(db: Session, complaint: Complaint) -> List[DuplicateRelationship]:
    """Identify potential duplicate complaints within configured geographic radius."""
    config = get_active_priority_config(db)
    radius = float(config.duplicate_radius_meters)
    threshold = float(config.duplicate_score_threshold)

    min_lat, max_lat, min_lon, max_lon = bounding_box(
        complaint.location.latitude, complaint.location.longitude, radius
    )

    candidates = (
        db.query(Complaint)
        .join(Location, Complaint.location_id == Location.id)
        .filter(
            Complaint.id != complaint.id,
            Complaint.status != "Rejected",
            Complaint.parent_complaint_id.is_(None),
            Location.latitude.between(min_lat, max_lat),
            Location.longitude.between(min_lon, max_lon),
        )
        .all()
    )

    nearby: List[tuple[Complaint, float]] = []
    for cand in candidates:
        dist = haversine_meters(
            complaint.location.latitude,
            complaint.location.longitude,
            cand.location.latitude,
            cand.location.longitude,
        )
        if dist <= radius:
            nearby.append((cand, dist))

    if not nearby:
        return []

    candidate_texts = [c.description for c, _ in nearby]
    ai_text_sims = compute_text_similarity_sync(complaint.description, candidate_texts)

    src_img = complaint.images[0] if complaint.images else None
    created_rels: List[DuplicateRelationship] = []

    for idx, (cand, dist) in enumerate(nearby):
        geo_sim = max(0.0, 1.0 - (dist / max(1.0, radius)))
        cat_sim = _category_similarity(complaint.category.slug, cand.category.slug)

        text_sim = (
            float(ai_text_sims[idx])
            if ai_text_sims is not None and idx < len(ai_text_sims)
            else _local_text_similarity(complaint.description, cand.description)
        )

        cand_img = cand.images[0] if cand.images else None
        img_sim: Optional[float] = None
        if src_img and cand_img:
            phash_sim = _phash_similarity(src_img.perceptual_hash, cand_img.perceptual_hash)
            emb_sim = _cosine_similarity(src_img.embedding_json, cand_img.embedding_json)
            if phash_sim is not None and emb_sim is not None:
                img_sim = round(0.5 * phash_sim + 0.5 * emb_sim, 4)
            else:
                img_sim = phash_sim if phash_sim is not None else emb_sim

        if img_sim is not None:
            composite = (
                0.35 * geo_sim + 0.25 * cat_sim + 0.20 * text_sim + 0.20 * img_sim
            )
        else:
            composite = 0.42 * geo_sim + 0.33 * cat_sim + 0.25 * text_sim

        composite = round(min(1.0, max(0.0, composite)), 4)

        if composite >= threshold and cat_sim > 0.0:
            rel = DuplicateRelationship(
                source_complaint_id=complaint.id,
                target_complaint_id=cand.id,
                distance_meters=round(dist, 2),
                category_similarity=round(cat_sim, 4),
                image_similarity=img_sim,
                text_similarity=round(text_sim, 4),
                composite_score=composite,
                review_status="pending_review",
            )
            db.add(rel)
            created_rels.append(rel)

    db.flush()
    return created_rels


def review_duplicate_relationship(
    db: Session,
    rel: DuplicateRelationship,
    decision: str,
    reviewer_id: uuid.UUID,
    notes: Optional[str] = None,
) -> DuplicateRelationship:
    """Allow an officer/admin to confirm or dismiss a potential duplicate link."""
    now = datetime.now(timezone.utc)
    previous_status = rel.review_status
    rel.review_status = decision
    rel.reviewed_by = reviewer_id
    rel.review_notes = notes
    rel.reviewed_at = now

    source = rel.source_complaint
    target = rel.target_complaint

    if decision == "confirmed_duplicate" and source.parent_complaint_id != target.id:
        source.parent_complaint_id = target.id
        target.report_count = int(target.report_count or 1) + 1
        assess_and_persist_priority(db, target, respect_override=True)

        # Dismiss any other pending duplicate links for this source so it isn't double-counted
        other_pending = (
            db.query(DuplicateRelationship)
            .filter(
                DuplicateRelationship.source_complaint_id == source.id,
                DuplicateRelationship.id != rel.id,
                DuplicateRelationship.review_status == "pending_review",
            )
            .all()
        )
        for other in other_pending:
            other.review_status = "dismissed"
            other.reviewed_by = reviewer_id
            other.review_notes = "Auto-closed after confirmation of another canonical parent."
            other.reviewed_at = now

    audit = AuditLog(
        actor_id=reviewer_id,
        action="DUPLICATE_REVIEWED",
        entity_type="duplicate_relationship",
        entity_id=str(rel.id),
        before_state={"review_status": previous_status},
        after_state={
            "review_status": decision,
            "source_complaint_id": str(source.id),
            "target_complaint_id": str(target.id),
        },
        reason=notes,
    )
    db.add(audit)
    db.flush()
    return rel
