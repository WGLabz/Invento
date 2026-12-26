# Invento — Enterprise-Grade Engineering Backlog

> Generated from a full-stack audit of the repository (`api/`, `UI/`, `docker/`, `.github/workflows/`, `tests/`) plus a live **Playwright** audit across 12 desktop (`1440x900`) and 4 mobile (`390x844`) routes on 2026-12-26.
>
> **Scope:** Hardening, security, reliability, data integrity, observability, testing, CI/CD, performance, and UI/UX polish — **no new product features** in this backlog.

---

## Baseline Health Snapshot

| Check | Status | Notes |
| --- | --- | --- |
| Backend lint (`ruff check .`) | Pass | Clean |
| Backend tests (`pytest -v`) | Pass (7/7) | Fake/mocked DB sessions only; 1 Starlette `TestClient`/`httpx2` warning |
| UI build (`vite build`) | Pass | Bundle warnings: `index.js` **648.78 kB** (gzip 210.71 kB), `index.css` **806.51 kB**, `ProjectDetail.js` **292.25 kB** |
| Playwright desktop (12 routes) | Pass (0 errors) | 0 console errors, 0 page errors, 0 failed HTTP requests, 0 broken images, 0 horizontal overflow |
| Playwright mobile (4 routes) | Pass (0 overflow) | `390/390` viewport width; table content clips inside card on `/components` |
| Command Palette (`Ctrl+K`) | Pass | Opens overlay as expected |

---

## Priority Legend

- **P0 — Critical / Blocker:** Security vulnerabilities, data-loss/500 bugs, broken deployments, or missing auth boundaries.
- **P1 — High:** Production reliability, observability, database integrity, CI/CD gates, real integration tests.
- **P2 — Medium:** Performance, accessibility, bundle bloat, API consistency, code hygiene.
- **P3 — Low:** Polish, developer ergonomics, minor visual consistency.

---

## P0 — Security & Auth Hardening

- [ ] **P0-1 · Authentication & authorization for REST API, `/mcp`, and `/uploads`**
  - **Gap:** All `/api/v1/*`, `/mcp/*`, and `/uploads/*` endpoints are completely unauthenticated. Any reachable network client can read, mutate, or delete inventory, orders, and files.
  - **Fix:** Add configurable auth (API key header / bearer token + optional local session login for UI) protecting mutating routes, `/mcp`, and `/uploads`. Keep `/api/v1/health` public for probes.
  - **Files:** `api/app/main.py`, `api/app/core/config.py`, `api/app/routers/*`, `api/app/mcp/server.py`

- [ ] **P0-2 · Lock down CORS configuration**
  - **Gap:** `api/app/main.py` sets `allow_credentials=True`, `allow_methods=["*"]`, and `allow_headers=["*"]`.
  - **Fix:** Restrict `allow_methods` and `allow_headers` explicitly; avoid wildcard defaults when credentials are enabled.
  - **Files:** `api/app/main.py`

- [ ] **P0-3 · Harden image upload & serving (stored SVG XSS + DoS)**
  - **Gap:**
    - `api/app/routers/images.py` serves `image/svg+xml` inline without `Content-Security-Policy` or `X-Content-Type-Options: nosniff` (stored XSS vector).
    - `_media_type()` blindly returns `f"image/{norm}"` for unknown extensions instead of an allowlist.
    - `api/app/utils/files.py` (`decode_base64_optional`) has no max payload size limit and no MIME/magic-byte verification.
  - **Fix:** Allowlist raster MIME types (`jpeg`, `png`, `webp`, `gif`); serve SVGs as `Content-Disposition: attachment` or with `Content-Security-Policy: sandbox; default-src 'none'`; enforce `X-Content-Type-Options: nosniff`; enforce max decoded byte size (e.g., 5 MB).
  - **Files:** `api/app/routers/images.py`, `api/app/utils/files.py`

- [ ] **P0-4 · Prevent CSV formula injection on export**
  - **Gap:** `UI/src/utils/exportCsv.js` does not neutralize cells starting with `=`, `+`, `-`, `@`, `\t`, or `\r`. Opening exported CSVs in Excel/Sheets can execute formulas.
  - **Fix:** Prefix dangerous leading characters with a single quote (`'`) or tab before RFC-4180 quoting. Add unit test.
  - **Files:** `UI/src/utils/exportCsv.js`

