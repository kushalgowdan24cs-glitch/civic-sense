# Database Schema — Smart Civic Issue Detection, Reporting & Prioritization System

## 1. Entity-Relationship Diagram

```mermaid
erDiagram
    ROLES ||--o{ USERS : "assigned_to"
    DEPARTMENTS ||--o{ USERS : "employs"
    USERS ||--o{ COMPLAINTS : "submits"
    ISSUE_CATEGORIES ||--o{ COMPLAINTS : "categorizes"
    LOCATIONS ||--|| COMPLAINTS : "locates"
    COMPLAINTS ||--o{ COMPLAINT_IMAGES : "has"
    COMPLAINTS ||--o{ DUPLICATE_RELATIONSHIPS : "source_complaint"
    COMPLAINTS ||--o{ DUPLICATE_RELATIONSHIPS : "candidate_parent"
    COMPLAINTS ||--o{ PRIORITY_ASSESSMENTS : "evaluated_by"
    PRIORITY_CONFIGS ||--o{ PRIORITY_ASSESSMENTS : "uses"
    COMPLAINTS ||--o{ COMPLAINT_ASSIGNMENTS : "assigned_via"
    DEPARTMENTS ||--o{ COMPLAINT_ASSIGNMENTS : "handles"
    USERS ||--o{ COMPLAINT_ASSIGNMENTS : "assigns"
    COMPLAINTS ||--o{ STATUS_HISTORY : "tracks"
    USERS ||--o{ STATUS_HISTORY : "changed_by"
    USERS ||--o{ NOTIFICATIONS : "receives"
    COMPLAINTS ||--o{ NOTIFICATIONS : "references"
    USERS ||--o{ AUDIT_LOGS : "actor"
```

---

## 2. Table Definitions

### 2.1 `roles`
| Column | Type | Constraints | Notes |
|---|---|---|---|
| `id` | `SERIAL / INTEGER` | `PK` | |
| `name` | `VARCHAR(32)` | `UNIQUE, NOT NULL` | `citizen`, `officer`, `admin` |
| `description` | `VARCHAR(255)` | | |
| `created_at` | `TIMESTAMPTZ` | `NOT NULL, DEFAULT now()` | |

### 2.2 `departments`
| Column | Type | Constraints | Notes |
|---|---|---|---|
| `id` | `SERIAL / INTEGER` | `PK` | |
| `code` | `VARCHAR(32)` | `UNIQUE, NOT NULL` | e.g., `ROADS`, `SANITATION`, `WATER`, `ELECTRICAL`, `DRAINAGE`, `INFRA` |
| `name` | `VARCHAR(120)` | `UNIQUE, NOT NULL` | |
| `description` | `TEXT` | | |
| `contact_email` | `VARCHAR(255)` | | |
| `is_active` | `BOOLEAN` | `NOT NULL, DEFAULT true` | |
| `created_at` | `TIMESTAMPTZ` | `NOT NULL, DEFAULT now()` | |

### 2.3 `users`
| Column | Type | Constraints | Notes |
|---|---|---|---|
| `id` | `UUID` | `PK` | |
| `email` | `VARCHAR(255)` | `UNIQUE, NOT NULL, INDEX` | Normalized lowercase |
| `password_hash` | `VARCHAR(255)` | `NOT NULL` | Argon2/bcrypt hash |
| `full_name` | `VARCHAR(150)` | `NOT NULL` | |
| `phone` | `VARCHAR(30)` | | Optional contact |
| `role_id` | `INTEGER` | `FK -> roles.id, NOT NULL, INDEX` | |
| `department_id` | `INTEGER` | `FK -> departments.id, NULLABLE` | Set for Municipal Officers |
| `is_active` | `BOOLEAN` | `NOT NULL, DEFAULT true` | |
| `created_at` | `TIMESTAMPTZ` | `NOT NULL, DEFAULT now()` | |
| `updated_at` | `TIMESTAMPTZ` | `NOT NULL, DEFAULT now()` | |

### 2.4 `issue_categories`
| Column | Type | Constraints | Notes |
|---|---|---|---|
| `id` | `SERIAL / INTEGER` | `PK` | |
| `slug` | `VARCHAR(64)` | `UNIQUE, NOT NULL` | One of the 8 supported slugs |
| `name` | `VARCHAR(120)` | `NOT NULL` | Display label |
| `description` | `TEXT` | | |
| `default_department_id` | `INTEGER` | `FK -> departments.id, NULLABLE` | Suggested routing department |
| `base_severity_score` | `NUMERIC(5,2)` | `NOT NULL, DEFAULT 50.0` | Baseline severity `[0..100]` |
| `safety_risk_weight` | `NUMERIC(5,2)` | `NOT NULL, DEFAULT 50.0` | Baseline safety score `[0..100]` |

