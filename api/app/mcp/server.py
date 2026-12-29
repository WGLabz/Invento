from datetime import UTC, date, datetime
from decimal import Decimal

from mcp.server.fastmcp import FastMCP
from mcp.server.transport_security import TransportSecuritySettings
from mcp.types import ToolAnnotations

from app.core.config import get_settings
from app.core.database import SessionLocal
from app.core.exceptions import UnauthorizedError
from app.routers.auth import request_authenticated
from app.schemas.box import BoxCreate, BoxUpdate
from app.schemas.category import CategoryCreate, CategoryUpdate
from app.schemas.component import ComponentCreate, ComponentUpdate, GeneralUsageCreate
from app.schemas.order import OrderCreate, OrderPartCreate, OrderUpdate
from app.schemas.project import ProjectComponentAdd, ProjectCreate, ProjectUpdate
from app.schemas.vendor import VendorCreate, VendorUpdate
from app.services import (
    box_service,
    category_service,
    component_service,
    dashboard_service,
    order_service,
    project_service,
    vendor_service,
)


def _build_transport_security() -> TransportSecuritySettings:
    allowed_hosts = get_settings().mcp_allowed_host_list
    if allowed_hosts:
        return TransportSecuritySettings(
            enable_dns_rebinding_protection=True,
            allowed_hosts=allowed_hosts,
        )
    # Self-hosted LAN/Docker deployments connect via IP or reverse-proxy Host headers.
    return TransportSecuritySettings(enable_dns_rebinding_protection=False)


mcp = FastMCP(
    "Invento",
    streamable_http_path="/",
    transport_security=_build_transport_security(),
    instructions=(
        "Invento manages a home electronics lab inventory (components, storage boxes, "
        "categories, vendors, purchase orders, and projects). "
        "Always resolve IDs first using read tools (search_components, list_boxes, "
        "list_categories, list_vendors, list_projects) before calling write tools. "
        "Stock is derived from delivered/ordered parts minus project and general usage. "
        "Use restock_component to add stock, consume_for_project for project builds, "
        "and log_general_usage for non-project bench consumption."
    ),
)


def _clamp_limit(limit: int, default_max: int = 100) -> int:
    return min(max(limit, 1), default_max)


def _clamp_offset(offset: int) -> int:
    return max(offset, 0)


def _parse_date(value: str | None) -> date | None:
    return date.fromisoformat(value) if value else None


def _drop_none(fields: dict) -> dict:
    return {k: v for k, v in fields.items() if v is not None}


def _require_write_auth() -> None:
    if get_settings().auth_enabled and not request_authenticated.get():
        raise UnauthorizedError("Authentication required for write MCP tools")


_READ = ToolAnnotations(readOnlyHint=True, destructiveHint=False, openWorldHint=False)
_WRITE = ToolAnnotations(readOnlyHint=False, destructiveHint=False, openWorldHint=False)
_DELETE = ToolAnnotations(readOnlyHint=False, destructiveHint=True, openWorldHint=False)


# ---------------------------------------------------------------------------
# Read tools
# ---------------------------------------------------------------------------


@mcp.tool(annotations=_READ)
def ping() -> str:
    """Verify the Invento MCP server is reachable."""
    return "pong"


@mcp.tool(annotations=_READ)
def inventory_summary() -> dict:
    """Return high-level dashboard stats for components, boxes, orders, projects, and vendors."""
    with SessionLocal() as db:
        return dashboard_service.get_stats(db).model_dump(mode="json")


@mcp.tool(annotations=_READ)
def recent_activities(limit: int = 20) -> dict:
    """Return recent component-added and order-created dashboard activities."""
    with SessionLocal() as db:
        items = dashboard_service.get_recent_activities(db, limit=_clamp_limit(limit))
        return {"items": [i.model_dump(mode="json") for i in items]}


@mcp.tool(annotations=_READ)
def list_component_usage(
    query: str = "",
    component_id: int | None = None,
    limit: int = 25,
) -> dict:
    """Return combined project + general usage history, newest first."""
    with SessionLocal() as db:
        items = component_service.list_usage_history(
            db,
            search=query or None,
            component_id=component_id,
            limit=_clamp_limit(limit),
        )
        return {"total": len(items), "items": items}


