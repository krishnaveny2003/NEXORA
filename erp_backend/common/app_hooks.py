"""Helpers to wire shared middleware/metrics into FastAPI apps."""

from __future__ import annotations

from fastapi import FastAPI

from common.middleware import RequestIdMiddleware, metrics_response
from common.observability import init_sentry
from common.secrets import assert_secure_secrets


def wire_service_app(
    app: FastAPI,
    *,
    app_env: str,
    jwt_secret: str,
    internal_service_key: str | None = None,
    sentry_dsn: str | None = None,
    service_name: str = "erp",
) -> None:
    """Attach request-id middleware, /metrics, secrets check, optional Sentry."""
    assert_secure_secrets(
        app_env=app_env,
        jwt_secret=jwt_secret,
        internal_service_key=internal_service_key,
    )
    init_sentry(sentry_dsn, environment=app_env, service=service_name)
    app.add_middleware(RequestIdMiddleware)

    @app.get("/metrics", include_in_schema=False)
    def _metrics():
        return metrics_response()
