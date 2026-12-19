from fastapi import Header, HTTPException, status

from config import get_settings


def require_internal_service_key(x_service_key: str | None = Header(default=None)) -> None:
    """Authenticate internal service-to-service requests."""
    expected = get_settings().internal_service_key
    if not x_service_key or x_service_key != expected:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid internal service key",
        )
