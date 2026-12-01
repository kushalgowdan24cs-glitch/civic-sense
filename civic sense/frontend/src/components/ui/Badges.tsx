import { cn, priorityBadgeClass, statusBadgeClass } from '../../lib/utils'
import type { ComplaintStatus, PriorityLevel } from '../../types/api'

export function PriorityBadge({
  level,
  score,
}: {
  level: PriorityLevel | string
  score?: number
}) {
  return (
    <span
      className={cn(
        'inline-flex items-center gap-1 rounded-full border px-2.5 py-0.5 text-xs font-semibold',
        priorityBadgeClass(level)
      )}
    >
      <span
        className={cn('h-1.5 w-1.5 rounded-full', {
          'bg-red-600': level === 'Critical',
          'bg-orange-600': level === 'High',
          'bg-amber-600': level === 'Medium',
          'bg-slate-500': level === 'Low',
        })}
      />
      {level}
      {score !== undefined ? ` (${Math.round(score)})` : ''}
    </span>
  )
}

export function StatusBadge({ status }: { status: ComplaintStatus | string }) {
  return (
    <span
      className={cn(
        'inline-flex items-center rounded-full border px-2.5 py-0.5 text-xs font-semibold',
        statusBadgeClass(status)
      )}
    >
      {status}
    </span>
  )
}
