# Security Audit Report — Community Skill Bank

**Audit Date:** `2026-12-27`  
**Scope:** FastAPI backend, auth/JWT/reset/SMTP/WebSocket layer, RBAC & PII controls, frontend fallback gating (`simulationService.js` now completed), observability & log redaction.

---

## 1. Remediated Findings Matrix

| ID | Category | Before Remediation | After Remediation | Status |
|---|---|---|---|---|
| **SEC-01** | Password Reset & Email Delivery | Insecure unverified direct reset without token; unconfigured SMTP silently discarded generated tokens | Implemented [email_service.py](file:///d:/community-skill-bank/backend/app/utils/email_service.py) (`ENABLE_PASSWORD_RESET_EMAIL=true` + `SMTP_HOST` TLS/STARTTLS relay). When SMTP is not configured, `POST /api/auth/forgot-password` **fails closed cleanly with HTTP `503`** (`AUTH_PASSWORD_RESET_DISABLED` audit); `POST /api/auth/reset-password` enforces SHA-256 single-use expiring `PasswordResetToken` | **Resolved** |
| **SEC-02** | Password Change | Missing verified password rotation endpoint | `POST /api/auth/change-password` verifies `current_password` before rotating `bcrypt` hash | **Resolved** |
| **SEC-03** | Default JWT Secret & Dev Backdoors | Weak fallback `SECRET_KEY`; `@test.org` synthetic token stub in `register()` | `security.py` raises `RuntimeError` if `ENVIRONMENT=production` lacks strong `SECRET_KEY`; ephemeral CSPRNG key in non-prod; `@test.org` backdoor removed; `DEV_USERS` strictly gated to `NODE_ENV=test` without browser `window` | **Resolved** |
| **SEC-04** | Brute-Force Rate Limiting | Unthrottled login/register/reset endpoints | Per-IP `SlidingWindowRateLimiter` ([rate_limit.py](file:///d:/community-skill-bank/backend/app/utils/rate_limit.py)) returning HTTP `429` + `Retry-After` | **Resolved** |
| **SEC-05** | WebSocket Credential Leakage & Replay | JWT passed in URL `?token=` query params | Single-use 30s handshake ticket (`POST /api/ws/ticket`, replay verified rejected via live `websockets` + `pytest`); legacy bearer fallback retained for compatibility | **Resolved** |
| **SEC-06** | Inactive User Login | `/auth/login` did not cleanly block inactive accounts | Returns `403 Forbidden` + logs `AUTH_LOGIN_FAILURE` | **Resolved** |
| **SEC-07** | Open Endpoints & Admin Guards | Open skill/community reads; unrestricted user create; missing account status control | Auth required on `/api/skills/` and `/api/community/activities`; `POST /api/users/` restricted to admin; added `PATCH /api/admin/users/{id}/status` & `POST /api/admin/users/{id}/reset-token` | **Resolved** |
| **SEC-08** | PII & Coordinate Exposure | Reporter/public leakage of volunteer contacts; synthetic map GPS jitter | `/nearby-volunteers` restricted to reporter/admin; `/match-volunteers` redacts volunteer `email`/`phone` for non-admins until acceptance; removed `Math.random()` coordinates from `EmergencyMap.jsx` | **Resolved** |
| **SEC-09** | Misleading Passport Claims | `"Cryptographic Seal"` / `"TAMPER-EVIDENT"` claims without PKI | Replaced with truthful `"Server-Verified Account Status"` presentation ([TrustPassportCard.jsx](file:///d:/community-skill-bank/frontend/src/components/trust/TrustPassportCard.jsx), Playwright E2E verified) | **Resolved** |
| **SEC-10** | Observability & Headers | Partial secret redaction; missing HTTP security headers | Expanded `SENSITIVE_KEYS`, wired `client_ip` into `AuditService`, added `X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy`, conditional HSTS | **Resolved** |
| **SEC-11** | Production Silent Mock Fallbacks | Live/prod frontend services silently returned mock `DEV_*` data on error | Applied [runtimeMode.js](file:///d:/community-skill-bank/frontend/src/utils/runtimeMode.js) (`shouldAllowMockFallback`) across **all live frontend services including [simulationService.js](file:///d:/community-skill-bank/frontend/src/services/simulationService.js)** | **Resolved** |

---

## 2. Remaining Deployment Prerequisites

1. **Multi-Worker Store Backing:** `SlidingWindowRateLimiter` and `WebSocketTicketStore` operate in-process; deployments scaling beyond 1 Uvicorn worker must replace them with Redis.
2. **SMTP Credentials for Live Reset Emails:** Configure `ENABLE_PASSWORD_RESET_EMAIL=true`, `SMTP_HOST`, `SMTP_PORT`, `SMTP_USER`, `SMTP_PASSWORD` at deploy time; otherwise self-service reset stays safely disabled (`503`) and admins issue single-use tokens via `POST /api/admin/users/{id}/reset-token`.
3. **TLS Termination:** Terminate HTTPS in a production reverse proxy and set `ENABLE_HSTS=true`.
