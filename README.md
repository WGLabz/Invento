# Invento

<div align="center">

![Invento Hero](docs/assets/hero.png)

[![CI](https://github.com/WGLabz/Invento/actions/workflows/ci.yml/badge.svg)](https://github.com/WGLabz/Invento/actions/workflows/ci.yml)
[![Release](https://github.com/WGLabz/Invento/actions/workflows/release.yml/badge.svg)](https://github.com/WGLabz/Invento/actions/workflows/release.yml)
[![GitHub Release](https://img.shields.io/github/v/release/WGLabz/Invento?style=flat-square&color=09090B)](https://github.com/WGLabz/Invento/releases)
[![GitHub Stars](https://img.shields.io/github/stars/WGLabz/Invento?style=flat-square&color=09090B)](https://github.com/WGLabz/Invento/stargazers)
[![GitHub Issues](https://img.shields.io/github/issues/WGLabz/Invento?style=flat-square&color=09090B)](https://github.com/WGLabz/Invento/issues)
[![Last Commit](https://img.shields.io/github/last-commit/WGLabz/Invento?style=flat-square&color=09090B)](https://github.com/WGLabz/Invento/commits)

![Vue.js](https://img.shields.io/badge/Vue.js-3.5-4FC08D?style=for-the-badge&logo=vue.js&logoColor=white)
![Vuetify](https://img.shields.io/badge/Vuetify-3.7-1867C0?style=for-the-badge&logo=vuetify&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-0.115+-009688?style=for-the-badge&logo=fastapi&logoColor=white)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-External-4169E1?style=for-the-badge&logo=postgresql&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-Compose-2496ED?style=for-the-badge&logo=docker&logoColor=white)

**Compact, enterprise-ready inventory management system for home labs, maker spaces, and electronics workshops.**

[Documentation](docs/index.md) · [Architecture Decisions](docs/architecture/adr/README.md) · [Backlog](backlog.md) · [Report Issue](https://github.com/WGLabz/Invento/issues)

</div>

---

## Overview

Invento tracks electronic components, storage boxes (with printable A4 QR labels), categories, vendors, purchase orders, and projects (including YouTube video metadata and status timelines). It runs a **FastAPI** backend with SQLAlchemy 2.0, Alembic migrations, Pydantic v2, optional `INVENTO_API_KEY` auth, an **inbuilt MCP server** at `/mcp`, and a compact **Vue 3 + Vuetify 3** frontend with 2-click restock (`+`) and project consumption (`−`), semantic stock status badges, and zero-navigation quick-add (`+ Add` menu & `Ctrl+K`).

---

## Screenshots

| Dashboard | Components (Quick Restock & Consume) |
| :---: | :---: |
| ![Dashboard](docs/assets/screenshots/desktop_dashboard.png) | ![Components](docs/assets/screenshots/desktop_components.png) |

| Print Box Labels (A4) | Mobile View |
| :---: | :---: |
| ![Print Box Labels](docs/assets/screenshots/desktop_box_labels.png) | ![Mobile Components](docs/assets/screenshots/mobile_components.png) |

---

## Project Structure

```text
Invento/
├── api/                  # FastAPI backend (uv, SQLAlchemy 2.0, Alembic, Pydantic v2, FastMCP)
├── UI/                   # Vue 3 + Vuetify 3 + Pinia + Vite frontend
├── docs/                 # Read the Docs site (MkDocs Material), ADRs, and Playwright screenshots
├── docker/               # Dockerfile.api, Dockerfile.ui, nginx.conf, docker-compose.yml
├── tests/                # Root test suite (tests/api/ pytest; tests/e2e/ Playwright)
├── data/                 # Runtime storage (uploads/, backups/) — gitignored, mounted to /data
├── .github/workflows/    # ci.yml (ruff, pytest, UI build) and release.yml (multi-arch GHCR)
├── .readthedocs.yaml     # Read the Docs build configuration
├── backlog.md            # Prioritized enterprise hardening backlog
├── invento.sh            # Interactive CLI for dev, Docker, and release tagging
└── .env.example          # Environment configuration template
```

---

## Tech Stack

| Layer | Technologies |
|-------|-------------|
| **Frontend** | Vue 3.5, Vuetify 3.7, Vite 5.4, Pinia 2.2, Vue Router 4.4, Axios |
| **Backend** | Python 3.12+, FastAPI, SQLAlchemy 2.0, Alembic, Pydantic v2, `psycopg[binary]`, `uv` |
| **MCP** | FastMCP (`mcp<2`) mounted at `/mcp` |
| **Database** | External PostgreSQL |
| **Deployment** | Docker Compose, Nginx reverse proxy, GitHub Actions (GHCR) |

---

## Getting Started

### Prerequisites

- External **PostgreSQL** instance
- **Python 3.12+** and **[uv](https://docs.astral.sh/uv/)** (or `python -m uv`)
- **Node.js 18+** and **npm**
- **Docker** (optional, for containerized deployment)

### 1. Configure Environment

```bash
cp .env.example .env
```

Edit `.env` and set your external PostgreSQL connection string:

```env
DATABASE_URL=postgresql+psycopg://USER:PASSWORD@HOST:5432/DBNAME
```

### 2. Run Locally (Interactive CLI)

```bash
./invento.sh
```

Options:
- `1` / `./invento.sh dev` — Start FastAPI (`http://localhost:8000`) and Vite UI (`http://localhost:5173`)
- `2` / `./invento.sh docker` — Build and start Docker Compose stack (`http://localhost:8080`)
- `3` / `./invento.sh release` — Interactive semver tag creation and push (triggers GHCR release workflow)

### 3. Database Migrations (Alembic)

From `api/`:

```bash
# Fresh database
uv run alembic upgrade head

# Existing database with legacy tables (run once)
uv run alembic stamp 0001_initial_schema

# Create a new migration after model changes
uv run alembic revision --autogenerate -m "description"
```

---

## API & MCP Endpoints

All REST endpoints are served under `/api/v1/`:

- `/health` — API and database health check
- `/boxes` — Storage box CRUD, `/meta`, `/next-id`
- `/categories` — Category CRUD, `/meta`
- `/vendors` — Vendor CRUD, `/meta`
- `/components` — Component CRUD, `/gist`, `/{id}/general-usage`, `/{id}/purchase-history`, `/{id}/project-usage`
- `/orders` — Purchase order CRUD, `/meta`
- `/projects` — Project CRUD, `/meta`, `/{id}/components`, `/{id}/video`, `/{id}/video/timeline`
- `/dashboard` — `/stats`, `/top-components`, `/categories`, `/trend`, `/activities`
- `/images` — Binary images from DB (`/{components,boxes,vendors}/{id}`) or `data/uploads/` (`/{filename}`)

Interactive OpenAPI docs are available at `http://localhost:8000/docs` during development.

The built-in **MCP server** is mounted at `/mcp` and exposes read/search tools (`ping`, `inventory_summary`, `search_components`, `list_boxes`, `list_projects`, `list_orders`). Set `MCP_ENABLED=false` in `.env` to disable it.

---

## Docker Deployment

```bash
docker compose -f docker/docker-compose.yml up --build
```

- UI + Nginx reverse proxy: `http://localhost:8080` (proxies `/api/`, `/uploads/`, `/mcp` to `api:8000`)
- Persistent data volume: `./data` is mounted to `/data` inside the API container

---

## Testing & Linting

```bash
# Backend (from api/)
uv run ruff check .
uv run pytest

# Frontend (from UI/)
npm ci
npm run build
```

---

## Releases

Push a semver tag (`vX.Y.Z`) — or use `./invento.sh release` — to trigger `.github/workflows/release.yml`, which builds and pushes `ghcr.io/<owner>/invento-api` and `ghcr.io/<owner>/invento-ui` and creates a GitHub Release.

---

## Contributing

Contributions are welcome. Open an issue or submit a pull request.
