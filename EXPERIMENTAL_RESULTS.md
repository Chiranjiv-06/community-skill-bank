# Experimental Evaluation Results — Community Skill Bank

**SQLite Benchmark Script:** [experiments/run_experiments.py](file:///d:/community-skill-bank/experiments/run_experiments.py)  
**PostgreSQL 17.9 Benchmark Script:** [experiments/run_pg_experiments.py](file:///d:/community-skill-bank/experiments/run_pg_experiments.py)  
**WebSocket Reconnect Verification:** [experiments/test_ws_reconnect_e2e.py](file:///d:/community-skill-bank/experiments/test_ws_reconnect_e2e.py)  
**Playwright Chrome E2E Suite:** [experiments/e2e_playwright.py](file:///d:/community-skill-bank/experiments/e2e_playwright.py)  
**Chart Generator:** [experiments/generate_charts.py](file:///d:/community-skill-bank/experiments/generate_charts.py)  
**Anonymized Synthetic Dataset (Seed 42):** [synthetic_volunteers_500.csv](file:///d:/community-skill-bank/experiments/data/synthetic_volunteers_500.csv), [synthetic_cohort_500.json](file:///d:/community-skill-bank/experiments/data/synthetic_cohort_500.json)  
**Raw Measurements:** [pg_all_experiments.json](file:///d:/community-skill-bank/experiments/results/pg_all_experiments.json), [all_experiments.json](file:///d:/community-skill-bank/experiments/results/all_experiments.json), [ws_reconnect_results.json](file:///d:/community-skill-bank/experiments/results/ws_reconnect_results.json), [playwright_e2e_results.json](file:///d:/community-skill-bank/experiments/results/playwright_e2e_results.json)

---

## 1. Environment, Seed & Methodological Conditions

| Parameter | Measured Value |
|---|---|
| **PostgreSQL Run Timestamp (UTC)** | `2026-12-27T16:50:28.263073+00:00` |
| **PostgreSQL Engine** | `PostgreSQL 17.9 on x86_64-windows, compiled by msvc-19.44.35223, 64-bit` (isolated DB `community_skill_bank_bench`) |
| **SQLite Run Timestamp (UTC)** | `2026-12-27T15:46:36.059857+00:00` (isolated temp SQLite file) |
| **Fixed Random Seed** | `42` |
| **Host Hardware / OS** | `Windows-10-10.0.26300-SP0`, `12` logical CPU cores, `7.34 GB` RAM |
| **Application Stack** | Python `3.11.9`, FastAPI `0.141.1`, SQLAlchemy `2.0.51`, Pydantic `2.13.4`, `bcrypt` `4.0.1` |
| **Synthetic Cohort Distribution** | ~65% `skilled_volunteer`, ~35% `citizen_volunteer`; 90% active; 70% `available`, 15% `busy`, 15% `unavailable`; Gaussian scatter (`sigma=0.18 deg`) around `(18.5204, 73.8567)`; Credentials: 55% valid verified, 15% expired, 15% pending |

### Explicit Limitations
1. PostgreSQL and SQLite runs executed on a local single-machine host; production cloud deployments will experience additional network WAN RTT.
2. SimulationService outputs represent **modeled deterministic capacity allocation** rather than empirical human dispatch or physical travel times.
3. In the PostgreSQL live TCP concurrency benchmark (`experiment_4_pg_tcp_concurrency`), each worker iteration opened a fresh `httpx.Client` TCP connection rather than pooling keep-alive sockets, making single-worker baseline latency higher (`571.12 ms` at `c=1`) while isolating true concurrent connection scalability (`1.70 req/s` at `c=1` scaling to `9.24 req/s` at `c=16`).

---

## 2. Experiment 1: Matching & Recommendation Scalability (`N = 100..10,000`)

Measured over `R = 11` trials per scale after `2` warmup runs (`radius_km = 25.0`, `limit = 50`).

### 2.1 Isolated PostgreSQL 17.9 Measurements
([pg_scalability_latency.csv](file:///d:/community-skill-bank/experiments/results/pg_scalability_latency.csv))

| `N` Volunteers | Active | Matches Returned | Baseline p50 (ms) | Baseline p95 (ms) | Optimized p50 (ms) | Optimized p95 (ms) | Optimized p99 (ms) | Rec Engine p50 (ms) | Speedup (`p50`) |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `100` | `90` | `1` | `58.845` | `69.806` | `16.664` | `50.225` | `71.596` | `21.830` | `3.53x` |
| `500` | `452` | `5` | `320.166` | `366.903` | `60.295` | `108.582` | `131.056` | `72.910` | `5.31x` |
| `1,000` | `904` | `29` | `603.653` | `670.909` | `125.711` | `179.098` | `180.159` | `192.693` | `4.80x` |
| `5,000` | `4,506` | `83` | `4293.433` | `4868.799` | `773.589` | `815.654` | `817.633` | `805.421` | `5.55x` |
| `10,000` | `8,978` | `206` | `12381.056` | `13487.842` | `1920.089` | `2251.882` | `2313.346` | `1700.371` | `6.45x` |

### 2.2 Isolated SQLite Comparison
([scalability_latency.csv](file:///d:/community-skill-bank/experiments/results/scalability_latency.csv))
- Optimized matching `p50` scaled from `12.585 ms` (`N=100`, `4.01x` speedup) to `1591.948 ms` (`N=10,000`, `5.57x` speedup vs `8866.608 ms` baseline scan).

![PG vs SQLite Scalability Chart](file:///d:/community-skill-bank/experiments/charts/pg_vs_sqlite_scalability.png)

---

## 3. Experiment 2: Matching Correctness & Independent SQL Oracle Validation (`N = 500`)

Evaluated on PostgreSQL 17.9 (`requires_verification = True`, `Medical & First Aid`, `Trauma First Aid`, `min_proficiency = intermediate`, `radius_km = 20.0`). An **independent raw SQL query** (computed separately from `matching_service.py` / `taxonomy.py`) returned `oracle_eligible_count = 5`, matching the Remediated Two-Stage Engine set with **`exact_oracle_parity = True`** ([pg_correctness_baselines.csv](file:///d:/community-skill-bank/experiments/results/pg_correctness_baselines.csv)).

| Method | Predicted Count | True Positives | Eligibility Violations (FP) | Missed (FN) | Precision | Recall | F1 Score | Violation Rate |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| **Naive Proximity Baseline (top-20)** | `20` | `0` | `20` | `5` | `0.0000` | `0.0000` | `0.0000` | `100.00%` |
| **Keyword-Skill Only Baseline** | `54` | `5` | `49` | `0` | `0.0926` | `1.0000` | `0.1695` | `90.74%` |
| **Remediated Two-Stage Engine** | `5` | `5` | `0` | `0` | `1.0000` | `1.0000` | `1.0000` | `0.00%` |

- **Simulation Non-Double-Counting Validation (PostgreSQL):** Fulfilled `32` positions from an eligible pool of `146` responders (`simulation_non_double_count_verified = True`).

![Eligibility Violations Chart](file:///d:/community-skill-bank/experiments/charts/eligibility_violations_comparison.png)

---

## 4. Experiment 3: Scoring-Weight Sensitivity (`N = 1,000`, `29` Candidates, PostgreSQL 17.9)

Identical deterministic rankings on both SQLite and PostgreSQL ([pg_weight_sensitivity.csv](file:///d:/community-skill-bank/experiments/results/pg_weight_sensitivity.csv)):

| Weight Profile | Weights (`S/P/E/D`) | Kendall's $\tau_b$ | Spearman's $\rho$ | Top-5 Overlap | Top-10 Overlap |
|---|---|---:|---:|---:|---:|
| **Production** | `40/25/15/20` | `1.0000` | `1.0000` | `100.0%` | `100.0%` |
| **Equal-Weight** | `25/25/25/25` | `0.8966` | `0.9749` | `100.0%` | `100.0%` |
| **Expertise-Heavy** | `35/35/20/10` | `0.7094` | `0.8852` | `40.0%` | `80.0%` |
| **Proximity-Heavy** | `25/20/10/45` | `0.6601` | `0.8236` | `80.0%` | `60.0%` |
| **Binary Skill+Distance** | `50/0/0/50` | `0.4384` | `0.5941` | `80.0%` | `60.0%` |

![Weight Sensitivity Chart](file:///d:/community-skill-bank/experiments/charts/weight_sensitivity.png)

---

## 5. Experiment 4: Live TCP Uvicorn + PostgreSQL Concurrency vs. In-Process SQLite

Live Uvicorn (`127.0.0.1:8013`) connected to PostgreSQL 17.9 (`64` mixed `/match-volunteers` + `/api/sync` TCP HTTP requests per worker level, [pg_api_concurrency.csv](file:///d:/community-skill-bank/experiments/results/pg_api_concurrency.csv)):

| Concurrency Workers | PG Wall Time (s) | PG Throughput (req/s) | PG p50 (ms) | PG p95 (ms) | PG p99 (ms) | PG `5xx` Errors |
|---:|---:|---:|---:|---:|---:|---:|
| `1` | `37.619` | `1.70` | `571.120` | `729.844` | `784.728` | `0 (0.0%)` |
| `4` | `14.282` | `4.48` | `849.528` | `1215.684` | `1311.275` | `0 (0.0%)` |
| `8` | `8.264` | `7.74` | `987.474` | `1113.725` | `1284.449` | `0 (0.0%)` |
| `16` | `6.929` | `9.24` | `1578.584` | `2102.118` | `2153.585` | `0 (0.0%)` |

*(Compare with SQLite in-process `TestClient` throughput dropping from `22.86 req/s` at `c=1` to `10.34 req/s` at `c=16` due to SQLite lock contention, whereas real PostgreSQL scaled throughput **`5.44x`** from `1.70` to `9.24 req/s` with `0.0%` errors.)*

![PG Live TCP Concurrency Chart](file:///d:/community-skill-bank/experiments/charts/pg_api_concurrency_throughput.png)

---

## 6. Experiment 5: Sync Idempotency, Concurrency Quota Locking & Live WebSocket Recovery

1. **PostgreSQL Live TCP 100-Action Batch Sync Workload:** `65/65` accepted (`40` new `skill_create` + `25` replays -> **`40` unique DB skills**, **`0` duplicate DB writes**), `15/15` conflicts, `20/20` rejections.
2. **PostgreSQL `SELECT ... FOR UPDATE` Concurrent Quota Race (`8` threads, `cap = 2`):** **`2/2` `201 Created`**, **`6/6` `409 Conflict`**, **`2` final assignments** (`0` oversubscription).
3. **Live WebSocket Disconnect/Reconnect & Missed-Notification Recovery ([ws_reconnect_results.json](file:///d:/community-skill-bank/experiments/results/ws_reconnect_results.json)):**
   - Initial single-use ticket connection: `57.12 ms`; live push broadcast latency: `118.02 ms`; ticket replay strictly rejected (`true`).
   - After disconnect and `2` offline admin broadcasts (`emergency_alert`), fresh ticket reconnect completed in `18.94 ms` and `GET /api/sync/notifications?since=...` recovered `2/2` missed alerts (`unread_count_after_reconnect = 3`).
