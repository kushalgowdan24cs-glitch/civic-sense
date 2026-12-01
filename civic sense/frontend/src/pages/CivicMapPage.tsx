import { useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { Layers, MapPin } from 'lucide-react'
import { CivicMap } from '../components/map/CivicMap'
import { ErrorState, LoadingState } from '../components/ui/States'
import { api } from '../lib/api'

export function CivicMapPage() {
  const [categorySlug, setCategorySlug] = useState('')
  const [status, setStatus] = useState('')
  const [priorityLevel, setPriorityLevel] = useState('')
  const [clusterMode, setClusterMode] = useState(true)

  const { data: categories } = useQuery({
    queryKey: ['categories'],
    queryFn: api.getCategories,
  })

  const { data: markers, isLoading, error, refetch } = useQuery({
    queryKey: ['map-markers', categorySlug, status, priorityLevel],
    queryFn: () =>
      api.getMapMarkers({
        category_slug: categorySlug || undefined,
        status: status || undefined,
        priority_level: priorityLevel || undefined,
      }),
  })

  return (
    <div className="space-y-5">
      <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
        <div>
          <h1 className="flex items-center gap-2 text-2xl font-bold text-slate-900">
            <MapPin className="h-6 w-6 text-blue-600" /> Interactive Civic Issue Map
          </h1>
          <p className="text-sm text-slate-600">
            Live OpenStreetMap view of reported infrastructure hazards color-coded by priority.
          </p>
        </div>
        <button
          type="button"
          onClick={() => setClusterMode((v) => !v)}
          className={`inline-flex items-center gap-2 rounded-xl border px-4 py-2 text-xs font-semibold ${
            clusterMode
              ? 'border-blue-600 bg-blue-50 text-blue-700'
              : 'border-slate-300 bg-white text-slate-700'
          }`}
        >
          <Layers className="h-4 w-4" />
          Clustering: {clusterMode ? 'ON' : 'OFF'}
        </button>
      </div>

      {/* Filters */}
      <div className="grid gap-3 rounded-2xl border border-slate-200 bg-white p-4 shadow-sm sm:grid-cols-4">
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
          value={priorityLevel}
          onChange={(e) => setPriorityLevel(e.target.value)}
          className="rounded-xl border border-slate-300 px-3 py-2 text-sm"
        >
          <option value="">All Priority Levels</option>
          <option value="Critical">Critical (80–100)</option>
          <option value="High">High (60–79)</option>
          <option value="Medium">Medium (40–59)</option>
          <option value="Low">Low (0–39)</option>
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

        <div className="flex items-center justify-between rounded-xl bg-slate-50 px-4 py-2 text-xs font-medium text-slate-700">
          <span>Visible Issues:</span>
          <span className="text-base font-bold text-slate-900">{markers?.length ?? 0}</span>
        </div>
      </div>

      {/* Legend */}
      <div className="flex flex-wrap items-center gap-4 text-xs font-medium text-slate-600">
        <span className="inline-flex items-center gap-1.5">
          <span className="h-3 w-3 rounded-full bg-red-600" /> Critical
        </span>
        <span className="inline-flex items-center gap-1.5">
          <span className="h-3 w-3 rounded-full bg-orange-600" /> High
        </span>
        <span className="inline-flex items-center gap-1.5">
          <span className="h-3 w-3 rounded-full bg-amber-600" /> Medium
        </span>
        <span className="inline-flex items-center gap-1.5">
          <span className="h-3 w-3 rounded-full bg-slate-600" /> Low
        </span>
      </div>

      {isLoading && <LoadingState label="Loading map markers..." />}
      {error && <ErrorState message={(error as Error).message} onRetry={refetch} />}
      {!isLoading && !error && (
        <CivicMap markers={markers || []} heightClass="h-[560px]" clusterMode={clusterMode} />
      )}
    </div>
  )
}
