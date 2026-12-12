"""Structured JSON request logging, X-Request-ID correlation, and Prometheus metrics."""

from __future__ import annotations

import json
import logging
import threading
import time
from collections import defaultdict
from uuid import uuid4

from fastapi import Request
from starlette.middleware.base import BaseHTTPMiddleware

logger = logging.getLogger("vision_studio.http")


class MetricsRegistry:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self.requests_total: dict[tuple[str, str, int], int] = defaultdict(int)
        self.duration_seconds_sum: dict[tuple[str, str], float] = defaultdict(float)
        self.errors_total: int = 0

    def observe(self, method: str, path: str, status_code: int, duration_s: float) -> None:
        with self._lock:
            self.requests_total[(method, path, status_code)] += 1
            self.duration_seconds_sum[(method, path)] += duration_s
            if status_code >= 500:
                self.errors_total += 1

    def render_prometheus(self) -> str:
        lines = [
            "# HELP vision_studio_http_requests_total Total HTTP requests handled.",
            "# TYPE vision_studio_http_requests_total counter",
        ]
        with self._lock:
            for (method, path, status_code), count in sorted(self.requests_total.items()):
                lines.append(
                    f'vision_studio_http_requests_total{{method="{method}",path="{path}",status="{status_code}"}} {count}'
                )
            lines.append("# HELP vision_studio_http_request_duration_seconds_sum Cumulative HTTP latency in seconds.")
            lines.append("# TYPE vision_studio_http_request_duration_seconds_sum counter")
            for (method, path), total_s in sorted(self.duration_seconds_sum.items()):
                lines.append(
                    f'vision_studio_http_request_duration_seconds_sum{{method="{method}",path="{path}"}} {total_s:.6f}'
                )
            lines.append("# HELP vision_studio_http_errors_total Total HTTP 5xx errors.")
            lines.append("# TYPE vision_studio_http_errors_total counter")
            lines.append(f"vision_studio_http_errors_total {self.errors_total}")
        return "\n".join(lines) + "\n"


metrics_registry = MetricsRegistry()


class ObservabilityMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        request_id = request.headers.get("X-Request-ID") or uuid4().hex
        start = time.perf_counter()
        response = await call_next(request)
        duration_s = time.perf_counter() - start
        response.headers["X-Request-ID"] = request_id

        route = request.scope.get("route")
        route_path = getattr(route, "path", request.url.path)
        metrics_registry.observe(request.method, route_path, response.status_code, duration_s)

        logger.info(
            json.dumps(
                {
                    "event": "http_request",
                    "request_id": request_id,
                    "method": request.method,
                    "path": route_path,
                    "status_code": response.status_code,
                    "duration_ms": round(duration_s * 1000.0, 2),
                }
            )
        )
        return response
