import type {
  AnalyticsResponse,
  AuditLogItem,
  Category,
  ComplaintDetail,
  ComplaintImage,
  ComplaintSummary,
  Department,
  DuplicateCandidate,
  ImageAnalysisResponse,
  MapMarker,
  NotificationListResponse,
  PriorityConfig,
  TokenResponse,
  User,
} from '../types/api'

const API_BASE = import.meta.env.VITE_API_BASE_URL || '/api/v1'
const MEDIA_BASE = import.meta.env.VITE_MEDIA_BASE_URL || ''

const TOKEN_KEY = 'civicpulse_access_token'

export function getStoredToken(): string | null {
  return localStorage.getItem(TOKEN_KEY)
}

export function setStoredToken(token: string | null): void {
  if (token) {
    localStorage.setItem(TOKEN_KEY, token)
  } else {
    localStorage.removeItem(TOKEN_KEY)
  }
}

export function resolveMediaUrl(url: string | null | undefined): string {
  if (!url) return ''
  if (url.startsWith('http://') || url.startsWith('https://')) return url
  return `${MEDIA_BASE}${url}`
}

export class ApiError extends Error {
  status: number
  constructor(status: number, message: string) {
    super(message)
    this.status = status
  }
}

async function request<T>(path: string, options: RequestInit = {}): Promise<T> {
  const token = getStoredToken()
  const headers = new Headers(options.headers || {})

  if (token && !headers.has('Authorization')) {
    headers.set('Authorization', `Bearer ${token}`)
  }
  if (!(options.body instanceof FormData) && !headers.has('Content-Type') && options.body) {
    headers.set('Content-Type', 'application/json')
  }

  const res = await fetch(`${API_BASE}${path}`, {
    ...options,
    headers,
  })

  if (!res.ok) {
    let msg = `Request failed (${res.status})`
    try {
      const data = await res.json()
      msg = data.detail || data?.error?.message || msg
    } catch {
      // ignore json parse error
    }
    throw new ApiError(res.status, msg)
  }

  return res.json() as Promise<T>
}

export const api = {
  // Auth
  register: (payload: { email: string; password: string; full_name: string; phone?: string }) =>
    request<TokenResponse>('/auth/register', { method: 'POST', body: JSON.stringify(payload) }),
  login: (payload: { email: string; password: string }) =>
    request<TokenResponse>('/auth/login', { method: 'POST', body: JSON.stringify(payload) }),
  logout: () => request<{ message: string }>('/auth/logout', { method: 'POST' }),
  getMe: () => request<User>('/auth/me'),
  updateMe: (payload: {
    full_name?: string
    phone?: string
    current_password?: string
    new_password?: string
  }) => request<User>('/auth/me', { method: 'PATCH', body: JSON.stringify(payload) }),

  // Reference
  getCategories: () => request<Category[]>('/categories'),
  getDepartments: () => request<Department[]>('/departments'),

  // Complaints & AI
  analyzeImage: (file: File) => {
    const fd = new FormData()
    fd.append('file', file)
    return request<ImageAnalysisResponse>('/complaints/analyze-image', {
      method: 'POST',
      body: fd,
    })
  },
  createComplaint: (formData: FormData) =>
    request<ComplaintDetail>('/complaints', { method: 'POST', body: formData }),
  listComplaints: (params: Record<string, string | number | undefined> = {}) => {
    const sp = new URLSearchParams()
    Object.entries(params).forEach(([k, v]) => {
      if (v !== undefined && v !== '') sp.set(k, String(v))
    })
    const qs = sp.toString()
    return request<ComplaintSummary[]>(`/complaints${qs ? `?${qs}` : ''}`)
  },
  getMapMarkers: (params: Record<string, string | number | undefined> = {}) => {
    const sp = new URLSearchParams()
    Object.entries(params).forEach(([k, v]) => {
      if (v !== undefined && v !== '') sp.set(k, String(v))
    })
    const qs = sp.toString()
    return request<MapMarker[]>(`/complaints/map${qs ? `?${qs}` : ''}`)
  },
  getComplaintDetail: (id: string) => request<ComplaintDetail>(`/complaints/${id}`),
  trackComplaint: (code: string) =>
    request<ComplaintDetail>(`/complaints/track/${encodeURIComponent(code)}`),

  // Officer
  assignComplaint: (
    id: string,
    payload: { department_id: number; assigned_officer_id?: string; notes?: string }
  ) => request<ComplaintDetail>(`/complaints/${id}/assign`, { method: 'POST', body: JSON.stringify(payload) }),
  updateStatus: (
    id: string,
    payload: { new_status: string; remarks?: string; internal_notes?: string }
  ) => request<ComplaintDetail>(`/complaints/${id}/status`, { method: 'PATCH', body: JSON.stringify(payload) }),
  uploadAfterImage: (id: string, file: File) => {
    const fd = new FormData()
    fd.append('file', file)
    return request<ComplaintImage>(`/complaints/${id}/after-image`, {
      method: 'POST',
      body: fd,
    })
  },
  overridePriority: (id: string, payload: { new_score: number; reason: string }) =>
    request<ComplaintDetail>(`/complaints/${id}/priority-override`, {
      method: 'POST',
      body: JSON.stringify(payload),
    }),
  listDuplicates: (reviewStatus = 'pending_review') =>
    request<DuplicateCandidate[]>(`/duplicates?review_status=${encodeURIComponent(reviewStatus)}`),
  reviewDuplicate: (id: string, payload: { decision: 'confirmed_duplicate' | 'dismissed'; notes?: string }) =>
    request<DuplicateCandidate>(`/duplicates/${id}/review`, {
      method: 'POST',
      body: JSON.stringify(payload),
    }),

  // Admin
  getAnalytics: (params: Record<string, string | number | undefined> = {}) => {
    const sp = new URLSearchParams()
    Object.entries(params).forEach(([k, v]) => {
      if (v !== undefined && v !== '') sp.set(k, String(v))
    })
    const qs = sp.toString()
    return request<AnalyticsResponse>(`/admin/analytics${qs ? `?${qs}` : ''}`)
  },
  getPriorityConfig: () => request<PriorityConfig>('/admin/priority-config'),
  updatePriorityConfig: (payload: Omit<PriorityConfig, 'id' | 'name' | 'updated_at'>) =>
    request<PriorityConfig>('/admin/priority-config', {
      method: 'PUT',
      body: JSON.stringify(payload),
    }),
  listUsers: () => request<User[]>('/admin/users'),
  updateUser: (id: string, payload: { role_name?: string; department_id?: number; is_active?: boolean }) =>
    request<User>(`/admin/users/${id}`, { method: 'PATCH', body: JSON.stringify(payload) }),
  listAuditLogs: (limit = 100) => request<AuditLogItem[]>(`/admin/audit-logs?limit=${limit}`),

  // Notifications
  getNotifications: () => request<NotificationListResponse>('/notifications'),
  markNotificationRead: (id: string) =>
    request(`/notifications/${id}/read`, { method: 'PATCH' }),
  markAllNotificationsRead: () => request('/notifications/read-all', { method: 'POST' }),
}
