# Software Requirements Specification (SRS)

## 1. Project Title
Community Skill Bank for Disaster & Emergency Response

## 2. Introduction
Community Skill Bank is a web-based emergency preparedness and volunteer orchestration platform enabling municipal coordinators to register, verify, spatially match, assign, and track skilled and citizen volunteers during disasters.

## 3. Problem Statement
During acute disasters (floods, earthquakes, fires, medical surges), emergency responders struggle to identify nearby qualified volunteers quickly, verify active credentials, respect volunteer travel limits, and coordinate dispatches during network degradation.

## 4. Proposed Solution
A FastAPI + PostgreSQL + React platform with:
- Centralized volunteer capability, certification, training, and availability registries
- Two-stage deterministic Haversine + 100-point rule-based volunteer matching
- Assignment lifecycle tracking with quota enforcement and WebSocket alerts
- Offline-resilient synchronization with persistent idempotency and server-authoritative conflict resolution

## 5. Objectives
- Enact hard eligibility safety checks (active account, available status, radius/travel limit, verified non-expired credentials for gated tasks)
- Rank eligible responders deterministically with explainable per-factor score breakdowns
- Enforce RBAC, coordinate/contact privacy, and audit accountability

## 6. Scope (Implemented vs. Planned)
- **Implemented:** Auth/RBAC, single-use token password reset, rate limiting, 9-domain taxonomy, two-stage matching/recommendations, assignment state machine, verification queue, community drills, WebSockets (`WS /api/ws`), offline sync batch/delta APIs, deterministic capacity simulation, volunteer & admin analytics, deterministic knowledge search, audit trail.
- **Planned / Not Implemented:** AI/ML predictive ranking, LLM-based RAG synthesis, cryptographic PKI passport signing, native Flutter mobile app, browser Service Worker offline asset caching.

## 7. Functional Requirements
- Authenticated registration, JWT login, token-based reset, and role-based portal routing
- Emergency reporting (by admins and volunteers), requirement definition, and map visualization
- Deterministic matching, recommendation ranking, and capacity-guarded dispatch
- Credential/training submission and administrative verification
- Real-time notifications (`WS /api/ws?ticket=...`) and offline action reconciliation (`POST /api/sync`)

## 8. Non-Functional Requirements
- **Security:** `bcrypt` password hashing, strict production `SECRET_KEY` check, single-use WS tickets, PII redaction, HTTP security headers, credential-sanitized logging
- **Reliability & Concurrency:** Persistent `SyncActionLog` deduplication and locked requirement quota enforcement
- **Traceability:** `X-Request-ID` middleware and append-only `audit_logs`

## 9. User Roles
- `admin` — Full system command, user lifecycle, credential verification, assignment dispatch, analytics, audits, simulations
- `skilled_volunteer` — Verified domain skill responder (`Skills`, `Certifications`, `Training`, `Skill Passport`, `Analytics`, `Report Emergency`, `Assignments`)
- `citizen_volunteer` (and legacy `volunteer`) — General community assistance responder (`General Emergency Assistance` when verification is not mandated)

## 10. Verified Technology Stack
- **Frontend:** React `19.2.8`, Vite `8.3.0`, React Router `7.18.4`, Leaflet `1.9.4`, `lucide-react`, native `fetch` `ApiClient`, custom CSS tokens
- **Backend:** FastAPI `0.141.1`, Python `3.11.9` (venv), SQLAlchemy `2.0.51`, Alembic `1.18.5`, Pydantic `2.13.4`
- **Database:** PostgreSQL (`psycopg2-binary`) in deployment; isolated SQLite in automated test/benchmark suites
- **Maps:** OpenStreetMap tiles via Leaflet + Nominatim reverse geocoding
- **Authentication:** `python-jose` HS256 JWT + native `bcrypt` + single-use SHA-256 reset tokens + single-use WS tickets
