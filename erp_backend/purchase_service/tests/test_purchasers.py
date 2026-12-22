"""Purchasers API."""

from tests.conftest import make_provider, make_purchase, make_purchaser, make_raw_material
from models import orm


def test_create_list_and_delete_purchaser(client, purchasing_headers):
    create = client.post(
        "/api/v1/purchasers",
        headers=purchasing_headers,
        json={"first_name": "Ali", "last_name": "Buyer"},
    )
    assert create.status_code == 201
    purchaser = create.json()

    listed = client.get("/api/v1/purchasers", headers=purchasing_headers)
    assert listed.status_code == 200
    assert listed.json()["total"] == 1
    assert len(listed.json()["items"]) == 1

    delete = client.delete(f"/api/v1/purchasers/{purchaser['purchaser_id']}", headers=purchasing_headers)
    assert delete.status_code == 204


def test_soft_delete_purchaser_with_purchases_preserves_history(client, db, purchasing_headers):
    m = make_raw_material(db)
    p = make_provider(db)
    purchaser = make_purchaser(db)
    make_purchase(db, m["raw_material_id"], p["provider_id"], purchaser_id=purchaser["purchaser_id"])

    resp = client.delete(f"/api/v1/purchasers/{purchaser['purchaser_id']}", headers=purchasing_headers)
    assert resp.status_code == 204
    deleted = db.query(orm.Purchaser).filter_by(purchaser_id=purchaser["purchaser_id"]).first()
    assert deleted.is_active is False
    assert db.query(orm.Purchasing).count() == 1
