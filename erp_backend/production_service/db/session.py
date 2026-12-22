"""MongoDB-backed persistence for production service."""

import os
import sys
from pathlib import Path

try:
    from common.mongo_session import MongoSession, initialize_mongo
except ModuleNotFoundError:
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
    from common.mongo_session import MongoSession, initialize_mongo

_database = None


def _get_database():
    global _database
    if _database is None:
        uri = os.getenv("MONGODB_URI", "mongodb://localhost:27017")
        name = os.getenv("MONGODB_DATABASE", "production_service")
        _database = initialize_mongo(uri, name, ("models.orm",)).database
    return _database


class _SessionFactory:
    def __call__(self):
        return MongoSession(_get_database())


SessionLocal = _SessionFactory()


def get_db():
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()


def init_db() -> None:
    _get_database()
