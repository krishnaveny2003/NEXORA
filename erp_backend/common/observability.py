"""Optional Sentry init (no-op when DSN unset or SDK missing)."""

from __future__ import annotations

from typing import Optional


def init_sentry(dsn: Optional[str], *, environment: str = "dev", service: str = "erp") -> bool:
    """Initialize Sentry if `SENTRY_DSN` is set. Returns True when enabled."""
    if not dsn:
        return False
    try:
        import sentry_sdk
        from sentry_sdk.integrations.fastapi import FastApiIntegration
        from sentry_sdk.integrations.starlette import StarletteIntegration
    except ImportError:
        return False

    sentry_sdk.init(
        dsn=dsn,
        environment=environment,
        release=service,
        integrations=[StarletteIntegration(), FastApiIntegration()],
        traces_sample_rate=0.1,
    )
    return True
