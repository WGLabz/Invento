# Deployment Guide — Invento

## Prerequisites

- External **PostgreSQL** server (14+)
- **Docker** and **Docker Compose** (recommended for production)
- For local dev without Docker: **Python 3.12+**, **uv**, **Node.js 18+**, and **npm**

## Environment Setup

Copy the root template and fill in your external PostgreSQL credentials:

```bash
cp .env.example .env
```

Required variable in `.env`:

```env
DATABASE_URL=postgresql+psycopg://USER:PASSWORD@HOST:5432/DBNAME
```

Optional settings (all documented in `.env.example`):
- `INVENTO_USERNAME` / `INVENTO_PASSWORD` — enable browser session login when both are set
- `INVENTO_AUTH_SECRET` — secret for signing session cookies (32+ random chars in prod)
- `INVENTO_API_KEY` — API key for MCP clients / scripts (`X-API-Key` or `Authorization: Bearer`)
- `RATE_LIMIT_PER_MINUTE` — per-IP rate limit (default `300`, `0` to disable)
- `AUTO_MIGRATE` — automatically run Alembic migrations on startup (default `true`; stamps legacy DBs at `0001_initial_schema` before upgrading)
- `DATA_DIR` — persistent root directory (mapped to `/data` in Docker)
- `CORS_ORIGINS` — comma-separated allowed origins
- `MCP_ENABLED` — enable/disable the built-in MCP server at `/mcp`
- `UI_PORT` / `API_PORT` — host ports for Docker Compose (`8080` / `8000`)

## Docker Compose Deployment

From the repository root:

```bash
docker compose -f docker/docker-compose.yml up -d --build
```

- Web UI (Nginx): `http://localhost:8080`
  - Proxies `/api/`, `/uploads/`, and `/mcp` to `http://api:8000`
- Persistent data volume: `./data` is mounted to `/data` inside the API container (`uploads/` and `backups/` are created automatically on startup).
- Keep `.env` and `data/` out of Git.

## Database Migrations (Alembic)

When `AUTO_MIGRATE=true` (the default), the API runs Alembic migrations **automatically on startup** — on an existing legacy database without `alembic_version`, it stamps `0001_initial_schema` first and then upgrades to `head`.

To run manually instead (set `AUTO_MIGRATE=false`):

```bash
# Brand-new empty database
uv run alembic upgrade head

# Existing database with pre-existing Invento tables
uv run alembic stamp 0001_initial_schema && uv run alembic upgrade head
```

## Releases (GHCR)

Tag a release commit (`vX.Y.Z`) and push — or run `./invento.sh release`:

```bash
git tag -a v0.1.0 -m "Release v0.1.0"
git push origin v0.1.0
```

GitHub Actions (`.github/workflows/release.yml`) builds and publishes:
- `ghcr.io/<owner>/invento-api`
- `ghcr.io/<owner>/invento-ui`

## Verification

```bash
# Health check
curl http://localhost:8080/api/v1/health
```

Expected response: `{"status":"ok","database":"connected"}`.
