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

**36 tools** exposed at `/mcp` (both `/mcp` and `/mcp/` work without redirect).

**Read tools (13):** `ping`, `inventory_summary`, `recent_activities(limit)`, `list_component_usage(query, component_id, limit)`, `search_components(query, stock_status, category_id, box_id, sort_by, limit, offset)`, `get_component(component_id)` *(includes `purchase_history`, `project_usage`, `general_usage`)*, `list_boxes(query, limit, offset)`, `list_categories(query, limit, offset)`, `list_vendors(query, limit, offset)`, `list_projects(status, sort_by, limit, offset)`, `get_project(project_id)`, `list_orders(status, sort_by, limit, offset)`, `get_order(order_id)`.

**Write / update tools (15):** `create_component`, `update_component`, `restock_component`, `create_order`, `update_order`, `consume_for_project`, `log_general_usage`, `create_box`, `update_box`, `create_category`, `update_category`, `create_vendor`, `update_vendor`, `create_project`, `update_project`.

**Delete / undo tools (8):** `delete_component`, `remove_project_component`, `delete_general_usage`, `delete_order`, `delete_project`, `delete_box`, `delete_category`, `delete_vendor`.
