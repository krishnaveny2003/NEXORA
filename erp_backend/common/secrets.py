"""Reject insecure default secrets outside local/dev."""

from __future__ import annotations

_INSECURE = frozenset(
    {
        "change-me-in-production",
        "changeme",
        "secret",
        "password",
        "jwt-secret",
        "",
    }
)


def assert_secure_secrets(
    *,
    app_env: str,
    jwt_secret: str,
    internal_service_key: str | None = None,
) -> None:
    """
    In prod/staging, refuse known-bad defaults.
    Dev/test keep convenience defaults for local compose.
    """
    env = (app_env or "dev").lower()
    if env in {"dev", "development", "test", "local"}:
        return

    bad = []
    if (jwt_secret or "").strip().lower() in _INSECURE or len(jwt_secret or "") < 16:
        bad.append("JWT_SECRET")
    if internal_service_key is not None:
        key = (internal_service_key or "").strip().lower()
        if key in _INSECURE or len(internal_service_key or "") < 16:
            bad.append("INTERNAL_SERVICE_KEY")
    if bad:
        raise RuntimeError(
            f"Insecure secrets for APP_ENV={app_env}: {', '.join(bad)}. "
            "Set strong values before deploying."
        )
