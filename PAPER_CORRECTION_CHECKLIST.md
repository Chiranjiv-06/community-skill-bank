# IEEE Paper Correction Checklist

> [!IMPORTANT]
> **Manuscript Availability Notice:** No original IEEE manuscript file (`.docx`, `.tex`, or IEEE draft `.pdf` — only `docs/Untitled Document (3).pdf`, a UI review checklist) exists in `d:/community-skill-bank`. Apply each verified item below to your external IEEE manuscript without modifying facts or inventing unmeasured metrics.

---

## Section-by-Section Alignment Checklist

### 1. Abstract & Introduction
- [ ] Frame **Community Skill Bank** as a deterministic, rule-based FastAPI + PostgreSQL + React emergency orchestration platform (do **not** claim ML/AI ranking, deep learning, or generative LLM RAG).
- [ ] Report exact implementation footprint: `19` relational PostgreSQL/SQLAlchemy tables, `117` HTTP operations + `1` WebSocket (`/api/ws`), and `9` canonical skill domains.

### 2. Technology Stack & Architecture
- [ ] State frontend HTTP layer as **native `fetch` (`ApiClient`)** + **custom CSS tokens + Leaflet `1.9.4`** (remove **Axios**, **Tailwind CSS**, and **Flutter**).
- [ ] Report password security as direct **`bcrypt` (`4.0.1`)** (remove **Argon2** and **Passlib**), HS256 JWTs (`python-jose`), per-IP sliding-window rate limits, explicit fail-closed password reset (`503` when SMTP unconfigured), and single-use `POST /api/ws/ticket` WS handshakes.
- [ ] Clarify offline persistence uses browser **`localStorage`/`sessionStorage`** + PostgreSQL `SyncActionLog` persistent batch deduplication (`POST /api/sync`), not Service Workers or IndexedDB.

### 3. Security & Privacy
- [ ] Document coordinate/contact privacy (`/nearby-volunteers` restricted to reporter/admin; unaccepted volunteer `email`/`phone` redacted for non-admins; no synthetic map jitter).
- [ ] Remove any **cryptographic Digital Skill Passport seal / blockchain / PKI** claims.

### 4. Matching, Recommendations & Simulation Formulations
- [ ] State exact Stage 1 eligibility rules (`is_active=True`, `availability='available'` excluding `busy`/`unavailable`, SQL `bounding_box_bounds` prefilter + Haversine $\le \min(R_{\text{incident}}, R_{\text{volunteer}})$, canonical category/proficiency fit, and active non-expired verified certification check when `requires_verification=True`).
- [ ] State exact Stage 2 composite score (`40 / 25 / 15 / 20`, $\max$ aggregation across satisfied requirements):
  $$S = \min\Big(100,\; S_{\text{skill}} + S_{\text{prof}} + S_{\text{exp}} + S_{\text{prox}}\Big)$$
- [ ] Document PostgreSQL `SELECT ... FOR UPDATE` quota locking and non-double-counting urgency-sorted allocation in `SimulationService`.

### 5. Verified Experimental Results (`Seed = 42`, PostgreSQL 17.9 + SQLite + Chrome E2E)
- [ ] Replace any unverified `20/20` module test claims or synthetic figures with exact observed outcomes ([EXPERIMENTAL_RESULTS.md](file:///d:/community-skill-bank/EXPERIMENTAL_RESULTS.md), [TEST_REPORT.md](file:///d:/community-skill-bank/TEST_REPORT.md)):
  - **Scalability (`N=100..10,000`, PG 17.9):** Optimized `p50` latency `16.664 ms` (`N=100`) to `1920.089 ms` (`N=10,000`), **`3.53x`–`6.45x` speedup** vs full-table scan (`12381.056 ms` at `N=10,000`); SQLite achieved `12.585 ms`–`1591.948 ms`.
  - **Correctness (`N=500`, Independent SQL Oracle):** Remediated engine achieved `Precision = 1.0000`, `Recall = 1.0000`, `Violation Rate = 0.00%` (`exact_oracle_parity = True`) vs Naive Proximity (`100.00%` violation) and Keyword-Skill Only (`90.74%` violation).
  - **Live TCP Concurrency & Sync (PG 17.9):** Scaled throughput `1.70 -> 9.24 req/s` (`c=1 -> 16`, `0%` `5xx`), `2/2` `201 Created` + `6/6` `409 Conflict` under 8-thread quota race, `0` duplicate DB writes across 25 sync replays.
  - **Live WebSocket Reconnect & Playwright Chrome E2E:** `118.02 ms` live push after AnyIO cross-thread fix, `2/2` missed offline alerts recovered on reconnect (`18.94 ms`), `4/4` Chrome E2E workflows passed (`0` page errors).
- [ ] Explicitly note local single-host database conditions, non-keep-alive TCP worker setup in Experiment 4, and simulation capacity modeling vs real-world arrival times.
