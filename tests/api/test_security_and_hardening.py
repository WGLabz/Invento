import base64

import pytest
from fastapi.testclient import TestClient

from app.core.config import get_settings
from app.core.database import get_db
from app.core.exceptions import BadRequestError
from app.main import app, create_app
from app.models import Component
from app.utils.files import decode_base64_optional, escape_like


class _StubResult:
    def scalar(self):
        return 1

    def first(self):
        return None

    def all(self):
        return []


class _StubSession:
    def __init__(self, obj=None):
        self._obj = obj

    def get(self, _model, _pk):
        return self._obj

    def scalar(self, _stmt):
        return None

    def execute(self, _stmt):
        return _StubResult()


def test_liveness_endpoint_is_db_free() -> None:
    client = TestClient(app)
    res = client.get("/api/v1/health/live")
    assert res.status_code == 200
    assert res.json()["status"] == "ok"
    assert "x-request-id" in res.headers
    assert res.headers.get("x-content-type-options") == "nosniff"


def test_svg_image_served_with_sandbox_csp_and_etag() -> None:
    comp = Component(
        component_id=1,
        name="SVG Test",
        image_type="svg",
        image_content=b"<svg xmlns='http://www.w3.org/2000/svg'></svg>",
    )

    def override_get_db():
        yield _StubSession(comp)

    app.dependency_overrides[get_db] = override_get_db
    try:
        client = TestClient(app)
        res = client.get("/api/v1/images/components/1")
        assert res.status_code == 200
        assert res.headers.get("content-security-policy") == "sandbox; default-src 'none'"
        assert res.headers.get("content-disposition") == "attachment"
        assert res.headers.get("x-content-type-options") == "nosniff"
        etag = res.headers.get("etag")
        assert etag
        res_304 = client.get("/api/v1/images/components/1", headers={"If-None-Match": etag})
        assert res_304.status_code == 304
    finally:
        app.dependency_overrides.clear()


def test_decode_base64_rejects_oversized_payload() -> None:
    oversized = base64.b64encode(b"x" * (get_settings().max_upload_bytes + 1)).decode()
    with pytest.raises(BadRequestError):
        decode_base64_optional(oversized)


def test_escape_like_neutralizes_wildcards() -> None:
    assert escape_like("100%_test\\x") == "100\\%\\_test\\\\x"


