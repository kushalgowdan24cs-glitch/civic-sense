import { Link } from 'react-router-dom'
import { motion } from 'framer-motion'
import {
  ArrowRight,
  BrainCircuit,
  CopyCheck,
  Gauge,
  MapPin,
  ShieldCheck,
  Sparkles,
} from 'lucide-react'
import { useAuth } from '../context/AuthContext'

export function LandingPage() {
  const { user } = useAuth()

  const dashboardHref =
    user?.role === 'admin'
      ? '/admin/dashboard'
      : user?.role === 'officer'
      ? '/officer/dashboard'
      : '/citizen/dashboard'

  return (
    <div className="min-h-screen bg-white text-slate-900">
      <header className="border-b border-slate-200 bg-slate-950 text-white">
        <div className="mx-auto flex h-16 max-w-7xl items-center justify-between px-4 sm:px-6 lg:px-8">
          <div className="flex items-center gap-2.5">
            <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-blue-600 font-bold text-white">
              CP
            </div>
            <span className="text-lg font-bold tracking-tight">CivicPulse</span>
          </div>
          <div className="flex items-center gap-3">
            <Link
              to="/map"
              className="hidden rounded-lg px-3 py-2 text-sm font-medium text-slate-300 hover:bg-slate-800 hover:text-white sm:inline-block"
            >
              Live Civic Map
            </Link>
            {user ? (
              <Link
                to={dashboardHref}
                className="inline-flex items-center gap-1.5 rounded-lg bg-blue-600 px-4 py-2 text-sm font-semibold text-white hover:bg-blue-500"
              >
                Open Dashboard <ArrowRight className="h-4 w-4" />
              </Link>
            ) : (
              <>
                <Link
                  to="/login"
                  className="rounded-lg px-3 py-2 text-sm font-medium text-slate-200 hover:bg-slate-800"
                >
                  Sign In
                </Link>
                <Link
                  to="/register"
                  className="rounded-lg bg-blue-600 px-4 py-2 text-sm font-semibold text-white hover:bg-blue-500"
                >
                  Report an Issue
                </Link>
              </>
            )}
          </div>
        </div>
      </header>

      <section className="relative overflow-hidden bg-gradient-to-b from-slate-950 via-slate-900 to-slate-800 py-20 text-white">
        <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
          <motion.div
            initial={{ opacity: 0, y: 12 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.45 }}
            className="max-w-3xl"
          >
            <div className="inline-flex items-center gap-2 rounded-full border border-blue-500/30 bg-blue-500/10 px-3 py-1 text-xs font-semibold text-blue-300">
              <Sparkles className="h-3.5 w-3.5" />
              AI-Assisted Civic Triage & Prioritization Platform
            </div>
            <h1 className="mt-5 text-4xl font-extrabold tracking-tight text-white sm:text-5xl">
              Smart Civic Issue Detection, Reporting & Prioritization
            </h1>
            <p className="mt-5 text-lg leading-relaxed text-slate-300">
              Connecting citizens, municipal engineers, and city administrators on one transparent
              platform—automatically classifying street hazards, clustering duplicate reports, and
              ranking critical safety issues first.
            </p>
            <div className="mt-8 flex flex-wrap gap-3">
              <Link
                to={user ? '/citizen/report' : '/register'}
                className="inline-flex items-center gap-2 rounded-xl bg-blue-600 px-6 py-3 text-sm font-semibold text-white shadow-lg shadow-blue-600/25 hover:bg-blue-500"
              >
                Submit a Civic Report <ArrowRight className="h-4 w-4" />
              </Link>
              <Link
                to="/map"
                className="inline-flex items-center gap-2 rounded-xl border border-slate-700 bg-slate-900/70 px-6 py-3 text-sm font-semibold text-slate-100 hover:bg-slate-800"
              >
                <MapPin className="h-4 w-4 text-blue-400" /> Explore Interactive Map
              </Link>
            </div>
          </motion.div>
        </div>
      </section>

      <section className="mx-auto max-w-7xl px-4 py-16 sm:px-6 lg:px-8">
        <div className="text-center">
          <h2 className="text-2xl font-bold tracking-tight text-slate-900 sm:text-3xl">
            End-to-End Civic Intelligence Pipeline
          </h2>
          <p className="mt-2 text-sm text-slate-600">
            Built for accountability, explainable triage, and rapid municipal resolution.
          </p>
        </div>

        <div className="mt-10 grid gap-6 sm:grid-cols-2 lg:grid-cols-4">
          {[
            {
              icon: <BrainCircuit className="h-6 w-6 text-blue-600" />,
              title: 'Computer Vision Triage',
              desc: 'Dedicated MobileNetV3 inference service classifies 8 civic categories with transparent confidence and honest fallback alerts.',
            },
            {
              icon: <CopyCheck className="h-6 w-6 text-indigo-600" />,
              title: 'Duplicate Clustering',
              desc: 'Combines GPS radius, category similarity, perceptual image hashing, and text similarity to surface duplicates for officer review.',
            },
            {
              icon: <Gauge className="h-6 w-6 text-orange-600" />,
              title: 'Explainable Priority Engine',
              desc: 'Scores 0–100 across Severity, Frequency, Safety Impact, Age, and Location Sensitivity—never penalized by low AI confidence.',
            },
            {
              icon: <ShieldCheck className="h-6 w-6 text-emerald-600" />,
              title: 'Audited Governance',
              desc: 'Role-isolated dashboards, department dispatch, before/after resolution proof, and immutable priority override audit logs.',
            },
          ].map((feat) => (
            <div
              key={feat.title}
              className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm transition hover:shadow-md"
            >
              <div className="inline-flex rounded-xl bg-slate-100 p-3">{feat.icon}</div>
              <h3 className="mt-4 text-base font-bold text-slate-900">{feat.title}</h3>
              <p className="mt-2 text-sm leading-relaxed text-slate-600">{feat.desc}</p>
            </div>
          ))}
        </div>
      </section>
    </div>
  )
}
