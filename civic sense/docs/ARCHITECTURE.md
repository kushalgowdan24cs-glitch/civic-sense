# System Architecture — Smart Civic Issue Detection, Reporting & Prioritization System (CivicPulse)

## 1. High-Level Overview

CivicPulse is designed as a modular, service-oriented web platform separating presentation, business orchestration, persistent relational/spatial data, and computer vision/NLP inference.

```mermaid
flowchart LR
    Citizen["Citizen / Officer / Admin Browser"] -->|"HTTPS / REST JSON + Multipart"| Frontend["React + TypeScript SPA (Vite)"]
    Frontend -->|"REST API + JWT Bearer"| Backend["FastAPI Core Backend"]
    Backend -->|"SQLAlchemy 2.0 + Geo Queries"| DB[("PostgreSQL + PostGIS")]
    Backend -->|"Local / S3 Storage Adapter"| Storage[("Media Storage (uploads/)")]
    Backend -->|"Internal HTTP (httpx)"| AI["AI & Similarity Microservice (FastAPI + PyTorch)"]
    AI -->|"Loads"| Models[("MobileNetV3 Weights + Perceptual Hash + Text Embeddings")]
```

---

## 2. Architectural Layers

### 2.1 Frontend Architecture (`frontend/`)
- **Framework**: React 18+ with TypeScript and Vite.
- **Styling & Design System**: Tailwind CSS + custom Shadcn/UI-inspired accessible primitives (Radix UI / CVA / Lucide icons), Framer Motion for subtle state transitions.
- **State & Data Fetching**: TanStack Query (`@tanstack/react-query`) for server state, caching, optimistic updates, and polling notifications; React Context for Auth session & theme.
- **Routing & RBAC**: React Router v6 with `<ProtectedRoute allowedRoles={[...]} />` wrappers enforcing separation between:
  - Public Landing (`/`) & Auth (`/login`, `/register`)
  - Citizen Portal (`/citizen/dashboard`, `/citizen/report`, `/citizen/complaints/:id`, `/map`)
  - Municipal Officer Portal (`/officer/dashboard`, `/officer/complaints/:id`, `/officer/duplicates`, `/map`)
  - Administrator Portal (`/admin/dashboard`, `/admin/analytics`, `/admin/settings`, `/admin/users`, `/admin/audit-logs`)
- **Visualization & Mapping**: Leaflet (`react-leaflet`) + OpenStreetMap + marker clustering for spatial views; Recharts for live database-driven analytics.

### 2.2 Backend Architecture (`backend/`)
- **Framework**: FastAPI with modular domain routers (`app/api/v1/`).
- **Layered Structure**:
  - `api/v1/`: Route handlers, Pydantic request/response schemas, dependency injection (`get_current_user`, `require_roles`).
  - `services/`: Business logic (`auth_service`, `complaint_service`, `ai_client`, `duplicate_service`, `priority_service`, `analytics_service`, `notification_service`, `storage_service`).
  - `models/`: SQLAlchemy 2.0 ORM models with strict foreign keys, check constraints, and indexes.
  - `repositories/` or query helpers: Encapsulated DB queries with parameterized SQLAlchemy expressions (preventing SQL injection).
  - `core/`: Config (`pydantic-settings`), security (Argon2/bcrypt password hashing, JWT access + refresh or secure session tokens, rate limiting), structured logging, global exception handlers.
- **Database Migrations**: Alembic managing schema evolution reproducibly.

### 2.3 AI & Similarity Microservice (`ai_service/`)
Kept strictly separate from the core FastAPI backend so ML dependencies (PyTorch, Torchvision, OpenCV, SentenceTransformers/Scikit-learn) scale and fail independently.
- **Image Classification Pipeline**:
  - Validates image format, dimensions, and integrity via Pillow/OpenCV.
  - Preprocesses (RGB conversion, resize/center-crop `224x224`, ImageNet normalization).
  - Runs MobileNetV3-Small / MobileNetV2 transfer-learning classifier trained on the 8 civic issue categories.
  - Returns top-k class probabilities, confidence score `[0.0, 1.0]`, and explicit `inference_source` (`"trained_model"` vs `"rule_based_fallback"`).
  - **Strict Integrity Guarantee**: Never fabricates model predictions. If trained civic weights are not yet loaded or inference fails, returns an explicit fallback/unavailable indicator so the backend and UI transparently prompt or label rule-based fallback results.
- **Feature & Similarity Extraction**:
  - Computes perceptual hash (`pHash` / `dHash`) for fast near-duplicate image matching.
  - Extracts penultimate CNN feature embedding vector for visual similarity when needed.
  - Computes normalized description embeddings (SentenceTransformers `all-MiniLM-L6-v2` with TF-IDF cosine fallback) for duplicate text comparison.
- **Reproducible Training Submodule (`ai_service/training/`)**:
  - `dataset_prep.py`: Dataset validation, class balancing, train/val/test split.
  - `preprocess.py`: Deterministic transforms & augmentation pipeline.
  - `train.py`: Transfer learning fine-tuning script with checkpointing.
  - `evaluate.py`: Confusion matrix, precision/recall/F1, calibration report.