def test_api_key_enforced_when_configured(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("INVENTO_API_KEY", "super-secret-key")
    monkeypatch.setenv("AUTH_REQUIRE_READ", "true")
    get_settings.cache_clear()
    try:
        secured_app = create_app()
        secured_app.dependency_overrides[get_db] = lambda: (yield _StubSession())
        client = TestClient(secured_app)

        # Public liveness still open
        assert client.get("/api/v1/health/live").status_code == 200
        # Missing/wrong key blocked
        assert client.get("/api/v1/components").status_code == 401
        assert (
            client.get("/api/v1/components", headers={"X-API-Key": "wrong"}).status_code == 401
        )
        # Valid key allowed (stub DB returns 0 items)
        res = client.get("/api/v1/components", headers={"X-API-Key": "super-secret-key"})
        assert res.status_code == 200
    finally:
        get_settings.cache_clear()


def test_read_open_write_guarded_default(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("INVENTO_API_KEY", "super-secret-key")
    monkeypatch.setenv("AUTH_REQUIRE_READ", "false")
    get_settings.cache_clear()
    try:
        app_ro = create_app()
        app_ro.dependency_overrides[get_db] = lambda: (yield _StubSession())
        client = TestClient(app_ro)

        # Read allowed without credentials
        assert client.get("/api/v1/components").status_code == 200
        # Write blocked without credentials
        assert client.post("/api/v1/components", json={"name": "Resistor"}).status_code == 401
        # Auth status exposes auth_require_read and live version
        st = client.get("/api/v1/auth/status").json()
        assert st["auth_require_read"] is False
        assert st["version"] == "0.2.3"
    finally:
        get_settings.cache_clear()


def test_mcp_write_tool_guarded_fail_closed(monkeypatch: pytest.MonkeyPatch) -> None:
    from app.core.exceptions import UnauthorizedError
    from app.mcp import server as mcp_server
    from app.routers.auth import request_authenticated

    monkeypatch.setenv("INVENTO_API_KEY", "super-secret-key")
    get_settings.cache_clear()
    try:
        # Default contextvar value is False -> write tool denied
        with pytest.raises(UnauthorizedError):
            mcp_server.create_category("Capacitors")

        token = request_authenticated.set(False)
        try:
            with pytest.raises(UnauthorizedError):
                mcp_server.delete_component(1)
        finally:
            request_authenticated.reset(token)

        # Read tool ping stays open
        assert mcp_server.ping() == "pong"
    finally:
        get_settings.cache_clear()


def test_env_password_login_cookie_and_logout(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("INVENTO_USERNAME", "admin")
    monkeypatch.setenv("INVENTO_PASSWORD", "lab-pass-123")
    monkeypatch.setenv("INVENTO_AUTH_SECRET", "test-secret-key")
    monkeypatch.setenv("APP_ENV", "production")
    monkeypatch.setenv("DEBUG", "false")
    monkeypatch.setenv("AUTH_REQUIRE_READ", "true")
    get_settings.cache_clear()
    try:
        secured_app = create_app()
        secured_app.dependency_overrides[get_db] = lambda: (yield _StubSession())
        client = TestClient(secured_app)

        # Unauthenticated status reports auth enabled
        st = client.get("/api/v1/auth/status").json()
        assert st["auth_enabled"] is True
        assert st["password_auth_enabled"] is True
        assert st["authenticated"] is False

        # Protected endpoint blocked
        assert client.get("/api/v1/components").status_code == 401

        # Wrong password rejected
        assert (
            client.post(
                "/api/v1/auth/login", json={"username": "admin", "password": "wrong"}
            ).status_code
            == 401
        )

        # Valid HTTP login sets HttpOnly cookie WITHOUT Secure flag (works on LAN HTTP)
        login_res = client.post(
            "/api/v1/auth/login", json={"username": "admin", "password": "lab-pass-123"}
        )
        assert login_res.status_code == 200
        set_cookie = login_res.headers.get("set-cookie", "").lower()
        assert "httponly" in set_cookie
        assert "; secure" not in set_cookie
        assert client.get("/api/v1/components").status_code == 200

        # HTTPS via proxy sets Secure flag (handles comma-separated X-Forwarded-Proto)
        https_res = client.post(
            "/api/v1/auth/login",
            json={"username": "admin", "password": "lab-pass-123"},
            headers={"X-Forwarded-Proto": "https,http"},
        )
        assert https_res.status_code == 200
        assert "secure" in https_res.headers.get("set-cookie", "").lower()

        # Logout clears cookie
        assert client.post("/api/v1/auth/logout").status_code == 200
        assert client.get("/api/v1/components").status_code == 401
    finally:
        get_settings.cache_clear()


def test_rate_limit_returns_429(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("RATE_LIMIT_PER_MINUTE", "2")
    get_settings.cache_clear()
    try:
        limited_app = create_app()
        limited_app.dependency_overrides[get_db] = lambda: (yield _StubSession())
        client = TestClient(limited_app)

        assert client.get("/api/v1/components").status_code == 200
        assert client.get("/api/v1/components").status_code == 200
        res = client.get("/api/v1/components")
        assert res.status_code == 429
        assert res.headers.get("retry-after") == "60"
        # Liveness probe stays exempt
        assert client.get("/api/v1/health/live").status_code == 200
    finally:
        get_settings.cache_clear()


def test_monolith_spa_serving_and_api_404(tmp_path, monkeypatch: pytest.MonkeyPatch) -> None:
    index = tmp_path / "index.html"
    index.write_text("<html><body>Invento SPA</body></html>", encoding="utf-8")
    monkeypatch.setenv("STATIC_DIR", str(tmp_path))
    get_settings.cache_clear()
    try:
        mono_app = create_app()
        client = TestClient(mono_app)
        res = client.get("/components/123")
        assert res.status_code == 200
        assert "Invento SPA" in res.text
        # Unknown API route still returns 404, not index.html
        assert client.get("/api/v1/does-not-exist").status_code == 404
    finally:
        get_settings.cache_clear()
