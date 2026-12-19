from urllib.parse import urlparse

from extractor_loader.config import Settings, get_settings


def jdbc_url(database_url: str) -> str:
    parsed = urlparse(database_url)
    host = parsed.hostname or "localhost"
    port = parsed.port or 5432
    db = (parsed.path or "/").lstrip("/")
    return f"jdbc:postgresql://{host}:{port}/{db}"


def jdbc_properties(database_url: str) -> dict[str, str]:
    parsed = urlparse(database_url)
    user = parsed.username or "postgres"
    password = parsed.password or "postgres"
    return {"user": user, "password": password, "driver": "org.postgresql.Driver"}


class SourceConnections:
    """JDBC connection helpers for each ERP service database."""

    def __init__(self, settings: Settings | None = None) -> None:
        self._settings = settings or get_settings()

    @property
    def auth(self) -> tuple[str, dict[str, str]]:
        return jdbc_url(self._settings.auth_database_url), jdbc_properties(
            self._settings.auth_database_url
        )

    @property
    def purchase(self) -> tuple[str, dict[str, str]]:
        return jdbc_url(self._settings.purchase_database_url), jdbc_properties(
            self._settings.purchase_database_url
        )

    @property
    def inventory(self) -> tuple[str, dict[str, str]]:
        return jdbc_url(self._settings.inventory_database_url), jdbc_properties(
            self._settings.inventory_database_url
        )

    @property
    def production(self) -> tuple[str, dict[str, str]]:
        return jdbc_url(self._settings.production_database_url), jdbc_properties(
            self._settings.production_database_url
        )

    @property
    def sales(self) -> tuple[str, dict[str, str]]:
        return jdbc_url(self._settings.sales_database_url), jdbc_properties(
            self._settings.sales_database_url
        )
