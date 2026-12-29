from fastapi.testclient import TestClient

from app.core.database import get_db
from app.main import app


class _NotFoundSession:
    def get(self, _model, _pk):
        return None

    def scalar(self, _stmt):
        return None

    def execute(self, _stmt):
        class _Empty:
            def first(self):
                return None

            def all(self):
                return []

        return _Empty()


def _client_with_fake_db() -> TestClient:
    def override_get_db():
        yield _NotFoundSession()

    app.dependency_overrides[get_db] = override_get_db
    return TestClient(app)


def test_component_not_found_returns_404() -> None:
    client = _client_with_fake_db()
    try:
        res = client.get("/api/v1/components/999999")
    finally:
        app.dependency_overrides.clear()
    assert res.status_code == 404


def test_box_not_found_on_delete_returns_404() -> None:
    client = _client_with_fake_db()
    try:
        res = client.delete("/api/v1/boxes/999999")
    finally:
        app.dependency_overrides.clear()
    assert res.status_code == 404


def test_order_validation_rejects_missing_order_date() -> None:
    client = _client_with_fake_db()
    try:
        res = client.post("/api/v1/orders", json={"status": "Pending", "parts": []})
    finally:
        app.dependency_overrides.clear()
    assert res.status_code == 422


def test_pagination_rejects_page_size_over_200() -> None:
    client = _client_with_fake_db()
    try:
        res = client.get("/api/v1/components?page_size=500")
    finally:
        app.dependency_overrides.clear()
    assert res.status_code == 422


def test_image_path_traversal_rejected() -> None:
    client = _client_with_fake_db()
    try:
        res = client.get("/api/v1/images/..%2Fsecret.txt")
    finally:
        app.dependency_overrides.clear()
    assert res.status_code in (400, 404)


def test_order_list_rejects_invalid_status() -> None:
    client = _client_with_fake_db()
    try:
        res = client.get("/api/v1/orders?status=bogus")
    finally:
        app.dependency_overrides.clear()
    assert res.status_code == 400


def test_order_list_accepts_case_insensitive_status() -> None:
    client = _client_with_fake_db()
    try:
        res = client.get("/api/v1/orders?status=pending")
    finally:
        app.dependency_overrides.clear()
    assert res.status_code == 200


def test_component_rejects_negative_min_stock_level() -> None:
    client = _client_with_fake_db()
    try:
        res = client.post("/api/v1/components", json={"name": "Resistor", "min_stock_level": -1})
    finally:
        app.dependency_overrides.clear()
    assert res.status_code == 422


def test_component_to_out_low_stock_uses_min_stock_level() -> None:
    from app.models.component import Component
    from app.services.component_service import _to_out

    comp = Component(component_id=1, name="Cap", min_stock_level=3)
    assert _to_out(comp, None, None, None, 0, 0, 0).status == "No Stock"
    assert _to_out(comp, None, None, None, 3, 0, 0).status == "Low Stock"
    assert _to_out(comp, None, None, None, 4, 0, 0).status == "In Stock"

    default_comp = Component(component_id=2, name="IC")
    assert _to_out(default_comp, None, None, None, 1, 0, 0).min_stock_level == 1
    assert _to_out(default_comp, None, None, None, 1, 0, 0).status == "Low Stock"
    assert _to_out(default_comp, None, None, None, 2, 0, 0).status == "In Stock"