@mcp.tool(annotations=_READ)
def search_components(
    query: str = "",
    stock_status: str = "",
    category_id: int | None = None,
    box_id: int | None = None,
    sort_by: str = "name",
    limit: int = 20,
    offset: int = 0,
) -> dict:
    """Search components by name, category, or box.

    stock_status: in_stock | low_stock | no_stock
    sort_by: name | stock_asc | stock_desc | newest
    """
    with SessionLocal() as db:
        items, total = component_service.list_components(
            db,
            search=query or None,
            stock_status=stock_status or None,
            category_id=category_id,
            box_id=box_id,
            sort_by=sort_by,
            offset=_clamp_offset(offset),
            limit=_clamp_limit(limit),
        )
        return {
            "total": total,
            "offset": _clamp_offset(offset),
            "items": [i.model_dump(mode="json") for i in items],
        }


@mcp.tool(annotations=_READ)
def get_component(component_id: int) -> dict:
    """Return component details including stock, purchases, project usage, and general usage."""
    with SessionLocal() as db:
        comp = component_service.get_component(db, component_id).model_dump(mode="json")
        purchases = [
            p.model_dump(mode="json")
            for p in component_service.list_purchase_history(db, component_id)
        ]
        projects = [
            p.model_dump(mode="json")
            for p in component_service.list_project_usage(db, component_id)
        ]
        general = [
            g.model_dump(mode="json")
            for g in component_service.list_general_usage(db, component_id)
        ]
        return {
            "component": comp,
            "purchase_history": purchases,
            "project_usage": projects,
            "general_usage": general,
        }


@mcp.tool(annotations=_READ)
def list_boxes(query: str = "", limit: int = 50, offset: int = 0) -> dict:
    """List storage boxes and component counts."""
    with SessionLocal() as db:
        items, total = box_service.list_boxes(
            db,
            search=query or None,
            offset=_clamp_offset(offset),
            limit=_clamp_limit(limit),
        )
        return {
            "total": total,
            "offset": _clamp_offset(offset),
            "items": [i.model_dump(mode="json") for i in items],
        }


@mcp.tool(annotations=_READ)
def list_categories(query: str = "", limit: int = 50, offset: int = 0) -> dict:
    """List component categories and component counts."""
    with SessionLocal() as db:
        items, total = category_service.list_categories(
            db,
            search=query or None,
            offset=_clamp_offset(offset),
            limit=_clamp_limit(limit),
        )
        return {
            "total": total,
            "offset": _clamp_offset(offset),
            "items": [i.model_dump(mode="json") for i in items],
        }


@mcp.tool(annotations=_READ)
def list_vendors(query: str = "", limit: int = 50, offset: int = 0) -> dict:
    """List vendors and order stats."""
    with SessionLocal() as db:
        items, total = vendor_service.list_vendors(
            db,
            search=query or None,
            offset=_clamp_offset(offset),
            limit=_clamp_limit(limit),
        )
        return {
            "total": total,
            "offset": _clamp_offset(offset),
            "items": [i.model_dump(mode="json") for i in items],
        }


@mcp.tool(annotations=_READ)
def list_projects(
    status: str = "",
    sort_by: str = "newest",
    limit: int = 25,
    offset: int = 0,
) -> dict:
    """List inventory projects (sort_by: newest | oldest | name)."""
    with SessionLocal() as db:
        items, total = project_service.list_projects(
            db,
            status=status or None,
            sort_by=sort_by,
            offset=_clamp_offset(offset),
            limit=_clamp_limit(limit),
        )
        return {
            "total": total,
            "offset": _clamp_offset(offset),
            "items": [i.model_dump(mode="json") for i in items],
        }


@mcp.tool(annotations=_READ)
def get_project(project_id: int) -> dict:
    """Return full project details including all consumed components."""
    with SessionLocal() as db:
        proj = project_service.get_project(db, project_id).model_dump(mode="json")
        comps = [
            c.model_dump(mode="json")
            for c in project_service.list_project_components(db, project_id)
        ]
        return {"project": proj, "components": comps}


