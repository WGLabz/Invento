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
    }
    try:
        with TestClient(app, base_url="http://127.0.0.1:8000") as client:
            response = client.post("/mcp/", json=payload, headers=headers)
    finally:
        get_settings.cache_clear()

    assert response.status_code == 200
    assert "Invento" in response.text


def test_mcp_exposes_read_and_write_tools() -> None:
    from app.mcp.server import mcp

    names = {tool.name for tool in mcp._tool_manager.list_tools()}
    expected = {
        "ping",
        "inventory_summary",
        "search_components",
        "get_component",
        "list_boxes",
        "list_categories",
        "list_vendors",
        "list_projects",
        "get_project",
        "list_orders",
        "get_order",
        "create_component",
        "update_component",
        "restock_component",
        "consume_for_project",
        "log_general_usage",
        "create_box",
        "create_category",
        "create_vendor",
        "create_project",
    }
    assert expected.issubset(names)
