import { clsx, type ClassValue } from 'clsx'
import { twMerge } from 'tailwind-merge'
import type { ComplaintStatus, PriorityLevel } from '../types/api'

export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs))
}

export function formatDateTime(iso: string | null | undefined): string {
  if (!iso) return '—'
  const d = new Date(iso)
  return d.toLocaleString(undefined, {
    year: 'numeric',
    month: 'short',
    day: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
  })
}

export function priorityBadgeClass(level: PriorityLevel | string): string {
  switch (level) {
    case 'Critical':
      return 'bg-red-100 text-red-800 border-red-200'
    case 'High':
      return 'bg-orange-100 text-orange-800 border-orange-200'
    case 'Medium':
      return 'bg-amber-100 text-amber-800 border-amber-200'
    default:
      return 'bg-slate-100 text-slate-700 border-slate-200'
  }
}

export function priorityHexColor(level: PriorityLevel | string): string {
  switch (level) {
    case 'Critical':
      return '#dc2626'
    case 'High':
      return '#ea580c'
    case 'Medium':
      return '#d97706'
    default:
      return '#475569'
  }
}

export function statusBadgeClass(status: ComplaintStatus | string): string {
  switch (status) {
    case 'Resolved':
      return 'bg-emerald-100 text-emerald-800 border-emerald-200'
    case 'In Progress':
      return 'bg-blue-100 text-blue-800 border-blue-200'
    case 'Assigned':
      return 'bg-indigo-100 text-indigo-800 border-indigo-200'
    case 'Under Review':
      return 'bg-amber-100 text-amber-800 border-amber-200'
    case 'Rejected':
      return 'bg-rose-100 text-rose-800 border-rose-200'
    default:
      return 'bg-slate-100 text-slate-800 border-slate-200'
  }
}
