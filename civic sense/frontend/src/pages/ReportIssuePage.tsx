import React, { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { useQuery } from '@tanstack/react-query'
import {
  AlertTriangle,
  BrainCircuit,
  CheckCircle2,
  LocateFixed,
  Loader2,
  Send,
  UploadCloud,
} from 'lucide-react'
import { CivicMap } from '../components/map/CivicMap'
import { useToast } from '../context/ToastContext'
import { api } from '../lib/api'
import type { ImageAnalysisResponse } from '../types/api'

export function ReportIssuePage() {
  const navigate = useNavigate()
  const { showToast } = useToast()

  const { data: categories } = useQuery({
    queryKey: ['categories'],
    queryFn: api.getCategories,
  })

  const [selectedFile, setSelectedFile] = useState<File | null>(null)
  const [previewUrl, setPreviewUrl] = useState<string>('')
  const [analyzing, setAnalyzing] = useState(false)
  const [aiResult, setAiResult] = useState<ImageAnalysisResponse | null>(null)

  const [categorySlug, setCategorySlug] = useState('')
  const [title, setTitle] = useState('')
  const [description, setDescription] = useState('')
  const [lat, setLat] = useState<number>(12.9716)
  const [lng, setLng] = useState<number>(77.5946)
  const [address, setAddress] = useState('')
  const [wardOrArea, setWardOrArea] = useState('')
  const [sensitivityZone, setSensitivityZone] = useState('standard')
  const [submitting, setSubmitting] = useState(false)

  const handleImageChange = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0]
    if (!file) return
    setSelectedFile(file)
    setPreviewUrl(URL.createObjectURL(file))
    setAnalyzing(true)
    try {
      const res = await api.analyzeImage(file)
      setAiResult(res)
      if (res.predicted_category_slug) {
        setCategorySlug(res.predicted_category_slug)
      }
      showToast(
        'info',
        res.is_trained_model ? 'AI Classification Ready' : 'Visual Fallback Active',
        res.is_trained_model
          ? `Suggested: ${res.predicted_category_name} (${Math.round(res.confidence * 100)}%)`
          : 'Please review and confirm the issue category below.'
      )
    } catch (err) {
      showToast('error', 'Image check failed', err instanceof Error ? err.message : 'Invalid image')
    } finally {
      setAnalyzing(false)
    }
  }

  const handleGeolocate = () => {
    if (!navigator.geolocation) {
      showToast('error', 'Geolocation unavailable', 'Please click the map to pin the location.')
      return
    }
    navigator.geolocation.getCurrentPosition(
      (pos) => {
        setLat(Number(pos.coords.latitude.toFixed(6)))
        setLng(Number(pos.coords.longitude.toFixed(6)))
        showToast('success', 'Location detected', 'Map pin updated to your current GPS position.')
      },
      () => {
        showToast('error', 'Location permission denied', 'Click directly on the map to set the pin.')
      }
    )
  }

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!categorySlug) {
      showToast('error', 'Category required', 'Please select or confirm an issue category.')
      return
    }
    setSubmitting(true)
    try {
      const fd = new FormData()
      fd.append('category_slug', categorySlug)
      fd.append('title', title)
      fd.append('description', description)
      fd.append('latitude', String(lat))
      fd.append('longitude', String(lng))
      fd.append('address', address)
      fd.append('ward_or_area', wardOrArea)
      fd.append('sensitivity_zone', sensitivityZone)

      if (aiResult) {
        if (aiResult.predicted_category_slug) {
          fd.append('ai_predicted_category_slug', aiResult.predicted_category_slug)
        }
        fd.append('ai_confidence', String(aiResult.confidence))
        fd.append('ai_inference_source', aiResult.inference_source)
        if (aiResult.staged_file_url) fd.append('staged_file_url', aiResult.staged_file_url)
        if (aiResult.staged_storage_key) fd.append('staged_storage_key', aiResult.staged_storage_key)
        if (aiResult.mime_type) fd.append('staged_mime_type', aiResult.mime_type)
        if (aiResult.file_size_bytes) fd.append('staged_file_size', String(aiResult.file_size_bytes))
        if (aiResult.perceptual_hash) fd.append('perceptual_hash', aiResult.perceptual_hash)
        if (aiResult.embedding) fd.append('embedding_json', JSON.stringify(aiResult.embedding))
      } else if (selectedFile) {
        fd.append('file', selectedFile)
      }

      const created = await api.createComplaint(fd)
      showToast(
        'success',
        `Submitted ${created.complaint_code}`,
        `Calculated priority: ${created.current_priority_level} (${Math.round(
          created.current_priority_score
        )}/100)`
      )
      navigate(`/track/${created.complaint_code}`)
    } catch (err) {
      showToast('error', 'Submission failed', err instanceof Error ? err.message : 'Error')
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <div className="mx-auto max-w-5xl space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-900">Report a Civic Issue</h1>
        <p className="text-sm text-slate-600">
          Upload a photo for AI detection, pinpoint the exact location on OpenStreetMap, and submit.
        </p>
      </div>

      <form onSubmit={handleSubmit} className="grid gap-6 lg:grid-cols-2">
        {/* Left column: Photo + AI + Details */}
        <div className="space-y-5 rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
          <div>
            <label className="block text-xs font-semibold uppercase tracking-wide text-slate-700">
              1. Issue Photo (JPEG / PNG / WEBP, max 10MB)
            </label>
            <label className="mt-2 flex cursor-pointer flex-col items-center justify-center rounded-xl border-2 border-dashed border-slate-300 bg-slate-50 p-6 text-center hover:border-blue-500 hover:bg-blue-50/30">
              {previewUrl ? (
                <img src={previewUrl} alt="Preview" className="max-h-48 rounded-lg object-contain" />
              ) : (
                <>
                  <UploadCloud className="h-8 w-8 text-blue-600" />
                  <span className="mt-2 text-sm font-medium text-slate-700">
                    Click to upload photo for AI detection
                  </span>
                </>
              )}
              <input
                type="file"
                accept="image/jpeg,image/png,image/webp"
                onChange={handleImageChange}
                className="hidden"
              />
            </label>

            {analyzing && (
              <div className="mt-3 flex items-center gap-2 rounded-lg bg-blue-50 px-3 py-2 text-xs font-medium text-blue-800">
                <Loader2 className="h-4 w-4 animate-spin" /> Running image validation & AI classification...
              </div>
            )}

            {aiResult && !analyzing && (
              <div
                className={`mt-3 rounded-xl border p-3.5 text-xs ${
                  aiResult.is_trained_model
                    ? 'border-emerald-200 bg-emerald-50/70'
                    : 'border-amber-200 bg-amber-50/70'
                }`}
              >
                <div className="flex items-center justify-between gap-2">
                  <span className="inline-flex items-center gap-1.5 font-bold text-slate-900">
                    <BrainCircuit className="h-4 w-4 text-blue-600" />
                    {aiResult.is_trained_model
                      ? 'Trained AI Model Prediction'
                      : 'Rule-Based Fallback Suggestion'}
                  </span>
                  <span className="rounded-full bg-white px-2 py-0.5 font-semibold text-slate-700">
                    {Math.round(aiResult.confidence * 100)}% confidence
                  </span>
                </div>
                {aiResult.predicted_category_name && (
                  <p className="mt-1.5 font-medium text-slate-800">
                    Suggested Category: <strong>{aiResult.predicted_category_name}</strong>
                  </p>
                )}
                {aiResult.fallback_reason && (
                  <p className="mt-1 flex items-start gap-1 text-amber-800">
                    <AlertTriangle className="mt-0.5 h-3.5 w-3.5 shrink-0" />
                    {aiResult.fallback_reason}
                  </p>
                )}
                {aiResult.top_predictions.length > 0 && (
                  <div className="mt-2 flex flex-wrap gap-1.5">
                    {aiResult.top_predictions.map((cand) => (
                      <button
                        key={cand.slug}
                        type="button"
                        onClick={() => setCategorySlug(cand.slug)}
                        className={`rounded-lg border px-2 py-1 text-[11px] font-medium ${
                          categorySlug === cand.slug
                            ? 'border-blue-600 bg-blue-600 text-white'
                            : 'border-slate-300 bg-white text-slate-700 hover:border-blue-400'
                        }`}
                      >
                        {cand.name} ({Math.round(cand.confidence * 100)}%)
                      </button>
                    ))}
                  </div>
                )}
              </div>
            )}
          </div>

          <div>
            <label className="block text-xs font-semibold uppercase tracking-wide text-slate-700">
              2. Confirm or Select Issue Category *
            </label>
            <select
              required
              value={categorySlug}
              onChange={(e) => setCategorySlug(e.target.value)}
              className="mt-1.5 w-full rounded-xl border border-slate-300 px-3 py-2 text-sm focus:border-blue-600 focus:outline-none"
            >
              <option value="">Select category...</option>
              {categories?.map((cat) => (
                <option key={cat.slug} value={cat.slug}>
                  {cat.name}
                </option>
              ))}
            </select>
          </div>

          <div>
            <label className="block text-xs font-semibold uppercase tracking-wide text-slate-700">
              3. Short Summary Title
            </label>
            <input
              type="text"
              value={title}
              onChange={(e) => setTitle(e.target.value)}
              placeholder="e.g., Deep pothole near hospital gate"
              className="mt-1.5 w-full rounded-xl border border-slate-300 px-3 py-2 text-sm focus:border-blue-600 focus:outline-none"
            />
          </div>

          <div>
            <label className="block text-xs font-semibold uppercase tracking-wide text-slate-700">
              4. Problem Description * (min 10 characters)
            </label>
            <textarea
              required
              minLength={10}
              rows={4}
              value={description}
              onChange={(e) => setDescription(e.target.value)}
              placeholder="Describe the hazard, size, traffic/safety impact, or landmarks..."
              className="mt-1.5 w-full rounded-xl border border-slate-300 px-3 py-2 text-sm focus:border-blue-600 focus:outline-none"
            />
          </div>

          <div>
            <label className="block text-xs font-semibold uppercase tracking-wide text-slate-700">
              5. Area Sensitivity Zone
            </label>
            <select
              value={sensitivityZone}
              onChange={(e) => setSensitivityZone(e.target.value)}
              className="mt-1.5 w-full rounded-xl border border-slate-300 px-3 py-2 text-sm focus:border-blue-600 focus:outline-none"
            >
              <option value="standard">Standard Residential / Commercial</option>
              <option value="school_zone">School / College Zone</option>
              <option value="hospital_zone">Hospital / Emergency Route</option>
              <option value="major_arterial">Major Arterial Road / Junction</option>
              <option value="industrial">Industrial Corridor</option>
            </select>
          </div>
        </div>

        {/* Right column: Map Picker & Address */}
        <div className="flex flex-col justify-between space-y-5 rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
          <div className="space-y-4">
            <div className="flex items-center justify-between">
              <label className="text-xs font-semibold uppercase tracking-wide text-slate-700">
                6. Pin Location on Interactive Map *
              </label>
              <button
                type="button"
                onClick={handleGeolocate}
                className="inline-flex items-center gap-1.5 rounded-lg border border-blue-200 bg-blue-50 px-3 py-1.5 text-xs font-semibold text-blue-700 hover:bg-blue-100"
              >
                <LocateFixed className="h-3.5 w-3.5" /> Auto-Detect GPS
              </button>
            </div>

            <CivicMap
              pickerMode
              heightClass="h-72"
              pickedPosition={[lat, lng]}
              onPickPosition={(newLat, newLng) => {
                setLat(newLat)
                setLng(newLng)
              }}
            />

            <div className="grid grid-cols-2 gap-3">
              <div>
                <label className="block text-[11px] font-semibold uppercase text-slate-500">
                  Latitude
                </label>
                <input
                  type="number"
                  step="any"
                  required
                  value={lat}
                  onChange={(e) => setLat(Number(e.target.value))}
                  className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-1.5 font-mono text-xs"
                />
              </div>
              <div>
                <label className="block text-[11px] font-semibold uppercase text-slate-500">
                  Longitude
                </label>
                <input
                  type="number"
                  step="any"
                  required
                  value={lng}
                  onChange={(e) => setLng(Number(e.target.value))}
                  className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-1.5 font-mono text-xs"
                />
              </div>
            </div>

            <div>
              <label className="block text-xs font-semibold uppercase tracking-wide text-slate-700">
                Street Address / Landmark
              </label>
              <input
                type="text"
                value={address}
                onChange={(e) => setAddress(e.target.value)}
                placeholder="e.g., MG Road opposite Metro Station"
                className="mt-1.5 w-full rounded-xl border border-slate-300 px-3 py-2 text-sm"
              />
            </div>

            <div>
              <label className="block text-xs font-semibold uppercase tracking-wide text-slate-700">
                Ward / Neighborhood
              </label>
              <input
                type="text"
                value={wardOrArea}
                onChange={(e) => setWardOrArea(e.target.value)}
                placeholder="e.g., Ward 12 - Central"
                className="mt-1.5 w-full rounded-xl border border-slate-300 px-3 py-2 text-sm"
              />
            </div>
          </div>

          <div className="border-t border-slate-100 pt-4">
            <div className="mb-3 flex items-center gap-2 text-xs text-slate-600">
              <CheckCircle2 className="h-4 w-4 text-emerald-600" />
              Automatic duplicate check & transparent priority scoring run on submission.
            </div>
            <button
              type="submit"
              disabled={submitting}
              className="flex w-full items-center justify-center gap-2 rounded-xl bg-blue-600 py-3 text-sm font-semibold text-white shadow-sm hover:bg-blue-700 disabled:opacity-60"
            >
              {submitting ? 'Submitting Complaint...' : 'Submit Civic Complaint'}
              <Send className="h-4 w-4" />
            </button>
          </div>
        </div>
      </form>
    </div>
  )
}
