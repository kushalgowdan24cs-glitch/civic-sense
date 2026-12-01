from datetime import datetime, timedelta, timezone

from sqlalchemy.orm import Session

from app.core.security import hash_password
from app.models.complaint import Complaint, IssueCategory, Location
from app.models.intelligence import PriorityConfig
from app.models.user import Department, Role, User
from app.models.workflow import ComplaintAssignment, StatusHistory
from app.services.priority_engine import assess_and_persist_priority

ROLES_SEED = [
    ("citizen", "Registered citizen who reports and tracks civic issues."),
    ("officer", "Municipal authority who triages, assigns, and resolves issues."),
    ("admin", "System administrator with analytics and configuration access."),
]

DEPARTMENTS_SEED = [
    ("ROADS", "Roads & Highways Department", "roads@civicpulse.local"),
    ("SANITATION", "Solid Waste & Sanitation Department", "sanitation@civicpulse.local"),
    ("WATER", "Water Supply & Pipeline Authority", "water@civicpulse.local"),
    ("ELECTRICAL", "Street Lighting & Electrical Grid", "electrical@civicpulse.local"),
    ("DRAINAGE", "Stormwater & Sewage Drainage Board", "drainage@civicpulse.local"),
    ("INFRA", "Public Infrastructure & Civil Works", "infra@civicpulse.local"),
    ("GENERAL", "Municipal Rapid Response Unit", "response@civicpulse.local"),
]

CATEGORIES_SEED = [
    ("potholes_roads", "Potholes and damaged roads", "ROADS", 68.0, 72.0, "Road craters, cracked asphalt, sunken pavement."),
    ("garbage_waste", "Garbage accumulation and overflowing bins", "SANITATION", 52.0, 50.0, "Uncollected waste, overflowing dumpsters, illegal dumping."),
    ("water_leakage", "Water leakage and pipeline damage", "WATER", 64.0, 60.0, "Leaking mains, burst pipes, potable water wastage."),
    ("broken_streetlights", "Broken streetlights", "ELECTRICAL", 55.0, 68.0, "Non-functional streetlamps, dark intersections, damaged poles."),
    ("drainage_sewage", "Drainage and sewage problems", "DRAINAGE", 72.0, 76.0, "Blocked drains, sewage overflow, open manholes."),
    ("damaged_infrastructure", "Damaged public infrastructure", "INFRA", 60.0, 66.0, "Broken sidewalks, damaged railings, bus shelters, benches."),
    ("waterlogging_flooding", "Waterlogging and flooding", "DRAINAGE", 78.0, 82.0, "Flooded streets, impassable underpasses, standing storm water."),
    ("other", "Other civic problems", "GENERAL", 45.0, 45.0, "General municipal issues not covered above."),
]


def seed_reference_data(db: Session) -> None:
    """Ensure core roles, departments, categories, and default priority config exist."""
    role_map = {}
    for name, desc in ROLES_SEED:
        role = db.query(Role).filter(Role.name == name).first()
        if not role:
            role = Role(name=name, description=desc)
            db.add(role)
            db.flush()
        role_map[name] = role

    dept_map = {}
    for code, name, email in DEPARTMENTS_SEED:
        dept = db.query(Department).filter(Department.code == code).first()
        if not dept:
            dept = Department(code=code, name=name, contact_email=email, is_active=True)
            db.add(dept)
            db.flush()
        dept_map[code] = dept

    for slug, name, dept_code, base_sev, safety_w, desc in CATEGORIES_SEED:
        cat = db.query(IssueCategory).filter(IssueCategory.slug == slug).first()
        if not cat:
            cat = IssueCategory(
                slug=slug,
                name=name,
                description=desc,
                default_department_id=dept_map[dept_code].id,
                base_severity_score=base_sev,
                safety_risk_weight=safety_w,
            )
            db.add(cat)

    cfg = db.query(PriorityConfig).filter(PriorityConfig.is_active.is_(True)).first()
    if not cfg:
        db.add(PriorityConfig(name="default", is_active=True))

    db.commit()