@mcp.tool(annotations=_READ)
def list_orders(
    status: str = "",
    sort_by: str = "newest",
    limit: int = 25,
    offset: int = 0,
) -> dict:
    """List purchase orders (sort_by: newest | oldest | cost_desc | cost_asc)."""
    with SessionLocal() as db:
        items, total = order_service.list_orders(
            db,
            status=status or None,
            sort_by=sort_by,
            offset=_clamp_offset(offset),
            limit=_clamp_limit(limit),
        )
        return {
            "total": total,
            "offset": _clamp_offset(offset),
            "items": [i.model_dump(mode="json") for i in items],
        }


@mcp.tool(annotations=_READ)
def get_order(order_id: int) -> dict:
    """Return full purchase order details including line items."""
    with SessionLocal() as db:
        return order_service.get_order(db, order_id).model_dump(mode="json")


# ---------------------------------------------------------------------------
# Write / update tools
# ---------------------------------------------------------------------------


@mcp.tool(annotations=_WRITE)
def create_component(
    name: str,
    category_id: int | None = None,
    box_id: int | None = None,
    description: str = "",
    min_stock_level: int = 1,
) -> dict:
    """Create a new electronic component in inventory."""
    _require_write_auth()
    with SessionLocal() as db:
        payload = ComponentCreate(
            name=name,
            category_id=category_id,
            box_id=box_id,
            description=description or None,
            min_stock_level=min_stock_level,
        )
        return component_service.create_component(db, payload).model_dump(mode="json")


@mcp.tool(annotations=_WRITE)
def update_component(
    component_id: int,
    name: str | None = None,
    category_id: int | None = None,
    box_id: int | None = None,
    description: str | None = None,
    min_stock_level: int | None = None,
) -> dict:
    """Update an existing component's metadata or storage box location."""
    _require_write_auth()
    fields = _drop_none(
        {
            "name": name,
            "category_id": category_id,
            "box_id": box_id,
            "description": description,
            "min_stock_level": min_stock_level,
        }
    )
    with SessionLocal() as db:
        return component_service.update_component(
            db, component_id, ComponentUpdate(**fields)
        ).model_dump(mode="json")


@mcp.tool(annotations=_WRITE)
def restock_component(
    component_id: int,
    quantity: int,
    unit_cost: float = 0.0,
    vendor_id: int | None = None,
) -> dict:
    """Quickly add stock to a component by recording a delivered order line."""
    _require_write_auth()
    with SessionLocal() as db:
        payload = OrderCreate(
            vendor_id=vendor_id,
            order_date=datetime.now(UTC).date(),
            status="Delivered",
            parts=[
                OrderPartCreate(
                    component_id=component_id,
                    quantity_ordered=quantity,
                    unit_cost=Decimal(str(unit_cost)),
                )
            ],
        )
        return order_service.create_order(db, payload).model_dump(mode="json")


@mcp.tool(annotations=_WRITE)
def create_order(
    parts: list[dict],
    vendor_id: int | None = None,
    order_date: str | None = None,
    delivery_date: str | None = None,
    status: str = "Pending",
) -> dict:
    """Create a multi-item purchase order.

    Each entry in parts: {"component_id": int, "quantity_ordered": int,
    "unit_cost": float (optional), "url": str (optional)}.
    Dates use YYYY-MM-DD format.
    """
    _require_write_auth()
    parsed_parts = [
        OrderPartCreate(
            component_id=p["component_id"],
            quantity_ordered=p["quantity_ordered"],
            unit_cost=Decimal(str(p.get("unit_cost", 0))),
            url=p.get("url"),
        )
        for p in parts
    ]
    with SessionLocal() as db:
        payload = OrderCreate(
            vendor_id=vendor_id,
            order_date=_parse_date(order_date) or datetime.now(UTC).date(),
            delivery_date=_parse_date(delivery_date),
            status=status,
            parts=parsed_parts,
        )
        return order_service.create_order(db, payload).model_dump(mode="json")


