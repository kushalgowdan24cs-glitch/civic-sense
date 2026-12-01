# Changelog — CivicPulse

All notable milestones, architectural decisions, files, and fixes are recorded chronologically here.

## [2026-12-01] — Full-Stack Platform Implementation (Backend, AI Service, Frontend, Docker)
### Added
- **Root & DevOps**: `.gitignore`, `.env.example`, `.env`, `docker-compose.yml` (PostGIS + AI + Backend + Frontend), `scripts/dev.ps1`, `README.md`.
- **Backend (`backend/`)**:
  - SQLAlchemy 2.0 normalized 14-table schema (`app/models/`), Alembic setup (`alembic/`), Pydantic v2 schemas (`app/schemas/`).
  - Auth & RBAC (`app/api/v1/auth.py`, `app/api/deps.py`): Bcrypt password hashing, PyJWT bearer tokens, SlowAPI rate limiting, strict role enforcement (`citizen`, `officer`, `admin`).
  - Media security (`app/services/storage.py`): Pillow magic-byte verification, size cap (10 MB), EXIF stripping, UUID storage keys.
  - Transparent Priority Engine (`app/services/priority_engine.py`): 5-factor weighted formula (`0.30/0.20/0.25/0.10/0.15`), AI confidence independence, safety hazard escalation, explainable JSON breakdown, audited manual overrides.
  - Duplicate Detection (`app/services/duplicate_engine.py`): Haversine radius search, category similarity, pHash + embedding visual similarity, text similarity, non-destructive `pending_review` officer workflow.
  - Live DB Analytics (`app/services/analytics_service.py`) & Notifications (`app/services/notification_service.py`).
  - Seed script (`app/services/seed.py`) with 3 demo accounts, 8 issue categories, 7 departments, and 5 demonstration complaints.
- **AI Microservice (`ai_service/`)**:
  - FastAPI service (`app/main.py`, `app/model.py`, `app/preprocessing.py`) with MobileNetV3-Small classifier wrapper, 64-bit OpenCV DCT perceptual hashing, TF-IDF cosine text similarity, and honest `rule_based_fallback`.
  - Reproducible training pipeline (`training/dataset_prep.py`, `preprocess.py`, `train.py`, `evaluate.py`).
- **Frontend (`frontend/`)**:
  - React 19 + TypeScript + Vite + Tailwind CSS v4 + TanStack Query + Recharts + React Leaflet.
  - Pages: `LandingPage`, `LoginPage`, `RegisterPage`, `CitizenDashboardPage`, `ReportIssuePage`, `ComplaintTrackingPage`, `CivicMapPage`, `OfficerDashboardPage`, `OfficerDuplicatesPage`, `AdminDashboardPage`, `ProfilePage`.
### Fixed
- Updated `ai_service/app/preprocessing.py` to catch Pillow decode errors and raise `ValueError` so invalid image uploads return HTTP `400` instead of `500`.
- Fixed TypeScript strictness warnings in `AdminDashboardPage.tsx`, `ComplaintTrackingPage.tsx`, and `vite.config.ts`.

## [2026-12-01] — Phase 0: Project Analysis & Planning
### Added
- Created `docs/` project tracking and architecture documentation suite (10 files).
