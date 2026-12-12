"""Standardized API error envelope and exception handlers."""

from __future__ import annotations

from typing import Any

from fastapi import FastAPI, HTTPException, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

_STATUS_CODE_MAP: dict[int, str] = {
    400: "BAD_REQUEST",
    401: "UNAUTHORIZED",
    403: "FORBIDDEN",
    404: "NOT_FOUND",
    409: "CONFLICT",
    422: "VALIDATION_ERROR",
    429: "RATE_LIMITED",
    500: "INTERNAL_SERVER_ERROR",
}


def build_error_payload(
    status_code: int,
    message: str,
    code: str | None = None,
    details: Any = None,
) -> dict[str, Any]:
    error_code = code or _STATUS_CODE_MAP.get(status_code, f"HTTP_{status_code}")
    return {
        "code": error_code,
        "message": message,
        "details": details,
        # Preserve FastAPI's conventional `detail` key for backward compatibility.
        "detail": message,
    }


def register_exception_handlers(app: FastAPI) -> None:
    @app.exception_handler(HTTPException)
    async def http_exception_handler(_: Request, exc: HTTPException) -> JSONResponse:
        message = exc.detail if isinstance(exc.detail, str) else "Request failed"
        details = None if isinstance(exc.detail, str) else exc.detail
        return JSONResponse(
            status_code=exc.status_code,
            content=build_error_payload(exc.status_code, message, details=details),
            headers=exc.headers,
        )

    @app.exception_handler(RequestValidationError)
    async def validation_exception_handler(_: Request, exc: RequestValidationError) -> JSONResponse:
        return JSONResponse(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            content=build_error_payload(
                status.HTTP_422_UNPROCESSABLE_ENTITY,
                "Validation error",
                code="VALIDATION_ERROR",
                details=exc.errors(),
            ),
        )
