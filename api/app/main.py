import json
import logging
import os
import time
import uuid
from collections import defaultdict, deque
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from app.core.config import APP_VERSION, get_settings
from app.core.exceptions import register_exception_handlers
from app.routers import api_router
from app.routers.auth import is_request_authenticated, request_authenticated

logger = logging.getLogger("invento.access")

PUBLIC_PATHS = {
    "/api/v1/health",
    "/api/v1/health/live",
    "/api/v1/health/ready",
    "/api/v1/auth/status",
    "/api/v1/auth/login",
    "/api/v1/auth/logout",
    "/docs",
    "/redoc",
    "/openapi.json",
}


def _configure_logging(level: str) -> None:
    logging.basicConfig(
        level=getattr(logging, level.upper(), logging.INFO),
        format="%(message)s",
    )


def create_app() -> FastAPI:
    settings = get_settings()
    _configure_logging(settings.log_level)
    rate_buckets: dict[str, deque[float]] = defaultdict(deque)

    mcp_app = None
    if settings.mcp_enabled:
        from app.mcp.server import mcp

        # Build the sub-app before lifespan starts so mcp.session_manager is initialized.
        mcp_app = mcp.streamable_http_app()

    @asynccontextmanager
    async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
        for sub in ("components", "vendors"):
            (settings.uploads_dir / sub).mkdir(parents=True, exist_ok=True)
        settings.backups_dir.mkdir(parents=True, exist_ok=True)
        if settings.auto_migrate and settings.app_env.lower() != "test":
            from app.core.migrations import run_startup_migrations

            run_startup_migrations()
        if mcp_app is not None:
            from app.mcp.server import mcp

            async with mcp.session_manager.run():
                yield
        else:
            yield

    app = FastAPI(
        title=settings.app_name,
        version=APP_VERSION,
        debug=settings.debug,
        lifespan=lifespan,
    )

    @app.middleware("http")
    async def request_context_and_auth(request: Request, call_next):
        request_id = request.headers.get("x-request-id") or str(uuid.uuid4())
        request.state.request_id = request_id
        start = time.perf_counter()
        path = request.url.path

        # Per-IP sliding-window rate limiter (skips liveness probe)
        limit = settings.rate_limit_per_minute
        if limit > 0 and path != "/api/v1/health/live" and (
            path.startswith("/api/") or path.startswith("/mcp")
        ):
            now = time.monotonic()
            cutoff = now - 60.0
            if len(rate_buckets) > 1024:
                stale_ips = [ip for ip, b in rate_buckets.items() if not b or b[-1] < cutoff]
                for ip in stale_ips:
                    rate_buckets.pop(ip, None)
            client_ip = request.client.host if request.client else "unknown"
            bucket = rate_buckets[client_ip]
            while bucket and bucket[0] < cutoff:
                bucket.popleft()
            if len(bucket) >= limit:
                return JSONResponse(
                    status_code=429,
                    content={"detail": "Rate limit exceeded", "request_id": request_id},
                    headers={"X-Request-ID": request_id, "Retry-After": "60"},
                )
            bucket.append(now)

        is_authed = (not settings.auth_enabled) or is_request_authenticated(request)
        token = request_authenticated.set(is_authed)
        try:
            is_protected_prefix = (
                path.startswith("/api/")
                or path.startswith("/mcp")
                or path.startswith("/uploads/")
            )
            is_read_method = request.method in {"GET", "HEAD", "OPTIONS"}
            # MCP uses POST JSON-RPC for both reads and writes; write tools check
            # request_authenticated internally when auth_require_read is False.
            allow_unauthed = (
                request.method == "OPTIONS"
                or path in PUBLIC_PATHS
                or (
                    not settings.auth_require_read
                    and (is_read_method or path.startswith("/mcp"))
                )
            )
            if (
                settings.auth_enabled
                and is_protected_prefix
                and not allow_unauthed
                and not is_authed
            ):
                return JSONResponse(
                    status_code=401,
                    content={"detail": "Authentication required", "request_id": request_id},
                    headers={"X-Request-ID": request_id, "WWW-Authenticate": "Bearer"},
                )

            if mcp_app is not None and path == "/mcp":
                # Avoid Starlette Mount's 307 redirect leaking backend host behind proxies.
                request.scope["path"] = "/mcp/"
                request.scope["raw_path"] = b"/mcp/"

            response = await call_next(request)
        finally:
            request_authenticated.reset(token)
        duration_ms = round((time.perf_counter() - start) * 1000, 2)
        response.headers["X-Request-ID"] = request_id
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        logger.info(
            json.dumps(
                {
                    "event": "http_request",
                    "request_id": request_id,
                    "method": request.method,
                    "path": path,
                    "status": response.status_code,
                    "duration_ms": duration_ms,
                }
            )
        )
        return response

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=["Authorization", "Content-Type", "X-API-Key", "X-Request-ID"],
        expose_headers=["X-Request-ID", "ETag"],
    )

    register_exception_handlers(app)
    app.include_router(api_router, prefix="/api/v1")

    settings.uploads_dir.mkdir(parents=True, exist_ok=True)
    app.mount("/uploads", StaticFiles(directory=settings.uploads_dir), name="uploads")

    if mcp_app is not None:
        app.mount("/mcp", mcp_app)

    static_dir_env = os.getenv("STATIC_DIR", "").strip()
    static_dir = Path(static_dir_env).resolve() if static_dir_env else None
    if static_dir and static_dir.is_dir():
        assets_dir = static_dir / "assets"
        if assets_dir.is_dir():
            app.mount("/assets", StaticFiles(directory=assets_dir), name="assets")

        index_html = static_dir / "index.html"

        @app.get("/{full_path:path}", include_in_schema=False)
        async def serve_spa(full_path: str):
            if full_path.startswith(("api/", "mcp", "uploads/")):
                raise HTTPException(status_code=404, detail="Not found")
            if full_path:
                candidate = (static_dir / full_path).resolve()
                if static_dir in candidate.parents and candidate.is_file():
                    return FileResponse(candidate)
            if index_html.is_file():
                return FileResponse(index_html)
            raise HTTPException(status_code=404, detail="Not found")

    return app


app = create_app()
