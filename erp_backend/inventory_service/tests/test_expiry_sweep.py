"""Tests for the expiry sweep logic (calls run_expiry_sweep directly)."""

from datetime import datetime, timedelta, timezone

from models import orm
from services.expiry_service import run_expiry_sweep


def _make_lot(db, status, expired=True):
    past = datetime.now(timezone.utc) - timedelta(days=1)
    future = datetime.now(timezone.utc) + timedelta(days=30)
    lot = orm.Inventory(
        raw_material_id=__import__("uuid").uuid4(),
        quantity=10.0,
        expiration_date=past if expired else future,
        status=status,
    )
    db.add(lot)
    db.commit()
    db.refresh(lot)
    return lot


def test_sweep_marks_released_lot_expired(db_session):
    lot = _make_lot(db_session, orm.InventoryStatus.released, expired=True)
    result = run_expiry_sweep(db_session)
    assert result["expired_count"] == 1
    db_session.refresh(lot)
    assert lot.status == orm.InventoryStatus.expired


def test_sweep_marks_quarantine_lot_expired(db_session):
    lot = _make_lot(db_session, orm.InventoryStatus.quarantine, expired=True)
    result = run_expiry_sweep(db_session)
    assert result["expired_count"] == 1
    db_session.refresh(lot)
    assert lot.status == orm.InventoryStatus.expired


def test_sweep_skips_non_expired_lot(db_session):
    lot = _make_lot(db_session, orm.InventoryStatus.released, expired=False)
    result = run_expiry_sweep(db_session)
    assert result["expired_count"] == 0
    db_session.refresh(lot)
    assert lot.status == orm.InventoryStatus.released


def test_sweep_skips_consumed_lot(db_session):
    lot = _make_lot(db_session, orm.InventoryStatus.consumed, expired=True)
    result = run_expiry_sweep(db_session)
    assert result["expired_count"] == 0
    db_session.refresh(lot)
    assert lot.status == orm.InventoryStatus.consumed


def test_sweep_skips_lot_without_expiration_date(db_session):
    lot = orm.Inventory(
        raw_material_id=__import__("uuid").uuid4(),
        quantity=5.0,
        expiration_date=None,
        status=orm.InventoryStatus.released,
    )
    db_session.add(lot)
    db_session.commit()
    result = run_expiry_sweep(db_session)
    assert result["expired_count"] == 0


def test_sweep_handles_multiple_lots(db_session):
    _make_lot(db_session, orm.InventoryStatus.released, expired=True)
    _make_lot(db_session, orm.InventoryStatus.quarantine, expired=True)
    _make_lot(db_session, orm.InventoryStatus.released, expired=False)
    result = run_expiry_sweep(db_session)
    assert result["expired_count"] == 2
