"""Raw material barcode PDF endpoint."""


def test_get_raw_material_barcode_pdf(client, purchasing_headers):
    """GET returns a PDF for an existing raw material."""
    created = client.post(
        "/api/v1/raw-materials",
        headers=purchasing_headers,
        json={"raw_material_label": "RM-PDF", "raw_material_name": "Aluminum"},
    ).json()

    response = client.get(
        f"/api/v1/pdf/raw-materials/{created['raw_material_id']}",
        headers=purchasing_headers,
    )
    assert response.status_code == 200
    assert response.headers["content-type"] == "application/pdf"
    assert response.content[:4] == b"%PDF"


def test_update_expiration_date(client, purchasing_headers):
    """PUT can set expiration_date on a raw material."""
    created = client.post(
        "/api/v1/raw-materials",
        headers=purchasing_headers,
        json={"raw_material_label": "RM-EXP", "raw_material_name": "Honey"},
    ).json()

    updated = client.put(
        f"/api/v1/raw-materials/{created['raw_material_id']}",
        headers=purchasing_headers,
        json={"expiration_date": "2027-06-15T00:00:00Z"},
    )
    assert updated.status_code == 200
    assert updated.json()["expiration_date"] is not None
