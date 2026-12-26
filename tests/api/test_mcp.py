from fastapi.testclient import TestClient

from app.main import app


def test_mcp_initialize_endpoint_mounted_at_root() -> None:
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
    with TestClient(app, base_url="http://127.0.0.1:8000") as client:
        response = client.post("/mcp/", json=payload, headers=headers)

    assert response.status_code == 200
    assert "Invento" in response.text
