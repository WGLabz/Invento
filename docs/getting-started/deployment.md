# Deployment & Operations

Invento runs against an **external PostgreSQL** database and ships multi-arch Docker images (`linux/amd64`, `linux/arm64`) on GitHub Container Registry:

| Image | Contents | Default Port |
| --- | --- | --- |
| `ghcr.io/wglabz/invento` | Single container: UI + API + MCP (**recommended**) | `8000` |
| `ghcr.io/wglabz/invento-api` | Backend API + MCP only | `8000` |
| `ghcr.io/wglabz/invento-ui` | Nginx-served Vue UI (proxies `/api`, `/uploads`, `/mcp`) | `8080` |

## Prerequisites

- Docker with Compose v2 (`docker compose`)
- External PostgreSQL database (no Postgres container is bundled)
- A writable host directory or Docker volume for persistent uploads and backups (mounted at `/data`)

## Option 1: Single Container (Recommended)

### Using Docker Compose

Create a `docker-compose.yml` — no repo clone required:

```yaml
services:
  invento:
    image: ghcr.io/wglabz/invento:latest
    environment:
      DATABASE_URL: postgresql+psycopg://USER:PASSWORD@HOST:5432/DBNAME
      DATA_DIR: /data
      AUTO_MIGRATE: "true"
      MCP_ENABLED: "true"
      RATE_LIMIT_PER_MINUTE: "300"
      # Optional auth (leave empty on a trusted LAN)
      INVENTO_USERNAME: ""
      INVENTO_PASSWORD: ""
      INVENTO_AUTH_SECRET: ""
      INVENTO_API_KEY: ""
    volumes:
      - ./data:/data
    ports:
      - "8000:8000"
    restart: unless-stopped
```

Start and verify:

```bash
docker compose up -d
curl http://localhost:8000/api/v1/health/ready
```

| Endpoint | URL |
| --- | --- |
| Web UI | `http://localhost:8000` |
| REST API | `http://localhost:8000/api/v1` |
| OpenAPI Docs | `http://localhost:8000/docs` |
| MCP Server | `http://localhost:8000/mcp` |
| Liveness / Readiness | `/api/v1/health/live` · `/api/v1/health/ready` |

### Using `docker run`

```bash
docker run -d \
  --name invento \
  -p 8000:8000 \
  -e DATABASE_URL="postgresql+psycopg://USER:PASSWORD@HOST:5432/DBNAME" \
  -e DATA_DIR="/data" \
  -e AUTO_MIGRATE="true" \
  -v "$(pwd)/data:/data" \
  --restart unless-stopped \
  ghcr.io/wglabz/invento:latest
```

## Option 2: Build From Source (API + UI Containers)

For running the separate `api` and `ui` services from this repository:

```bash
cp .env.example .env
# Edit .env and set DATABASE_URL (and optional auth variables)
docker compose -f docker/docker-compose.yml up -d --build
```

Default ports: UI on `http://localhost:8080`, API/MCP on `http://localhost:8000`. Override with `UI_PORT` and `API_PORT` in `.env`.

## Environment Variables