- [ ] **P0-5 · Default `DEBUG=false` in `.env.example` & add global exception handler**
  - **Gap:** `.env.example` ships `DEBUG=true`. `api/app/core/exceptions.py` only handles `AppError`; unhandled exceptions / SQLAlchemy `IntegrityError` return inconsistent responses or leak tracebacks when `debug=True`.
  - **Fix:** Set `DEBUG=false` in `.env.example`. Add handlers for `IntegrityError` (409/400 with clean message), `RequestValidationError`, and fallback `Exception` (500 with `request_id` only, never raw traceback).
  - **Files:** `.env.example`, `api/app/core/exceptions.py`

---

## P1 — Data Integrity & Database Reliability

- [ ] **P1-1 · Add missing secondary indexes & DB constraints (new Alembic migration)**
  - **Gap:** `api/alembic/versions/0001_initial_schema.py` has **zero secondary indexes** on foreign keys or search/filter columns: `components(category_id, box_id, name, date_added)`, `order_parts(order_id, component_id)`, `general_usage(component_id, usage_date)`, `orders(vendor_id, status, order_date)`, `project_components(component_id)`, `boxes(box_code)`, `categories(category_name)`. No `CHECK` constraints for positive quantities or non-negative costs.
  - **Fix:** Add an Alembic revision creating indexes (with `CONCURRENTLY` note or safe batching for live DB) and `CHECK` constraints.
  - **Files:** `api/alembic/versions/`

- [ ] **P1-2 · Validate FK references & guard deletes across services**
  - **Gap:**
    - `create_component` / `update_component`: unvalidated `category_id`, `box_id`.
    - `create_order`: unvalidated `vendor_id`, `component_id`.
    - `delete_component`, `delete_box`, `delete_vendor`: no dependency check → unhandled `IntegrityError` (500).
    - `category_service.update_category`: missing duplicate-name conflict check (unlike `create_category`), and checks are case-sensitive.
    - `box_service.update_box`: missing `box_code` conflict check and does not process `box_qr_content_base64`.
  - **Fix:** Validate FKs explicitly (404/400) and return `ConflictError` (409) when deleting entities referenced by other tables.
  - **Files:** `api/app/services/component_service.py`, `order_service.py`, `box_service.py`, `category_service.py`, `vendor_service.py`

- [ ] **P1-3 · Fix race conditions & stock consistency bugs**
  - **Gap:**
    - `box_service.get_next_box_id()` computes `MAX(box_id) + 1` (race-prone; not sequence-based).
    - `project_service.add_project_component()` does read-modify-write without row lock or upsert.
    - `component_service.add_general_usage()` does not warn/guard against negative stock.
    - `order_service.update_order()` cannot edit `order_parts` line items, and `total_cost` can drift from `sum(parts)`.
  - **Fix:** Use DB sequence or explicit transactional locking; add `PATCH`/`DELETE` for project components and order line items; enforce or explicitly document `total_cost` reconciliation rules.
  - **Files:** `api/app/services/box_service.py`, `project_service.py`, `component_service.py`, `order_service.py`

- [ ] **P1-4 · Configure SQLAlchemy connection pooling & timeouts**
  - **Gap:** `api/app/core/database.py` creates the engine with default pool settings and no `pool_size`, `max_overflow`, `pool_recycle`, `connect_args` connect timeout, or Postgres `statement_timeout`.
  - **Fix:** Expose pool settings in `config.py` and configure engine timeouts so hung DB queries cannot exhaust workers.
  - **Files:** `api/app/core/database.py`, `api/app/core/config.py`

- [ ] **P1-5 · Escape SQL `ILIKE` wildcards in search filters**
  - **Gap:** `search` inputs containing `%` or `_` are interpolated directly into `f"%{search}%"` without escaping across `component_service`, `box_service`, `category_service`, `vendor_service`, and `project_service`.
  - **Fix:** Add shared `escape_like(term)` helper with `escape="\\"` in `.ilike(...)`.
  - **Files:** `api/app/services/*`, `api/app/utils/`

