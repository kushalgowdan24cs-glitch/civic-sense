import { useState } from 'react'
import { Link } from 'react-router-dom'
import { useQuery } from '@tanstack/react-query'
import { CopyCheck, ExternalLink, Search, ShieldAlert } from 'lucide-react'
import { PriorityBadge, StatusBadge } from '../components/ui/Badges'
import { EmptyState, ErrorState, LoadingState } from '../components/ui/States'
import { api, resolveMediaUrl } from '../lib/api'
import { formatDateTime } from '../lib/utils'

export function OfficerDashboardPage() {
  const [search, setSearch] = useState('')
  const [status, setStatus] = useState('')
  const [priorityLevel, setPriorityLevel] = useState('')
  const [categorySlug, setCategorySlug] = useState('')
  const [sortBy, setSortBy] = useState('priority')

  const { data: categories } = useQuery({
    queryKey: ['categories'],
    queryFn: api.getCategories,
  })

  const { data: complaints, isLoading, error, refetch } = useQuery({
    queryKey: ['officer-complaints', search, status, priorityLevel, categorySlug, sortBy],
    queryFn: () =>
      api.listComplaints({
        scope: 'all',
        search: search || undefined,
        status: status || undefined,
        priority_level: priorityLevel || undefined,
        category_slug: categorySlug || undefined,
        sort_by: sortBy,
      }),
  })

  const { data: pendingDuplicates } = useQuery({
    queryKey: ['pending-duplicates-count'],
    queryFn: () => api.listDuplicates('pending_review'),
  })

  return (
    <div className="space-y-6">
      <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
        <div>
          <h1 className="flex items-center gap-2 text-2xl font-bold text-slate-900">
            <ShieldAlert className="h-6 w-6 text-blue-600" /> Municipal Officer Triage Console
          </h1>
          <p className="text-sm text-slate-600">
            Complaints ranked by priority score, safety hazards, and citizen corroboration.
          </p>
        </div>

        <Link
          to="/officer/duplicates"
          className="inline-flex items-center gap-2 rounded-xl border border-indigo-200 bg-indigo-50 px-4 py-2.5 text-sm font-semibold text-indigo-800 hover:bg-indigo-100"
        >
          <CopyCheck className="h-4 w-4" />
          Review Potential Duplicates ({pendingDuplicates?.length ?? 0})
        </Link>
      </div>

      {/* Filters */}
      <div className="grid gap-3 rounded-2xl border border-slate-200 bg-white p-4 shadow-sm sm:grid-cols-5">
        <div className="relative">
          <Search className="absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
          <input
            type="text"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search ID, address..."
            className="w-full rounded-xl border border-slate-300 py-2 pl-9 pr-3 text-sm"
          />
        </div>

        <select
          value={priorityLevel}
          onChange={(e) => setPriorityLevel(e.target.value)}
          className="rounded-xl border border-slate-300 px-3 py-2 text-sm"
        >
          <option value="">All Priorities</option>
          <option value="Critical">Critical</option>
          <option value="High">High</option>
          <option value="Medium">Medium</option>
          <option value="Low">Low</option>
        </select>

        <select
          value={status}
          onChange={(e) => setStatus(e.target.value)}
          className="rounded-xl border border-slate-300 px-3 py-2 text-sm"
        >
          <option value="">All Statuses</option>
          <option value="Submitted">Submitted</option>
          <option value="Under Review">Under Review</option>
          <option value="Assigned">Assigned</option>
          <option value="In Progress">In Progress</option>
          <option value="Resolved">Resolved</option>
          <option value="Rejected">Rejected</option>
        </select>

        <select
          value={categorySlug}
          onChange={(e) => setCategorySlug(e.target.value)}
          className="rounded-xl border border-slate-300 px-3 py-2 text-sm"
        >
          <option value="">All Categories</option>
          {categories?.map((c) => (
            <option key={c.slug} value={c.slug}>
              {c.name}
            </option>
          ))}
        </select>

        <select
          value={sortBy}
          onChange={(e) => setSortBy(e.target.value)}
          className="rounded-xl border border-slate-300 px-3 py-2 text-sm"
        >
          <option value="priority">Sort: Highest Priority</option>
          <option value="created_at">Sort: Most Recent</option>
        </select>
      </div>

      {isLoading && <LoadingState label="Loading complaint queue..." />}
      {error && <ErrorState message={(error as Error).message} onRetry={refetch} />}
      {!isLoading && !error && (!complaints || complaints.length === 0) && (
        <EmptyState
          title="No matching complaints"
          description="Try clearing some filters to view other civic reports."
        />
      )}

      {complaints && complaints.length > 0 && (
        <div className="overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-sm">
          <div className="overflow-x-auto">
            <table className="min-w-full divide-y divide-slate-200 text-left text-sm">
              <thead className="bg-slate-50 text-xs font-semibold uppercase tracking-wide text-slate-600">
                <tr>
                  <th className="px-4 py-3">Complaint</th>
                  <th className="px-4 py-3">Category & AI</th>
                  <th className="px-4 py-3">Location</th>
                  <th className="px-4 py-3">Priority</th>
                  <th className="px-4 py-3">Status / Dept</th>
                  <th className="px-4 py-3 text-right">Action</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {complaints.map((c) => (
                  <tr key={c.id} className="hover:bg-slate-50/80">
                    <td className="px-4 py-3">
                      <div className="flex items-center gap-3">
                        {c.thumbnail_url ? (
                          <img
                            src={resolveMediaUrl(c.thumbnail_url)}
                            alt={c.category_name}
                            className="h-12 w-14 shrink-0 rounded-lg object-cover border border-slate-200"
                          />
                        ) : (
                          <div className="flex h-12 w-14 shrink-0 items-center justify-center rounded-lg bg-slate-100 text-[10px] text-slate-400">
                            No Img
                          </div>
                        )}
                        <div className="min-w-0 max-w-xs">
                          <p className="font-mono text-xs font-bold text-blue-600">
                            {c.complaint_code}
                            {c.report_count > 1 && (
                              <span className="ml-2 rounded bg-indigo-100 px-1.5 py-0.5 text-[10px] text-indigo-800">
                                {c.report_count} reports
                              </span>
                            )}
                          </p>
                          <p className="truncate font-semibold text-slate-900">
                            {c.title || c.category_name}
                          </p>
                          <p className="text-[11px] text-slate-500">{formatDateTime(c.created_at)}</p>
                        </div>
                      </div>
                    </td>
                    <td className="px-4 py-3 text-xs">
                      <p className="font-medium text-slate-800">{c.category_name}</p>
                      <p className="text-slate-500">
                        {c.ai_inference_source}
                        {c.ai_confidence !== null && c.ai_confidence !== undefined
                          ? ` · ${Math.round(c.ai_confidence * 100)}%`
                          : ''}
                      </p>
                    </td>
                    <td className="px-4 py-3 text-xs text-slate-600">
                      <p className="font-medium text-slate-800">{c.ward_or_area || '—'}</p>
                      <p className="max-w-44 truncate">{c.address || 'Pinned coords'}</p>
                    </td>
                    <td className="px-4 py-3">
                      <PriorityBadge
                        level={c.current_priority_level}
                        score={c.current_priority_score}
                      />
                    </td>
                    <td className="px-4 py-3 text-xs">
                      <StatusBadge status={c.status} />
                      <p className="mt-1 text-slate-500">
                        {c.assigned_department_name || 'Unassigned'}
                      </p>
                    </td>
                    <td className="px-4 py-3 text-right">
                      <Link
                        to={`/complaints/${c.id}`}
                        className="inline-flex items-center gap-1 rounded-lg bg-slate-900 px-3 py-1.5 text-xs font-semibold text-white hover:bg-blue-600"
                      >
                        Manage <ExternalLink className="h-3 w-3" />
                      </Link>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  )
}
