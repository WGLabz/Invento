# Backlog

The live engineering backlog is maintained at the repository root in [`backlog.md`](https://github.com/WGLabz/Invento/blob/main/backlog.md).

Summary of priority tiers:

- **P0 — Security & Auth:** API key auth, CORS lockdown, SVG sandbox CSP + upload size limit, CSV formula escaping, safe `DEBUG=false` defaults & global exception handlers.
- **P1 — Data, Ops & CI/CD:** Alembic secondary indexes & `CHECK` constraints, FK checks & delete conflict guards, `escape_like`, JSON access logging + `X-Request-ID`, `/health/live` vs `/health/ready`, Docker `--frozen` + Node 22 + Nginx headers + multi-arch releases, Postgres integration & Playwright CI tests.
- **P2 — Performance, A11y & UX:** SQL gist/dashboard consolidation, image `ETag`/`304`, Vuetify tree-shaking, contextual `aria-label`s, mobile table responsiveness, dynamic `<title>`.
- **P3 — Polish:** Theme persistence on startup, aligned version metadata, `Orders` filter clarity, clickable dashboard activity.
