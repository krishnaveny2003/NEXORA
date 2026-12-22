from decimal import Decimal
from uuid import uuid4

import mongomock
from sqlalchemy.orm import joinedload

from common.mongo_session import MongoSession
from models.orm import Product, ProductPrice, SaleOperation, SaleStatus


def test_sales_products_load_relationships_and_keep_decimal_values():
    client = mongomock.MongoClient()
    session = MongoSession(client["sales_test"])
    product_id = uuid4()
    product = Product(
        product_id=product_id,
        product_name="Tea",
        sku="TEA-1",
    )
    sale = SaleOperation(
        operation_id=uuid4(),
        product_id=product_id,
        quantity=Decimal("2.0000"),
        price=Decimal("4.25"),
        total_price=Decimal("8.50"),
        status=SaleStatus.recorded,
    )
    price = ProductPrice(
        product_price_id=uuid4(),
        product_id=product_id,
        price=Decimal("4.25"),
        currency="USD",
    )
    for row in (product, sale, price):
        session.add(row)
    session.commit()

    loaded = (
        session.query(SaleOperation)
        .options(joinedload(SaleOperation.product))
        .filter(SaleOperation.status == SaleStatus.recorded)
        .first()
    )
    assert loaded.product.product_name == "Tea"
    assert loaded.total_price == Decimal("8.50")
    assert session.query(Product).filter_by(product_id=product_id).first().prices[0].price == Decimal("4.25")
