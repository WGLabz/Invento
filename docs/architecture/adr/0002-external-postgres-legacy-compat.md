# 0002 — External PostgreSQL with Legacy Schema Compatibility

- **Status:** Accepted
- **Date:** 2026-12-26

## Context

An existing production PostgreSQL database already contains live electronics lab data from the Appsmith/n8n setup, including legacy column quirks (`components.imaeg_name`, no PK constraint on `project_components`) and unrelated tables (`notification`, `schema_migrations`).

## Decision

Do **not** bundle PostgreSQL in `docker-compose.yml`. Connect exclusively via `DATABASE_URL`, preserve legacy column names, and add only additive Alembic migrations (e.g., `0002_indexes_and_constraints`) with `alembic stamp 0001_initial_schema` for existing DBs.

## Consequences

- Zero data migration risk for existing deployments.
- Backups and high availability remain owned by the external Postgres host.
- Secondary indexes and `CHECK` constraints improve query speed and integrity without breaking legacy rows.
