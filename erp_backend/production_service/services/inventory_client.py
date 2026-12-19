"""HTTP client for calling inventory_service internal endpoints."""

import logging
from uuid import UUID

import httpx

from config import get_settings

logger = logging.getLogger(__name__)


def consume_inventory(
    inventory_id: UUID,
    quantity: float,
    reference_id: UUID,
    reference_type: str,
) -> dict | None:
    """Tell inventory_service to decrement a lot by quantity.

    Returns the ConsumeResponse dict on success, None on failure.
    Raises httpx.HTTPStatusError for 404 (lot not found) or 409 (insufficient qty)
    so callers can surface these as proper HTTP errors.
    """
    settings = get_settings()
    base_url = settings.inventory_service_url.rstrip("/")
    if not base_url.endswith("/api/v1"):
        base_url = f"{base_url}/api/v1"
    url = f"{base_url}/inventory/internal/consume"
    headers = {"X-Service-Key": settings.internal_service_key}
    payload = {
        "inventory_id": str(inventory_id),
        "quantity": quantity,
        "reference_id": str(reference_id),
        "reference_type": reference_type,
    }
    with httpx.Client(timeout=settings.internal_request_timeout_seconds) as client:
        response = client.post(url, json=payload, headers=headers)
        response.raise_for_status()
        return response.json()
