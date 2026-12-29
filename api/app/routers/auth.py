import base64
import hashlib
import hmac
import json
import time
from contextvars import ContextVar

from fastapi import APIRouter, Request, Response
from pydantic import BaseModel

from app.core.config import APP_VERSION, get_settings
from app.core.exceptions import UnauthorizedError

router = APIRouter(prefix="/auth", tags=["auth"])

SESSION_COOKIE = "invento_session"
SESSION_TTL_SECONDS = 7 * 24 * 3600

# Fail-closed context flag propagated into MCP tool handlers per request.
request_authenticated: ContextVar[bool] = ContextVar("request_authenticated", default=False)


class LoginRequest(BaseModel):
    username: str
    password: str


def _signing_key() -> bytes:
    settings = get_settings()
    raw = settings.invento_auth_secret.strip()
    if not raw:
        raw = f"{settings.invento_username}:{settings.invento_password}:{settings.invento_api_key}"
    return hashlib.sha256(raw.encode("utf-8")).digest()


def create_session_token(username: str) -> str:
    payload = {"sub": username, "exp": int(time.time()) + SESSION_TTL_SECONDS}
    body = base64.urlsafe_b64encode(json.dumps(payload).encode("utf-8")).rstrip(b"=")
    sig = hmac.new(_signing_key(), body, hashlib.sha256).digest()
    sig_b64 = base64.urlsafe_b64encode(sig).rstrip(b"=")
    return f"{body.decode()}.{sig_b64.decode()}"


def verify_session_token(token: str | None) -> str | None:
    if not token or "." not in token:
        return None
    body_str, sig_str = token.split(".", 1)
    expected = hmac.new(_signing_key(), body_str.encode("utf-8"), hashlib.sha256).digest()
    expected_b64 = base64.urlsafe_b64encode(expected).rstrip(b"=").decode()
    if not hmac.compare_digest(sig_str, expected_b64):
        return None
    padded = body_str + "=" * (-len(body_str) % 4)
    try:
        payload = json.loads(base64.urlsafe_b64decode(padded).decode("utf-8"))
    except Exception:
        return None
    if int(payload.get("exp", 0)) < int(time.time()):
        return None
    return payload.get("sub")


def is_request_authenticated(request: Request) -> bool:
    settings = get_settings()
    if not settings.auth_enabled:
        return True
    api_key = settings.invento_api_key.strip()
    if api_key:
        header_key = request.headers.get("x-api-key")
        provided = header_key.strip() if header_key else ""
        if not provided:
            auth = request.headers.get("authorization", "")
            if auth.lower().startswith("bearer "):
                provided = auth[7:].strip()
        if provided and hmac.compare_digest(provided, api_key):
            return True
    if settings.password_auth_enabled:
        sub = verify_session_token(request.cookies.get(SESSION_COOKIE))
        if sub and hmac.compare_digest(sub, settings.invento_username.strip()):
            return True
    return False


@router.get("/status")
def auth_status(request: Request) -> dict[str, object]:
    settings = get_settings()
    return {
        "version": APP_VERSION,
        "auth_enabled": settings.auth_enabled,
        "auth_require_read": settings.auth_require_read,
        "password_auth_enabled": settings.password_auth_enabled,
        "authenticated": is_request_authenticated(request),
        "username": verify_session_token(request.cookies.get(SESSION_COOKIE))
        if settings.password_auth_enabled
        else None,
    }


def _is_https_request(request: Request) -> bool:
    forwarded_proto = request.headers.get("x-forwarded-proto", "")
    if forwarded_proto:
        return forwarded_proto.split(",")[0].strip().lower() == "https"
    return request.url.scheme.lower() == "https"


@router.post("/login")
def login(payload: LoginRequest, request: Request, response: Response) -> dict[str, object]:
    settings = get_settings()
    if not settings.password_auth_enabled:
        raise UnauthorizedError("Password authentication is not configured")
    user_ok = hmac.compare_digest(payload.username.strip(), settings.invento_username.strip())
    pass_ok = hmac.compare_digest(payload.password, settings.invento_password)
    if not (user_ok and pass_ok):
        raise UnauthorizedError("Invalid username or password")
    token = create_session_token(settings.invento_username.strip())
    response.set_cookie(
        key=SESSION_COOKIE,
        value=token,
        httponly=True,
        samesite="lax",
        secure=_is_https_request(request),
        max_age=SESSION_TTL_SECONDS,
        path="/",
    )
    return {"authenticated": True, "username": settings.invento_username.strip()}


@router.post("/logout")
def logout(response: Response) -> dict[str, bool]:
    response.delete_cookie(key=SESSION_COOKIE, path="/")
    return {"ok": True}
