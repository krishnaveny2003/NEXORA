from datetime import datetime
from decimal import Decimal
from uuid import uuid4

import mongomock

from common.mongo_session import MongoSession
from models.orm import Inventory, InventoryHistory, InventoryStatus


def test_inventory_and_history_use_mongo_uuid_decimal_fields():
    client = mongomock.MongoClient()
    session = MongoSession(client["inventory_test"])
    inventory_id = uuid4()
    inventory = Inventory(
        id=inventory_id,
        raw_material_id=uuid4(),
        quantity=Decimal("10.5000"),
        status=InventoryStatus.released,
    )
    history = InventoryHistory(
        log_inventory_id=uuid4(),
        inventory_id=inventory_id,
        exit_quantity=Decimal("2.2500"),
        current_quantity=Decimal("8.2500"),
        previous_quantity=Decimal("10.5000"),
        occurred_at=datetime.now(),
    )
    session.add(inventory)
    session.add(history)
    session.commit()

    loaded = session.query(Inventory).filter(Inventory.id == inventory_id).first()
    history_rows = session.query(InventoryHistory).filter_by(inventory_id=inventory_id).all()
    assert loaded.quantity == Decimal("10.5000")
    assert loaded.status is InventoryStatus.released
    assert history_rows[0].exit_quantity == Decimal("2.2500")