---

## P1 — Observability, Operations & Infrastructure

- [ ] **P1-6 · Structured logging, correlation IDs (`X-Request-ID`), and audit trail**
  - **Gap:** Zero structured logging, no request timing/access logs in FastAPI, no `X-Request-ID` propagation between UI → Nginx → API → DB logs, and `docker/nginx.conf` sets `access_log off;`.
  - **Fix:** Add request-ID middleware + JSON structured logs (method, path, status, duration_ms, request_id); re-enable structured Nginx access logs to stdout; add `created_at` / `updated_at` audit columns + change log for inventory mutations.
  - **Files:** `api/app/main.py`, `docker/nginx.conf`, `UI/src/api/config.js`

- [ ] **P1-7 · Separate liveness (`/health`) vs readiness (`/ready`) & graceful shutdown**
  - **Gap:** Single `/api/v1/health` hits Postgres on every probe. No check for Alembic migration head parity. Single-worker `uvicorn` lacks `--proxy-headers` and worker/timeout configuration.
  - **Fix:** Keep `/health/live` DB-free; keep `/health/ready` checking Postgres + writable `data/uploads`; configure `uvicorn` `--proxy-headers` and graceful shutdown timeout.
  - **Files:** `api/app/routers/health.py`, `docker/Dockerfile.api`

- [ ] **P1-8 · Harden Docker Compose & Nginx security headers**
  - **Gap:**
    - `docker/Dockerfile.api` copies `pyproject.toml` without `uv.lock` → non-reproducible builds (should use `--frozen`).
    - Node version drift: `Dockerfile.ui` uses `23.11.0-alpine` (non-LTS) while `ci.yml` uses Node `22` (LTS).
    - Python version drift: local `.venv` runs `3.13.14` while `Dockerfile.api` pins `3.12`.
    - `docker/docker-compose.yml`: `ui` uses `depends_on: - api` without `condition: service_healthy`; no `healthcheck` on `ui`; no `security_opt: [no-new-privileges:true]`, resource limits, or backup job.
    - `docker/nginx.conf`: missing `server_tokens off;`, `X-Frame-Options`, `Content-Security-Policy`, `Referrer-Policy`, `Permissions-Policy`, `proxy_read_timeout` for `/api/` & `/mcp`, and `error_page 404 /index.html` can mask missing assets/API 404s.
  - **Fix:** Pin `uv.lock` + `--frozen`, align Node 22 LTS & Python 3.12, add Compose healthchecks/security_opt/resource limits, add Nginx security headers + timeouts + `server_tokens off;`.
  - **Files:** `docker/Dockerfile.api`, `docker/Dockerfile.ui`, `docker/docker-compose.yml`, `docker/nginx.conf`

- [ ] **P1-9 · Automated backup & restore runbook**
  - **Gap:** `data/backups/` directory is created on startup, but no backup script, cron/sidecar, retention policy, or restore verification exists for external Postgres + `data/uploads/`.
  - **Fix:** Document and script `pg_dump` + uploads tarball backup with checksum verification and periodic restore drill.
  - **Files:** `DEPLOYMENT.md`, `scripts/` (or `invento.sh`)

---

## P1 — Testing & CI/CD Gates

- [ ] **P1-10 · Real Postgres integration tests & Alembic migration tests**
  - **Gap:** `tests/api/` has only **7 tests** using stubbed `_DummySession`/`_NotFoundSession`. Zero CRUD roundtrips, zero FK/conflict/pagination edge tests, zero Alembic `upgrade head` → `downgrade` tests against real Postgres.
  - **Fix:** Add ephemeral Postgres service container in CI + pytest fixtures running full CRUD roundtrips and migration smoke tests.
  - **Files:** `tests/api/`, `.github/workflows/ci.yml`

