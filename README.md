# JIMENA – Appointment Manager

Web application to manage customers, services, resources (professionals or rooms) and
appointments without double bookings. Software Engineering project.

Team: Esteban Arosemena, Alejandro Hernández, Ignacio De Rojas, Michael Rea, Israel Lara, Juan Díaz.

| Part     | Technology                                              |
|----------|---------------------------------------------------------|
| Backend  | Python 3.13, FastAPI, SQLAlchemy 2, Alembic, Pydantic 2 |
| Database | PostgreSQL 16                                           |
| Frontend | React 19, Vite                                          |
| Tests    | pytest, httpx, Playwright                               |
| Analysis | pylint, flake8, radon, PMD CPD                          |

## Run everything with Docker

```bash
cp .env.example .env          # then edit the values
docker compose up --build
```

* Application: http://localhost:8080 (log in with FIRST_ADMIN_USERNAME / FIRST_ADMIN_PASSWORD)
* API documentation: http://localhost:8000/docs

## Run the backend for development

```bash
cd backend
python -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
export DATABASE_URL=postgresql+psycopg://jimena:change-me@localhost:5432/jimena
export SECRET_KEY=some-long-random-string
alembic upgrade head
python -m app.bootstrap        # creates the first administrator (FIRST_ADMIN_* variables)
uvicorn app.main:app --reload
```

Frontend: `cd frontend && npm ci && npm run dev` (http://localhost:5173, `/api` is proxied to :8000).

## Tests

The integration and system tests need an **empty** PostgreSQL database:

```bash
createdb jimena_test
export TEST_DATABASE_URL=postgresql+psycopg://postgres:postgres@localhost:5432/jimena_test
cd backend
pytest tests/unit            # 20 tests, no database, ~2 s
pytest tests/integration     # 26 tests, real PostgreSQL
pytest tests/system          # 5 end-to-end user flows against a running server
pytest --cov=app             # everything + coverage report
```

UI flow in a real browser (needs backend on :8000 and `npx vite preview` on :4173):

```bash
pip install pytest-playwright && playwright install chromium
pytest frontend/e2e/test_ui_flow.py
```

## Static analysis

```bash
cd backend
pylint app                   # rules in .pylintrc
flake8 app                   # rules in setup.cfg (max-complexity = 10)
radon cc app -s -n B         # cyclomatic complexity, only rank B or worse
pmd cpd --language python --minimum-tokens 30 --dir app   # copy-paste detector (PMD 7)
```

Reports before and after the fixes are in `docs/static-analysis/`.

## Where things are

```
backend/app/api/            routers, dependency wiring (deps.py), error -> HTTP status mapping
backend/app/services/       business rules (AppointmentService, CustomerService, ...)
backend/app/repositories/   database access, one repository per table, protocols
backend/app/models/         SQLAlchemy tables
backend/app/schemas/        request and response bodies
backend/app/core/           settings, database session, password hashing, tokens
backend/migrations/         Alembic migration with the full schema
backend/tests/              unit/, integration/, system/
frontend/src/               api/client.js, auth/, pages/, components/
docs/                       test reports, screenshots, static-analysis reports
```
