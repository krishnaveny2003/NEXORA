from functools import lru_cache

from pydantic import AliasChoices, Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment / .env files."""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_name: str = Field(default="Purchase Service", validation_alias="APP_NAME")
    app_env: str = Field(default="dev", validation_alias="APP_ENV")
    mongodb_uri: str = Field(default="mongodb+srv://<database-user>:<database-password>@<cluster-host>/?retryWrites=true&w=majority", validation_alias="MONGODB_URI")
    mongodb_database: str = Field(default="purchase_service", validation_alias="MONGODB_DATABASE")
    host: str = Field(default="0.0.0.0", validation_alias="HOST")
    port: int = Field(default=8001, validation_alias="PORT")
    log_level: str = Field(default="INFO", validation_alias="LOG_LEVEL")
    jwt_secret: str = Field(default="change-me-in-production", validation_alias="JWT_SECRET")
    jwt_algorithm: str = Field(default="HS256", validation_alias="JWT_ALGORITHM")
    inventory_service_url: str = Field(
        default="http://localhost:8002/api/v1",
        validation_alias="INVENTORY_SERVICE_URL",
    )
    internal_service_key: str = Field(
        default="change-me-in-production",
        validation_alias="INTERNAL_SERVICE_KEY",
    )
    internal_request_timeout_seconds: float = Field(
        default=5.0,
        validation_alias=AliasChoices(
            "INTERNAL_REQUEST_TIMEOUT_SECONDS",
            "INVENTORY_NOTIFICATION_TIMEOUT_SEC",
        ),
    )


    sentry_dsn: str | None = Field(default=None, validation_alias="SENTRY_DSN")
    json_logs: bool = Field(default=True, validation_alias="JSON_LOGS")

@lru_cache
def get_settings() -> Settings:
    """Return cached settings instance."""
    return Settings()
