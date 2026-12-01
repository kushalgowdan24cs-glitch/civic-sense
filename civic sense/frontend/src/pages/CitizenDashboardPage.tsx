import React, { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { useQuery } from '@tanstack/react-query'
import { FilePlus2, Search, MapPin, Clock, ArrowRight } from 'lucide-react'
import { api, resolveMediaUrl } from '../lib/api'
import { formatDateTime } from '../lib/utils'
import { PriorityBadge, StatusBadge } from '../components/ui/Badges'
import { EmptyState, ErrorState, LoadingState } from '../components/ui/States'

export function CitizenDashboardPage() {
  const navigate = useNavigate()
  const [statusFilter, setStatusFilter] = useState('')
  const [trackCode, setTrackCode] = useState('')

  const { data: complaints, isLoading, error, refetch } = useQuery({
    queryKey: ['citizen-complaints', statusFilter],
    queryFn: () => api.listComplaints({ scope: 'mine', status: statusFilter || undefined }),
  })

  const handleQuickTrack = (e: React.FormEvent) => {
    e.preventDefault()
    if (!trackCode.trim()) return
    navigate(`/track/${encodeURIComponent(trackCode.trim().toUpperCase())}`)
  }

  const total = complaints?.length || 0
  const resolved = complaints?.filter((c) => c.status === 'Resolved').length || 0
  const active = complaints?.filter((c) => c.status !== 'Resolved' && c.status !== 'Rejected').length || 0

  return (
    <div className="space-y-6">
      <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">Citizen Command Portal</h1>
          <p className="text-sm text-slate-600">
            Submit civic problems, inspect AI priority assessments, and track resolution progress.
          </p>
        </div>
        <Link
          to="/citizen/report"
          className="inline-flex items-center gap-2 rounded-xl bg-blue-600 px-5 py-2.5 text-sm font-semibold text-white shadow-sm hover:bg-blue-700"
        >
          <FilePlus2 className="h-4 w-4" /> Report New Issue
        </Link>
      </div>

      {/* KPIs + Quick Track */}
      <div className="grid gap-4 lg:grid-cols-4">
        <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
          <p className="text-xs font-semibold uppercase tracking-wide text-slate-500">My Reports</p>
          <p className="mt-2 text-3xl font-bold text-slate-900">{total}</p>
        </div>
        <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
          <p className="text-xs font-semibold uppercase tracking-wide text-slate-500">Active Issues</p>
          <p className="mt-2 text-3xl font-bold text-blue-600">{active}</p>
        </div>
        <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
          <p className="text-xs font-semibold uppercase tracking-wide text-slate-500">Resolved</p>
          <p className="mt-2 text-3xl font-bold text-emerald-600">{resolved}</p>
        </div>
        <form
          onSubmit={handleQuickTrack}
          className="flex flex-col justify-between rounded-2xl border border-slate-200 bg-slate-900 p-5 text-white shadow-sm"
        >
          <label className="text-xs font-semibold uppercase tracking-wide text-slate-300">
            Quick Track by ID
          </label>
          <div className="mt-2 flex gap-2">
            <input
              type="text"
              value={trackCode}
              onChange={(e) => setTrackCode(e.target.value)}
              placeholder="CIV-2026-0001"
              className="w-full rounded-lg border border-slate-700 bg-slate-800 px-3 py-1.5 text-sm text-white placeholder:text-slate-400 focus:border-blue-500 focus:outline-none"
            />
            <button
              type="submit"
              aria-label="Track complaint"
              className="rounded-lg bg-blue-600 px-3 py-1.5 text-sm font-semibold hover:bg-blue-500"
            >
              <Search className="h-4 w-4" />
            </button>
          </div>
        </form>
      </div>

      {/* Filters */}
      <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-slate-200 bg-white px-4 py-3">
        <span className="text-sm font-semibold text-slate-800">My Submitted Complaints</span>
        <select
          value={statusFilter}
          onChange={(e) => setStatusFilter(e.target.value)}
          className="rounded-lg border border-slate-300 px-3 py-1.5 text-sm focus:border-blue-600 focus:outline-none"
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

      {isLoading && <LoadingState label="Loading your reports..." />}
      {error && <ErrorState message={(error as Error).message} onRetry={refetch} />}
      {!isLoading && !error && (!complaints || complaints.length === 0) && (
        <EmptyState
          title="No complaints reported yet"
          description="Spotted a pothole, overflowing waste bin, or water leak? Report it with a photo and map pin."
          action={
            <Link
              to="/citizen/report"
              className="inline-flex items-center gap-2 rounded-xl bg-blue-600 px-4 py-2 text-sm font-semibold text-white hover:bg-blue-700"
            >
              Report First Issue
            </Link>
          }
        />
      )}

      <div className="grid gap-4 md:grid-cols-2">
        {complaints?.map((c) => (
          <div
            key={c.id}
            className="flex flex-col justify-between rounded-2xl border border-slate-200 bg-white p-5 shadow-sm transition hover:border-blue-300 hover:shadow-md"
          >
            <div className="flex gap-4">
              {c.thumbnail_url ? (
                <img
                  src={resolveMediaUrl(c.thumbnail_url)}
                  alt={c.category_name}
                  className="h-20 w-24 shrink-0 rounded-xl object-cover border border-slate-200"
                />
              ) : (
                <div className="flex h-20 w-24 shrink-0 items-center justify-center rounded-xl bg-slate-100 text-xs font-medium text-slate-400">
                  No Photo
                </div>
              )}
              <div className="min-w-0 flex-1">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <span className="font-mono text-xs font-bold text-blue-600">
                    {c.complaint_code}
                  </span>
                  <div className="flex items-center gap-1.5">
                    <PriorityBadge level={c.current_priority_level} score={c.current_priority_score} />
                    <StatusBadge status={c.status} />
                  </div>
                </div>
                <h3 className="mt-1.5 truncate text-sm font-bold text-slate-900">
                  {c.title || c.category_name}
                </h3>
                <p className="mt-1 line-clamp-2 text-xs text-slate-600">{c.description}</p>
              </div>
            </div>

            <div className="mt-4 flex flex-wrap items-center justify-between gap-2 border-t border-slate-100 pt-3 text-xs text-slate-500">
              <div className="flex items-center gap-3">
                <span className="inline-flex items-center gap-1">
                  <MapPin className="h-3.5 w-3.5 text-slate-400" />
                  {c.ward_or_area || c.address || 'Pinned location'}
                </span>
                <span className="inline-flex items-center gap-1">
                  <Clock className="h-3.5 w-3.5 text-slate-400" />
                  {formatDateTime(c.created_at)}
                </span>
              </div>
              <Link
                to={`/track/${c.complaint_code}`}
                className="inline-flex items-center gap-1 font-semibold text-blue-600 hover:underline"
              >
                Track Progress <ArrowRight className="h-3.5 w-3.5" />
              </Link>
            </div>
          </div>
        ))}
      </div>
    </div>
  )
}