### 2.5 `locations`
| Column | Type | Constraints | Notes |
|---|---|---|---|
| `id` | `UUID` | `PK` | |
| `latitude` | `DOUBLE PRECISION` | `NOT NULL` | Range `[-90, 90]` |
| `longitude` | `DOUBLE PRECISION` | `NOT NULL` | Range `[-180, 180]` |
| `geom` | `GEOGRAPHY(Point, 4326)` | `INDEX (GIST)` | Populated on PostgreSQL+PostGIS |
| `address` | `VARCHAR(500)` | | Street/formatted address |
| `ward_or_area` | `VARCHAR(120)` | `INDEX` | Area/neighborhood for analytics |
| `city` | `VARCHAR(120)` | | |
| `postal_code` | `VARCHAR(32)` | | |
| `sensitivity_zone` | `VARCHAR(64)` | `NOT NULL, DEFAULT 'standard'` | `standard`, `school_zone`, `hospital_zone`, `major_arterial`, `industrial` |
| `created_at` | `TIMESTAMPTZ` | `NOT NULL, DEFAULT now()` | |

### 2.6 `complaints`
| Column | Type | Constraints | Notes |
|---|---|---|---|
| `id` | `UUID` | `PK` | |
| `complaint_code` | `VARCHAR(32)` | `UNIQUE, NOT NULL, INDEX` | Human-readable e.g. `CIV-2026-0001` |
| `citizen_id` | `UUID` | `FK -> users.id, NOT NULL, INDEX` | |
| `category_id` | `INTEGER` | `FK -> issue_categories.id, NOT NULL, INDEX` | Confirmed or selected category |
| `ai_predicted_category_id` | `INTEGER` | `FK -> issue_categories.id, NULLABLE` | Raw AI suggestion |
| `ai_confidence` | `NUMERIC(5,4)` | `NULLABLE` | `[0.0000..1.0000]` |
| `ai_inference_source` | `VARCHAR(32)` | `NOT NULL, DEFAULT 'manual'` | `trained_model`, `rule_based_fallback`, `manual` |
| `location_id` | `UUID` | `FK -> locations.id, UNIQUE, NOT NULL` | |
| `title` | `VARCHAR(200)` | | Optional concise summary |
| `description` | `TEXT` | `NOT NULL` | |
| `status` | `VARCHAR(32)` | `NOT NULL, INDEX` | `Submitted`, `Under Review`, `Assigned`, `In Progress`, `Resolved`, `Rejected` |
| `assigned_department_id` | `INTEGER` | `FK -> departments.id, NULLABLE, INDEX` | |
| `parent_complaint_id` | `UUID` | `FK -> complaints.id, NULLABLE, INDEX` | Linked canonical issue if confirmed duplicate |
| `report_count` | `INTEGER` | `NOT NULL, DEFAULT 1` | Aggregated count including confirmed duplicates |
| `current_severity_score` | `NUMERIC(5,2)` | `NOT NULL, DEFAULT 0` | `[0..100]` |
| `current_priority_score` | `NUMERIC(5,2)` | `NOT NULL, DEFAULT 0, INDEX` | `[0..100]` |
| `current_priority_level` | `VARCHAR(16)` | `NOT NULL, INDEX` | `Critical`, `High`, `Medium`, `Low` |
| `is_priority_overridden` | `BOOLEAN` | `NOT NULL, DEFAULT false` | |
| `escalation_eligible` | `BOOLEAN` | `NOT NULL, DEFAULT false` | |
| `resolution_remarks` | `TEXT` | | |
| `resolved_at` | `TIMESTAMPTZ` | `NULLABLE` | |
| `created_at` | `TIMESTAMPTZ` | `NOT NULL, DEFAULT now(), INDEX` | |
| `updated_at` | `TIMESTAMPTZ` | `NOT NULL, DEFAULT now()` | |

