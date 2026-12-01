# API Documentation — CivicPulse Backend & AI Service

Base URL (Backend): `/api/v1`  
Authentication: `Authorization: Bearer <access_token>` (JWT)  
Content-Type: `application/json` (except file uploads: `multipart/form-data`)

> **Status Legend**: All endpoints below are **PLANNED (Phase 0)** and will be updated with verified request/response examples as implemented in Phases 2–9.

---

## 1. Authentication & Profile (`/api/v1/auth`, `/api/v1/users`)

### `POST /api/v1/auth/register`
- **Purpose**: Register a new Citizen account (self-registration always enforces `citizen` role).
- **Auth**: Public.
- **Request Body**: `{ "email": "string", "password": "string", "full_name": "string", "phone": "string?" }`
- **Response (`201`)**: `{ "user": { "id": "uuid", "email": "...", "full_name": "...", "role": "citizen" }, "access_token": "jwt", "token_type": "bearer" }`
- **Errors**: `409 Conflict` (email exists), `422 Unprocessable Entity` (validation).

### `POST /api/v1/auth/login`
- **Purpose**: Authenticate user (Citizen, Officer, or Admin) and issue JWT.
- **Auth**: Public (rate-limited).
- **Request Body**: `{ "email": "string", "password": "string" }`
- **Response (`200`)**: `{ "user": { ... }, "access_token": "jwt", "token_type": "bearer" }`
- **Errors**: `401 Unauthorized`, `429 Too Many Requests`.

### `POST /api/v1/auth/logout`
- **Purpose**: Invalidate client session / record logout event.
- **Auth**: Authenticated.
- **Response (`200`)**: `{ "message": "Logged out successfully" }`

### `GET /api/v1/auth/me` & `PATCH /api/v1/auth/me`
- **Purpose**: Retrieve or update current authenticated user's profile (`full_name`, `phone`, password change).
- **Auth**: Authenticated.

---

## 2. Reference Data (`/api/v1/categories`, `/api/v1/departments`)

### `GET /api/v1/categories`
- **Purpose**: List the 8 supported civic issue categories with baseline metadata.
- **Auth**: Public / Authenticated.

### `GET /api/v1/departments`
- **Purpose**: List active municipal departments.
- **Auth**: Authenticated.

---

## 3. AI Classification & Media (`/api/v1/ai`, `/api/v1/uploads`)

### `POST /api/v1/complaints/analyze-image`
- **Purpose**: Validate uploaded image, store temporary/staged media or pass bytes to AI microservice, and return predicted civic category + confidence + inference source + perceptual hash.
- **Auth**: Authenticated.
- **Request**: `multipart/form-data` (`file`: image <= 10MB, JPEG/PNG/WEBP).
- **Response (`200`)**:
  ```json
  {
    "predicted_category_slug": "potholes_roads",
    "predicted_category_name": "Potholes and damaged roads",
    "confidence": 0.87,
    "inference_source": "trained_model",
    "model_version": "mobilenet_v3_small_v1",
    "top_predictions": [
      { "slug": "potholes_roads", "confidence": 0.87 },
      { "slug": "damaged_infrastructure", "confidence": 0.08 }
    ],
    "perceptual_hash": "a4f3c2198e7b0123",
    "fallback_reason": null
  }
  ```
- **Errors**: `400 Bad Request` (invalid magic bytes / corrupted image), `413 Payload Too Large`, `422`.

---

## 4. Complaints & Tracking (`/api/v1/complaints`)

### `POST /api/v1/complaints`
- **Purpose**: Submit a new civic complaint, run duplicate detection, compute initial priority score, store initial `Submitted` status, and generate notifications.
- **Auth**: Authenticated (`citizen`, `officer`, `admin`).
- **Request**: `multipart/form-data` or JSON referencing uploaded image token + `{ category_slug, description, latitude, longitude, address, ward_or_area, sensitivity_zone, ai_predicted_category_slug?, ai_confidence?, ai_inference_source? }`.
- **Response (`201`)**: Full complaint record including `complaint_code` (`CIV-2026-0001`), `priority_assessment`, and `potential_duplicates_count`.

