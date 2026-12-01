import { describe, expect, it } from 'vitest'
import { render, screen } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { PriorityBadge, StatusBadge } from '../components/ui/Badges'
import { AuthProvider } from '../context/AuthContext'
import { ToastProvider } from '../context/ToastContext'
import { LandingPage } from '../pages/LandingPage'
import { LoginPage } from '../pages/LoginPage'

function wrap(ui: React.ReactNode) {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } })
  return (
    <QueryClientProvider client={qc}>
      <ToastProvider>
        <AuthProvider>
          <MemoryRouter>{ui}</MemoryRouter>
        </AuthProvider>
      </ToastProvider>
    </QueryClientProvider>
  )
}

describe('CivicPulse UI components & pages', () => {
  it('renders priority and status badges cleanly', () => {
    render(
      <div>
        <PriorityBadge level="Critical" score={92} />
        <StatusBadge status="In Progress" />
      </div>
    )
    expect(screen.getByText(/Critical \(92\)/i)).toBeInTheDocument()
    expect(screen.getByText(/In Progress/i)).toBeInTheDocument()
  })

  it('renders landing page hero and workflow capabilities', () => {
    render(wrap(<LandingPage />))
    expect(
      screen.getByText(/Smart Civic Issue Detection, Reporting & Prioritization/i)
    ).toBeInTheDocument()
    expect(screen.getByText(/Computer Vision Triage/i)).toBeInTheDocument()
    expect(screen.getByText(/Explainable Priority Engine/i)).toBeInTheDocument()
  })

  it('renders login page with demo credential quick-fill buttons', () => {
    render(wrap(<LoginPage />))
    expect(screen.getByText(/Sign in to your portal/i)).toBeInTheDocument()
    expect(screen.getByRole('button', { name: /Demo Citizen/i })).toBeInTheDocument()
    expect(screen.getByRole('button', { name: /Municipal Officer/i })).toBeInTheDocument()
    expect(screen.getByRole('button', { name: /System Admin/i })).toBeInTheDocument()
  })
})
