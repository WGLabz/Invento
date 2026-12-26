# 0005 — Optional `INVENTO_API_KEY` Authentication Boundary

- **Status:** Accepted
- **Date:** 2026-12-26

## Context

Invento is deployed primarily on a home lab LAN and accessed by both a browser UI and MCP AI clients. Requiring full multi-user RBAC adds schema and session complexity unnecessary for a single-lab deployment, yet leaving `/api/v1/*`, `/mcp/*`, and `/uploads/*` wide open is unsafe if exposed beyond localhost.

## Decision

Add optional `INVENTO_API_KEY` middleware checked via constant-time `hmac.compare_digest` against `X-API-Key` or `Authorization: Bearer <token>`. When unset/empty, LAN access remains frictionless; when set, all `/api/*`, `/mcp*`, and `/uploads/*` routes require the key while `/api/v1/health*` stays public for probes.

## Consequences

- Simple, stateless secret rotation compatible with MCP clients, scripts, and reverse proxies.
- UI Axios interceptor automatically sends `X-API-Key` when stored in `localStorage.invento_api_key`.
- Multi-user accounts / OIDC can be layered in later if multi-tenant access is ever needed.
