"""Raw materials API: CRUD and duplicate handling."""


def test_create_and_get_raw_material(client, purchasing_headers):
    """Create a raw material and fetch it by id."""
    create = client.post(
        "/api/v1/raw-materials",
        headers=purchasing_headers,
        json={"raw_material_label": "RM-001", "raw_material_name": "Steel"},
    )
    assert create.status_code == 201
    body = create.json()
    assert body["raw_material_label"] == "RM-001"
    assert body["raw_material_name"] == "Steel"

    get_one = client.get(
        f"/api/v1/raw-materials/{body['raw_material_id']}",
        headers=purchasing_headers,
    )
    assert get_one.status_code == 200
    assert get_one.json()["raw_material_name"] == "Steel"


def test_duplicate_raw_material_returns_409(client, purchasing_headers):
    """Duplicate label or name returns conflict."""
    payload = {"raw_material_label": "RM-DUP", "raw_material_name": "Copper"}
    assert client.post(
        "/api/v1/raw-materials", headers=purchasing_headers, json=payload
    ).status_code == 201

    duplicate = client.post(
        "/api/v1/raw-materials",
        headers=purchasing_headers,
        json={"raw_material_label": "RM-DUP", "raw_material_name": "Other"},
    )
    assert duplicate.status_code == 409


def test_create_raw_material_with_expiration_date(client, purchasing_headers):
    """POST accepts optional expiration_date."""
    create = client.post(
        "/api/v1/raw-materials",
        headers=purchasing_headers,
        json={
            "raw_material_label": "RM-EXP",
            "raw_material_name": "Perishable",
            "expiration_date": "2026-12-31T00:00:00Z",
        },
    )
    assert create.status_code == 201
    assert "2026-12-31" in create.json()["expiration_date"]


def test_edit_raw_material(client, purchasing_headers):
    """PUT updates fields on an existing raw material."""
    created = client.post(
        "/api/v1/raw-materials",
        headers=purchasing_headers,
        json={"raw_material_label": "RM-EDIT", "raw_material_name": "Before"},
    ).json()

    updated = client.put(
        f"/api/v1/raw-materials/{created['raw_material_id']}",
        headers=purchasing_headers,
        json={"raw_material_name": "After"},
    )
    assert updated.status_code == 200
    assert updated.json()["raw_material_name"] == "After"
