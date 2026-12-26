from mcp.server.fastmcp import FastMCP

from app.core.database import SessionLocal
from app.services import (
    box_service,
    component_service,
    dashboard_service,
    order_service,
    project_service,
)

mcp = FastMCP("Invento", streamable_http_path="/")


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
def search_components(query: str = "", limit: int = 20) -> dict:
    """Search inventory components by name, category, or box label."""
    with SessionLocal() as db:
        items, total = component_service.list_components(
            db, search=query or None, offset=0, limit=min(max(limit, 1), 100)
        )
        return {"total": total, "items": [i.model_dump(mode="json") for i in items]}


@mcp.tool()
def list_boxes(query: str = "", limit: int = 50) -> dict:
    """List storage boxes and component counts."""
    with SessionLocal() as db:
        items, total = box_service.list_boxes(
            db, search=query or None, offset=0, limit=min(max(limit, 1), 100)
        )
        return {"total": total, "items": [i.model_dump(mode="json") for i in items]}


@mcp.tool()
def list_projects(status: str = "", limit: int = 25) -> dict:
    """List inventory projects, optionally filtered by status."""
    with SessionLocal() as db:
        items, total = project_service.list_projects(
            db, status=status or None, offset=0, limit=min(max(limit, 1), 100)
        )
        return {"total": total, "items": [i.model_dump(mode="json") for i in items]}


@mcp.tool()
def list_orders(status: str = "", limit: int = 25) -> dict:
    """List purchase orders, optionally filtered by status."""
    with SessionLocal() as db:
        items, total = order_service.list_orders(
            db, status=status or None, offset=0, limit=min(max(limit, 1), 100)
        )
        return {"total": total, "items": [i.model_dump(mode="json") for i in items]}
