import logging

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy.exc import IntegrityError

logger = logging.getLogger("invento.api")


class AppError(Exception):
    status_code: int = 400

    def __init__(self, message: str, status_code: int | None = None) -> None:
        super().__init__(message)
        self.message = message
        if status_code is not None:
            self.status_code = status_code


class NotFoundError(AppError):
    status_code = 404


class ConflictError(AppError):
    status_code = 409


class BadRequestError(AppError):
    status_code = 400


class UnauthorizedError(AppError):
    status_code = 401


def _request_id(request: Request) -> str | None:
    return getattr(request.state, "request_id", None)


def register_exception_handlers(app: FastAPI) -> None:
    @app.exception_handler(AppError)
    async def handle_app_error(request: Request, exc: AppError) -> JSONResponse:
        content: dict[str, object] = {"detail": exc.message}
        rid = _request_id(request)
        if rid:
            content["request_id"] = rid
        return JSONResponse(status_code=exc.status_code, content=content)

    @app.exception_handler(IntegrityError)
    async def handle_integrity_error(request: Request, exc: IntegrityError) -> JSONResponse:
        logger.warning("integrity_error request_id=%s err=%s", _request_id(request), exc.orig)
        content: dict[str, object] = {
            "detail": "Database constraint violation or conflicting reference"
        }
        rid = _request_id(request)
        if rid:
            content["request_id"] = rid
        return JSONResponse(status_code=409, content=content)

    @app.exception_handler(RequestValidationError)
    async def handle_validation_error(
        request: Request, exc: RequestValidationError
    ) -> JSONResponse:
        content: dict[str, object] = {"detail": exc.errors()}
        rid = _request_id(request)
        if rid:
            content["request_id"] = rid
        return JSONResponse(status_code=422, content=content)

    @app.exception_handler(Exception)
    async def handle_unexpected_error(request: Request, exc: Exception) -> JSONResponse:
        rid = _request_id(request)
        logger.exception("unhandled_error request_id=%s", rid, exc_info=exc)
        content: dict[str, object] = {"detail": "Internal server error"}
        if rid:
            content["request_id"] = rid
        return JSONResponse(status_code=500, content=content)
