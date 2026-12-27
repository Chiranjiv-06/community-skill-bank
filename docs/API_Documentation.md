# API Documentation — Community Skill Bank

Verified against FastAPI OpenAPI schema (`backend/app/main.py`): **117 HTTP operations across 96 paths + 1 WebSocket endpoint (`WS /api/ws`)**.  
Interactive Swagger/ReDoc documentation is served at `/docs` and `/redoc`.

---

## 1. Authentication, Password Recovery & User Management
- `POST /auth/login` — Email/password login returning HS256 JWT (rate-limited: `20/60s` per IP; rejects `is_active=false` with `403`).
- `POST /api/auth/login` — Alias under `/api/auth` (rate-limited).
- `POST /api/auth/register` — Public volunteer registration (rate-limited; returns user object without auto-token).
- `POST /api/auth/forgot-password` — Generates SHA-256 hashed, 15-minute single-use `PasswordResetToken` (non-enumerating `200`, rate-limited: `5/300s`).
- `POST /api/auth/reset-password` — Validates raw reset token against `token_hash`, expiry, and `used_at`; updates password once (rate-limited: `10/300s`).
- `POST /api/auth/change-password` — Authenticated password change requiring valid `current_password`.
- `GET /api/users/me` — Current authenticated user profile.
- `PATCH /api/users/me` — Self-profile update (normalizes `availability`).
- `GET /api/users/me/volunteer-profile`, `PUT /api/users/me/volunteer-profile` — Travel capacity & emergency contact preferences.
- `POST /api/users/` — Admin-only direct user creation (`ADMIN_USER_CREATE` audit logged).

## 2. Skills & Certifications
- `GET /api/skills/`, `GET /api/skills/{skill_id}` — Authenticated skill lookup (`get_current_user` required).
- `GET /api/skills/mine`, `POST /api/skills/`, `PATCH /api/skills/{id}`, `DELETE /api/skills/{id}` — Owner skill management with canonical taxonomy normalization and audit logging.
- `GET /api/certifications/mine`, `POST /api/certifications`, `GET /api/certifications/{id}`, `PATCH /api/certifications/{id}` — Credential submissions.
- `GET /api/admin/certifications`, `PATCH /api/admin/certifications/{id}/verify` — Admin verification workflow (`verified`/`rejected`).
- `GET /api/trainings/mine`, `POST /api/trainings`, `GET /api/admin/trainings`, `PATCH /api/admin/trainings/{id}/verify` — Volunteer training & hours.

## 3. Emergencies, Geolocation, Matching & Intelligence
- `GET /api/emergencies/`, `POST /api/emergencies/`, `GET /api/emergencies/{id}`, `PATCH /api/emergencies/{id}`, `PATCH /api/emergencies/{id}/status`, `DELETE /api/emergencies/{id}` — Incident lifecycle (`POST`/`PATCH` audit logged; volunteers permitted to report incidents).
- `GET /api/emergencies/{id}/requirements`, `POST /api/emergencies/{id}/requirements`, `PATCH /api/emergencies/{id}/requirements/{req_id}`, `DELETE /api/emergencies/{id}/requirements/{req_id}` — Normalized category/proficiency + optional `requires_verification` gate.
- `GET /api/emergencies/{id}/nearby-volunteers` — Reporter/admin-restricted Haversine proximity query.
- `GET /api/emergencies/{id}/match-volunteers` — Two-stage deterministic 100-point matching engine (non-admin non-accepted contacts redacted).
- `GET /api/emergencies/{id}/recommendations` — Batched, urgency-prioritized volunteer recommendations.
- `GET /api/emergencies/{id}/intelligence` — Deterministic severity, urgency, staffing gap & headcount intelligence.

## 4. Assignments, Feedback & Community Preparedness
- `POST /api/emergencies/{id}/respond` — Volunteer self-application/response (`pending` / `accepted` / `rejected`).
- `POST /api/emergencies/{id}/assignments`, `PATCH /api/emergencies/{id}/assignments/{asg_id}` — Admin dispatch with requirement quota lock (`409 Conflict` if duplicate or at capacity).
- `GET /api/assignments/mine`, `GET /api/emergencies/{id}/assignments` — Assignment visibility.
- `POST /api/emergencies/{id}/assignments/{asg_id}/feedback`, `GET /api/contributions/summary`, `GET /api/volunteers/{id}/trust-profile` — Supervisor ratings & verified hours summary.
- `GET /api/community/activities`, `GET /api/community/activities/{id}`, `POST /api/community/activities/{id}/rsvp`, `DELETE /api/community/activities/{id}/rsvp` — Authenticated community drills and capacity-checked RSVPs.

## 5. Real-Time, Offline Sync, Simulations, Knowledge & Observability
- `POST /api/ws/ticket` — Exchange valid JWT for single-use 30s WebSocket handshake ticket (`WS /api/ws?ticket=...`).
- `GET /api/notifications`, `GET /api/notifications/unread-count`, `PATCH /api/notifications/{id}/read`, `PATCH /api/notifications/read-all`, `POST /api/admin/notifications/broadcast` — User-isolated alert inbox.
- `GET /api/sync/notifications`, `GET /api/sync/changes`, `POST /api/sync` — Paginated (`limit`, `offset`) delta sync + persistent `client_action_id` batch processor (`assignment_response`, `mark_notification_read`, `community_rsvp`, `volunteer_availability`, `skill_create`).
- `GET/POST /api/simulations`, `POST /api/simulations/{id}/run`, `GET /api/simulations/{id}/results`, `GET /api/simulations/{id}/timeline` — Isolated disaster capacity modeling.
- `GET /api/analytics/me` (volunteer-isolated), `GET /api/analytics/dashboard`, `/volunteers`, `/emergencies`, `/skills`, `/response`, `/community`, `/training`, `/notifications`, `/geographic` (Admin-only).
- `GET /api/knowledge`, `POST/GET /api/knowledge/assistant` — Deterministic emergency reference retrieval (no generative AI/LLM).
- `GET /api/admin/users`, `PATCH /api/admin/users/{id}/role`, `PATCH /api/admin/users/{id}/status`, `POST /api/admin/users/{id}/reset-token`, `GET /api/admin/audit-logs`, `GET /api/admin/metrics`, `GET /health`, `GET /ready`.
