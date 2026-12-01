import { useEffect, useState } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Legend,
  Line,
  LineChart,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import { BarChart3, ClipboardList, Settings, Users } from 'lucide-react'
import { ErrorState, LoadingState } from '../components/ui/States'
import { useToast } from '../context/ToastContext'
import { api } from '../lib/api'
import { formatDateTime } from '../lib/utils'

const PRIORITY_COLORS: Record<string, string> = {
  Critical: '#dc2626',
  High: '#ea580c',
  Medium: '#d97706',
  Low: '#64748b',
}

export function AdminDashboardPage() {
  const [tab, setTab] = useState<'analytics' | 'config' | 'users' | 'audit'>('analytics')
  const { showToast } = useToast()
  const queryClient = useQueryClient()

  // Analytics filters
  const [dateFrom, setDateFrom] = useState('')
  const [dateTo, setDateTo] = useState('')
  const [ward, setWard] = useState('')
  const [categorySlug, setCategorySlug] = useState('')
  const [departmentId, setDepartmentId] = useState('')
  const [status, setStatus] = useState('')

  const { data: categories } = useQuery({ queryKey: ['categories'], queryFn: api.getCategories })
  const { data: departments } = useQuery({ queryKey: ['departments'], queryFn: api.getDepartments })

  const { data: analytics, isLoading, error, refetch } = useQuery({
    queryKey: ['admin-analytics', dateFrom, dateTo, ward, categorySlug, departmentId, status],
    queryFn: () =>
      api.getAnalytics({
        date_from: dateFrom ? new Date(dateFrom).toISOString() : undefined,
        date_to: dateTo ? new Date(dateTo).toISOString() : undefined,
        ward: ward || undefined,
        category_slug: categorySlug || undefined,
        department_id: departmentId ? Number(departmentId) : undefined,
        status: status || undefined,
      }),
    enabled: tab === 'analytics',
  })

  const { data: config } = useQuery({
    queryKey: ['priority-config'],
    queryFn: api.getPriorityConfig,
    enabled: tab === 'config',
  })

  const { data: users } = useQuery({
    queryKey: ['admin-users'],
    queryFn: api.listUsers,
    enabled: tab === 'users',
  })

  const { data: auditLogs } = useQuery({
    queryKey: ['admin-audit-logs'],
    queryFn: () => api.listAuditLogs(100),
    enabled: tab === 'audit',
  })

  const [cfgForm, setCfgForm] = useState({
    weight_severity: 0.3,
    weight_frequency: 0.2,
    weight_safety: 0.25,
    weight_age: 0.1,
    weight_location: 0.15,
    threshold_critical: 80,
    threshold_high: 60,
    threshold_medium: 40,
    duplicate_radius_meters: 250,
    duplicate_score_threshold: 0.6,
  })

  useEffect(() => {
    if (config) {
      setCfgForm({
        weight_severity: config.weight_severity,
        weight_frequency: config.weight_frequency,
        weight_safety: config.weight_safety,
        weight_age: config.weight_age,
        weight_location: config.weight_location,
        threshold_critical: config.threshold_critical,
        threshold_high: config.threshold_high,
        threshold_medium: config.threshold_medium,
        duplicate_radius_meters: config.duplicate_radius_meters,
        duplicate_score_threshold: config.duplicate_score_threshold,
      })
    }
  }, [config])

  const saveConfigMut = useMutation({
    mutationFn: () => api.updatePriorityConfig(cfgForm),
    onSuccess: () => {
      showToast('success', 'Configuration updated', 'Priority & duplicate parameters saved.')
      queryClient.invalidateQueries({ queryKey: ['priority-config'] })
    },
    onError: (e: Error) => showToast('error', 'Validation error', e.message),
  })

  const updateUserMut = useMutation({
    mutationFn: ({ id, role_name, is_active }: { id: string; role_name?: string; is_active?: boolean }) =>
      api.updateUser(id, { role_name, is_active }),
    onSuccess: () => {
      showToast('success', 'User updated')
      queryClient.invalidateQueries({ queryKey: ['admin-users'] })
    },
    onError: (e: Error) => showToast('error', 'Update failed', e.message),
  })

  const weightsSum =
    cfgForm.weight_severity +
    cfgForm.weight_frequency +
    cfgForm.weight_safety +
    cfgForm.weight_age +
    cfgForm.weight_location

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">Administrator Governance & Analytics</h1>
          <p className="text-sm text-slate-600">
            Live database metrics, municipal performance evaluation, priority tuning, and audit logs.
          </p>
        </div>

        <div className="flex flex-wrap gap-2 rounded-xl border border-slate-200 bg-white p-1">
          {[
            { id: 'analytics', label: 'Analytics', icon: <BarChart3 className="h-4 w-4" /> },
            { id: 'config', label: 'Priority & AI Config', icon: <Settings className="h-4 w-4" /> },
            { id: 'users', label: 'Users & Roles', icon: <Users className="h-4 w-4" /> },
            { id: 'audit', label: 'Audit Logs', icon: <ClipboardList className="h-4 w-4" /> },
          ].map((t) => (
            <button
              key={t.id}
              type="button"
              onClick={() => setTab(t.id as typeof tab)}
              className={`inline-flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-xs font-semibold transition ${
                tab === t.id ? 'bg-slate-900 text-white' : 'text-slate-600 hover:bg-slate-100'
              }`}
            >
              {t.icon}
              {t.label}
            </button>
          ))}
        </div>
      </div>

      {tab === 'analytics' && (
        <>
          {/* Multi-axis filters */}
          <div className="grid gap-3 rounded-2xl border border-slate-200 bg-white p-4 shadow-sm sm:grid-cols-6">
            <input
              type="date"
              value={dateFrom}
              onChange={(e) => setDateFrom(e.target.value)}
              aria-label="Date from"
              className="rounded-xl border border-slate-300 px-3 py-2 text-xs"
            />
            <input
              type="date"
              value={dateTo}
              onChange={(e) => setDateTo(e.target.value)}
              aria-label="Date to"
              className="rounded-xl border border-slate-300 px-3 py-2 text-xs"
            />
            <input
              type="text"
              value={ward}
              onChange={(e) => setWard(e.target.value)}
              placeholder="Filter ward / area..."
              className="rounded-xl border border-slate-300 px-3 py-2 text-xs"
            />
            <select
              value={categorySlug}
              onChange={(e) => setCategorySlug(e.target.value)}
              className="rounded-xl border border-slate-300 px-3 py-2 text-xs"
            >
              <option value="">All Categories</option>
              {categories?.map((c) => (
                <option key={c.slug} value={c.slug}>
                  {c.name}
                </option>
              ))}
            </select>
            <select
              value={departmentId}
              onChange={(e) => setDepartmentId(e.target.value)}
              className="rounded-xl border border-slate-300 px-3 py-2 text-xs"
            >
              <option value="">All Departments</option>
              {departments?.map((d) => (
                <option key={d.id} value={d.id}>
                  {d.name}
                </option>
              ))}
            </select>
            <select
              value={status}
              onChange={(e) => setStatus(e.target.value)}
              className="rounded-xl border border-slate-300 px-3 py-2 text-xs"
            >
              <option value="">All Statuses</option>
              <option value="Submitted">Submitted</option>
              <option value="Under Review">Under Review</option>
              <option value="Assigned">Assigned</option>
              <option value="In Progress">In Progress</option>
              <option value="Resolved">Resolved</option>
              <option value="Rejected">Rejected</option>
            </select>
          </div>

          {isLoading && <LoadingState label="Computing live analytics from database..." />}
          {error && <ErrorState message={(error as Error).message} onRetry={refetch} />}

          {analytics && (
            <div className="space-y-6">
              {/* KPI cards */}
              <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-5">
                {[
                  { label: 'Total Complaints', val: analytics.kpis.total_complaints, cls: 'text-slate-900' },
                  { label: 'Pending Action', val: analytics.kpis.pending_complaints, cls: 'text-blue-600' },
                  {
                    label: 'Resolved',
                    val: `${analytics.kpis.resolved_complaints} (${analytics.kpis.resolution_rate_pct}%)`,
                    cls: 'text-emerald-600',
                  },
                  { label: 'Active Critical', val: analytics.kpis.critical_complaints, cls: 'text-red-600' },
                  {
                    label: 'Avg Resolution Time',
                    val: `${analytics.kpis.avg_resolution_hours}h`,
                    cls: 'text-indigo-600',
                  },
                ].map((k) => (
                  <div key={k.label} className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
                    <p className="text-xs font-semibold uppercase tracking-wide text-slate-500">{k.label}</p>
                    <p className={`mt-2 text-2xl font-extrabold ${k.cls}`}>{k.val}</p>
                  </div>
                ))}
              </div>

              {/* Charts Row 1 */}
              <div className="grid gap-6 lg:grid-cols-2">
                <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
                  <h3 className="text-sm font-bold text-slate-900">Category Distribution</h3>
                  <div className="mt-4 h-72">
                    <ResponsiveContainer width="100%" height="100%">
                      <BarChart data={analytics.category_distribution} layout="vertical" margin={{ left: 20 }}>
                        <CartesianGrid strokeDasharray="3 3" />
                        <XAxis type="number" allowDecimals={false} />
                        <YAxis type="category" dataKey="category" width={150} tick={{ fontSize: 11 }} />
                        <Tooltip />
                        <Bar dataKey="count" fill="#2563eb" radius={[0, 6, 6, 0]} />
                      </BarChart>
                    </ResponsiveContainer>
                  </div>
                </div>

                <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
                  <h3 className="text-sm font-bold text-slate-900">Priority Level Distribution</h3>
                  <div className="mt-4 h-72">
                    <ResponsiveContainer width="100%" height="100%">
                      <PieChart>
                        <Pie
                          data={analytics.priority_distribution}
                          dataKey="count"
                          nameKey="level"
                          cx="50%"
                          cy="50%"
                          innerRadius={55}
                          outerRadius={95}
                          label
                        >
                          {analytics.priority_distribution.map((entry) => (
                            <Cell key={entry.level} fill={PRIORITY_COLORS[entry.level] || '#64748b'} />
                          ))}
                        </Pie>
                        <Tooltip />
                        <Legend />
                      </PieChart>
                    </ResponsiveContainer>
                  </div>
                </div>
              </div>

              {/* Charts Row 2 */}
              <div className="grid gap-6 lg:grid-cols-2">
                <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
                  <h3 className="text-sm font-bold text-slate-900">Monthly Complaint Trends</h3>
                  <div className="mt-4 h-72">
                    <ResponsiveContainer width="100%" height="100%">
                      <LineChart data={analytics.monthly_trends}>
                        <CartesianGrid strokeDasharray="3 3" />
                        <XAxis dataKey="month" />
                        <YAxis allowDecimals={false} />
                        <Tooltip />
                        <Legend />
                        <Line type="monotone" dataKey="submitted" stroke="#2563eb" strokeWidth={2.5} />
                        <Line type="monotone" dataKey="resolved" stroke="#16a34a" strokeWidth={2.5} />
                      </LineChart>
                    </ResponsiveContainer>
                  </div>
                </div>

                <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
                  <h3 className="text-sm font-bold text-slate-900">Area / Ward Distribution</h3>
                  <div className="mt-4 h-72">
                    <ResponsiveContainer width="100%" height="100%">
                      <BarChart data={analytics.area_distribution}>
                        <CartesianGrid strokeDasharray="3 3" />
                        <XAxis dataKey="area" tick={{ fontSize: 11 }} />
                        <YAxis allowDecimals={false} />
                        <Tooltip />
                        <Bar dataKey="count" fill="#4f46e5" radius={[6, 6, 0, 0]} />
                      </BarChart>
                    </ResponsiveContainer>
                  </div>
                </div>
              </div>

              {/* Duplicate Stats & Department Performance */}
              <div className="grid gap-6 lg:grid-cols-3">
                <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
                  <h3 className="text-sm font-bold text-slate-900">Duplicate Detection Stats</h3>
                  <div className="mt-4 space-y-2.5 text-sm">
                    <div className="flex justify-between">
                      <span className="text-slate-600">Total Flagged Pairs</span>
                      <span className="font-bold">{analytics.duplicate_stats.total_flagged}</span>
                    </div>
                    <div className="flex justify-between">
                      <span className="text-slate-600">Pending Officer Review</span>
                      <span className="font-bold text-amber-600">{analytics.duplicate_stats.pending_review}</span>
                    </div>
                    <div className="flex justify-between">
                      <span className="text-slate-600">Confirmed Duplicates</span>
                      <span className="font-bold text-indigo-600">{analytics.duplicate_stats.confirmed}</span>
                    </div>
                    <div className="flex justify-between">
                      <span className="text-slate-600">Dismissed</span>
                      <span className="font-bold text-slate-600">{analytics.duplicate_stats.dismissed}</span>
                    </div>
                    <div className="flex justify-between border-t border-slate-100 pt-2">
                      <span className="text-slate-600">Linked Child Reports</span>
                      <span className="font-bold">{analytics.duplicate_stats.linked_child_complaints}</span>
                    </div>
                  </div>
                </div>

                <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm lg:col-span-2">
                  <h3 className="text-sm font-bold text-slate-900">Department Performance</h3>
                  <div className="mt-3 overflow-x-auto">
                    <table className="min-w-full divide-y divide-slate-200 text-left text-xs">
                      <thead className="bg-slate-50 font-semibold uppercase text-slate-600">
                        <tr>
                          <th className="px-3 py-2">Department</th>
                          <th className="px-3 py-2">Total</th>
                          <th className="px-3 py-2">Resolved</th>
                          <th className="px-3 py-2">Pending</th>
                          <th className="px-3 py-2">Resolution Rate</th>
                          <th className="px-3 py-2">Avg Hours</th>
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-slate-100">
                        {analytics.department_performance.map((dp) => (
                          <tr key={dp.department}>
                            <td className="px-3 py-2 font-semibold text-slate-900">{dp.department}</td>
                            <td className="px-3 py-2">{dp.total}</td>
                            <td className="px-3 py-2 text-emerald-600 font-semibold">{dp.resolved}</td>
                            <td className="px-3 py-2">{dp.pending}</td>
                            <td className="px-3 py-2">{dp.resolution_rate_pct}%</td>
                            <td className="px-3 py-2">{dp.avg_resolution_hours}h</td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                </div>
              </div>
            </div>
          )}
        </>
      )}

      {tab === 'config' && (
        <div className="max-w-3xl rounded-2xl border border-slate-200 bg-white p-6 shadow-sm space-y-5">
          <div>
            <h2 className="text-base font-bold text-slate-900">
              Configurable Priority Formula & Duplicate Thresholds
            </h2>
            <p className="text-xs text-slate-500">
              Weights must sum to 1.00 (current sum: <strong>{weightsSum.toFixed(2)}</strong>). Changes are logged in audit history.
            </p>
          </div>

          <div className="grid gap-4 sm:grid-cols-3">
            {[
              ['weight_severity', 'Severity Weight'],
              ['weight_frequency', 'Report Frequency Weight'],
              ['weight_safety', 'Safety Impact Weight'],
              ['weight_age', 'Complaint Age Weight'],
              ['weight_location', 'Location Sensitivity Weight'],
            ].map(([key, label]) => (
              <div key={key}>
                <label className="block text-xs font-semibold text-slate-700">{label}</label>
                <input
                  type="number"
                  step="0.05"
                  min={0}
                  max={1}
                  value={cfgForm[key as keyof typeof cfgForm]}
                  onChange={(e) =>
                    setCfgForm((prev) => ({ ...prev, [key]: Number(e.target.value) }))
                  }
                  className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-1.5 text-sm"
                />
              </div>
            ))}
          </div>

          <div className="grid gap-4 border-t border-slate-100 pt-4 sm:grid-cols-3">
            <div>
              <label className="block text-xs font-semibold text-slate-700">Critical Threshold</label>
              <input
                type="number"
                value={cfgForm.threshold_critical}
                onChange={(e) =>
                  setCfgForm((p) => ({ ...p, threshold_critical: Number(e.target.value) }))
                }
                className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-1.5 text-sm"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-700">High Threshold</label>
              <input
                type="number"
                value={cfgForm.threshold_high}
                onChange={(e) =>
                  setCfgForm((p) => ({ ...p, threshold_high: Number(e.target.value) }))
                }
                className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-1.5 text-sm"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-700">Medium Threshold</label>
              <input
                type="number"
                value={cfgForm.threshold_medium}
                onChange={(e) =>
                  setCfgForm((p) => ({ ...p, threshold_medium: Number(e.target.value) }))
                }
                className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-1.5 text-sm"
              />
            </div>
          </div>

          <div className="grid gap-4 border-t border-slate-100 pt-4 sm:grid-cols-2">
            <div>
              <label className="block text-xs font-semibold text-slate-700">
                Duplicate Search Radius (meters)
              </label>
              <input
                type="number"
                value={cfgForm.duplicate_radius_meters}
                onChange={(e) =>
                  setCfgForm((p) => ({ ...p, duplicate_radius_meters: Number(e.target.value) }))
                }
                className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-1.5 text-sm"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-700">
                Duplicate Composite Threshold (0.2–0.99)
              </label>
              <input
                type="number"
                step="0.05"
                value={cfgForm.duplicate_score_threshold}
                onChange={(e) =>
                  setCfgForm((p) => ({ ...p, duplicate_score_threshold: Number(e.target.value) }))
                }
                className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-1.5 text-sm"
              />
            </div>
          </div>

          <button
            type="button"
            disabled={saveConfigMut.isPending}
            onClick={() => saveConfigMut.mutate()}
            className="rounded-xl bg-blue-600 px-5 py-2.5 text-sm font-semibold text-white hover:bg-blue-700"
          >
            Save Configuration
          </button>
        </div>
      )}

      {tab === 'users' && (
        <div className="overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-sm">
          <table className="min-w-full divide-y divide-slate-200 text-left text-sm">
            <thead className="bg-slate-50 text-xs font-semibold uppercase text-slate-600">
              <tr>
                <th className="px-4 py-3">User</th>
                <th className="px-4 py-3">Role</th>
                <th className="px-4 py-3">Status</th>
                <th className="px-4 py-3">Joined</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {users?.map((u) => (
                <tr key={u.id}>
                  <td className="px-4 py-3">
                    <p className="font-semibold text-slate-900">{u.full_name}</p>
                    <p className="text-xs text-slate-500">{u.email}</p>
                  </td>
                  <td className="px-4 py-3">
                    <select
                      value={u.role}
                      onChange={(e) => updateUserMut.mutate({ id: u.id, role_name: e.target.value })}
                      className="rounded-lg border border-slate-300 px-2 py-1 text-xs font-semibold"
                    >
                      <option value="citizen">citizen</option>
                      <option value="officer">officer</option>
                      <option value="admin">admin</option>
                    </select>
                  </td>
                  <td className="px-4 py-3">
                    <button
                      type="button"
                      onClick={() => updateUserMut.mutate({ id: u.id, is_active: !u.is_active })}
                      className={`rounded-full px-2.5 py-0.5 text-xs font-semibold ${
                        u.is_active ? 'bg-emerald-100 text-emerald-800' : 'bg-red-100 text-red-800'
                      }`}
                    >
                      {u.is_active ? 'Active' : 'Disabled'}
                    </button>
                  </td>
                  <td className="px-4 py-3 text-xs text-slate-500">{formatDateTime(u.created_at)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {tab === 'audit' && (
        <div className="overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-sm">
          <table className="min-w-full divide-y divide-slate-200 text-left text-xs">
            <thead className="bg-slate-50 font-semibold uppercase text-slate-600">
              <tr>
                <th className="px-4 py-3">Timestamp</th>
                <th className="px-4 py-3">Actor</th>
                <th className="px-4 py-3">Action</th>
                <th className="px-4 py-3">Entity</th>
                <th className="px-4 py-3">Reason / Details</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {auditLogs?.map((log) => (
                <tr key={log.id}>
                  <td className="px-4 py-2.5 text-slate-500">{formatDateTime(log.created_at)}</td>
                  <td className="px-4 py-2.5 font-medium text-slate-800">
                    {log.actor_name} ({log.actor_email || 'system'})
                  </td>
                  <td className="px-4 py-2.5 font-mono font-bold text-blue-700">{log.action}</td>
                  <td className="px-4 py-2.5 font-mono text-slate-600">{log.entity_type}</td>
                  <td className="px-4 py-2.5 text-slate-700">
                    {log.reason || JSON.stringify(log.after_state || {})}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  )
}
