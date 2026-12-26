# Invento

<div align="center">

![Invento Hero](docs/assets/hero.png)

[![CI](https://github.com/WGLabz/Invento/actions/workflows/ci.yml/badge.svg)](https://github.com/WGLabz/Invento/actions/workflows/ci.yml)
[![Release](https://github.com/WGLabz/Invento/actions/workflows/release.yml/badge.svg)](https://github.com/WGLabz/Invento/actions/workflows/release.yml)
[![Version](https://img.shields.io/badge/release-v0.2.0-09090B?style=flat-square)](https://github.com/WGLabz/Invento/releases)
[![MCP](https://img.shields.io/badge/MCP-20_tools-09090B?style=flat-square)](docs/reference/api.md)
[![Docs](https://img.shields.io/badge/docs-Read_the_Docs-09090B?style=flat-square)](docs/index.md)
[![Arch](https://img.shields.io/badge/docker-amd64_%7C_arm64-09090B?style=flat-square)](docker/docker-compose.yml)

**Compact inventory management system for home labs, maker spaces, and electronics workshops.**

[Documentation](docs/index.md) · [Workflows](docs/guides/workflows.md) · [API & MCP Reference](docs/reference/api.md) · [ADRs](docs/architecture/adr/README.md) · [Report Issue](https://github.com/WGLabz/Invento/issues)

</div>

---

## Features

- **Parts & Stock Tracking** — live stock counts with green / amber / red status badges.
- **2-Click Restock & Consume** — inline `+` / `−` actions with instant **Undo**, right from the Components table.
- **Zero-Navigation Quick Add** — topbar `+ Add` menu and `Ctrl+K` Command Palette create components (with images, inline category & box), containers, categories, and vendors from anywhere.
- **A4 QR Label Printing** — generate printable A4 sticker sheets sized in inches for your storage boxes.
- **Built-in AI Butler (MCP)** — 20 read & write tools exposed at `/mcp` for AI assistants.
- **Optional Auth & Auto-Migrations** — env-configured username/password login, API key auth, and automatic Alembic migrations on startup.

---

## Screenshots

| Dashboard | Components (Quick Restock & Consume) |
| :---: | :---: |
| ![Dashboard](docs/assets/screenshots/desktop_dashboard.png) | ![Components](docs/assets/screenshots/desktop_components.png) |

| Print Box Labels (A4) | Mobile View |
| :---: | :---: |
| ![Print Box Labels](docs/assets/screenshots/desktop_box_labels.png) | ![Mobile Components](docs/assets/screenshots/mobile_components.png) |

---

## Getting Started (Docker)

No repo clone needed. Save the following as `docker-compose.yml` pointing at your external PostgreSQL database:

```yaml
services:
  api:
    image: ghcr.io/wglabz/invento-api:latest
    environment:
      DATABASE_URL: postgresql+psycopg://USER:PASSWORD@HOST:5432/DBNAME
      DATA_DIR: /data
      AUTO_MIGRATE: "true"
      # Optional authentication (leave empty on trusted LAN)
      INVENTO_USERNAME: ""
      INVENTO_PASSWORD: ""
      INVENTO_AUTH_SECRET: ""
      INVENTO_API_KEY: ""
      RATE_LIMIT_PER_MINUTE: "300"
      CORS_ORIGINS: http://localhost:8080
      MCP_ENABLED: "true"
    volumes:
      - ./data:/data
    ports:
      - "8000:8000"
    restart: unless-stopped

  ui:
    image: ghcr.io/wglabz/invento-ui:latest
    ports:
      - "8080:8080"
    depends_on:
      - api
    restart: unless-stopped
```

Start Invento:

```bash
docker compose up -d
```

- **Web UI:** `http://localhost:8080`
- **MCP Endpoint:** `http://localhost:8080/mcp`
- **API Docs:** `http://localhost:8000/docs`

---

## Documentation

All technical details live in [`docs/`](docs/index.md):

- [Architecture & Decisions (ADR)](docs/architecture/overview.md)
- [Daily Workflows & A4 Label Printing](docs/guides/workflows.md)
- [API & MCP Reference](docs/reference/api.md)
- [Deployment, Env Vars & Backups](docs/getting-started/deployment.md)
- [Engineering Backlog](backlog.md)

---

## Contributing

Contributions are welcome. Open an issue or submit a pull request.
