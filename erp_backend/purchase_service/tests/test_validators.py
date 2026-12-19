"""Duplicate-detection helpers used before insert/update."""

from api.validators import find_duplicate_provider, find_duplicate_raw_material
from models import orm


def test_find_duplicate_raw_material_excludes_self(db_session):
    """Edit flow: same row must not count as a duplicate of itself."""
    material = orm.RawMaterial(
        raw_material_label="RM-A",
        raw_material_name="Material A",
        barcode="MATERIALA",
    )
    db_session.add(material)
    db_session.commit()
    db_session.refresh(material)

    assert (
        find_duplicate_raw_material(
            db_session,
            "RM-A",
            "Material A",
            exclude_id=material.raw_material_id,
        )
        is None
    )


def test_find_duplicate_raw_material_detects_label(db_session):
    """Same label on a different row is a duplicate."""
    db_session.add(
        orm.RawMaterial(
            raw_material_label="RM-B",
            raw_material_name="Material B",
            barcode="MATERIALB",
        )
    )
    db_session.commit()

    duplicate = find_duplicate_raw_material(db_session, "RM-B", "Other Name")
    assert duplicate is not None
    assert duplicate.raw_material_label == "RM-B"


def test_find_duplicate_provider_detects_name_pair(db_session):
    """Same first+last name pair on another row is a duplicate."""
    existing = orm.Provider(first_name="Acme", last_name="One")
    db_session.add(existing)
    db_session.commit()

    duplicate = find_duplicate_provider(db_session, "Acme", "One")
    assert duplicate is not None
    assert duplicate.first_name == "Acme"


def test_find_duplicate_provider_different_last_name_is_not_duplicate(db_session):
    """Same first name but different last name is NOT a duplicate."""
    existing = orm.Provider(first_name="Acme", last_name="One")
    db_session.add(existing)
    db_session.commit()

    result = find_duplicate_provider(db_session, "Acme", "Different")
    assert result is None


def test_find_duplicate_provider_excludes_self(db_session):
    """Edit flow: same row must not count as duplicate of itself."""
    provider = orm.Provider(first_name="Test", last_name="Provider")
    db_session.add(provider)
    db_session.commit()
    db_session.refresh(provider)

    result = find_duplicate_provider(
        db_session, "Test", "Provider", exclude_id=provider.provider_id
    )
    assert result is None
