"""Inventory lot expiry helpers (sync; no background worker)."""

from datetime import datetime, timezone

from logger import get_logger
from models import orm

logger = get_logger(__name__)

_EXPIRABLE_STATUSES = (orm.InventoryStatus.released, orm.InventoryStatus.quarantine)


def run_expiry_sweep(db) -> dict[str, int]:
    """Mark released/quarantine lots past their expiration_date as expired."""
    now = datetime.now(timezone.utc)
    rows = (
        db.query(orm.Inventory)
        .filter(
            orm.Inventory.expiration_date.isnot(None),
            orm.Inventory.expiration_date < now,
            orm.Inventory.status.in_(_EXPIRABLE_STATUSES),
        )
        .all()
    )
    count = len(rows)
    for lot in rows:
        lot.status = orm.InventoryStatus.expired
    if count:
        db.commit()
        logger.warning("Marked %s inventory lot(s) as expired", count)
    else:
        logger.info("No lots to expire")
    return {"expired_count": count}