- [ ] **P1-11 · Fix broken Playwright E2E smoke test & run in CI**
  - **Gap:** `tests/e2e/smoke.py` hardcodes `/components/52` (breaks on fresh DB) and ignores console errors, JS exceptions, failed network requests, accessibility labels, and mobile viewports.
  - **Fix:** Dynamically fetch first component ID (or seed test data), fail on console/page/HTTP>=400 errors, verify mobile overflow and accessibility attributes, and run in CI against Docker Compose stack.
  - **Files:** `tests/e2e/smoke.py`, `.github/workflows/ci.yml`

- [ ] **P1-12 · Add frontend lint, formatting, and unit tests to CI**
  - **Gap:** `UI/package.json` defines `lint` (`eslint`) and `format` (`prettier`), but neither package is installed in `devDependencies`. Zero unit tests (Vitest) exist for stores, utils (`exportCsv`, `formatters`, `validators`), or composables.
  - **Fix:** Install ESLint + Prettier (or remove dead scripts) and add Vitest with tests for critical utils/stores. Add to `ci.yml`.
  - **Files:** `UI/package.json`, `.github/workflows/ci.yml`

- [ ] **P1-13 · Harden CI/CD & release pipeline**
  - **Gap:**
    - `ci.yml` lacks `ruff format --check .`, static type checking (`mypy`/`pyright`), and dependency vulnerability scans (`pip-audit`, `npm audit`).
    - `release.yml` publishes Docker images **without running tests first**, only builds single-arch (no `linux/arm64` for Raspberry Pi/ARM homelabs), has no Trivy image scan / SBOM, and tags pre-release tags like `v1.0.0-rc1` as `latest`.
  - **Fix:** Gate `release.yml` on CI passing, add `linux/amd64,linux/arm64` buildx platforms, add Trivy scan + exclude pre-releases from `latest`.
  - **Files:** `.github/workflows/ci.yml`, `.github/workflows/release.yml`

---

## P2 — Backend Performance & API Consistency

- [ ] **P2-1 · Optimize SQL queries in `component_service` & `dashboard_service`**
  - **Gap:**
    - `component_service.get_component_gist()` fetches **every** component's stock into Python memory instead of using SQL `COUNT(*) FILTER (WHERE ...)`.
    - `dashboard_service.get_stats()` executes **10 separate round-trip SQL queries**.
    - `dashboard_service.get_top_components()` only aggregates `GeneralUsage`, ignoring `ProjectComponent` usage.
    - `dashboard_service.get_recent_activities()` omits project/usage events and uses naive `date.today()`.
  - **Fix:** Push aggregations into single consolidated SQL queries; include project usage in top-components; standardize UTC dates.
  - **Files:** `api/app/services/component_service.py`, `api/app/services/dashboard_service.py`

- [ ] **P2-2 · Add HTTP caching (`ETag` / `Cache-Control`) for DB-served images**
  - **Gap:** `/api/v1/images/{components,boxes,vendors}/{id}` reads raw `bytea` from Postgres on every request with no `Cache-Control` or `ETag`/`304 Not Modified`.
  - **Fix:** Add `ETag` (SHA-256 hash) + `Cache-Control: private, max-age=3600` (or `immutable` with versioned query param).
  - **Files:** `api/app/routers/images.py`

- [ ] **P2-3 · Fix inconsistent REST response contracts & missing endpoints**
  - **Gap:**
    - `GET /api/v1/boxes/{box_id}` endpoint is missing (categories/vendors/components/orders/projects all have get-by-ID).
    - `project_service.list_projects()` and `update_project()` omit `component_count` and `total_cost` (populated only by `get_project()`).
    - `box_service.create_box()` and `vendor_service.create_vendor()` omit `qr_url` / `icon_url` (unlike list endpoints).
    - `order_service.list_orders()` accepts arbitrary unvalidated `status` strings (case-sensitive).
    - Rate limiting is absent on both REST API and `/mcp`.
  - **Fix:** Standardize DTO construction via shared mapper helpers; add `GET /boxes/{box_id}`; validate status enums; add rate limiting middleware for public/MCP endpoints.
  - **Files:** `api/app/routers/boxes.py`, `api/app/services/project_service.py`, `box_service.py`, `vendor_service.py`, `order_service.py`

---

## P2 — Frontend Performance, Accessibility & UX (Playwright Verified)

