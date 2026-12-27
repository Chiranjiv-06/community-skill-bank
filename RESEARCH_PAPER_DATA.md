# Research Paper Data & Technical Audit: Community Skill Bank for Disaster and Emergency Response

**Audit Basis:** Direct recursive inspection of source code, database models, Alembic migrations, API routes, frontend pages/services, automated tests, and workspace documentation (`320` repository files).  
**Primary Source of Truth:** Actual implemented source code in `d:/community-skill-bank`.  
**Confidentiality Note:** No credentials, passwords, or `.env` secrets are included in this document. All measured metrics strictly reflect observed outputs in this session; unexecuted evaluations are explicitly separated as proposed experiments.

---

## Classification Legend

Every finding and system capability in this report is classified under one of five verification categories:

| Status | Definition |
| :--- | :--- |
| **Implemented** | Verified present and executable end-to-end in source code against the FastAPI/PostgreSQL backend or React frontend. |
| **Partially Implemented** | Core logic exists, but exhibits incomplete integration, missing enforcement, hardcoded UI fallbacks, or scope limitations. |
| **Mock / Simulated** | Driven by static fixtures (`frontend/src/data/mockData.js`, `dev*.js`) or deterministic simulated fallback formulas without live backend/external service backing. |
| **Planned** | Referenced in `README.md`, `docs/`, or UI labels, with no backing implementation in the codebase. |
| **Unverified** | Claimed in existing documentation (e.g., `20/20` backend module test suites) or runtime behavior not directly executed against a live database in this session. |

---

## 1. Project Overview, Problem Statement, Objectives, Scope, and Potential Research Contributions

