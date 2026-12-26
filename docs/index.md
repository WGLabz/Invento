# Invento

**Invento** is a compact, self-hosted Inventory Management System built for a home electronics lab. It tracks components, storage boxes (with A4 printable QR labels), categories, vendors, purchase orders, and projects — plus a built-in **FastMCP** server for AI assistants.

## Key Capabilities

- **Components & Stock Tracking** — live stock derived from `order_parts` minus `project_components` and `general_usage`, with semantic green / amber / red stock badges.
- **2-Click Restock & Consume** — inline `+` / `−` actions directly on `/components` without navigating through full purchase orders or project pages.
- **Zero-Navigation Quick Add** — topbar `+ Add` menu and `Ctrl+K` Command Palette create components (with images, inline category & box creation), boxes, categories, and vendors from anywhere.
- **A4 QR Label Printing** — printable sheets sized in physical inches (`/boxes/labels`), restored from the legacy Appsmith workflow (`3 × 1 in` default, `2` copies/box, `0.85 × min(W, H)` QR scaling).
- **REST API & Built-in MCP Server** — FastAPI `/api/v1/*` and streamable HTTP MCP mounted at `/mcp`.

## Screenshots

Run `python tests/e2e/capture_docs_screenshots.py` against a running stack to populate `docs/assets/screenshots/`.

- ![Dashboard](assets/screenshots/desktop_dashboard.png)
- ![Components](assets/screenshots/desktop_components.png)
- ![Print Box Labels (A4)](assets/screenshots/desktop_box_labels.png)

## Quick Start

```bash
cp .env.example .env
# Edit DATABASE_URL in .env to point to your PostgreSQL instance
docker compose -f docker/docker-compose.yml up --build
```

- UI: `http://localhost:8080`
- API Docs: `http://localhost:8000/docs`
- MCP Endpoint: `http://localhost:8000/mcp`
