import React from 'react'
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { AppShell } from './components/layout/AppShell'
import { LoadingState } from './components/ui/States'
import { AuthProvider, useAuth } from './context/AuthContext'
import { ToastProvider } from './context/ToastContext'
import { AdminDashboardPage } from './pages/AdminDashboardPage'
import { CitizenDashboardPage } from './pages/CitizenDashboardPage'
import { CivicMapPage } from './pages/CivicMapPage'
import { ComplaintTrackingPage } from './pages/ComplaintTrackingPage'
import { LandingPage } from './pages/LandingPage'
import { LoginPage } from './pages/LoginPage'
import { OfficerDashboardPage } from './pages/OfficerDashboardPage'
import { OfficerDuplicatesPage } from './pages/OfficerDuplicatesPage'
import { ProfilePage } from './pages/ProfilePage'
import { RegisterPage } from './pages/RegisterPage'
import { ReportIssuePage } from './pages/ReportIssuePage'
import type { RoleName } from './types/api'

const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      retry: 1,
      staleTime: 15_000,
    },
  },
})

function ProtectedRoute({
  children,
  allowedRoles,
}: {
  children: React.ReactNode
  allowedRoles?: RoleName[]
}) {
  const { user, isLoading } = useAuth()
  if (isLoading) {
    return (
      <div className="p-8">
        <LoadingState label="Verifying session..." />
      </div>
    )
  }
  if (!user) return <Navigate to="/login" replace />
  if (allowedRoles && !allowedRoles.includes(user.role)) {
    const fallback =
      user.role === 'admin'
        ? '/admin/dashboard'
        : user.role === 'officer'
        ? '/officer/dashboard'
        : '/citizen/dashboard'
    return <Navigate to={fallback} replace />
  }
  return <AppShell>{children}</AppShell>
}

function PublicOrAuthedMap() {
  const { user, isLoading } = useAuth()
  if (isLoading) {
    return (
      <div className="p-8">
        <LoadingState label="Loading map..." />
      </div>
    )
  }
  if (user) {
    return (
      <AppShell>
        <CivicMapPage />
      </AppShell>
    )
  }
  return (
    <div className="min-h-screen bg-slate-50">
      <header className="border-b border-slate-800 bg-slate-950 text-white">
        <div className="mx-auto flex h-16 max-w-7xl items-center justify-between px-4 sm:px-6 lg:px-8">
          <a href="/" className="flex items-center gap-2.5 font-bold">
            <span className="flex h-8 w-8 items-center justify-center rounded-lg bg-blue-600 text-white">
              CP
            </span>
            CivicPulse
          </a>
          <div className="flex items-center gap-3 text-sm">
            <a href="/login" className="rounded-lg px-3 py-1.5 text-slate-200 hover:bg-slate-800">
              Sign In
            </a>
            <a href="/register" className="rounded-lg bg-blue-600 px-4 py-1.5 font-semibold text-white hover:bg-blue-500">
              Report Issue
            </a>
          </div>
        </div>
      </header>
      <main className="mx-auto max-w-7xl px-4 py-6 sm:px-6 lg:px-8">
        <CivicMapPage />
      </main>
    </div>
  )
}

export function AppRoutes() {
  return (
    <Routes>
      <Route path="/" element={<LandingPage />} />
      <Route path="/login" element={<LoginPage />} />
      <Route path="/register" element={<RegisterPage />} />

      {/* Public or Authenticated Interactive Civic Map */}
      <Route path="/map" element={<PublicOrAuthedMap />} />

      {/* Citizen Routes */}
      <Route
        path="/citizen/dashboard"
        element={
          <ProtectedRoute allowedRoles={['citizen', 'admin']}>
            <CitizenDashboardPage />
          </ProtectedRoute>
        }
      />
      <Route
        path="/citizen/report"
        element={
          <ProtectedRoute allowedRoles={['citizen', 'officer', 'admin']}>
            <ReportIssuePage />
          </ProtectedRoute>
        }
      />

      {/* Tracking & Detail */}
      <Route
        path="/complaints/:id"
        element={
          <ProtectedRoute>
            <ComplaintTrackingPage />
          </ProtectedRoute>
        }
      />
      <Route
        path="/track/:code"
        element={
          <ProtectedRoute>
            <ComplaintTrackingPage />
          </ProtectedRoute>
        }
      />

      {/* Municipal Officer Routes */}
      <Route
        path="/officer/dashboard"
        element={
          <ProtectedRoute allowedRoles={['officer', 'admin']}>
            <OfficerDashboardPage />
          </ProtectedRoute>
        }
      />
      <Route
        path="/officer/duplicates"
        element={
          <ProtectedRoute allowedRoles={['officer', 'admin']}>
            <OfficerDuplicatesPage />
          </ProtectedRoute>
        }
      />

      {/* Admin Routes */}
      <Route
        path="/admin/dashboard"
        element={
          <ProtectedRoute allowedRoles={['admin']}>
            <AdminDashboardPage />
          </ProtectedRoute>
        }
      />

      <Route
        path="/profile"
        element={
          <ProtectedRoute>
            <ProfilePage />
          </ProtectedRoute>
        }
      />

      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  )
}

export default function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <ToastProvider>
        <AuthProvider>
          <BrowserRouter>
            <AppRoutes />
          </BrowserRouter>
        </AuthProvider>
      </ToastProvider>
    </QueryClientProvider>
  )
}
