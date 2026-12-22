from pymongo import MongoClient
from bson.decimal128 import Decimal128

from api.app.config import get_settings


class MongoAnalyticsSession:
    """Read-only access to the ERP service databases on the MongoDB cluster."""

    def __init__(self, client=None):
        settings = get_settings()
        self._owns_client = client is None
        self.client = client or MongoClient(
            settings.mongodb_uri,
            uuidRepresentation="standard",
            tz_aware=True,
            serverSelectionTimeoutMS=5000,
        )
        self.databases = {
            "auth": self.client[settings.auth_database],
            "purchase": self.client[settings.purchase_database],
            "inventory": self.client[settings.inventory_database],
            "production": self.client[settings.production_database],
            "sales": self.client[settings.sales_database],
            "analytics": self.client[settings.analytics_database],
        }

    def collection(self, domain: str, name: str):
        return self.databases[domain][name]

    def documents(self, domain: str, name: str) -> list[dict]:
        def decode(value):
            if isinstance(value, Decimal128):
                return value.to_decimal()
            if isinstance(value, dict):
                return {key: decode(item) for key, item in value.items()}
            if isinstance(value, list):
                return [decode(item) for item in value]
            return value

        return [decode(doc) for doc in self.collection(domain, name).find({}, {"_id": 0})]

    def close(self):
        if self._owns_client:
            self.client.close()


def get_db():
    db = MongoAnalyticsSession()
    try:
        db.client.admin.command("ping")
        yield db
    finally:
        db.close()
