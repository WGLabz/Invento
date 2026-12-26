# 0001 — Replace n8n Backend with FastAPI + Built-in FastMCP

- **Status:** Accepted
- **Date:** 2026-12-26

## Context

The legacy inventory setup depended on n8n workflows and a chat UI (`Stocky`). Maintaining visual workflows made validation, migrations, automated testing, and enterprise error handling brittle.

## Decision

Replace n8n with a layered Python 3.12 **FastAPI** backend (`routers/` → `services/` → `models/`) managed by `uv`, and mount a built-in **FastMCP** server at `/mcp` that reuses `app/services/*`.

## Consequences

- Strong typing via Pydantic v2 and SQLAlchemy 2.0.
- Standard pytest suite, OpenAPI docs, Alembic migrations, and Docker packaging.
- Single deployable backend serves both REST `/api/v1/` and AI MCP clients.
