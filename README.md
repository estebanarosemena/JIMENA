# Appointment Manager (JIMENA)

Software Engineering project: a web application to manage customers, services and
appointments, with conflict detection so that the same resource is never booked twice
at the same time.

* Backend: Python 3.12+, FastAPI, SQLAlchemy 2, Alembic, PostgreSQL 16
* Frontend: React 18 + Vite
* Layered architecture: `api -> services -> repositories -> models` (see below)

## Run everything with Docker

```bash
cp .env.example .env        # then edit the passwords and SECRET_KEY
docker compose up --build
```

* Web application: http://localhost:8080
* API documentation (Swagger UI): http://localhost:8000/docs
* The first administrator is created from the `BOOTSTRAP_ADMIN_*` variables in `.env`.

## Run without Docker (development)

```bash
# 1. Backend
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
export DATABASE_URL=postgresql+psycopg://USER:PASSWORD@localhost:5432/jimena
export SECRET_KEY=$(python -c "import secrets; print(secrets.token_urlsafe(48))")
alembic upgrade head
uvicorn app.main:app --reload

# 2. Frontend (another terminal)
cd frontend
npm install
npm run dev                  # http://localhost:5173
```

## Tests

```bash
cd backend
pytest tests/unit                                    # no database needed
export TEST_DATABASE_URL=postgresql+psycopg://USER:PASSWORD@localhost:5432/jimena_test
pytest                                               # unit + integration + concurrency
```

The integration tests apply the real Alembic migrations to `jimena_test` and empty its
tables before every test, so use a database that holds nothing you care about.

## Project structure

```
backend/app/
  api/            HTTP only: routers, dependency wiring, error-to-status mapping
  services/       business rules (conflict detection, delete policy, authentication)
  repositories/   all SQL; one class per table + protocols used by the services
  models/         SQLAlchemy ORM classes (the tables)
  schemas/        Pydantic classes for request and response bodies
  core/           settings, database session, password hashing and tokens
  errors.py       domain exceptions shared by all layers
backend/migrations/   Alembic migrations (the schema, including the overlap constraint)
backend/tests/        unit, integration, concurrency and architecture tests
frontend/src/
  api/            the only code that calls the backend
  auth/           login state
  pages/          one component per screen
  components/     shared UI pieces
```

## Design decisions recorded in the code

* Times are stored in UTC (`timestamptz`) and appointments are half-open intervals
  `[start, end)`: an appointment ending at 10:00 does not conflict with one starting at 10:00.
* Conflicts are checked per resource, in the service layer, while holding a row lock on the
  resource; a PostgreSQL exclusion constraint guarantees the rule even if that check is bypassed.
* Deleting a customer who has appointments is refused (409). A service or resource that has
  appointments is deactivated instead of deleted.
* Roles: `admin` (everything, including users, services and resources) and `staff`
  (customers and appointments).
