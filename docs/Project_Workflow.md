# Development & Remediation Workflow

## 1. Engineering Lifecycle

```text
Requirements & Architecture Audit
        ↓
Safe Remediation Branching (remediation/full-audit from develop)
        ↓
Security & RBAC Hardening
        ↓
Taxonomy Standardization & Matching / Simulation Alignment
        ↓
Additive Database Migrations (Alembic f5a6b7c8d9e0)
        ↓
Isolated Backend Tests (pytest) + Frontend Suite (npm test, oxlint, vite build)
        ↓
Reproducible Synthetic Benchmarks & Charts (experiments/)
        ↓
Documentation & Research Alignment
```

## 2. Database Workflow

- Never reset or drop live data destructively without explicit approval.
- For greenfield setups: `python -m app.database.init_db` creates all 19 SQLAlchemy tables and stamps Alembic `head`.
- For existing databases: `alembic upgrade head` applies additive schema updates and safe data normalization up to revision `f5a6b7c8d9e0`.

## 3. Verification Commands

- **Backend tests (isolated SQLite):** `cd backend && ../venv/Scripts/python.exe -m pytest -v`
- **Frontend unit/QA tests (strict assertions):** `cd frontend && npm test`
- **Frontend lint & build:** `cd frontend && npm run lint && npm run build`
- **Reproducible benchmarks & plots:** `venv/Scripts/python.exe experiments/run_experiments.py && python experiments/generate_charts.py`