| Variable | Required | Default | Description |
| --- | --- | --- | --- |
| `DATABASE_URL` | Yes | — | SQLAlchemy connection string (`postgresql+psycopg://USER:PASSWORD@HOST:5432/DBNAME`). |
| `DATA_DIR` | No | `/data` (Docker) / `./data` | Root directory for `uploads/` and `backups/`. |
| `AUTO_MIGRATE` | No | `true` | Automatically run Alembic migrations on startup. |
| `APP_NAME` | No | `Invento API` | Display name for the API. |
| `APP_ENV` | No | `production` | Environment label. |
| `DEBUG` | No | `false` | Keep `false` in production. |
| `LOG_LEVEL` | No | `INFO` | Python log level (`DEBUG`, `INFO`, `WARNING`, `ERROR`). |
| `INVENTO_USERNAME` | No | `""` | Browser login username (both username & password must be set to enable login). |
| `INVENTO_PASSWORD` | No | `""` | Browser login password. |
| `INVENTO_AUTH_SECRET` | No | `""` | Secret used to sign session cookies. Set a random 32+ char string in production. |
| `INVENTO_API_KEY` | No | `""` | API key for MCP clients and scripts (`X-API-Key` or `Authorization: Bearer`). |
| `RATE_LIMIT_PER_MINUTE` | No | `300` | Per-IP rate limit in requests/minute (`0` to disable). |
| `MCP_ENABLED` | No | `true` | Enable or disable the built-in MCP server at `/mcp`. |
| `MCP_ALLOWED_HOSTS` | No | `""` | Optional comma-separated `Host` allowlist for MCP DNS-rebinding protection (e.g. `192.168.0.7:*,localhost:*`). Leave empty to allow LAN/Docker IP access. |
| `CORS_ORIGINS` | No | `http://localhost:5173,http://localhost:8080` | Comma-separated allowed CORS origins. |
| `UI_PORT` | No | `8080` | Host port for the UI container (multi-container Compose only). |
| `API_PORT` | No | `8000` | Host port for the API container (multi-container Compose only). |

## Authentication

- **Trusted LAN:** leave `INVENTO_USERNAME`, `INVENTO_PASSWORD`, and `INVENTO_API_KEY` empty to disable auth.
- **Browser login:** set both `INVENTO_USERNAME` and `INVENTO_PASSWORD` (plus a random `INVENTO_AUTH_SECRET`) to gate the UI behind a signed `HttpOnly` cookie.
- **MCP / automation:** set `INVENTO_API_KEY` and send `X-API-Key: <key>` or `Authorization: Bearer <key>`.

## Database Migrations

With `AUTO_MIGRATE=true` (default), Alembic migrations run automatically on startup. Existing legacy databases without an `alembic_version` table are stamped at `0001_initial_schema` first, then upgraded to `head`.

To manage migrations manually (`AUTO_MIGRATE=false`):

- **Fresh database:**
  ```bash
  cd api && uv run alembic upgrade head
  ```
- **Existing legacy database:**
  ```bash
  cd api && uv run alembic stamp 0001_initial_schema && uv run alembic upgrade head
  ```

## Persistent Data & Permissions

The container stores uploaded files in `$DATA_DIR/uploads` and expects backups under `$DATA_DIR/backups`.

On startup, the Docker entrypoint creates these directories, sets ownership to the non-root `app` user when running as root, and drops privileges via `setpriv`.

!!! note "Older images (v0.2.1 and earlier)"
    If you see `PermissionError: [Errno 13] Permission denied: '/data/uploads'`, either upgrade to the latest image or fix host bind-mount ownership:
    ```bash
    mkdir -p data/uploads data/backups
    sudo chown -R 999:999 data
    ```

## Upgrading

```bash
docker compose pull
docker compose up -d
```

Check container health with `docker compose ps` and `curl http://localhost:8000/api/v1/health/ready`.

## Backup & Restore Runbook

```bash
# Backup PostgreSQL + uploaded files
mkdir -p data/backups
pg_dump "$DATABASE_URL" | gzip > "data/backups/invento-$(date +%F).sql.gz"
tar -czf "data/backups/uploads-$(date +%F).tar.gz" -C data uploads
sha256sum data/backups/invento-*.sql.gz data/backups/uploads-*.tar.gz > data/backups/SHA256SUMS
```

To restore, decompress the SQL dump into a clean database with `psql`, extract `uploads-*.tar.gz` into `data/`, start Invento, and verify `/api/v1/health/ready` returns `200 OK`.

## Troubleshooting

- **`PermissionError: '/data/uploads'`** — see [Persistent Data & Permissions](#persistent-data--permissions).
- **Database connection failure** — confirm `DATABASE_URL` uses the `postgresql+psycopg://` scheme and is reachable from inside the container (use the host LAN IP or Docker network hostname, not `localhost`).
- **Reverse proxy headers** — uvicorn runs with `--proxy-headers --forwarded-allow-ips *`, so forward `X-Forwarded-Proto` and `X-Forwarded-For` from Nginx/Caddy/Traefik.
