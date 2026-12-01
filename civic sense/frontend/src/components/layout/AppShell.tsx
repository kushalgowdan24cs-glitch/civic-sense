import React, { useState } from 'react'
import { Link, NavLink, useNavigate } from 'react-router-dom'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import {
  BarChart3,
  Bell,
  CheckCheck,
  FilePlus2,
  LayoutDashboard,
  LogOut,
  MapPin,
  Menu,
  ShieldAlert,
  User as UserIcon,
  X,
  CopyCheck,
} from 'lucide-react'
import { useAuth } from '../../context/AuthContext'
import { api } from '../../lib/api'
import { cn, formatDateTime } from '../../lib/utils'

interface NavItem {
  to: string
  label: string
  icon: React.ReactNode
}

export function AppShell({ children }: { children: React.ReactNode }) {
  const { user, logout } = useAuth()
  const navigate = useNavigate()
  const queryClient = useQueryClient()
  const [mobileOpen, setMobileOpen] = useState(false)
  const [notifOpen, setNotifOpen] = useState(false)

  const { data: notifications } = useQuery({
    queryKey: ['notifications'],
    queryFn: api.getNotifications,
    enabled: !!user,
    refetchInterval: 20000,
  })

  const markReadMut = useMutation({
    mutationFn: (id: string) => api.markNotificationRead(id),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['notifications'] }),
  })

  const markAllMut = useMutation({
    mutationFn: api.markAllNotificationsRead,
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['notifications'] }),
  })

  const navItems: NavItem[] = []
  if (user?.role === 'citizen') {
    navItems.push(
      { to: '/citizen/dashboard', label: 'My Reports', icon: <LayoutDashboard className="h-4 w-4" /> },
      { to: '/citizen/report', label: 'Report Issue', icon: <FilePlus2 className="h-4 w-4" /> },
      { to: '/map', label: 'Civic Map', icon: <MapPin className="h-4 w-4" /> }
    )
  } else if (user?.role === 'officer') {
    navItems.push(
      { to: '/officer/dashboard', label: 'Triage Queue', icon: <ShieldAlert className="h-4 w-4" /> },
      { to: '/officer/duplicates', label: 'Duplicate Review', icon: <CopyCheck className="h-4 w-4" /> },
      { to: '/map', label: 'Civic Map', icon: <MapPin className="h-4 w-4" /> }
    )
  } else if (user?.role === 'admin') {
    navItems.push(
      { to: '/admin/dashboard', label: 'Admin Analytics', icon: <BarChart3 className="h-4 w-4" /> },
      { to: '/officer/dashboard', label: 'Operations Queue', icon: <ShieldAlert className="h-4 w-4" /> },
      { to: '/officer/duplicates', label: 'Duplicates', icon: <CopyCheck className="h-4 w-4" /> },
      { to: '/map', label: 'Civic Map', icon: <MapPin className="h-4 w-4" /> }
    )
  }

  const handleLogout = async () => {
    await logout()
    navigate('/login')
  }

  const unread = notifications?.unread_count || 0

  return (
    <div className="min-h-screen bg-slate-50 text-slate-900">
      <header className="sticky top-0 z-40 border-b border-slate-800 bg-slate-950 text-white">
        <div className="mx-auto flex h-16 max-w-7xl items-center justify-between px-4 sm:px-6 lg:px-8">
          <div className="flex items-center gap-6">
            <Link to="/" className="flex items-center gap-2.5">
              <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-blue-600 font-bold text-white">
                CP
              </div>
              <div>
                <span className="text-base font-bold tracking-tight text-white">CivicPulse</span>
                <span className="ml-2 hidden rounded bg-slate-800 px-1.5 py-0.5 text-[10px] font-semibold uppercase tracking-wider text-blue-300 sm:inline">
                  {user?.role}
                </span>
              </div>
            </Link>

            <nav className="hidden items-center gap-1 md:flex">
              {navItems.map((item) => (
                <NavLink
                  key={item.to}
                  to={item.to}
                  className={({ isActive }) =>
                    cn(
                      'flex items-center gap-2 rounded-lg px-3 py-2 text-sm font-medium transition-colors',
                      isActive
                        ? 'bg-blue-600 text-white'
                        : 'text-slate-300 hover:bg-slate-800 hover:text-white'
                    )
                  }
                >
                  {item.icon}
                  {item.label}
                </NavLink>
              ))}
            </nav>
          </div>

          <div className="flex items-center gap-3">
            {/* Notifications bell */}
            <div className="relative">
              <button
                type="button"
                onClick={() => setNotifOpen((o) => !o)}
                aria-label="Notifications"
                className="relative rounded-lg p-2 text-slate-300 hover:bg-slate-800 hover:text-white"
              >
                <Bell className="h-5 w-5" />
                {unread > 0 && (
                  <span className="absolute right-1 top-1 flex h-4 min-w-4 items-center justify-center rounded-full bg-red-600 px-1 text-[10px] font-bold text-white">
                    {unread > 9 ? '9+' : unread}
                  </span>
                )}
              </button>

              {notifOpen && (
                <div className="absolute right-0 mt-2 w-80 sm:w-96 rounded-xl border border-slate-200 bg-white text-slate-900 shadow-xl z-50">
                  <div className="flex items-center justify-between border-b border-slate-100 px-4 py-3">
                    <span className="text-sm font-semibold">Notifications ({unread} unread)</span>
                    {unread > 0 && (
                      <button
                        type="button"
                        onClick={() => markAllMut.mutate()}
                        className="inline-flex items-center gap-1 text-xs font-medium text-blue-600 hover:text-blue-700"
                      >
                        <CheckCheck className="h-3.5 w-3.5" /> Mark all read
                      </button>
                    )}
                  </div>
                  <div className="max-h-80 divide-y divide-slate-100 overflow-y-auto">
                    {notifications?.items.length ? (
                      notifications.items.map((n) => (
                        <div
                          key={n.id}
                          onClick={() => {
                            if (!n.is_read) markReadMut.mutate(n.id)
                            if (n.complaint_id) {
                              setNotifOpen(false)
                              navigate(`/complaints/${n.complaint_id}`)
                            }
                          }}
                          className={cn(
                            'cursor-pointer px-4 py-3 transition hover:bg-slate-50',
                            !n.is_read && 'bg-blue-50/50'
                          )}
                        >
                          <div className="flex items-start justify-between gap-2">
                            <p className="text-xs font-semibold text-slate-900">{n.title}</p>
                            {!n.is_read && <span className="mt-1 h-2 w-2 shrink-0 rounded-full bg-blue-600" />}
                          </div>
                          <p className="mt-1 text-xs text-slate-600">{n.message}</p>
                          <p className="mt-1 text-[10px] text-slate-400">{formatDateTime(n.created_at)}</p>
                        </div>
                      ))
                    ) : (
                      <p className="p-6 text-center text-xs text-slate-500">No notifications yet.</p>
                    )}
                  </div>
                </div>
              )}
            </div>

            <Link
              to="/profile"
              className="hidden items-center gap-2 rounded-lg border border-slate-800 bg-slate-900 px-3 py-1.5 text-xs font-medium text-slate-200 hover:bg-slate-800 sm:flex"
            >
              <UserIcon className="h-3.5 w-3.5 text-blue-400" />
              <span className="max-w-36 truncate">{user?.full_name}</span>
            </Link>

            <button
              type="button"
              onClick={handleLogout}
              title="Sign out"
              className="inline-flex items-center gap-1.5 rounded-lg bg-slate-800 px-3 py-1.5 text-xs font-medium text-slate-200 hover:bg-slate-700"
            >
              <LogOut className="h-3.5 w-3.5" />
              <span className="hidden sm:inline">Logout</span>
            </button>

            <button
              type="button"
              onClick={() => setMobileOpen((m) => !m)}
              className="rounded-lg p-2 text-slate-300 hover:bg-slate-800 md:hidden"
              aria-label="Toggle menu"
            >
              {mobileOpen ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}
            </button>
          </div>
        </div>

        {mobileOpen && (
          <div className="border-t border-slate-800 bg-slate-900 px-4 py-3 md:hidden">
            <div className="flex flex-col gap-1">
              {navItems.map((item) => (
                <NavLink
                  key={item.to}
                  to={item.to}
                  onClick={() => setMobileOpen(false)}
                  className={({ isActive }) =>
                    cn(
                      'flex items-center gap-2 rounded-lg px-3 py-2 text-sm font-medium',
                      isActive ? 'bg-blue-600 text-white' : 'text-slate-300 hover:bg-slate-800'
                    )
                  }
                >
                  {item.icon}
                  {item.label}
                </NavLink>
              ))}
              <Link
                to="/profile"
                onClick={() => setMobileOpen(false)}
                className="flex items-center gap-2 rounded-lg px-3 py-2 text-sm font-medium text-slate-300 hover:bg-slate-800"
              >
                <UserIcon className="h-4 w-4" /> Profile
              </Link>
            </div>
          </div>
        )}
      </header>

      <main className="mx-auto max-w-7xl px-4 py-6 sm:px-6 lg:px-8">{children}</main>
    </div>
  )
}