@mcp.tool(annotations=_WRITE)
def update_order(
    order_id: int,
    status: str | None = None,
    delivery_date: str | None = None,
    vendor_id: int | None = None,
) -> dict:
    """Update an order's status (e.g. Pending -> Delivered), delivery_date, or vendor."""
    _require_write_auth()
    fields = _drop_none(
        {
            "status": status,
            "delivery_date": _parse_date(delivery_date),
            "vendor_id": vendor_id,
        }
    )
    with SessionLocal() as db:
        return order_service.update_order(db, order_id, OrderUpdate(**fields)).model_dump(
            mode="json"
        )


@mcp.tool(annotations=_WRITE)
def consume_for_project(project_id: int, component_id: int, quantity: int) -> dict:
    """Consume component quantity for a specific project."""
    _require_write_auth()
    with SessionLocal() as db:
        payload = ProjectComponentAdd(component_id=component_id, quantity_used=quantity)
        return project_service.add_project_component(db, project_id, payload).model_dump(
            mode="json"
        )


@mcp.tool(annotations=_WRITE)
def log_general_usage(component_id: int, quantity: int, purpose: str = "") -> dict:
    """Log non-project component consumption (general lab usage)."""
    _require_write_auth()
    with SessionLocal() as db:
        payload = GeneralUsageCreate(quantity_used=quantity, purpose=purpose or None)
        return component_service.add_general_usage(db, component_id, payload).model_dump(
            mode="json"
        )


@mcp.tool(annotations=_WRITE)
def create_box(
    box_label: str,
    box_code: str | None = None,
    box_size: str | None = None,
) -> dict:
    """Create a new storage box / container."""
    _require_write_auth()
    with SessionLocal() as db:
        payload = BoxCreate(box_label=box_label, box_code=box_code, box_size=box_size)
        return box_service.create_box(db, payload).model_dump(mode="json")


@mcp.tool(annotations=_WRITE)
def update_box(
    box_id: int,
    box_label: str | None = None,
    box_code: str | None = None,
    box_size: str | None = None,
) -> dict:
    """Update an existing storage box's label, code, or size."""
    _require_write_auth()
    fields = _drop_none(
        {"box_label": box_label, "box_code": box_code, "box_size": box_size}
    )
    with SessionLocal() as db:
        return box_service.update_box(db, box_id, BoxUpdate(**fields)).model_dump(mode="json")


@mcp.tool(annotations=_WRITE)
def create_category(category_name: str) -> dict:
    """Create a new component category."""
    _require_write_auth()
    with SessionLocal() as db:
        return category_service.create_category(
            db, CategoryCreate(category_name=category_name)
        ).model_dump(mode="json")


@mcp.tool(annotations=_WRITE)
def update_category(category_id: int, category_name: str) -> dict:
    """Rename an existing component category."""
    _require_write_auth()
    with SessionLocal() as db:
        return category_service.update_category(
            db, category_id, CategoryUpdate(category_name=category_name)
        ).model_dump(mode="json")


@mcp.tool(annotations=_WRITE)
def create_vendor(
    vendor_name: str,
    website: str | None = None,
    contact_email: str | None = None,
    phone_number: str | None = None,
) -> dict:
    """Create a new vendor / supplier."""
    _require_write_auth()
    with SessionLocal() as db:
        payload = VendorCreate(
            vendor_name=vendor_name,
            website=website,
            contact_email=contact_email,
            phone_number=phone_number,
        )
        return vendor_service.create_vendor(db, payload).model_dump(mode="json")


@mcp.tool(annotations=_WRITE)
def update_vendor(
    vendor_id: int,
    vendor_name: str | None = None,
    website: str | None = None,
    contact_email: str | None = None,
    phone_number: str | None = None,
) -> dict:
    """Update an existing vendor's contact details."""
    _require_write_auth()
    fields = _drop_none(
        {
            "vendor_name": vendor_name,
            "website": website,
            "contact_email": contact_email,
            "phone_number": phone_number,
        }
    )
    with SessionLocal() as db:
        return vendor_service.update_vendor(db, vendor_id, VendorUpdate(**fields)).model_dump(
            mode="json"
        )


