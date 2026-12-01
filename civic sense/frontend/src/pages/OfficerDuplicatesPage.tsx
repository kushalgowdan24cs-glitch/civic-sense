import { useState } from 'react'
import { Link } from 'react-router-dom'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { Check, CopyCheck, X } from 'lucide-react'
import { EmptyState, ErrorState, LoadingState } from '../components/ui/States'
import { useToast } from '../context/ToastContext'
import { api, resolveMediaUrl } from '../lib/api'

export function OfficerDuplicatesPage() {
  const [filter, setFilter] = useState<'pending_review' | 'confirmed_duplicate' | 'dismissed' | 'all'>(
    'pending_review'
  )
  const { showToast } = useToast()
  const queryClient = useQueryClient()

  const { data: items, isLoading, error, refetch } = useQuery({
    queryKey: ['duplicates', filter],
    queryFn: () => api.listDuplicates(filter),
  })

  const reviewMut = useMutation({
    mutationFn: ({ id, decision }: { id: string; decision: 'confirmed_duplicate' | 'dismissed' }) =>
      api.reviewDuplicate(id, { decision }),
    onSuccess: (_data, vars) => {
      showToast(
        'success',
        vars.decision === 'confirmed_duplicate' ? 'Duplicate Linked' : 'Suggestion Dismissed',
        vars.decision === 'confirmed_duplicate'
          ? 'Reports linked to canonical parent issue and priority recalculated.'
          : 'Reports remain independent.'
      )
      queryClient.invalidateQueries({ queryKey: ['duplicates'] })
      queryClient.invalidateQueries({ queryKey: ['pending-duplicates-count'] })
    },
    onError: (e: Error) => showToast('error', 'Review failed', e.message),
  })

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="flex items-center gap-2 text-2xl font-bold text-slate-900">
            <CopyCheck className="h-6 w-6 text-indigo-600" /> Duplicate Complaint Review Queue
          </h1>
          <p className="text-sm text-slate-600">
            Potential duplicates are never auto-discarded. Confirm links to boost canonical priority.
          </p>
        </div>

        <select
          value={filter}
          onChange={(e) => setFilter(e.target.value as typeof filter)}
          className="rounded-xl border border-slate-300 bg-white px-3 py-2 text-sm"
        >
          <option value="pending_review">Pending Review</option>
          <option value="confirmed_duplicate">Confirmed Duplicates</option>
          <option value="dismissed">Dismissed</option>
          <option value="all">All</option>
        </select>
      </div>

      {isLoading && <LoadingState label="Loading duplicate suggestions..." />}
      {error && <ErrorState message={(error as Error).message} onRetry={refetch} />}
      {!isLoading && !error && (!items || items.length === 0) && (
        <EmptyState
          title="No duplicate suggestions in this view"
          description="When multiple citizens report nearby similar problems, they appear here for verification."
        />
      )}

      <div className="space-y-4">
        {items?.map((d) => (
          <div
            key={d.id}
            className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm space-y-4"
          >
            <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-100 pb-3">
              <div className="flex flex-wrap items-center gap-2 text-xs">
                <span className="rounded-full bg-indigo-100 px-3 py-1 font-bold text-indigo-800">
                  Match Confidence: {Math.round(d.composite_score * 100)}%
                </span>
                <span className="rounded-lg bg-slate-100 px-2.5 py-1 text-slate-700">
                  Distance: {d.distance_meters.toFixed(1)}m
                </span>
                <span className="rounded-lg bg-slate-100 px-2.5 py-1 text-slate-700">
                  Text Sim: {Math.round(d.text_similarity * 100)}%
                </span>
                {d.image_similarity !== null && d.image_similarity !== undefined && (
                  <span className="rounded-lg bg-slate-100 px-2.5 py-1 text-slate-700">
                    Image Sim: {Math.round(d.image_similarity * 100)}%
                  </span>
                )}
              </div>

              <span className="rounded-full border border-slate-200 px-2.5 py-0.5 text-xs font-semibold capitalize text-slate-700">
                {d.review_status.replace('_', ' ')}
              </span>
            </div>

            <div className="grid gap-4 md:grid-cols-2">
              <div className="rounded-xl border border-slate-200 bg-slate-50 p-4">
                <p className="text-[11px] font-semibold uppercase text-slate-500">
                  New Report (Child Candidate)
                </p>
                <Link
                  to={`/complaints/${d.source_complaint_id}`}
                  className="mt-1 inline-block font-mono text-sm font-bold text-blue-600 hover:underline"
                >
                  {d.source_complaint_code}
                </Link>
                <p className="text-xs font-semibold text-slate-800">{d.source_category_name}</p>
                <p className="mt-1 text-xs text-slate-600">{d.source_description}</p>
                {d.source_thumbnail_url && (
                  <img
                    src={resolveMediaUrl(d.source_thumbnail_url)}
                    alt="Source"
                    className="mt-3 h-32 w-full rounded-lg object-cover"
                  />
                )}
              </div>

              <div className="rounded-xl border border-blue-200 bg-blue-50/40 p-4">
                <p className="text-[11px] font-semibold uppercase text-blue-700">
                  Existing Canonical Issue (Parent)
                </p>
                <Link
                  to={`/complaints/${d.target_complaint_id}`}
                  className="mt-1 inline-block font-mono text-sm font-bold text-blue-600 hover:underline"
                >
                  {d.target_complaint_code}
                </Link>
                <p className="text-xs font-semibold text-slate-800">{d.target_category_name}</p>
                <p className="mt-1 text-xs text-slate-600">{d.target_description}</p>
                {d.target_thumbnail_url && (
                  <img
                    src={resolveMediaUrl(d.target_thumbnail_url)}
                    alt="Target"
                    className="mt-3 h-32 w-full rounded-lg object-cover"
                  />
                )}
              </div>
            </div>

            {d.review_status === 'pending_review' && (
              <div className="flex flex-wrap justify-end gap-3 pt-1">
                <button
                  type="button"
                  disabled={reviewMut.isPending}
                  onClick={() => reviewMut.mutate({ id: d.id, decision: 'dismissed' })}
                  className="inline-flex items-center gap-1.5 rounded-xl border border-slate-300 bg-white px-4 py-2 text-xs font-semibold text-slate-700 hover:bg-slate-50"
                >
                  <X className="h-4 w-4" /> Dismiss (Not Duplicate)
                </button>
                <button
                  type="button"
                  disabled={reviewMut.isPending}
                  onClick={() => reviewMut.mutate({ id: d.id, decision: 'confirmed_duplicate' })}
                  className="inline-flex items-center gap-1.5 rounded-xl bg-indigo-600 px-4 py-2 text-xs font-semibold text-white hover:bg-indigo-700"
                >
                  <Check className="h-4 w-4" /> Confirm Duplicate & Boost Parent Priority
                </button>
              </div>
            )}
          </div>
        ))}
      </div>
    </div>
  )
}
