# Community Skill Bank for Disaster & Emergency Response

A full-stack disaster coordination platform enabling municipal emergency coordinators and civil defense authorities to register, verify, match, and deploy community volunteers by competency, credential status, availability, and Haversine proximity.

---

## 1. Problem Statement & Solution Overview

During floods, earthquakes, fires, cyclones, and urban trauma events, response agencies face severe coordination bottlenecks:
- Fragmented knowledge of citizen medical, rescue, engineering, and logistics skills
- Lack of hard eligibility enforcement (inactive, unavailable, out-of-radius, or uncredentialed personnel)
- Unbounded manual dispatch without explainable multi-factor ranking
- Communication failures during degraded/offline network conditions

Community Skill Bank solves this with:
- **Role-Based Operations:** `admin`, `skilled_volunteer`, `citizen_volunteer`, and legacy `volunteer` roles
- **Standardized 9-Domain Taxonomy & Verification:** Skills (`beginner`..`expert`), admin-reviewed credentials (`VolunteerCertification`), and training logs (`VolunteerTraining`)
- **Two-Stage Matching & Recommendations:** Hard Stage 1 eligibility checks + deterministic Stage 2 scoring (`Skill 40 / Proficiency 25 / Experience 15 / Proximity 20`)
- **Assignment Lifecycle State Machine:** `pending` -> `accepted`/`rejected` -> `assigned` -> `in_progress` -> `completed`/`cancelled` with requirement quota locking
- **Real-Time & Offline-First Synchronization:** Single-use ticket WebSockets (`WS /api/ws`), delta change feeds (`GET /api/sync/changes`), and persistent `client_action_id` idempotency (`SyncActionLog`)
- **Deterministic Simulation & Observability:** Isolated pre-disaster capacity modeling (`SimulationScenario`), immutable audit trail (`AuditLog`), and operational metrics

---

## 2. Verified Technology Stack

| Layer | Implemented Stack |
|---|---|
| **Frontend** | React `19.2.8`, Vite `8.3.0`, React Router DOM `7.18.4`, Leaflet `1.9.4` + OpenStreetMap, `lucide-react` `1.48.0`, Custom CSS design tokens (`frontend/src/styles/`), Native `fetch` (`ApiClient`) |
| **Frontend QA / Lint** | Oxlint `1.81.0`, custom Node ESM test runner (`npm test` enforcing throwing `console.assert`) |
| **Backend** | Python `3.11.9` (venv), FastAPI `0.141.1`, Starlette, Uvicorn, Pydantic `2.13.4` (`email-validator`), SQLAlchemy `2.0.51`, Alembic `1.18.5` |
| **Auth & Security** | `python-jose` (HS256 JWT), native `bcrypt` `4.0.1`, single-use SHA-256 password reset tokens (`PasswordResetToken`), single-use WS connection tickets, sliding-window rate limiting |
| **Database** | PostgreSQL (`psycopg2-binary`) in live deployment; isolated SQLite (`StaticPool`/temp DB) for `pytest` and reproducible benchmarks |
| **Benchmarks & Plots** | Deterministic synthetic harness (`experiments/run_experiments.py`, seed `42`) + `matplotlib` `3.11.2` (`experiments/generate_charts.py`) |

*(Note: Tailwind CSS, Axios, Flutter mobile apps, Argon2, Service Worker/IndexedDB PWA storage, and AI/ML/LLM-based ranking are **not** present in this codebase; any references in historical project notes reflect planned future work.)*

---

## 3. Repository Structure

```text
community-skill-bank/
├── backend/
│   ├── app/
│   │   ├── api/            # 17 FastAPI routers (117 HTTP operations across 96 paths + 1 WS endpoint)
│   │   ├── database/       # engine/session config & fresh/existing init_db.py helper
│   │   ├── models/         # 15 SQLAlchemy modules defining 19 relational tables
│   │   ├── schemas/        # Pydantic v2 request/response schemas
│   │   ├── services/       # matching, recommendations, sync, simulation, analytics, intelligence, audit
│   │   ├── utils/          # security, rate_limit, observability, canonical taxonomy
│   │   └── main.py         # FastAPI entry point & middleware stack
│   ├── migrations/         # Alembic env.py & 13 additive revisions through f5a6b7c8d9e0
│   ├── tests/              # Isolated SQLite pytest suite (12 unit & integration tests)
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── components/     # Command center, emergency, matching, simulation, trust, navigation UI
│   │   ├── context/        # AuthContext, NotificationContext, SyncContext, ThemeContext
│   │   ├── pages/          # Admin, volunteer, and public routes
│   │   ├── services/       # 21 domain services over native fetch ApiClient + offline adapter
│   │   └── tests/          # 16 ESM test suites + run_all.mjs runner
│   └── package.json
├── experiments/            # Reproducible scalability, baseline, sensitivity & sync benchmarks
│   ├── results/            # Raw CSV and JSON experimental measurements
│   └── charts/             # Generated matplotlib PNG figures
└── docs/                   # System, API, Database, SRS, Workflow & UI documentation
```

---

## 4. Setup, Database Initialization & Verification

### Backend Setup & Migrations
```bash
# 1. Configure .env from .env.example (set strong SECRET_KEY and DATABASE_URL)
# 2. Initialize a fresh DB or safely upgrade an existing DB (alembic revision f5a6b7c8d9e0)
cd backend
../venv/Scripts/python.exe -m app.database.init_db
# Run FastAPI dev server
../venv/Scripts/python.exe -m uvicorn app.main:app --reload
```

### Frontend Build & Checks
```bash
cd frontend
npm run lint
npm run build
npm test
```

### Isolated Backend Tests & Reproducible Benchmarks
```bash
# Backend isolated SQLite test suite (never mutates live PostgreSQL)
cd backend
../venv/Scripts/python.exe -m pytest -v

# Reproducible experiments & charts (from repo root)
venv/Scripts/python.exe experiments/run_experiments.py
python experiments/generate_charts.py
```

---

## 5. Team & Academic Context

Developed as a B.Tech Information Technology project (**Community Skill Bank for Disaster & Emergency Response**) and audited/remediated across security, matching correctness, offline synchronization, database lineage, testing, and empirical benchmarking.

**Deliverable Reports:**
- [PROJECT_REMEDIATION_REPORT.md](file:///d:/community-skill-bank/PROJECT_REMEDIATION_REPORT.md)
- [RESEARCH_PAPER_DATA.md](file:///d:/community-skill-bank/RESEARCH_PAPER_DATA.md)
- [EXPERIMENTAL_RESULTS.md](file:///d:/community-skill-bank/EXPERIMENTAL_RESULTS.md)
- [TEST_REPORT.md](file:///d:/community-skill-bank/TEST_REPORT.md)
- [SECURITY_AUDIT.md](file:///d:/community-skill-bank/SECURITY_AUDIT.md)
- [PAPER_CORRECTION_CHECKLIST.md](file:///d:/community-skill-bank/PAPER_CORRECTION_CHECKLIST.md)
