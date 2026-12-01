import { useMemo } from 'react'
import { Link } from 'react-router-dom'
import L from 'leaflet'
import { CircleMarker, MapContainer, Marker, Popup, TileLayer, useMapEvents } from 'react-leaflet'
import { priorityHexColor } from '../../lib/utils'
import { resolveMediaUrl } from '../../lib/api'
import type { MapMarker } from '../../types/api'
import { PriorityBadge, StatusBadge } from '../ui/Badges'

// Fix default Leaflet marker icon assets in Vite builds
const pinSvg = encodeURIComponent(
  `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 36" width="28" height="42">
    <path d="M12 0C5.4 0 0 5.4 0 12c0 9 12 24 12 24s12-15 12-24C24 5.4 18.6 0 12 0z" fill="#2563eb"/>
    <circle cx="12" cy="12" r="5" fill="#ffffff"/>
  </svg>`
)
const PickerIcon = L.icon({
  iconUrl: `data:image/svg+xml;charset=UTF-8,${pinSvg}`,
  iconSize: [28, 42],
  iconAnchor: [14, 42],
})

function createPriorityIcon(level: string, count: number) {
  const color = priorityHexColor(level)
  const label = count > 1 ? String(count) : ''
  const svg = encodeURIComponent(
    `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 32 32" width="30" height="30">
      <circle cx="16" cy="16" r="13" fill="${color}" stroke="#ffffff" stroke-width="2.5"/>
      ${label ? `<text x="16" y="20" text-anchor="middle" fill="#ffffff" font-size="11" font-family="Inter,sans-serif" font-weight="700">${label}</text>` : ''}
    </svg>`
  )
  return L.icon({
    iconUrl: `data:image/svg+xml;charset=UTF-8,${svg}`,
    iconSize: [30, 30],
    iconAnchor: [15, 15],
    popupAnchor: [0, -14],
  })
}

function ClickHandler({ onPick }: { onPick: (lat: number, lng: number) => void }) {
  useMapEvents({
    click(e) {
      onPick(Number(e.latlng.lat.toFixed(6)), Number(e.latlng.lng.toFixed(6)))
    },
  })
  return null
}

interface CivicMapProps {
  markers?: MapMarker[]
  center?: [number, number]
  zoom?: number
  heightClass?: string
  pickerMode?: boolean
  pickedPosition?: [number, number] | null
  onPickPosition?: (lat: number, lng: number) => void
  clusterMode?: boolean
}

export function CivicMap({
  markers = [],
  center = [12.9716, 77.5946],
  zoom = 13,
  heightClass = 'h-[480px]',
  pickerMode = false,
  pickedPosition = null,
  onPickPosition,
  clusterMode = false,
}: CivicMapProps) {
  // Simple grid-based spatial clustering when clusterMode is enabled
  const clustered = useMemo(() => {
    if (!clusterMode || markers.length <= 6) return { singles: markers, clusters: [] as { lat: number; lng: number; items: MapMarker[] }[] }
    const cellSize = 0.01
    const buckets = new Map<string, MapMarker[]>()
    for (const m of markers) {
      const key = `${Math.round(m.latitude / cellSize)}_${Math.round(m.longitude / cellSize)}`
      const arr = buckets.get(key) || []
      arr.push(m)
      buckets.set(key, arr)
    }
    const singles: MapMarker[] = []
    const clusters: { lat: number; lng: number; items: MapMarker[] }[] = []
    for (const arr of buckets.values()) {
      if (arr.length === 1) {
        singles.push(arr[0])
      } else {
        const avgLat = arr.reduce((s, i) => s + i.latitude, 0) / arr.length
        const avgLng = arr.reduce((s, i) => s + i.longitude, 0) / arr.length
        clusters.push({ lat: avgLat, lng: avgLng, items: arr })
      }
    }
    return { singles, clusters }
  }, [clusterMode, markers])

  return (
    <div className={`overflow-hidden rounded-xl border border-slate-200 bg-slate-100 ${heightClass}`}>
      <MapContainer center={pickedPosition || center} zoom={zoom} className="h-full w-full">
        <TileLayer
          attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>'
          url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
        />

        {pickerMode && onPickPosition && <ClickHandler onPick={onPickPosition} />}

        {pickerMode && pickedPosition && (
          <Marker position={pickedPosition} icon={PickerIcon}>
            <Popup>
              <div className="text-xs font-medium">
                Selected Location: {pickedPosition[0].toFixed(5)}, {pickedPosition[1].toFixed(5)}
              </div>
            </Popup>
          </Marker>
        )}

        {clustered.clusters.map((cl, idx) => (
          <CircleMarker
            key={`cl-${idx}`}
            center={[cl.lat, cl.lng]}
            radius={18}
            pathOptions={{ color: '#1d4ed8', fillColor: '#2563eb', fillOpacity: 0.85 }}
          >
            <Popup>
              <div className="min-w-52 space-y-2 text-xs">
                <p className="font-bold text-slate-900">
                  Cluster ({cl.items.length} Civic Issues)
                </p>
                <div className="max-h-40 space-y-1.5 overflow-y-auto">
                  {cl.items.map((item) => (
                    <Link
                      key={item.id}
                      to={`/complaints/${item.id}`}
                      className="block rounded border border-slate-200 p-1.5 hover:bg-slate-50"
                    >
                      <div className="flex items-center justify-between gap-2">
                        <span className="font-semibold text-blue-600">{item.complaint_code}</span>
                        <PriorityBadge level={item.priority_level} />
                      </div>
                      <p className="mt-0.5 truncate text-slate-700">{item.category_name}</p>
                    </Link>
                  ))}
                </div>
              </div>
            </Popup>
          </CircleMarker>
        ))}

        {clustered.singles.map((m) => (
          <Marker
            key={m.id}
            position={[m.latitude, m.longitude]}
            icon={createPriorityIcon(m.priority_level, m.report_count)}
          >
            <Popup>
              <div className="w-60 space-y-2 text-xs">
                <div className="flex items-center justify-between">
                  <span className="font-bold text-slate-900">{m.complaint_code}</span>
                  <PriorityBadge level={m.priority_level} score={m.priority_score} />
                </div>
                {m.thumbnail_url && (
                  <img
                    src={resolveMediaUrl(m.thumbnail_url)}
                    alt={m.category_name}
                    className="h-24 w-full rounded-md object-cover"
                  />
                )}
                <p className="font-semibold text-slate-800">{m.title || m.category_name}</p>
                <p className="text-slate-600">{m.address || m.ward_or_area || 'Pinned location'}</p>
                <div className="flex items-center justify-between pt-1">
                  <StatusBadge status={m.status} />
                  <Link
                    to={`/complaints/${m.id}`}
                    className="font-semibold text-blue-600 hover:underline"
                  >
                    View Details →
                  </Link>
                </div>
              </div>
            </Popup>
          </Marker>
        ))}
      </MapContainer>
    </div>
  )
}
