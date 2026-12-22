from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    mongodb_uri: str = Field(
        default="mongodb+srv://<database-user>:<database-password>@<cluster-host>/?retryWrites=true&w=majority",
        validation_alias="MONGODB_URI",
    )
    auth_database: str = Field(default="auth_service", validation_alias="AUTH_MONGODB_DATABASE")
    purchase_database: str = Field(default="purchase_service", validation_alias="PURCHASE_MONGODB_DATABASE")
    inventory_database: str = Field(default="inventory_service", validation_alias="INVENTORY_MONGODB_DATABASE")
    production_database: str = Field(default="production_service", validation_alias="PRODUCTION_MONGODB_DATABASE")
    sales_database: str = Field(default="sales_service", validation_alias="SALES_MONGODB_DATABASE")
    analytics_database: str = Field(default="analytics", validation_alias="ANALYTICS_MONGODB_DATABASE")
    jwt_secret: str = Field(default="", validation_alias="AUTH_JWT_SECRET")
    jwt_algorithm: str = Field(default="HS256", validation_alias="AUTH_JWT_ALGORITHM")
    host: str = Field(default="0.0.0.0", validation_alias="ANALYTICS_API_HOST")
    port: int = Field(default=8010, validation_alias="ANALYTICS_API_PORT")


@lru_cache
def get_settings() -> Settings:
    return Settings()