### 2.4 Database Architecture (`PostgreSQL + PostGIS`)
- Normalized relational schema (see `DATABASE_SCHEMA.md`).
- Spatial indexing (`GIST` on `geography(Point, 4326)`) when PostGIS is active, with pure-SQL Haversine bounding-box fallback for portable local/CI test environments.
- Full auditability via `status_history`, `priority_assessments`, and `audit_logs`.

### 2.5 Media Storage Architecture
- Abstract `StorageBackend` interface:
  - **LocalDevelopmentStorage**: Saves validated uploads (UUID filenames, strict MIME/magic-byte & size validation, EXIF stripping) to `./storage/uploads/`.
  - **S3Storage**: Drop-in S3-compatible adapter (MinIO / AWS S3) configured via `.env`.

---

## 3. Core Data Flows

### 3.1 Complaint Submission & AI Classification Flow
1. Citizen uploads an image on `/citizen/report` -> Backend validates MIME/size -> Calls `ai_service /predict` -> Returns predicted category, confidence, `inference_source`, and `phash`.
2. Citizen reviews prediction, confirms or overrides category, adds description, and picks/auto-detects coordinates on Leaflet map (reverse-geocoded address optional/editable).
3. Citizen submits complaint -> Backend saves `Location`, `Complaint`, `ComplaintImage` -> Runs `DuplicateDetectionService` against complaints within configured radius -> Runs `PriorityEngine` -> Inserts `PriorityAssessment` & initial `StatusHistory` (`Submitted`) -> Triggers notifications (to citizen + high-priority alert to officers) -> Returns unique `complaint_code` (e.g., `CIV-2026-0001`).

### 3.2 Duplicate Detection & Officer Review Flow
1. Candidate pool: Existing non-rejected complaints within configurable radius (default `250m`).
2. Composite similarity score combines:
   - Geographic proximity decay (`0..1`)
   - Category match (`1.0` exact, `0.4` related, `0.0` unrelated)
   - Image similarity (`pHash` Hamming similarity & embedding cosine)
   - Description similarity (text embedding / TF-IDF cosine)
3. Candidates exceeding threshold (e.g., `>= 0.65`) create `DuplicateRelationship` rows with status `pending_review`.
4. Officers review suggestions in `/officer/duplicates` and either **Confirm Duplicate** (links to `parent_complaint_id`, increments parent's effective report count, recalculates parent's priority) or **Dismiss**.

### 3.3 Priority Calculation & Override Flow
1. `PriorityEngine` computes normalized factor scores `[0..100]`: Severity, Report Frequency, Safety Impact, Complaint Age, Location Sensitivity.
2. Applies configurable weights from `priority_configs` table (defaults: `0.30, 0.20, 0.25, 0.10, 0.15`).
3. Maps score to tier (`Critical 80-100`, `High 60-79`, `Medium 40-59`, `Low 0-39`) and flags `escalation_eligible` for safety-critical reports.
4. Stores transparent factor breakdown in `priority_assessments`.
5. Officer override updates score/tier with mandatory justification and writes to `audit_logs`.

---

## 4. Technology Choices & Rationale

| Layer | Technology | Rationale |
|---|---|---|
| Frontend | React + Vite + TypeScript + Tailwind + Shadcn UI | Fast DX, strict typing, accessible enterprise UI primitives |
| Maps | Leaflet + React Leaflet + OpenStreetMap | Zero-API-key open mapping with clustering & custom markers |
| Charts | Recharts | Composable, responsive React charts backed by live API data |
| Backend | FastAPI + SQLAlchemy 2.0 + Alembic + Pydantic v2 | Async-ready, automatic OpenAPI docs, strict validation |
| Database | PostgreSQL 16 + PostGIS 3.4 | ACID transactions, relational integrity, spatial radius queries |
| AI Service | Python + PyTorch + Torchvision + OpenCV + ImageHash + Scikit-learn | Lightweight MobileNetV3 inference + clean separation from web API |
| Auth & Security | Argon2/Bcrypt + JWT + SlowAPI + Magic-byte file checks | Industry-standard RBAC, brute-force & upload protection |
| Testing | Pytest + Vitest + React Testing Library + Playwright | Full pyramid coverage from unit/API to browser E2E |
| Containers | Docker + Docker Compose | Reproducible multi-service local and production deployment |

---

## 5. Identified Risks & Mitigations

| Risk | Impact | Mitigation |
|---|---|---|
| Limited labeled civic dataset for all 8 classes locally | Lower real-world model accuracy | Build reproducible transfer-learning pipeline on verified open civic/road/waste datasets + honest `rule_based_fallback` when weights unavailable; document exact metrics |
| AI service downtime blocking citizen submissions | Broken reporting flow | Decouple inference; allow manual category selection & graceful fallback with explicit flag |
| PostGIS unavailable in lightweight unit tests | Broken spatial tests | Abstract spatial distance query with PostGIS `ST_DWithin` in prod/Postgres and Haversine SQL/Python fallback in SQLite tests |
| Large image uploads / malicious files | Storage exhaustion / XSS | Enforce size limit (e.g., 10 MB), magic-byte validation (JPEG/PNG/WEBP), re-encode via Pillow to strip EXIF/payloads |
| Priority gaming or low-confidence suppression | Missed emergencies | Decouple AI confidence from severity; enforce safety-impact escalation rules & immutable audit logs |