- [ ] **P2-4 · Fix 137 unlabeled icon-only buttons & missing image `alt` text**
  - **Gap (Playwright verified):**
    - Unlabeled buttons (`aria-label`/`title` missing): `components` (**30**), `categories` (**30**), `boxes` (**32**), `orders` (**30**), `vendors` (**12**), `purchaseorder` (**3**).
    - `component_detail`: **1 image** missing/empty `alt` attribute.
    - `CommandPalette.vue`: missing `role="listbox"` / `aria-activedescendant`.
  - **Fix:** Add contextual `aria-label` (e.g., `Edit 100K Resistor`, `Delete Order #61`) to all action icon buttons; add descriptive `alt` text on component images; wire ARIA listbox roles in `CommandPalette`.
  - **Files:** `UI/src/views/{Components,Categories,Boxes,Orders,Vendors,PurchaseOrder,ComponentDetail}.vue`, `UI/src/components/ui/CommandPalette.vue`

- [ ] **P2-5 · Cut production JS/CSS bundle bloat (Vite >500 kB warning)**
  - **Gap (`vite build` verified):**
    - `UI/src/plugins/vuetify.js` imports `* as components` and `* as directives`, defeating tree-shaking (`index.js` = **648.78 kB**, `index.css` = **806.51 kB**).
    - Both `@tiptap/*` **and** `@vueup/vue-quill` are installed in `UI/package.json` (`ProjectDetail.js` = **292.25 kB**).
    - Full `@mdi/font` assets ship >3.6 MB across `.eot/.ttf/.woff/.woff2`.
  - **Fix:** Enable `vite-plugin-vuetify` auto-import tree-shaking; remove unused duplicate rich-text editor; drop legacy `.eot`/`.ttf` font formats if only modern browsers targeted; configure Rollup `manualChunks`.
  - **Files:** `UI/package.json`, `UI/vite.config.js`, `UI/src/plugins/vuetify.js`

- [ ] **P2-6 · Fix `CommandPalette` error handling & race conditions**
  - **Gap:** `UI/src/components/ui/CommandPalette.vue` `fetchRemote()` has no `catch` block (unhandled promise rejection on API error) and no `AbortController`/request counter (fast typing can render stale results).
  - **Fix:** Add `AbortController` + `try/catch` showing inline error state.
  - **Files:** `UI/src/components/ui/CommandPalette.vue`

- [ ] **P2-7 · Add global Vue error boundary, chunk-load recovery & user-facing API error toasts**
  - **Gap:** `UI/src/main.js` has no `app.config.errorHandler`. `UI/src/router/index.js` has no `router.onError` handler for stale lazy-chunk loads after deploys. `UI/src/api/config.js` only calls `console.error` on 500/503/network failures.
  - **Fix:** Register global Vue error handler, router chunk-error reload prompt, and surface actionable toast notifications for unhandled API failures.
  - **Files:** `UI/src/main.js`, `UI/src/router/index.js`, `UI/src/api/config.js`

- [ ] **P2-8 · Fix mobile data table clipping on `/components`**
  - **Gap (Playwright screenshot `mobile_components.png`):** On `390x844`, the components table clips column text mid-word (`Discrete Componer`) without a horizontal scroll affordance or compact card layout.
  - **Fix:** Hide secondary columns on `xs`, add visible horizontal scroll wrapper, or switch to a stacked mobile row layout.
  - **Files:** `UI/src/views/Components.vue` (and verify `Orders`, `Boxes`, `Categories`, `Vendors`)

- [ ] **P2-9 · Fix stock status mismatch & currency decimal formatting on `/components`**
  - **Gap (Playwright screenshot `desktop_components.png`):**
    - Item `100 nF Capacitor` has `QTY = 1` yet shows `• In Stock` badge while the KPI bar tracks `Low stock (138, Below 10 units)`.
    - `AVG PRICE` renders inconsistent decimals (`₹97`, `₹0.98`, `₹4.3`, `₹1.12`).
  - **Fix:** Add consistent `Low Stock` badge state aligned with the `< 10` threshold (or configurable threshold); format currency consistently with `Intl.NumberFormat` (e.g., 2 decimal places for unit prices `< 100` or uniform `0.00`).
  - **Files:** `UI/src/views/Components.vue`, `UI/src/components/ui/StatusBadge.vue`, `UI/src/utils/formatters.js`

