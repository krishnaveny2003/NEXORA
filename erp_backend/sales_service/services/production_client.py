"""HTTP client for calling production_service internal endpoints."""

import logging
from uuid import UUID

import httpx

from config import get_settings

logger = logging.getLogger(__name__)


def _base_url() -> str:
    settings = get_settings()
    base_url = settings.production_service_url.rstrip("/")
    if not base_url.endswith("/api/v1"):
        base_url = f"{base_url}/api/v1"
    return base_url


def consume_final_product(
    final_product_id: UUID,
    quantity: float,
    reference_id: UUID,
) -> dict:
    """Tell production_service to decrement a final product by quantity.

    Raises httpx.HTTPStatusError for 404 / 409 so callers can surface HTTP errors.
    """
    settings = get_settings()
    url = f"{_base_url()}/internal/final-products/{final_product_id}/consume"
    headers = {"X-Service-Key": settings.internal_service_key}
    payload = {
        "quantity": quantity,
        "reference_id": str(reference_id),
        "reference_type": "sale",
    }
    with httpx.Client(timeout=settings.internal_request_timeout_seconds) as client:
        response = client.post(url, json=payload, headers=headers)
        response.raise_for_status()
        return response.json()


def restore_final_product(
    final_product_id: UUID,
    quantity: float,
) -> dict:
    """Tell production_service to restore quantity on a final product (sale void).

    Raises httpx.HTTPStatusError for 404 so callers can surface HTTP errors.
    """
    settings = get_settings()
    url = f"{_base_url()}/internal/final-products/{final_product_id}/restore"
    headers = {"X-Service-Key": settings.internal_service_key}
    payload = {
        "quantity": quantity,
    }
    with httpx.Client(timeout=settings.internal_request_timeout_seconds) as client:
        response = client.post(url, json=payload, headers=headers)
        response.raise_for_status()
        return response.json()
