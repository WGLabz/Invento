# Deployment & Operations

## Docker Compose (External PostgreSQL)

1. Copy `.env.example` to `.env` and configure `DATABASE_URL` (external PostgreSQL required).
2. Keep `DEBUG=false` in production and optionally configure:
   - `INVENTO_USERNAME` / `INVENTO_PASSWORD` / `INVENTO_AUTH_SECRET` — browser login gate (signed `HttpOnly` cookie)
   - `INVENTO_API_KEY` — API key for MCP clients / scripts
   - `RATE_LIMIT_PER_MINUTE` — per-IP rate limit (default `300`, `0` to disable)
   - `AUTO_MIGRATE` — auto-run Alembic migrations on startup (default `true`)
3. Run:

```bash
docker compose -f docker/docker-compose.yml up -d --build
```

## Database Migrations

With `AUTO_MIGRATE=true` (default), migrations run **automatically on API startup** (existing legacy DBs without `alembic_version` are stamped at `0001_initial_schema` first, then upgraded to `head`). To run manually with `AUTO_MIGRATE=false`:

- **Fresh DB:**
  ```bash
  cd api && uv run alembic upgrade head
  ```
- **Existing legacy DB:**
  ```bash
  cd api && uv run alembic stamp 0001_initial_schema && uv run alembic upgrade head
  ```

## Backup & Restore Runbook

```bash
# Backup Postgres + uploaded files
mkdir -p data/backups
pg_dump "$DATABASE_URL" | gzip > "data/backups/invento-$(date +%F).sql.gz"
tar -czf "data/backups/uploads-$(date +%F).tar.gz" -C data uploads
sha256sum data/backups/invento-*.sql.gz data/backups/uploads-*.tar.gz > data/backups/SHA256SUMS
```

Restore by decompressing the SQL dump into a clean database with `psql` and extracting `uploads-*.tar.gz` into `data/`. Verify `/api/v1/health/ready` returns `200 OK`.
