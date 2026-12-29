import pytest
from fastapi.testclient import TestClient

from app.core.config import get_settings
from app.main import app


def test_mcp_initialize_endpoint_mounted_at_root(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("AUTO_MIGRATE", "false")
    get_settings.cache_clear()
    payload = {
        "jsonrpc": "2.0",
        "id": 1,
        "method": "initialize",
        "params": {
            "protocolVersion": "2024-11-05",
            "capabilities": {},
            "clientInfo": {"name": "pytest", "version": "1.0"},
        },
    }
    headers = {
        "Accept": "application/json, text/event-stream",
        "Content-Type": "application/json",
        "Host": "192.168.0.7:8000",
    }
    try:
        with TestClient(app, base_url="http://127.0.0.1:8000") as client:
            response = client.post("/mcp/", json=payload, headers=headers)
            no_slash_response = client.post(
                "/mcp", json=payload, headers=headers, follow_redirects=False
            )
    finally:
        get_settings.cache_clear()

    assert response.status_code == 200
    assert "Invento" in response.text
    assert no_slash_response.status_code == 200
    assert "Invento" in no_slash_response.text


def test_mcp_exposes_read_and_write_tools() -> None:
    from app.mcp.server import mcp

    names = {tool.name for tool in mcp._tool_manager.list_tools()}
    expected = {
        # Read
        "ping",
        "inventory_summary",
        "recent_activities",
        "list_component_usage",
        "search_components",
        "get_component",
        "list_boxes",
        "list_categories",
        "list_vendors",
        "list_projects",
        "get_project",
        "list_orders",
        "get_order",
        # Write / update
        "create_component",
        "update_component",
        "restock_component",
        "create_order",
        "update_order",
        "consume_for_project",
        "log_general_usage",
        "create_box",
        "update_box",
        "create_category",
        "update_category",
        "create_vendor",
        "update_vendor",
        "create_project",
        "update_project",
        # Delete / undo
        "delete_component",
        "remove_project_component",
        "delete_general_usage",
        "delete_order",
        "delete_project",
        "delete_box",
        "delete_category",
        "delete_vendor",
    }
    assert expected.issubset(names)


def test_mcp_tool_annotations_match_read_write_delete() -> None:
    from app.mcp.server import mcp

    tools = {tool.name: tool.annotations for tool in mcp._tool_manager.list_tools()}
    read_tools = {
        "ping",
        "inventory_summary",
        "recent_activities",
        "list_component_usage",
        "search_components",
        "get_component",
        "list_boxes",
        "list_categories",
        "list_vendors",
        "list_projects",
        "get_project",
        "list_orders",
        "get_order",
    }
    delete_tools = {
        "delete_component",
        "remove_project_component",
        "delete_general_usage",
        "delete_order",
        "delete_project",
        "delete_box",
        "delete_category",
        "delete_vendor",
    }

    for name in read_tools:
        ann = tools[name]
        assert ann is not None and ann.readOnlyHint is True and ann.destructiveHint is False, name

    for name in delete_tools:
        ann = tools[name]
        assert ann is not None and ann.readOnlyHint is False and ann.destructiveHint is True, name

    for name, ann in tools.items():
        if name not in read_tools and name not in delete_tools:
            assert ann is not None, name
            assert ann.readOnlyHint is False and ann.destructiveHint is False, name


def test_list_services_reject_invalid_filters_and_sort() -> None:
    from app.core.exceptions import BadRequestError
    from app.services import component_service, order_service, project_service

    with pytest.raises(BadRequestError, match="stock_status"):
        component_service.list_components(None, stock_status="bogus")  # type: ignore[arg-type]

    with pytest.raises(BadRequestError, match="sort_by"):
        component_service.list_components(None, sort_by="bogus")  # type: ignore[arg-type]

    with pytest.raises(BadRequestError, match="sort_by"):
        order_service.list_orders(None, sort_by="bogus")  # type: ignore[arg-type]

    with pytest.raises(BadRequestError, match="sort_by"):
        project_service.list_projects(None, sort_by="bogus")  # type: ignore[arg-type]
