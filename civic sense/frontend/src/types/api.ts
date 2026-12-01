export type RoleName = 'citizen' | 'officer' | 'admin'

export type PriorityLevel = 'Critical' | 'High' | 'Medium' | 'Low'

export type ComplaintStatus =
  | 'Submitted'
  | 'Under Review'
  | 'Assigned'
  | 'In Progress'
  | 'Resolved'
  | 'Rejected'

export interface DepartmentBrief {
  id: number
  code: string
  name: string
}

export interface User {
  id: string
  email: string
  full_name: string
  phone?: string | null
  role: RoleName
  department?: DepartmentBrief | null
  is_active: boolean
  created_at: string
}

export interface TokenResponse {
  access_token: string
  token_type: string
  user: User
}

export interface Category {
  id: number
  slug: string
  name: string
  description?: string | null
  default_department_id?: number | null
  base_severity_score: number
  safety_risk_weight: number
}

export interface Department {
  id: number
  code: string
  name: string
  description?: string | null
  contact_email?: string | null
  is_active: boolean
}

export interface AIPredictionCandidate {
  slug: string
  name: string
  confidence: number
}

export interface ImageAnalysisResponse {
  predicted_category_slug?: string | null
  predicted_category_name?: string | null
  confidence: number
  inference_source: string
  model_version: string
  is_trained_model: boolean
  top_predictions: AIPredictionCandidate[]
  perceptual_hash?: string | null
  embedding?: number[] | null
  fallback_reason?: string | null
  staged_file_url?: string | null
  staged_storage_key?: string | null
  mime_type?: string | null
  file_size_bytes?: number | null
}

export interface ComplaintImage {
  id: string
  image_type: 'before' | 'after'
  file_url: string
  mime_type: string
  file_size_bytes: number
  perceptual_hash?: string | null
  created_at: string
}

export interface LocationInfo {
  id: string
  latitude: number
  longitude: number
  address?: string | null
  ward_or_area?: string | null
  city?: string | null
  postal_code?: string | null
  sensitivity_zone: string
}

export interface PriorityFactorDetail {
  score: number
  weight: number
  contribution: number
  report_count?: number
  hours_elapsed?: number
  sensitivity_zone?: string
}

export interface PriorityAssessment {
  id: string
  severity_score: number
  frequency_score: number
  safety_score: number
  age_score: number
  location_score: number
  final_score: number
  priority_level: PriorityLevel
  explanation_json: {
    formula?: string
    ai_confidence_used?: boolean
    escalation_eligible?: boolean
    escalation_floor_applied?: boolean
    manual_override?: boolean
    factors?: Record<string, PriorityFactorDetail>
    reasons?: string[]
  }
  is_manual_override: boolean
  override_reason?: string | null
  created_at: string
}

export interface StatusHistoryItem {
  id: string
  previous_status?: string | null
  new_status: ComplaintStatus
  changed_by_name: string
  changed_by_role: string
  remarks?: string | null
  internal_notes?: string | null
  created_at: string
}

export interface ComplaintSummary {
  id: string
  complaint_code: string
  title?: string | null
  description: string
  category_slug: string
  category_name: string
  status: ComplaintStatus
  current_severity_score: number
  current_priority_score: number
  current_priority_level: PriorityLevel
  is_priority_overridden: boolean
  escalation_eligible: boolean
  report_count: number
  ai_predicted_category_slug?: string | null
  ai_confidence?: number | null
  ai_inference_source: string
  assigned_department_name?: string | null
  assigned_department_id?: number | null
  parent_complaint_id?: string | null
  latitude: number
  longitude: number
  address?: string | null
  ward_or_area?: string | null
  sensitivity_zone: string
  thumbnail_url?: string | null
  citizen_name?: string | null
  pending_duplicates_count: number
  created_at: string
  updated_at: string
}

export interface ComplaintDetail extends ComplaintSummary {
  citizen_id: string
  resolution_remarks?: string | null
  resolved_at?: string | null
  location: LocationInfo
  images: ComplaintImage[]
  latest_priority_assessment?: PriorityAssessment | null
  priority_history: PriorityAssessment[]
  status_history: StatusHistoryItem[]
}

export interface MapMarker {
  id: string
  complaint_code: string
  title?: string | null
  category_slug: string
  category_name: string
  status: ComplaintStatus
  priority_score: number
  priority_level: PriorityLevel
  report_count: number
  latitude: number
  longitude: number
  address?: string | null
  ward_or_area?: string | null
  thumbnail_url?: string | null
  created_at: string
}

export interface DuplicateCandidate {
  id: string
  source_complaint_id: string
  source_complaint_code: string
  source_description: string
  source_category_name: string
  source_thumbnail_url?: string | null
  target_complaint_id: string
  target_complaint_code: string
  target_description: string
  target_category_name: string
  target_thumbnail_url?: string | null
  distance_meters: number
  category_similarity: number
  image_similarity?: number | null
  text_similarity: number
  composite_score: number
  review_status: 'pending_review' | 'confirmed_duplicate' | 'dismissed'
  review_notes?: string | null
  created_at: string
}

export interface NotificationItem {
  id: string
  complaint_id?: string | null
  event_type: string
  title: string
  message: string
  is_read: boolean
  created_at: string
}

export interface NotificationListResponse {
  unread_count: number
  items: NotificationItem[]
}

export interface PriorityConfig {
  id: number
  name: string
  weight_severity: number
  weight_frequency: number
  weight_safety: number
  weight_age: number
  weight_location: number
  threshold_critical: number
  threshold_high: number
  threshold_medium: number
  duplicate_radius_meters: number
  duplicate_score_threshold: number
  updated_at: string
}

export interface AnalyticsResponse {
  kpis: {
    total_complaints: number
    pending_complaints: number
    resolved_complaints: number
    critical_complaints: number
    avg_resolution_hours: number
    resolution_rate_pct: number
  }
  category_distribution: { category: string; count: number }[]
  area_distribution: { area: string; count: number }[]
  monthly_trends: { month: string; submitted: number; resolved: number }[]
  department_performance: {
    department: string
    total: number
    resolved: number
    pending: number
    resolution_rate_pct: number
    avg_resolution_hours: number
  }[]
  priority_distribution: { level: PriorityLevel; count: number }[]
  status_distribution: { status: string; count: number }[]
  duplicate_stats: {
    total_flagged: number
    pending_review: number
    confirmed: number
    dismissed: number
    linked_child_complaints: number
  }
}

export interface AuditLogItem {
  id: string
  actor_email?: string | null
  actor_name?: string | null
  action: string
  entity_type: string
  entity_id: string
  before_state?: Record<string, unknown> | null
  after_state?: Record<string, unknown> | null
  reason?: string | null
  created_at: string
}