### `GET /api/v1/complaints`
- **Purpose**: List complaints (Citizen sees own complaints or public map summaries; Officer/Admin see all with filtering by `status`, `category`, `priority_level`, `department_id`, `search`, `date_from`, `date_to`, `sort_by=priority|created_at`).
- **Auth**: Authenticated.

### `GET /api/v1/complaints/{id_or_code}`
- **Purpose**: Detailed complaint view including location, images (before/after), priority explanation breakdown, status history timeline, and duplicate suggestions (for officers/admins).
- **Auth**: Authenticated (Citizens restricted to own full records or public non-sensitive summary).

### `GET /api/v1/complaints/track/{complaint_code}`
- **Purpose**: Dedicated citizen complaint tracking endpoint returning timeline, department, remarks, priority, and before/after images.
- **Auth**: Authenticated (owner or Officer/Admin).

### `GET /api/v1/complaints/map`
- **Purpose**: Geo-filtered markers for Leaflet map (`category`, `status`, `priority_level`, `bbox` or `lat/lng/radius`).
- **Auth**: Authenticated (or public summary markers without PII).

---

## 5. Municipal Officer Operations (`/api/v1/officer/...` or `/api/v1/complaints/{id}/...`)

### `POST /api/v1/complaints/{id}/assign`
- **Purpose**: Assign complaint to a department (and optional officer), update status to `Assigned` if earlier, record assignment + status history + notification.
- **Auth**: `officer`, `admin`.

### `PATCH /api/v1/complaints/{id}/status`
- **Purpose**: Transition status (`Submitted`, `Under Review`, `Assigned`, `In Progress`, `Resolved`, `Rejected`), attach `remarks`, `internal_notes`, and optional `after` resolution image.
- **Auth**: `officer`, `admin`.

### `POST /api/v1/complaints/{id}/priority-override`
- **Purpose**: Override calculated priority score/level with mandatory `reason`; writes to `priority_assessments` and `audit_logs`.
- **Auth**: `officer`, `admin`.

### `GET /api/v1/duplicates` & `POST /api/v1/duplicates/{id}/review`
- **Purpose**: List pending duplicate suggestions; confirm (`confirmed_duplicate` -> links `parent_complaint_id` & recalculates parent priority) or dismiss (`dismissed`).
- **Auth**: `officer`, `admin`.

---

## 6. Administrator Analytics & Configuration (`/api/v1/admin`)

### `GET /api/v1/admin/analytics`
- **Purpose**: Live DB-computed KPIs, category distribution, ward/area distribution, monthly trends, department performance, duplicate stats, priority distribution. Supports `date_from`, `date_to`, `ward`, `category`, `department_id`, `status` filters.
- **Auth**: `admin` (summary KPIs optionally visible to `officer`).

### `GET /api/v1/admin/priority-config` & `PUT /api/v1/admin/priority-config`
- **Purpose**: View and update priority weights, tier thresholds, and duplicate detection radius/threshold (logged in `audit_logs`).
- **Auth**: `admin`.

### `GET /api/v1/admin/audit-logs` & `GET /api/v1/admin/users` & `PATCH /api/v1/admin/users/{id}`
- **Purpose**: View immutable audit logs and manage user roles/activation/department assignment.
- **Auth**: `admin`.

---

## 7. Notifications (`/api/v1/notifications`)

### `GET /api/v1/notifications`
- **Purpose**: Fetch current user's notifications and unread count.
- **Auth**: Authenticated.

### `PATCH /api/v1/notifications/{id}/read` & `POST /api/v1/notifications/read-all`
- **Purpose**: Mark notifications as read.
- **Auth**: Authenticated.

---

## 8. Internal AI Microservice Endpoints (`ai_service/`, Port `8001`)

### `GET /health`
- Returns service readiness, loaded model version, whether civic-trained weights are loaded, and device (`cpu`/`cuda`).

### `POST /predict`
- Accepts image file, validates & preprocesses (`224x224`), runs inference or honest rule-based fallback, returns class probabilities, confidence, perceptual hash, and optional image feature vector.

### `POST /similarity/text`
- Computes cosine similarity between a target description and candidate descriptions using SentenceTransformers or TF-IDF fallback.

### `POST /similarity/image`
- Computes combined perceptual hash Hamming similarity + feature vector cosine similarity.