@mcp.tool(annotations=_WRITE)
def create_project(
    project_name: str,
    description: str | None = None,
    status: str = "CREATED",
    is_yt_project: bool = False,
    git_repository: str | None = None,
) -> dict:
    """Create a new lab project."""
    _require_write_auth()
    with SessionLocal() as db:
        payload = ProjectCreate(
            project_name=project_name,
            description=description,
            status=status,
            is_yt_project=is_yt_project,
            git_repository=git_repository,
        )
        return project_service.create_project(db, payload).model_dump(mode="json")


@mcp.tool(annotations=_WRITE)
def update_project(
    project_id: int,
    project_name: str | None = None,
    description: str | None = None,
    status: str | None = None,
    start_date: str | None = None,
    end_date: str | None = None,
    is_yt_project: bool | None = None,
    git_repository: str | None = None,
) -> dict:
    """Update a project's metadata, status, or dates (YYYY-MM-DD)."""
    _require_write_auth()
    fields = _drop_none(
        {
            "project_name": project_name,
            "description": description,
            "status": status,
            "start_date": _parse_date(start_date),
            "end_date": _parse_date(end_date),
            "is_yt_project": is_yt_project,
            "git_repository": git_repository,
        }
    )
    with SessionLocal() as db:
        return project_service.update_project(
            db, project_id, ProjectUpdate(**fields)
        ).model_dump(mode="json")


# ---------------------------------------------------------------------------
# Delete / undo tools
# ---------------------------------------------------------------------------


@mcp.tool(annotations=_DELETE)
def delete_component(component_id: int) -> dict:
    """Delete a component (fails if referenced by orders, projects, or usage)."""
    _require_write_auth()
    with SessionLocal() as db:
        component_service.delete_component(db, component_id)
        return {"deleted": True, "component_id": component_id}


@mcp.tool(annotations=_DELETE)
def remove_project_component(project_id: int, component_id: int) -> dict:
    """Remove a component consumption entry from a project."""
    _require_write_auth()
    with SessionLocal() as db:
        project_service.delete_project_component(db, project_id, component_id)
        return {"deleted": True, "project_id": project_id, "component_id": component_id}


@mcp.tool(annotations=_DELETE)
def delete_general_usage(component_id: int, usage_id: int) -> dict:
    """Delete a general (non-project) usage log entry."""
    _require_write_auth()
    with SessionLocal() as db:
        component_service.delete_general_usage(db, component_id, usage_id)
        return {"deleted": True, "component_id": component_id, "usage_id": usage_id}


@mcp.tool(annotations=_DELETE)
def delete_order(order_id: int) -> dict:
    """Delete a purchase order and its line items."""
    _require_write_auth()
    with SessionLocal() as db:
        order_service.delete_order(db, order_id)
        return {"deleted": True, "order_id": order_id}


@mcp.tool(annotations=_DELETE)
def delete_project(project_id: int) -> dict:
    """Delete a project."""
    _require_write_auth()
    with SessionLocal() as db:
        project_service.delete_project(db, project_id)
        return {"deleted": True, "project_id": project_id}


@mcp.tool(annotations=_DELETE)
def delete_box(box_id: int) -> dict:
    """Delete a storage box (fails if it still has assigned components)."""
    _require_write_auth()
    with SessionLocal() as db:
        box_service.delete_box(db, box_id)
        return {"deleted": True, "box_id": box_id}


@mcp.tool(annotations=_DELETE)
def delete_category(category_id: int) -> dict:
    """Delete a category (fails if it still has assigned components)."""
    _require_write_auth()
    with SessionLocal() as db:
        category_service.delete_category(db, category_id)
        return {"deleted": True, "category_id": category_id}


@mcp.tool(annotations=_DELETE)
def delete_vendor(vendor_id: int) -> dict:
    """Delete a vendor (fails if it has existing orders)."""
    _require_write_auth()
    with SessionLocal() as db:
        vendor_service.delete_vendor(db, vendor_id)
        return {"deleted": True, "vendor_id": vendor_id}
