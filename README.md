# Community Skill Bank for Disaster & Emergency Response

A full-stack disaster coordination platform enabling municipal emergency coordinators and civil defense authorities to register, verify, match, and deploy community volunteers by competency, credential status, availability, and Haversine proximity.

---

## 1. Problem Statement & Solution Overview

During floods, earthquakes, fires, cyclones, and urban trauma events, response agencies face severe coordination bottlenecks:
- Fragmented knowledge of citizen medical, rescue, engineering, and logistics skills
- Lack of hard eligibility enforcement (inactive, unavailable, out-of-radius, or uncredentialed personnel)
- Unbounded manual dispatch without explainable multi-factor ranking
- Communication failures during degraded/offline network conditions

Community Skill Bank addresses these challenges with:
- **Role-Based Operations:** `admin`, `skilled_volunteer`, `citizen_volunteer`, and legacy `volunteer` roles
- **Standardized 9-Domain Taxonomy & Verification:** Canonical skill categories (`beginner`..`expert`), admin-reviewed credentials (`VolunteerCertification`), and training logs (`VolunteerTraining`)
- **Two-Stage Matching & Recommendations:** Hard Stage 1 eligibility checks (active, available, Haversine radius + travel cap, verified non-expired credentials when `requires_verification` is enabled) + deterministic Stage 2 scoring (`Skill 40 / Proficiency 25 / Experience 15 / Proximity 20`)
- **Assignment Lifecycle State Machine:** `pending` -> `accepted`/`rejected` -> `assigned` -> `in_progress` -> `completed`/`cancelled` with per-requirement quota locking (`SELECT ... FOR UPDATE`)
- **Real-Time & Offline-First Synchronization:** Single-use ticket WebSockets (`WS /api/ws`), cross-thread ASGI alert broadcasting, delta change feeds (`GET /api/sync/changes`), and persistent `client_action_id` deduplication (`SyncActionLog`)
- **Deterministic Simulation & Observability:** Isolated pre-disaster capacity modeling (`SimulationScenario`, non-double-counting allocation), immutable audit trail (`AuditLog`), and operational telemetry

---

## 2. Verified Technology Stack

| Layer | Implemented Stack |
|---|---|
| **Frontend** | React `19.2.8`, Vite `8.3.0`, React Router DOM `7.18.4`, Leaflet `1.9.4` + OpenStreetMap, `lucide-react` `1.48.0`, custom CSS design tokens (`frontend/src/styles/`), native `fetch` (`ApiClient`) |
| **Frontend QA, Lint & E2E** | Oxlint `1.81.0`, strict Node ESM runner (`npm test`, `16/16`), headless Google Chrome via Playwright (`experiments/e2e_playwright.py`, `4/4` workflows) |
| **Backend** | Python `3.11.9` (`venv`), FastAPI `0.141.1`, Starlette, Uvicorn, Pydantic `2.13.4` (`email-validator`), SQLAlchemy `2.0.51`, Alembic `1.18.5` |
| **Auth, Recovery & Security** | `python-jose` (HS256 JWT), native `bcrypt` `4.0.1`, single-use SHA-256 `PasswordResetToken`, optional SMTP relay (`email_service.py`, failing closed with HTTP `503` when unconfigured), single-use WebSocket handshake tickets (`POST /api/ws/ticket`), sliding-window rate limiting |
| **Database** | PostgreSQL `17.9` (`psycopg2-binary`) for live operation & isolated test/benchmark DBs (`community_skill_bank_bench`, `community_skill_bank_e2e`); isolated SQLite for `pytest` |
| **Benchmarks & Charts** | Deterministic PostgreSQL 17.9 & SQLite benchmark harnesses (`experiments/run_pg_experiments.py`, `experiments/run_experiments.py`, seed `42`) + `matplotlib` `3.11.2` (`experiments/generate_charts.py`) |

*(Note: Tailwind CSS, Axios, Flutter mobile apps, Argon2, Passlib, Service Worker/IndexedDB PWA storage, and AI/ML/LLM ranking are **not** present in this codebase; references in earlier notes reflect future/out-of-scope concepts.)*

---

## 3. Repository Structure

