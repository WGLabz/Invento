# AGENTS.md

Instructions and ground-truth context for AI coding sessions working in **Invento**.

## Architecture

- **Monorepo layout**
  - `api/` — Python backend (FastAPI, SQLAlchemy 2.0, Alembic, Pydantic v2, `psycopg[binary]`, FastMCP), managed with `uv` (`api/pyproject.toml`).
  - `UI/` — Vue 3 + Vuetify 3 + Pinia + Vite frontend.
  - `docker/` — `Dockerfile.api`, `Dockerfile.ui`, `nginx.conf`, `docker-compose.yml`.
  - `tests/` — Root test suite (`tests/api/` for backend pytest; add `tests/e2e/` for Playwright etc. later).
  - `.github/workflows/` — `ci.yml` (ruff, pytest, UI build) and `release.yml` (tag `v*.*.*` → GHCR images + GitHub Release).
  - `data/` — Runtime persistent storage (`uploads/`, `backups/`), mounted to `/data` in Docker. Completely gitignored; API creates subdirectories on startup.
- **No `n8n/` or chat UI**: n8n backend and chatbot (`Stocky`) were replaced by FastAPI + built-in FastMCP server mounted at `/mcp`. Do not re-add chat views/services.
- **External PostgreSQL only**: No Postgres container in `docker-compose.yml`. Connection comes from root `.env` (`DATABASE_URL`, gitignored). See `.env.example`.

## Backend Conventions (`api/`)

- Layering: `app/routers/` (thin HTTP) → `app/services/` (queries & business logic) → `app/models/` (SQLAlchemy 2.0 ORM).
- DTOs: Pydantic v2 schemas in `app/schemas/`. Use `import datetime as dt` (`dt.date | None`) whenever a schema has a field literally named `date` to avoid Python class-scope shadowing.
- All REST endpoints live under `/api/v1/` (`boxes`, `categories`, `vendors`, `components`, `orders`, `projects`, `dashboard`, `images`, `health`).
- Images are served by `/api/v1/images/{components,boxes,vendors}/{id}` (from DB `bytea`) or `/api/v1/images/{filename}` (from `data/uploads/`).
- Errors raise `AppError` subclasses from `app/core/exceptions.py`.
- Always use parameterized SQLAlchemy queries — never interpolate user input into SQL strings.
- MCP tools in `app/mcp/server.py` reuse `app/services/*` with `SessionLocal()`.

## Legacy Postgres Schema Gotchas

The live database already contains data from the previous n8n setup (database name configured in `.env`). Preserve compatibility:

- `components.imaeg_name` — real column spelling in DB (do not rename without a migration + UI update).
- `project_components` — no DB primary key constraint (composite `(project_id, component_id)` used for ORM identity only).
- `boxes.box_code` — nullable, no unique constraint; `box_size` is `varchar(10)`.
- `categories.category_name` — no unique constraint.
- `orders.order_date` — `date NOT NULL`; `total_cost` and `order_parts.unit_cost` are `numeric(10,2)`.
- `video.projects_id` — unique FK to `projects.project_id`; `publish_date` is `timestamp`.
- `video_history` — mapped in `app/models/project.py` (has live rows).
- Empty Invento tables not mapped yet: `component_files`, `invoices`, `notes`, `notes_history`, `project_files`.
- Unrelated tables in DB (do not modify/drop): `notification`, `schema_migrations`.
- On an **existing** DB, run `alembic stamp 0001_initial_schema` once instead of `alembic upgrade head`.

## Frontend Conventions (`UI/`)

- `UI/src/api/config.js` defaults `baseURL` to `/api/v1`.
- `UI/vite.config.js` proxies `/api`, `/uploads`, and `/mcp` → `http://localhost:8000` during local dev.
- Nginx (`docker/nginx.conf`) proxies `/api/`, `/uploads/`, and `/mcp` → `http://api:8000` in Docker.
- Response shapes expected by stores/views:
  - `GET /api/v1/components/{id}/purchase-history` → `{ items: [...] }`
  - `GET /api/v1/components/{id}/project-usage` → `[...]`
  - `GET /api/v1/dashboard/activities` → `[...]`

## Common Commands

```bash
# Docker (from repo root)
docker compose -f docker/docker-compose.yml up --build

# Backend (from api/)
uv sync --dev
uv run ruff check .
uv run pytest
uv run uvicorn app.main:app --reload --port 8000

# Alembic (from api/)
uv run alembic stamp 0001_initial_schema   # existing DB, once
uv run alembic upgrade head                  # fresh DB
uv run alembic revision --autogenerate -m "description"

# Frontend (from UI/)
npm ci
npm run dev
npm run build
```

## Development & Commit Rules

- **Scoped commits only**: When asked to commit, stage and commit **only** the requested changes. Never bundle or commit subsequent/unrelated edits unless explicitly asked.
- **Tests required**: Add tests under `tests/` (`tests/api/` for backend, `tests/e2e/` for Playwright) for every new feature or bug fix.
- **Migrations**: Add an Alembic revision (`api/alembic/versions/`) whenever models or database schema change.
- **Modularity & reuse**: Keep code modular across `routers/` → `services/` → `models/` (and UI stores/services/components). Reuse existing helpers, schemas, and services instead of duplicating logic; follow best practices.

## Repo Hygiene

- Never commit `.env`, credentials, or files under `data/`.
- Keep `docker/.dockerignore` avoided — repo-root `.dockerignore` is the single build-context ignore file.
- Tag releases as `vX.Y.Z` to trigger `.github/workflows/release.yml` (publishes `ghcr.io/<owner>/invento-api` and `invento-ui`).
