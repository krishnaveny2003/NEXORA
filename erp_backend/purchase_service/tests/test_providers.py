"""Tests for /api/v1/providers endpoints."""
from tests.conftest import make_provider, make_purchase, make_raw_material
from models import orm

BASE = "/api/v1/providers"


class TestGetAllProviders:
    def test_returns_empty_list(self, client, purchasing_headers):
        body = client.get(BASE, headers=purchasing_headers).json()
        assert body["items"] == []
        assert body["total"] == 0

    def test_returns_created_provider(self, client, db, purchasing_headers):
        make_provider(db, first="Hassan", last="Malik")
        resp = client.get(BASE, headers=purchasing_headers)
        assert resp.status_code == 200
        body = resp.json()
        assert body["total"] == 1
        assert len(body["items"]) == 1
        assert body["items"][0]["first_name"] == "Hassan"


class TestGetProviderByID:
    def test_happy_path(self, client, db, purchasing_headers):
        p = make_provider(db, first="Youcef", last="Amari")
        resp = client.get(f"{BASE}/{p['provider_id']}", headers=purchasing_headers)
        assert resp.status_code == 200
        assert resp.json()["last_name"] == "Amari"

    def test_not_found(self, client, purchasing_headers):
        resp = client.get(f"{BASE}/00000000-0000-0000-0000-000000000000", headers=purchasing_headers)
        assert resp.status_code == 404


class TestAddProvider:
    def test_happy_path_minimal(self, client, purchasing_headers):
        resp = client.post(BASE, headers=purchasing_headers, json={"first_name": "Omar", "last_name": "Benali"})
        assert resp.status_code == 201
        data = resp.json()
        assert data["first_name"] == "Omar"
        assert data["last_name"] == "Benali"
        assert "provider_id" in data

    def test_happy_path_full(self, client, purchasing_headers):
        payload = {
            "first_name": "Sara",
            "last_name": "Hadjadj",
            "company_name": "Acme SARL",
            "email": "sara@acme.dz",
            "phone": "+213555000001",
            "address": "12 Rue de la Paix, Alger",
            "vat_number": "DZ123456789",
            "iban": "DZ5900600001004000000000",
        }
        resp = client.post(BASE, headers=purchasing_headers, json=payload)
        assert resp.status_code == 201
        data = resp.json()
        assert data["company_name"] == "Acme SARL"
        assert data["vat_number"] == "DZ123456789"

    def test_duplicate_name_pair(self, client, db, purchasing_headers):
        make_provider(db, first="Ali", last="Bensalem")
        resp = client.post(BASE, headers=purchasing_headers, json={"first_name": "Ali", "last_name": "Bensalem"})
        assert resp.status_code == 409

    def test_duplicate_email(self, client, purchasing_headers):
        client.post(BASE, headers=purchasing_headers, json={"first_name": "A1", "last_name": "B1", "email": "shared@test.com"})
        resp = client.post(BASE, headers=purchasing_headers, json={"first_name": "A2", "last_name": "B2", "email": "shared@test.com"})
        assert resp.status_code == 409

    def test_duplicate_vat(self, client, purchasing_headers):
        client.post(BASE, headers=purchasing_headers, json={"first_name": "V1", "last_name": "X1", "vat_number": "DZ999"})
        resp = client.post(BASE, headers=purchasing_headers, json={"first_name": "V2", "last_name": "X2", "vat_number": "DZ999"})
        assert resp.status_code == 409

    def test_invalid_email(self, client, purchasing_headers):
        resp = client.post(BASE, headers=purchasing_headers, json={"first_name": "X", "last_name": "Y", "email": "not-an-email"})
        assert resp.status_code == 422

    def test_missing_required_fields(self, client, purchasing_headers):
        resp = client.post(BASE, headers=purchasing_headers, json={"first_name": "OnlyFirst"})
        assert resp.status_code == 422


class TestUpdateProvider:
    def test_happy_path(self, client, db, purchasing_headers):
        p = make_provider(db, first="Before", last="Update")
        resp = client.put(f"{BASE}/{p['provider_id']}", headers=purchasing_headers, json={"company_name": "New Corp"})
        assert resp.status_code == 200
        assert resp.json()["company_name"] == "New Corp"

    def test_update_email(self, client, db, purchasing_headers):
        p = make_provider(db, first="Email", last="Test")
        resp = client.put(f"{BASE}/{p['provider_id']}", headers=purchasing_headers, json={"email": "new@test.com"})
        assert resp.status_code == 200
        assert resp.json()["email"] == "new@test.com"

    def test_not_found(self, client, purchasing_headers):
        resp = client.put(f"{BASE}/00000000-0000-0000-0000-000000000000", headers=purchasing_headers, json={"phone": "123"})
        assert resp.status_code == 404

    def test_duplicate_name_on_update(self, client, db, purchasing_headers):
        make_provider(db, first="Taken", last="Name")
        p2 = make_provider(db, first="Free", last="Name2")
        resp = client.put(f"{BASE}/{p2['provider_id']}", headers=purchasing_headers, json={"first_name": "Taken", "last_name": "Name"})
        assert resp.status_code == 409


class TestDeleteProvider:
    def test_happy_path(self, client, db, purchasing_headers):
        p = make_provider(db, first="Del", last="Me")
        resp = client.delete(f"{BASE}/{p['provider_id']}", headers=purchasing_headers)
        assert resp.status_code == 204

    def test_not_found(self, client, purchasing_headers):
        resp = client.delete(f"{BASE}/00000000-0000-0000-0000-000000000000", headers=purchasing_headers)
        assert resp.status_code == 404

    def test_soft_delete_with_purchases_preserves_history(self, client, db, purchasing_headers):
        m = make_raw_material(db)
        p = make_provider(db, first="Busy", last="Provider")
        make_purchase(db, m["raw_material_id"], p["provider_id"])
        resp = client.delete(f"{BASE}/{p['provider_id']}", headers=purchasing_headers)
        assert resp.status_code == 204
        provider = db.query(orm.Provider).filter_by(provider_id=p["provider_id"]).first()
        assert provider.is_active is False
        assert db.query(orm.Purchasing).count() == 1


class TestSearchProviders:
    def test_finds_by_last_name(self, client, db, purchasing_headers):
        make_provider(db, first="Karim", last="Zidane")
        resp = client.get(f"{BASE}/search?q=zid", headers=purchasing_headers)
        assert resp.status_code == 200
        assert any("Zidane" in r["last_name"] for r in resp.json())

    def test_finds_by_company(self, client, purchasing_headers):
        client.post(BASE, headers=purchasing_headers, json={"first_name": "Corp", "last_name": "Owner", "company_name": "GlobalTech"})
        resp = client.get(f"{BASE}/search?q=global", headers=purchasing_headers)
        assert resp.status_code == 200
        assert any(r.get("company_name") == "GlobalTech" for r in resp.json())

    def test_no_match_returns_empty(self, client, purchasing_headers):
        resp = client.get(f"{BASE}/search?q=xyznotexist", headers=purchasing_headers)
        assert resp.json() == []
