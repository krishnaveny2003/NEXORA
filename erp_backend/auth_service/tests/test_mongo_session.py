import sys
from pathlib import Path

import mongomock
from sqlalchemy import or_

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from common.mongo_session import MongoSession
from models.orm import Department, Role, User


def test_mongo_session_round_trips_and_updates_documents():
    client = mongomock.MongoClient(uuidRepresentation="standard")
    session = MongoSession(client["auth_test"])
    user = User(
        first_name="Ada",
        last_name="Lovelace",
        email="ada@example.test",
        username="ada",
        password_hash="hash",
        department=Department.production,
        role=Role.employee,
    )

    session.add(user)
    session.commit()

    result = session.query(User).filter(
        or_(User.username == "ada", User.email == "other@example.test")
    ).first()
    assert result.user_id == user.user_id
    assert result.department is Department.production

    result.role = Role.admin
    session.commit()
    assert session.query(User).filter(User.user_id == user.user_id).first().role is Role.admin

    session.delete(result)
    session.commit()
    assert session.query(User).count() == 0
