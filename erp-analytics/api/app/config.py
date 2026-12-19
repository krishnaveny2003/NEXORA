from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    analytics_database_url: str = Field(
        default="postgresql://postgres:postgres@localhost:5438/analytics_db",
        validation_alias="ANALYTICS_DATABASE_URL",
    )
    host: str = Field(default="0.0.0.0", validation_alias="ANALYTICS_API_HOST")
    port: int = Field(default=8010, validation_alias="ANALYTICS_API_PORT")


@lru_cache
def get_settings() -> Settings:
    return Settings()
