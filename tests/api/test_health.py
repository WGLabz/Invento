from fastapi.testclient import TestClient

from app.core.database import get_db
from app.main import app


class _DummyResult:
    def scalar(self) -> int:
        return 1


class _DummySession:
    def execute(self, _stmt) -> _DummyResult:
        return _DummyResult()


def test_health_ok() -> None:
    def override_get_db():
        yield _DummySession()

    app.dependency_overrides[get_db] = override_get_db
    try:
        client = TestClient(app)
        response = client.get("/api/v1/health")
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 200
    assert response.json() == {"status": "ok", "database": "connected"}
