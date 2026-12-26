# Deployment & Operations

## Docker Compose (External PostgreSQL)

1. Copy `.env.example` to `.env` and configure `DATABASE_URL` (external PostgreSQL required).
2. Keep `DEBUG=false` in production and optionally set `INVENTO_API_KEY` for API/MCP/uploads authentication.
3. Run:

```bash
docker compose -f docker/docker-compose.yml up -d --build
```

## Database Migrations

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