### 2.7 `complaint_images`
| Column | Type | Constraints | Notes |
|---|---|---|---|
| `id` | `UUID` | `PK` | |
| `complaint_id` | `UUID` | `FK -> complaints.id ON DELETE CASCADE, NOT NULL, INDEX` | |
| `image_type` | `VARCHAR(16)` | `NOT NULL` | `before` or `after` |
| `file_url` | `VARCHAR(500)` | `NOT NULL` | |
| `storage_key` | `VARCHAR(255)` | `NOT NULL` | |
| `mime_type` | `VARCHAR(64)` | `NOT NULL` | |
| `file_size_bytes` | `INTEGER` | `NOT NULL` | |
| `perceptual_hash` | `VARCHAR(64)` | `INDEX` | 64-bit hex pHash for similarity |
| `embedding_json` | `JSONB / TEXT` | `NULLABLE` | Optional compact feature vector |
| `uploaded_by` | `UUID` | `FK -> users.id, NOT NULL` | |
| `created_at` | `TIMESTAMPTZ` | `NOT NULL, DEFAULT now()` | |

### 2.8 `duplicate_relationships`
| Column | Type | Constraints | Notes |
|---|---|---|---|
| `id` | `UUID` | `PK` | |
| `source_complaint_id` | `UUID` | `FK -> complaints.id, NOT NULL, INDEX` | Newly submitted complaint |
| `target_complaint_id` | `UUID` | `FK -> complaints.id, NOT NULL, INDEX` | Existing nearby complaint |
| `distance_meters` | `NUMERIC(10,2)` | `NOT NULL` | |
| `category_similarity` | `NUMERIC(5,4)` | `NOT NULL` | |
| `image_similarity` | `NUMERIC(5,4)` | `NULLABLE` | |
| `text_similarity` | `NUMERIC(5,4)` | `NOT NULL` | |
| `composite_score` | `NUMERIC(5,4)` | `NOT NULL` | Overall duplicate confidence `[0..1]` |
| `review_status` | `VARCHAR(24)` | `NOT NULL, DEFAULT 'pending_review'` | `pending_review`, `confirmed_duplicate`, `dismissed` |
| `reviewed_by` | `UUID` | `FK -> users.id, NULLABLE` | |
| `review_notes` | `TEXT` | | |
| `reviewed_at` | `TIMESTAMPTZ` | `NULLABLE` | |
| `created_at` | `TIMESTAMPTZ` | `NOT NULL, DEFAULT now()` | |
| *Unique constraint* | `(source_complaint_id, target_complaint_id)` | | Prevents duplicate edge rows |

### 2.9 `priority_configs`
| Column | Type | Constraints | Notes |
|---|---|---|---|
| `id` | `SERIAL / INTEGER` | `PK` | |
| `name` | `VARCHAR(64)` | `UNIQUE, NOT NULL` | e.g., `default` |
| `weight_severity` | `NUMERIC(4,3)` | `NOT NULL, DEFAULT 0.300` | |
| `weight_frequency` | `NUMERIC(4,3)` | `NOT NULL, DEFAULT 0.200` | |
| `weight_safety` | `NUMERIC(4,3)` | `NOT NULL, DEFAULT 0.250` | |
| `weight_age` | `NUMERIC(4,3)` | `NOT NULL, DEFAULT 0.100` | |
| `weight_location` | `NUMERIC(4,3)` | `NOT NULL, DEFAULT 0.150` | |
| `threshold_critical` | `NUMERIC(5,2)` | `NOT NULL, DEFAULT 80.0` | |
| `threshold_high` | `NUMERIC(5,2)` | `NOT NULL, DEFAULT 60.0` | |
| `threshold_medium` | `NUMERIC(5,2)` | `NOT NULL, DEFAULT 40.0` | |
| `duplicate_radius_meters` | `INTEGER` | `NOT NULL, DEFAULT 250` | |
| `duplicate_score_threshold` | `NUMERIC(4,3)` | `NOT NULL, DEFAULT 0.650` | |
| `is_active` | `BOOLEAN` | `NOT NULL, DEFAULT true` | |
| `updated_by` | `UUID` | `FK -> users.id, NULLABLE` | |
| `updated_at` | `TIMESTAMPTZ` | `NOT NULL, DEFAULT now()` | |

