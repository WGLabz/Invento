from datetime import UTC, datetime
from decimal import Decimal

from mcp.server.fastmcp import FastMCP

from app.core.database import SessionLocal
from app.schemas.box import BoxCreate
from app.schemas.category import CategoryCreate
from app.schemas.component import ComponentCreate, ComponentUpdate, GeneralUsageCreate
from app.schemas.order import OrderCreate, OrderPartCreate
from app.schemas.project import ProjectComponentAdd, ProjectCreate
from app.schemas.vendor import VendorCreate
from app.services import (
    box_service,
    category_service,
    component_service,
    dashboard_service,
    order_service,
    project_service,
    vendor_service,
)

mcp = FastMCP(
    "Invento",
    streamable_http_path="/",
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


# ---------------------------------------------------------------------------
# Read tools
# ---------------------------------------------------------------------------


@mcp.tool()
def ping() -> str:
    """Verify the Invento MCP server is reachable."""
    return "pong"


@mcp.tool()
def inventory_summary() -> dict:
    """Return high-level dashboard stats for components, boxes, orders, projects, and vendors."""
    with SessionLocal() as db:
        return dashboard_service.get_stats(db).model_dump(mode="json")


@mcp.tool()
def search_components(query: str = "", stock_status: str = "", limit: int = 20) -> dict:
    """Search components by name, category, or box (stock_status: in_stock|low_stock|no_stock)."""
    with SessionLocal() as db:
        items, total = component_service.list_components(
            db,
            search=query or None,
            stock_status=stock_status or None,
            offset=0,
            limit=_clamp_limit(limit),
        )
        return {"total": total, "items": [i.model_dump(mode="json") for i in items]}


@mcp.tool()
def get_component(component_id: int) -> dict:
    """Return full component details including stock count, purchase history, and project usage."""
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
        return {"component": comp, "purchase_history": purchases, "project_usage": projects}


@mcp.tool()
def list_boxes(query: str = "", limit: int = 50) -> dict:
    """List storage boxes and component counts."""
    with SessionLocal() as db:
        items, total = box_service.list_boxes(
            db, search=query or None, offset=0, limit=_clamp_limit(limit)
        )
        return {"total": total, "items": [i.model_dump(mode="json") for i in items]}


@mcp.tool()
def list_categories(query: str = "", limit: int = 50) -> dict:
    """List component categories and component counts."""
    with SessionLocal() as db:
        items, total = category_service.list_categories(
            db, search=query or None, offset=0, limit=_clamp_limit(limit)
        )
        return {"total": total, "items": [i.model_dump(mode="json") for i in items]}


@mcp.tool()
def list_vendors(query: str = "", limit: int = 50) -> dict:
    """List vendors and order stats."""
    with SessionLocal() as db:
        items, total = vendor_service.list_vendors(
            db, search=query or None, offset=0, limit=_clamp_limit(limit)
        )
        return {"total": total, "items": [i.model_dump(mode="json") for i in items]}


@mcp.tool()
def list_projects(status: str = "", limit: int = 25) -> dict:
    """List inventory projects, optionally filtered by status."""
    with SessionLocal() as db:
        items, total = project_service.list_projects(
            db, status=status or None, offset=0, limit=_clamp_limit(limit)
        )
        return {"total": total, "items": [i.model_dump(mode="json") for i in items]}


@mcp.tool()
def get_project(project_id: int) -> dict:
    """Return full project details including all consumed components."""
    with SessionLocal() as db:
        proj = project_service.get_project(db, project_id).model_dump(mode="json")
        comps = [
            c.model_dump(mode="json")
            for c in project_service.list_project_components(db, project_id)
        ]
        return {"project": proj, "components": comps}


@mcp.tool()
def list_orders(status: str = "", limit: int = 25) -> dict:
    """List purchase orders, optionally filtered by status."""
    with SessionLocal() as db:
        items, total = order_service.list_orders(
            db, status=status or None, offset=0, limit=_clamp_limit(limit)
        )
        return {"total": total, "items": [i.model_dump(mode="json") for i in items]}


@mcp.tool()
def get_order(order_id: int) -> dict:
    """Return full purchase order details including line items."""
    with SessionLocal() as db:
        return order_service.get_order(db, order_id).model_dump(mode="json")


# ---------------------------------------------------------------------------
# Write tools
# ---------------------------------------------------------------------------


@mcp.tool()
def create_component(
    name: str,
    category_id: int | None = None,
    box_id: int | None = None,
    description: str = "",
) -> dict:
    """Create a new electronic component in inventory."""
    with SessionLocal() as db:
        payload = ComponentCreate(
            name=name,
            category_id=category_id,
            box_id=box_id,
            description=description or None,
        )
        return component_service.create_component(db, payload).model_dump(mode="json")


@mcp.tool()
def update_component(
    component_id: int,
    name: str | None = None,
    category_id: int | None = None,
    box_id: int | None = None,
    description: str | None = None,
) -> dict:
    """Update an existing component's metadata or storage box location."""
    fields: dict = {}
    if name is not None:
        fields["name"] = name
    if category_id is not None:
        fields["category_id"] = category_id
    if box_id is not None:
        fields["box_id"] = box_id
    if description is not None:
        fields["description"] = description
    with SessionLocal() as db:
        return component_service.update_component(
            db, component_id, ComponentUpdate(**fields)
        ).model_dump(mode="json")


@mcp.tool()
def restock_component(
    component_id: int,
    quantity: int,
    unit_cost: float = 0.0,
    vendor_id: int | None = None,
) -> dict:
    """Quickly add stock to a component by recording a delivered order line."""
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


@mcp.tool()
def consume_for_project(project_id: int, component_id: int, quantity: int) -> dict:
    """Consume component quantity for a specific project."""
    with SessionLocal() as db:
        payload = ProjectComponentAdd(component_id=component_id, quantity_used=quantity)
        return project_service.add_project_component(db, project_id, payload).model_dump(
            mode="json"
        )


@mcp.tool()
def log_general_usage(component_id: int, quantity: int, purpose: str = "") -> dict:
    """Log non-project component consumption (general lab usage)."""
    with SessionLocal() as db:
        payload = GeneralUsageCreate(quantity_used=quantity, purpose=purpose or None)
        return component_service.add_general_usage(db, component_id, payload).model_dump(
            mode="json"
        )


@mcp.tool()
def create_box(
    box_label: str,
    box_code: str | None = None,
    box_size: str | None = None,
) -> dict:
    """Create a new storage box / container."""
    with SessionLocal() as db:
        payload = BoxCreate(box_label=box_label, box_code=box_code, box_size=box_size)
        return box_service.create_box(db, payload).model_dump(mode="json")


@mcp.tool()
def create_category(category_name: str) -> dict:
    """Create a new component category."""
    with SessionLocal() as db:
        return category_service.create_category(
            db, CategoryCreate(category_name=category_name)
        ).model_dump(mode="json")


@mcp.tool()
def create_vendor(
    vendor_name: str,
    website: str | None = None,
    contact_email: str | None = None,
    phone_number: str | None = None,
) -> dict:
    """Create a new vendor / supplier."""
    with SessionLocal() as db:
        payload = VendorCreate(
            vendor_name=vendor_name,
            website=website,
            contact_email=contact_email,
            phone_number=phone_number,
        )
        return vendor_service.create_vendor(db, payload).model_dump(mode="json")


@mcp.tool()
def create_project(
    project_name: str,
    description: str | None = None,
    status: str = "CREATED",
    is_yt_project: bool = False,
    git_repository: str | None = None,
) -> dict:
    """Create a new lab project."""
    with SessionLocal() as db:
        payload = ProjectCreate(
            project_name=project_name,
            description=description,
            status=status,
            is_yt_project=is_yt_project,
            git_repository=git_repository,
        )
        return project_service.create_project(db, payload).model_dump(mode="json")
