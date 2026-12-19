"""Tests for /api/v1/export and /api/v1/pdf endpoints."""
from tests.conftest import make_provider, make_purchase, make_raw_material

EXPORT_BASE = "/api/v1/export"
PDF_BASE = "/api/v1/pdf"

XLSX_MIME = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
PDF_MIME = "application/pdf"


class TestExcelExports:
    def test_purchases_export_returns_xlsx(self, client, db, purchasing_headers):
        m = make_raw_material(db)
        p = make_provider(db)
        make_purchase(db, m["raw_material_id"], p["provider_id"])
        resp = client.get(f"{EXPORT_BASE}/purchases", headers=purchasing_headers)
        assert resp.status_code == 200
        assert resp.headers["content-type"] == XLSX_MIME
        assert "purchases.xlsx" in resp.headers["content-disposition"]
        assert len(resp.content) > 0

    def test_purchases_export_empty(self, client, purchasing_headers):
        resp = client.get(f"{EXPORT_BASE}/purchases", headers=purchasing_headers)
        assert resp.status_code == 200
        assert resp.headers["content-type"] == XLSX_MIME

    def test_providers_export_returns_xlsx(self, client, db, purchasing_headers):
        make_provider(db, first="Exp", last="Provider")
        resp = client.get(f"{EXPORT_BASE}/providers", headers=purchasing_headers)
        assert resp.status_code == 200
        assert resp.headers["content-type"] == XLSX_MIME
        assert "providers.xlsx" in resp.headers["content-disposition"]

    def test_raw_materials_export_returns_xlsx(self, client, db, purchasing_headers):
        make_raw_material(db, label="EXP01", name="Export Material")
        resp = client.get(f"{EXPORT_BASE}/raw-materials", headers=purchasing_headers)
        assert resp.status_code == 200
        assert resp.headers["content-type"] == XLSX_MIME
        assert "raw_materials.xlsx" in resp.headers["content-disposition"]


class TestPurchasePDF:
    def test_generates_pdf(self, client, db, purchasing_headers):
        m = make_raw_material(db, label="PDF01", name="PDF Material")
        p = make_provider(db, first="PDF", last="Provider")
        purchase = make_purchase(db, m["raw_material_id"], p["provider_id"])
        resp = client.get(f"{PDF_BASE}/purchases/{purchase['operation_id']}", headers=purchasing_headers)
        assert resp.status_code == 200
        assert resp.headers["content-type"] == PDF_MIME
        assert resp.content[:4] == b"%PDF"

    def test_pdf_filename_contains_id(self, client, db, purchasing_headers):
        m = make_raw_material(db)
        p = make_provider(db)
        purchase = make_purchase(db, m["raw_material_id"], p["provider_id"])
        resp = client.get(f"{PDF_BASE}/purchases/{purchase['operation_id']}", headers=purchasing_headers)
        assert "PO-" in resp.headers["content-disposition"]

    def test_pdf_not_found(self, client, purchasing_headers):
        resp = client.get(f"{PDF_BASE}/purchases/00000000-0000-0000-0000-000000000000", headers=purchasing_headers)
        assert resp.status_code == 404
