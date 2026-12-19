"""ASGI middleware: request IDs and lightweight metrics."""

from __future__ import annotations

import time
import uuid
from collections import defaultdict
from typing import Callable

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse, Response

from common.logging_setup import request_id_ctx

_REQUEST_COUNT: dict[tuple[str, str, int], int] = defaultdict(int)
_REQUEST_LATENCY_MS: dict[tuple[str, str], list[float]] = defaultdict(list)


class RequestIdMiddleware(BaseHTTPMiddleware):
    """Propagate or mint X-Request-ID and bind it for structured logs."""

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        rid = request.headers.get("X-Request-ID") or str(uuid.uuid4())
        token = request_id_ctx.set(rid)
        started = time.perf_counter()
        status_code = 500
        try:
            response = await call_next(request)
            status_code = response.status_code
            response.headers["X-Request-ID"] = rid
            return response
        finally:
            elapsed_ms = (time.perf_counter() - started) * 1000
            path = request.url.path
            method = request.method
            _REQUEST_COUNT[(method, path, status_code)] += 1
            bucket = _REQUEST_LATENCY_MS[(method, path)]
            bucket.append(elapsed_ms)
            if len(bucket) > 200:
                del bucket[:100]
            request_id_ctx.reset(token)


def metrics_response() -> JSONResponse:
    """Simple JSON metrics (no prometheus_client dependency required)."""
    counts = [
        {"method": m, "path": p, "status": s, "count": c}
        for (m, p, s), c in sorted(_REQUEST_COUNT.items())
    ]
    latency = []
    for (m, p), samples in sorted(_REQUEST_LATENCY_MS.items()):
        if not samples:
            continue
        latency.append(
            {
                "method": m,
                "path": p,
                "p50_ms": round(sorted(samples)[len(samples) // 2], 2),
                "count": len(samples),
            }
        )
    return JSONResponse({"requests": counts, "latency": latency})
