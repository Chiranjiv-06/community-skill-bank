# Community Skill Bank

Community Skill Bank is a full-stack disaster and emergency response platform that helps coordinators register volunteers, verify skills and credentials, match people to urgent requirements, and track assignments through completion.

The project includes a React operations interface and a FastAPI backend with role-based access, PostgreSQL support, real-time updates, offline synchronization, audit logs, analytics, and simulation tools.

## Features

- **Volunteer and emergency management** — Maintain volunteer profiles, skills, certifications, training, emergencies, and response requirements.
- **Credential verification** — Review certifications and training records before volunteers are considered for eligible assignments.
- **Deterministic matching** — Match volunteers to requirements using eligibility filters and a weighted ranking based on skill, proficiency, experience, and distance.
- **Assignment lifecycle** — Track assignments from pending response through acceptance, assignment, execution, completion, or cancellation.
- **Role-based dashboards** — Separate administrative incident-command workflows from volunteer self-service workflows.
- **Realtime and offline support** — Use WebSocket notifications, change synchronization, queued actions, and idempotency keys.
- **Analytics and simulations** — Review operational metrics and run isolated disaster-response capacity scenarios.
- **Audit and observability** — Record administrative actions and expose request metrics and health/readiness endpoints.

## Technology Stack

| Area | Technology |
|---|---|
| Frontend | React 19, Vite 8, React Router, Leaflet/OpenStreetMap, Lucide React |
| Backend | Python, FastAPI, Uvicorn, Pydantic, SQLAlchemy, Alembic |
| Authentication | JWT bearer tokens and bcrypt password hashing |
| Database | PostgreSQL for normal use; SQLite for isolated tests and experiments |
| Quality checks | Oxlint, a Node-based frontend test runner, Pytest |

## Project Structure

```text
community-skill-bank/
├── backend/
│   ├── app/
│   │   ├── api/          # FastAPI routers
│   │   ├── database/     # SQLAlchemy and database initialization
│   │   ├── models/       # Database models
│   │   ├── schemas/      # Pydantic request and response models
│   │   ├── services/     # Matching, sync, simulation, and analytics logic
│   │   └── utils/        # Security, rate limiting, and observability
│   ├── migrations/       # Alembic migrations
│   └── tests/            # Backend tests
├── frontend/
│   └── src/
│       ├── components/   # Shared UI and feature components
│       ├── context/      # Authentication, notifications, sync, and theme state
│       ├── pages/        # Public, volunteer, and admin pages
│       ├── routes/       # Route definitions and access guards
│       ├── services/     # API and offline synchronization clients
│       └── tests/        # Frontend ESM test suites
├── experiments/          # Reproducible benchmarks, results, and charts
├── docs/                 # Project documentation
├── start.bat             # Windows development launcher
└── .env.example          # Example environment variables
```

## Prerequisites

- Python 3.11 or newer
- PostgreSQL
- Node.js 20 or newer
- npm

## Quick Start on Windows

### 1. Configure the environment

Copy `.env.example` to `.env` in the repository root, then replace the placeholder values:

```env
SECRET_KEY="replace-with-a-long-random-secret"
ALGORITHM="HS256"
ACCESS_TOKEN_EXPIRE_MINUTES=60
DATABASE_URL="postgresql://<user>:<password>@<host>:<port>/<database>"
```

Generate a secure secret, for example:

```powershell
python -c "import secrets; print(secrets.token_urlsafe(48))"
```

For a Vite frontend hosted separately, set `VITE_API_BASE_URL` in `frontend/.env` if the backend is not running at `http://localhost:8000`.

### 2. Install dependencies

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r backend\requirements.txt

cd frontend
npm install
cd ..
```

### 3. Initialize the database

Run the initialization helper from the repository root:

```powershell
cd backend
..\venv\Scripts\python.exe -m app.database.init_db
cd ..
```

This creates a fresh database or applies Alembic migrations safely to an existing database.

### 4. Start the application

Option A: use the Windows launcher:

```powershell
.\start.bat
```

Option B: start each service manually:

```powershell
# Terminal 1
cd backend
..\venv\Scripts\python.exe -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000

# Terminal 2
cd frontend
npm run dev
```

Open:

- Frontend: http://localhost:5173
- Backend: http://127.0.0.1:8000
- Swagger API docs: http://127.0.0.1:8000/docs
- ReDoc API docs: http://127.0.0.1:8000/redoc

## Configuration

| Variable | Required | Purpose |
|---|---:|---|
| `DATABASE_URL` | Yes | PostgreSQL/SQLAlchemy database connection string |
| `SECRET_KEY` | Yes | JWT signing secret |
| `ALGORITHM` | No | JWT signing algorithm; defaults to application configuration where not overridden |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | No | JWT lifetime in minutes |
| `EXTRA_CORS_ORIGINS` | No | Comma-separated additional frontend origins |
| `ENABLE_HSTS` | No | Set to `true` to enable HSTS headers |
| `VITE_API_BASE_URL` | No | Frontend API base URL; defaults to `http://localhost:8000` |

Do not commit `.env` or production credentials.

## Validation

Run the focused test and build checks before submitting changes.

### Backend

```powershell
cd backend
..\venv\Scripts\python.exe -m pytest -v
```

### Frontend

```powershell
cd frontend
npm run lint
npm test
npm run build
```

### Reproducible experiments

From the repository root:

```powershell
.\venv\Scripts\python.exe experiments\run_experiments.py
.\venv\Scripts\python.exe experiments\generate_charts.py
```

## API and Documentation

- Interactive API documentation: http://127.0.0.1:8000/docs
- Health check: http://127.0.0.1:8000/health
- Readiness check: http://127.0.0.1:8000/ready

Additional project documents are available in [docs/](docs/) and include system documentation, API details, database design, requirements, workflow notes, and UI wireframes.

## Project Reports

- [Project remediation report](PROJECT_REMEDIATION_REPORT.md)
- [Research paper data](RESEARCH_PAPER_DATA.md)
- [Experimental results](EXPERIMENTAL_RESULTS.md)
- [Test report](TEST_REPORT.md)
- [Security audit](SECURITY_AUDIT.md)
- [Paper correction checklist](PAPER_CORRECTION_CHECKLIST.md)

## Contributing

1. Create a feature branch from the current development branch.
2. Keep API, frontend, database, and documentation changes aligned.
3. Add or update focused tests for behavior changes.
4. Run the relevant backend and frontend checks.
5. Open a pull request with a clear summary and verification steps.