- [ ] **P2-10 · Set dynamic per-route `<title>` & fix `CommandPalette` trigger label**
  - **Gap (Playwright verified):**
    - Every route renders `<title>Invento</title>` (bad for browser tabs/bookmarks/history).
    - `UI/src/layouts/AppLayout.vue` uses Tailwind class `sm:inline` instead of Vuetify's `d-sm-inline`, so `"Search..."` is hidden on desktop topbar (only `Ctrl+K` displays).
  - **Fix:** Add `router.afterEach` setting `document.title = \`\${to.meta.title} — Invento\``; replace `sm:inline` with `d-sm-inline`.
  - **Files:** `UI/src/router/index.js`, `UI/src/layouts/AppLayout.vue`

---

## P3 — Polish & Hygiene

- [ ] **P3-1 · Persist & apply `Settings` theme on app startup + align design**
  - **Gap:** `UI/src/App.vue` does not apply `settingsStore.darkMode` on initial mount; `Settings.vue` uses slightly different header/card styling (`rounded-lg`, hover lift, big header icon) and shows hardcoded `Version 1.0.0` (API reports `0.1.0`). Also verify whether `compactMode`, `cacheTimeout`, and `autoRefresh` are actually wired into views.
  - **Fix:** Sync Vuetify theme from `settingsStore` in `App.vue`; align `Settings.vue` with flat hairline design system; expose single source of truth version; wire or remove dead toggles.
  - **Files:** `UI/src/App.vue`, `UI/src/views/Settings.vue`, `UI/src/plugins/vuetify.js`, `UI/src/theme.js`

- [ ] **P3-2 · Deduplicate Vuetify defaults & clean router ordering**
  - **Gap:** `UI/src/plugins/vuetify.js` duplicates `vuetifyDefaults` from `UI/src/theme.js` (already drifted on `VDialog` elevation). `UI/src/router/index.js` places catch-all `/:pathMatch(.*)*` above `/purchaseorder`, `/orders`, and `/projects/:id`.
  - **Fix:** Import `vuetifyDefaults` from `theme.js`; move catch-all route to the bottom.
  - **Files:** `UI/src/plugins/vuetify.js`, `UI/src/theme.js`, `UI/src/router/index.js`

- [ ] **P3-3 · Clean up `Orders` filter bar ambiguity**
  - **Gap (Playwright screenshot `desktop_orders.png`):** Search box placeholder says `"Filter orders by status..."` directly beside the `"All statuses"` dropdown.
  - **Fix:** Clarify search placeholder to match actual backend filter behavior (or add backend search by vendor/order ID).
  - **Files:** `UI/src/views/Orders.vue`

- [ ] **P3-4 · Silence `StarletteDeprecationWarning` for `httpx2` in test dependencies**
  - **Gap:** `pytest` emits deprecation warning regarding `httpx` with `starlette.testclient`.
  - **Fix:** Track upstream FastAPI/Starlette compatibility and update dev deps when ready.
  - **Files:** `api/pyproject.toml`

- [ ] **P3-5 · Link Dashboard `Recent activity` rows to entity detail pages**
  - **Gap:** Activity feed rows on `/` are static text rather than clickable links to `/components/:id` or `/orders`.
  - **Fix:** Return entity `id` in `ActivityItem` schema and wrap rows in `<router-link>`.
  - **Files:** `api/app/schemas/dashboard.py`, `api/app/services/dashboard_service.py`, `UI/src/views/Dashboard.vue`

- [ ] **P3-6 · Sync repo version & document security/ops checklist**
  - **Gap:** `api/pyproject.toml` / `main.py` report `0.1.0`, while `UI/package.json` and `Settings.vue` report `1.0.0`.
  - **Fix:** Align versioning strategy (e.g., driven by release tag `vX.Y.Z`) and document upgrade/backup/auth setup in `DEPLOYMENT.md`.
  - **Files:** `api/pyproject.toml`, `api/app/main.py`, `UI/package.json`, `DEPLOYMENT.md`
