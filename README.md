# Employee Management API

A small, production-style Flask REST API for learning container builds, PostgreSQL, health probes, and CI/CD. The API uses an application factory, SQLAlchemy models, JSON validation, structured errors, and Gunicorn. Docker Compose runs the API and PostgreSQL with persistent database storage.

## Architecture

`app/__init__.py` creates the Flask app and selects configuration from `APP_ENV`. `app/routes.py` implements the HTTP contract, `app/models.py` defines the employee table, and `app/extensions.py` owns the SQLAlchemy extension. `wsgi.py` exposes the app to Gunicorn. PostgreSQL is the normal runtime database; tests use an isolated temporary SQLite file.

The API creates its tables at startup through Flask-SQLAlchemy's `create_all` to keep the training setup self-contained. Production deployments should move schema changes to a migration workflow before scaling replicas.

## Prerequisites

- Python 3.12 and pip for local execution
- Docker Engine/Desktop with the Compose plugin for containers
- PostgreSQL 14+ for local execution without Compose

## Local installation

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

Set a PostgreSQL URL before starting. For example, after creating a local database and user:

```powershell
$env:APP_ENV = "development"
$env:DATABASE_URL = "postgresql+psycopg://USER:PASSWORD@localhost:5432/employees"
$env:PORT = "8000"
$env:LOG_LEVEL = "INFO"
flask --app wsgi:app run --host 0.0.0.0 --port $env:PORT
```

Development and production require `DATABASE_URL`. Set `APP_ENV=testing` to use the separate `sqlite:///testing.db` configuration.

## Environment variables

| Variable | Purpose | Default |
| --- | --- | --- |
| `APP_ENV` | `development`, `testing`, or `production` configuration | `development` |
| `DATABASE_URL` | SQLAlchemy connection string (use `postgresql+psycopg://...`) | local PostgreSQL URL in development; required in production |
| `PORT` | HTTP listener port | `8000` in container |
| `LOG_LEVEL` | Python logging level | `INFO` |
| `POSTGRES_DB` | Compose database name | `employees` |
| `POSTGRES_USER` | Compose database user | `employee` |
| `POSTGRES_PASSWORD` | Compose database password | required; set it in `.env` |

Create a local Compose environment file from the template, then replace the password:

```powershell
Copy-Item .env.example .env
```

`.env` is ignored by Git. Never commit real credentials; use a secret store in deployed environments.

## Docker

Build the image:

```sh
docker build -t employee-management-api:local .
```

Run it against a reachable PostgreSQL instance (provide the URL through your shell environment):

```sh
docker run --rm -p 8000:8000 -e APP_ENV=production -e DATABASE_URL="$DATABASE_URL" -e PORT=8000 employee-management-api:local
```

The image uses a multi-stage build, a non-root `app` user, Gunicorn, and a `/health` Docker health check.

## Docker Compose

On PowerShell:

```powershell
Copy-Item .env.example .env
# Edit .env and set a unique POSTGRES_PASSWORD
docker compose up --build
```

On macOS/Linux, use `cp .env.example .env`, edit the password, then run `docker compose up --build`. PostgreSQL data persists in the `postgres_data` named volume. Stop with `docker compose down`; use `docker compose down -v` only when you intend to delete the database volume.

## API

All errors have the shape `{"error":{"code":"...","message":"...","details":{...}}}`. Employee creation and updates require all seven business fields. Dates use `YYYY-MM-DD`; salary must be positive. Email comparison is case-insensitive. Pagination defaults to page 1 and 20 rows, with a maximum of 100 rows per page.

Interactive Swagger UI is available at [http://localhost:8000/docs](http://localhost:8000/docs); the OpenAPI 3 JSON document is served at [http://localhost:8000/openapi.json](http://localhost:8000/openapi.json). Swagger UI includes request examples for both employee creation and replacement, response schemas, and documented validation and database error codes.

### Routes

| Method | Path | Result |
| --- | --- | --- |
| GET | `/` | Service information |
| GET | `/health` | Liveness probe; does not require database |
| GET | `/ready` | Readiness probe, including `SELECT 1` |
| GET | `/docs` | Interactive Swagger UI |
| GET | `/openapi.json` | OpenAPI 3 specification |
| GET | `/employees?page=1&per_page=20` | Paginated employee list |
| GET | `/employees/{id}` | One employee |
| POST | `/employees` | Create employee (201) |
| PUT | `/employees/{id}` | Replace employee fields |
| DELETE | `/employees/{id}` | Delete employee (204) |

### curl examples

```sh
curl -i http://localhost:8000/health
curl -i http://localhost:8000/ready
curl -i 'http://localhost:8000/employees?page=1&per_page=20'
curl -i -X POST http://localhost:8000/employees \
  -H 'Content-Type: application/json' \
  -d '{"first_name":"Ada","last_name":"Lovelace","email":"ada@example.com","department":"Engineering","designation":"Developer","salary":90000,"joining_date":"2024-01-15"}'
curl -i http://localhost:8000/employees/1
curl -i -X PUT http://localhost:8000/employees/1 \
  -H 'Content-Type: application/json' \
  -d '{"first_name":"Ada","last_name":"Lovelace","email":"ada@example.com","department":"Engineering","designation":"Senior Developer","salary":105000,"joining_date":"2024-01-15"}'
curl -i -X DELETE http://localhost:8000/employees/1
```

Successful creation returns `201` and a `data` object, for example:

```json
{"data":{"id":1,"first_name":"Ada","last_name":"Lovelace","email":"ada@example.com","department":"Engineering","designation":"Developer","salary":"90000.00","joining_date":"2024-01-15","created_at":"2026-11-17T00:00:00+00:00","updated_at":"2026-11-17T00:00:00+00:00"}}
```

Timestamps in a real response reflect the time the row was created or updated.

## Tests

```sh
python -m pip install -r requirements.txt
pytest
```

Tests build an isolated database under pytest's temporary directory. They cover probes, CRUD, pagination, validation, duplicate email, not-found responses, and safe handling of a database failure.

## Troubleshooting

- **Compose rejects missing variables:** create `.env` from `.env.example` and set `POSTGRES_PASSWORD`.
- **API reports not ready:** check `docker compose ps` and `docker compose logs db api`; Compose waits for PostgreSQL's health check before starting the API.
- **Port already in use:** set `PORT` in `.env` to another host port, such as `8080`; the container still listens on 8000.
- **Connection refused locally:** ensure PostgreSQL is running, the database exists, and `DATABASE_URL` uses the `postgresql+psycopg` driver prefix.
- **Data disappeared:** the named volume persists across `docker compose down`; `docker compose down -v` removes it.

## Limitations

This training implementation uses `db.create_all()` at application startup. Add Alembic/Flask-Migrate before deploying schema changes or multiple replicas. Authentication, authorization, rate limiting, and employee search/filtering are outside this project's scope. Use a managed secret store and TLS for production database connections.
