"""Inventory service: internal consume endpoint tests."""

from uuid import uuid4


INTERNAL_KEY = "change-me-in-production"
_HEADERS = {"X-Service-Key": INTERNAL_KEY}


def _seed_lot(db_session, quantity=100.0, status=None):
    """Insert an inventory lot and return its id."""
    from models import orm
    from models.orm import InventoryStatus
    lot = orm.Inventory(
        raw_material_id=uuid4(),
        quantity=quantity,
        status=status or InventoryStatus.released,
    )
    db_session.add(lot)
    db_session.commit()
    db_session.refresh(lot)
    return lot.id


def test_consume_decrements_quantity(client, db_session):
    lot_id = _seed_lot(db_session, quantity=100.0)
    ref_id = uuid4()
    response = client.post(
        "/api/v1/inventory/internal/consume",
        json={
            "inventory_id": str(lot_id),
            "quantity": 30.0,
            "reference_id": str(ref_id),
            "reference_type": "intermediary_product",
        },
        headers=_HEADERS,
    )
    assert response.status_code == 200
    body = response.json()
    assert body["previous_quantity"] == 100.0
    assert body["consumed_quantity"] == 30.0
    assert body["new_quantity"] == 70.0
    assert body["inventory_id"] == str(lot_id)
    assert body["log_inventory_id"] is not None

    from models import orm
    from models.orm import InventoryStatus
    db_session.expire_all()
    lot = db_session.query(orm.Inventory).filter(orm.Inventory.id == lot_id).first()
    assert lot.status == InventoryStatus.in_use


def test_consume_creates_history_entry(client, db_session):
    lot_id = _seed_lot(db_session, quantity=50.0)
    ref_id = uuid4()
    client.post(
        "/api/v1/inventory/internal/consume",
        json={
            "inventory_id": str(lot_id),
            "quantity": 20.0,
            "reference_id": str(ref_id),
            "reference_type": "final_product",
        },
        headers=_HEADERS,
    )
    from models import orm
    history = (
        db_session.query(orm.InventoryHistory)
        .filter(orm.InventoryHistory.inventory_id == lot_id)
        .all()
    )
    assert len(history) == 1
    assert history[0].exit_quantity == 20.0
    assert history[0].previous_quantity == 50.0
    assert history[0].current_quantity == 30.0
    assert history[0].occurred_at is not None
    assert history[0].reference_type == "final_product"
    assert history[0].reference_id == ref_id


def test_consume_full_quantity_marks_consumed(client, db_session):
    lot_id = _seed_lot(db_session, quantity=10.0)
    response = client.post(
        "/api/v1/inventory/internal/consume",
        json={
            "inventory_id": str(lot_id),
            "quantity": 10.0,
            "reference_id": str(uuid4()),
            "reference_type": "intermediary_product",
        },
        headers=_HEADERS,
    )
    assert response.status_code == 200
    assert response.json()["new_quantity"] == 0.0

    from models import orm
    db_session.expire_all()
    lot = db_session.query(orm.Inventory).filter(orm.Inventory.id == lot_id).first()
    assert lot.status.value == "consumed"


def test_consume_insufficient_quantity_returns_409(client, db_session):
    lot_id = _seed_lot(db_session, quantity=10.0)
    response = client.post(
        "/api/v1/inventory/internal/consume",
        json={
            "inventory_id": str(lot_id),
            "quantity": 50.0,
            "reference_id": str(uuid4()),
            "reference_type": "intermediary_product",
        },
        headers=_HEADERS,
    )
    assert response.status_code == 409
    assert "Insufficient" in response.json()["detail"]


def test_consume_quarantine_returns_409(client, db_session):
    from models.orm import InventoryStatus
    lot_id = _seed_lot(db_session, quantity=10.0, status=InventoryStatus.quarantine)
    response = client.post(
        "/api/v1/inventory/internal/consume",
        json={
            "inventory_id": str(lot_id),
            "quantity": 5.0,
            "reference_id": str(uuid4()),
            "reference_type": "intermediary_product",
        },
        headers=_HEADERS,
    )
    assert response.status_code == 409
    assert "quarantine" in response.json()["detail"]


def test_consume_lot_not_found_returns_404(client):
    response = client.post(
        "/api/v1/inventory/internal/consume",
        json={
            "inventory_id": str(uuid4()),
            "quantity": 10.0,
            "reference_id": str(uuid4()),
            "reference_type": "intermediary_product",
        },
        headers=_HEADERS,
    )
    assert response.status_code == 404


def test_consume_wrong_service_key_returns_401(client, db_session):
    lot_id = _seed_lot(db_session)
    response = client.post(
        "/api/v1/inventory/internal/consume",
        json={
            "inventory_id": str(lot_id),
            "quantity": 5.0,
            "reference_id": str(uuid4()),
            "reference_type": "intermediary_product",
        },
        headers={"X-Service-Key": "wrong-key"},
    )
    assert response.status_code == 401


def test_consume_no_service_key_returns_401(client, db_session):
    lot_id = _seed_lot(db_session)
    response = client.post(
        "/api/v1/inventory/internal/consume",
        json={
            "inventory_id": str(lot_id),
            "quantity": 5.0,
            "reference_id": str(uuid4()),
            "reference_type": "intermediary_product",
        },
    )
    assert response.status_code == 401


def test_consume_zero_quantity_rejected(client, db_session):
    lot_id = _seed_lot(db_session)
    response = client.post(
        "/api/v1/inventory/internal/consume",
        json={
            "inventory_id": str(lot_id),
            "quantity": 0,
            "reference_id": str(uuid4()),
            "reference_type": "intermediary_product",
        },
        headers=_HEADERS,
    )
    assert response.status_code == 422
