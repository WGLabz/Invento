# Architecture

## Monorepo Layout

- `api/` — Python 3.12 backend (**FastAPI**, SQLAlchemy 2.0, Alembic, Pydantic v2, `psycopg[binary]`, FastMCP) managed with `uv`.
- `UI/` — Vue 3 + Vuetify 3 + Pinia + Vite frontend.
- `docker/` — `Dockerfile.api`, `Dockerfile.ui`, `nginx.conf`, `docker-compose.yml`.
- `tests/` — `tests/api/` (pytest) and `tests/e2e/` (Playwright smoke + docs screenshot capture).
- `docs/` — Read the Docs (MkDocs Material) documentation and ADRs.
- `data/` — Runtime persistent storage (`uploads/`, `backups/`), mounted at `/data` in Docker.

## Request Flow

1. Browser or client calls **Nginx** (`:8080`).
2. Nginx serves the Vue SPA and proxies `/api/`, `/uploads/`, and `/mcp` to **FastAPI** (`:8000`), attaching `X-Request-ID` and security headers.
3. FastAPI middleware validates optional `INVENTO_API_KEY`, assigns/echoes `X-Request-ID`, logs structured JSON timing, and routes to thin `routers/` → `services/` → SQLAlchemy `models/`.
4. **External PostgreSQL** stores all relational data and legacy binary image columns (`bytea`).
5. Built-in **FastMCP** server (`/mcp`) reuses `app/services/*` directly via `SessionLocal()`.
