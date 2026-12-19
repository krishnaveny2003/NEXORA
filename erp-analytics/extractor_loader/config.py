from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    auth_database_url: str = Field(
        default="postgresql://postgres:postgres@localhost:5437/auth_db",
        validation_alias="AUTH_DATABASE_URL",
    )
    purchase_database_url: str = Field(
        default="postgresql://postgres:postgres@localhost:5433/Purchasing_db",
        validation_alias="PURCHASE_DATABASE_URL",
    )
    inventory_database_url: str = Field(
        default="postgresql://postgres:postgres@localhost:5434/Inventory_db",
        validation_alias="INVENTORY_DATABASE_URL",
    )
    production_database_url: str = Field(
        default="postgresql://postgres:postgres@localhost:5435/production_db",
        validation_alias="PRODUCTION_DATABASE_URL",
    )
    sales_database_url: str = Field(
        default="postgresql://postgres:postgres@localhost:5436/sales_db",
        validation_alias="SALES_DATABASE_URL",
    )
    analytics_database_url: str = Field(
        default="postgresql://postgres:postgres@localhost:5438/analytics_db",
        validation_alias="ANALYTICS_DATABASE_URL",
    )
    spark_master: str = Field(default="local[*]", validation_alias="SPARK_MASTER")


@lru_cache
def get_settings() -> Settings:
    return Settings()
