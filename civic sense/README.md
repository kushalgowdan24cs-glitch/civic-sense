# CivicPulse — Smart Civic Issue Detection, Reporting and Prioritization System

A full-stack civic technology SaaS platform connecting **Citizens**, **Municipal Officers**, and **Administrators** with AI-assisted issue classification, composite duplicate detection, explainable priority scoring, interactive OpenStreetMap visualization, and live database analytics.

---

## Architecture

- **`frontend/`**: React 19 + Vite + TypeScript + Tailwind CSS v4 + TanStack Query + React Leaflet + Recharts
- **`backend/`**: FastAPI + SQLAlchemy 2.0 + Alembic + Pydantic v2 + PyJWT + Bcrypt + SlowAPI
- **`ai_service/`**: Dedicated FastAPI inference & similarity microservice (`MobileNetV3-Small`, OpenCV `pHash`, TF-IDF text similarity, reproducible `training/` pipeline, and explicit rule-based fallback)
- **`docs/`**: Project tracking, architecture, ER schema, API contracts, priority engine spec, AI model doc, and testing reports

---

## Quick Start (Local Development)

### 1. Environment Configuration
```powershell
Copy-Item .env.example .env
```
By default `.env` uses `sqlite:///./civicpulse.db` for instant local startup without requiring Docker. To use PostgreSQL + PostGIS, set `DATABASE_URL` in `.env` or run with Docker Compose.

### 2. Start Services
**Option A — Single launcher script (Windows PowerShell):**
```powershell
.\scripts\dev.ps1
```

**Option B — Manual terminals:**
```powershell
# Terminal 1: AI Service (port 8001)
cd ai_service
uvicorn app.main:app --host 127.0.0.1 --port 8001 --reload

# Terminal 2: Backend API (port 8000)
cd backend
uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload

# Terminal 3: Frontend SPA (port 5173)
cd frontend
npm install
npm run dev
```

### 3. Docker Compose (PostgreSQL + PostGIS + Full Stack)
```bash
docker compose up --build
```
- Frontend: `http://localhost:3000`
- Backend API & Swagger: `http://localhost:8000/docs`
- AI Service: `http://localhost:8001/health`

---

## Demo Accounts (Seeded Automatically on First Run)

| Role | Email | Password |
|---|---|---|
| Citizen | `citizen@civicpulse.demo` | `Citizen@123` |
| Municipal Officer | `officer@civicpulse.demo` | `Officer@123` |
| System Administrator | `admin@civicpulse.demo` | `Admin@123` |

---

## Running Automated Tests

```powershell
# AI Service tests
python -m pytest ai_service/tests -v

# Backend API & Engine tests
cd backend && python -m pytest tests -v

# Frontend Unit/UI tests & Production Build
cd frontend && npm test && npm run build
```

---

## AI Model Training Pipeline (`ai_service/training/`)

1. Organize labeled civic issue images under `ai_service/data/raw/<category_slug>/`.
2. Prepare stratified splits:
   ```bash
   cd ai_service
   python -m training.dataset_prep --raw-dir data/raw --out data/processed/manifest.json
   ```
3. Train MobileNetV3-Small classifier:
   ```bash
   python -m training.train --manifest data/processed/manifest.json --out models/civic_mobilenetv3.pt
   ```
4. Evaluate on held-out test set:
   ```bash
   python -m training.evaluate --manifest data/processed/manifest.json --weights models/civic_mobilenetv3.pt --out models/eval_report.json
   ```
> Until civic-specific weights are trained and placed at `AI_MODEL_WEIGHTS_PATH`, `/predict` transparently reports `inference_source: "rule_based_fallback"` and `is_trained_model: false`.
