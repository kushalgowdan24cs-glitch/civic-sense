# Master Plan — Smart Civic Issue Detection, Reporting & Prioritization System

## 1. Project Objectives
Build **CivicPulse**, a production-grade civic technology SaaS platform enabling:
1. **Citizens** to report civic infrastructure issues with photos, descriptions, and interactive map locations, receive AI-assisted categorization, and track resolution progress transparently.
2. **Municipal Officers** to triage complaints ranked by a transparent priority engine, review AI-detected potential duplicates, assign departments, update statuses, attach resolution evidence, and override priorities with audit trails.
3. **Administrators** to monitor live database-driven civic analytics, manage departments/users/scoring weights, and audit system actions.

---

## 2. Scope & Core Requirements

### Functional Scope
- **Module 1 (Auth & RBAC)**: JWT auth, secure password hashing, Citizen/Officer/Admin roles, profile management, protected routes.
- **Module 2 (Citizen Reporting)**: Image upload, description, auto-geolocation + Leaflet pin, 8 issue categories, unique complaint code (`CIV-YYYY-XXXX`), complaint tracking.
- **Module 3 (AI Detection)**: Separate AI microservice (`ai_service/`) using PyTorch MobileNetV3/MobileNetV2 transfer learning, image validation & preprocessing, confidence scoring, honest fallback indicator, reproducible training pipeline.
- **Module 4 (Duplicate Detection)**: Combined geographic proximity + category match + image perceptual hashing/embeddings + description text similarity; officer review queue; parent linking without discarding citizen reports.
- **Module 5 (Priority Engine)**: Configurable weighted formula (`Severity 0.30 + Frequency 0.20 + Safety 0.25 + Age 0.10 + Location 0.15`), `0–100` score, 4 priority tiers, explainability breakdown, safety escalation, manual override + audit log. AI confidence never depresses severity.
- **Module 6 (Interactive Map)**: Leaflet + OpenStreetMap with priority-colored markers, category/status/severity filters, nearby issues, clustering.
- **Module 7 (Officer Dashboard)**: Filtering, sorting by priority, image & AI view, duplicate review, department assignment, 6-stage status workflow, internal remarks, priority override.
- **Module 8 (Admin Analytics)**: Live SQL-computed KPIs, category/area/monthly/department/duplicate/priority charts with multi-axis filters.
- **Module 9 (Notifications)**: In-app event notifications for submission, status updates, assignments, resolution, and high-priority officer alerts.
- **Module 10 (Complaint Tracking)**: Dedicated tracking page with timeline, department, remarks, and before/after images.

### Non-Functional Scope
- **Security**: Magic-byte + size upload validation, rate limiting, SQL injection protection via ORM, strict RBAC, no hardcoded secrets.
- **Reliability**: Graceful degradation if AI service is offline; PostgreSQL+PostGIS primary DB with portable SQLite fallback for local dev/testing.
- **Quality**: Automated Pytest, Vitest/RTL, and Playwright tests; structured `docs/` tracking.

---

## 3. Development Phases, Milestones & Acceptance Criteria

| Phase | Milestone | Key Deliverables | Acceptance Criteria |
|---|---|---|---|
| **Phase 0** | Project Analysis & Planning | `docs/` (10 tracking & design docs), folder plan, API & DB specs | All 10 docs initialized; architecture, DB, API, and risks documented |
| **Phase 1** | Environment & Project Setup | Repo structure (`frontend/`, `backend/`, `ai_service/`), Vite+React+TS, FastAPI, AI service skeleton, `.env.example`, Git init, linters, dev scripts | Both frontend (`vite`) and backend (`uvicorn`) + AI service start cleanly |
| **Phase 2** | Database & Backend Foundation | SQLAlchemy models, Alembic migrations, seed data (roles, 8 categories, departments, default priority config), Auth & RBAC endpoints, error handling | Pytest verifies auth, RBAC protection, schema integrity, and seed data |
| **Phase 3** | Frontend Foundation | Design system (Tailwind + UI primitives), AppShell layouts per role, Auth pages, ProtectedRoutes, API client + TanStack Query | Login/register/logout and role-isolated routing work in browser |
| **Phase 4** | Citizen Reporting | Report form, image upload, Leaflet pin/geolocation, Complaint creation API, Citizen dashboard & Complaint tracking page | Citizen submits complaint, gets unique ID, views history & tracking timeline |
| **Phase 5** | AI Integration | `ai_service/` preprocessing, MobileNetV3 model + training/eval scripts, `/predict` API, frontend confirm/override UI | Real images classified or honestly flagged as fallback; tests pass |
| **Phase 6** | Duplicate Detection | Haversine/PostGIS proximity, pHash + embedding + text similarity, `duplicate_relationships`, officer duplicate review API & UI | Similar complaints within radius flagged; officer can confirm/dismiss |
| **Phase 7** | Priority Engine | 5-factor normalized calculator, explainable JSON breakdown, safety escalation, config API, manual override + audit log | Priority scores match formula; overrides logged; confidence != severity |
| **Phase 8** | Maps & Municipal Dashboard | Leaflet map with clustering & filters, Officer dashboard, assignment, 6-stage status workflow, after-image upload | Officer triages, assigns, updates status, uploads after-photo end-to-end |
| **Phase 9** | Analytics & Notifications | Live DB analytics endpoints, Recharts Admin dashboard with filters, in-app notification service & UI bell/drawer | Charts reflect real DB state; notifications trigger on all 5 events |
| **Phase 10** | Testing & Security Hardening | Full Pytest + Vitest + Playwright suite, rate limiting, upload magic-byte & EXIF strip checks, RBAC & SQLi tests | Critical/high issues fixed; `TESTING_REPORT.md` passes |
| **Phase 11** | Final Integration & Deployment | Docker Compose (`postgres+postgis`, `backend`, `ai_service`, `frontend`), clean setup verification, demo workflow, final docs | Clean start via documented commands; all final acceptance criteria verified |
