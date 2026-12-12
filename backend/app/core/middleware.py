"""Security headers, rate limiting, and audit logging middleware."""

from __future__ import annotations

import os
import time
from collections import defaultdict, deque

from fastapi import Request
from fastapi.responses import JSONResponse
from jose import JWTError
from sqlmodel import Session
from starlette.middleware.base import BaseHTTPMiddleware

from app.core.database import engine
from app.core.errors import build_error_payload
from app.core.security import decode_access_token
from app.models.governance import AuditLog


class RateLimiterState:
    def __init__(self) -> None:
        self.limit_per_minute: int = int(os.getenv("RATE_LIMIT_PER_MINUTE", "600"))
        self.buckets: dict[str, deque[float]] = defaultdict(deque)

    def reset(self) -> None:
        self.buckets.clear()

    def is_allowed(self, key: str) -> bool:
        now = time.monotonic()
        window_start = now - 60.0
        q = self.buckets[key]
        while q and q[0] < window_start:
            q.popleft()
        if len(q) >= self.limit_per_minute:
            return False
        q.append(now)
        return True


rate_limiter = RateLimiterState()


class SecurityAndAuditMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        client_ip = request.client.host if request.client else "local"
        if request.url.path.startswith("/api/") and not rate_limiter.is_allowed(client_ip):
            return JSONResponse(
                status_code=429,
                content=build_error_payload(429, "Rate limit exceeded. Slow down and retry shortly.", code="RATE_LIMITED"),
            )

        response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"

        if request.url.path.startswith("/api/v1/") and request.method in {"POST", "PUT", "DELETE"}:
            actor = "anonymous"
            auth_header = request.headers.get("Authorization", "")
            if auth_header.lower().startswith("bearer "):
                try:
                    payload = decode_access_token(auth_header.split(" ", 1)[1].strip())
                    actor = str(payload.get("sub") or "anonymous")
                except JWTError:
                    actor = "invalid_token"
            elif request.headers.get("X-API-Key"):
                actor = "api_key"

            try:
                with Session(engine) as session:
                    session.add(
                        AuditLog(
                            actor_email=actor,
                            action=request.method,
                            path=request.url.path,
                            status_code=response.status_code,
                            client_ip=client_ip,
                        )
                    )
                    session.commit()
            except Exception:
                pass

        return response
