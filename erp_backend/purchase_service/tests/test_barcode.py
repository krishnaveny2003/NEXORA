"""Barcode helper and raw material API integration."""

from api.barcode import barcode_from_raw_material_name, generate_unique_barcode
from models import orm


def test_barcode_from_raw_material_name_normalizes():
    """Name is uppercased and non-alphanumeric characters are removed."""
    assert barcode_from_raw_material_name("Carbon Steel") == "CARBONSTEEL"
    assert barcode_from_raw_material_name("  olive-oil #1 ") == "OLIVEOIL1"


def test_create_raw_material_sets_barcode(client, purchasing_headers):
    """POST assigns a barcode derived from the material name."""
    response = client.post(
        "/api/v1/raw-materials",
        headers=purchasing_headers,
        json={"raw_material_label": "RM-BC", "raw_material_name": "Copper Wire"},
    )
    assert response.status_code == 201
    assert response.json()["barcode"] == "COPPERWIRE"


def test_update_name_regenerates_barcode(client, purchasing_headers):
    """PUT with a new name updates the barcode."""
    created = client.post(
        "/api/v1/raw-materials",
        headers=purchasing_headers,
        json={"raw_material_label": "RM-BC2", "raw_material_name": "Iron"},
    ).json()

    updated = client.put(
        f"/api/v1/raw-materials/{created['raw_material_id']}",
        headers=purchasing_headers,
        json={"raw_material_name": "Stainless Steel"},
    )
    assert updated.status_code == 200
    assert updated.json()["barcode"] == "STAINLESSSTEEL"


def test_update_label_only_keeps_barcode(client, purchasing_headers):
    """Changing label alone does not change the barcode."""
    created = client.post(
        "/api/v1/raw-materials",
        headers=purchasing_headers,
        json={"raw_material_label": "RM-OLD", "raw_material_name": "Zinc"},
    ).json()
    original_barcode = created["barcode"]

    updated = client.put(
        f"/api/v1/raw-materials/{created['raw_material_id']}",
        headers=purchasing_headers,
        json={"raw_material_label": "RM-NEW"},
    )
    assert updated.status_code == 200
    assert updated.json()["barcode"] == original_barcode


def test_generate_unique_barcode_adds_suffix_on_collision(db_session):
    """Second material with the same derived base gets a numeric suffix."""
    db_session.add(
        orm.RawMaterial(
            raw_material_label="A1",
            raw_material_name="Same",
            barcode="SAME",
        )
    )
    db_session.commit()

    assert generate_unique_barcode(db_session, "Same") == "SAME-2"