def seed_demo_accounts_and_data(db: Session) -> None:
    """Seed clearly identified demonstration accounts and sample complaints if database has no users."""
    seed_reference_data(db)

    if db.query(User).count() > 0:
        return

    roles = {r.name: r for r in db.query(Role).all()}
    depts = {d.code: d for d in db.query(Department).all()}

    citizen = User(
        email="citizen@civicpulse.demo",
        password_hash=hash_password("Citizen@123"),
        full_name="Aarav Mehta (Demo Citizen)",
        phone="+91-9876543210",
        role_id=roles["citizen"].id,
    )
    officer = User(
        email="officer@civicpulse.demo",
        password_hash=hash_password("Officer@123"),
        full_name="Priya Sharma (Municipal Officer)",
        phone="+91-9876543211",
        role_id=roles["officer"].id,
        department_id=depts["ROADS"].id,
    )
    admin = User(
        email="admin@civicpulse.demo",
        password_hash=hash_password("Admin@123"),
        full_name="Vikram Rao (System Admin)",
        phone="+91-9876543212",
        role_id=roles["admin"].id,
    )
    db.add_all([citizen, officer, admin])
    db.flush()

    cats = {c.slug: c for c in db.query(IssueCategory).all()}
    now = datetime.now(timezone.utc)

    demo_samples = [
        (
            "CIV-2026-0001",
            "potholes_roads",
            "Deep crater pothole outside City General Hospital gate",
            "Large deep pothole causing severe traffic slowdown and ambulance hazard near emergency entrance.",
            12.9716,
            77.5946,
            "MG Road, Near General Hospital Gate",
            "Ward 12 - Central",
            "hospital_zone",
            "In Progress",
            "ROADS",
            3,
            now - timedelta(days=4),
            None,
        ),
        (
            "CIV-2026-0002",
            "drainage_sewage",
            "Open manhole and sewage overflow near Oakridge School",
            "Open manhole with overflowing sewage water right beside school pedestrian crossing.",
            12.9762,
            77.6012,
            "14th Cross, Indiranagar",
            "Ward 18 - East",
            "school_zone",
            "Assigned",
            "DRAINAGE",
            2,
            now - timedelta(days=2),
            None,
        ),
        (
            "CIV-2026-0003",
            "garbage_waste",
            "Overflowing municipal waste bin at Market Square",
            "Garbage overflowing onto sidewalk for 3 days attracting stray animals.",
            12.9665,
            77.5880,
            "KR Market North Corner",
            "Ward 08 - Market",
            "standard",
            "Under Review",
            None,
            1,
            now - timedelta(days=1),
            None,
        ),
        (
            "CIV-2026-0004",
            "water_leakage",
            "Burst distribution water pipe flooding junction",
            "Major water pipeline burst leaking potable water across two lanes.",
            12.9801,
            77.5805,
            "Race Course Junction",
            "Ward 05 - West",
            "major_arterial",
            "Resolved",
            "WATER",
            2,
            now - timedelta(days=6),
            now - timedelta(days=3),
        ),
        (
            "CIV-2026-0005",
            "broken_streetlights",
            "Four consecutive streetlights dark on Ring Road",
            "Pitch dark stretch creating pedestrian safety danger after sunset.",
            12.9612,
            77.6104,
            "Outer Ring Road Service Lane",
            "Ward 22 - South",
            "major_arterial",
            "Submitted",
            None,
            1,
            now - timedelta(hours=10),
            None,
        ),
    ]

    for (
        code,
        cat_slug,
        title,
        desc,
        lat,
        lon,
        addr,
        ward,
        zone,
        status,
        dept_code,
        rep_count,
        created_at,
        resolved_at,
    ) in demo_samples:
        loc = Location(
            latitude=lat,
            longitude=lon,
            address=addr,
            ward_or_area=ward,
            city="Bengaluru",
            sensitivity_zone=zone,
        )
        db.add(loc)
        db.flush()

        comp = Complaint(
            complaint_code=code,
            citizen_id=citizen.id,
            category_id=cats[cat_slug].id,
            ai_predicted_category_id=cats[cat_slug].id,
            ai_confidence=None,
            ai_inference_source="manual",
            location_id=loc.id,
            title=title,
            description=desc,
            status=status,
            assigned_department_id=depts[dept_code].id if dept_code else None,
            report_count=rep_count,
            resolution_remarks="Pipeline valve replaced and road surface restored." if resolved_at else None,
            resolved_at=resolved_at,
            created_at=created_at,
            updated_at=resolved_at or created_at,
        )
        db.add(comp)
        db.flush()
        db.refresh(comp)
        assess_and_persist_priority(db, comp, respect_override=False)

        db.add(
            StatusHistory(
                complaint_id=comp.id,
                previous_status=None,
                new_status="Submitted",
                changed_by=citizen.id,
                remarks="Demonstration complaint seeded for development preview.",
                created_at=created_at,
            )
        )
        if status != "Submitted":
            db.add(
                StatusHistory(
                    complaint_id=comp.id,
                    previous_status="Submitted",
                    new_status=status,
                    changed_by=officer.id,
                    remarks="Updated during demonstration workflow.",
                    created_at=resolved_at or (created_at + timedelta(hours=4)),
                )
            )
        if dept_code:
            db.add(
                ComplaintAssignment(
                    complaint_id=comp.id,
                    department_id=depts[dept_code].id,
                    assigned_by=officer.id,
                    notes="Initial demonstration routing.",
                    assigned_at=created_at + timedelta(hours=2),
                )
            )

    db.commit()
