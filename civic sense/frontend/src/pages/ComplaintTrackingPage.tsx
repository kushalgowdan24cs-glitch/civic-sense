import { useState } from 'react'
import { useParams, Link } from 'react-router-dom'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import {
  ArrowLeft,
  BrainCircuit,
  Building2,
  CheckCircle2,
  Clock,
  MapPin,
  ShieldAlert,
  SlidersHorizontal,
  Upload,
} from 'lucide-react'
import { CivicMap } from '../components/map/CivicMap'
import { PriorityBadge, StatusBadge } from '../components/ui/Badges'
import { ErrorState, LoadingState } from '../components/ui/States'
import { useAuth } from '../context/AuthContext'
import { useToast } from '../context/ToastContext'
import { api, resolveMediaUrl } from '../lib/api'
import { formatDateTime } from '../lib/utils'

const WORKFLOW_STEPS = ['Submitted', 'Under Review', 'Assigned', 'In Progress', 'Resolved']

export function ComplaintTrackingPage() {
  const { id, code } = useParams<{ id?: string; code?: string }>()
  const { user } = useAuth()
  const { showToast } = useToast()
  const queryClient = useQueryClient()

  const isOfficerOrAdmin = user?.role === 'officer' || user?.role === 'admin'

  const { data: complaint, isLoading, error, refetch } = useQuery({
    queryKey: ['complaint-detail', id || code],
    queryFn: () => (code ? api.trackComplaint(code) : api.getComplaintDetail(id!)),
    enabled: !!(id || code),
  })

  const { data: departments } = useQuery({
    queryKey: ['departments'],
    queryFn: api.getDepartments,
    enabled: isOfficerOrAdmin,
  })

  // Officer action states
  const [deptId, setDeptId] = useState<string>('')
  const [assignNotes, setAssignNotes] = useState('')
  const [newStatus, setNewStatus] = useState('')
  const [statusRemarks, setStatusRemarks] = useState('')
  const [internalNotes, setInternalNotes] = useState('')
  const [overrideScore, setOverrideScore] = useState('')
  const [overrideReason, setOverrideReason] = useState('')

  const invalidate = () => {
    queryClient.invalidateQueries({ queryKey: ['complaint-detail', id || code] })
    queryClient.invalidateQueries({ queryKey: ['officer-complaints'] })
  }

  const assignMut = useMutation({
    mutationFn: () =>
      api.assignComplaint(complaint!.id, {
        department_id: Number(deptId),
        notes: assignNotes || undefined,
      }),
    onSuccess: () => {
      showToast('success', 'Department assigned')
      setAssignNotes('')
      invalidate()
    },
    onError: (e: Error) => showToast('error', 'Assignment failed', e.message),
  })

  const statusMut = useMutation({
    mutationFn: () =>
      api.updateStatus(complaint!.id, {
        new_status: newStatus || complaint!.status,
        remarks: statusRemarks || undefined,
        internal_notes: internalNotes || undefined,
      }),
    onSuccess: () => {
      showToast('success', 'Status updated')
      setStatusRemarks('')
      setInternalNotes('')
      invalidate()
    },
    onError: (e: Error) => showToast('error', 'Status update failed', e.message),
  })

  const overrideMut = useMutation({
    mutationFn: () =>
      api.overridePriority(complaint!.id, {
        new_score: Number(overrideScore),
        reason: overrideReason,
      }),
    onSuccess: () => {
      showToast('success', 'Priority overridden', 'Recorded in immutable audit log.')
      setOverrideReason('')
      invalidate()
    },
    onError: (e: Error) => showToast('error', 'Override failed', e.message),
  })

  const afterImgMut = useMutation({
    mutationFn: (file: File) => api.uploadAfterImage(complaint!.id, file),
    onSuccess: () => {
      showToast('success', 'Resolution photo uploaded')
      invalidate()
    },
    onError: (e: Error) => showToast('error', 'Upload failed', e.message),
  })

  if (isLoading) return <LoadingState label="Loading complaint details..." />
  if (error || !complaint) {
    return <ErrorState message={(error as Error)?.message || 'Complaint not found'} onRetry={refetch} />
  }

  const beforeImages = complaint.images.filter((i) => i.image_type === 'before')
  const afterImages = complaint.images.filter((i) => i.image_type === 'after')
  const assessment = complaint.latest_priority_assessment
  const factors = assessment?.explanation_json?.factors || {}
  const stepIndex = WORKFLOW_STEPS.indexOf(complaint.status)

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <Link
            to={isOfficerOrAdmin ? '/officer/dashboard' : '/citizen/dashboard'}
            className="inline-flex items-center gap-1.5 text-xs font-semibold text-blue-600 hover:underline"
          >
            <ArrowLeft className="h-3.5 w-3.5" /> Back to Dashboard
          </Link>
          <div className="mt-1 flex flex-wrap items-center gap-3">
            <h1 className="font-mono text-2xl font-extrabold text-slate-900">
              {complaint.complaint_code}
            </h1>
            <PriorityBadge
              level={complaint.current_priority_level}
              score={complaint.current_priority_score}
            />
            <StatusBadge status={complaint.status} />
            {complaint.escalation_eligible && (
              <span className="inline-flex items-center gap-1 rounded-full bg-red-600 px-2.5 py-0.5 text-xs font-semibold text-white">
                <ShieldAlert className="h-3.5 w-3.5" /> Safety Escalation Eligible
              </span>
            )}
          </div>
          <p className="mt-1 text-base font-semibold text-slate-800">
            {complaint.title || complaint.category_name}
          </p>
        </div>

        <div className="text-right text-xs text-slate-500">
          <p>Submitted: {formatDateTime(complaint.created_at)}</p>
          <p>Corroborating Reports: <strong>{complaint.report_count}</strong></p>
          {complaint.assigned_department_name && (
            <p className="mt-0.5 inline-flex items-center gap-1 font-semibold text-slate-800">
              <Building2 className="h-3.5 w-3.5 text-blue-600" />
              {complaint.assigned_department_name}
            </p>
          )}
        </div>
      </div>

      {/* Progress Stepper */}
      {complaint.status !== 'Rejected' && (
        <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
          <div className="grid grid-cols-5 gap-2">
            {WORKFLOW_STEPS.map((st, idx) => {
              const reached = stepIndex >= idx
              return (
                <div key={st} className="flex flex-col items-center text-center">
                  <div
                    className={`flex h-8 w-8 items-center justify-center rounded-full text-xs font-bold ${
                      reached ? 'bg-blue-600 text-white' : 'bg-slate-100 text-slate-400'
                    }`}
                  >
                    {reached ? <CheckCircle2 className="h-4 w-4" /> : idx + 1}
                  </div>
                  <span
                    className={`mt-1.5 text-[11px] font-semibold ${
                      reached ? 'text-slate-900' : 'text-slate-400'
                    }`}
                  >
                    {st}
                  </span>
                </div>
              )
            })}
          </div>
        </div>
      )}

      <div className="grid gap-6 lg:grid-cols-3">
        {/* Left 2 columns: Details, Images, Priority Breakdown, Timeline */}
        <div className="space-y-6 lg:col-span-2">
          <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm space-y-4">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <span className="rounded-lg bg-slate-100 px-3 py-1 text-xs font-semibold text-slate-800">
                Category: {complaint.category_name}
              </span>
              <span className="inline-flex items-center gap-1.5 rounded-lg bg-blue-50 px-3 py-1 text-xs font-medium text-blue-800">
                <BrainCircuit className="h-3.5 w-3.5" />
                AI Source: {complaint.ai_inference_source}
                {complaint.ai_confidence !== null && complaint.ai_confidence !== undefined
                  ? ` (${Math.round(complaint.ai_confidence * 100)}%)`
                  : ''}
              </span>
            </div>

            <p className="text-sm leading-relaxed text-slate-700">{complaint.description}</p>

            {complaint.resolution_remarks && (
              <div className="rounded-xl border border-emerald-200 bg-emerald-50 p-4 text-sm text-emerald-900">
                <p className="font-bold">Resolution Remarks</p>
                <p className="mt-1">{complaint.resolution_remarks}</p>
              </div>
            )}

            {/* Before and After Photos */}
            <div className="grid gap-4 sm:grid-cols-2 pt-2">
              <div>
                <p className="mb-2 text-xs font-semibold uppercase tracking-wide text-slate-500">
                  Reported Photo (Before)
                </p>
                {beforeImages.length > 0 ? (
                  <img
                    src={resolveMediaUrl(beforeImages[0].file_url)}
                    alt="Reported issue"
                    className="h-52 w-full rounded-xl border border-slate-200 object-cover"
                  />
                ) : (
                  <div className="flex h-52 items-center justify-center rounded-xl border border-dashed border-slate-300 bg-slate-50 text-xs text-slate-400">
                    No initial image uploaded
                  </div>
                )}
              </div>
              <div>
                <p className="mb-2 text-xs font-semibold uppercase tracking-wide text-slate-500">
                  Resolution Photo (After)
                </p>
                {afterImages.length > 0 ? (
                  <img
                    src={resolveMediaUrl(afterImages[0].file_url)}
                    alt="After resolution"
                    className="h-52 w-full rounded-xl border border-emerald-200 object-cover"
                  />
                ) : (
                  <div className="flex h-52 items-center justify-center rounded-xl border border-dashed border-slate-300 bg-slate-50 text-xs text-slate-400">
                    Pending resolution photo
                  </div>
                )}
              </div>
            </div>
          </div>

          {/* Transparent Priority Explanation */}
          {assessment && (
            <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
              <div className="flex items-center justify-between">
                <h2 className="text-base font-bold text-slate-900">
                  Transparent Priority Breakdown ({assessment.final_score.toFixed(1)} / 100)
                </h2>
                {assessment.is_manual_override && (
                  <span className="rounded-full bg-purple-100 px-2.5 py-0.5 text-xs font-semibold text-purple-800">
                    Officer Override
                  </span>
                )}
              </div>
              <p className="mt-1 text-xs text-slate-500">
                AI classification confidence never reduces issue severity or priority score.
              </p>

              {Object.keys(factors).length > 0 && (
                <div className="mt-4 grid gap-3 sm:grid-cols-5">
                  {Object.entries(factors).map(([key, f]) => (
                    <div key={key} className="rounded-xl border border-slate-200 bg-slate-50 p-3">
                      <p className="text-[11px] font-semibold uppercase text-slate-500">{key}</p>
                      <p className="mt-1 text-lg font-bold text-slate-900">
                        {Number(f.score).toFixed(0)}
                        <span className="text-xs font-normal text-slate-400">/100</span>
                      </p>
                      <p className="text-[11px] text-slate-500">
                        w={f.weight} (+{f.contribution})
                      </p>
                    </div>
                  ))}
                </div>
              )}

              {assessment.explanation_json?.reasons && (
                <ul className="mt-4 space-y-1.5 text-xs text-slate-700 list-disc pl-4">
                  {assessment.explanation_json.reasons.map((r, i) => (
                    <li key={i}>{r}</li>
                  ))}
                </ul>
              )}
            </div>
          )}

          {/* Status History Timeline */}
          <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
            <h2 className="text-base font-bold text-slate-900">Status History & Audit Timeline</h2>
            <div className="mt-4 space-y-4">
              {complaint.status_history.map((h) => (
                <div key={h.id} className="flex gap-3 border-l-2 border-blue-200 pl-4">
                  <div className="flex-1">
                    <div className="flex flex-wrap items-center gap-2">
                      <StatusBadge status={h.new_status} />
                      <span className="text-xs font-semibold text-slate-800">
                        by {h.changed_by_name} ({h.changed_by_role})
                      </span>
                      <span className="inline-flex items-center gap-1 text-[11px] text-slate-400">
                        <Clock className="h-3 w-3" /> {formatDateTime(h.created_at)}
                      </span>
                    </div>
                    {h.remarks && <p className="mt-1 text-xs text-slate-700">{h.remarks}</p>}
                    {h.internal_notes && (
                      <p className="mt-1 rounded bg-amber-50 px-2 py-1 text-[11px] text-amber-900">
                        Internal Note: {h.internal_notes}
                      </p>
                    )}
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>

        {/* Right column: Location Map + Officer Controls */}
        <div className="space-y-6">
          <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm space-y-3">
            <h2 className="flex items-center gap-2 text-sm font-bold text-slate-900">
              <MapPin className="h-4 w-4 text-blue-600" /> Exact Issue Location
            </h2>
            <CivicMap
              center={[complaint.latitude, complaint.longitude]}
              zoom={15}
              heightClass="h-56"
              markers={[
                {
                  id: complaint.id,
                  complaint_code: complaint.complaint_code,
                  title: complaint.title,
                  category_slug: complaint.category_slug,
                  category_name: complaint.category_name,
                  status: complaint.status,
                  priority_score: complaint.current_priority_score,
                  priority_level: complaint.current_priority_level,
                  report_count: complaint.report_count,
                  latitude: complaint.latitude,
                  longitude: complaint.longitude,
                  address: complaint.address,
                  ward_or_area: complaint.ward_or_area,
                  created_at: complaint.created_at,
                },
              ]}
            />
            <div className="space-y-1 text-xs text-slate-600">
              <p><strong>Address:</strong> {complaint.address || 'Not provided'}</p>
              <p><strong>Ward / Area:</strong> {complaint.ward_or_area || 'Unspecified'}</p>
              <p><strong>Zone:</strong> {complaint.sensitivity_zone}</p>
              <p className="font-mono text-[11px] text-slate-400">
                {complaint.latitude.toFixed(6)}, {complaint.longitude.toFixed(6)}
              </p>
            </div>
          </div>

          {isOfficerOrAdmin && (
            <div className="space-y-5 rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
              <h2 className="flex items-center gap-2 text-sm font-bold text-slate-900">
                <SlidersHorizontal className="h-4 w-4 text-blue-600" /> Municipal Officer Actions
              </h2>

              {/* Assign Department */}
              <div className="space-y-2 border-b border-slate-100 pb-4">
                <label className="block text-xs font-semibold text-slate-700">Assign Department</label>
                <select
                  value={deptId}
                  onChange={(e) => setDeptId(e.target.value)}
                  className="w-full rounded-lg border border-slate-300 px-3 py-1.5 text-xs"
                >
                  <option value="">Select department...</option>
                  {departments?.map((d) => (
                    <option key={d.id} value={d.id}>
                      {d.name}
                    </option>
                  ))}
                </select>
                <input
                  type="text"
                  value={assignNotes}
                  onChange={(e) => setAssignNotes(e.target.value)}
                  placeholder="Dispatch notes (optional)"
                  className="w-full rounded-lg border border-slate-300 px-3 py-1.5 text-xs"
                />
                <button
                  type="button"
                  disabled={!deptId || assignMut.isPending}
                  onClick={() => assignMut.mutate()}
                  className="w-full rounded-lg bg-slate-900 py-2 text-xs font-semibold text-white hover:bg-slate-800 disabled:opacity-50"
                >
                  Assign Department
                </button>
              </div>

              {/* Update Status */}
              <div className="space-y-2 border-b border-slate-100 pb-4">
                <label className="block text-xs font-semibold text-slate-700">Update Status</label>
                <select
                  value={newStatus || complaint.status}
                  onChange={(e) => setNewStatus(e.target.value)}
                  className="w-full rounded-lg border border-slate-300 px-3 py-1.5 text-xs"
                >
                  {['Submitted', 'Under Review', 'Assigned', 'In Progress', 'Resolved', 'Rejected'].map(
                    (s) => (
                      <option key={s} value={s}>
                        {s}
                      </option>
                    )
                  )}
                </select>
                <input
                  type="text"
                  value={statusRemarks}
                  onChange={(e) => setStatusRemarks(e.target.value)}
                  placeholder="Citizen-visible remarks"
                  className="w-full rounded-lg border border-slate-300 px-3 py-1.5 text-xs"
                />
                <input
                  type="text"
                  value={internalNotes}
                  onChange={(e) => setInternalNotes(e.target.value)}
                  placeholder="Internal officer notes"
                  className="w-full rounded-lg border border-slate-300 px-3 py-1.5 text-xs"
                />
                <button
                  type="button"
                  disabled={statusMut.isPending}
                  onClick={() => statusMut.mutate()}
                  className="w-full rounded-lg bg-blue-600 py-2 text-xs font-semibold text-white hover:bg-blue-700 disabled:opacity-50"
                >
                  Save Status Update
                </button>
              </div>

              {/* After Photo */}
              <div className="space-y-2 border-b border-slate-100 pb-4">
                <label className="block text-xs font-semibold text-slate-700">
                  Upload After-Resolution Photo
                </label>
                <label className="flex cursor-pointer items-center justify-center gap-2 rounded-lg border border-dashed border-slate-300 bg-slate-50 py-2 text-xs font-medium text-slate-700 hover:border-blue-500">
                  <Upload className="h-3.5 w-3.5" />
                  {afterImgMut.isPending ? 'Uploading...' : 'Select Resolution Photo'}
                  <input
                    type="file"
                    accept="image/jpeg,image/png,image/webp"
                    className="hidden"
                    onChange={(e) => {
                      const f = e.target.files?.[0]
                      if (f) afterImgMut.mutate(f)
                    }}
                  />
                </label>
              </div>

              {/* Manual Priority Override */}
              <div className="space-y-2">
                <label className="block text-xs font-semibold text-slate-700">
                  Override Priority (Audited)
                </label>
                <input
                  type="number"
                  min={0}
                  max={100}
                  value={overrideScore}
                  onChange={(e) => setOverrideScore(e.target.value)}
                  placeholder="New score (0-100)"
                  className="w-full rounded-lg border border-slate-300 px-3 py-1.5 text-xs"
                />
                <textarea
                  rows={2}
                  value={overrideReason}
                  onChange={(e) => setOverrideReason(e.target.value)}
                  placeholder="Mandatory justification (min 5 chars)"
                  className="w-full rounded-lg border border-slate-300 px-3 py-1.5 text-xs"
                />
                <button
                  type="button"
                  disabled={!overrideScore || overrideReason.trim().length < 5 || overrideMut.isPending}
                  onClick={() => overrideMut.mutate()}
                  className="w-full rounded-lg bg-orange-600 py-2 text-xs font-semibold text-white hover:bg-orange-700 disabled:opacity-50"
                >
                  Apply Audited Override
                </button>
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  )
}
