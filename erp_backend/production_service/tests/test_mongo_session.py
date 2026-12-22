from decimal import Decimal
from uuid import uuid4

import mongomock

from common.mongo_session import MongoSession
from models.orm import FinalProduct


def test_production_records_use_mongo_uuid_and_decimal_values():
    client = mongomock.MongoClient()
    session = MongoSession(client["production_test"])
    product_id = uuid4()
    product = FinalProduct(
        final_product_id=product_id,
        raw_material_id=uuid4(),
        inventory_id=uuid4(),
        inventory_quantity=Decimal("5.0000"),
        final_product_quantity=Decimal("4.2500"),
        unit_cost=Decimal("2.50"),
        total_cost=Decimal("10.625"),
    )
    session.add(product)
    session.commit()

    loaded = session.query(FinalProduct).filter_by(final_product_id=product_id).first()
    assert loaded.final_product_quantity == Decimal("4.2500")
    loaded.final_product_quantity = Decimal("3.0000")
    session.commit()
    assert session.query(FinalProduct).filter(FinalProduct.final_product_id == product_id).first().final_product_quantity == Decimal("3.0000")
