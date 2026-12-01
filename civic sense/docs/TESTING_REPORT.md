# Testing Report — CivicPulse

## 1. Executed Test Suites (2026-12-01)

| Suite | Command | Result | Notes |
|---|---|---|---|
| **AI Service (`pytest`)** | `python -m pytest ai_service/tests -v` | **4 / 4 PASSED** | Verified `/health`, `/predict` fallback integrity & 64-bit pHash, corrupt-image `400` rejection, `/similarity/text` & `/similarity/image`. |
| **Backend API (`pytest`)** | `cd backend; python -m pytest tests -v` | **4 / 4 PASSED** | Verified `/health`, `/categories`, registration/login, strict RBAC `403` isolation, upload validation, complaint submission with mocked AI client, low-confidence priority independence, safety escalation, duplicate detection & officer review, department assignment, after-image upload, priority override + audit log, notifications, and live DB analytics. |
| **Frontend (`vitest`)** | `cd frontend; npm test` | **3 / 3 PASSED** | Verified `PriorityBadge`/`StatusBadge`, `LandingPage`, and `LoginPage` demo account controls. |
| **Frontend Build (`tsc + vite`)** | `cd frontend; npm run build` | **PASSED (0 errors)** | Clean TypeScript compilation and Vite production bundle (`dist/`). |

## 2. Bugs Found & Fixed During Testing
1. **`ai_service` corrupt image HTTP status**: `PIL.UnidentifiedImageError` inherited from `OSError` rather than `ValueError`, causing `/predict` to return `500` instead of `400`. Fixed in `ai_service/app/preprocessing.py` by catching decode errors and raising `ValueError`.
2. **TypeScript build strictness**: Removed unused `React` imports in `AdminDashboardPage.tsx` and `ComplaintTrackingPage.tsx`, and added `/// <reference types="vitest/config" />` to `frontend/vite.config.ts`.

## 3. Remaining Verification / Optional Enhancements
- Live browser E2E tests via Playwright (not installed/run yet).
- Full Docker Compose PostgreSQL+PostGIS verification once Docker Desktop daemon is started.
- Training `MobileNetV3-Small` on a real labeled civic dataset to replace the honest `rule_based_fallback`.