```text
community-skill-bank/
├── backend/
│   ├── app/
│   │   ├── api/            # 17 FastAPI routers (117 HTTP operations across 96 paths + 1 WS endpoint)
│   │   ├── database/       # Engine/session config & fresh/existing init_db.py initializer
│   │   ├── models/         # SQLAlchemy models defining 19 relational tables
│   │   ├── schemas/        # Pydantic v2 request/response schemas
│   │   ├── services/       # Matching, recommendations, sync, simulation, analytics, intelligence, audit, realtime
│   │   ├── utils/          # security, email_service, rate_limit, observability, canonical taxonomy
│   │   └── main.py         # FastAPI entry point, CORS, security headers & observability middleware
│   ├── migrations/         # Alembic env.py & 13 additive revisions through f5a6b7c8d9e0
│   ├── tests/              # Isolated SQLite pytest suite (12 unit & integration tests)
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── components/     # Command center, emergency, matching, simulation, trust, navigation UI
│   │   ├── context/        # AuthContext, NotificationContext, SyncContext, ThemeContext
│   │   ├── pages/          # Admin, volunteer, and public routes
│   │   ├── services/       # 21 domain services over native fetch ApiClient + runtimeMode fallback guard
│   │   ├── tests/          # 16 ESM test suites + strict run_all.mjs runner
│   │   └── utils/          # roles & runtimeMode environment guard
│   └── package.json
├── experiments/
│   ├── data/               # Anonymized synthetic cohort exports (Seed = 42, N = 500)
│   ├── results/            # Raw CSV & JSON outputs (PG 17.9, SQLite, WS reconnect, Playwright E2E)
│   ├── charts/             # 6 matplotlib PNG figures
│   ├── run_pg_experiments.py
│   ├── run_experiments.py
│   ├── test_ws_reconnect_e2e.py
│   ├── e2e_playwright.py
│   └── generate_charts.py
├── docs/                   # System, API, Database, SRS, Workflow & UI documentation
├── RESEARCH_EVIDENCE.zip   # Packaged verification reports, scripts, synthetic data, results & charts
└── *.md                    # Remediation, security, testing, benchmark & IEEE checklist reports
```

---

## 4. Setup, Database Initialization & Configuration

1. Copy `.env.example` to `.env` and configure a strong `SECRET_KEY` (>= 16 characters, non-default) and `DATABASE_URL`.
2. *(Optional)* Configure self-service password-reset email delivery with `ENABLE_PASSWORD_RESET_EMAIL=true`, `SMTP_HOST`, `SMTP_PORT`, `SMTP_USER`, and `SMTP_PASSWORD`. When unset, `POST /api/auth/forgot-password` fails closed (`HTTP 503`), and administrators can issue recovery tokens via `POST /api/admin/users/{id}/reset-token`.
3. Initialize a greenfield database or safely upgrade an existing PostgreSQL database (current Alembic head `f5a6b7c8d9e0`):

```bash
cd backend
../venv/Scripts/python.exe -m app.database.init_db
../venv/Scripts/python.exe -m uvicorn app.main:app --reload
```

---

## 5. Verification, Live E2E & Reproducible Benchmarks

```bash
# 1. Backend isolated pytest suite (12/12 passed)
cd backend
../venv/Scripts/python.exe -m pytest -v

# 2. Frontend lint, production build & strict JS test suite (16/16 passed)
cd ../frontend
npm run lint
npm run build
npm test

# 3. Live isolated PostgreSQL WebSocket disconnect/reconnect & Playwright Chrome E2E
cd ..
venv/Scripts/python.exe experiments/test_ws_reconnect_e2e.py
venv/Scripts/python.exe experiments/e2e_playwright.py

# 4. Reproducible PostgreSQL 17.9 + SQLite benchmarks & chart generation (Seed = 42)
venv/Scripts/python.exe experiments/run_pg_experiments.py
venv/Scripts/python.exe experiments/run_experiments.py
python experiments/generate_charts.py
```

### Summary of Verified Measurements
- **Backend `pytest`:** `12 / 12` passed (`36.10s`, isolated SQLite).
- **Frontend Suite & Build:** `16 / 16` passed (`npm test`), `0` `oxlint` errors (`354` warnings across `203` files), Vite build succeeded (`2,070` modules in `10.83s`).
- **Live Playwright Chrome E2E (PostgreSQL `community_skill_bank_e2e`):** `4 / 4` workflows passed (`0` page errors, `0` HTTP `5xx`).
- **Live WebSocket Reconnect Recovery:** `57.12 ms` ticket handshake, `118.02 ms` live push, ticket replay rejected, `18.94 ms` reconnect, `2 / 2` offline missed broadcasts recovered via `/api/sync/notifications`.
- **PostgreSQL 17.9 Scalability (`N = 100..10,000`):** Optimized matching `p50` scaled from `16.664 ms` (`3.53x`) to `1920.089 ms` (**`6.45x` speedup** over `12381.056 ms` full-table scan), achieving `1.0000` precision/recall with `exact_oracle_parity = True` against an independent raw SQL oracle.

---

## 6. Deliverables & Documentation

- [PROJECT_REMEDIATION_REPORT.md](PROJECT_REMEDIATION_REPORT.md)
- [RESEARCH_PAPER_DATA.md](RESEARCH_PAPER_DATA.md)
- [EXPERIMENTAL_RESULTS.md](EXPERIMENTAL_RESULTS.md)
- [TEST_REPORT.md](TEST_REPORT.md)
- [SECURITY_AUDIT.md](SECURITY_AUDIT.md)
- [PAPER_CORRECTION_CHECKLIST.md](PAPER_CORRECTION_CHECKLIST.md)
- [RESEARCH_EVIDENCE.zip](RESEARCH_EVIDENCE.zip) (`43` files, scrubbed of secrets/credentials/real user data)
- Team-aligned technical docs in [docs/](docs/COMPLETE_SYSTEM_DOCUMENTATION.md)