### 1.1 Project Overview & Problem Statement
During acute emergencies and disasters (floods, earthquakes, fires, cyclones, medical surges), municipal authorities and incident commanders face four operational coordination bottlenecks documented in [README.md](file:///d:/community-skill-bank/README.md#L9-L38) and addressed across the system architecture:
1. **Skill Fragmentation:** Difficulty locating nearby individuals possessing verified life-safety competencies (medical trauma care, swift-water rescue, logistics, communications, shelter operations).
2. **Spatial & Capacity Mismatch:** Dispatching volunteers without considering great-circle distance or individual travel capacity constraints.
3. **Opaque Decision Ranking:** Lack of deterministic, auditable explanations when selecting or prioritizing responders under high-urgency staffing deficits.
4. **Connectivity Degradation:** Field responder operations fail when disaster zones experience intermittent network outages or conflicting concurrent updates.

### 1.2 Objectives & System Scope
Based on actual implemented endpoints and modules ([main.py](file:///d:/community-skill-bank/backend/app/main.py#L34-L158), [AppRoutes.jsx](file:///d:/community-skill-bank/frontend/src/routes/AppRoutes.jsx#L1-L166)):
- **In Scope (Implemented / Partially Implemented):**
  - Role-based volunteer & incident management (`admin`, `skilled_volunteer`, `citizen_volunteer`, legacy `volunteer`).
  - Geolocation-bounded Haversine proximity search and deterministic two-stage, 100-point rule-based volunteer matching.
  - Explainable requirement-prioritized volunteer recommendations and deterministic incident intelligence.
  - Structured assignment lifecycle state machine (`pending` $\rightarrow$ `accepted`/`rejected` $\rightarrow$ `assigned` $\rightarrow$ `in_progress` $\rightarrow$ `completed`/`cancelled`).
  - Credential verification (`VolunteerCertification`, `VolunteerTraining`), post-mission feedback (`AssignmentFeedback`), and deterministic reliability tiering.
  - Non-emergency community preparedness activities & capacity-locked RSVPs (`CommunityActivity`, `CommunityParticipation`).
  - Real-time notifications via WebSockets (`WS /api/ws`) and offline delta/batch synchronization (`POST /api/sync`).
  - Deterministic disaster capacity simulation (`SimulationScenario`) and append-only audit logging (`AuditLog`).
- **Out of Scope / Planned (Not Implemented in Code):**
  - AI/ML-based predictive volunteer ranking or LLM-based RAG generation ([README.md](file:///d:/community-skill-bank/README.md#L117), [knowledge_service.py](file:///d:/community-skill-bank/backend/app/services/knowledge_service.py#L5-L6)).
  - Cryptographic signing / PKI verification for Digital Skill Passports ([TrustPassportCard.jsx](file:///d:/community-skill-bank/frontend/src/components/trust/TrustPassportCard.jsx#L99-L116)).
  - Native mobile (Flutter) application, voice-based registration, multi-language i18n, and service-worker PWA caching.

### 1.3 Potential IEEE Research Contributions
Grounded strictly in implemented source code (avoiding exaggerated novelty claims):
1. **Explainable Two-Stage Deterministic Matching & Prioritized Recommendation Pipeline:** Coupling hard spatial/proficiency filtering with an auditable 100-point composite score (`Skill Fit: 40`, `Proficiency: 25`, `Experience: 15`, `Proximity: 20`) and requirement-urgency overlay ([matching_service.py](file:///d:/community-skill-bank/backend/app/services/matching_service.py#L40-L267), [recommendation_service.py](file:///d:/community-skill-bank/backend/app/services/recommendation_service.py#L40-L292)).
2. **Citizen-Inclusive Dual-Track Dispatch:** Differentiating formal skill-certified responders (`skilled_volunteer`) from unspecialized community helpers (`citizen_volunteer`) via a deterministic `general emergency assistance` baseline qualification ([matching_service.py](file:///d:/community-skill-bank/backend/app/services/matching_service.py#L149-L193)).
3. **Resilient Offline-First Synchronization with Server-Authoritative Conflict Resolution:** Supporting idempotent `client_action_id` batch replay, terminal-state conflict detection, and audit-logged conflict resolution ([sync_service.py](file:///d:/community-skill-bank/backend/app/services/sync_service.py#L139-L504)).
4. **Isolated Pre-Disaster Capacity & Mobilization Pressure Simulation:** Read-only evaluation of skill supply vs. demand-multiplied hypothetical scenarios with Haversine catchment coverage and linear mobilization ramp projections ([simulation_service.py](file:///d:/community-skill-bank/backend/app/services/simulation_service.py#L221-L526)).

---

## 2. Actual Technology Stack, Dependencies, Architecture, and Communication Protocols

### 2.1 Verified Technology Stack

| Layer | Technology / Package | Exact Version / Source Evidence | Status |
| :--- | :--- | :--- | :--- |
| **Backend Runtime** | Python (venv Python `3.11.9`; global `3.13.1` observed) | [pyvenv.cfg](file:///d:/community-skill-bank/venv/pyvenv.cfg#L3-L4), `pytest` output (`3.13.1`) | Implemented |
| **Web / ASGI Framework** | FastAPI `0.141.1`, Starlette `1.3.1`, Uvicorn `0.52.0` | [backend/requirements.txt](file:///d:/community-skill-bank/backend/requirements.txt#L9-L29) | Implemented |
| **Validation / Serialization** | Pydantic `2.13.4`, `pydantic_core` `2.46.4`, `email-validator` | [backend/requirements.txt](file:///d:/community-skill-bank/backend/requirements.txt#L18-L31) | Implemented |
| **ORM & Migrations** | SQLAlchemy `2.0.51`, Alembic `1.18.5`, Mako `1.3.12` | [backend/requirements.txt](file:///d:/community-skill-bank/backend/requirements.txt#L1-L25) | Implemented |
| **Database Driver & RDBMS** | PostgreSQL (`psycopg2-binary` `2.9.12`) | [backend/requirements.txt](file:///d:/community-skill-bank/backend/requirements.txt#L16), [database.py](file:///d:/community-skill-bank/backend/app/database/database.py#L10-L15) | Implemented |
| **Authentication & Crypto** | `python-jose` `3.5.0`, `bcrypt` `5.0.0` (direct usage; `passlib` `1.7.4` unused legacy) | [backend/requirements.txt](file:///d:/community-skill-bank/backend/requirements.txt#L5-L21), [security.py](file:///d:/community-skill-bank/backend/app/utils/security.py#L28-L93) | Implemented |
| **Frontend Framework** | React `19.2.8`, React DOM `19.2.8`, React Router DOM `7.18.4` | [frontend/package.json](file:///d:/community-skill-bank/frontend/package.json#L15-L17) | Implemented |
| **Build & Linting** | Vite `8.3.0`, `@vitejs/plugin-react` `6.1.1`, Oxlint `1.81.0` | [frontend/package.json](file:///d:/community-skill-bank/frontend/package.json#L22-L24) | Implemented |
| **GIS & Mapping** | Leaflet `1.9.4`, OpenStreetMap tiles, Nominatim reverse geocoding | [frontend/package.json](file:///d:/community-skill-bank/frontend/package.json#L13), [EmergencyMap.jsx](file:///d:/community-skill-bank/frontend/src/components/emergency/EmergencyMap.jsx#L58), [locationService.js](file:///d:/community-skill-bank/frontend/src/services/locationService.js#L104) | Implemented |
| **UI Styling & Icons** | Custom CSS tokens/stylesheets (`frontend/src/styles/*.css`), `lucide-react` `1.48.0` | [frontend/package.json](file:///d:/community-skill-bank/frontend/package.json#L14), [tokens.css](file:///d:/community-skill-bank/frontend/src/styles/tokens.css) | Implemented |
| **HTTP Client** | Native Browser / Node `fetch` wrapper (`ApiClient` — **NOT Axios**) | [api.js](file:///d:/community-skill-bank/frontend/src/services/api.js#L48) | Implemented |
| **Offline Persistence** | Browser `localStorage` & `sessionStorage` caches (no Service Worker / IndexedDB) | [offlineCacheService.js](file:///d:/community-skill-bank/frontend/src/services/offlineCacheService.js#L18-L32) | Partially Implemented |
| **Tailwind CSS / Axios / Flutter** | Listed in `README.md` only — absent from `package.json` and source | [README.md](file:///d:/community-skill-bank/README.md#L141-L143), [frontend/package.json](file:///d:/community-skill-bank/frontend/package.json) | Planned / Doc Error |

### 2.2 High-Level System Architecture

```mermaid
flowchart TD
    subgraph Client ["React 19 SPA Client (Vite :5173)"]
        UI["Pages and Components (Admin / Volunteer / Public)"]
        CTX["Context Providers: Auth, Sync, Notification, Theme"]
        SVC["21 Domain Services + Offline Queue + Cache"]
        API["ApiClient (fetch + Bearer JWT)"]
        WSC["WebSocket Client (realtimeService.js)"]
        LS[("Browser localStorage (13 Cache Keys)")]
        UI --> CTX --> SVC
        SVC --> API
        SVC --> LS
        CTX --> WSC
    end

    subgraph Backend ["FastAPI ASGI Server (Uvicorn :8000)"]
        MW["CORSMiddleware + observability_middleware (X-Request-ID)"]
        RT["17 API Routers (111 Route Decorators / 113 Endpoints incl. Health)"]
        SEC["JWT / RBAC Security (HS256 + bcrypt)"]
        ENG["Domain Engines: Matching, Recommendation, Intelligence, Simulation, Sync, Analytics, Knowledge"]
        WSM["ConnectionManager (In-Memory WS Registry)"]
        OBS["MetricsCollector + AuditService"]
        MW --> RT --> SEC --> ENG
        ENG --> OBS
        ENG --> WSM
    end

    subgraph External ["External / Storage Layer"]
        PG[("PostgreSQL (14 Relational Tables via SQLAlchemy 2.0)")]
        OSM["OpenStreetMap Tile Server + Nominatim Geocoder"]
    end

    API -- "HTTPS/HTTP REST JSON (Bearer JWT)" --> MW
    WSC -- "WS /api/ws?token=JWT (25s ping/pong)" --> WSM
    ENG -- "SQLAlchemy ORM Pool" --> PG
    UI -- "Tile Requests (Leaflet)" --> OSM
    SVC -- "Reverse Geocode HTTP GET" --> OSM
```

### 2.3 Communication Protocols
1. **REST over HTTP/HTTPS (`application/json`):** Primary client-server protocol implemented in [api.js](file:///d:/community-skill-bank/frontend/src/services/api.js#L26-L116). Supports `GET`, `POST`, `PATCH`, `PUT`, and `DELETE`, emitting a custom browser `auth:unauthorized` event on HTTP `401`.
2. **OAuth2 Password Form (`application/x-www-form-urlencoded`):** Supported at `POST /api/auth/login` for OpenAPI/Swagger compatibility ([auth_routes.py](file:///d:/community-skill-bank/backend/app/api/auth_routes.py#L83-L132)), alongside JSON login at `POST /auth/login` ([auth.py](file:///d:/community-skill-bank/backend/app/api/auth.py#L25-L74)).
3. **Full-Duplex WebSocket (`WS /api/ws`):** Authenticated via `token` query parameter or `Sec-WebSocket-Protocol` header ([realtime_routes.py](file:///d:/community-skill-bank/backend/app/api/realtime_routes.py#L30-L100)). Exchanges JSON event envelopes (`connection.established`, `notification.created`) and `{"type": "ping"}` / `{"type": "pong"}` heartbeats every `25,000 ms` ([realtimeService.js](file:///d:/community-skill-bank/frontend/src/services/realtimeService.js#L114-L120)).
4. **CORS Policy:** Explicit development origins (`localhost:5173`, `localhost:3000`, `127.0.0.1:5173`, `127.0.0.1:3000`) plus `https://frontend-theta-ten-93.vercel.app`, with `allow_credentials=True`, `allow_methods=["*"]`, and `allow_headers=["*"]` ([main.py](file:///d:/community-skill-bank/backend/app/main.py#L80-L92)).
5. **External Geospatial HTTP Requests:** Leaflet fetches raster map tiles from `https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png` ([EmergencyMap.jsx](file:///d:/community-skill-bank/frontend/src/components/emergency/EmergencyMap.jsx#L58)), and [locationService.js](file:///d:/community-skill-bank/frontend/src/services/locationService.js#L98-L107) queries `https://nominatim.openstreetmap.org/reverse` with a `2,500 ms` `AbortController` timeout and `sessionStorage` cache.

---

## 3. Implemented Modules, Functionalities, and User Roles

### 3.1 User Roles & Access Matrix
Defined in [user.py](file:///d:/community-skill-bank/backend/app/models/user.py#L6-L10) and [roles.js](file:///d:/community-skill-bank/frontend/src/utils/roles.js#L6-L75):

| Role Identifier | UI Label | Public Self-Registration? | Capabilities & Restrictions | Evidence |
| :--- | :--- | :--- | :--- | :--- |
| `admin` | Emergency Administrator | **Blocked** (`400 Bad Request`) | Full platform access: user role management, emergency status updates, certification/training verification, broadcasts, analytics, simulation, audit logs, metrics. Blocked from volunteer-only `/api/users/me/volunteer-profile` (`403`) and `/api/emergencies/{id}/respond` (`403`). | [auth_routes.py](file:///d:/community-skill-bank/backend/app/api/auth_routes.py#L50-L54), [users.py](file:///d:/community-skill-bank/backend/app/api/users.py#L77-L81), [assignment_routes.py](file:///d:/community-skill-bank/backend/app/api/assignment_routes.py#L88-L92) |
| `skilled_volunteer` | Skilled Volunteer Specialist | Allowed | Report emergencies, manage own skills/profile/certifications/training, respond to assignments, join community events, view `/api/analytics/me` and Skill Passport. | [auth_routes.py](file:///d:/community-skill-bank/backend/app/api/auth_routes.py#L47), [AppRoutes.jsx](file:///d:/community-skill-bank/frontend/src/routes/AppRoutes.jsx#L100-L124) |
| `citizen_volunteer` | Citizen First Responder | Allowed (Default) | Same operational access as `skilled_volunteer`; additionally qualifies for `"General Emergency Assistance"` without registered formal skills. | [schemas.py](file:///d:/community-skill-bank/backend/app/schemas/schemas.py#L22), [matching_service.py](file:///d:/community-skill-bank/backend/app/services/matching_service.py#L149-L154) |
| `volunteer` | Community Volunteer | Allowed (Legacy) | Retained for backward compatibility; grouped with `citizen_volunteer` in broadcast filters and matching roles. | [user.py](file:///d:/community-skill-bank/backend/app/models/user.py#L10), [notification_service.py](file:///d:/community-skill-bank/backend/app/services/notification_service.py#L276-L279) |

*Note:* [AuthContext.jsx](file:///d:/community-skill-bank/frontend/src/context/AuthContext.jsx#L139) checks `role === 'admin' || role === 'superadmin' || role === 'coordinator'`, while [roles.js](file:///d:/community-skill-bank/frontend/src/utils/roles.js#L13) (`ADMIN_ROLES = ['admin']`) and the backend (`current_user.role != "admin"`) only recognize `'admin'`. Thus, `superadmin` and `coordinator` are **not** implemented as functional backend roles.

### 3.2 Module-by-Module Implementation Inventory

| Domain / Module | Backend Files & Endpoint Count | Frontend Entrypoints | Status | Verification Evidence |
| :--- | :--- | :--- | :--- | :--- |
| **1. Core App & Health** | [main.py](file:///d:/community-skill-bank/backend/app/main.py) (3 endpoints: `/`, `/health`, `/ready`) | [App.jsx](file:///d:/community-skill-bank/frontend/src/App.jsx), [main.jsx](file:///d:/community-skill-bank/frontend/src/main.jsx) | **Implemented** | [main.py](file:///d:/community-skill-bank/backend/app/main.py#L161-L190) |
| **2. Authentication & Password Reset** | [auth.py](file:///d:/community-skill-bank/backend/app/api/auth.py) (1), [auth_routes.py](file:///d:/community-skill-bank/backend/app/api/auth_routes.py) (3), [security.py](file:///d:/community-skill-bank/backend/app/utils/security.py) | [LoginPage.jsx](file:///d:/community-skill-bank/frontend/src/pages/auth/LoginPage.jsx), [RegisterPage.jsx](file:///d:/community-skill-bank/frontend/src/pages/auth/RegisterPage.jsx), [authService.js](file:///d:/community-skill-bank/frontend/src/services/authService.js) | **Implemented** (reset endpoint insecure) | [auth_routes.py](file:///d:/community-skill-bank/backend/app/api/auth_routes.py#L27-L174) |
| **3. Users & Operational Profiles** | [users.py](file:///d:/community-skill-bank/backend/app/api/users.py) (6), [admin_routes.py](file:///d:/community-skill-bank/backend/app/api/admin_routes.py) (3) | [ProfilePage.jsx](file:///d:/community-skill-bank/frontend/src/pages/volunteer/ProfilePage.jsx), [userService.js](file:///d:/community-skill-bank/frontend/src/services/userService.js) | **Implemented** | [users.py](file:///d:/community-skill-bank/backend/app/api/users.py#L32-L223) |
| **4. Skill Taxonomy & Inventory** | [skill_routes.py](file:///d:/community-skill-bank/backend/app/api/skill_routes.py) (7) | [SkillsPage.jsx](file:///d:/community-skill-bank/frontend/src/pages/volunteer/SkillsPage.jsx), [AdminSkillsPage.jsx](file:///d:/community-skill-bank/frontend/src/pages/admin/AdminSkillsPage.jsx), [skillService.js](file:///d:/community-skill-bank/frontend/src/services/skillService.js) | **Partially Implemented** (taxonomy mismatch) | [skill_routes.py](file:///d:/community-skill-bank/backend/app/api/skill_routes.py#L31-L42), [skillCategories.js](file:///d:/community-skill-bank/frontend/src/data/skillCategories.js#L8-L20) |
| **5. Emergencies, Requirements & Spatial GIS** | [emergency_routes.py](file:///d:/community-skill-bank/backend/app/api/emergency_routes.py) (10 non-AI endpoints), [location_service.py](file:///d:/community-skill-bank/backend/app/services/location_service.py) | [EmergenciesPage.jsx](file:///d:/community-skill-bank/frontend/src/pages/volunteer/EmergenciesPage.jsx), [ReportEmergencyPage.jsx](file:///d:/community-skill-bank/frontend/src/pages/volunteer/ReportEmergencyPage.jsx), [EmergencyDetailPage.jsx](file:///d:/community-skill-bank/frontend/src/pages/emergency/EmergencyDetailPage.jsx), [EmergencyMap.jsx](file:///d:/community-skill-bank/frontend/src/components/emergency/EmergencyMap.jsx) | **Implemented** | [emergency_routes.py](file:///d:/community-skill-bank/backend/app/api/emergency_routes.py#L40-L438) |
| **6. Volunteer Matching Engine** | [emergency_routes.py](file:///d:/community-skill-bank/backend/app/api/emergency_routes.py#L446), [matching_service.py](file:///d:/community-skill-bank/backend/app/services/matching_service.py) | [MatchingPage.jsx](file:///d:/community-skill-bank/frontend/src/pages/admin/MatchingPage.jsx), [VolunteerMatchingSection.jsx](file:///d:/community-skill-bank/frontend/src/components/emergency/VolunteerMatchingSection.jsx), [matchingService.js](file:///d:/community-skill-bank/frontend/src/services/matchingService.js) | **Implemented** (notice text stale in UI) | [matching_service.py](file:///d:/community-skill-bank/backend/app/services/matching_service.py#L40-L267) |
| **7. Emergency Intelligence & Recommendations** | [emergency_routes.py](file:///d:/community-skill-bank/backend/app/api/emergency_routes.py#L499-L597), [emergency_intelligence_service.py](file:///d:/community-skill-bank/backend/app/services/emergency_intelligence_service.py), [recommendation_service.py](file:///d:/community-skill-bank/backend/app/services/recommendation_service.py) | [EmergencyIntelligencePanel.jsx](file:///d:/community-skill-bank/frontend/src/components/emergency/EmergencyIntelligencePanel.jsx), [VolunteerRecommendationsSection.jsx](file:///d:/community-skill-bank/frontend/src/components/emergency/VolunteerRecommendationsSection.jsx), [intelligenceService.js](file:///d:/community-skill-bank/frontend/src/services/intelligenceService.js) | **Implemented** (frontend mapping quirk on nested severity/urgency objects) | [intelligenceService.js](file:///d:/community-skill-bank/frontend/src/services/intelligenceService.js#L32-L33) |
| **8. Response & Assignment Lifecycle** | [assignment_routes.py](file:///d:/community-skill-bank/backend/app/api/assignment_routes.py) (7) | [AssignmentsPage.jsx](file:///d:/community-skill-bank/frontend/src/pages/volunteer/AssignmentsPage.jsx), [MyResponsesPage.jsx](file:///d:/community-skill-bank/frontend/src/pages/volunteer/MyResponsesPage.jsx), [AdminAssignmentsPage.jsx](file:///d:/community-skill-bank/frontend/src/pages/admin/AdminAssignmentsPage.jsx), [ResponseMonitoringPage.jsx](file:///d:/community-skill-bank/frontend/src/pages/admin/ResponseMonitoringPage.jsx), [assignmentService.js](file:///d:/community-skill-bank/frontend/src/services/assignmentService.js) | **Implemented** | [assignment_routes.py](file:///d:/community-skill-bank/backend/app/api/assignment_routes.py#L74-L877) |
| **9. Certifications, Training & Trust Passport** | [certification_routes.py](file:///d:/community-skill-bank/backend/app/api/certification_routes.py) (12), [feedback_routes.py](file:///d:/community-skill-bank/backend/app/api/feedback_routes.py) (6) | [CertificationsPage.jsx](file:///d:/community-skill-bank/frontend/src/pages/volunteer/CertificationsPage.jsx), [TrainingPage.jsx](file:///d:/community-skill-bank/frontend/src/pages/volunteer/TrainingPage.jsx), [SkillPassportPage.jsx](file:///d:/community-skill-bank/frontend/src/pages/volunteer/SkillPassportPage.jsx), [AdminVerificationPage.jsx](file:///d:/community-skill-bank/frontend/src/pages/admin/AdminVerificationPage.jsx), [trustService.js](file:///d:/community-skill-bank/frontend/src/services/trustService.js) | **Partially Implemented** (QR seal is decorative UI; `VerificationQueuePage` badge `4` hardcoded) | [TrustPassportCard.jsx](file:///d:/community-skill-bank/frontend/src/components/trust/TrustPassportCard.jsx#L99-L116), [AdminSidebar.jsx](file:///d:/community-skill-bank/frontend/src/components/navigation/AdminSidebar.jsx#L194) |
| **10. Community Activities & Engagement** | [community_routes.py](file:///d:/community-skill-bank/backend/app/api/community_routes.py) (12) | [ActivitiesPage.jsx](file:///d:/community-skill-bank/frontend/src/pages/volunteer/ActivitiesPage.jsx), [MyActivitiesPage.jsx](file:///d:/community-skill-bank/frontend/src/pages/volunteer/MyActivitiesPage.jsx), [AdminActivitiesPage.jsx](file:///d:/community-skill-bank/frontend/src/pages/admin/AdminActivitiesPage.jsx), [communityService.js](file:///d:/community-skill-bank/frontend/src/services/communityService.js) | **Implemented** | [community_routes.py](file:///d:/community-skill-bank/backend/app/api/community_routes.py#L129-L815) |
| **11. Notifications & Real-Time WebSockets** | [notification_routes.py](file:///d:/community-skill-bank/backend/app/api/notification_routes.py) (6), [realtime_routes.py](file:///d:/community-skill-bank/backend/app/api/realtime_routes.py) (2 routes, 3 decorators), [notification_service.py](file:///d:/community-skill-bank/backend/app/services/notification_service.py), [realtime_service.py](file:///d:/community-skill-bank/backend/app/services/realtime_service.py) | [NotificationContext.jsx](file:///d:/community-skill-bank/frontend/src/context/NotificationContext.jsx), [NotificationsPage.jsx](file:///d:/community-skill-bank/frontend/src/pages/volunteer/NotificationsPage.jsx), [AdminNotificationsPage.jsx](file:///d:/community-skill-bank/frontend/src/pages/admin/AdminNotificationsPage.jsx), [realtimeService.js](file:///d:/community-skill-bank/frontend/src/services/realtimeService.js) | **Implemented** (single-process WS registry; sidebar badge `1` hardcoded) | [realtime_routes.py](file:///d:/community-skill-bank/backend/app/api/realtime_routes.py#L30-L117), [VolunteerSidebar.jsx](file:///d:/community-skill-bank/frontend/src/components/navigation/VolunteerSidebar.jsx#L223) |
| **12. Knowledge Base & Deterministic Assistant** | [knowledge_routes.py](file:///d:/community-skill-bank/backend/app/api/knowledge_routes.py) (8), [knowledge_service.py](file:///d:/community-skill-bank/backend/app/services/knowledge_service.py) | [KnowledgeBasePage.jsx](file:///d:/community-skill-bank/frontend/src/pages/common/KnowledgeBasePage.jsx), [knowledgeService.js](file:///d:/community-skill-bank/frontend/src/services/knowledgeService.js) | **Implemented** (keyword/ILIKE retrieval, not `tsvector` or LLM RAG) | [knowledge_service.py](file:///d:/community-skill-bank/backend/app/services/knowledge_service.py#L150-L291) |
| **13. Analytics & Volunteer Telemetry** | [analytics_routes.py](file:///d:/community-skill-bank/backend/app/api/analytics_routes.py) (10), [analytics_service.py](file:///d:/community-skill-bank/backend/app/services/analytics_service.py) | [AdminAnalyticsPage.jsx](file:///d:/community-skill-bank/frontend/src/pages/admin/AdminAnalyticsPage.jsx), [VolunteerAnalyticsPage.jsx](file:///d:/community-skill-bank/frontend/src/pages/volunteer/VolunteerAnalyticsPage.jsx), [analyticsService.js](file:///d:/community-skill-bank/frontend/src/services/analyticsService.js) | **Partially Implemented** (`/api/analytics/me` bugs; `AdminDashboard` & `LandingPage` use `MOCK_STATISTICS`) | [analytics_routes.py](file:///d:/community-skill-bank/backend/app/api/analytics_routes.py#L221-L234), [AdminDashboard.jsx](file:///d:/community-skill-bank/frontend/src/pages/admin/AdminDashboard.jsx#L24-L88) |
| **14. Offline Sync & Conflict Resolution** | [sync_routes.py](file:///d:/community-skill-bank/backend/app/api/sync_routes.py) (3), [sync_service.py](file:///d:/community-skill-bank/backend/app/services/sync_service.py) | [OfflineSyncPage.jsx](file:///d:/community-skill-bank/frontend/src/pages/common/OfflineSyncPage.jsx), [offlineSyncService.js](file:///d:/community-skill-bank/frontend/src/services/offlineSyncService.js), [syncAdapter.js](file:///d:/community-skill-bank/frontend/src/services/syncAdapter.js), [offlineCacheService.js](file:///d:/community-skill-bank/frontend/src/services/offlineCacheService.js) | **Partially Implemented** (backend supports 4 action types; UI includes `_simulateConflict` dev triggers) | [sync_service.py](file:///d:/community-skill-bank/backend/app/services/sync_service.py#L166-L491), [syncAdapter.js](file:///d:/community-skill-bank/frontend/src/services/syncAdapter.js#L81-L111) |
| **15. Disaster Simulation Engine** | [simulation_routes.py](file:///d:/community-skill-bank/backend/app/api/simulation_routes.py) (9), [simulation_service.py](file:///d:/community-skill-bank/backend/app/services/simulation_service.py) | [SimulationPage.jsx](file:///d:/community-skill-bank/frontend/src/pages/admin/SimulationPage.jsx), [SimulationMap.jsx](file:///d:/community-skill-bank/frontend/src/components/simulation/SimulationMap.jsx), [simulationService.js](file:///d:/community-skill-bank/frontend/src/services/simulationService.js) | **Implemented** (distinct frontend fallback formula when offline) | [simulation_service.py](file:///d:/community-skill-bank/backend/app/services/simulation_service.py#L221-L526), [simulationService.js](file:///d:/community-skill-bank/frontend/src/services/simulationService.js#L161-L290) |
| **16. Audit Trail & System Metrics** | [audit_routes.py](file:///d:/community-skill-bank/backend/app/api/audit_routes.py) (2), [audit_service.py](file:///d:/community-skill-bank/backend/app/services/audit_service.py), [observability.py](file:///d:/community-skill-bank/backend/app/utils/observability.py) | [AuditLogsPage.jsx](file:///d:/community-skill-bank/frontend/src/pages/admin/AuditLogsPage.jsx), [SystemMetricsPage.jsx](file:///d:/community-skill-bank/frontend/src/pages/admin/SystemMetricsPage.jsx), [auditService.js](file:///d:/community-skill-bank/frontend/src/services/auditService.js), [metricsService.js](file:///d:/community-skill-bank/frontend/src/services/metricsService.js) | **Implemented** (in-process metrics; UI synthesizes p95/p99 from avg latency) | [observability.py](file:///d:/community-skill-bank/backend/app/utils/observability.py#L65-L128), [metricsService.js](file:///d:/community-skill-bank/frontend/src/services/metricsService.js#L45-L47) |

---

## 4. Complete Database Schema, Entity Count, Relationships, and Constraints

### 4.1 Entity Summary
- **Total SQLAlchemy Models / PostgreSQL Tables:** **14** (defined across `12` model files in `backend/app/models/` and imported in [main.py](file:///d:/community-skill-bank/backend/app/main.py#L18-L31)).
- **Total Alembic Migration Scripts:** **12** linear revisions from `d0d2b217ce59` to `e4f5a6b7c8d9` (`backend/migrations/versions/`).
- **Schema Governance Discrepancy:** Base tables `users`, `skills`, and `emergencies` have no initial `CREATE TABLE` Alembic migration (the first migration [d0d2b217ce59](file:///d:/community-skill-bank/backend/migrations/versions/d0d2b217ce59_add_bio_is_active_to_users.py#L29-L38) assumes `users` exists and runs `op.add_column`). Furthermore, [migrations/env.py](file:///d:/community-skill-bank/backend/migrations/env.py#L33-L43) imports only 11 models and omits `KnowledgeDocument`, `SimulationScenario`/`SimulationRequirement`/`SimulationResult`, and `AuditLog`, while [main.py](file:///d:/community-skill-bank/backend/app/main.py#L65) calls `Base.metadata.create_all(bind=engine)` at startup.

### 4.2 Entity-Relationship Diagram

```mermaid
erDiagram
    users ||--o| volunteer_profiles : "1-to-1 operational profile"
    users ||--o{ skills : "owns"
    users ||--o{ emergencies : "reports"
    users ||--o{ volunteer_certifications : "submits / verifies"
    users ||--o{ volunteer_trainings : "logs / verifies"
    users ||--o{ emergency_assignments : "assigned / assigns"
    users ||--o{ assignment_feedbacks : "receives / submits"
    users ||--o{ community_activities : "organizes"
    users ||--o{ community_participations : "joins"
    users ||--o{ notifications : "receives"
    users ||--o{ knowledge_documents : "authors"
    users ||--o{ simulation_scenarios : "creates"
    users ||--o{ audit_logs : "performs"

    skills ||--o{ volunteer_certifications : "linked credential"
    emergencies ||--o{ emergency_requirements : "defines quotas"
    emergencies ||--o{ emergency_assignments : "dispatches"
    emergencies ||--o{ assignment_feedbacks : "evaluated in"
    emergency_requirements ||--o{ emergency_assignments : "fulfills"
    emergency_assignments ||--o| assignment_feedbacks : "1-to-1 evaluation"
    community_activities ||--o{ community_participations : "tracks RSVPs"
    simulation_scenarios ||--o{ simulation_requirements : "models demand"
    simulation_scenarios ||--o| simulation_results : "1-to-1 output"
```

### 4.3 Complete 14-Table Relational Schema

| # | Table Name | Key Columns & Types | Constraints, Foreign Keys (`ON DELETE`), & Indexes | Source File |
| :--- | :--- | :--- | :--- | :--- |
| 1 | `users` | `id` (PK), `full_name` (Str, NN), `email` (Str, NN), `hashed_password` (Str, NN), `phone`, `location`, `latitude` (Float), `longitude` (Float), `role` (`Str(20)`, def `'citizen_volunteer'`, NN), `bio` (Text), `certifications` (Text legacy), `availability` (Str), `is_active` (Bool, def `True`, NN), `created_at` (TZ DateTime) | `PK(id)`, `UNIQUE INDEX(email)`, `INDEX(id)` | [user.py](file:///d:/community-skill-bank/backend/app/models/user.py#L20-L52) |
| 2 | `volunteer_profiles` | `id` (PK), `user_id` (FK, NN), `emergency_contact_name`, `emergency_contact_phone`, `transportation_type`, `max_travel_distance_km` (Float, def `20.0`, NN), `experience_years` (Int, def `0`, NN), `created_at`, `updated_at` | `FK(user_id -> users.id, CASCADE)`, `UNIQUE INDEX(user_id)` | [volunteer_profile.py](file:///d:/community-skill-bank/backend/app/models/volunteer_profile.py#L14-L34) |
| 3 | `skills` | `id` (PK), `title` (Str, NN), `category` (Str, NN), `description` (Text), `experience_years` (Int, def `0`, NN), `proficiency` (`Str(20)`, def `'intermediate'`, NN), `owner_id` (FK), `created_at` | `FK(owner_id -> users.id)` (no explicit `ondelete`) | [models.py](file:///d:/community-skill-bank/backend/app/models/models.py#L9-L35) |
| 4 | `emergencies` | `id` (PK), `title` (Str, NN), `description` (Text), `category` (Str, NN), `severity` (`Str(20)`, def `'medium'`, NN), `location` (Str), `latitude` (Float), `longitude` (Float), `status` (Str, def `'open'`), `reporter_id` (FK), `created_at`, `updated_at` | `FK(reporter_id -> users.id)` (no explicit `ondelete`) | [models.py](file:///d:/community-skill-bank/backend/app/models/models.py#L38-L85) |
| 5 | `emergency_requirements` | `id` (PK), `emergency_id` (FK, NN), `skill_category` (Str, NN), `skill_title` (Str), `min_volunteers_needed` (Int, def `1`, NN), `min_proficiency` (`Str(20)`, def `'intermediate'`, NN), `urgency` (`Str(20)`, def `'medium'`, NN), `created_at`, `updated_at` | `FK(emergency_id -> emergencies.id, CASCADE)`, `INDEX(emergency_id)` | [emergency_requirement.py](file:///d:/community-skill-bank/backend/app/models/emergency_requirement.py#L14-L35) |
| 6 | `emergency_assignments` | `id` (PK), `emergency_id` (FK, NN), `volunteer_id` (FK, NN), `requirement_id` (FK), `status` (`Str(20)`, def `'pending'`, NN), `assigned_by_id` (FK), `match_score_at_assignment` (Float), `volunteer_notes` (Text), `admin_notes` (Text), `responded_at`, `deployed_at`, `completed_at`, `cancelled_at`, `created_at`, `updated_at` | `UNIQUE(emergency_id, volunteer_id)` (`uq_emergency_volunteer`), `FK(emergency_id, CASCADE)`, `FK(volunteer_id, CASCADE)`, `FK(requirement_id, SET NULL)`, `FK(assigned_by_id, SET NULL)`, `INDEX(status)` | [emergency_assignment.py](file:///d:/community-skill-bank/backend/app/models/emergency_assignment.py#L14-L67) |
| 7 | `volunteer_certifications` | `id` (PK), `user_id` (FK, NN), `skill_id` (FK), `title` (Str, NN), `issuing_organization` (Str, NN), `credential_id` (Str), `issue_date` (Date), `expiry_date` (Date), `verification_status` (`Str(20)`, def `'pending'`, NN), `verified_by_id` (FK), `verification_notes` (Text), `verified_at`, `created_at`, `updated_at` | `FK(user_id, CASCADE)`, `FK(skill_id, SET NULL)`, `FK(verified_by_id, SET NULL)`, `INDEX(verification_status)` | [volunteer_certification.py](file:///d:/community-skill-bank/backend/app/models/volunteer_certification.py#L14-L73) |
| 8 | `volunteer_trainings` | `id` (PK), `user_id` (FK, NN), `course_name` (Str, NN), `provider` (Str, NN), `completion_date` (Date), `hours_completed` (Int, def `0`, NN), `credential_url` (Str), `status` (`Str(20)`, def `'completed'`, NN), `verified_by_id` (FK), `verified_at`, `created_at`, `updated_at` | `FK(user_id, CASCADE)`, `FK(verified_by_id, SET NULL)`, `INDEX(status)` | [volunteer_training.py](file:///d:/community-skill-bank/backend/app/models/volunteer_training.py#L14-L65) |
| 9 | `assignment_feedbacks` | `id` (PK), `assignment_id` (FK, NN), `emergency_id` (FK, NN), `volunteer_id` (FK, NN), `submitted_by_id` (FK), `rating` (Int, NN), `hours_served` (Float, NN), `feedback_notes` (Text), `created_at`, `updated_at` | `UNIQUE(assignment_id)` (`uq_assignment_feedback`), `FK(assignment_id, CASCADE)`, `FK(emergency_id, CASCADE)`, `FK(volunteer_id, CASCADE)`, `FK(submitted_by_id, SET NULL)` | [assignment_feedback.py](file:///d:/community-skill-bank/backend/app/models/assignment_feedback.py#L14-L81) |
| 10 | `community_activities` | `id` (PK), `title` (`Str(255)`, NN), `description` (Text, NN), `activity_type` (`Str(50)`, NN), `organizer_id` (FK, NN), `location_name` (`Str(255)`, NN), `latitude` (Float), `longitude` (Float), `start_datetime` (TZ, NN), `end_datetime` (TZ, NN), `capacity` (Int, nullable=unlimited), `status` (`Str(20)`, def `'published'`, NN), `created_at`, `updated_at` | `FK(organizer_id -> users.id, CASCADE)`, `INDEX(activity_type, start_datetime, status)` | [community_activity.py](file:///d:/community-skill-bank/backend/app/models/community_activity.py#L16-L59) |
| 11 | `community_participations` | `id` (PK), `activity_id` (FK, NN), `volunteer_id` (FK, NN), `status` (`Str(20)`, def `'registered'`, NN), `participation_hours` (Float), `feedback_notes` (Text), `registered_at`, `attended_at`, `completed_at`, `created_at`, `updated_at` | `UNIQUE(activity_id, volunteer_id)` (`uq_activity_volunteer_participation`), `FK(activity_id, CASCADE)`, `FK(volunteer_id, CASCADE)` | [community_participation.py](file:///d:/community-skill-bank/backend/app/models/community_participation.py#L15-L59) |
| 12 | `notifications` | `id` (PK), `user_id` (FK, NN), `title` (`Str(255)`, NN), `message` (Text, NN), `type` (`Str(50)`, NN), `severity` (`Str(20)`, def `'info'`, NN), `related_entity_type` (`Str(50)`), `related_entity_id` (Int), `is_read` (Bool, def `False`, NN), `read_at`, `created_at` | `FK(user_id, CASCADE)`, composite `INDEX(user_id, is_read)`, `INDEX(user_id, created_at)` | [notification.py](file:///d:/community-skill-bank/backend/app/models/notification.py#L16-L59) |
| 13 | `knowledge_documents` | `id` (PK), `title` (`Str(255)`, NN), `content` (Text, NN), `description` (Text), `category` (`Str(50)`, NN), `disaster_type` (`Str(50)`, NN), `source` (`Str(255)`, NN), `source_url` (`Str(512)`), `status` (`Str(20)`, def `'draft'`, NN), `created_by_id` (FK), `created_at`, `updated_at` | `FK(created_by_id, SET NULL)`, composite `INDEX(status, disaster_type)`, `INDEX(status, category)` | [knowledge_document.py](file:///d:/community-skill-bank/backend/app/models/knowledge_document.py#L15-L67) |
| 14a | `simulation_scenarios` | `id` (PK), `name` (`Str(255)`, NN), `description` (Text), `disaster_type` (`Str(50)`, NN), `severity` (`Str(20)`, def `'medium'`, NN), `center_latitude` (Float, NN), `center_longitude` (Float, NN), `affected_radius_km` (Float, def `20.0`, NN), `affected_population` (Int, def `1000`, NN), `duration_hours` (Int, def `24`, NN), `demand_multiplier` (Float, def `1.0`, NN), `status` (`Str(20)`, def `'draft'`, NN), `creator_id` (FK), `created_at`, `updated_at` | `FK(creator_id -> users.id, SET NULL)`, `INDEX(status)` | [simulation.py](file:///d:/community-skill-bank/backend/app/models/simulation.py#L14-L53) |
| 14b | `simulation_requirements` | `id` (PK), `scenario_id` (FK, NN), `skill_category` (`Str(100)`, NN), `skill_title` (`Str(255)`), `min_proficiency` (`Str(20)`, def `'intermediate'`, NN), `urgency` (`Str(20)`, def `'medium'`, NN), `required_volunteers` (Int, def `1`, NN), `created_at` | `FK(scenario_id -> simulation_scenarios.id, CASCADE)` | [simulation.py](file:///d:/community-skill-bank/backend/app/models/simulation.py#L56-L75) |
| 14c | `simulation_results` | `id` (PK), `scenario_id` (FK, NN), `total_demand` (Int, NN), `total_available_capacity` (Int, NN), `total_fulfilled` (Int, NN), `total_unfulfilled` (Int, NN), `fulfillment_percentage` (Float, NN), `response_pressure` (`Str(20)`, NN), `geographic_coverage_percentage` (Float, NN), `eligible_volunteer_count` (Int, NN), `skill_results_json` (JSON), `timeline_json` (JSON), `executed_at` | `FK(scenario_id, CASCADE)`, `UNIQUE(scenario_id)` | [simulation.py](file:///d:/community-skill-bank/backend/app/models/simulation.py#L78-L115) |
| 15 | `audit_logs` | `id` (PK), `actor_user_id` (FK), `action` (`Str(100)`, NN), `entity_type` (`Str(50)`, NN), `entity_id` (Int), `outcome` (`Str(20)`, def `'success'`, NN), `request_id` (`Str(100)`), `ip_address` (`Str(50)`), `metadata_json` (JSON), `timestamp` (TZ, NN) | `FK(actor_user_id, SET NULL)`, composite `INDEX(action, timestamp)`, `INDEX(entity_type, entity_id)` | [audit_log.py](file:///d:/community-skill-bank/backend/app/models/audit_log.py#L14-L49) |

*(Count note: `14a/b/c` represent 3 separate tables, making **17 total SQLAlchemy tables** across `14` distinct functional entities/12 model files — `users`, `volunteer_profiles`, `skills`, `emergencies`, `emergency_requirements`, `emergency_assignments`, `volunteer_certifications`, `volunteer_trainings`, `assignment_feedbacks`, `community_activities`, `community_participations`, `notifications`, `knowledge_documents`, `simulation_scenarios`, `simulation_requirements`, `simulation_results`, and `audit_logs` = **17 database tables**! Always cite **17 relational tables** when counting `simulation_*` individually.)*

---

## 5. Actual Volunteer Matching Algorithm

Implemented in `match_volunteers_for_emergency()` ([matching_service.py](file:///d:/community-skill-bank/backend/app/services/matching_service.py#L40-L267)) and exposed via `GET /api/emergencies/{emergency_id}/match-volunteers` ([emergency_routes.py](file:///d:/community-skill-bank/backend/app/api/emergency_routes.py#L446-L492)). Access is restricted to the emergency reporter or `admin`.

### 5.1 Stage 1: Hard Eligibility Conditions
1. **Valid Incident Coordinates:** $\text{lat}_e \in [-90, 90]$ and $\text{lon}_e \in [-180, 180]$; else HTTP `400` ([matching_service.py](file:///d:/community-skill-bank/backend/app/services/matching_service.py#L51-L55)).
2. **Non-Empty Requirements:** If $|R| = 0$, returns `total_matches = 0` without falling back to proximity discovery ([matching_service.py](file:///d:/community-skill-bank/backend/app/services/matching_service.py#L60-L69)).
3. **Volunteer Pool Filter (SQL):** `role` $\in \{\text{skilled\_volunteer}, \text{citizen\_volunteer}, \text{volunteer}\}$, `is_active = True`, `latitude IS NOT NULL`, `longitude IS NOT NULL` ([matching_service.py](file:///d:/community-skill-bank/backend/app/services/matching_service.py#L72-L84)).
4. **Spatial Bounds (Python):** Let $d(e, v)$ be the Haversine distance in km and $d_{\max}(v)$ be `volunteer_profile.max_travel_distance_km` if $> 0$, else default $20.0\text{ km}$ ([matching_service.py](file:///d:/community-skill-bank/backend/app/services/matching_service.py#L106-L115)):
   $$d(e, v) \le R_{\text{search}} \quad \land \quad d(e, v) \le d_{\max}(v)$$
5. **Requirement Qualification (per requirement $r \in R$):**
   Let ordinal proficiency map $P(\cdot) \in \{\text{beginner}:1, \text{intermediate}:2, \text{advanced}:3, \text{expert}:4\}$ with default $2$ ([matching_service.py](file:///d:/community-skill-bank/backend/app/services/matching_service.py#L29-L34)).
   - **Formal Skill Match:** Volunteer owns $s \in S_v$ such that $\text{clean}(s.\text{category}) = \text{clean}(r.\text{skill\_category})$, and if $r.\text{skill\_title}$ is non-empty then $\text{clean}(s.\text{title}) = \text{clean}(r.\text{skill\_title})$, and $P(s.\text{proficiency}) \ge P(r.\text{min\_proficiency})$. Among qualifying skills for $r$, selects $s^*$ maximizing $P(s.\text{proficiency})$ (lines 128–147).
   - **Citizen Generic Exception:** If no skill qualifies and $\text{clean}(r.\text{skill\_category}) = \text{"general emergency assistance"}$, the volunteer qualifies under a baseline rule regardless of role or registered skills (lines 149–154).

### 5.2 Stage 2: Exact Mathematical Scoring Formulas & Weights (Max 100 Points)
For each qualified `(volunteer v, requirement r)` pair ([matching_service.py](file:///d:/community-skill-bank/backend/app/services/matching_service.py#L156-L199)):

Let $\tau_v = P(s^*.\text{proficiency})$, $\tau_r = P(r.\text{min\_proficiency})$, and $y_v = \max(0, s^*.\text{experience\_years})$.

1. **Skill Fit Score ($W_{\text{skill}} = 40$ pts):**
   $$S_{\text{skill}}(v, r) = \begin{cases} 40.0 & \text{if matched via } s^* \text{ (exact title match or } r.\text{skill\_title is empty)} \\ 30.0 & \text{if qualified via General Emergency Assistance fallback} \end{cases}$$
   *(Note: Line 167 sets `skill_fit_score = 30.0` then overrides to `40.0` whenever `req_title_norm` matches or `req_title_norm` is empty; since exact title equality is already enforced in Stage 1 line 139, all skill-matched cases receive `40.0` while generic fallback receives `30.0`.)*

2. **Proficiency Score ($W_{\text{prof}} = 25$ pts):**
   $$S_{\text{prof}}(v, r) = \begin{cases} \min\left(25.0,\; 15.0 + \max\big(0.0,\; 5.0 \cdot (\tau_v - \tau_r)\big)\right) & \text{if matched via } s^* \\ 15.0 & \text{if generic assistance fallback} \end{cases}$$

3. **Experience Score ($W_{\text{exp}} = 15$ pts):**
   $$S_{\text{exp}}(v, r) = \begin{cases} \min\left(15.0,\; \text{round}\big(1.5 \cdot \min(10, y_v),\; 2\big)\right) & \text{if matched via } s^* \\ 0.0 & \text{if generic assistance fallback} \end{cases}$$

4. **Proximity Score ($W_{\text{prox}} = 20$ pts):**
   $$S_{\text{prox}}(v, e) = \min\left(20.0,\; \text{round}\left(20.0 \cdot \max\left(0.0,\; 1.0 - \frac{d(e, v)}{R_{\text{search}}}\right),\; 2\right)\right)$$

5. **Per-Requirement & Candidate Aggregation:**
   $$\text{Score}(v, r) = \min\Big(100.0,\; \text{round}\big(S_{\text{skill}} + S_{\text{prof}} + S_{\text{exp}} + S_{\text{prox}},\; 2\big)\Big)$$
   $$\text{MatchScore}(v, e) = \max_{r \in R_{\text{satisfied}}(v)} \text{Score}(v, r)$$
   *(Comment in line 220 explicitly states: "Highest valid requirement score as primary ranking score (never sum scores)".)*

6. **Filtering & Tie-Breaking Sort:** Retain candidates with $\text{MatchScore}(v, e) \ge \text{min\_score}$, sort descending by `match_score` then ascending by `distance_km`, and truncate to `limit` (default `50`, max `100`).

### 5.3 Matching Algorithm Pseudocode

```text
ALGORITHM MatchVolunteersForEmergency(db, emergency, radius_km, min_score, limit)
  IF NOT ValidateCoordinates(emergency.latitude, emergency.longitude) THEN RAISE 400
  requirements <- emergency.requirements
  IF |requirements| = 0 THEN RETURN empty match list

  candidates <- QueryUsers(role IN {skilled_volunteer, citizen_volunteer, volunteer},
                           is_active = TRUE, latitude != NULL, longitude != NULL)
  results <- []

  FOR EACH cand IN candidates DO
    IF NOT ValidateCoordinates(cand.latitude, cand.longitude) THEN CONTINUE
    d <- Haversine(emergency.lat, emergency.lon, cand.lat, cand.lon)
    max_travel <- cand.volunteer_profile.max_travel_distance_km OR 20.0
    IF d > radius_km OR d > max_travel THEN CONTINUE

    req_evals <- []
    FOR EACH req IN requirements DO
      best_skill <- ArgMax_{s IN cand.skills}(ProfTier(s) WHERE Clean(s.cat)=Clean(req.cat)
                    AND (req.title IS EMPTY OR Clean(s.title)=Clean(req.title))
                    AND ProfTier(s) >= ProfTier(req.min_proficiency))
      IF best_skill != NULL THEN
        score <- Min(100, 40.0 + Min(25.0, 15.0 + 5.0*(ProfTier(best_skill)-ProfTier(req)))
                         + Min(15.0, 1.5 * Min(10, best_skill.experience_years))
                         + 20.0 * Max(0, 1 - d / radius_km))
        Append(req_evals, score)
      ELSE IF Clean(req.cat) = "general emergency assistance" THEN
        score <- Min(100, 30.0 + 15.0 + 0.0 + 20.0 * Max(0, 1 - d / radius_km))
        Append(req_evals, score)
      END IF
    END FOR

    IF |req_evals| > 0 AND Max(req_evals) >= min_score THEN
      Append(results, (cand, Max(req_evals), d))
    END IF
  END FOR

  SORT results BY (-score, +d)
  RETURN results[0 : limit]
```

### 5.4 Computational Complexity & Edge Cases
- **Time Complexity:** Let $|V|$ be active geocoded volunteers in the database, $|R|$ be incident requirements, and $\bar{S}$ be mean skills per volunteer. SQL loads all $|V|$ volunteers into Python memory (no spatial bounding-box SQL predicate), yielding worst-case time complexity:
  $$O\big(|V| \cdot (|R| \cdot \bar{S}) + |M| \log |M|\big)$$
  where $|M| \le |V|$ is the matched candidate count.
- **Space Complexity:** $O(|V| \cdot \bar{S} + |M| \cdot |R|)$ in application memory due to `joinedload(User.skills)` and `joinedload(User.volunteer_profile)`.
- **Observed Edge Cases & Algorithmic Gaps:**
  1. **Category Taxonomy Mismatch Bug:** Backend `skill_routes.py` ([L31-L42](file:///d:/community-skill-bank/backend/app/api/skill_routes.py#L31-L42)) defines 9 canonical categories (e.g., `"Medical & First Aid"`, `"Search & Rescue"`), whereas frontend [skillCategories.js](file:///d:/community-skill-bank/frontend/src/data/skillCategories.js#L8-L20) defines 11 different strings (e.g., `"Medical & Trauma Care"`, `"Search & Rescue (SAR)"`). Because matching enforces strict equality (`skill_cat_norm != req_cat_norm`), cross-source records fail to match.
  2. **Skill-Title Equality vs. Tie-Breaking:** If a volunteer holds multiple qualifying skills for the same requirement with the *same* highest proficiency tier (e.g., two `expert` skills when `req.skill_title` is empty) but different `experience_years`, line 145 uses strict `>` (`if skill_tier > best_skill_tier`), keeping whichever skill appears first in iteration order rather than breaking ties by `experience_years`.
  3. **Availability Ignored:** `User.availability` (`"available"`, `"busy"`, `"unavailable"`) is never checked in Stage 1 filtering or Stage 2 scoring ([matching_service.py](file:///d:/community-skill-bank/backend/app/services/matching_service.py#L72-L154)).
  4. **Verification Ignored in Matching Score:** `VolunteerCertification.verification_status` is excluded from Module 6 scoring and only surfaced later as metadata in Module 14 (`recommendation_service.py`).
  5. **Frontend Offline Fallback Discrepancy:** When offline, `matchingService.js` falls back to static `DEV_NEARBY_VOLUNTEERS` fixtures; in `getEmergencyMatches` line 37, it reads `m.score_breakdown?.experience_score` even though backend schema [ScoreBreakdown](file:///d:/community-skill-bank/backend/app/schemas/schemas.py#L194-L199) names the field `experience` (not `experience_score`).

---

## 6. Recommendation Engine, Haversine GIS, Certification Verification, Availability, and Assignment Lifecycle

### 6.1 Explainable Recommendation Engine (Module 14)
Implemented in `generate_volunteer_recommendations()` ([recommendation_service.py](file:///d:/community-skill-bank/backend/app/services/recommendation_service.py#L40-L292)) via `GET /api/emergencies/{emergency_id}/recommendations`:
1. **Unfilled Requirement Tracking:** For each requirement $r$, counts active assignments (`status IN {'assigned', 'in_progress', 'completed'}`) and calculates $\text{remaining}_r = \max(0, r.\text{min\_volunteers\_needed} - \text{active}_r)$.
2. **Candidate Generation & Deduplication:** Invokes Module 6 `match_volunteers_for_emergency(..., limit=200)` and drops any candidate already holding an active assignment on the emergency ([recommendation_service.py](file:///d:/community-skill-bank/backend/app/services/recommendation_service.py#L108-L129)).
3. **Credential & Service Enrichment (N+1 Query Pattern):** Inside the `for cand in candidates` loop (lines 131–159), executes 3 separate SQL queries per candidate: `User` availability, count of non-expired `verified` `VolunteerCertification` rows, and `SUM(AssignmentFeedback.hours_served)`.
4. **Primary Requirement Selection:** Chooses unfilled matched requirements over fulfilled ones, maximizing `URGENCY_RANK` (`critical:4, high:3, medium:2, low:1`) then `remaining_needed` (lines 173–190).
5. **Deterministic Ranking Tuple (5-Level Lexicographic Sort, lines 253–261):**
   1. `not primary_requirement.is_unfilled` (unfilled slots first)
   2. `-URGENCY_RANK[urgency]` (highest urgency first)
   3. `-matching_score` (Module 6 score descending)
   4. `-verified_certifications_count` (more verified credentials first)
   5. `+distance_km` (nearest first)
   *(Note: `recommendation_score` is assigned directly equal to `matching_score` at line 231; no separate weighted formula exists.)*

### 6.2 Haversine Geolocation & Coordinate Validation
Implemented in [location_service.py](file:///d:/community-skill-bank/backend/app/services/location_service.py#L17-L61):
- **Constants:** Mean Earth radius $R_e = 6371.0\text{ km}$, default travel limit $20.0\text{ km}$.
- **Coordinate Validation (`validate_coordinates`):** Rejects `None`, non-numeric types, `NaN`, $|\text{lat}| > 90$, and $|\text{lon}| > 180$ ([L26-L39](file:///d:/community-skill-bank/backend/app/services/location_service.py#L26-L39)).
- **Numerically Clamped Haversine Formula (`haversine_distance`, [L42-L61](file:///d:/community-skill-bank/backend/app/services/location_service.py#L42-L61)):**
  $$a = \text{clamp}\!\left(\sin^2\!\left(\frac{\Delta\phi}{2}\right) + \cos\phi_1 \cos\phi_2 \sin^2\!\left(\frac{\Delta\lambda}{2}\right),\; 0.0,\; 1.0\right)$$
  $$d = 6371.0 \times 2 \operatorname{atan2}\!\left(\sqrt{a},\; \sqrt{1.0 - a}\right)$$
  Clamping $a \in [0, 1]$ prevents floating-point domain errors in $\sqrt{1 - a}$ for antipodal points.

### 6.3 Certification & Training Verification Workflow
Implemented in [certification_routes.py](file:///d:/community-skill-bank/backend/app/api/certification_routes.py#L35-L636):
- Volunteers submit credentials (`POST /api/certifications`) referencing optional `skill_id` (ownership verified at lines 142–154) and validated dates (`expiry_date >= issue_date`). Initial status is `pending`.
- Volunteers cannot edit `verified` certifications; editing a `rejected` certification automatically resets `verification_status` to `pending` and clears prior audit fields ([L268-L273](file:///d:/community-skill-bank/backend/app/api/certification_routes.py#L268-L273)).
- Admins verify or reject via `PATCH /api/admin/certifications/{cert_id}/verify`, triggering an in-app notification and `CERTIFICATION_VERIFY` audit event ([L491-L553](file:///d:/community-skill-bank/backend/app/api/certification_routes.py#L491-L553)).
- **Dynamic Expiration Check:** `_populate_cert_out` ([L35-L41](file:///d:/community-skill-bank/backend/app/api/certification_routes.py#L35-L41)) dynamically projects `verification_status = "expired"` in API responses if `verification_status == "verified"` and `expiry_date < date.today()` (lazy evaluation without mutating DB).

### 6.4 Availability Handling
- **Implemented:** `User.availability` stores status text (`user.py` L43); `SyncService.process_batch_sync` validates `{"available", "busy", "unavailable"}` during offline sync ([sync_service.py](file:///d:/community-skill-bank/backend/app/services/sync_service.py#L455)); `analytics_service.py` aggregates distribution by value ([L180-L185](file:///d:/community-skill-bank/backend/app/services/analytics_service.py#L180-L185)).
- **Gap:** Frontend [skillCategories.js](file:///d:/community-skill-bank/frontend/src/data/skillCategories.js#L36-L43) stores descriptive strings (`"Available 24/7 (Emergency Deployment)"`, etc.), creating an enum mismatch with backend `SyncService` (`{"available", "busy", "unavailable"}`), and matching/recommendation engines never exclude `"unavailable"` users.

### 6.5 Assignment Lifecycle State Machine
Implemented in [assignment_routes.py](file:///d:/community-skill-bank/backend/app/api/assignment_routes.py#L74-L877):

```mermaid
stateDiagram-v2
    [*] --> pending : "Volunteer self-apply OR Admin invite"
    [*] --> assigned : "Admin direct dispatch"
    pending --> accepted : "Volunteer responds accepted"
    pending --> rejected : "Volunteer responds rejected"
    pending --> assigned : "Admin promotes"
    pending --> cancelled : "Admin cancels"
    accepted --> assigned : "Admin promotes"
    accepted --> rejected : "Volunteer withdraws"
    accepted --> cancelled : "Admin cancels"
    rejected --> pending : "Volunteer re-applies / Admin resets"
    cancelled --> pending : "Admin reopens"
    cancelled --> assigned : "Admin re-dispatches"
    assigned --> in_progress : "Volunteer check-in / Admin"
    assigned --> cancelled : "Admin standdown"
    in_progress --> completed : "Volunteer / Admin marks done"
    in_progress --> cancelled : "Admin standdown"
    completed --> [*] : "Terminal state (unlocks 1-to-1 Feedback)"
```

- **Concurrency Guard:** `UniqueConstraint("emergency_id", "volunteer_id", name="uq_emergency_volunteer")` plus `IntegrityError` handling returning HTTP `409 Conflict` ([assignment_routes.py](file:///d:/community-skill-bank/backend/app/api/assignment_routes.py#L139-L147), [L522-L530](file:///d:/community-skill-bank/backend/app/api/assignment_routes.py#L522-L530)).
- **Security Guard:** Volunteers cannot self-transition to `assigned` (`POST /api/emergencies/{id}/respond` forces fresh applications to `pending`) and cannot submit progress updates unless `assignment.volunteer_id == current_user.id` ([L81-L86](file:///d:/community-skill-bank/backend/app/api/assignment_routes.py#L81-L86), [L284-L289](file:///d:/community-skill-bank/backend/app/api/assignment_routes.py#L284-L289)).

---

## 7. Authentication, Authorization, Security Mechanisms, Audit Logging, and Privacy Limitations

### 7.1 Implemented Security Controls

| Mechanism | Implementation Details | Source Evidence |
| :--- | :--- | :--- |
| **Password Hashing** | Direct `bcrypt.gensalt()` + `bcrypt.hashpw()` and `bcrypt.checkpw()`, replacing Passlib `CryptContext` (incompatible with `bcrypt 5.0` / Python 3.13). Deliberately slices UTF-8 bytes to `72` bytes (`_to_bcrypt_bytes`). | [security.py](file:///d:/community-skill-bank/backend/app/utils/security.py#L49-L79) |
| **JWT Issuance & Verification** | Signed via `python-jose` with `HS256` (`ALGORITHM` env, default `"HS256"`), expiry `ACCESS_TOKEN_EXPIRE_MINUTES` (default `60`), claims `{sub: str(user.id), email, role, exp}`. Checks `user.is_active` on every request (`403` if inactive). | [security.py](file:///d:/community-skill-bank/backend/app/utils/security.py#L41-L161) |
| **RBAC Dependencies** | `get_current_user` (Bearer JWT), `get_current_admin` (`role == "admin"`), `require_role(*allowed_roles)`. | [security.py](file:///d:/community-skill-bank/backend/app/utils/security.py#L126-L193) |
| **Frontend Route Guards** | `ProtectedRoute` handles `RESTORING_SESSION` and unauthenticated `/login` redirect; `RoleRoute` separates `ADMIN_ROLES` and `VOLUNTEER_ROLES`. | [ProtectedRoute.jsx](file:///d:/community-skill-bank/frontend/src/routes/ProtectedRoute.jsx#L12-L29), [RoleRoute.jsx](file:///d:/community-skill-bank/frontend/src/routes/RoleRoute.jsx#L12-L73) |
| **Mass-Assignment / Extra Fields Guard** | Update Pydantic models use `model_config = ConfigDict(extra="forbid")` (e.g., `UserUpdate`, `VolunteerProfileUpdate`, `EmergencyUpdate`, `AdminCertificationVerify`). | [users.py](file:///d:/community-skill-bank/backend/app/schemas/users.py#L44-L87) |
| **IDOR Ownership Enforcement** | Strict `user_id == current_user.id` checks on notifications (`404` on mismatch), assignments, certifications, trainings, skills, and volunteer trust profiles. | [notification_service.py](file:///d:/community-skill-bank/backend/app/services/notification_service.py#L186-L203), [feedback_routes.py](file:///d:/community-skill-bank/backend/app/api/feedback_routes.py#L469-L491) |
| **Audit Logging & Redaction** | Append-only `audit_logs` table via `AuditService.record_event()`. Recursively redacts `SENSITIVE_KEYS` (`password`, `hashed_password`, `token`, `access_token`, `secret`, `api_key`, etc.) to `"[REDACTED]"` via `sanitize_log_data()`. Propagates `X-Request-ID` (`^[a-zA-Z0-9\-_]{1,100}$`). | [audit_service.py](file:///d:/community-skill-bank/backend/app/services/audit_service.py#L24-L89), [observability.py](file:///d:/community-skill-bank/backend/app/utils/observability.py#L22-L60), [main.py](file:///d:/community-skill-bank/backend/app/main.py#L95-L136) |

### 7.2 Confirmed Security & Privacy Limitations (Critical IEEE Reviewer Findings)
1. **Unauthenticated Password Reset Vulnerability (`CRITICAL`):** `POST /api/auth/reset-password` ([auth_routes.py](file:///d:/community-skill-bank/backend/app/api/auth_routes.py#L135-L174)) accepts `{email, new_password}` with **zero authentication, zero OTP/email verification token, and zero current-password check**, enabling anyone who knows a user's email address to overwrite their account password.
2. **Hardcoded Insecure Default `SECRET_KEY`:** If `SECRET_KEY` is omitted from `.env`, [security.py](file:///d:/community-skill-bank/backend/app/utils/security.py#L41) silently falls back to `"fallback-secret-key-change-in-production"` rather than failing startup.
3. **WebSocket Token Exposure in URL Query String:** Browser client connects via `ws://localhost:8000/api/ws?token=<jwt>` ([realtimeService.js](file:///d:/community-skill-bank/frontend/src/services/realtimeService.js#L46)), exposing bearer JWTs in server/proxy URL logs and browser history (though backend also supports `Sec-WebSocket-Protocol` fallback at [realtime_routes.py](file:///d:/community-skill-bank/backend/app/api/realtime_routes.py#L49-L50)).
4. **Client-Side Token Storage (`localStorage`) & Dev Fallback:** Session JWTs are stored in `localStorage` (`csb_auth_session`, [authService.js](file:///d:/community-skill-bank/frontend/src/services/authService.js#L21-L100)), making them readable by any XSS payload. Furthermore, `authService.login` includes a Node-only fallback (`typeof window === 'undefined'`) using plaintext passwords in [devUsers.js](file:///d:/community-skill-bank/frontend/src/data/devUsers.js#L13-L41), and `register()` allows an `@test.org` synthetic token fallback ([authService.js](file:///d:/community-skill-bank/frontend/src/services/authService.js#L180-L194)).
5. **Unauthenticated Read Endpoints & PII Exposure:**
   - `GET /api/skills/` and `GET /api/skills/{skill_id}` require **no authentication** ([skill_routes.py](file:///d:/community-skill-bank/backend/app/api/skill_routes.py#L105-L157)).
   - `GET /api/community/activities` and `GET /api/community/activities/{id}` require **no authentication** ([community_routes.py](file:///d:/community-skill-bank/backend/app/api/community_routes.py#L171-L266)).
   - `POST /api/users/` creates user accounts without authentication, duplicating `/api/auth/register` ([users.py](file:///d:/community-skill-bank/backend/app/api/users.py#L169-L223)).
   - `GET /api/emergencies/{id}/nearby-volunteers`, `/match-volunteers`, and `/recommendations` return volunteer `email` and `phone` PII to any incident reporter (any registered user who created an emergency), not solely `admin`.
   - `EmergencyMap.jsx` ([L107-L108](file:///d:/community-skill-bank/frontend/src/components/emergency/EmergencyMap.jsx#L107-L108)) generates random map coordinates (`Math.random() - 0.5 * 0.04`) around the incident epicenter whenever backend omits volunteer coordinates for privacy, which can mislead operators into believing markers represent true responder positions.
6. **Non-Cryptographic "Skill Passport":** Despite UI labels claiming `"Cryptographic Seal"` / `"TAMPER-EVIDENT"` ([TrustPassportCard.jsx](file:///d:/community-skill-bank/frontend/src/components/trust/TrustPassportCard.jsx#L99-L116)), there is no digital signature, HMAC, verifiable credential payload, or QR verification endpoint.
7. **Incomplete Audit Coverage:** `audit_service.py` logs 10 event types (login success/failure, password reset, role change, emergency status change, assignment status/cancel, cert/training verification, broadcast, simulation run, sync conflict), but does **not** audit user registration, emergency creation/deletion, skill mutations, or feedback submission. Also `ip_address` is never populated by any call site (`ip_address=None` everywhere).

---

## 8. Notification Architecture, WebSocket Reconnection, Offline Synchronization, and Conflict Resolution

### 8.1 Notification & Real-Time Delivery Architecture

```mermaid
sequenceDiagram
    participant Client as "React Client (NotificationContext)"
    participant WS as "FastAPI WS (/api/ws)"
    participant CM as "ConnectionManager (In-Memory)"
    participant API as "REST Router / NotificationService"
    participant DB as "PostgreSQL (notifications)"

    Client->>WS: Connect WS /api/ws?token=JWT
    WS->>DB: get_user_from_jwt_token(token)
    WS-->>Client: {"event": "connection.established", "user_id": id}
    loop Every 25 seconds
        Client->>WS: {"type": "ping"}
        WS-->>Client: {"type": "pong"}
    end
    API->>DB: Insert Notification(s) (commit/flush)
    API->>CM: dispatch_event_sync(user_ids, event, send_to_admins_flag)
    CM-->>Client: {"event": "notification.created", ...}
    alt Network Drop
        WS--xClient: onclose()
        Client->>Client: Wait min(1000 * 2^attempts, 30000) ms
        Client->>WS: Reconnect if api.getToken() exists
    end
```

- **Persistence & Scoping:** [NotificationService](file:///d:/community-skill-bank/backend/app/services/notification_service.py#L31-L298) persists records across `8` notification types and `4` severities, using bulk `db.add_all` for broadcasts and escalating `severity == "critical"` or `type == "admin_alert"` events to `admin_connections` as well.
- **Reconnection & Keepalive:** Client [realtimeService.js](file:///d:/community-skill-bank/frontend/src/services/realtimeService.js#L114-L189) uses a `25s` heartbeat (`ping`/`pong`), prevents duplicate sockets while `CONNECTING`/`OPEN`, resets `reconnectAttempts = 0` on `onopen`, and applies capped exponential backoff on `onclose`:
  $$\text{delay}(\text{attempts}) = \min\!\left(1000 \cdot 2^{\text{attempts}},\; 30000\right)\text{ ms}$$
- **Architectural Limitation:** `ConnectionManager` ([realtime_service.py](file:///d:/community-skill-bank/backend/app/services/realtime_service.py#L22-L160)) stores socket references in process-local Python `Dict[int, Set[WebSocket]]` with no Redis Pub/Sub or broker. Scaling beyond 1 Uvicorn worker breaks multi-worker WebSocket delivery. Furthermore, `create_notification` dispatches WebSocket events *before* committing when `auto_commit=False` (`notification_service.py` L67-L87), creating a minor window where a client could query a newly notified ID prior to transaction commit, or receive a notification if a subsequent commit fails.

### 8.2 Offline Synchronization & Conflict Resolution (Module 18)
- **Backend Sync Endpoints ([sync_routes.py](file:///d:/community-skill-bank/backend/app/api/sync_routes.py#L34-L96), [sync_service.py](file:///d:/community-skill-bank/backend/app/services/sync_service.py#L41-L504)):**
  1. `GET /api/sync/notifications?since=...`: Returns unread count and notifications since timestamp `since`, scoped to `current_user.id`.
  2. `GET /api/sync/changes?since=...`: Delta feed returning up to `limit` (max `100`) updated records across `emergencies` (filtering out `cancelled` for non-admins), `my_assignments`, `community_activities`, and `my_participations`.
  3. `POST /api/sync`: Processes up to `50` queued client actions sequentially with **server-authoritative conflict resolution** and **state-based idempotency** for exactly `4` action types:
     - `assignment_response`: Idempotent if `asg.status == resp_choice`; raises `conflict` (and logs `SYNC_CONFLICT`) if assignment was `cancelled`, in terminal state (`completed`/`rejected`), or parent emergency is `resolved`/`cancelled`.
     - `mark_notification_read`: Idempotent if already `is_read`; otherwise marks read with server UTC timestamp.
     - `community_rsvp`: Idempotent if participation exists; raises `conflict` if activity is `cancelled`/`completed` or `registered >= capacity`.
     - `volunteer_availability`: Idempotent if unchanged; validates `{"available", "busy", "unavailable"}`.
- **Frontend Sync Layer ([offlineSyncService.js](file:///d:/community-skill-bank/frontend/src/services/offlineSyncService.js), [syncAdapter.js](file:///d:/community-skill-bank/frontend/src/services/syncAdapter.js), [offlineCacheService.js](file:///d:/community-skill-bank/frontend/src/services/offlineCacheService.js)):**
  - Tracks `13` `localStorage` cache keys (up to browser ~5MB quota), persists queued mutations in `csb_offline_mutation_queue`, auto-triggers `processQueue()` on `connectivityService` reconnection, retries failed actions up to `maxRetries = 3`, and supports manual `"local"` vs `"remote"` UI conflict resolution.
  - **Limitations:** Frontend supports creating offline mutations for `emergency`, `skill`, `certification`, and `profile` ([emergencyService.js](file:///d:/community-skill-bank/frontend/src/services/emergencyService.js), [certificationService.js](file:///d:/community-skill-bank/frontend/src/services/certificationService.js#L350), [userService.js](file:///d:/community-skill-bank/frontend/src/services/userService.js#L291)), **none of which are supported by backend `POST /api/sync`** (backend returns `Unsupported action type` into `rejected` list, while `syncAdapter.js` silently falls back to `success: true` if `actionType` is `null`!). Also, `POST /api/sync` does not persist a table of processed `client_action_id`s; idempotency relies solely on current entity state checks, and `community_rsvp` in `sync_service.py` lacks the `with_for_update()` row lock used in `community_routes.py`.

---

## 9. Disaster Simulation Methodology, Analytics Capabilities, and Evaluation Metrics

### 9.1 Backend Disaster Simulation Engine (Module 19)
Implemented in [simulation_service.py](file:///d:/community-skill-bank/backend/app/services/simulation_service.py#L221-L526) (`SimulationService.run_simulation`):
- **Isolation Guarantee:** Reads `User`, `Skill`, and `VolunteerProfile` strictly read-only; writes only to `simulation_scenarios` and `simulation_results`. Zero operational emergencies, assignments, or notifications are created.
- **Step 1 — Geographic Pool Filtering:** Among all active eligible volunteers with valid coordinates, filters those with $d(\text{center}, v) \le R_{\text{affected}}$ and $d(\text{center}, v) \le d_{\max}(v)$. Geographic coverage is:
  $$\text{Coverage}\% = \text{round}\!\left(\frac{|V_{\text{eligible}}|}{\max(1, |V_{\text{active\_total}}|)} \times 100,\; 1\right)$$
- **Step 2 — Skill Demand vs. Supply (Note Substring Discrepancy):** For each requirement $r \in R_{\text{sim}}$ with base quota $q_r$ and demand multiplier $\alpha \in (0, 10]$:
  $$D_r = \begin{cases} \max(1, \text{round}(q_r \cdot \alpha)) & q_r > 0 \\ 0 & q_r = 0 \end{cases}$$
  Matches eligible volunteers with `category` equality, proficiency $\ge$ min tier, and **substring title inclusion** (`req_title in sk_tit`, line 322 — unlike `matching_service.py` which uses exact equality!). Computes $\text{Fulfilled}_r = \min(D_r, \text{Available}_r)$ and $\text{Gap}_r = \max(0, D_r - \text{Available}_r)$.
  *(Note: `total_available_capacity` sums `matching_vols_count` across requirements, so a multi-skilled volunteer is counted once per matching requirement.)*
- **Step 3 — Response Pressure Classification:** Based on overall fulfillment percentage $F\% = \min(100, \text{round}(100 \cdot \sum \text{Fulfilled}_r / \sum D_r, 1))$:
  - `low`: $\sum D_r = 0$ or $F\% \ge 85.0\%$
  - `moderate`: $60.0\% \le F\% < 85.0\%$
  - `high`: $35.0\% \le F\% < 60.0\%$
  - `critical`: $F\% < 35.0\%$ or `total_available_capacity == 0`
- **Step 4 — Mobilization Timeline Projection:** Divides `duration_hours` ($T \in [1, 720]$) into $K = \min(T, 12)$ intervals ($\Delta t = \max(1, \lfloor T / K \rfloor)$). At elapsed hour $t_k = \min(T, k \cdot \Delta t)$:
  $$m(t_k) = \min\!\left(1.0,\; 0.25 + 0.75 \cdot \frac{t_k}{\max(1, T)}\right)$$
  $$\text{MobilizedCap}_k = \text{round}\!\left(\text{total\_available\_capacity} \cdot m(t_k)\right)$$
  $$\text{CumulativeHours}_k = \sum_{j=1}^{k} \text{Fulfilled}_j \cdot \Delta t \cdot 0.8$$

### 9.2 Frontend Offline Simulation Fallback Discrepancy
When offline/unauthenticated, [simulationService.js](file:///d:/community-skill-bank/frontend/src/services/simulationService.js#L161-L290) runs a completely different mathematical model (`calculateSimulationMetrics`): it estimates capacity from a string-length hash (`skillHash % 11`), uses a 5-step hard-coded curve (`0.20, 0.50, 0.85, 1.0, 1.0`), and computes a `0–100` numeric pressure score (`deficitRatio * 60 + criticalWeight * 40`) rather than the backend's 4-tier threshold model.

### 9.3 Analytics Capabilities & Metrics (Module 16)
- **Admin Analytics (`GET /api/analytics/*`, 9 endpoints):** SQLAlchemy server-side aggregations (`COUNT`, `SUM(CASE ...)`, `AVG`, `GROUP BY`) across emergencies, users/volunteers, skills/requirement gaps, assignment acceptance/completion rates, community participation, training/certifications, notification read rates, and non-PII locality counts ([analytics_service.py](file:///d:/community-skill-bank/backend/app/services/analytics_service.py)). User `date_from`/`date_to` filters now consistently scope volunteer, skill, certification, training, and transportation sub-queries.
- **Volunteer Personal Analytics (`GET /api/analytics/me`):** Returns user-isolated counts for skills (`verified_skills` derived from active verified certs via `_calculate_trust_summary`), certifications, trainings (counting both `"completed"` and `"verified"`), assignments, community hours (`"attended"` and `"completed"`), and trust summary ([analytics_routes.py](file:///d:/community-skill-bank/backend/app/api/analytics_routes.py)).
- **Dashboard & Map Remediation:** Static `MOCK_STATISTICS` / `MOCK_COMMUNITY_ACTIVITIES` / hardcoded badge counts (`"4"`, `"1"`) and random coordinate jitter (`Math.random()`) were replaced with live API integration and unavailable/empty fallbacks in `AdminDashboard.jsx`, `LandingPage.jsx`, `VolunteerDashboard.jsx`, `AdminSidebar.jsx`, `VolunteerSidebar.jsx`, and `EmergencyMap.jsx`. Service mock fallbacks are strictly gated by `runtimeMode.js` (`shouldAllowMockFallback`) across all live frontend services, including `simulationService.js`.

---

## 10. Verified Test Suite, E2E & WebSocket Results

### 10.1 Automated, Live E2E & Integration Suites (Verified Passing)
- **Backend `pytest` Suite (`12 / 12` PASSED in `36.10s`):** Isolated temporary SQLite database via [backend/tests/conftest.py](file:///d:/community-skill-bank/backend/tests/conftest.py) covering real JWT auth, inactive blocks, SMTP `503` fail-closed + enabled reset tests, sliding-window rate limits (`429`), RBAC & PII redaction, single-use WebSocket tickets, Stage 1/2 matching boundaries & tie-breaking, requirement capacity (`409 Conflict`), persistent `SyncActionLog` idempotency & conflicts, `/api/analytics/me` + date filters, and simulation non-double-counting.
- **Live Playwright Chrome E2E (`4 / 4` Workflows PASSED, `0` page errors, `0` HTTP `5xx`):** Tested live Chrome against Uvicorn (`:8012`) + Vite (`:4173`) + isolated PostgreSQL `community_skill_bank_e2e` ([playwright_e2e_results.json](file:///d:/community-skill-bank/experiments/results/playwright_e2e_results.json)).
- **Live WebSocket Disconnect/Reconnect & Catch-up (`PASSED`):** Live Uvicorn (`:8011`) + PostgreSQL `community_skill_bank_e2e` verified single-use ticket connect (`57.12 ms`), live push delivery (`118.02 ms`), ticket replay rejection, reconnect (`18.94 ms`), and recovery of `2/2` offline missed broadcasts via `/api/sync/notifications?since=...` ([ws_reconnect_results.json](file:///d:/community-skill-bank/experiments/results/ws_reconnect_results.json)).
- **Frontend Test Suite (`16 / 16` PASSED, `npm test`):** Enforced non-zero failure exit via strict throwing `console.assert` wrapper [run_all.mjs](file:///d:/community-skill-bank/frontend/src/tests/run_all.mjs) targeting isolated closed port `59999`.
- **Frontend Lint & Build:** `npx oxlint` (`0` errors, `354` warnings across `203` files) and `npm run build` (`vite v8.3.1`, `2,070` modules built in `10.83s`).
- **Database Initialization & Migrations:** Fresh SQLite & both isolated PostgreSQL DBs initialized/stamped (`20` tables incl. `alembic_version`) via `init_db.py`; live PostgreSQL upgraded cleanly to **`f5a6b7c8d9e0`**.

---

## 11. Documentation & Implementation Remediation Summary

### 11.1 Resolved Technical Gaps
- **Security Hardening:** Implemented [email_service.py](file:///d:/community-skill-bank/backend/app/utils/email_service.py) with explicit `HTTP 503` fail-closed disablement when SMTP is unconfigured; single-use SHA-256 `PasswordResetToken` + rate limits (`app/utils/rate_limit.py`); fail-closed production `SECRET_KEY`; single-use WebSocket tickets (`POST /api/ws/ticket`); unaccepted volunteer contact redaction; `/nearby-volunteers` reporter/admin restriction; removal of misleading cryptographic passport labels; expanded `SENSITIVE_KEYS` & HTTP security headers; complete `runtimeMode.js` fallback gating across all frontend services including `simulationService.js`.
- **Matching, Real-Time & Sync Alignment:** Standardized 9 canonical categories and 3 canonical availability states ([taxonomy.py](file:///d:/community-skill-bank/backend/app/utils/taxonomy.py), `f5a6b7c8d9e0`); added `requires_verification` cert gating; eliminated recommendation N+1 queries; added SQL bounding-box prefilter; fixed cross-thread ASGI WebSocket dispatching via `asyncio.run_coroutine_threadsafe` ([realtime_service.py](file:///d:/community-skill-bank/backend/app/services/realtime_service.py)); added per-requirement quota locks (`.with_for_update()` on PostgreSQL) and `SyncActionLog` persistent idempotency.
- **Remaining Limitations:** No original IEEE manuscript `.docx`/`.tex` file was present in the repository (documented in [PAPER_CORRECTION_CHECKLIST.md](file:///d:/community-skill-bank/PAPER_CORRECTION_CHECKLIST.md)); multi-worker deployments require Redis-backed rate limit & WS ticket stores; live self-service reset emails require runtime `SMTP_HOST` + `ENABLE_PASSWORD_RESET_EMAIL=true` configuration.

---

## 12. Executed Reproducible Experiments (PostgreSQL 17.9 + SQLite, Seed = 42)

Benchmarks ran against isolated **PostgreSQL 17.9** (`community_skill_bank_bench`) via [run_pg_experiments.py](file:///d:/community-skill-bank/experiments/run_pg_experiments.py) and isolated **SQLite** via [run_experiments.py](file:///d:/community-skill-bank/experiments/run_experiments.py), with 6 PNG charts in [experiments/charts/](file:///d:/community-skill-bank/experiments/charts/pg_vs_sqlite_scalability.png) and full details in [EXPERIMENTAL_RESULTS.md](file:///d:/community-skill-bank/EXPERIMENTAL_RESULTS.md).

| Benchmark Dimension | Key Measured PostgreSQL 17.9 Outcome |
|---|---|
| **1. Scalability (`N=100..10,000`, R=11)** | Optimized matching achieves `16.664 ms` (`p50`, `N=100`) to `1920.089 ms` (`p50`, `N=10,000`), **`3.53x`–`6.45x` speedup** over unfiltered scan (`12381.056 ms` at `N=10,000`); batched recommendations achieve `21.830 ms`–`1700.371 ms` (`p50`). |
| **2. Eligibility & SQL Oracle Validation (`N=500`)** | Remediated Two-Stage Engine achieves **`Precision = 1.0000`, `Recall = 1.0000`, `0.00%` eligibility violations** and **`exact_oracle_parity = True`** against an independent raw PostgreSQL SQL query (`100.00%` violation for Naive Proximity, `90.74%` for Keyword-Skill Only). |
| **3. Weight Sensitivity (`N=1,000`)** | Equal-Weight (`25/25/25/25`) retains Kendall $\tau_b = 0.8966$ (`100%` Top-5 overlap); Expertise-Heavy drops to $\tau_b = 0.7094$ (`40%` Top-5); Binary Skill+Dist drops to $\tau_b = 0.4384$. |
| **4. Live TCP Concurrency (`1..16` workers)** | Uvicorn + PostgreSQL TCP load scaled throughput **`5.44x` from `1.70 req/s` (`c=1`) to `9.24 req/s` (`c=16`)** with **`0.0%` `5xx` errors**; 8-thread concurrent quota race yielded **`2/2` `201 Created` and `6/6` `409 Conflict`** (`SELECT ... FOR UPDATE`). |
| **5. Sync Reliability (`100` mixed actions)** | **`65/65` accepted** (`40` new + `25` replays), **`0` duplicate PG writes**, **`15/15` conflicts**, **`20/20` rejections**; WS disconnect recovery verified `2/2` missed alerts cleanly. |
