# API & MCP Reference

All REST endpoints are prefixed with `/api/v1/`. When `INVENTO_API_KEY` is configured, send either `X-API-Key: <key>` or `Authorization: Bearer <key>`. Health endpoints remain public for probes.

## Health

| Endpoint | Description |
| --- | --- |
| `GET /api/v1/health/live` | DB-free process liveness probe |
| `GET /api/v1/health/ready` | Checks PostgreSQL (`SELECT 1`) and writable `data/uploads` |
| `GET /api/v1/health` | Alias of `/health/ready` |

## Core Resources

- **Components** (`/components`): list (paginated, search, `stock_status`), `/gist`, CRUD, `/{id}/general-usage` (`GET`/`POST`/`DELETE /{usage_id}`), `/{id}/purchase-history`, `/{id}/project-usage`.
- **Boxes** (`/boxes`): list, `/meta`, `/next-id`, `GET/PATCH/DELETE /{box_id}`, `POST /boxes`.
- **Categories** (`/categories`): list, `/meta`, CRUD (case-insensitive uniqueness, 409 on in-use delete).
- **Vendors** (`/vendors`): list, `/meta`, CRUD (409 on delete with existing orders).
- **Orders** (`/orders`): list, `/meta`, CRUD (validates `vendor_id` and `component_id`).
- **Projects** (`/projects`): list, `/meta`, CRUD, `/{id}/components` (`GET`/`POST`/`PATCH /{cid}`/`DELETE /{cid}`), `/{id}/video`, `/{id}/video/timeline`, `/videos/{video_id}/status`.
- **Dashboard** (`/dashboard`): `/stats`, `/top-components` (includes both general + project usage), `/categories`, `/trend`, `/activities`.
- **Images** (`/images`): `/components/{id}`, `/boxes/{id}`, `/vendors/{id}` (ETag + `Cache-Control` + SVG sandbox CSP + `nosniff`).

## Built-in MCP Tools (`/mcp`)

**Read tools:** `ping`, `inventory_summary`, `search_components(query, stock_status, limit)`, `get_component(component_id)`, `list_boxes(query, limit)`, `list_categories(query, limit)`, `list_vendors(query, limit)`, `list_projects(status, limit)`, `get_project(project_id)`, `list_orders(status, limit)`, `get_order(order_id)`.

**Write tools:** `create_component`, `update_component`, `restock_component`, `consume_for_project`, `log_general_usage`, `create_box`, `create_category`, `create_vendor`, `create_project`.