### 2.10 `priority_assessments`
| Column | Type | Constraints | Notes |
|---|---|---|---|
| `id` | `UUID` | `PK` | |
| `complaint_id` | `UUID` | `FK -> complaints.id, NOT NULL, INDEX` | |
| `config_id` | `INTEGER` | `FK -> priority_configs.id, NULLABLE` | |
| `severity_score` | `NUMERIC(5,2)` | `NOT NULL` | Normalized `[0..100]` |
| `frequency_score` | `NUMERIC(5,2)` | `NOT NULL` | Normalized `[0..100]` |
| `safety_score` | `NUMERIC(5,2)` | `NOT NULL` | Normalized `[0..100]` |
| `age_score` | `NUMERIC(5,2)` | `NOT NULL` | Normalized `[0..100]` |
| `location_score` | `NUMERIC(5,2)` | `NOT NULL` | Normalized `[0..100]` |
| `final_score` | `NUMERIC(5,2)` | `NOT NULL` | `[0..100]` |
| `priority_level` | `VARCHAR(16)` | `NOT NULL` | `Critical`, `High`, `Medium`, `Low` |
| `explanation_json` | `JSONB / TEXT` | `NOT NULL` | Detailed breakdown & reasons |
| `is_manual_override` | `BOOLEAN` | `NOT NULL, DEFAULT false` | |
| `override_reason` | `TEXT` | | Mandatory when `is_manual_override = true` |
| `assessed_by` | `UUID` | `FK -> users.id, NULLABLE` | `NULL` for automated engine |
| `created_at` | `TIMESTAMPTZ` | `NOT NULL, DEFAULT now()` | |

### 2.11 `complaint_assignments`
| Column | Type | Constraints | Notes |
|---|---|---|---|
| `id` | `UUID` | `PK` | |
| `complaint_id` | `UUID` | `FK -> complaints.id, NOT NULL, INDEX` | |
| `department_id` | `INTEGER` | `FK -> departments.id, NOT NULL, INDEX` | |
| `assigned_by` | `UUID` | `FK -> users.id, NOT NULL` | Officer/Admin |
| `assigned_officer_id` | `UUID` | `FK -> users.id, NULLABLE` | Optional specific assignee |
| `notes` | `TEXT` | | |
| `assigned_at` | `TIMESTAMPTZ` | `NOT NULL, DEFAULT now()` | |

### 2.12 `status_history`
| Column | Type | Constraints | Notes |
|---|---|---|---|
| `id` | `UUID` | `PK` | |
| `complaint_id` | `UUID` | `FK -> complaints.id, NOT NULL, INDEX` | |
| `previous_status` | `VARCHAR(32)` | `NULLABLE` | `NULL` on initial submission |
| `new_status` | `VARCHAR(32)` | `NOT NULL` | |
| `changed_by` | `UUID` | `FK -> users.id, NOT NULL` | |
| `remarks` | `TEXT` | | Public/citizen-visible progress note |
| `internal_notes` | `TEXT` | | Officer/Admin internal note |
| `created_at` | `TIMESTAMPTZ` | `NOT NULL, DEFAULT now()` | |

### 2.13 `notifications`
| Column | Type | Constraints | Notes |
|---|---|---|---|
| `id` | `UUID` | `PK` | |
| `user_id` | `UUID` | `FK -> users.id, NOT NULL, INDEX` | Recipient |
| `complaint_id` | `UUID` | `FK -> complaints.id, NULLABLE` | |
| `event_type` | `VARCHAR(64)` | `NOT NULL` | `complaint_submitted`, `status_updated`, `department_assigned`, `complaint_resolved`, `high_priority_alert` |
| `title` | `VARCHAR(200)` | `NOT NULL` | |
| `message` | `TEXT` | `NOT NULL` | |
| `is_read` | `BOOLEAN` | `NOT NULL, DEFAULT false, INDEX` | |
| `created_at` | `TIMESTAMPTZ` | `NOT NULL, DEFAULT now()` | |

### 2.14 `audit_logs`
| Column | Type | Constraints | Notes |
|---|---|---|---|
| `id` | `UUID` | `PK` | |
| `actor_id` | `UUID` | `FK -> users.id, NULLABLE, INDEX` | |
| `action` | `VARCHAR(80)` | `NOT NULL, INDEX` | e.g., `PRIORITY_OVERRIDE`, `DUPLICATE_CONFIRMED`, `CONFIG_UPDATED`, `ROLE_CHANGED` |
| `entity_type` | `VARCHAR(64)` | `NOT NULL` | |
| `entity_id` | `VARCHAR(64)` | `NOT NULL` | |
| `before_state` | `JSONB / TEXT` | `NULLABLE` | |
| `after_state` | `JSONB / TEXT` | `NULLABLE` | |
| `reason` | `TEXT` | `NULLABLE` | |
| `ip_address` | `VARCHAR(64)` | `NULLABLE` | |
| `created_at` | `TIMESTAMPTZ` | `NOT NULL, DEFAULT now(), INDEX` | |

---

## 3. Migration History
- *No migrations executed yet (Phase 0 Planning).*
