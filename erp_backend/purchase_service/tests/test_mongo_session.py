from decimal import Decimal
from uuid import uuid4

import mongomock
from sqlalchemy.orm import joinedload

from common.mongo_session import MongoSession
from models.orm import (
    Provider,
    Purchaser,
    Purchasing,
    PurchaseStatus,
    RawMaterial,
)


def test_purchase_documents_preserve_decimal_enum_and_references():
    client = mongomock.MongoClient()
    session = MongoSession(client["purchase_test"])
    provider = Provider(provider_id=uuid4(), first_name="Ada", last_name="Lovelace")
    purchaser = Purchaser(purchaser_id=uuid4(), first_name="Grace", last_name="Hopper")
    material = RawMaterial(
        raw_material_id=uuid4(),
        raw_material_label="flour",
        raw_material_name="Flour",
        barcode="barcode-1",
    )
    purchase = Purchasing(
        operation_id=uuid4(),
        raw_material_id=material.raw_material_id,
        provider_id=provider.provider_id,
        purchaser_id=purchaser.purchaser_id,
        quantity=Decimal("3.2500"),
        unit_price=Decimal("2.50"),
        status=PurchaseStatus.confirmed,
    )
    session.add(provider)
    session.add(purchaser)
    session.add(material)
    session.add(purchase)
    session.commit()

    loaded = (
        session.query(Purchasing)
        .options(joinedload(Purchasing.purchaser_ref))
        .filter(Purchasing.status == PurchaseStatus.confirmed)
        .first()
    )
    assert loaded.quantity == Decimal("3.2500")
    assert loaded.purchaser_ref.first_name == "Grace"
    loaded.notes = "received in good order"
    session.commit()
    assert session.query(Purchasing).filter_by(operation_id=purchase.operation_id).first().notes == "received in good order"
